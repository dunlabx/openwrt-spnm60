#!/bin/bash
# SPDX-License-Identifier: GPL-2.0-only
# Offline unit tests only. Pass the fully patched hostapd source directory
# and the prepared package/network/services/hostapd/files/hostapd.uc.
# Set CPPFLAGS for the ucode and json-c include directories.
set -euo pipefail
test "$(uname -sm)" = 'Linux aarch64'
here=$(cd "$(dirname "$0")" && pwd)
uc=$(realpath "$2")
cd "$1"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
flags=(-D_GNU_SOURCE -DHOSTAPD -DNEED_AP_MLME -DCONFIG_IEEE80211AC
       -DCONFIG_IEEE80211AX -DCONFIG_IEEE80211BE -I. -Isrc -Isrc/utils
       -Werror=implicit-function-declaration -Werror=incompatible-pointer-types)
gcc "${flags[@]}" ${CPPFLAGS:-} -fsyntax-only src/ap/dfs.c src/ap/hostapd.c \
    hostapd/config_file.c hostapd/ctrl_iface.c
gcc "${flags[@]}" ${CPPFLAGS:-} -O1 -DCONFIG_NO_STDOUT_DEBUG -DCONFIG_NO_WPA_MSG \
    -ffunction-sections -fdata-sections -Wl,--gc-sections \
    -fsanitize=address,undefined -fno-sanitize-recover=all -fno-omit-frame-pointer \
    "$here/test-dfs.c" src/common/hw_features_common.c src/utils/common.c \
    src/common/ieee802_11_common.c -o "$tmp/dfs"
"$tmp/dfs"

# Exercise the real ucode functions with only the daemon imports stubbed.
sed -n -e '/^function radio_dfs_restore(/,/^}/p' \
       -e '/^function iface_gen_config(/,/^}/p' \
       -e '/^function iface_freq_info(/,/^}/p' \
       -e '/^const radio_chan_fields = /,/^];/p' \
       -e '/^function radio_line_is_chan(/,/^}/p' \
       -e '/^function radio_base(/,/^}/p' \
       -e '/^function radio_reload_class(/,/^}/p' "$uc" > "$tmp/functions.uc"
sed "/^\\/\\/ Include hostapd.uc functions here/r $tmp/functions.uc" \
    "$here/test-dfs.uc" > "$tmp/tests.uc"
ucode "$tmp/tests.uc"
