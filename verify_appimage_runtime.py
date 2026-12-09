"""Verify the packaged type-2 runtime, allowing only the reserved MD5 field."""
import argparse
from pathlib import Path
import struct
import subprocess


def md5_section(blob):
    if len(blob) < 64 or blob[:6] != b'\x7fELF\x02\x01' or blob[8:11] != b'AI\x02':
        raise ValueError('Expected little-endian ELF64 type 2 runtime')
    if struct.unpack_from('<H', blob, 18)[0] != 62:
        raise ValueError('Expected x86-64 runtime')
    shoff = struct.unpack_from('<Q', blob, 40)[0]
    entsize, count, strings = struct.unpack_from('<HHH', blob, 58)
    if entsize != 64 or not 0 < strings < count or shoff < 64 or shoff + count*64 > len(blob):
        raise ValueError('Invalid ELF section table')
    sections = [struct.unpack_from('<IIQQQQIIQQ', blob, shoff + i*64) for i in range(count)]
    names = sections[strings]
    if names[1] != 3 or names[4] + names[5] > len(blob):
        raise ValueError('Invalid ELF section names')
    table = blob[names[4]:names[4]+names[5]]
    matches = []
    for section in sections:
        name = section[0]
        if name >= len(table):
            raise ValueError('Invalid ELF section name offset')
        if table[name:].split(b'\0', 1)[0] == b'.digest_md5':
            matches.append(section)
    if len(matches) != 1:
        raise ValueError('Expected one .digest_md5 section')
    _, kind, flags, _, offset, size, *_ = matches[0]
    if kind != 1 or flags & 4 or size != 16 or offset < 64 or offset+size > shoff:
        raise ValueError('Unexpected .digest_md5 section layout')
    return offset


def verify(image, runtime):
    image, runtime = map(Path, (image, runtime))
    expected = runtime.read_bytes()
    start = md5_section(expected)
    end = start+16
    with image.open('rb') as stream:
        actual = stream.read(len(expected))
        if (len(actual) != len(expected) or actual[:start] != expected[:start]
                or actual[end:] != expected[end:] or stream.read(4) != b'hsqs'):
            raise ValueError('AppImage runtime bytes or SquashFS offset mismatch outside .digest_md5')
    offset = int(subprocess.check_output([str(image.resolve()), '--appimage-offset'], timeout=10))
    if offset != len(expected):
        raise ValueError('Runtime-reported SquashFS offset mismatch')
    print(f'Runtime verified; SquashFS offset {offset}; only .digest_md5 may differ '
          f'(offset {start:#x}, {expected[start:end].hex()} -> {actual[start:end].hex()})')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('image', type=Path)
    parser.add_argument('runtime', type=Path)
    args = parser.parse_args()
    verify(args.image, args.runtime)
