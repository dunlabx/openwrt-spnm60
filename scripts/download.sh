#!/bin/bash
# SPDX-License-Identifier: GPL-2.0-only
# Seed OpenWrt's downloads with the published sources of this board.
set -euo pipefail
mkdir /out/downloads
if [ -d dl ]; then rmdir dl; fi
ln -s /out/downloads dl
fetch() {
    local file=$1 digest=$2 url=$3
    curl -qfsSL --proto '=https' --retry 4 -o "$file" "$url"
    printf '%s  %s\n' "$digest" "$file" | sha256sum -c -
}

modules=https://github.com/dunlabx/openwrt-spnm60-kmods
fetch /tmp/sources.tar 3b1ebb79bdf5b7db3dca9514849d75be335747c7ac622292a47d6084c4275629 \
    "$modules/releases/download/m32.165-sources/firmware-inputs-3b1ebb79bdf5.tar"
tar -xf /tmp/sources.tar -C /out/downloads --strip-components=1 dl/
rm /tmp/sources.tar
fetch dl/linux-6.18.66.tar.xz ec20b4abccab56c0656ae93aa869d650b3436edb6a88cf557b66fb44911811a9 \
    "$modules/releases/download/m32.165-sources/linux-6.18.66.tar.xz"
fetch dl/nano-9.2.tar.xz 05ecb99247b782e8a5b3a25ed4101dd034b0236902f7449bc9795b717642f7e9 \
    "https://sources.openwrt.org/nano-9.2.tar.xz"
ovpn=ovpn-backports-7.2.0.2026082800.tar.gz
fetch "dl/$ovpn" 81443f40d1d825e7d2bcb08b34f4f3269d288e4558f04543e4a56f7f697c7c4d \
    "https://dunlabx.github.io/openwrt-spnm60-kmods/sources/1.0.0-rc1/$ovpn"
