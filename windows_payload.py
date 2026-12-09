"""Fixed offline Windows bundle policy; not a license certification.

Filter PyInstaller's analysed TOCs by exact file name, not wildcard paths.
A retained PE importing a removed DLL blocks the build. Dynamic LoadLibrary
calls cannot be inferred from PE imports: packaged smoke/manual tests remain
necessary. Earlier experimental policies remain in Git history.
"""
from pathlib import Path, PureWindowsPath
import json
import re

EXCLUDED_NAMES = frozenset({
    'opengl32sw.dll',
    'qopensslbackend.dll', 'libssl-3-x64.dll', 'libcrypto-3-x64.dll',
    '_ssl.pyd', '_hashlib.pyd', 'libssl-3.dll', 'libcrypto-3.dll',
    'qt6network.dll', 'qtnetwork.pyd', 'qcertonlybackend.dll',
    'qschannelbackend.dll', 'qnetworklistmanager.dll', 'qtuiotouchplugin.dll',
})
EXCLUDED_MODULES = ('ssl', '_ssl', '_hashlib', 'PySide6.QtNetwork')


# Exact observed v0.29.6 files; validated Windows 10 exclusion.
REVIEWED_API_SETS = frozenset({
    'api-ms-win-core-console-l1-1-0.dll',
    'api-ms-win-core-datetime-l1-1-0.dll',
    'api-ms-win-core-debug-l1-1-0.dll',
    'api-ms-win-core-errorhandling-l1-1-0.dll',
    'api-ms-win-core-fibers-l1-1-0.dll',
    'api-ms-win-core-fibers-l1-1-1.dll',
    'api-ms-win-core-file-l1-1-0.dll',
    'api-ms-win-core-file-l1-2-0.dll',
    'api-ms-win-core-file-l2-1-0.dll',
    'api-ms-win-core-handle-l1-1-0.dll',
    'api-ms-win-core-heap-l1-1-0.dll',
    'api-ms-win-core-interlocked-l1-1-0.dll',
    'api-ms-win-core-kernel32-legacy-l1-1-1.dll',
    'api-ms-win-core-libraryloader-l1-1-0.dll',
    'api-ms-win-core-localization-l1-2-0.dll',
    'api-ms-win-core-memory-l1-1-0.dll',
    'api-ms-win-core-namedpipe-l1-1-0.dll',
    'api-ms-win-core-processenvironment-l1-1-0.dll',
    'api-ms-win-core-processthreads-l1-1-0.dll',
    'api-ms-win-core-processthreads-l1-1-1.dll',
    'api-ms-win-core-profile-l1-1-0.dll',
    'api-ms-win-core-rtlsupport-l1-1-0.dll',
    'api-ms-win-core-string-l1-1-0.dll',
    'api-ms-win-core-synch-l1-1-0.dll',
    'api-ms-win-core-synch-l1-2-0.dll',
    'api-ms-win-core-sysinfo-l1-1-0.dll',
    'api-ms-win-core-sysinfo-l1-2-0.dll',
    'api-ms-win-core-timezone-l1-1-0.dll',
    'api-ms-win-core-util-l1-1-0.dll',
})

def reviewed_api_set_name(path):
    return basename(path) in REVIEWED_API_SETS


def policy():
    """Return the tested v0.25.5 no-qt-network exclusion set."""
    return set(EXCLUDED_NAMES), list(EXCLUDED_MODULES)


def basename(path):
    return PureWindowsPath(str(path)).name.lower()


def vc_runtime_name(path):
    """Known Microsoft v14 C/C++ runtime DLL names, not Qt or Python DLLs."""
    return re.fullmatch(r'(?:msvcp140(?:_[a-z0-9_]+)?|vcruntime140(?:_[a-z0-9_]+)?|'
                        r'concrt140|vccorlib140|vcomp140)\.dll', basename(path)) is not None


def system_runtime_name(path):
    """Windows 10/11 system CRT and separately installed Microsoft v14 runtime."""
    name = basename(path)
    return (vc_runtime_name(name) or name in {'ucrtbase.dll', 'msvcrt.dll', 'msvcp_win.dll'}
            or re.fullmatch(r'api-ms-win-crt-[a-z0-9-]+\.dll', name) is not None
            or reviewed_api_set_name(name))


def minimum_vc_runtime(report, reader=None):
    """Conservative minimum: highest file version of collected v14 runtime DLLs.

    These DLLs are excluded from the payload, not from the PE dependency graph.
    A new toolchain can require revisiting this proxy; Windows tests remain required.
    """
    if reader is None:
        from export_build_audit import pe_metadata
        reader = pe_metadata
    data = json.loads(Path(report).read_text(encoding='utf-8'))
    versions = []
    for row in data['removed']:
        if not vc_runtime_name(row['destination']):
            continue
        version = reader(row['source']).get('file_version', '')
        if not re.fullmatch(r'14\.\d+\.\d+\.\d+', version):
            raise RuntimeError(f"Unknown v14 runtime version: {row['source']} ({version})")
        parts = tuple(map(int, version.split('.')))
        if any(part > 65535 for part in parts):
            raise RuntimeError(f'Invalid v14 runtime file version: {version}')
        versions.append(parts)
    if not versions:
        raise RuntimeError('No v14 runtime version evidence; review the Windows prerequisites')
    return '.'.join(map(str, max(versions)))


def pe_imports(path):
    """Return direct and delay-load PE imports (not runtime dynamic loads)."""
    import pefile
    with pefile.PE(str(path), fast_load=True) as pe:
        pe.parse_data_directories(directories=[pefile.DIRECTORY_ENTRY[n] for n in (
            'IMAGE_DIRECTORY_ENTRY_IMPORT', 'IMAGE_DIRECTORY_ENTRY_DELAY_IMPORT')])
        return {
            key: sorted({entry.dll.decode('ascii', 'replace').lower() for entry in getattr(pe, attr, [])})
            for key, attr in [('imports', 'DIRECTORY_ENTRY_IMPORT'), ('delay_imports', 'DIRECTORY_ENTRY_DELAY_IMPORT')]
        }


def check_imports(entries, excluded, reader=pe_imports):
    """Return dependency evidence; fail closed if an excluded DLL is imported."""
    result = {}
    errors = []
    for dest, source, kind in entries:
        if Path(dest).suffix.lower() not in ('.exe', '.dll', '.pyd'):
            continue
        try:
            imports = reader(source)
        except Exception as exc:
            errors.append(f'{dest}: PE scan failed: {exc}')
            continue
        result[dest] = imports
        for key, values in imports.items():
            for name in sorted(set(map(basename, values)) & excluded):
                errors.append(f'{dest}: {key} references excluded {name}')
    if errors:
        raise RuntimeError('\n'.join(errors))
    return result


def filter_analysis(binaries, datas, report, reader=pe_imports):
    excluded, modules = policy()
    removed = []
    kept = []
    for entries in (binaries, datas):
        filtered = []
        for entry in entries:
            dest, source, kind = entry
            row = {'destination': str(dest), 'source': str(source), 'type': str(kind)}
            if basename(dest) in excluded or system_runtime_name(dest):
                row['reason'] = 'external-system-runtime' if system_runtime_name(dest) else 'offline-policy'
                row['bytes_before_packaging'] = Path(source).stat().st_size
                removed.append(row)
            else:
                filtered.append(entry)
                kept.append(row)
        entries[:] = filtered
    evidence = {'policy': 'offline-windows', 'excluded_names': sorted(excluded),
                'excluded_python_modules': modules, 'external_system_runtime_policy': True,
                'removed': removed, 'retained': kept}
    # Write even if validation fails, for troubleshooting on CI.
    report = Path(report)
    report.parent.mkdir(parents=True, exist_ok=True)
    report.write_text(json.dumps(evidence, indent=2) + '\n', encoding='utf-8')
    evidence['retained_pe_imports'] = check_imports(binaries + datas, excluded, reader)
    report.write_text(json.dumps(evidence, indent=2) + '\n', encoding='utf-8')
    return evidence


def verify_bundle(bundle, reader=pe_imports):
    excluded, _ = policy()
    bundle = Path(bundle)
    entries = [(p.relative_to(bundle).as_posix(), str(p), 'BINARY')
               for p in sorted(bundle.rglob('*')) if p.is_file()]
    if not entries:
        raise RuntimeError('Empty Windows bundle')
    unexpected = [dest for dest, _, _ in entries if basename(dest) in excluded or system_runtime_name(dest)]
    if unexpected:
        raise RuntimeError(f'Excluded files still packaged: {unexpected}')
    return check_imports(entries, excluded, reader)
