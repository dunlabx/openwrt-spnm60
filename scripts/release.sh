#!/bin/bash
# SPDX-License-Identifier: GPL-2.0-only
# Run in a clean Linux ARM64 builder, with a new output directory.
set -euo pipefail
export FORCE_UNSAFE_CONFIGURE=1 PYTHONDONTWRITEBYTECODE=1 SOURCE_DATE_EPOCH=1797724800
src=${SOURCE_DIR:-/src}
jobs=${JOBS:-12}
test "$(uname -sm)" = 'Linux aarch64'
test -z "$(ls -A /out)"
test -z "$(ls -A /build)"
test -z "${PYTHONOPTIMIZE:-}"
python3 "$src/scripts/source-check.py"
bash "$src/scripts/prepare.sh"
cd /build/openwrt
python3 "$src/scripts/firmware.py" files
bash "$src/scripts/download.sh"
make -j"$jobs" V=s tools/install
make -j"$jobs" V=s toolchain/install
bash "$src/scripts/build.sh"
python3 "$src/scripts/catalog.py"
bash "$src/scripts/export.sh"
