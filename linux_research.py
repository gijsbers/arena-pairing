"""Research helpers, not part of the production application."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import re
import subprocess
import shutil


def write_json(path, value):
    Path(path).write_text(json.dumps(value, indent=2)+'\n', encoding='utf-8')


def cups_candidates(entries):
    """Only the CUPS dependency closure not used by other retained ELF roots."""
    cups = next(x for x in entries if x['path'] == '_internal/libcups.so.2')
    closure = {n for n, v in cups['dependencies'].items() if v['bundled']} | {'libcups.so.2'}
    other = set()
    for entry in entries:
        if Path(entry['path']).name not in closure and not entry['path'].endswith('/libcupsprintersupport.so'):
            other.update(entry['dependencies'])
    return closure - other


def prune_cups(bundle, audit, output, reviewed=False):
    root = Path(bundle).resolve(strict=True)
    entries = json.loads(Path(audit).read_text())
    names = cups_candidates(entries)
    if 'libcups.so.2' not in names:
        raise ValueError('CUPS shared by another root; review needed')
    if reviewed:
        expected = {line for line in Path(__file__).with_name('linux_cups_paths.txt').read_text(encoding='utf-8').splitlines()
                    if line and not line.startswith('#')}
        actual = {'_internal/'+name for name in names}
        if actual != expected:
            raise ValueError(f'CUPS dependency selection changed: added={sorted(actual-expected)}, missing={sorted(expected-actual)}; review required')
    files = [root/'_internal'/n for n in sorted(names)]
    if not all(p.is_file() and not p.is_symlink() for p in files):
        raise ValueError('Candidate path missing or not a regular file')
    if any(p.is_symlink() and p.resolve() in files for p in root.rglob('*')):
        raise ValueError('Candidate has a symlink alias; review needed')
    rows = [{'path': str(p.relative_to(root)), 'bytes': p.stat().st_size,
             'sha256': hashlib.sha256(p.read_bytes()).hexdigest()} for p in files]
    write_json(output, {'removed': rows, 'removed_bytes': sum(x['bytes'] for x in rows)})
    for p in files:
        p.unlink()


def command(*args):
    p = subprocess.run(args, text=True, capture_output=True, timeout=30)
    return p.stdout.strip() if p.returncode == 0 else ''


def package_evidence(bundle, inventory, output):
    """Exact-byte system package matching on the original build runner.

    Unmatched files are deliberately not assigned a package or license by guess.
    """
    root, out = Path(bundle), Path(output)
    out.mkdir(parents=True, exist_ok=True)
    rows = []
    with Path(inventory).open(newline='', encoding='utf-8') as f:
        for item in csv.DictReader(f):
            if item['type'] != 'elf':
                continue
            name = Path(item['path']).name
            row = {'path': item['path'], 'sha256': item['sha256'], 'status': 'unresolved'}
            for base in ('/usr/lib/x86_64-linux-gnu', '/lib/x86_64-linux-gnu', '/usr/lib', '/lib'):
                p = Path(base)/name
                if not p.is_file() or hashlib.sha256(p.read_bytes()).hexdigest() != item['sha256']:
                    continue
                for candidate in (p, p.resolve(), Path(str(p.resolve()).removeprefix('/usr'))):
                    owner = command('dpkg-query', '-S', str(candidate))
                    if not owner or '\n' in owner or ': ' not in owner:
                        continue
                    package = owner.split(': ', 1)[0]
                    if ',' in package:
                        continue
                    meta = command('dpkg-query', '-W', '-f=${binary:Package}\t${Version}\t${source:Package}\t${source:Version}', package).split('\t')
                    if len(meta) != 4:
                        continue
                    row.update(status='exact-system-match', package=meta[0], version=meta[1], source_package=meta[2], source_version=meta[3], matched_path=str(p))
                    copyright = Path('/usr/share/doc')/package.split(':')[0]/'copyright'
                    if copyright.is_file():
                        target = out/(package.replace(':','_')+'.copyright')
                        shutil.copyfile(copyright, target)
                        row['copyright_file'] = target.name
                    break
                if row['status'] != 'unresolved':
                    break
            if row['status'] == 'unresolved':
                if ('PySide6/' in item['path'] or 'shiboken6/' in item['path']) or name.startswith(('libpyside6','libshiboken6','libQt6')):
                    row['candidate_origin'] = 'custom Qt/PySide6 build; see source archives and configuration'
                elif 'libpython' in name or re.search(r'cpython-313',name):
                    row['candidate_origin'] = 'CPython; see Python strip audit and exact runtime version'
                elif item['path'] == 'ArenaPairing':
                    row['candidate_origin'] = 'PyInstaller bootloader; see build-dependencies'
            rows.append(row)
    write_json(out/'binary-origins.json', rows)


def find_print(spool, expected):
    """Find a complete, readable PDF received by the virtual printer."""
    for path in sorted(Path(spool).iterdir()):
        if not path.is_file() or path.is_symlink():
            continue
        with path.open('rb') as stream:
            if stream.read(5) != b'%PDF-':
                continue
        result = subprocess.run(['pdftotext', str(path), '-'], text=True,
                                capture_output=True, timeout=15)
        if result.returncode == 0 and expected in ' '.join(result.stdout.split()):
            return path
    return None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    subs = parser.add_subparsers(dest='action', required=True)
    for name in ('cups', 'origins'):
        p = subs.add_parser(name)
        p.add_argument('bundle'); p.add_argument('audit'); p.add_argument('output')
        if name == 'cups':
            p.add_argument('--reviewed', action='store_true')
    p = subs.add_parser('find-print')
    p.add_argument('spool'); p.add_argument('expected')
    args = parser.parse_args()
    if args.action == 'cups':
        prune_cups(args.bundle, args.audit, args.output, reviewed=args.reviewed)
    elif args.action == 'origins':
        package_evidence(args.bundle, args.audit, args.output)
    else:
        found = find_print(args.spool, args.expected)
        if found is not None:
            print(found)


if __name__ == '__main__':
    main()
