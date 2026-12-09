"""Inventory and inspect an *own, trusted* PyInstaller Linux onedir bundle.

No dependency exclusions are applied. ldd is used only on binaries produced
by our build, never on a downloaded or untrusted executable.
"""
import argparse
import csv
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess


def run_tool(args, env):
    p = subprocess.run(args, env=env, text=True, errors='replace',
                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=30)
    return p.returncode, p.stdout


def glibc_needs(text):
    """Only version *requirements*, not versions a library provides."""
    needs = False
    versions = set()
    for line in text.splitlines():
        if line.startswith('Version '):
            needs = line.startswith('Version needs section')
        if needs:
            versions.update(re.findall(r'\bName: GLIBC_(\d+(?:\.\d+)+)\b', line))
    return sorted(versions, key=lambda x: tuple(map(int, x.split('.'))))


def ldd_dependencies(text, root):
    """Return resolved dependencies and missing SONAMEs from the loader."""
    resolved, missing = {}, []
    for line in text.splitlines():
        line = line.strip()
        if '=>' in line:
            name, target = (part.strip() for part in line.split('=>', 1))
            if target == 'not found':
                missing.append(name)
                continue
        elif line.startswith('/'):
            target = line
            name = Path(line.split(' (', 1)[0]).name
        else:
            continue
        path = target.split(' (', 1)[0].strip()
        if path.startswith('/'):
            resolved[name] = {'path': path, 'bundled': Path(path).resolve().is_relative_to(root)}
    return resolved, sorted(set(missing))


def audit(bundle, output):
    root = Path(bundle).resolve(strict=True)
    output = Path(output).resolve()
    if output.is_relative_to(root):
        raise ValueError('Audit output must be outside the bundle')
    output.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ, LC_ALL='C', LD_LIBRARY_PATH=str(root/'_internal'))
    env.pop('LD_PRELOAD', None)
    env.pop('LD_AUDIT', None)
    rows, binaries, external, errors = [], [], set(), []
    versions = set()
    for path in sorted(root.rglob('*')):
        rel = path.relative_to(root).as_posix()
        if path.is_symlink():
            target = os.readlink(path)
            if Path(target).is_absolute() or not path.resolve().is_relative_to(root) or not path.exists():
                errors.append(f'Invalid bundle symlink: {rel} -> {target}')
            rows.append((rel, 'symlink', 0, '', target))
            continue
        if path.is_dir():
            continue
        if not path.is_file():
            errors.append(f'Unsupported file type: {rel}')
            continue
        with path.open('rb') as f:
            elf = f.read(4) == b'\x7fELF'
            f.seek(0)
            sha = hashlib.file_digest(f, 'sha256').hexdigest()
        rows.append((rel, 'elf' if elf else 'file', path.stat().st_size, sha, ''))
        if not elf:
            continue
        rc, details = run_tool(['readelf', '-h', '-d', '-V', '-W', str(path)], env)
        ldrc, deps = run_tool(['ldd', str(path)], env)
        required = glibc_needs(details)
        versions.update(required)
        resolved, missing = ldd_dependencies(deps, root)
        external.update(name for name, info in resolved.items() if not info['bundled'])
        if rc or 'Advanced Micro Devices X86-64' not in details or 'ELF64' not in details:
            errors.append(f'ELF inspection or architecture failure: {rel}')
        if ldrc or missing:
            errors.append(f'Loader inspection failure: {rel}: {", ".join(missing) or deps.strip()}')
        binaries.append({'path': rel, 'glibc_required': required, 'dependencies': resolved,
                         'missing': missing, 'readelf': details, 'ldd': deps})
    if not any(row[0] == 'ArenaPairing' and row[1] == 'elf' for row in rows):
        errors.append('Missing ELF application executable')
    with (output/'bundle-inventory.csv').open('w', encoding='utf-8', newline='') as f:
        writer = csv.writer(f, lineterminator='\n')
        writer.writerow(('path', 'type', 'bytes', 'sha256', 'symlink_target'))
        writer.writerows(rows)
    (output/'elf-dependencies.json').write_text(json.dumps(binaries, indent=2)+'\n', encoding='utf-8')
    maximum = max(versions, key=lambda x: tuple(map(int, x.split('.'))), default=None)
    summary = {'files': sum(r[1] != 'symlink' for r in rows), 'symlinks': sum(r[1] == 'symlink' for r in rows),
               'bytes': sum(r[2] for r in rows), 'elf_files': len(binaries),
               'maximum_observed_glibc_requirement': maximum,
               'external_sonames': sorted(external), 'errors': errors}
    (output/'summary.json').write_text(json.dumps(summary, indent=2)+'\n', encoding='utf-8')
    print(json.dumps(summary, indent=2))
    if errors:
        raise RuntimeError('Linux dependency audit failed; see summary.json')
    return summary


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('bundle', type=Path)
    parser.add_argument('output', type=Path)
    audit(**vars(parser.parse_args()))
