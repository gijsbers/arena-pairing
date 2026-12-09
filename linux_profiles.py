"""Production onedir exclusions; keep direct ELF dependency checks fail-closed."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess

PROFILES = ('b-combined', 'd-pruned')
COMBINED_COMPONENTS = ('a-translations', 'a-network', 'a-openssl', 'a-gtk')
LANGUAGES = {'nl', 'en', 'fr', 'de', 'es'}
QT = '_internal/PySide6/Qt/'
NETWORK = {'libQt6Network.so.6', 'QtNetwork.abi3.so', 'libqtuiotouchplugin.so',
           'libqconnman.so', 'libqglib.so', 'libqnetworkmanager.so', 'libqvnc.so',
           'libqcertonlybackend.so', 'libqopensslbackend.so'}


def transitive_paths():
    return {line for line in Path(__file__).with_name('linux_transitive_paths.txt').read_text(encoding='utf-8').splitlines()
            if line and not line.startswith('#')}


def excluded(path, profile):
    if profile == 'd-pruned':
        return path in transitive_paths()
    if profile == 'b-combined':
        return any(excluded(path, p) for p in COMBINED_COMPONENTS)
    name = Path(path).name
    if profile == 'a-translations':
        return (path.startswith(QT + 'translations/') and name.endswith('.qm')
                and name not in {f'qtbase_{lang}.qm' for lang in LANGUAGES})
    if profile == 'a-network':
        return name in NETWORK
    if profile == 'a-openssl':
        return (name in {'libssl.so.3', 'libcrypto.so.3', 'libqopensslbackend.so'}
                or re.fullmatch(r'_(ssl|hashlib)\.cpython-313-.*\.so', name) is not None)
    if profile == 'a-gtk':
        # Only the platform integration and its direct GTK library; dependencies
        # shared with other plugins are intentionally left for a later round.
        return name in {'libqgtk3.so', 'libgtk-3.so.0'}
    return False


def needed(path):
    with path.open('rb') as f:
        if f.read(4) != b'\x7fELF':
            return set()
    result = subprocess.run(['readelf', '-d', '-W', str(path)], check=True,
                            capture_output=True, text=True, timeout=30)
    return set(re.findall(r'Shared library: \[([^]]+)\]', result.stdout))


def apply(bundle, profile, report, reader=needed):
    if profile not in PROFILES:
        raise ValueError(f'Unknown Linux profile: {profile}')
    root = Path(bundle).resolve(strict=True)
    if not (root/'ArenaPairing').is_file():
        raise ValueError('Not an Arena Pairing onedir bundle')
    paths = [p for p in sorted(root.rglob('*')) if p.is_file() or p.is_symlink()]
    removed = {p for p in paths if excluded(p.relative_to(root).as_posix(), profile)}
    # Drop aliases to removed targets too, without following links for deletion.
    removed_targets = {p.resolve() for p in removed if not p.is_symlink()}
    removed.update(p for p in paths if p.is_symlink() and p.resolve() in removed_targets)
    names = {p.name for p in removed}
    errors = []
    if profile == 'd-pruned':
        actual = {p.relative_to(root).as_posix() for p in removed if not p.is_symlink()}
        for path in sorted(transitive_paths() - actual):
            errors.append(f'Missing expected D candidate: {path}')
    if profile == 'b-combined' and not removed:
        errors.append('No matching files: review exclusions against current payload')
    if profile == 'b-combined':
        for lang in LANGUAGES:
            if not (root/QT/f'translations/qtbase_{lang}.qm').is_file():
                errors.append(f'Missing expected translation: {lang}')
        # The custom Qt build already has the required five catalogs.
        # The other three groups must still be present.
        for component in COMBINED_COMPONENTS[1:]:
            if not any(excluded(p.relative_to(root).as_posix(), component) for p in paths):
                errors.append(f'No matching files for combined component: {component}')
    if profile == 'b-combined' and not any(p.name.startswith('libQt6Core.so') and not p.is_symlink() for p in paths):
        errors.append('Missing packaged QtCore library')
    for p in paths:
        if p in removed or p.is_symlink():
            continue
        imports = reader(p)
        for name in sorted(imports & names):
            errors.append(f'{p.relative_to(root)} directly needs removed {name}')
        if profile == 'b-combined':
            if any(name.startswith('libicu') for name in imports):
                errors.append(f'{p.relative_to(root)} still directly requires ICU')
    if profile == 'b-combined' and any(p.name.startswith('libicu') for p in paths):
        errors.append('Unexpected ICU payload')
    rows = []
    for p in sorted(removed):
        row = {'path': p.relative_to(root).as_posix(), 'bytes': 0, 'symlink': p.is_symlink()}
        if not p.is_symlink():
            row['bytes'] = p.stat().st_size
            with p.open('rb') as f:
                row['sha256'] = hashlib.file_digest(f, 'sha256').hexdigest()
        rows.append(row)
    evidence = {'profile': profile, 'removed': rows, 'removed_bytes': sum(r['bytes'] for r in rows),
                'errors': errors}
    report = Path(report)
    report.parent.mkdir(parents=True, exist_ok=True)
    report.write_text(json.dumps(evidence, indent=2)+'\n', encoding='utf-8')
    if errors:
        raise RuntimeError('\n'.join(errors))
    for p in removed:
        p.unlink()
    return evidence


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('bundle', type=Path)
    parser.add_argument('profile', choices=PROFILES)
    parser.add_argument('report', type=Path)
    apply(**vars(parser.parse_args()))
