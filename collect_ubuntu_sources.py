#!/usr/bin/env python3
"""Download exact Ubuntu source packages using authenticated APT indexes.
Run on Ubuntu 22.04 with official jammy deb-src repositories enabled.
No automatic substitution of newer versions, no build, no installation.
"""
import argparse
import csv
import hashlib
import json
import pathlib
import re
import subprocess
import sys
import shutil



def verify_dsc(directory, package, version):
    descriptors = list(directory.glob('*.dsc'))
    if len(descriptors) != 1:
        raise ValueError('Expected exactly one .dsc')
    lines = descriptors[0].read_text(encoding='utf-8').splitlines()
    fields = {}
    current = None
    for line in lines:
        if line.startswith('-----BEGIN PGP SIGNATURE-----'):
            break
        if line.startswith(' ') and current:
            fields[current].append(line.strip())
        elif re.match(r'^[A-Za-z0-9-]+:', line):
            current, value = line.split(':', 1)
            fields[current] = [value.strip()]
        else:
            current = None
    if fields.get('Source') != [package] or fields.get('Version') != [version]:
        raise ValueError('Source name/version mismatch')
    records = [line for line in fields.get('Checksums-Sha256', []) if line]
    if not records:
        raise ValueError('No SHA-256 file records in .dsc')
    for record in records:
        digest, size, name = record.split()
        if pathlib.Path(name).name != name or name in ('.', '..'):
            raise ValueError('Unsafe source filename')
        path = directory / name
        if path.stat().st_size != int(size):
            raise ValueError(f'Size mismatch: {name}')
        with path.open('rb') as stream:
            h = hashlib.sha256()
            for block in iter(lambda: stream.read(1024 * 1024), b''):
                h.update(block)
        if h.hexdigest() != digest:
            raise ValueError(f'SHA-256 mismatch: {name}')


def origin_manifest(origins, destination):
    """Use exact-byte matches of this build, not a historical package list."""
    rows = json.loads(origins.read_text(encoding='utf-8'))
    pairs = set()
    for row in rows:
        if row['status'] == 'exact-system-match':
            package, version = row['source_package'], row['source_version']
            if not package or not version:
                raise ValueError(f"Missing source identity: {row['path']}")
            pairs.add((package, version))
        elif not row.get('candidate_origin'):
            raise ValueError(f"Unclassified native file: {row['path']}")
    if not pairs:
        raise ValueError('No exact system package matches')
    with destination.open('w', encoding='utf-8', newline='') as stream:
        writer = csv.writer(stream, lineterminator='\n')
        writer.writerow(['source_package', 'source_version'])
        writer.writerows(sorted(pairs))
    return pairs


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('manifest', type=pathlib.Path)
    parser.add_argument('output', type=pathlib.Path)
    parser.add_argument('--package', action='append', default=[],
                        help='Collect only this named package (repeatable)')
    parser.add_argument('--source-list', type=pathlib.Path,
                        help='Use only this authenticated APT source list')
    parser.add_argument('--origins-json', type=pathlib.Path, help='Generate manifest from current binary origins first')
    parser.add_argument('--fallback-launchpad', action='store_true', help='Use exact Launchpad retrieval if authenticated APT fails')
    parser.add_argument('--launchpad', action='store_true',
                        help='Retrieve exact historical versions with Ubuntu pull-lp-source; signature review remains pending')
    args = parser.parse_args()
    if args.origins_json:
        origin_manifest(args.origins_json, args.manifest)
    with args.manifest.open(encoding='utf-8', newline='') as stream:
        pairs = sorted({(r['source_package'], r['source_version']) for r in csv.DictReader(stream)})
    if args.package:
        missing = set(args.package) - {package for package, _ in pairs}
        if missing:
            parser.error('Unknown source package(s): ' + ', '.join(sorted(missing)))
        pairs = [(p, v) for p, v in pairs if p in args.package]
    apt_options = ['-o', 'APT::Get::AllowUnauthenticated=false']
    if args.source_list:
        apt_options += ['-o', f'Dir::Etc::sourcelist={args.source_list.resolve()}',
                        '-o', 'Dir::Etc::sourceparts=-']
    out = args.output.resolve()
    out.mkdir(parents=True, exist_ok=False)
    if args.origins_json:
        shutil.copyfile(args.manifest, out / 'current-ubuntu-sources.csv')
        shutil.copyfile(args.origins_json, out / 'binary-origins.json')
    results = []
    for package, version in pairs:
        if not re.fullmatch(r'[a-z0-9][a-z0-9+.-]*', package) or not re.fullmatch(r'[A-Za-z0-9.+:~_-]+', version):
            raise ValueError('Invalid source package or version')
        dest = out / (package + '_' + version.replace(':', '_epoch_'))
        dest.mkdir()
        print(f'{package}={version}', flush=True)
        launchpad_command = ['pull-lp-source', '--download-only', '--verbose', '--no-conf',
                             '--mirror', 'https://archive.ubuntu.com/ubuntu',
                             '--mirror', 'https://security.ubuntu.com/ubuntu', package, version]
        apt_command = ['apt-get', *apt_options, 'source', '--download-only', package + '=' + version]
        commands = [(args.launchpad, launchpad_command if args.launchpad else apt_command)]
        if args.fallback_launchpad and not args.launchpad:
            commands.append((True, launchpad_command))
        for index, (launchpad, command) in enumerate(commands):
            if index:
                # Never mix partial files from the unsuccessful first retrieval.
                for path in dest.iterdir():
                    if path.name != 'download.log':
                        if path.is_dir() and not path.is_symlink():
                            shutil.rmtree(path)
                        else:
                            path.unlink()
            try:
                with (dest / 'download.log').open('a', encoding='utf-8') as log:
                    log.write('Command: ' + repr(command) + '\n')
                    log.flush()
                    subprocess.run(command, cwd=dest, stdout=log, stderr=subprocess.STDOUT, check=True, timeout=600)
                verify_dsc(dest, package, version)
                status, detail = ('launchpad-checksummed-review-pending',
                                  'Exact .dsc and payload SHA-256 verified; independent archive/signature review pending') if launchpad else ('downloaded-and-checksummed', '')
                break
            except (OSError, ValueError, subprocess.SubprocessError) as exc:
                status, detail = 'FAILED', str(exc)
                with (dest / 'download.log').open('a', encoding='utf-8') as log:
                    log.write(f'Failed: {exc}\n')
        results.append((package, version, status, detail))
    with (out / 'results.csv').open('w', encoding='utf-8', newline='') as stream:
        writer = csv.writer(stream, lineterminator='\n')
        writer.writerow(['source_package', 'source_version', 'status', 'detail'])
        writer.writerows(results)
    with (out / 'SHA256SUMS.txt').open('w', encoding='utf-8') as stream:
        for path in sorted(out.rglob('*')):
            if not path.is_file() or path.name == 'SHA256SUMS.txt':
                continue
            h = hashlib.sha256()
            with path.open('rb') as source:
                for block in iter(lambda: source.read(1024 * 1024), b''):
                    h.update(block)
            stream.write(f'{h.hexdigest()}  {path.relative_to(out).as_posix()}\n')
    success = sum(r[2] != 'FAILED' for r in results)
    print(f'{success}/{len(results)} source packages downloaded and checksummed')
    return 0 if success == len(results) else 1


if __name__ == '__main__':
    sys.exit(main())
