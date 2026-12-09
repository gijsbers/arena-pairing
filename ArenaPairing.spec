# Windows onedir build; fixed offline distribution.
import sys
from pathlib import Path

root = Path(SPECPATH)
sys.path.insert(0, str(root))
from windows_payload import policy, filter_analysis

_, excluded_modules = policy()
a = Analysis(
    [str(root / 'main.py')], pathex=[str(root)], binaries=[],
    datas=[(str(root / 'assets' / 'arena.png'), 'assets')],
    hiddenimports=[], hookspath=[], hooksconfig={}, runtime_hooks=[],
    excludes=excluded_modules, noarchive=False, optimize=0,
)
filter_analysis(a.binaries, a.datas, root / 'build' / 'packaging-policy.json')
pyz = PYZ(a.pure)
exe = EXE(pyz, a.scripts, [], exclude_binaries=True, name='ArenaPairing',
          debug=False, bootloader_ignore_signals=False, strip=False, upx=True,
          console=False, icon=[str(root / 'assets' / 'arena.ico')])
coll = COLLECT(exe, a.binaries, a.datas, strip=False, upx=True,
               upx_exclude=[], name='ArenaPairing')
