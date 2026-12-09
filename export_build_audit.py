"""Export evidence for manual distribution review, not a license certification."""
import argparse
import csv
import hashlib
import io
import json
from pathlib import Path
import zipfile


def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def verify_payload(bundle, installed):
    """Every build payload file must be present, byte-identical after installation."""
    rows = []
    for path in sorted(bundle.rglob('*')):
        if not path.is_file():
            continue
        relative = path.relative_to(bundle)
        target = installed / relative
        expected = digest(path)
        if not target.is_file() or digest(target) != expected:
            raise RuntimeError(f'Installed payload missing or changed: {relative}')
        rows.append((relative.as_posix(), path.stat().st_size, expected))
    if not rows:
        raise RuntimeError('Empty build payload')
    return rows


def pe_metadata(path):
    import pefile
    result = {}
    with pefile.PE(str(path), fast_load=True) as pe:
        result['machine'] = f'0x{pe.FILE_HEADER.Machine:04x}'
        pe.parse_data_directories(directories=[pefile.DIRECTORY_ENTRY['IMAGE_DIRECTORY_ENTRY_RESOURCE']])
        for item in getattr(pe, 'VS_FIXEDFILEINFO', []):
            for label, ms, ls in [('file_version', item.FileVersionMS, item.FileVersionLS),
                                  ('product_version', item.ProductVersionMS, item.ProductVersionLS)]:
                result[label] = '.'.join(map(str, (ms >> 16, ms & 65535, ls >> 16, ls & 65535)))
        for group in getattr(pe, 'FileInfo', []):
            for entry in group:
                for table in getattr(entry, 'StringTable', []):
                    for key, value in table.entries.items():
                        k = key.decode('utf-8', 'replace')
                        if k in ('CompanyName', 'FileDescription', 'FileVersion', 'ProductName', 'ProductVersion', 'OriginalFilename', 'LegalCopyright'):
                            result[k] = value.decode('utf-8', 'replace')
    return result


def is_sbom(path):
    path = Path(path)
    lower = path.name.lower()
    return (path.suffix.lower() in ('.json', '.xml', '.spdx', '.rdf', '.yaml', '.yml', '.tag', '.tagvalue')
            and any(token in lower or any(token in part.lower() for part in path.parts[:-1])
                    for token in ('sbom', 'spdx', 'cyclonedx')))


def is_qt_build_evidence(path):
    path = Path(path)
    name = path.name.lower()
    return ((path.parent.name.lower().endswith('.dist-info') and name in ('metadata', 'wheel', 'record'))
            or name in ('config.summary', 'config.opt', 'config.options', 'configure.summary',
                        'qt.conf', 'qt.toolchain.cmake', 'qt6configversion.cmake'))


def export(bundle, installed, compiler, setup, output, packaging_report=None, analysis_dir=None):
    from importlib.metadata import distributions, version
    import platform
    import sqlite3
    import sys
    from PySide6.QtCore import QLibraryInfo, qVersion

    rows = verify_payload(bundle, installed)
    prerequisite_prefix = 'Microsoft Visual C++ x64 runtime prerequisite: '
    build_info = (bundle/'BUILD-INFO.txt').read_text(encoding='utf-8-sig')
    vc_minimum = next((line[len(prerequisite_prefix):].split(' or newer')[0]
                       for line in build_info.splitlines() if line.startswith(prerequisite_prefix)), None)
    runtime = {
        'python': sys.version,
        'platform': platform.platform(),
        'qt_runtime': qVersion(),
        'qt_build': QLibraryInfo.build(),
        'pyside6_essentials': version('PySide6-Essentials'),
        'shiboken6': version('shiboken6'),
        'python_sqlite': sqlite3.sqlite_version,
        'external_vc_runtime_minimum': vc_minimum,
        'python_sqlite_source_id': None,
        'inno_compiler': pe_metadata(compiler),
        'installer': pe_metadata(setup),
        'installer_sha256': digest(setup),
        'note': 'Runtime version probes use the build interpreter; packaged PE files are separately inventoried. Missing metadata is not evidence of absence.'
    }
    with sqlite3.connect(':memory:') as db:
        runtime['python_sqlite_source_id'] = db.execute('select sqlite_source_id()').fetchone()[0]
    from windows_payload import pe_imports
    native = {}
    for relative, _, _ in rows:
        path = bundle / relative
        if path.suffix.lower() in ('.exe', '.dll', '.pyd'):
            try:
                native[relative] = {**pe_metadata(path), **pe_imports(path)}
            except Exception as exc:
                native[relative] = {'metadata_error': str(exc)}
    manifest = io.StringIO(newline='')
    writer = csv.writer(manifest)
    writer.writerow(['path', 'bytes', 'sha256'])
    writer.writerows(rows)
    with zipfile.ZipFile(output, 'w', compression=zipfile.ZIP_DEFLATED) as archive:
        archive.writestr('verified-installed-payload.csv', manifest.getvalue())
        archive.writestr('runtime-versions.json', json.dumps(runtime, indent=2, ensure_ascii=False))
        archive.writestr('native-file-versions.json', json.dumps(native, indent=2, ensure_ascii=False))
        for relative, _, _ in rows:
            if relative in ('LICENSE', 'BUILD-INFO.txt') or relative.startswith('ThirdPartyNotices/'):
                archive.write(installed / relative, 'installed/' + relative)
        if packaging_report is not None:
            archive.write(packaging_report, 'packaging-policy.json')
        if analysis_dir is not None:
            for pattern in ('xref-*.html', 'warn-*.txt'):
                for path in sorted(analysis_dir.glob(pattern)):
                    archive.write(path, 'pyinstaller-analysis/' + path.name)
        # Capture available SBOMs from the actual installed wheels, if present.
        for dist in distributions():
            name = dist.metadata.get('Name', 'unknown')
            for file in dist.files or []:
                path = Path(str(file))
                if path.is_absolute() or '..' in path.parts:
                    continue
                sbom = is_sbom(path)
                qt_evidence = name.lower().replace('_', '-') in ('pyside6-essentials', 'shiboken6') and is_qt_build_evidence(path)
                if not (sbom or qt_evidence):
                    continue
                src = Path(dist.locate_file(file))
                if src.is_file():
                    prefix = 'wheel-sbom/' if sbom else 'qt-wheel-build-evidence/'
                    archive.write(src, prefix + name + '/' + path.as_posix())
        archive.writestr('README.txt', 'Audit evidence only. All listed payload files were verified byte-for-byte after installation.\n'
                         'The installed license directory is included verbatim. Native PE version resources and wheel SBOMs may be incomplete.\n'
                         'This archive does not certify license compliance or include all corresponding source.\n')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ('bundle', 'installed', 'compiler', 'setup', 'output'):
        parser.add_argument(arg, type=Path)
    parser.add_argument('--packaging-report', type=Path)
    parser.add_argument('--analysis-dir', type=Path)
    export(**vars(parser.parse_args()))
