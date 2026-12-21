#!/bin/bash
# SPDX-License-Identifier: GPL-2.0-only
set -euo pipefail
cd /build/openwrt
src=${SOURCE_DIR:-/src}
images=bin/targets/qualcommbe/ipq53xx
profile=openwrt-qualcommbe-ipq53xx-linksys_spnm60du_qsdk
linux=build_dir/target-aarch64_cortex-a53_musl/linux-qualcommbe_ipq53xx/linux-6.18.66
version=$(cat "$src/config/version")
dest=/out/release
mkdir -p "$dest"
cp "$linux/include/config/kernel.release" /out/
for kind in factory.img sysupgrade.bin; do
    cp "$images/$profile-squashfs-$kind" "$dest/openwrt-spnm60du-$version-$kind"
done
cp "$images/$profile.manifest" "$dest/package.manifest"
cp "$images/"{version,feeds,config}.buildinfo /out/
cp public-key.pem /out/local-build-key.pem
cmp "$src/config/openwrt.tree" <(git --git-dir=/build/openwrt-history write-tree)
cmp /out/kernel.abi "$linux/.vermagic"
cmp /out/kernel.config "$linux/.config"
cmp /out/openwrt.config .config
sha256sum -c "$src/config/boot-ack.sha256"
cp /out/{openwrt.config,kernel.config,kernel.config.set,kernel.abi,Module.symvers} "$dest/"
cp "$src/SOURCES.md" "$dest/"
python3 "$src/scripts/verify.py"
(cd "$dest" && sha256sum * > /out/release.sums && mv /out/release.sums SHA256SUMS && sha256sum -c SHA256SUMS)
