# Linux build — Arena Pairing v1.0.0

The application can be run directly with Python 3.13 and `requirements.txt`. For the packaged x86-64 AppImage, use a clean disposable Ubuntu 22.04 x86-64 checkout with Python 3.13.17, Git, Docker, the GitHub CLI (`gh`, authenticated for GitHub API queries), a working `/dev/fuse` and permission to use Docker and install prerequisites. The custom Qt build requires additional disk space and RAM. Use the scripts from the v1.0.0 tag. The supplied scripts are the release build scripts; the private development regression suite is not included in this source snapshot. Packaging smoke tests and dependency checks remain in the scripts.

```sh
sudo apt-get update
sudo apt-get install -y build-essential pkg-config ccache p7zip-full patchelf binutils xvfb xauth libegl1-mesa-dev libgl1-mesa-dev libxkbcommon-dev libxkbcommon-x11-dev libxcb1-dev libxcb-cursor-dev libxcb-icccm4-dev libxcb-image0-dev libxcb-keysyms1-dev libxcb-render-util0-dev libxcb-xinerama0-dev libxcb-xkb-dev libxcb-shape0-dev libxcb-randr0-dev libxcb-xfixes0-dev libxcb-sync-dev libxcb-shm0-dev libxcb-render0-dev libxcb-util-dev libx11-dev libx11-xcb-dev libxext-dev libxi-dev libxrender-dev libdbus-1-dev libfontconfig1-dev libfreetype6-dev libglib2.0-dev libwayland-dev wayland-protocols libxkbcommon-x11-0 libcups2-dev libssl-dev libgtk-3-dev libharfbuzz-dev libjpeg-dev libpng-dev libpcre2-dev zlib1g-dev libzstd-dev libudev-dev libinput-dev libdrm-dev libgbm-dev libsm-dev libice-dev
sudo apt-get install -y time libfuse2 fuse3 desktop-file-utils squashfs-tools curl git
python3.13 -m venv .venv_qt
export PYTHON="$PWD/.venv_qt/bin/python"
export QT_OPTIMIZATION=size-lto QT_BUILD_JOBS=2
bash build_qt_linux.sh
bash build_linux.sh
mkdir -p build/research-input
cp dist/linux-test/* build/research-input/
export ARENA_RELINK=1
export ARENA_ALPINE_BASE=alpine@sha256:bc21487101ae47172509130ee1092cc273a831968d64b617776d1f69c81e42ab
bash research_runtime.sh
bash linux_research.sh j-appimage
bash validate_runtime_relink.sh build/research-results/ArenaPairing-v1.0.0-Linux-x86_64.AppImage
```

The finished AppImage and runtime-source directory are in `build/research-results/`. Build tools may create diagnostic files locally; these are not part of the ordinary public downloads. The original build used the custom Qt/PySide6 6.11.3 configuration in `build_qt_linux.sh`, Python 3.13.17 and PyInstaller 6.22.3. See [SOURCE-CODE.md](SOURCE-CODE.md) for exact system source versions.

## Run and replace libraries

```sh
chmod +x ArenaPairing-v1.0.0-Linux-x86_64.AppImage
./ArenaPairing-v1.0.0-Linux-x86_64.AppImage
```

Use `APPIMAGE_EXTRACT_AND_RUN=1` if FUSE is unavailable. The AppImage requires glibc 2.35 or newer and compatible desktop libraries. Native printing uses the host CUPS library. Set `ARENA_QT_DEBUG=1` to enable unfiltered Qt diagnostics.

To replace compatible shared libraries, extract the AppImage with `--appimage-extract`, replace relevant libraries under `squashfs-root/usr/lib/ArenaPairing/_internal`, preserving file names, architecture, ABI and symlinks, then launch `squashfs-root/AppRun`. Keep the original AppImage as a backup.

The separate AppImage runtime source release asset contains the source, runtime object, recorded recipe and relink instructions for replacing the statically linked runtime libraries. The following procedure is also included in the release source kit.

## Replacing the AppImage runtime

Use the source kit belonging to the original AppImage. On an x86-64 Linux
machine with Docker, extract the kit into a writable directory and run:

```sh
sha256sum -c SHA256SUMS.txt
tar xf type2-runtime-20251108.tar.gz
cp install-dependencies-with-evidence.sh type2-runtime-20251108/scripts/common/install-dependencies.sh
docker build --platform linux/amd64 -t arena-runtime -f Dockerfile type2-runtime-20251108
tar xf fuse-3.15.0.tar.xz
(cd fuse-3.15.0 && patch -p1 < ../type2-runtime-20251108/patches/libfuse/mount.c.diff)
```

Edit the libfuse source as desired. Rebuild that library and relink the
retained runtime object using the existing Makefile and relink.mk:

```sh
docker run --rm --network none --user "$(id -u):$(id -g)" \
  -v "$PWD:/kit" -w /kit arena-runtime bash -ec '
    cd fuse-3.15.0
    meson setup --prefix=/usr build .
    meson configure build --default-library static
    ninja -C build
    cp build/lib/libfuse3.a /kit/libfuse3-modified.a
    cd /kit
    make -f Makefile -f relink.mk OUT=/kit arena-modified
    cp modified.elf modified-runtime
    strip --strip-debug --strip-unneeded modified-runtime
    printf "AI\002" | dd of=modified-runtime bs=1 count=3 seek=8 conv=notrunc status=none
'
python3 relink_appimage.py /path/to/original.AppImage modified-runtime modified.AppImage
./modified.AppImage
```

Use a compatible toolchain and library versions (the original package versions
are recorded in `apk-packages.txt`). Alpine repositories may change; the
original base image digest is recorded in Dockerfile. These instructions use
source and ordinary upstream build tools, not separately distributed compiler
archives. If necessary the reusable runtime object can also be regenerated
from the exact runtime source with the supplied Makefile and relink.mk.
Use compatible library versions and toolchain. The packaged source kit is intended for relinking the runtime; the original build scripts also provide the full build route.

## Source references

Exact source archives for type2-runtime, libfuse and Squashfuse are included. The Alpine build recipe and recorded package versions are supplied; the associated upstream package recipes (including any package patches) are identified by their exact commits below. Copyright and license texts are in `notices/`.

- musl 1.2.5-r12: https://github.com/alpinelinux/aports/tree/5245849e14d213abe18d589b4b80d65793327940
- mimalloc2 2.1.7-r0: https://github.com/alpinelinux/aports/tree/5a1a5dc3216a69e3cd66a57ee07cb5ef01b8be39
- zlib 1.4-r0: https://github.com/alpinelinux/aports/tree/d3332621d44c2c4cf52e52217b16674db190212c
- zstd 1.6.0-r1: https://github.com/alpinelinux/aports/tree/830652b9a76f070b8a2dd05979fe7e7475418a17
- gcc 14.2.0-r4: https://github.com/alpinelinux/aports/tree/1a03a2a9c9e77f1a07d48b6f6805e72c8c63c03f

The source and build scripts for the application itself are available at https://github.com/gijsbers/arena-pairing/tree/v1.0.0.
