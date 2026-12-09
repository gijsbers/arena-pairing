"""Collect actual runtime-package notices and upstream Qt licensing evidence.

This is not a certification of corresponding source or third-party licenses.
Build tools are listed separately by pip freeze, not copied into the installer.
The optional Windows build step downloads versioned Qt source archives (not
executed or installed), checks their SHA-256, and preserves their notices and
attribution metadata. Full checksum-verified archives may be retained separately for release review.
"""
import argparse
import hashlib
from importlib.metadata import distributions
import json
from pathlib import Path, PurePosixPath
import posixpath
import re
import shutil
import sys
import tarfile
from tempfile import TemporaryDirectory
from urllib.request import urlopen
from product import VERSION
import zipfile

RUNTIME_PACKAGES = {'pyside6-essentials', 'shiboken6', 'pyinstaller'}
QT_VERSION = '6.11.3'
QT_MODULES = ('qtbase', 'qtsvg', 'qtimageformats', 'qttranslations')
PINNED_HASHES = {
    'qtbase': '46de0710b594945a5d446ae44354daa386141c6903c53781b2ca547bc62f8f8f',
    'qtsvg': '9bdf6fa4b5a2d91c3eaa2edd12263fdff0ae19d0ac25d3c99946cd4189a07123',
    'qtimageformats': '2759929c7abbc5376120394d1ccac1abbb816bc2791b34ece6c1412d323e6213',
    'qttranslations': '499e3067b91e53675eead7a54a3cd771c30939d04d03b4e67f12167484e290f2',
    'pyside-setup': '050819cb05e14d6689f42b56e4fa9c8ff63be2bb339e0c094c45b990b7cabde1',
}
MAX_NOTICE = 4 * 1024 * 1024


def normalize(name):
    return re.sub(r'[-_.]+', '-', name).lower()


def text_notice(path):
    """Only actual notice-like text files; never Python modules or bytecode."""
    path = PurePosixPath(str(path).replace('\\', '/'))
    name = path.name.lower()
    suffix = path.suffix.lower()
    if suffix in ('.py', '.pyc', '.pyo', '.pyd', '.dll', '.exe', '.so', '.h', '.c', '.cpp', '.o', '.a') or '__pycache__' in path.parts:
        return False
    if suffix == '.lib' and name not in ('copying.lib', 'license.lib', 'licence.lib'):
        return False
    if suffix not in ('', '.txt', '.md', '.rst', '.html', '.htm', '.license', '.apache', '.bsd', '.mit', '.lib', '.gpl', '.lgpl', '.mpl', '.unicode', '.1', '.2', '.3'):
        return False
    return bool(re.match(r'^(license|licence|copying|notice|copyright|authors)(?:$|[-_. ])', name)
                or (suffix in ('.txt', '.md', '.rst') and any(part.lower() == 'licenses' for part in path.parts[:-1])))


def qt_source_urls(version=QT_VERSION):
    major_minor = '.'.join(version.split('.')[:2])
    base = f'https://download.qt.io/official_releases/qt/{major_minor}/{version}/submodules/'
    urls = {module: f'{base}{module}-everywhere-src-{version}.tar.xz' for module in QT_MODULES}
    urls['pyside-setup'] = (f'https://download.qt.io/official_releases/QtForPython/pyside6/'
                           f'PySide6-{version}-src/pyside-setup-everywhere-src-{version}.tar.xz')
    return urls


def digest(path):
    with Path(path).open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def fetch_archive(module, url, directory):
    """Use the hashes recorded by the successful v0.25.5 audit."""
    expected = PINNED_HASHES[module]
    target = directory / url.rsplit('/', 1)[-1]
    with urlopen(url, timeout=90) as response, target.open('wb') as output:
        if not response.geturl().startswith('https://'):
            raise RuntimeError(f'Qt source redirected outside HTTPS: {module}')
        shutil.copyfileobj(response, output)
    actual = digest(target)
    if actual != expected:
        raise RuntimeError(f'Qt source checksum mismatch for {module}: {actual} != {expected}')
    return target, actual


def attribution_refs(name, data):
    """Resolve relative license references in Qt attribution metadata."""
    # Qt 6.11.3 ships some metadata with literal control characters in
    # quoted strings. Keep the original file and tolerate only that syntax.
    obj = json.loads(data, strict=False)
    refs = set()
    for item in (obj if isinstance(obj, list) else [obj]):
        if not isinstance(item, dict):
            continue
        for key in ('LicenseFile', 'LicenseFiles'):
            value = item.get(key, [])
            for relative in ([value] if isinstance(value, str) else value if isinstance(value, list) else []):
                if not isinstance(relative, str) or not relative.strip():
                    continue
                resolved = posixpath.normpath(posixpath.join(posixpath.dirname(name), relative))
                if resolved.startswith(name.split('/')[0] + '/'):
                    refs.add(resolved)
    return refs


def archive_notices(source, output):
    """Preserve upstream texts/metadata, not code. Never extract archive paths.

    Conservatively includes notices for modules' source, even if some features
    were not built. The unresolved reference list is evidence for manual review.
    """
    found = set()
    refs = set()
    warnings = []
    with zipfile.ZipFile(output, 'w', compression=zipfile.ZIP_DEFLATED) as out:
        with tarfile.open(source, 'r|*') as tar:
            for member in tar:
                name = member.name
                path = PurePosixPath(name)
                if not member.isfile() or path.is_absolute() or '..' in path.parts or '\\' in name:
                    continue
                attribution = path.name == 'qt_attribution.json'
                if not attribution and not text_notice(path):
                    continue
                if member.size > MAX_NOTICE:
                    warnings.append(f'Oversized notice: {name}'); continue
                data = tar.extractfile(member).read()
                if name not in found:
                    out.writestr(name, data); found.add(name)
                if attribution:
                    try:
                        refs.update(attribution_refs(name, data))
                    except (ValueError, UnicodeError) as exc:
                        warnings.append(f'Unreadable attribution {name}: {exc}')
        if refs - found:
            with tarfile.open(source, 'r|*') as tar:
                for member in tar:
                    name = member.name
                    if name in refs - found and member.isfile() and member.size <= MAX_NOTICE:
                        data = tar.extractfile(member).read()
                        out.writestr(name, data); found.add(name)
        warnings.extend(f'Unresolved attribution license: {name}' for name in sorted(refs - found))
    if not found:
        raise RuntimeError(f'No notices found in {source}')
    return {'notice_files': len(found), 'warnings': warnings}


def copy_lgpl_notice(archive, target):
    """Copy the full LGPL v3 text from QtBase's verified upstream notices."""
    with zipfile.ZipFile(archive) as notices:
        for name in sorted(notices.namelist()):
            parts = PurePosixPath(name).parts
            if len(parts) != 3 or parts[1] != 'LICENSES':
                continue
            if parts[2] not in ('LGPL-3.0-only.txt', 'LGPL-3.0-or-later.txt', 'LGPL-3.0.txt'):
                continue
            data = notices.read(name)
            if (b'GNU LESSER GENERAL PUBLIC LICENSE' in data
                    and b'Version 3' in data and b'Combined Works' in data):
                target.write_bytes(data)
                return
    raise RuntimeError('Full LGPL v3 license not found in verified QtBase notices')


def upstream_qt(target, source_archive_dir=None):
    """Run on the build host, never in the offline Arena Pairing program."""
    evidence = {}
    archive_dir = Path(source_archive_dir) if source_archive_dir is not None else None
    if archive_dir is not None:
        archive_dir.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory() as temp:
        directory = Path(temp)
        for module, url in qt_source_urls().items():
            print(f'Collecting Qt notices: {module} {QT_VERSION}', flush=True)
            retained = archive_dir / url.rsplit('/', 1)[-1] if archive_dir is not None else None
            if retained is not None and retained.is_file():
                source, sha = retained, digest(retained)
                if sha != PINNED_HASHES[module]:
                    raise RuntimeError(f'Retained Qt source checksum mismatch: {module}')
            else:
                source, sha = fetch_archive(module, url, directory)
                if retained is not None:
                    shutil.copyfile(source, retained)
            output = target / f'{module}-{QT_VERSION}-notices.zip'
            evidence[module] = {'source': url, 'sha256': sha, **archive_notices(source, output)}
            if module == 'qtbase':
                copy_lgpl_notice(output, target/'LGPL-3.0.txt')
            if source.parent == directory:
                source.unlink()
    if archive_dir is not None:
        (archive_dir/'QT-SOURCE-SHA256SUMS.txt').write_text(
            ''.join(f"{item['sha256']}  {item['source'].rsplit('/', 1)[-1]}\n" for item in evidence.values()),
            encoding='utf-8')
    (target/'Qt-upstream-notice-inventory.json').write_text(json.dumps(evidence, indent=2)+'\n', encoding='utf-8')


def collect(target, *, qt_upstream=False, packages=RUNTIME_PACKAGES, vc_runtime_min=None, python_license=None, custom_qt=False, source_archive_dir=None):
    if vc_runtime_min is not None and not re.fullmatch(r'14\.\d+\.\d+\.\d+', vc_runtime_min):
        raise ValueError('Invalid Microsoft v14 runtime prerequisite version')
    if custom_qt:
        packages = set(packages) | {'pyside6', 'pyside6-addons'}
    target = Path(target); target.mkdir(parents=True, exist_ok=True)
    # Vendored code requires its license even without an installed distribution.
    shutil.copyfile(Path(__file__).with_name('NETWORKX-LICENSE.txt'), target/'NETWORKX-LICENSE.txt')
    inventory = []
    versions = {}
    counts = {}
    for dist in sorted(distributions(), key=lambda d: d.metadata.get('Name', '').lower()):
        name = dist.metadata.get('Name', 'unknown')
        key = normalize(name)
        if key not in packages:
            continue
        versions[key] = dist.version
        count = 0
        for file in dist.files or []:
            path = Path(str(file))
            if '..' in path.parts or path.is_absolute() or not text_notice(path):
                continue
            src = Path(dist.locate_file(file))
            if src.is_file():
                dest = target / name / path
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(src, dest); count += 1
        counts[key] = count
        inventory.append(f'{name} {dist.version}: {count} notice file(s)')
    (target/'installed-packages.txt').write_text('\n'.join(inventory)+'\n', encoding='utf-8')
    for base in (Path(sys.base_prefix), Path(sys.base_prefix)/'Lib'):
        for filename in ('LICENSE.txt', 'LICENSE', 'LICENSE.Python'):
            if (base/filename).is_file():
                shutil.copyfile(base/filename, target/'Python-LICENSE.txt'); break
        else:
            continue
        break
    if python_license is not None and not (target/'Python-LICENSE.txt').is_file():
        shutil.copyfile(python_license, target/'Python-LICENSE.txt')
    if qt_upstream:
        for package in ('pyinstaller',):
            if not counts.get(package):
                raise RuntimeError(f'No packaged license/notice found for {package}')
        pyside_name = 'pyside6' if custom_qt and 'pyside6-essentials' not in versions else 'pyside6-essentials'
        for name in (pyside_name, 'shiboken6'):
            if versions.get(name) != QT_VERSION:
                raise RuntimeError(f'{name} version changed; review the Qt source references and checksums')
        if not (target/'Python-LICENSE.txt').is_file():
            raise RuntimeError('Python license not found')
        upstream_qt(target, source_archive_dir)
    pyver = '.'.join(map(str, sys.version_info[:3]))
    pyurl = f'https://www.python.org/ftp/python/{pyver}/Python-{pyver}.tar.xz'
    links = ''.join(f'{module}: {url}\n' for module, url in qt_source_urls().items())
    piver = versions.get('pyinstaller')
    extras = ('Vendored NetworkX 3.6.1 matching algorithm (BSD-3-Clause): NETWORKX-LICENSE.txt\n'
              'https://github.com/networkx/networkx/blob/networkx-3.6.1/networkx/algorithms/matching.py\n'
              'Local source and adaptation: weighted_matching.py in the project source.\n')
    if piver: extras += f'PyInstaller: https://github.com/pyinstaller/pyinstaller/archive/refs/tags/v{piver}.tar.gz\n'
    runtime = ''
    replacement = ''
    if vc_runtime_min:
        runtime = (
            f'Microsoft Visual C++ x64 runtime: {vc_runtime_min} or newer, installed separately.\n'
            'Microsoft provides the runtime under its own terms; it is not part of this package.\n'
            'Windows 10/11 supplies the Universal CRT.\n'
            'Official Microsoft x64 download: https://aka.ms/vc14/vc_redist.x64.exe\n'
            'Microsoft documentation: https://learn.microsoft.com/en-us/cpp/windows/latest-supported-vc-redist\n\n')
    if vc_runtime_min:
        replacement = (
            'To replace compatible Qt/PySide/Shiboken libraries, close Arena Pairing,\n'
            'back up the installation directory, and replace the relevant DLL/PYD files\n'
            'in the existing _internal/PySide6 or _internal/shiboken6 directory, keeping\n'
            'their names, architecture, ABI and matching plugin versions. Rebuild the\n'
            'application with compatible custom wheels if Python binding code changes.\n'
            'See WINDOWS-BUILD.md in the project source for details.\n\n'
        )
    elif custom_qt:
        replacement = (
            'To use compatible modified Qt/PySide/Shiboken shared libraries, close Arena Pairing.\n'
            'Extract the AppImage with --appimage-extract into a new writable directory.\n'
            'Keep the original image as backup. The extracted payload is in\n'
            'squashfs-root/usr/lib/ArenaPairing/_internal; preserve symlinks, library\n'
            'names, architecture, ABI, Python bindings and matching Qt plugin versions.\n'
            'Replace the compatible libraries in that tree, then run squashfs-root/AppRun.\n'
            'See LINUX-BUILD.md for details. Compatibility of modified binaries depends\n'
            'on the replacement build; this is not a restriction on license rights.\n\n'
        )
    (target/'SOURCE-INFORMATION.txt').write_text(
        'Arena Pairing uses GNU GPL v3 (see ../LICENSE).\n'
        'Project source and releases: https://github.com/gijsbers/arena-pairing\n'
        f'Release downloads and corresponding source: https://github.com/gijsbers/arena-pairing/releases/tag/v{VERSION}\n'
        'See ../BUILD-INFO.txt for the exact source commit and build information.\n\n'
        'Qt / PySide6 / Shiboken6 are used under their open-source license options,\n'
        'not a commercial license. The GPL v3 text is in ../LICENSE.\n'
        + ('The LGPL v3 text is in LGPL-3.0.txt (from verified QtBase source).\n'
           if qt_upstream else 'Upstream LGPL v3 text not collected in this partial notice run.\n') +
        'Qt source notice ZIPs (when present) preserve upstream license and attribution\n'
        'files conservatively; they may also cover modules/features not distributed.\n'
        'Qt dynamic libraries remain separately installed. Nothing in Arena Pairing\n'
        'restricts modification or reverse engineering permitted by the applicable\n'
        'open-source licenses, including debugging modifications to LGPL libraries.\n\n'
        + replacement + runtime + f'Python source: {pyurl}\n' + links + extras +
        ('Qt build instructions: https://doc.qt.io/qt-6.11/windows-building.html\n' if vc_runtime_min else 'Qt build instructions: https://doc.qt.io/qt-6.11/linux-building.html\n') +
        'PySide6/Shiboken build instructions: https://doc.qt.io/qtforpython-6.11/building_from_source/index.html\n'
        'Qt attribution: https://doc.qt.io/qt-6.11/licenses-used-in-qt.html\n'
        'Qt for Python attribution: https://doc.qt.io/qtforpython-6.11/licenses.html\n'
        'SQLite: https://www.sqlite.org/copyright.html\n\n'
        'For the Linux build, the system-origins directory identifies the bundled Ubuntu libraries.\n'
        'Use each exact source package and version from its inventory on Launchpad\n'
        '(https://launchpad.net/ubuntu/+source/PACKAGE/VERSION) or obtain it from the matching release sources.\n'
        'Build tools are separately recorded in build-dependencies.txt.\n', encoding='utf-8')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('target', type=Path)
    parser.add_argument('--qt-upstream', action='store_true')
    parser.add_argument("--custom-qt", action="store_true")
    parser.add_argument('--vc-runtime-min')
    parser.add_argument('--python-license', type=Path)
    parser.add_argument('--source-archive-dir', type=Path)
    collect(**vars(parser.parse_args()))
