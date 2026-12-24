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
# OpenWrt merges this directory into the target root. Copying host modes
# from a private checkout can block every unprivileged service at exec.
umask 022
install -d -m 0755 files
git -c safe.directory="$src" -c tar.umask=0022 -C "$src" archive --format=tar HEAD:files |
    tar --no-same-owner --no-same-permissions -xf - -C files
# Stage only the pinned radio files. Keep notices and checksum lists in Git.
while read -r _ name; do
    install -Dm644 "$src/firmware/ath12k/$name" "files/lib/firmware/ath12k/$name"
done < "$src/config/radio.sha256"
(cd files/lib/firmware/ath12k && sha256sum -c "$src/config/radio.sha256")
version=$(cat "$src/config/version")
printf '%s\n' "spnm60du-$version-$(cut -c1-12 "$src/config/openwrt.tree")" > version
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
# Only the distribution key and the OpenWrt snapshot key belong on the router.
# The ephemeral key for the local APK build stays inside this build.
install -Dm644 "$src/config/release-key.pem" files/etc/apk/keys/public-key.pem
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
