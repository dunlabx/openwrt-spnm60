# OpenWrt for Linksys SPNM60DU

Community firmware for the **SPNM60DU / M60DU-EU**, board **EWW703-A1-LS-XB**.
This port uses Linux 6.18.66, the kernel's native ATH12K driver and the
Qualcomm IPQ5332 networking stack. It is independent of Linksys and the
official OpenWrt release builds.

[![Support the Developer](https://img.shields.io/badge/❤️_Support_the_Developer-→-blue?style=for-the-badge)](https://dunlabx.github.io)

[Download from GitHub Releases](https://github.com/dunlabx/openwrt-spnm60/releases/tag/v1.0.1) ·
[Package catalog](https://dunlabx.github.io/openwrt-spnm60-kmods/) ·
[Module sources](https://github.com/dunlabx/openwrt-spnm60-kmods/tree/2958d4e11b225618892492b815fce2dd63edcd00/sources/1.0.0-rc1)

**Version 1.0.1 is the current stable release.** The owner confirmed that
preliminary hardware testing passed and accepted the firmware for daily use.
Extended testing is ongoing. The installation method and individual feature
results were not recorded.

Keep a known working recovery route. Use a wired connection and stable
power throughout installation. Do not install on another board revision.

| Component | Implementation |
|---|---|
| Platform | IPQ5332, `qualcommbe/ipq53xx`, `aarch64_cortex-a53` |
| Wireless | Native mac80211, cfg80211 and ATH12K. Integrated 2.4 GHz and QCN6432 5 GHz with factory calibration |
| Ethernet | WAN and three LAN ports through SSDK, NSS-PPE, NSS-DP/EDMA and QCA8084 |
| Management | LuCI, SSH and signed APK packages |
| Boot | NAND/UBI, automatic acknowledgement of a qualified boot and original bootloader recovery policy |

On a clean installation, connect to a LAN port and open LuCI at
`http://192.168.1.1/`. Set a strong administrator password. Both radios
start disabled. Select the correct regulatory country and configure secure
wireless networks before enabling them. A retained configuration may use a
different address and radio state. The clean LAN uses `192.168.1.1/24`
(mask `255.255.255.0`), DHCP addresses `192.168.1.100` through
`192.168.1.249` and a 12-hour lease.

## Select the right file

Download one image and `SHA256SUMS` from the **same** release.
[Build records](reproducibility/v1.0.1/) include the installed package list,
resolved configurations, symbol versions and original build manifest.
On macOS, verify your download with the command for the chosen file.

```sh
grep '  openwrt-spnm60du-1.0.1-factory.img$' SHA256SUMS | shasum -a 256 -c -
grep '  openwrt-spnm60du-1.0.1-sysupgrade.bin$' SHA256SUMS | shasum -a 256 -c -
```

Stop on any error. A checksum checks the file against the list.
The OEM wrapper carries format checksums and no vendor signature.

### From original Linksys firmware

1. Back up settings privately, verify the hardware label and use Ethernet.
2. In the original Linksys local web interface select the manual firmware
   update function. Choose only the verified **factory.img**.
3. If the updater refuses the file, stop. If accepted, allow the complete
   update and restart without disconnecting power. Check the LAN address
   and boot status before changing settings. Never restore a stock settings
   archive into OpenWrt.

### From this port's NAND OpenWrt

Use **sysupgrade.bin** only on a working installation with this port's
running-UBI upgrade handler. It updates the running UBI in place. A loss
of power can make it unbootable. Check the board, mounted root, boot
acknowledgement, available RAM and temporary space. Save a LuCI backup,
personal APK source files and a package list off-device first.

```sh
ubus call system board
df -h /tmp /overlay
grep MemAvailable /proc/meminfo
sysupgrade -l
apk list --installed
```

In LuCI use **System → Backup / Flash Firmware**, select the verified
sysupgrade file and keep settings. Review the validation result before
confirming. For legacy SCP and SSH, use
the current address if you changed it. Run these commands on your computer.

```sh
scp -O openwrt-spnm60du-1.0.1-sysupgrade.bin SHA256SUMS root@192.168.1.1:/tmp/
ssh root@192.168.1.1
```

Check the transferred file and preflight on the router.

```sh
cd /tmp
grep '  openwrt-spnm60du-1.0.1-sysupgrade.bin$' SHA256SUMS | sha256sum -c - &&
    sysupgrade -T /tmp/openwrt-spnm60du-1.0.1-sysupgrade.bin
```

Proceed only after both checks succeed, the installed handler identifies
the expected device and running partition, and the backup is safe. The
following command starts the upgrade with normal settings retention.

```sh
sysupgrade /tmp/openwrt-spnm60du-1.0.1-sysupgrade.bin
```

Never force a failed check. Reinstall optional packages for the new kernel
after the upgrade. Keep the old image until recovery and networking are verified.

## Packages

In **System → Software**, update the lists before installing a package.
The [default list](scripts/repositories.sh) contains eight untagged indexes.

- The six OpenWrt `aarch64_cortex-a53` snapshot feeds supply applications
  from base, packages, luci, routing, telephony and video.
- The [qualcommax/ipq50xx package index](https://downloads.openwrt.org/snapshots/targets/qualcommax/ipq50xx/packages/packages.adb)
  supplies the legacy iptables tools. This is a different OpenWrt target.
- The [signed module index](https://dunlabx.github.io/openwrt-spnm60-kmods/kmods/6.18.66-1-4b249e7e0537a469b92ab2db872bdcb1/packages.adb)
  contains 182 optional packages for kernel ABI `4b249e7e0537a469b92ab2db872bdcb1`.

Fresh boots and upgrades that keep settings use the same defaults.
The first-boot script refreshes managed entries, removes duplicate and stale
board target and project module feeds, and preserves unrelated user entries that the old firmware backed up.
Put personal sources in `/etc/apk/repositories.d/customfeeds.list` and
check `sysupgrade -l` before upgrading. Back up any other lists separately.
A new image cannot restore files omitted by the previous installer.
Check custom entries for conflicting providers. Both the OpenWrt snapshot
key and the project public key ship in the image.

| Feature | Packages to select in LuCI |
|---|---|
| Legacy IPv4 or IPv6 firewall tools | `iptables-zz-legacy` or `ip6tables-zz-legacy`. Both use `xtables-legacy` |
| WireGuard | `kmod-wireguard`, `wireguard-tools`, `luci-proto-wireguard` |
| Tailscale | `tailscale` and its `kmod-tun` dependency |
| SQM | `luci-app-sqm`, `sqm-scripts`, `kmod-sched-cake` |

Install only the features you need. Review the transaction before confirming.
The foreign index is untagged so LuCI can resolve dependencies normally.
It can also offer unrelated system updates. **Never use Upgrade all or
`apk upgrade` on this mixed set of feeds.** Do not replace the kernel,
board files, libc, boot helpers, wireless firmware, radio or Ethernet drivers
with packages from another target. Use a matching firmware release to update
the system. Stop on signature, ABI or dependency errors or any proposed
system replacement. Never override those checks or add a foreign kmod feed.
Upstream snapshots change over time.

## Recovery and limitations

If an update fails, leave a running system powered, save the error and
verify that the correct image was used. If boot fails, let the bootloader
complete its normal recovery process. Avoid repeated forced power cycles.
The alternate slot may be unavailable. If a known good installation starts,
check its LAN address (default `http://192.168.1.1/` on this port),
verify which system is running and use its supported update method.
If neither works, stop and seek board-specific recovery help with sanitized
boot output. Never erase NAND or alter boot selectors manually.

Both radios, boot acknowledgement and Ethernet have operated on this board
with the same hardware design. Package installation was checked with the
LuCI backend in an isolated ARM64 environment. Verify that services work on
your device after setup. Earlier board testing recorded 0% idle ICMP loss
and 6.72–7.07% Speedtest loss under load. The cause remains open. Bluetooth and third-party target kernel modules are unsupported.

## Build on native ARM64 Linux

Use a native ARM64 Linux Docker engine with Git, internet access, 8 GB of
RAM and at least 20 GiB of free build space. Start from a dedicated clone.

```sh
git clone https://github.com/dunlabx/openwrt-spnm60.git
cd openwrt-spnm60
./build.sh
```

Find the Factory and Sysupgrade images in **`out/release/`**. The
[launcher](build.sh) builds the [Docker environment](Dockerfile), runs
12 jobs on a fresh case-sensitive volume and removes that volume when the
container exits. Move any existing `out/` directory before building again.

For a pinned rebuild use the **build commit linked in the
[release notes](https://github.com/dunlabx/openwrt-spnm60/releases/tag/v1.0.1)**.
The original tag records the firmware as shipped. Its download scripts
refer to retired assets. Use a Git clone for the source checks.

The [release script](scripts/release.sh) checks the source inventory,
fetches pinned OpenWrt and feed revisions, applies the board patch and
verifies the resulting Git tree and all nine boot acknowledgement inputs.
It [downloads source archives](scripts/download.sh) and automatically
[extracts the radio firmware](scripts/firmware.py) from the published
1.0.1 Sysupgrade image. It verifies the complete image before parsing it,
then checks [all 32 files](config/radio.sha256). No private files or manual
downloads are required. Factory calibration stays on each device.

The build compiles host tools, the cross compiler, Linux, drivers, userspace
and optional packages. It checks module dependencies, the actual kernel ABI,
both image envelopes, the boot FIT and DTB, the shared UBI payload, radio
contents, keys and default and restored settings. Files under `out/release/`
include both images, `SHA256SUMS`, `BUILD_MANIFEST.json`, the package manifest,
resolved configurations, symbol versions, ABI and source references.
The OpenWrt base identifies as SNAPSHOT. This board revision is
`spnm60du-1.0.1-640631455819`.

Run the separate [online release check](scripts/test-packages.py) with the
same checkout and output. This contacts the live package indexes. It uses
temporary copies of the extracted ARM64 system to run the LuCI package
handler and checks the published module catalogs, signatures, dependencies,
module bytes and installed versions. No router is needed.

```sh
docker run --rm --platform linux/arm64 \
  -v "$PWD:/src:ro" -v "$PWD/out:/out" \
  spnm60-builder python3 -B /src/scripts/test-packages.py
```

Local APKs in `out/matched-apks/` use a fresh build key. The images trust
the published project and snapshot keys. Keep the local output private.
Only distribute reviewed images and corresponding sources. A changed ABI
requires a separately signed, verified feed at its new URL. Preserve older
feeds and their sources. See the [module publisher](https://github.com/dunlabx/openwrt-spnm60-kmods#readme).
The build needs external servers. Fresh keys and upstream host tools can
produce byte differences between builds.

## Licensing

[GPL-2.0](LICENSE) applies to the board integration unless a file states
otherwise. Preserve the upstream OpenWrt, Linux and Qualcomm notices,
individual licenses, exceptions and dual-license terms in the source tree.
Radio firmware has separate licensing and is excluded from the source tree.
[Build inputs and attribution](SOURCES.md) identify the release sources.

## Support

[![Support the Developer](https://img.shields.io/badge/❤️_Support_the_Developer-→-blue?style=for-the-badge)](https://dunlabx.github.io)
