# OpenWrt for Linksys SPNM60DU

Community firmware for the **SPNM60DU / M60DU-EU**, board **EWW703-A1-LS-XB**.
This port uses Linux 6.18.66, the kernel's native ATH12K driver and the
Qualcomm IPQ5332 networking stack. It is independent of Linksys and the
official OpenWrt release builds.

[Download from GitHub Releases](https://github.com/dunlabx/openwrt-spnm60/releases/tag/v1.0.0) ·
[Package catalog](https://dunlabx.github.io/openwrt-spnm60-kmods/) ·
[Module sources](https://github.com/dunlabx/openwrt-spnm60-kmods/tree/2958d4e11b225618892492b815fce2dd63edcd00/sources/1.0.0-rc1)

**Version 1.0.0** uses the hardware-tested RC1 kernel, drivers and boot code.
The final release adds a package source and updates version information.
The owner confirmed overall RC1 acceptance. Installation from stock and
a separate physical test of the final images have not been confirmed.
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
different address and radio state.

## Select the right file

Download one image and `SHA256SUMS` from the **same** release. The release
also supplies the package manifest and build information. On macOS, verify
the selected file in the download directory with the appropriate command.

```sh
grep '  openwrt-spnm60du-1.0.0-factory.img$' SHA256SUMS | shasum -a 256 -c -
grep '  openwrt-spnm60du-1.0.0-sysupgrade.bin$' SHA256SUMS | shasum -a 256 -c -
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
confirming. For SSH, substitute the router's actual LAN address.

```sh
scp -O openwrt-spnm60du-1.0.0-sysupgrade.bin SHA256SUMS root@192.168.1.1:/tmp/
```

Check the transferred file and preflight on the router.

```sh
cd /tmp
grep '  openwrt-spnm60du-1.0.0-sysupgrade.bin$' SHA256SUMS | sha256sum -c - &&
    sysupgrade -T /tmp/openwrt-spnm60du-1.0.0-sysupgrade.bin
```

Proceed only after both checks succeed, the installed handler identifies
the expected device and running partition, and the backup is safe. The
following command starts the upgrade with normal settings retention.

```sh
sysupgrade /tmp/openwrt-spnm60du-1.0.0-sysupgrade.bin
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
OpenWrt target and project module feeds, and preserves unrelated user entries.
Check custom entries for conflicting providers. Both the OpenWrt snapshot
key and the project public key ship in the image.

| Feature | Packages to select in LuCI |
|---|---|
| Legacy IPv4 or IPv6 firewall tools | `iptables-zz-legacy` or `ip6tables-zz-legacy`. Both use `xtables-legacy` |
| WireGuard | `kmod-wireguard`, `wireguard-tools`, `luci-proto-wireguard` |
| Tailscale | `tailscale` with automatic TUN dependency |
| SQM | `luci-app-sqm` and `sqm-scripts` |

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
verify which system is running and use its supported update method.
If neither works, stop and seek board-specific recovery help with sanitized
boot output. Never erase NAND or alter boot selectors manually.

Both radios, boot acknowledgement and Ethernet have operated on this board
with the same hardware design. Package installation was checked with the
LuCI backend in an isolated ARM64 environment. Verify that services work on
your device after setup. Earlier board testing recorded 0% idle ICMP loss
and 6.72–7.07% Speedtest loss under load. The cause remains open. Bluetooth and third-party target kernel modules are unsupported.

## Build on native ARM64 Linux

Use Docker with a fresh case-sensitive volume. The [Dockerfile](Dockerfile)
provides the build dependencies. The [preparation script](scripts/prepare.sh)
pins OpenWrt, packages and LuCI, applies the [board patch](patches/spnm60du.patch)
and verifies the resulting Git tree. The [seed](config/router.seed) selects
the board and optional packages. The [release script](scripts/release.sh)
builds the tools, compiler, kernel, images and separate APKs. The OpenWrt
base identifies itself as SNAPSHOT. The board revision for this release is
`spnm60du-1.0.0-640631455819`.

Supply the licensed radio files under `RADIO`, relative to the
`lib/firmware/ath12k` directory of a compatible authorized firmware copy.
[File names and hashes](config/radio.sha256) define the exact inputs.
Keep factory calibration on the device. Use a clean checkout and an empty
output directory. The build needs internet access for upstream sources.

```sh
export RADIO=/absolute/path/to/ath12k
docker build --platform linux/arm64 -t spnm60-builder .
mkdir out
volume=$(docker volume create)
docker run --rm --platform linux/arm64 \
  -v "$volume:/build" -v "$PWD:/src:ro" -v "$PWD/out:/out" \
  -v "$RADIO:/radio:ro" spnm60-builder bash /src/scripts/release.sh
```

Outputs include `out/release/`, the resolved configurations, kernel ABI,
symbol table and `out/matched-apks/`. A personal build generates its own
package key. The distribution public key also verifies the matching
published feed. Changed kernel options require a matching feed and review
before distribution. Never publish the build volume or signing key.
See the [publisher](https://github.com/dunlabx/openwrt-spnm60-kmods#readme)
for index signing, source availability and verification.

## Licensing

[GPL-2.0](LICENSE) applies to the board integration unless a file states
otherwise. Preserve the upstream OpenWrt, Linux and Qualcomm notices,
individual licenses, exceptions and dual-license terms in the source tree.
Radio firmware has separate licensing and is excluded from the source tree.
[Build inputs and attribution](SOURCES.md) identify the release sources.
