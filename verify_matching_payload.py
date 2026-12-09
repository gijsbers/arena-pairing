"""Reject accidentally bundled full NetworkX (including pure Python in PYZ)."""
import ast
from pathlib import Path
import sys


def verify(path):
    toc = ast.literal_eval(Path(path).read_text(encoding='utf-8'))
    modules = set()
    def walk(item):
        if isinstance(item, (list, tuple)):
            if len(item) == 3 and all(isinstance(x, str) for x in item):
                name, _, kind = item
                if kind.startswith('PYMODULE'):
                    modules.add(name)
            for child in item:
                walk(child)
    walk(toc)
    if 'weighted_matching' not in modules:
        raise RuntimeError('Vendored matching module missing from PyInstaller analysis')
    unexpected = sorted(n for n in modules if n == 'networkx' or n.startswith('networkx.'))
    if unexpected:
        raise RuntimeError(f'Unexpected full NetworkX modules: {unexpected}')
    print('Matching payload audit passed: vendored module present, no NetworkX modules')


if __name__ == '__main__':
    verify(sys.argv[1])
