#!/bin/bash
# SPDX-License-Identifier: GPL-2.0-only
set -euo pipefail
test "$(uname -sm)" = 'Linux aarch64'
export FORCE_UNSAFE_CONFIGURE=1 PYTHONDONTWRITEBYTECODE=1 SOURCE_DATE_EPOCH=1797724800
src=${SOURCE_DIR:-/src}
cd /build
test ! -e openwrt
mkdir openwrt
clone_pinned() {
    local dir=$1 name=$2 rev=$3 url
    url=https://github.com/openwrt/$name.git
    git init -q "$dir"
    for delay in 1 5 15; do
        git -C "$dir" fetch -q --no-tags --depth=1 "$url" "$rev" && break
        sleep "$delay"
    done
    git -C "$dir" checkout -q --detach "$rev"
    test "$(git -C "$dir" rev-parse HEAD)" = "$rev"
    test -z "$(git -C "$dir" status --porcelain)"
}
clone_pinned openwrt openwrt d6f8e7b7bef8307011b7fb58e68370a4ac5e4663
cd openwrt
git apply --index --whitespace=nowarn "$src/patches/spnm60du.patch"
git apply --index --whitespace=nowarn "$src/patches/dfs-return.patch"
git apply --index --whitespace=nowarn "$src/patches/wcss-recovery.patch"
git write-tree | cmp - "$src/config/openwrt.tree"
sha256sum -c "$src/config/boot-ack.sha256"
mv .git /build/openwrt-history
mkdir feeds
clone_pinned feeds/packages packages 6e46ddbe2ddaee2b4381dbf1a5046ef942b8265b
clone_pinned feeds/luci luci d24568155976063c56ad001a0bd5d10ab4880f3e
./scripts/feeds update -i packages luci
./scripts/feeds install -a -p packages
./scripts/feeds install -a -p luci
# These unselected recipes refer to absent feeds or unavailable dependencies.
for name in mpd squeezelite librespeed-cli librespeed-cli-rust librespeed-common librespeed-go; do
    rm -f "package/feeds/packages/$name"
done
rm -f package/feeds/luci/luci-app-librespeed
cp "$src/config/router.seed" .config
make defconfig
python3 "$src/scripts/check-config.py" "$src/config/router.seed" .config
echo PREPARED
