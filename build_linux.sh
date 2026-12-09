#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
PYTHON=${PYTHON:-.venv_minimal/bin/python}
PROFILE=b-combined
EXPERIMENT=system-cups
# The only production Linux configuration is the validated custom size/LTO Qt.
test "${QT_OPTIMIZATION:-}" = size-lto || { echo 'Size-LTO Qt build required' >&2; exit 1; }
test -z "${LINUX_PROFILE:-}" || { echo 'LINUX_PROFILE is retired; use the fixed production build' >&2; exit 1; }
test "$(uname -s)" = Linux && test "$(uname -m)" = x86_64 || { echo 'Linux x86-64 build required' >&2; exit 1; }
test -f LICENSE || { echo 'Copy the repository GPL v3 LICENSE here first.' >&2; exit 1; }
for tool in readelf strip ldd xvfb-run xauth timeout tar sha256sum git curl; do command -v "$tool" >/dev/null; done
if [[ -n $(git status --porcelain --untracked-files=normal) ]]; then
    echo 'Build from a clean Git checkout for exact source provenance.' >&2; exit 1
fi
mkdir -p build/linux-audit
: > build/linux-audit/smoke-tests.txt
# Do not let pip silently replace custom Qt/PySide6 with official wheels.
"$PYTHON" -m pip install pyinstaller==6.22.3
"$PYTHON" -m pip uninstall --yes numpy
"$PYTHON" -c 'import importlib.util; assert importlib.util.find_spec("numpy") is None, "NumPy still present in custom runtime environment"'
# Require the recorded custom Qt build before packaging.
grep -Eq '^QT_FEATURE_optimize_size:INTERNAL=ON$' build/custom-qt/qtbase-build/CMakeCache.txt
grep -Eq '^QT_FEATURE_ltcg:INTERNAL=ON$' build/custom-qt/qtbase-build/CMakeCache.txt
"$PYTHON" -m pip check
"$PYTHON" -c 'from PySide6.QtWidgets import QApplication; import PyInstaller'
version=$("$PYTHON" -B -c 'from product import VERSION; print(VERSION)')
# Headless tests must actually have Qt available; never silently skip the GUI suite.
QT_QPA_PLATFORM=offscreen timeout -k 5s 300s "$PYTHON" -m unittest -v 2>&1 | tee build/linux-audit/unittest.txt
"$PYTHON" -m PyInstaller --clean --noconfirm --onedir --name ArenaPairing --add-data 'assets/arena.png:assets' main.py
bundle=dist/ArenaPairing
"$PYTHON" verify_matching_payload.py build/ArenaPairing/Analysis-00.toc
"$PYTHON" - "$bundle" <<'PY_NUMPY'
from pathlib import Path
import sys
unexpected = [str(p) for p in Path(sys.argv[1]).rglob('*')
              if p.name.lower().startswith(('numpy', 'libscipy_openblas'))]
if unexpected:
    raise SystemExit(f'Unexpected NumPy payload: {unexpected}')
PY_NUMPY
program="$PWD/$bundle/ArenaPairing"
# Copy PyInstaller analysis before pruning/smoke tests so failures retain evidence.
cp build/ArenaPairing/Analysis-00.toc build/ArenaPairing/xref-ArenaPairing.html build/ArenaPairing/warn-ArenaPairing.txt build/linux-audit/
# Record pruning decisions and block any direct ELF import of a removed SONAME.
"$PYTHON" linux_profiles.py "$bundle" "$PROFILE" build/linux-audit/profile.json
# Validated CPython debug stripping, transitives, then exact reviewed CUPS selection.
python_minor=$("$PYTHON" -c 'import sys; print(f"{sys.version_info.major}.{sys.version_info.minor}")')
"$PYTHON" linux_python_strip.py "$bundle" build/linux-audit/python-strip.json "$python_minor"
"$PYTHON" linux_profiles.py "$bundle" d-pruned build/linux-audit/transitive-prune.json
"$PYTHON" linux_audit.py "$bundle" build/linux-audit/pre-cups
"$PYTHON" linux_research.py cups "$bundle" build/linux-audit/pre-cups/elf-dependencies.json build/linux-audit/cups-prune.json --reviewed
# Test without development-environment Qt plugin paths or library overrides.
for platform in offscreen xcb; do
    args=(env -u LD_LIBRARY_PATH -u LD_PRELOAD -u LD_AUDIT -u QT_PLUGIN_PATH -u QT_QPA_PLATFORM_PLUGIN_PATH -u PYTHONPATH "QT_QPA_PLATFORM=$platform" timeout -k 5s 60s "$program" --smoke-test)
    if [[ $platform == xcb ]]; then xvfb-run -a "${args[@]}"; else "${args[@]}"; fi
    echo "Arena $platform smoke test passed" | tee -a build/linux-audit/smoke-tests.txt
done
cp LICENSE "$bundle/LICENSE"
# Some Linux Python installations omit the license from sys.base_prefix.
# Record the matching official CPython license as fallback evidence.
python_version=$("$PYTHON" -c 'import sys; print(".".join(map(str, sys.version_info[:3])))')
license_url="https://raw.githubusercontent.com/python/cpython/v${python_version}/LICENSE"
curl --fail --silent --show-error --location --proto '=https' --proto-redir '=https' --max-time 60 "$license_url" -o build/linux-audit/CPython-LICENSE.txt
grep -q 'PYTHON SOFTWARE FOUNDATION LICENSE' build/linux-audit/CPython-LICENSE.txt
printf '%s\n' "$license_url" > build/linux-audit/CPython-license-source.txt
"$PYTHON" collect_notices.py "$bundle/ThirdPartyNotices" --qt-upstream --python-license build/linux-audit/CPython-LICENSE.txt --custom-qt --source-archive-dir build/custom-qt/downloads
"$PYTHON" -m pip freeze > "$bundle/ThirdPartyNotices/build-dependencies.txt"
{
    printf 'Arena Pairing %s\n' "$version"
    printf 'Linux profile: %s\n' "$EXPERIMENT"
    printf 'Base exclusion profile: %s\n' "$PROFILE"
    printf 'Qt optimization: %s\n' "${QT_OPTIMIZATION:-baseline}"
    printf 'Source commit: %s\n' "$(git rev-parse HEAD)"
    "$PYTHON" --version
    uname -sm
    ldd --version | sed -n '1p'
    cat /etc/os-release
    printf 'Distribution: Linux x86-64 AppImage candidate payload (not a public release)\n'
} > "$bundle/BUILD-INFO.txt"
cp "$bundle/BUILD-INFO.txt" build/linux-audit/
cp "$bundle/ThirdPartyNotices/build-dependencies.txt" build/linux-audit/
"$PYTHON" linux_audit.py "$bundle" build/linux-audit
# A successful run must not rely on an external Qt installation (including the
# custom build prefix). Keep the audit even if this stricter check fails.
"$PYTHON" - <<'PY_CHECK'
import json
from pathlib import Path
summary = json.loads(Path('build/linux-audit/summary.json').read_text())
external = [n for n in summary['external_sonames']
            if n.startswith(('libQt6', 'libpyside6', 'libshiboken6'))]
if external:
    raise SystemExit(f'External Qt or binding libraries: {external}')
PY_CHECK
"$PYTHON" linux_research.py origins "$bundle" build/linux-audit/bundle-inventory.csv build/linux-audit/system-origins
"$PYTHON" -c "from pathlib import Path; from collect_ubuntu_sources import origin_manifest; origin_manifest(Path('build/linux-audit/system-origins/binary-origins.json'), Path('build/linux-audit/current-ubuntu-sources.csv'))"
# Preserve exact system origins and notices with the final binaries.
cp -a build/linux-audit/system-origins "$bundle/ThirdPartyNotices/"
cp build/linux-audit/current-ubuntu-sources.csv "$bundle/ThirdPartyNotices/system-origins/"
"$PYTHON" linux_audit.py "$bundle" build/linux-audit
mkdir -p dist/linux-test
archive="ArenaPairing-v${version}-Linux-x86_64-system-cups-test-bundle.tar.gz"
# Internal CI transport preserves executable bits and PyInstaller symlinks.
# Only an AppImage will be published as a Linux binary release asset.
tar -czf "dist/linux-test/$archive" -C dist ArenaPairing
# Exact source snapshot for internal audit, not an extra public source archive.
git archive --format=zip --prefix="ArenaPairing-v${version}/" --output="dist/linux-test/ArenaPairing-v${version}-internal-source.zip" HEAD
tar -czf dist/linux-test/linux-distribution-audit.tar.gz -C build linux-audit
(cd dist/linux-test; sha256sum "$archive" "ArenaPairing-v${version}-internal-source.zip" linux-distribution-audit.tar.gz > SHA256SUMS.txt)
