#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
out="$PWD/build/runtime-research/evidence/relink"
original=$(realpath "$1")
work="$PWD/build/relink-validation"
mkdir -p "$work" "$out"
exec > >(tee "$out/validation.log") 2>&1
unset LD_LIBRARY_PATH LD_PRELOAD LD_AUDIT QT_PLUGIN_PATH QT_QPA_PLATFORM_PLUGIN_PATH PYTHONPATH APPIMAGE_EXTRACT_AND_RUN
export LC_ALL=C.UTF-8 XDG_CONFIG_HOME="$work/config" XDG_CACHE_HOME="$work/cache"
for variant in baseline modified; do
    image="$work/$variant.AppImage"
    python3 relink_appimage.py "$original" "$out/$variant-runtime" "$image" | tee "$out/$variant-payload.txt"
    APPIMAGE_EXTRACT_AND_RUN=1 QT_QPA_PLATFORM=offscreen timeout -k 5s 90s "$image" --smoke-test
    APPIMAGE_EXTRACT_AND_RUN=1 QT_QPA_PLATFORM=xcb xvfb-run -a timeout -k 5s 90s "$image" --smoke-test
    # A missing usable FUSE device is a blocked test, never a successful validation.
    if [[ ! -c /dev/fuse || ! -r /dev/fuse || ! -w /dev/fuse ]]; then
        echo 'FUSE validation blocked: no usable /dev/fuse' >&2
        exit 1
    fi
    QT_QPA_PLATFORM=offscreen timeout -k 5s 90s "$image" --smoke-test > "$out/$variant-fuse.log" 2>&1
    cat "$out/$variant-fuse.log"
    if [[ $variant == modified ]]; then
        grep -F 'ARENA_RELINK_FUSE_PROBE' "$out/$variant-fuse.log"
    else
        if grep -F 'ARENA_RELINK_FUSE_PROBE' "$out/$variant-fuse.log"; then echo "Unexpected original library or probe" >&2; exit 1; fi
    fi
done
printf '%s\n' 'Both variants passed extraction and native FUSE smoke tests; modified libfuse diagnostic observed only in modified runtime.' > "$out/validation-result.txt"
