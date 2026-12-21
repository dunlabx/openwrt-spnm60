#!/bin/bash
# SPDX-License-Identifier: GPL-2.0-only
set -euo pipefail
cd /build/openwrt
src=${SOURCE_DIR:-/src}
images=bin/targets/qualcommbe/ipq53xx
profile=openwrt-qualcommbe-ipq53xx-linksys_spnm60du_qsdk
linux=build_dir/target-aarch64_cortex-a53_musl/linux-qualcommbe_ipq53xx/linux-6.18.66
dest=/out/release
mkdir -p "$dest"
cp "$linux/include/config/kernel.release" /out/
for kind in factory.img sysupgrade.bin; do
    cp "$images/$profile-squashfs-$kind" "$dest/openwrt-spnm60du-1.0.0-$kind"
done
cp "$images/$profile.manifest" "$dest/package.manifest"
cp "$images/"{version,feeds,config}.buildinfo /out/
cp public-key.pem /out/
cmp "$src/config/openwrt.tree" <(git --git-dir=/build/openwrt-history write-tree)
cmp /out/kernel.abi "$linux/.vermagic"
cmp /out/kernel.config "$linux/.config"
cmp /out/openwrt.config .config
sha256sum -c "$src/config/boot-ack.sha256"
(cd "$dest" && sha256sum openwrt-* package.manifest > SHA256SUMS && sha256sum -c SHA256SUMS)
