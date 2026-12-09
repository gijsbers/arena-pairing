"""Build-time upgrade policy and disposable Windows CI data fixtures."""
import argparse
import json
from pathlib import Path
import re
from export_build_audit import digest, verify_payload


def retired_paths(script):
    """Only individually reviewed, literal, installer-owned file paths are allowed."""
    section = False
    paths = set()
    for raw in script.splitlines():
        line = raw.strip()
        if line.startswith('['):
            section = line.lower() == '[installdelete]'
        elif section and line and not line.startswith(';'):
            match = re.fullmatch(r'Type: files; Name: "\{app\}\\([^"\r\n]+)"', line)
            if not match:
                raise ValueError(f'Unsafe InstallDelete entry: {line}')
            parts = match[1].split('\\')
            if (len(parts) < 2 or parts[0].lower() not in ('_internal', 'thirdpartynotices')
                    or any(not re.fullmatch(r'[A-Za-z0-9_ .()+@-]+', p) or p.strip(' .') != p
                           or re.fullmatch(r'(?:CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9])(?:\..*)?', p, re.I)
                           for p in parts)
                    or any(re.search(r'\.(?:arena|backup|sqlite|db)(?:$|[-.])', p, re.I) for p in parts)):
                raise ValueError(f'Unsafe retired file: {match[1]}')
            relative = '/'.join(parts).lower()
            if relative in paths:
                raise ValueError(f'Duplicate retired file: {relative}')
            paths.add(relative)
    return paths


def inventory(root):
    files = {p.relative_to(root).as_posix().lower() for p in root.rglob('*') if p.is_file()}
    if not files:
        raise ValueError(f'Empty payload: {root}')
    return files


def check_policy(script, current, previous=None):
    retired = retired_paths(script)
    active = inventory(current)
    if retired & active:
        raise ValueError(f'Retired files still in current payload: {sorted(retired & active)}')
    if previous is not None:
        missing = inventory(previous) - active - retired
        if missing:
            raise ValueError(f'Review obsolete installer files before releasing: {sorted(missing)}')
    return retired


def verify_upgrade(script, current, previous, installed):
    retired = check_policy(script, current, previous)
    verify_payload(current, installed)
    remaining = retired & inventory(installed)
    if remaining:
        raise ValueError(f'Retired installer files remain: {sorted(remaining)}')


def seed_data(directory, manifest):
    from tournament import Tournament
    directory = directory / 'upgrade-test-user-data'
    directory.mkdir()
    with Tournament.create(directory/'tournament.arena', 'Upgrade test') as t:
        t.add('Alice', 5)
        t.add('Bob', 5)
        if t.backup_warning or not t.backup_path.is_file():
            raise ValueError('Upgrade fixture automatic backup failed')
        t.backup(directory/'manual.arena')
    (directory/'notes.txt').write_text('User-owned file\n', encoding='utf-8')
    manifest.write_text(json.dumps({p.name: digest(p) for p in directory.iterdir()}), encoding='utf-8')


def verify_data(directory, manifest):
    from tournament import Tournament
    directory = directory / 'upgrade-test-user-data'
    expected = json.loads(manifest.read_text(encoding='utf-8'))
    actual = {p.name: digest(p) for p in directory.iterdir() if p.is_file()}
    if actual != expected:
        raise ValueError('Upgrade fixture data removed or changed')
    with Tournament(directory/'tournament.arena', read_only=True, auto_backup=False) as t:
        for name in ('tournament.arena.backup', 'manual.arena'):
            with Tournament(directory/name, read_only=True, auto_backup=False) as backup:
                if t.events() != backup.events():
                    raise ValueError('Upgrade fixture backup differs')


def settings_fixture(action):
    from PySide6.QtCore import QSettings
    from preferences import Preferences
    settings = QSettings('Arena', 'Arena')
    settings.setFallbacksEnabled(False)
    expected = Preferences('fr', 14, 'graphite', 'tabs', True, 'elo')
    if action == 'seed-settings':
        if settings.allKeys():
            raise ValueError('Use a clean Windows test account without Arena preferences')
        expected.save(settings)
    elif action == 'check-settings':
        if Preferences.load(settings) != expected:
            raise ValueError('Arena preferences changed during upgrade or uninstall')
    elif action == 'clear-settings':
        settings.clear()
        settings.sync()
    if settings.status() != QSettings.Status.NoError:
        raise ValueError('Cannot access Arena preference fixture')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('policy', 'verify', 'seed-data', 'check-data', 'seed-settings', 'check-settings', 'clear-settings'))
    parser.add_argument('paths', nargs='*', type=Path)
    args = parser.parse_args()
    if args.action in ('policy', 'verify'):
        script, *paths = args.paths
        (check_policy if args.action == 'policy' else verify_upgrade)(script.read_text(encoding='utf-8'), *paths)
    elif args.action in ('seed-data', 'check-data'):
        (seed_data if args.action == 'seed-data' else verify_data)(*args.paths)
    else:
        settings_fixture(args.action)


if __name__ == '__main__':
    main()
