# Source code and third-party licenses — Arena Pairing v1.0.0

The source of Arena Pairing is provided by this repository at the release tag `v1.0.0`, under the GNU GPL version 3. The application modules and build scripts correspond to the published Windows and Linux binaries. The binary build identifier refers to the original build checkout; the public source snapshot has its own Git history. The `LICENSE` and `NETWORKX-LICENSE.txt` files apply to Arena Pairing and the adapted matching algorithm respectively. See [Windows build](WINDOWS-BUILD.md) and [Linux build](LINUX-BUILD.md) for build and replacement instructions.

## Qt and Python bindings

Qt, PySide6 and Shiboken6 6.11.3 are used under their open-source license options (LGPL v3/GPL v3). Exact upstream source releases:

- [qtbase 6.11.3](https://download.qt.io/official_releases/qt/6.11/6.11.3/submodules/qtbase-everywhere-src-6.11.3.tar.xz)
- [qtsvg 6.11.3](https://download.qt.io/official_releases/qt/6.11/6.11.3/submodules/qtsvg-everywhere-src-6.11.3.tar.xz)
- [qtimageformats 6.11.3](https://download.qt.io/official_releases/qt/6.11/6.11.3/submodules/qtimageformats-everywhere-src-6.11.3.tar.xz)
- [qttranslations 6.11.3](https://download.qt.io/official_releases/qt/6.11/6.11.3/submodules/qttranslations-everywhere-src-6.11.3.tar.xz)
- [pyside-setup 6.11.3](https://download.qt.io/official_releases/QtForPython/pyside6/PySide6-6.11.3-src/pyside-setup-everywhere-src-6.11.3.tar.xz)

The distributed Qt libraries are shared libraries. On Windows, close Arena Pairing, back up the installation folder and replace compatible DLL/PYD files in `_internal/PySide6` and `_internal/shiboken6`. On Linux, extract the AppImage with `--appimage-extract` and replace compatible libraries inside `squashfs-root/usr/lib/ArenaPairing/_internal`, then run `squashfs-root/AppRun`. Keep the library names, ABI, architecture, plugins and symlinks consistent. Rebuild with compatible bindings when necessary. No restriction is imposed on modification or reverse engineering permitted by the relevant licenses.

The Linux Qt build configuration is in `build_qt_linux.sh`. The Windows build uses the pinned official PySide6 Essentials wheels. The installed `ThirdPartyNotices` directories contain license texts, copyright notices and upstream attribution files.

## Other components

- [CPython 3.13.17](https://www.python.org/ftp/python/3.13.17/Python-3.13.17.tar.xz) (PSF and bundled component notices).
- [NetworkX 3.6.1 matching source](https://github.com/networkx/networkx/blob/networkx-3.6.1/networkx/algorithms/matching.py) (BSD-3-Clause; the adapted code is `weighted_matching.py`).
- [PyInstaller 6.22.3](https://github.com/pyinstaller/pyinstaller/archive/refs/tags/v6.22.3.tar.gz) (bootloader exception).
- The Microsoft Visual C++ runtime is a separate system dependency obtained directly from Microsoft, not bundled with Arena Pairing.
- The AppImage runtime source, applicable notices and relinking materials are provided as the separate `ArenaPairing-v1.0.0-AppImage-runtime-source.zip` release asset. See its `LINUX-BUILD.md` for the runtime replacement procedure.

## Linux system library source versions

The following exact source-package versions correspond to libraries in the Linux payload. The links identify their upstream Ubuntu source release, including applicable packaging patches. License and copyright information accompanies the installed binaries. Some libraries have permissive licenses and do not require publication of their source. If a required source is unavailable at the listed address, please contact the project through its issue tracker.

| Package | Source version | Source |
|---|---|---|
| brotli | `1.0.9-2ubuntu0.1` | [Ubuntu source](https://launchpad.net/ubuntu/+source/brotli/1.0.9-2ubuntu0.1) |
| bzip2 | `1.0.8-5ubuntu0.1` | [Ubuntu source](https://launchpad.net/ubuntu/+source/bzip2/1.0.8-5ubuntu0.1) |
| dbus | `1.12.20-2ubuntu4.3` | [Ubuntu source](https://launchpad.net/ubuntu/+source/dbus/1.12.20-2ubuntu4.3) |
| expat | `2.4.7-1ubuntu0.10` | [Ubuntu source](https://launchpad.net/ubuntu/+source/expat/2.4.7-1ubuntu0.10) |
| fontconfig | `2.13.1-4.2ubuntu5` | [Ubuntu source](https://launchpad.net/ubuntu/+source/fontconfig/2.13.1-4.2ubuntu5) |
| freetype | `2.11.1+dfsg-1ubuntu0.4` | [Ubuntu source](https://launchpad.net/ubuntu/+source/freetype/2.11.1+dfsg-1ubuntu0.4) |
| gcc-12 | `12.3.0-1ubuntu1~22.04.3` | [Ubuntu source](https://launchpad.net/ubuntu/+source/gcc-12/12.3.0-1ubuntu1~22.04.3) |
| glib2.0 | `2.72.4-0ubuntu2.11` | [Ubuntu source](https://launchpad.net/ubuntu/+source/glib2.0/2.72.4-0ubuntu2.11) |
| graphite2 | `1.3.14-1ubuntu0.1` | [Ubuntu source](https://launchpad.net/ubuntu/+source/graphite2/1.3.14-1ubuntu0.1) |
| harfbuzz | `2.7.4-1ubuntu3.2` | [Ubuntu source](https://launchpad.net/ubuntu/+source/harfbuzz/2.7.4-1ubuntu3.2) |
| libbsd | `0.11.5-1` | [Ubuntu source](https://launchpad.net/ubuntu/+source/libbsd/0.11.5-1) |
| libcap2 | `1:2.44-1ubuntu0.22.04.3` | [Ubuntu source](https://launchpad.net/ubuntu/+source/libcap2/1:2.44-1ubuntu0.22.04.3) |
| libffi | `3.4.2-4` | [Ubuntu source](https://launchpad.net/ubuntu/+source/libffi/3.4.2-4) |
| libgcrypt20 | `1.9.4-3ubuntu3.3` | [Ubuntu source](https://launchpad.net/ubuntu/+source/libgcrypt20/1.9.4-3ubuntu3.3) |
| libgpg-error | `1.43-3` | [Ubuntu source](https://launchpad.net/ubuntu/+source/libgpg-error/1.43-3) |
| libice | `2:1.0.10-1build2` | [Ubuntu source](https://launchpad.net/ubuntu/+source/libice/2:1.0.10-1build2) |
| libmd | `1.0.4-1build1` | [Ubuntu source](https://launchpad.net/ubuntu/+source/libmd/1.0.4-1build1) |
| libpng1.6 | `1.6.37-3ubuntu0.7` | [Ubuntu source](https://launchpad.net/ubuntu/+source/libpng1.6/1.6.37-3ubuntu0.7) |
| libsm | `2:1.2.3-1build2` | [Ubuntu source](https://launchpad.net/ubuntu/+source/libsm/2:1.2.3-1build2) |
| libx11 | `2:1.7.5-1ubuntu0.4` | [Ubuntu source](https://launchpad.net/ubuntu/+source/libx11/2:1.7.5-1ubuntu0.4) |
| libxau | `1:1.0.9-1build5` | [Ubuntu source](https://launchpad.net/ubuntu/+source/libxau/1:1.0.9-1build5) |
| libxcb | `1.14-3ubuntu3` | [Ubuntu source](https://launchpad.net/ubuntu/+source/libxcb/1.14-3ubuntu3) |
| libxdmcp | `1:1.1.3-0ubuntu5` | [Ubuntu source](https://launchpad.net/ubuntu/+source/libxdmcp/1:1.1.3-0ubuntu5) |
| libxkbcommon | `1.4.0-1` | [Ubuntu source](https://launchpad.net/ubuntu/+source/libxkbcommon/1.4.0-1) |
| libzstd | `1.4.8+dfsg-3build1` | [Ubuntu source](https://launchpad.net/ubuntu/+source/libzstd/1.4.8+dfsg-3build1) |
| lz4 | `1.9.3-2build2` | [Ubuntu source](https://launchpad.net/ubuntu/+source/lz4/1.9.3-2build2) |
| pcre2 | `10.39-3ubuntu0.2` | [Ubuntu source](https://launchpad.net/ubuntu/+source/pcre2/10.39-3ubuntu0.2) |
| pcre3 | `2:8.39-13ubuntu0.22.04.1` | [Ubuntu source](https://launchpad.net/ubuntu/+source/pcre3/2:8.39-13ubuntu0.22.04.1) |
| sqlite3 | `3.37.2-2ubuntu0.8` | [Ubuntu source](https://launchpad.net/ubuntu/+source/sqlite3/3.37.2-2ubuntu0.8) |
| systemd | `249.11-0ubuntu3.23` | [Ubuntu source](https://launchpad.net/ubuntu/+source/systemd/249.11-0ubuntu3.23) |
| util-linux | `2.37.2-4ubuntu3.6` | [Ubuntu source](https://launchpad.net/ubuntu/+source/util-linux/2.37.2-4ubuntu3.6) |
| xcb-util | `0.4.0-1build2` | [Ubuntu source](https://launchpad.net/ubuntu/+source/xcb-util/0.4.0-1build2) |
| xcb-util-cursor | `0.1.1-4ubuntu1` | [Ubuntu source](https://launchpad.net/ubuntu/+source/xcb-util-cursor/0.1.1-4ubuntu1) |
| xcb-util-image | `0.4.0-2` | [Ubuntu source](https://launchpad.net/ubuntu/+source/xcb-util-image/0.4.0-2) |
| xcb-util-keysyms | `0.4.0-1build3` | [Ubuntu source](https://launchpad.net/ubuntu/+source/xcb-util-keysyms/0.4.0-1build3) |
| xcb-util-renderutil | `0.3.9-1build3` | [Ubuntu source](https://launchpad.net/ubuntu/+source/xcb-util-renderutil/0.3.9-1build3) |
| xcb-util-wm | `0.4.1-1.1build2` | [Ubuntu source](https://launchpad.net/ubuntu/+source/xcb-util-wm/0.4.1-1.1build2) |
| xz-utils | `5.2.5-2ubuntu1.2` | [Ubuntu source](https://launchpad.net/ubuntu/+source/xz-utils/5.2.5-2ubuntu1.2) |
| zlib | `1:1.2.11.dfsg-2ubuntu9.2` | [Ubuntu source](https://launchpad.net/ubuntu/+source/zlib/1:1.2.11.dfsg-2ubuntu9.2) |

All public downloads and corresponding sources are linked from the [v1.0.0 release](https://github.com/gijsbers/arena-pairing/releases/tag/v1.0.0).
