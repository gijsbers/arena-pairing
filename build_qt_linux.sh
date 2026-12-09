#!/usr/bin/env bash
# B1: build shared Qt and matching Python bindings from checksum-pinned sources.
# Run only in a dedicated Python environment, not the normal development venv.
set -euo pipefail
cd "$(dirname "$0")"
root=$PWD
PYTHON=$(command -v "${PYTHON:-python}")
PYTHON=$(realpath -s "$PYTHON")
work="$root/build/custom-qt"
logs="$root/build/linux-audit/custom-qt"
prefix="$work/install"
mkdir -p "$work/downloads" "$work/src" "$logs"
exec > >(tee "$logs/build-qt.txt") 2>&1
qt_options=()
cmake_options=()
case "${QT_OPTIMIZATION:-baseline}" in
    baseline) ;;
    size-lto)
        qt_options=(-optimize-size -ltcg)
        # Avoid concurrent memory-intensive link jobs on hosted runners.
        cmake_options=(-DCMAKE_JOB_POOLS=qt_link=1 -DCMAKE_JOB_POOL_LINK=qt_link)
        ;;
    *) echo 'Unknown Qt optimization' >&2; exit 1 ;;
esac
export CMAKE_BUILD_PARALLEL_LEVEL=${QT_BUILD_JOBS:-3}
export CCACHE_DIR="$root/build/ccache"
export CCACHE_MAXSIZE=1G
export CCACHE_BASEDIR="$root"
export CMAKE_GENERATOR=Ninja
export QT_LICENSE_AGREEMENT=confirm
# No official bindings may be present before the custom build.
"$PYTHON" -c 'import importlib.util; assert importlib.util.find_spec("PySide6") is None; assert importlib.util.find_spec("shiboken6") is None'
"$PYTHON" -m pip install setuptools wheel packaging ninja cmake
{ gcc --version; cmake --version; ninja --version; ccache --version; free -h; df -h "$work"; } > "$logs/toolchain.txt"
dpkg-query -W > "$logs/system-packages.txt"
"$PYTHON" - "$work/downloads" "$logs/source-archives.txt" <<'PY'
from pathlib import Path
import sys
from collect_notices import qt_source_urls, fetch_archive
folder, report = map(Path, sys.argv[1:])
with report.open('w') as f:
    for module in ('qtbase', 'qtsvg', 'qtimageformats', 'pyside-setup'):
        url = qt_source_urls()[module]
        path, digest = fetch_archive(module, url, folder)
        print(digest, url, file=f, flush=True)
PY
for module in qtbase qtsvg qtimageformats pyside-setup; do
    mkdir -p "$work/src/$module"
    tar -xf "$work/downloads/$module-everywhere-src-6.11.3.tar.xz" -C "$work/src/$module" --strip-components=1
done
# Qt's documented libclang toolchain, used at build time only.
clang_archive=libclang-release_20.1.3-based-linux-Rhel8.8-gcc10.3-x86_64.7z
clang_url="https://download.qt.io/development_releases/prebuilt/libclang/$clang_archive"
clang_sha=9e8a4d1d498ddff830e817f0fe328b2d8e9ec0dad34745edc2a3ed66c04c3d2b
curl -fSL --proto '=https' --proto-redir '=https' --retry 3 --max-time 1200 "$clang_url" -o "$work/downloads/$clang_archive"
(cd "$work/downloads"; printf '%s  %s\n' "$clang_sha" "$clang_archive" | sha256sum -c -)
printf '%s %s\n' "$clang_sha" "$clang_url" >> "$logs/source-archives.txt"
mkdir -p "$work/clang"
7z x -y "-o$work/clang" "$work/downloads/$clang_archive" > "$logs/clang-extract.txt"
clang_config=$(find "$work/clang" -name ClangConfig.cmake -print -quit)
test -n "$clang_config"
export LLVM_INSTALL_DIR="$(realpath "$(dirname "$clang_config")/../../..")"
export PATH="$LLVM_INSTALL_DIR/bin:$prefix/bin:$PATH"
export CMAKE_PREFIX_PATH="$prefix:$LLVM_INSTALL_DIR"
# Keep Qt shared, QtNetwork, OpenGL, CUPS and the normal desktop platform features.
# ICU is the deliberately disabled QtBase feature in this first experiment.
mkdir -p "$work/qtbase-build"
cd "$work/qtbase-build"
"$work/src/qtbase/configure" -prefix "$prefix" -opensource -confirm-license -release -shared \
    -no-icu -xcb -cups -nomake examples -nomake tests "${qt_options[@]}" -- \
    "${cmake_options[@]}" \
    -DCMAKE_C_COMPILER_LAUNCHER=ccache -DCMAKE_CXX_COMPILER_LAUNCHER=ccache 2>&1 | tee "$logs/qtbase-configure.txt"
if [[ ${QT_OPTIMIZATION:-baseline} == size-lto ]]; then
    grep -Eq '^QT_FEATURE_optimize_size:INTERNAL=ON$' CMakeCache.txt
    grep -Eq '^QT_FEATURE_ltcg:INTERNAL=ON$' CMakeCache.txt
fi
cmake --build . 2>&1 | tee "$logs/qtbase-compile.txt"
cmake --install . > "$logs/qtbase-install.txt"
readelf -d "$prefix/lib/libQt6Core.so.6" > "$logs/qtcore-dynamic.txt"
if grep -E 'NEEDED.*libicu' "$logs/qtcore-dynamic.txt"; then exit 1; fi
for module in qtsvg qtimageformats; do
    mkdir -p "$work/$module-build"
    cd "$work/$module-build"
    "$prefix/bin/qt-configure-module" "$work/src/$module" -- \
        -DQT_BUILD_EXAMPLES=OFF -DQT_BUILD_TESTS=OFF "${cmake_options[@]}" \
        -DCMAKE_C_COMPILER_LAUNCHER=ccache -DCMAKE_CXX_COMPILER_LAUNCHER=ccache 2>&1 | tee "$logs/$module-configure.txt"
    cmake --build . 2>&1 | tee "$logs/$module-compile.txt"
    cmake --install . > "$logs/$module-install.txt"
done
# Qt 6.11 contains the Wayland client in qtbase. Record actual plugins instead
# of assuming configure found everything. A missing plugin is not release-ready.
find "$prefix/plugins" -type f | sort > "$logs/qt-plugins.txt"
find "$prefix/plugins/platforms" -name 'libqxcb.so' | grep -q .
find "$prefix/plugins/printsupport" -name 'libcupsprintersupport.so' | grep -q .
# Build matching Shiboken and PySide together. This builds the bindings, not
# replacements for the official binary wheel's C++ libraries.
# Qt Assistant and other optional developer tools are not part of this Qt build.
# QtTest is needed by the source GUI tests, not by the production application.
cd "$work/src/pyside-setup"
"$PYTHON" -m pip install -r requirements.txt
# PySide 6.11.3's packaging step still expects install/plugins/designer
# even with --no-qt-tools. Create the empty staging directory; no Designer
# binary, plugin or source modification is needed. The layout below is the
# one reported by setup.py in the v0.28.3 build log (Linux x86-64, release).
pyside_stage=$("$PYTHON" -c 'import sys; print(f"qfp-py{sys.version_info.major}.{sys.version_info.minor}-qt6.11.3-64bit-release")')
designer_stage="$PWD/build/$pyside_stage/install/plugins/designer"
mkdir -p "$designer_stage"
printf 'Optional Designer plugin staging directory: %s\n' "$designer_stage" | tee "$logs/pyside-staging.txt"
"$PYTHON" setup.py install --qtpaths="$prefix/bin/qtpaths" --ignore-git --standalone --no-qt-tools \
    --module-subset=Core,Gui,Widgets,PrintSupport,Svg,Test --parallel=2 2>&1 | tee "$logs/pyside-build.txt"
cd "$root"
# Official Qt translation DATA only: download wheel without installing it. Its
# code and native libraries must never be copied into the custom environment.
"$PYTHON" -m pip download --only-binary=:all: --no-deps PySide6_Essentials==6.11.3 -d "$work/downloads"
"$PYTHON" - "$work/downloads" "$logs" <<'PY'
from pathlib import Path
from zipfile import ZipFile
import hashlib, sys
import PySide6, shiboken6
from PySide6.QtCore import QLibraryInfo, qVersion
from PySide6 import QtGui, QtWidgets, QtPrintSupport, QtSvg, QtTest
assert PySide6.__version__ == shiboken6.__version__ == qVersion() == '6.11.3'
folder, logs = map(Path, sys.argv[1:])
wheel, = folder.glob('*ssentials*.whl')
with wheel.open('rb') as f:
    digest = hashlib.file_digest(f, 'sha256').hexdigest()
(logs/'translation-wheel.txt').write_text(f'{digest} {wheel.name}\n', encoding='utf-8')
qt_dir = Path(PySide6.__file__).resolve().parent/'Qt'
target = qt_dir/'translations'
target.mkdir(parents=True, exist_ok=True)
with ZipFile(wheel) as z:
    for lang in ('nl', 'en', 'fr', 'de', 'es'):
        name = f'qtbase_{lang}.qm'
        source, = [p for p in z.namelist() if p.endswith('/translations/'+name)]
        (target/name).write_bytes(z.read(source))
(logs/'binding-paths.txt').write_text(f'{PySide6.__file__}\n{shiboken6.__file__}\n{QLibraryInfo.path(QLibraryInfo.LibraryPath.LibrariesPath)}\n{QLibraryInfo.path(QLibraryInfo.LibraryPath.TranslationsPath)}\n', encoding='utf-8')
PY
"$PYTHON" -m pip freeze > "$logs/pip-freeze.txt"
ccache -s > "$logs/ccache.txt"
