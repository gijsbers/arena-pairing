#!/usr/bin/env bash
# Controlled runtime build and reusable relink evidence; not a compliance claim.
set -euo pipefail
cd "$(dirname "$0")"
root="$PWD/build/runtime-research"
mkdir -p "$root/evidence"
out="$root/evidence"
exec > >(tee "$out/build.log") 2>&1
archive="$out/type2-runtime-20251108.tar.gz"
curl --fail --location --silent --show-error --retry 3 'https://github.com/AppImage/type2-runtime/archive/refs/tags/20251108.tar.gz' -o "$archive"
printf '%s  %s\n' 4c4f6df4647c9f01f871d7edd3716d8aeeffda9d22ffbebe3fccd95a6ab52c95 "$archive" | sha256sum -c -
mkdir -p "$root/source"
tar -xzf "$archive" -C "$root/source" --strip-components=1
cd "$root/source"
# Pin the resolved base image for this trial, rather than silently relying on a tag.
base_ref=${ARENA_ALPINE_BASE:-alpine:3.21}
docker pull --platform linux/amd64 "$base_ref"
base=$(docker image inspect "$base_ref" --format '{{index .RepoDigests 0}}')
[[ "$base" =~ ^(docker.io/library/)?alpine@sha256:[a-f0-9]{64}$ ]] || { echo "Unexpected base digest: $base"; exit 1; }
printf '%s\n' "$base" > "$out/base-image.txt"
sed "1s|^FROM alpine:3.21$|FROM $base|" scripts/docker/Dockerfile > "$out/Dockerfile"
# Retain the exact archives already checked by the upstream build script.
# The upstream patch and all original build scripts are in the verified tarball.
python3 - <<'PY'
from pathlib import Path
p = Path('scripts/common/install-dependencies.sh')
s = p.read_text()
for needle, filename in [('tar xf fuse-3.*.tar.xz','fuse-3.15.0.tar.xz'),('tar xf 0.5.2.tar.gz','0.5.2.tar.gz')]:
    if s.count(needle) != 1:
        raise SystemExit('Unexpected upstream source layout')
    s = s.replace(needle, f'mkdir -p /arena-evidence; cp {filename} /arena-evidence/\n{needle}')
p.write_text(s)
p = Path('src/runtime/Makefile')
s = p.read_text()
needle = '$(LIBS) -o $@'
if s.count(needle) != 1:
    raise SystemExit('Unexpected upstream link command')
p.write_text(s.replace(needle, '$(LIBS) -Wl,-Map,/ws/out/runtime-link.map -o $@'))
PY
cp src/runtime/Makefile "$out/Makefile-with-link-map"
cp scripts/common/install-dependencies.sh "$out/install-dependencies-with-evidence.sh"
docker build --platform linux/amd64 -t arena-runtime-research -f "$out/Dockerfile" .
docker image inspect arena-runtime-research > "$out/build-image.json"
# Preserve exact installed package versions, origin commits and source tarballs.
docker run --rm arena-runtime-research apk info -vv > "$out/apk-packages.txt"
docker run --rm arena-runtime-research cat /lib/apk/db/installed > "$out/apk-installed-db.txt"
docker run --rm arena-runtime-research cat /etc/apk/repositories > "$out/apk-repositories.txt"
# The runtime embeds these libraries; retain their versioned upstream notices,
# not the complete Alpine or GCC build sources.
python3 - "$out" <<'PY_NOTICES'
from pathlib import Path
import sys
from urllib.request import urlopen
out = Path(sys.argv[1])
records = [dict(line.split(':', 1) for line in r.splitlines() if ':' in line)
           for r in (out/'apk-installed-db.txt').read_text().split('\n\n')]
packages = {r['P']: r for r in records if 'P' in r}
urls = {
    'musl': 'https://git.musl-libc.org/cgit/musl/plain/COPYRIGHT?h=v{version}',
    'mimalloc2': 'https://raw.githubusercontent.com/microsoft/mimalloc/v{version}/LICENSE',
    'zlib': 'https://raw.githubusercontent.com/madler/zlib/v{version}/LICENSE',
    'zstd': 'https://raw.githubusercontent.com/facebook/zstd/v{version}/LICENSE',
    'gcc': 'https://raw.githubusercontent.com/gcc-mirror/gcc/releases/gcc-{version}/COPYING.RUNTIME',
}
notices = out/'notices'
notices.mkdir(exist_ok=True)
lines = []
for name, template in urls.items():
    package = packages[name]
    version = package['V'].rsplit('-r', 1)[0]
    url = template.format(version=version)
    lines.append(f"{name} {package['V']} (Alpine aports commit {package['c']}): {url}")
    candidates = [url]
    if name == 'musl':
        candidates.append(f'https://raw.githubusercontent.com/ifduyue/musl/v{version}/COPYRIGHT')
    for candidate in candidates:
        try:
            with urlopen(candidate, timeout=30) as response:
                text = response.read()
            if not text or b'<html' in text[:500].lower():
                raise ValueError(f'Invalid license response: {candidate}')
            (notices/f'{name}-LICENSE.txt').write_bytes(text)
            lines.append(f'License retrieved from: {candidate}')
            break
        except (OSError, ValueError) as exc:
            print(f'License download failed: {candidate}: {exc}', file=sys.stderr)
    else:
        raise SystemExit(f'Missing required runtime notice: {name} {version}')
(notices/'SOURCE-REFERENCES.txt').write_text('\n'.join(lines)+'\n', encoding='utf-8')
PY_NOTICES
container=$(docker create arena-runtime-research)
trap 'docker rm "$container" >/dev/null 2>&1 || true' EXIT
docker cp "$container:/arena-evidence/." "$out/"
# No network during the actual link. Preserve runtime and separate debug data.
# Docker cannot create a nested mountpoint inside the read-only /ws bind.
# Create it on the host before mounting the source tree read-only.
mkdir -p "$root/output" "$root/source/out"
docker run --rm --network none --user "$(id -u):$(id -g)" \
    -v "$root/source:/ws:ro" -v "$root/output:/ws/out" -w /ws \
    arena-runtime-research bash scripts/build-runtime.sh
cp "$root/output/runtime-x86_64" "$root/output/runtime-x86_64.debug" "$root/output/runtime-link.map" "$out/"
file "$out/runtime-x86_64" > "$out/runtime-file.txt"
readelf -h -l -d "$out/runtime-x86_64" > "$out/runtime-elf.txt"
python3 - "$out/runtime-x86_64" <<'PY'
import sys
with open(sys.argv[1], 'rb') as f:
    assert f.read(11)[8:11] == b'AI\x02', 'Missing type2 magic'
PY
# Optional controlled N experiment; retain the exact same object for both links.
if [[ ${ARENA_RELINK:-0} == 1 ]]; then
    relink_status=0
    docker run --rm --network none --user "$(id -u):$(id -g)" \
        -v "$root/source:/ws:ro" -v "$root/output:/ws/out" \
        -v "$root/../../runtime_relink.sh:/runtime_relink.sh:ro" -w /ws \
        arena-runtime-research bash /runtime_relink.sh || relink_status=$?
    if [[ -d "$root/output/relink" ]]; then cp -a "$root/output/relink" "$out/"; fi
    if (( relink_status != 0 )); then exit "$relink_status"; fi
fi
# Internal evidence; the public source-form kit excludes standalone toolchain archives.
(cd "$out"; find . -maxdepth 1 -type f ! -name SHA256SUMS.txt ! -name build.log -print0 | sort -z | xargs -0 sha256sum > SHA256SUMS.txt)
