#!/usr/bin/env bash
# Runs inside the same experimental build image, offline. Nothing installed on host.
set -euo pipefail
set -x
out=/ws/out/relink
mkdir -p "$out"
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
cp -R /ws/src/runtime "$work/runtime"
cd "$work/runtime"
# Retain a single reusable application object, not just a second complete build.
cat > relink.mk <<'MAKE'
.PHONY: arena-object arena-baseline arena-modified
arena-object:
	$(CC) -I/usr/local/include/squashfuse -I/usr/include/fuse3 -std=gnu99 -Os -D_FILE_OFFSET_BITS=64 -DGIT_COMMIT=\"$(GIT_COMMIT)\" -ffunction-sections -fdata-sections -Wall -Werror -fPIE -c runtime.c -o $(OUT)/runtime.o
arena-baseline:
	$(CC) $(CFLAGS) $(OUT)/runtime.o $(LIBS) -Wl,-Map,$(OUT)/baseline.map -o $(OUT)/baseline.elf
arena-modified:
	$(CC) $(CFLAGS) $(OUT)/runtime.o $(subst -lfuse3,$(OUT)/libfuse3-modified.a,$(LIBS)) -Wl,-Map,$(OUT)/modified.map -o $(OUT)/modified.elf
MAKE
cp relink.mk Makefile data_sections.ld version "$out/"
make -f Makefile -f relink.mk OUT="$out" arena-object arena-baseline
sha256sum "$out/runtime.o" > "$work/object.sha"
cp /usr/lib/libfuse3.a "$out/libfuse3-original.a"
# Archive the actual baseline linker inputs, including compiler startup objects.
# Map LOAD records include the same runtime.o; that object is already retained.
mkdir -p "$out/link-inputs"
awk '$1 == "LOAD" && $2 ~ /^\/usr\// {print $2}' "$out/baseline.map" | sort -u > "$out/link-inputs.txt"
test -s "$out/link-inputs.txt"
while IFS= read -r library; do
    test -f "$library"
    mkdir -p "$out/link-inputs$(dirname "$library")"
    cp -L "$library" "$out/link-inputs$library"
done < "$out/link-inputs.txt"
clang --version > "$out/compiler-version.txt"
ld --version > "$out/linker-version.txt"
(cd "$out/link-inputs"; find . -type f -print0 | sort -z | xargs -0 sha256sum > ../LINK-INPUTS-SHA256SUMS.txt)

# Rebuild only libfuse from the archived, checksum-verified source, with the
# same upstream AppImage patch and a small visible diagnostic modification.
cd "$work"
tar -xf /arena-evidence/fuse-3.15.0.tar.xz
cd fuse-3.15.0
patch -p1 < /ws/patches/libfuse/mount.c.diff
cp lib/fuse_lowlevel.c "$work/original.c"
python3 - <<'PY'
from pathlib import Path
p = Path('lib/fuse_lowlevel.c')
s = p.read_text()
needle = '\tstruct mount_opts *mo;\n\n\tif (sizeof(struct fuse_lowlevel_ops) < op_size) {'
assert s.count(needle) == 1
p.write_text(s.replace(needle, '\tstruct mount_opts *mo;\n\n\tfuse_log(FUSE_LOG_ERR, "ARENA_RELINK_FUSE_PROBE\\n");\n\n\tif (sizeof(struct fuse_lowlevel_ops) < op_size) {'))
PY
diff -u --label a/lib/fuse_lowlevel.c --label b/lib/fuse_lowlevel.c "$work/original.c" lib/fuse_lowlevel.c > "$out/libfuse-probe.patch" || test "$?" = 1
meson setup --prefix=/usr build .
meson configure build --default-library static
ninja -C build -v
cp build/lib/libfuse3.a "$out/libfuse3-modified.a"
cd "$work/runtime"
make -f Makefile -f relink.mk OUT="$out" arena-modified
sha256sum -c "$work/object.sha"
# Verify the changed archive was linked and the original was not used instead.
grep -F 'libfuse3-modified.a(fuse_lowlevel.c.o)' "$out/modified.map" >/dev/null
if grep -F '/usr/lib/libfuse3.a(' "$out/modified.map"; then echo "Unexpected original library or probe" >&2; exit 1; fi
for variant in baseline modified; do
    cp "$out/$variant.elf" "$out/$variant-runtime"
    strip --strip-debug --strip-unneeded "$out/$variant-runtime"
    printf 'AI\002' | dd of="$out/$variant-runtime" bs=1 count=3 seek=8 conv=notrunc status=none
    readelf -h -l -d "$out/$variant-runtime" > "$out/$variant-elf.txt"
done
# Use grep -a rather than strings|grep -q (SIGPIPE under pipefail).
grep -aF 'ARENA_RELINK_FUSE_PROBE' "$out/modified-runtime" >/dev/null
if grep -aF 'ARENA_RELINK_FUSE_PROBE' "$out/baseline-runtime" >/dev/null; then echo "Unexpected original library or probe" >&2; exit 1; fi
(cd "$out"; sha256sum runtime.o *.a *-runtime > RELINK-SHA256SUMS.txt)
