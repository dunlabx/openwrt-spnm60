# OpenWrt for Linksys SPNM60DU

Community firmware for the **SPNM60DU / M60DU-EU**, board **EWW703-A1-LS-XB**.
This port uses Linux 6.18.66, the kernel's native ATH12K driver and the
Qualcomm IPQ5332 networking stack. It is independent of Linksys and the
official OpenWrt release builds.

[![Support the Developer](https://img.shields.io/badge/❤️_Support_the_Developer-→-blue?style=for-the-badge)](https://dunlabx.github.io)

[Download from GitHub Releases](https://github.com/dunlabx/openwrt-spnm60/releases/tag/v1.0.3) ·
[Package catalog](https://dunlabx.github.io/openwrt-spnm60-kmods/) ·
[Module sources](https://github.com/dunlabx/openwrt-spnm60-kmods/tree/2958d4e11b225618892492b815fce2dd63edcd00/sources/1.0.0-rc1)

**Stable release 1.0.3** fixes the startup failure that prevented `ubusd`
from running in 1.0.2. **Do not install 1.0.2.** The previous recovery
release is [1.0.1](https://github.com/dunlabx/openwrt-spnm60/releases/tag/v1.0.1).

The Factory image booted after installation through the Linksys web
interface. Automatic boot acknowledgement, Ethernet, LuCI and both
radios worked on the test unit. On 5 GHz, channel 36 at 160 MHz passed
the radar check and clients connected. The Sysupgrade image passed
offline checks. A physical upgrade with settings retention is untested.

### Changes in 1.0.3

- Fixes how hostapd applies a new 5 GHz channel width. For a fixed US
  HE160 or EHT160 profile, hostapd can return after the radar exclusion
  ends if the entire channel is eligible. A required channel availability
  check can interrupt service. A saved 80 MHz profile stays at 80 MHz.
  Automatic return after a real radar event still needs hardware testing.
- Improves wireless firmware fault reporting. The cause of the earlier
  crashes remains open. Experimental recovery is disabled by default.
- Includes GNU nano 9.2. See the [source notes](SOURCES.md) for details.

Keep a known working recovery route. Use a wired connection and stable
power throughout installation. Do not install on another board revision.

| Component | Implementation |
|---|---|
| Platform | IPQ5332, `qualcommbe/ipq53xx`, `aarch64_cortex-a53` |
| Wireless | Native mac80211, cfg80211 and ATH12K. Integrated 2.4 GHz and QCN6432 5 GHz with factory calibration |
| Ethernet | WAN and three LAN ports through SSDK, NSS-PPE, NSS-DP/EDMA and QCA8084 |
| Management | LuCI, SSH and signed APK packages |
| Boot | NAND/UBI, automatic acknowledgement of a qualified boot and original bootloader recovery policy |

On a clean installation, isolate the unit from any existing DHCP server,
connect to a LAN port and open LuCI at
`http://192.168.1.1/`. Set a strong administrator password. Both radios
start disabled. Select the correct regulatory country and configure secure
wireless networks before enabling them. A retained configuration may use a
different address and radio state. The clean LAN uses `192.168.1.1/24`
(mask `255.255.255.0`), DHCP addresses `192.168.1.100` through
`192.168.1.249` and a 12-hour lease.

## Select the right file

Download one image and `SHA256SUMS` from the **same** release.
[Build records](reproducibility/v1.0.3/) include the installed package list,
resolved configurations, symbol versions and original build manifest.
On macOS, verify your download with the command for the chosen file.

```sh
grep '  openwrt-spnm60du-1.0.3-factory.img$' SHA256SUMS | shasum -a 256 -c -
grep '  openwrt-spnm60du-1.0.3-sysupgrade.bin$' SHA256SUMS | shasum -a 256 -c -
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
scp -O openwrt-spnm60du-1.0.3-sysupgrade.bin SHA256SUMS root@192.168.1.1:/tmp/
ssh root@192.168.1.1
```

Check the transferred file and preflight on the router.

```sh
cd /tmp
grep '  openwrt-spnm60du-1.0.3-sysupgrade.bin$' SHA256SUMS | sha256sum -c - &&
    sysupgrade -T /tmp/openwrt-spnm60du-1.0.3-sysupgrade.bin
```

Proceed only after both checks succeed, the installed handler identifies
the expected device and running partition, and the backup is safe. The
following command starts the upgrade with normal settings retention.

```sh
sysupgrade /tmp/openwrt-spnm60du-1.0.3-sysupgrade.bin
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
git checkout --detach v1.0.3
./build.sh
```

The [build](build.sh) produces **Factory** and **Sysupgrade** images,
`SHA256SUMS` and build records in **`out/release/`**. Move an existing
`out/` directory before rebuilding.

The clone includes [all 32 radio files](firmware/ath12k/NOTICE.md).
The build checks their [SHA-256 digests](config/radio.sha256) before
compilation and again in the finished images. It never downloads a
previous firmware image. Factory calibration stays on each device.

Docker uses a fresh case-sensitive volume with 12 build jobs and removes
the volume on exit. The [release script](scripts/release.sh) fetches
[pinned sources](SOURCES.md), builds the toolchain, kernel, packages and
images, then verifies the kernel ABI, boot inputs, image contents and
network defaults. Local APK signing keys and build timestamps can cause
byte differences between builds.

The [v1.0.3 tag](https://github.com/dunlabx/openwrt-spnm60/tree/v1.0.3)
pins the exact source used for both images. Its documentation records the
testing status at build time. See the [release notes](https://github.com/dunlabx/openwrt-spnm60/releases/tag/v1.0.3)
for subsequent hardware results. Use a Git clone so the build can verify
the source tree.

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

## Licensing

[GPL-2.0](LICENSE) applies to the board integration unless a file states
otherwise. Preserve the upstream OpenWrt, Linux and Qualcomm notices,
individual licenses, exceptions and dual-license terms in the source tree.
The included [Qualcomm radio files](firmware/ath12k/NOTICE.md) have separate terms.
[Build inputs and attribution](SOURCES.md) identify the release sources.

## Support

[![Support the Developer](https://img.shields.io/badge/❤️_Support_the_Developer-→-blue?style=for-the-badge)](https://dunlabx.github.io)
