"""Append a verified AppImage payload to a new runtime without repacking it."""
import argparse
import hashlib
from pathlib import Path
import struct
import subprocess


def digest(data):
    return hashlib.sha256(data).hexdigest()


def combine(original, runtime, output):
    original, runtime, output = map(Path, (original, runtime, output))
    if output.exists():
        raise ValueError('Refusing to overwrite an existing file')
    old, new = original.read_bytes(), runtime.read_bytes()
    for blob in (old, new):
        if blob[:4] != b'\x7fELF' or blob[8:11] != b'AI\x02' or blob[4:6] != b'\x02\x01':
            raise ValueError('Expected little-endian ELF64 type 2 AppImage runtime')
        if struct.unpack_from('<H', blob, 18)[0] != 62:
            raise ValueError('Expected x86-64 runtime')
    offset = int(subprocess.check_output([str(original.resolve()), '--appimage-offset'], timeout=10))
    if not 0 < offset < len(old) or old[offset:offset+4] != b'hsqs':
        raise ValueError('Missing SquashFS at reported offset')
    payload = old[offset:]
    output.write_bytes(new + payload)
    output.chmod(0o755)
    try:
        actual = int(subprocess.check_output([str(output.resolve()), '--appimage-offset'], timeout=10))
        if actual != len(new) or output.read_bytes()[actual:] != payload:
            raise ValueError('Replacement runtime offset or payload mismatch')
    except BaseException:
        output.unlink()
        raise
    print(f'Original runtime offset: {offset}\nReplacement runtime offset: {actual}\nPayload SHA256: {digest(payload)}\nAppImage SHA256: {digest(new + payload)}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('original', 'runtime', 'output'):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    combine(args.original, args.runtime, args.output)
