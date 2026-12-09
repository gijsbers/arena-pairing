"""Remove debug sections only from bundled CPython ELF objects (not Qt)."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile


def inspect(path, *args):
    return subprocess.check_output(['readelf', *args, str(path)],
                                   env=dict(os.environ, LC_ALL='C'), timeout=30)


def digest(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def has_debug(path):
    return any(b'.debug_' in line or b'.zdebug_' in line
               for line in inspect(path, '-SW').splitlines())


def strip_python(bundle, report, python_version):
    root = Path(bundle).resolve(strict=True)
    internal = root/'_internal'
    runtime = internal/f'libpython{python_version}.so.1.0'
    extensions = internal/f'python{python_version}'/'lib-dynload'
    if not runtime.is_file() or not extensions.is_dir():
        raise RuntimeError('Expected CPython runtime or extensions missing')
    candidates = [runtime, *sorted(extensions.glob('*.so'))]
    records = []
    for path in candidates:
        if path.is_symlink() or not path.is_file() or not path.resolve().is_relative_to(root):
            raise RuntimeError(f'Unexpected CPython file: {path}')
        with path.open('rb') as f:
            if f.read(4) != b'\x7fELF':
                raise RuntimeError(f'Not an ELF file: {path}')
        before = path.stat().st_size
        old_hash = digest(path)
        changed = has_debug(path)
        if changed:
            # Work on a private copy; never change the source Python installation.
            with tempfile.TemporaryDirectory(dir=path.parent) as temp:
                copy = Path(temp)/path.name
                shutil.copy2(path, copy)
                original = inspect(path, '--dyn-syms', '-W')
                dynamic = inspect(path, '-dW')
                subprocess.run(['strip', '--strip-debug', str(copy)], check=True, timeout=30)
                if (has_debug(copy) or inspect(copy, '--dyn-syms', '-W') != original
                        or inspect(copy, '-dW') != dynamic or copy.stat().st_size > before):
                    raise RuntimeError(f'Unexpected ELF change: {path}')
                os.replace(copy, path)
        records.append(dict(path=path.relative_to(root).as_posix(),
                            before_bytes=before, after_bytes=path.stat().st_size,
                            before_sha256=old_hash, after_sha256=digest(path),
                            debug_removed=changed))
    result = dict(files=records, removed_bytes=sum(r['before_bytes']-r['after_bytes'] for r in records))
    Path(report).write_text(json.dumps(result, indent=2)+'\n', encoding='utf-8')
    print(f'CPython debug stripping: {result["removed_bytes"]} bytes removed')
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('bundle', type=Path)
    parser.add_argument('report', type=Path)
    parser.add_argument('python_version')
    strip_python(**vars(parser.parse_args()))
