#!/usr/bin/env bash
# Independent validation of copies of the current production bundle.
set -euo pipefail
cd "$(dirname "$0")"
track=${1:?research track required}
out="$PWD/build/research-results"
mkdir -p "$out"
exec > >(tee "$out/research.log") 2>&1
trap 'rc=$?; printf "%s\n" "$rc" > "$out/exit-code.txt"; exit "$rc"' EXIT
# Use one explicit interpreter for all research tools, not Ubuntu's Python 3.10.
PYTHON=${PYTHON:-python3}
"$PYTHON" - <<'PY_CHECK' | tee "$out/research-python.txt"
import hashlib, sys
print('Research interpreter:', sys.executable, flush=True)
print('Research Python:', sys.version, flush=True)
if sys.version_info < (3, 11) or not hasattr(hashlib, 'file_digest'):
    raise SystemExit('Research tools require Python 3.11 or later; use the pinned workflow Python.')
PY_CHECK
input="$PWD/build/research-input"
work="$PWD/build/research-work"
mkdir -p "$work"
extract_bundle() {
    local input=$1 dest=$2
    (cd "$input" && sha256sum --check SHA256SUMS.txt)
    mkdir -p "$dest"
    local archives=("$input"/*test-bundle.tar.gz)
    test "${#archives[@]}" = 1
    tar -xzf "${archives[0]}" -C "$dest"
    test -x "$dest/ArenaPairing/ArenaPairing"
}
extract_bundle "$input" "$work"
tar -xzf "$input/linux-distribution-audit.tar.gz" -C "$work"
bundle="$work/ArenaPairing"
program="$bundle/ArenaPairing"
audit="$work/linux-audit"
cp "$audit/BUILD-INFO.txt" "$out/"
cp /etc/os-release "$out/runner-os-release.txt"
unset LD_LIBRARY_PATH LD_PRELOAD LD_AUDIT QT_PLUGIN_PATH QT_QPA_PLATFORM_PLUGIN_PATH PYTHONPATH
export LC_ALL=C.UTF-8
# Each smoke run uses its own settings/cache and no user tournament data.
export XDG_CONFIG_HOME="$work/config" XDG_CACHE_HOME="$work/cache"
printf 'Validation scripts commit: %s\n' "$(git rev-parse HEAD 2>/dev/null || echo unknown)" > "$out/research-provenance.txt"
# Check the bundle on the actual validation host.
"$PYTHON" linux_audit.py "$bundle" "$out/host-elf-audit"
# Use a driverless IPP endpoint which retains the actual received print data.
# No home-directory or cups-pdf backend / Ghostscript output assumptions.
printer_diagnostics() {
    lpstat -t > "$out/printer-status.txt" 2>&1 || true
    sudo journalctl -u cups --no-pager -n 150 > "$out/cups-journal.txt" 2>&1 || true
    sudo cat /var/log/cups/error_log > "$out/cups-error.log" 2>&1 || true
    if [[ -n ${ipp_pid:-} ]]; then kill "$ipp_pid" 2>/dev/null || true; wait "$ipp_pid" 2>/dev/null || true; fi
    if [[ -d "$work/ipp-spool" ]]; then
        find "$work/ipp-spool" -type f -printf '%f %s bytes\n' > "$out/ipp-spool.txt" || true
        cp -a "$work/ipp-spool" "$out/received-spool" || true
    fi
}
# CUPS can restart after package installation or a configuration reload.
# The IPP endpoint being ready does not prove that cupsd accepts admin calls.
register_printer() {
    local uri=$1 attempt
    for attempt in $(seq 1 12); do
        printf 'CUPS registration attempt %s/12\n' "$attempt"
        if sudo timeout -k 2s 15s lpadmin -p ArenaCI -E -v "$uri" -m everywhere &&
            timeout -k 2s 10s lpstat -v ArenaCI; then
            return 0
        fi
        if [[ $attempt != 12 ]]; then sleep 3; fi
    done
    echo 'CUPS printer registration failed after 12 attempts' >&2
    return 1
}
setup_printer() {
    # Install EXIT diagnostics before starting any printer-related command.
    trap 'rc=$?; printer_diagnostics; printf "%s\n" "$rc" > "$out/exit-code.txt"; exit "$rc"' EXIT
    sudo systemctl start cups avahi-daemon
    sudo cupsctl --debug-logging
    mkdir -p "$work/ipp-spool"
    local uri=ipp://localhost:8631/ipp/print
    ippeveprinter -r off -n localhost -p 8631 -f application/pdf -k -d "$work/ipp-spool" -v ArenaCI > "$out/ippeveprinter.log" 2>&1 &
    ipp_pid=$!
    local ready=0
    for _ in $(seq 1 30); do
        kill -0 "$ipp_pid" || return 1
        if ipptool -T 3 -t "$uri" /usr/share/cups/ipptool/get-printer-attributes.test > "$out/ipp-ready.txt" 2>&1; then ready=1; break; fi
        sleep 1
    done
    test "$ready" = 1 || { echo 'IPP emulator not ready' >&2; return 1; }
    register_printer "$uri" 2>&1 | tee "$out/cups-registration.txt"
    lpstat -t | tee "$out/lpstat-before.txt"
    # Prove the printer and its output collection independently of Qt.
    printf '%s\n' '%!PS-Adobe-3.0' '/Helvetica findfont 20 scalefont setfont' '72 720 moveto (Arena CI printer preflight) show' 'showpage' | gs -q -dBATCH -dNOPAUSE -sDEVICE=pdfwrite -sOutputFile="$work/preflight.pdf" -
    lp -d ArenaCI -t 'Arena CI printer preflight' "$work/preflight.pdf" | tee "$out/preflight-submitted.txt"
    collect_print preflight 'Arena CI printer preflight'
}
collect_print() {
    local label=$1 expected=$2 found='' pending
    # Each successful stage moves its received document out of the spool;
    # the next stage cannot pass using a previously received document.
    for _ in $(seq 1 60); do
        pending=$(lpstat -W not-completed -o ArenaCI) || return 1
        if [[ -z $pending ]]; then
            found=$("$PYTHON" linux_research.py find-print "$work/ipp-spool" "$expected") || return 1
            [[ -z $found ]] || break
        fi
        sleep 1
    done
    lpstat -W completed -o ArenaCI | tee "$out/$label-completed.txt"
    test -n "$found" || { echo "No matching PDF received by IPP endpoint: $label" >&2; return 1; }
    cp "$found" "$out/$label-printed.pdf"
    pdftotext "$out/$label-printed.pdf" "$out/$label-printed.txt"
    # Keep the stage result, but consume every received document to prevent
    # a duplicate/retried submission from satisfying the next print stage.
    mkdir -p "$out/$label-spool"
    find "$work/ipp-spool" -maxdepth 1 -type f -exec mv -t "$out/$label-spool" -- {} +
}
print_smoke() {
    local label=$1
    QT_DEBUG_PLUGINS=1 QT_QPA_PLATFORM=xcb xvfb-run -a timeout -k 5s 90s "$program" --smoke-test --smoke-native-print > "$out/$label-qt-print.log" 2>&1
    grep -F 'Arena native print submitted' "$out/$label-qt-print.log"
    collect_print "$label" 'Smoke test'
}
case "$track" in
 g-wayland)
    export XDG_RUNTIME_DIR="$work/runtime" WAYLAND_DISPLAY=arena-wayland
    mkdir -m 700 "$XDG_RUNTIME_DIR"
    unset DISPLAY
    dbus-run-session -- bash -c '
        set -euo pipefail
        weston --backend=headless-backend.so --socket="$WAYLAND_DISPLAY" --idle-time=0 --log="$1/weston.log" &
        pid=$!; trap "kill $pid 2>/dev/null || true" EXIT
        for _ in $(seq 1 60); do [[ -S "$XDG_RUNTIME_DIR/$WAYLAND_DISPLAY" ]] && break; kill -0 "$pid"; sleep 1; done
        test -S "$XDG_RUNTIME_DIR/$WAYLAND_DISPLAY"
        QT_DEBUG_PLUGINS=1 QT_QPA_PLATFORM=wayland timeout -k 5s 60s "$2" --smoke-test
    ' bash "$out" "$program" > "$out/wayland-smoke.txt" 2>&1
    ;;
 h-print)
    setup_printer
    print_smoke system
    # New production payload, with the newer Debian CUPS client and the same IPP queue.
    docker run --rm --network host -v "$bundle:/opt/arena:ro" debian:13-slim sh -ec '
        apt-get update -qq
        apt-get install -y --no-install-recommends libegl1 libgl1 libopengl0 libwayland-client0 libwayland-cursor0 libwayland-egl1 libxcb1 libfontconfig1 fonts-dejavu-core xvfb xauth libcups2t64 >/dev/null
        dpkg-query -W libcups2t64
        CUPS_SERVER=127.0.0.1:631 QT_QPA_PLATFORM=xcb xvfb-run -a timeout 90 /opt/arena/ArenaPairing --smoke-test --smoke-native-print
    ' 2>&1 | tee "$out/debian-cups-compatibility.txt"
    grep -F 'Arena native print submitted' "$out/debian-cups-compatibility.txt"
    collect_print debian-system 'Smoke test'
    ;;
 j-appimage)
    appdir="$work/ArenaPairing.AppDir"
    mkdir -p "$appdir/usr/lib" "$appdir/usr/bin"
    cp -a "$bundle" "$appdir/usr/lib/ArenaPairing"
    ln -s ../lib/ArenaPairing/ArenaPairing "$appdir/usr/bin/ArenaPairing"
    cp assets/arena.png "$appdir/arena.png"
    ln -s arena.png "$appdir/.DirIcon"
    cat > "$appdir/arena-pairing.desktop" <<'DESKTOP'
[Desktop Entry]
Type=Application
Name=Arena Pairing
Exec=ArenaPairing
Icon=arena
StartupWMClass=ArenaPairing
Categories=Game;BoardGame;
Terminal=false
DESKTOP
    desktop-file-validate "$appdir/arena-pairing.desktop"
    cat > "$appdir/AppRun" <<'APPRUN'
#!/bin/sh
HERE=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
exec "$HERE/usr/lib/ArenaPairing/ArenaPairing" "$@"
APPRUN
    chmod +x "$appdir/AppRun"
    # Download only explicitly versioned releases; verify publisher's asset digest.
    fetch_release() {
        local repo=$1 tag=$2 asset=$3 target=$4 metadata="$work/$3.json"
        gh api "repos/$repo/releases/tags/$tag" > "$metadata"
        local digest
        digest=$("$PYTHON" - "$metadata" "$asset" <<'PY'
import json,sys,re
matches=[a for a in json.load(open(sys.argv[1]))['assets'] if a['name']==sys.argv[2]]
assert len(matches)==1, 'Expected exactly one asset'
d=matches[0].get('digest') or ''
assert re.fullmatch(r'sha256:[a-f0-9]{64}',d), 'Missing upstream asset digest'
print(d[7:])
PY
)
        curl --fail --location --silent --show-error --retry 3 "https://github.com/$repo/releases/download/$tag/$asset" -o "$target"
        echo "$digest  $target" | sha256sum -c -
        printf '%s  %s/%s/%s\n' "$digest" "$repo" "$tag" "$asset" >> "$out/appimage-toolchain.txt"
    }
    fetch_release AppImage/appimagetool 1.9.1 appimagetool-x86_64.AppImage "$work/appimagetool"
    runtime_evidence="$PWD/build/runtime-research/evidence"
    test -s "$runtime_evidence/relink/baseline-runtime"
    (cd "$runtime_evidence/relink" && sha256sum -c RELINK-SHA256SUMS.txt)
    cp "$runtime_evidence/relink/baseline-runtime" "$work/runtime-x86_64"
    runtime_hash=$(sha256sum "$work/runtime-x86_64" | cut -d' ' -f1)
    printf '%s  %s\n' "$runtime_hash" 'locally built type2-runtime 20251108 (baseline-runtime)' >> "$out/appimage-toolchain.txt"
    chmod +x "$work/appimagetool"
    version=$(sed -n '1s/^Arena Pairing //p' "$bundle/BUILD-INFO.txt")
    image="$out/ArenaPairing-v${version}-Linux-x86_64.AppImage"
    # The statically linked runtime has its own license and source obligations.
    # Preserve the upstream tag, license and source archive as review evidence.
    runtime_notice="$appdir/usr/lib/ArenaPairing/ThirdPartyNotices/AppImage-runtime"
    mkdir -p "$runtime_notice" "$out/runtime-source"
    tar -xOf "$runtime_evidence/type2-runtime-20251108.tar.gz" type2-runtime-20251108/LICENSE > "$runtime_notice/LICENSE"
    tar -xOf "$runtime_evidence/fuse-3.15.0.tar.xz" fuse-3.15.0/LICENSE > "$runtime_notice/libfuse-LICENSE.txt"
    tar -xOf "$runtime_evidence/fuse-3.15.0.tar.xz" fuse-3.15.0/LGPL2.txt > "$runtime_notice/libfuse-LGPL2.txt"
    tar -xOf "$runtime_evidence/fuse-3.15.0.tar.xz" fuse-3.15.0/GPL2.txt > "$runtime_notice/libfuse-GPL2.txt"
    tar -xOf "$runtime_evidence/0.5.2.tar.gz" squashfuse-0.5.2/LICENSE > "$runtime_notice/Squashfuse-LICENSE.txt"
    test -s "$runtime_notice/LICENSE"
    cp "$out/appimage-toolchain.txt" "$runtime_notice/TOOLCHAIN.txt"
    printf '%s\n' 'Runtime tag: 20251108 (locally built baseline)'  'https://github.com/AppImage/type2-runtime/tree/20251108' 'https://github.com/AppImage/type2-runtime/blob/20251108/BUILD.md' "Runtime source and relink instructions: https://github.com/gijsbers/arena-pairing/releases/tag/v${version}" 'See LINUX-BUILD.md in the matching project source.' > "$runtime_notice/SOURCE.txt"
    # Source-form relinking kit: do not redistribute standalone GCC archives.
    cp "$runtime_evidence/"{type2-runtime-20251108.tar.gz,fuse-3.15.0.tar.xz,0.5.2.tar.gz,Dockerfile,install-dependencies-with-evidence.sh,apk-packages.txt} "$out/runtime-source/"
    cp "$runtime_evidence/relink/"{runtime.o,Makefile,relink.mk,data_sections.ld,version} "$out/runtime-source/"
    cp research_runtime.sh runtime_relink.sh relink_appimage.py LINUX-BUILD.md "$out/runtime-source/"
    cp -a "$runtime_evidence/notices/." "$runtime_notice/"
    cp -a "$runtime_notice" "$out/runtime-source/notices"
    (cd "$out/runtime-source" && find . -type f ! -name SHA256SUMS.txt -print0 | sort -z | xargs -0 sha256sum > SHA256SUMS.txt)
    ARCH=x86_64 APPIMAGE_EXTRACT_AND_RUN=1 "$work/appimagetool" --runtime-file "$work/runtime-x86_64" "$appdir" "$image"
    chmod +x "$image"
    # appimagetool embeds MD5 metadata; all other runtime bytes must match.
    "$PYTHON" verify_appimage_runtime.py "$image" "$work/runtime-x86_64" | tee "$out/runtime-verification.txt"
    (cd "$out" && sha256sum "$(basename "$image")" > AppImage-SHA256SUMS.txt)
    APPIMAGE_EXTRACT_AND_RUN=1 QT_QPA_PLATFORM=offscreen timeout -k 5s 90s "$image" --smoke-test
    APPIMAGE_EXTRACT_AND_RUN=1 QT_QPA_PLATFORM=xcb xvfb-run -a timeout -k 5s 90s "$image" --smoke-test
    echo 'Ubuntu 22.04 extraction-mode offscreen and X11 passed' | tee "$out/appimage-tests.txt"
    if [[ -c /dev/fuse && -r /dev/fuse && -w /dev/fuse ]]; then
        QT_QPA_PLATFORM=offscreen timeout -k 5s 90s "$image" --smoke-test
        echo 'FUSE mode passed' >> "$out/appimage-tests.txt"
    else
        echo 'FUSE mode blocked: no usable /dev/fuse' >> "$out/appimage-tests.txt"
        exit 1
    fi
    # Verify the actual packaged contents and the documented extraction route.
    mkdir "$work/extracted"
    (cd "$work/extracted" && "$image" --appimage-extract > "$out/appimage-extract.txt")
    "$PYTHON" - "$appdir" "$work/extracted/squashfs-root" <<'PY_COMPARE'
from pathlib import Path
import hashlib, os, sys

def inventory(root):
    result = {}
    for path in root.rglob('*'):
        relative = path.relative_to(root).as_posix()
        if path.is_symlink():
            result[relative] = ('link', os.readlink(path))
        elif path.is_file():
            with path.open('rb') as f:
                result[relative] = ('file', hashlib.file_digest(f, 'sha256').hexdigest(), bool(path.stat().st_mode & 0o111))
    return result
original, extracted = map(lambda path: inventory(Path(path)), sys.argv[1:])
# appimagetool may add root metadata; every input file must survive unchanged.
changed = [name for name, value in original.items() if extracted.get(name) != value]
if changed:
    raise SystemExit(f'AppImage payload mismatch: {changed}')
print(f'Verified {len(original)} AppDir files and symlinks after extraction')
PY_COMPARE
    QT_QPA_PLATFORM=offscreen timeout -k 5s 90s "$work/extracted/squashfs-root/AppRun" --smoke-test
    echo 'Extracted AppRun smoke test passed' >> "$out/appimage-tests.txt"
    # A clean second OS, no development Qt/Python stack, no FUSE requirement.
    docker run --rm -v "$image:/opt/arena.AppImage:ro" debian:13-slim sh -ec '
        apt-get update -qq
        apt-get install -y --no-install-recommends libegl1 libgl1 libopengl0 libwayland-client0 libwayland-cursor0 libwayland-egl1 libxcb1 libfontconfig1 fonts-dejavu-core xvfb xauth >/dev/null
        if ldconfig -p | grep -q "libcups.so.2"; then echo "Expected no system CUPS before AppImage test" >&2; exit 1; fi
        APPIMAGE_EXTRACT_AND_RUN=1 QT_QPA_PLATFORM=offscreen timeout 90 /opt/arena.AppImage --smoke-test
        APPIMAGE_EXTRACT_AND_RUN=1 QT_QPA_PLATFORM=xcb xvfb-run -a timeout 90 /opt/arena.AppImage --smoke-test
    '
    echo 'Debian 13 without libcups: extraction-mode offscreen and X11 passed' >> "$out/appimage-tests.txt"
    ;;
 *) echo "Unknown research track: $track" >&2; exit 2 ;;
esac
printf '%s\n' "$track passed (see scope and limitations in LINUX-BUILD.md)" > "$out/result.txt"
