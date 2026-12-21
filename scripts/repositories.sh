#!/bin/bash
# SPDX-License-Identifier: GPL-2.0-only
set -eu
abi=$1
[[ "$abi" =~ ^[a-f0-9]{32}$ ]] || exit 1
for feed in base packages luci routing telephony video; do
    echo "https://downloads.openwrt.org/snapshots/packages/aarch64_cortex-a53/$feed/packages.adb"
done
echo "https://downloads.openwrt.org/snapshots/targets/qualcommax/ipq50xx/packages/packages.adb"
echo "https://dunlabx.github.io/openwrt-spnm60-kmods/kmods/6.18.66-1-$abi/packages.adb"
