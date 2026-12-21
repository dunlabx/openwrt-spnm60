#!/bin/bash
# SPDX-License-Identifier: GPL-2.0-only
set -euo pipefail
export FORCE_UNSAFE_CONFIGURE=1 PYTHONDONTWRITEBYTECODE=1 SOURCE_DATE_EPOCH=1797724800
test "$(uname -sm)" = 'Linux aarch64'
jobs=${JOBS:-12}
src=${SOURCE_DIR:-/src}
cd /build/openwrt
test -f Makefile
test "$(git -C feeds/packages rev-parse HEAD)" = 6e46ddbe2ddaee2b4381dbf1a5046ef942b8265b
test "$(git -C feeds/luci rev-parse HEAD)" = d24568155976063c56ad001a0bd5d10ab4880f3e
sha256sum -c "$src/config/boot-ack.sha256"
cp "$src/config/router.seed" .config
mkdir -p files
cp -a "$src"/files/. files/
mkdir -p files/lib/firmware/ath12k
(
    cd files/lib/firmware/ath12k
    while read -r digest path; do
        install -Dm644 "/radio/$path" "$path"
    done < "$src/config/radio.sha256"
    sha256sum -c "$src/config/radio.sha256"
)
printf '%s\n' "spnm60du-1.0.0-$(cut -c1-12 "$src/config/openwrt.tree")" > version
printf '%s\n' "$SOURCE_DATE_EPOCH" > version.date
make defconfig
python3 "$src/scripts/check-config.py" "$src/config/router.seed" .config
cp .config /out/openwrt.config
make -j"$jobs" V=s target/compile
kernel=build_dir/target-aarch64_cortex-a53_musl/linux-qualcommbe_ipq53xx/linux-6.18.66
abi=$(cat "$kernel/.vermagic")
[[ "$abi" =~ ^[a-f0-9]{32}$ ]]
grep '=[ym]' "$kernel/.config.set" | LC_ALL=C sort | staging_dir/host/bin/mkhash md5 | cmp - "$kernel/.vermagic"
test "$(cat "$kernel/include/config/kernel.release")" = 6.18.66
# Downstream rebuilds have their own package key. Keep the distribution
# key as well, unless the builder already uses that key.
if ! cmp -s public-key.pem "$src/config/release-key.pem"; then
    install -Dm644 "$src/config/release-key.pem" files/etc/apk/keys/spnm60du.pem
fi
mkdir -p files/etc/apk/repositories.d
bash "$src/scripts/repositories.sh" "$abi" > files/etc/apk/repositories.d/distfeeds.list
cp "$kernel/.vermagic" /out/kernel.abi
cp "$kernel/.config" /out/kernel.config
cp "$kernel/.config.set" /out/kernel.config.set
cp "$kernel/Module.symvers" /out/
make -j"$jobs" V=s world
cmp /out/kernel.abi "$kernel/.vermagic"
cmp /out/kernel.config "$kernel/.config"
sha256sum -c "$src/config/boot-ack.sha256"
echo WORLD_OK
