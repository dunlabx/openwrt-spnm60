#!/bin/sh
# SPDX-License-Identifier: GPL-2.0-only
# Run from a dedicated public clone. Docker removes the anonymous build volume.
set -eu
cd "$(dirname "$0")"
case "$(docker info --format '{{.OSType}}/{{.Architecture}}')" in
    linux/aarch64|linux/arm64) ;;
    *) echo 'A native ARM64 Linux Docker engine is required.' >&2; exit 1 ;;
esac
if [ -e out ] || [ -L out ]; then
    echo 'Move the previous out directory before starting a new build.' >&2
    exit 1
fi
docker build --platform linux/arm64 -t spnm60-builder .
mkdir out
docker run --rm --platform linux/arm64 -v /build \
    -v "$PWD:/src:ro" -v "$PWD/out:/out" \
    spnm60-builder bash /src/scripts/release.sh
printf 'Verified images and build records in %s/out/release/\n' "$PWD"
