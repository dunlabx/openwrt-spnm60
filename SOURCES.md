# Release sources for 1.0.3

[Tag v1.0.3](https://github.com/dunlabx/openwrt-spnm60/tree/v1.0.3)
pins firmware commit `23dd1391f2e83c74a66b563a3609a9a2e4b68bdf`.
Follow the [build procedure](README.md#build-on-native-arm64-linux) from a
clean clone. The board, hostapd and WCSS patches together produce OpenWrt
tree `a7262ba6c0efc9777cd5f587c95224311aa8c380`.

Version 1.0.3 stages the board overlay from the Git tree with a fixed mask.
The build checks root ownership and directory and file modes in the actual
SquashFS shared by the Factory and Sysupgrade images. It starts the packaged
`ubusd` as UID and GID 81 in a disposable root and runs a bounded client
request. These checks cover a startup failure in 1.0.2. The Factory image
subsequently booted on the board. Physical Sysupgrade, configuration
retention and recovery remain unverified.

The [hostapd delta](patches/dfs-return.patch) applies after the 1.0.1 board
patch. [Preparation](scripts/prepare.sh) checks the [combined tree](config/openwrt.tree).
The [WCSS changes](patches/wcss-recovery.patch) add board-specific SMEM
fault reporting and an experimental coordinated reset after a root crash.
It defaults to off. The built-in MPD parameter `spnm60_recover_once` arms
one attempt for a supervised lab session. Only open, registered single-radio
groups with known child ownership qualify. The trial preserves delegated
boot, waits for new service and firmware readiness and checks MAC restart
completion. A failed transaction can leave radios offline. No production
reliability or prevention of the initiating firmware fault is claimed.
Regulatory checks still apply. A saved 80 MHz profile stays at 80 MHz.

The build includes GNU nano 9.2 from the pinned packages feed together
with libncurses6 and terminfo. The source archive is verified against the
feed digest. The Linux version, module configuration and feed policy remain
those of 1.0.1. Check the measured ABI and symbols after building.

To test in the ARM64
builder, run [test-dfs.sh](scripts/test-dfs.sh) with the patched hostapd source
directory and the package's files/hostapd.uc as arguments. Provide ucode on
PATH and the ucode and json-c include paths in CPPFLAGS.

## Source manifest for 1.0.3

| Input | Identity |
|---|---|
| [OpenWrt](https://github.com/openwrt/openwrt/tree/d6f8e7b7bef8307011b7fb58e68370a4ac5e4663) | d6f8e7b7bef8307011b7fb58e68370a4ac5e4663 |
| [Board delta](patches/spnm60du.patch) | Applies to that base. Original tree is listed below. |
| [Packages](https://github.com/openwrt/packages/tree/6e46ddbe2ddaee2b4381dbf1a5046ef942b8265b) | 6e46ddbe2ddaee2b4381dbf1a5046ef942b8265b |
| [LuCI](https://github.com/openwrt/luci/tree/d24568155976063c56ad001a0bd5d10ab4880f3e) | d24568155976063c56ad001a0bd5d10ab4880f3e |
| Linux 6.18.66 | SHA-256 `ec20b4abccab56c0656ae93aa869d650b3436edb6a88cf557b66fb44911811a9` |
| OpenVPN backports 7.2.0.2026082800 | SHA-256 `81443f40d1d825e7d2bcb08b34f4f3269d288e4558f04543e4a56f7f697c7c4d` |
| [GNU nano 9.2](https://sources.openwrt.org/nano-9.2.tar.xz) | SHA-256 `05ecb99247b782e8a5b3a25ed4101dd034b0236902f7449bc9795b717642f7e9` |
| Compiler | OpenWrt GCC 14.4.0, musl, ARM64. SOURCE_DATE_EPOCH 1797724800 |
| [Release key](config/release-key.pem) | SHA-256 `01ad84805fced34a130b9530a3ba235c61d170cc18c6d78771a22a4674d83158` |

The patch includes native IPQ5332 and QCN6432 support, board device tree and
clock providers, the Qualcomm Ethernet sources, RX buffer lifetime changes,
the Linksys image format, NAND upgrade handler and qualified boot acknowledgement.
The NFS RPC security package includes both Kerberos support objects required
by this kernel. Generic OpenWrt recipes, download hashes, licensing metadata and
copyright notices remain in the assembled source.

[Corresponding source, resolved configs and build scripts](https://github.com/dunlabx/openwrt-spnm60-kmods/tree/2958d4e11b225618892492b815fce2dd63edcd00/sources/1.0.0-rc1)
are available independently of this checkout. The [package manifest](https://dunlabx.github.io/openwrt-spnm60-kmods/kmods/6.18.66-1-4b249e7e0537a469b92ab2db872bdcb1/MANIFEST.json)
records exact versions and dependencies. The [Linux source archive](https://github.com/dunlabx/openwrt-spnm60-kmods/releases/download/m32.165-sources/linux-6.18.66.tar.xz)
is shared with the earlier module distribution. Module source and build
inputs retain the RC1 label. The 1.0.3 build compiles the modules again,
checks their contents against the published packages and uses the existing
catalog only for the matching ABI. The local APK signatures differ.

## Reconstructing the 1.0.1 firmware

Use the [1.0.1 source revision](https://github.com/dunlabx/openwrt-spnm60/tree/13398ce164b0803b2755eaf417cc75df6a860be3) for these instructions.

Use the [1.0.1 build procedure](https://github.com/dunlabx/openwrt-spnm60/blob/13398ce164b0803b2755eaf417cc75df6a860be3/README.md#build-on-native-arm64-linux)
and [repository generator](https://github.com/dunlabx/openwrt-spnm60/blob/13398ce164b0803b2755eaf417cc75df6a860be3/scripts/repositories.sh) for that revision.
The public OpenWrt base plus the patch yields tree
`640631455819f77e03159417d7bc007a594625cd`. The same tree is available
as [openwrt-source.tar.xz](https://dunlabx.github.io/openwrt-spnm60-kmods/sources/1.0.0-rc1/openwrt-source.tar.xz).
The board overlay sets LAN to 192.168.1.1/24 on first configuration
and preserves custom lists for future upgrades. The runtime package feeds
are generated from the resolved kernel ABI.
Fresh builds generate their own keys and may differ at the byte level.

The [source supplement](https://github.com/dunlabx/openwrt-spnm60-kmods/releases/download/m32.165-sources/firmware-inputs-3b1ebb79bdf5.tar)
contains pinned LuCI and packages feed snapshots, 56 upstream source
downloads, a package license inventory and internal checksums. Its SHA-256
is `3b1ebb79bdf5b7db3dca9514849d75be335747c7ac622292a47d6084c4275629`.
To inspect it, verify this digest before extracting to an empty directory,
then run `sha256sum -c SHA256SUMS` there. The archive retains its original
inventory and historical publication details. Use the link above for downloads.

The [source downloader](scripts/download.sh) verifies the supplement, Linux
and [OpenVPN backports](https://dunlabx.github.io/openwrt-spnm60-kmods/sources/1.0.0-rc1/ovpn-backports-7.2.0.2026082800.tar.gz)
by SHA-256. GitHub supplies the three pinned Git checkouts. OpenWrt mirrors
and upstream projects supply additional build tools and recipe inputs.
Docker Hub and Debian supply the build environment.

## Release records

The [1.0.3 build records](reproducibility/v1.0.3/) preserve the original
checksums, package list, configurations, kernel ABI, symbols and manifest.
The [1.0.3 release](https://github.com/dunlabx/openwrt-spnm60/releases/tag/v1.0.3)
contains Factory, Sysupgrade and a two-image `SHA256SUMS`. Follow the
[download checks](README.md#select-the-right-file) for one image, or run
`sha256sum -c SHA256SUMS` in a directory containing all three files.

For the full build check, copy the eight files in `reproducibility/v1.0.3/`
to a separate directory. Add both images and the original
[tagged SOURCES.md](https://github.com/dunlabx/openwrt-spnm60/blob/v1.0.3/SOURCES.md).
Run `sha256sum -c SHA256SUMS` there using the full list from the build
records. These records predate hardware testing. The release notes
describe the later Factory installation.

The [1.0.1 build records](reproducibility/v1.0.1/) preserve the original
manifest, package versions, OpenWrt and Linux configurations, ABI, symbol
versions and full checksum list. The original
[source inventory](https://github.com/dunlabx/openwrt-spnm60/blob/cc0268770844e6332a4c755153380c2ba1ca404f/SOURCES.md)
is part of the unchanged firmware tag. The 1.0.1 images are no longer published.
Use the [maintained 1.0.1 revision](https://github.com/dunlabx/openwrt-spnm60/tree/13398ce164b0803b2755eaf417cc75df6a860be3)
for a pinned rebuild. It preserves the board patch, configuration,
runtime overlay, repository generator and boot inputs.

The [earlier records](reproducibility/v1.0.0/) preserve the previous manifests
and checksums. Their source tar is the identical supplement linked above.
The [legacy module sources](https://github.com/dunlabx/openwrt-spnm60-kmods/tree/2958d4e11b225618892492b815fce2dd63edcd00/sources/legacy-build)
supply the original build inputs for the older 12-package catalog.

## Radio firmware

The checkout contains the [26 IPQ5332 files](firmware/ath12k/IPQ5332/SHA256SUMS)
and [six QCN6432 files](firmware/ath12k/QCN6432/SHA256SUMS) used by both v1.0.1 and v1.0.3.
No existing firmware image is required. To check the files separately,
run this command from the repository root on Linux.

```sh
(cd firmware/ath12k && sha256sum -c ../../config/radio.sha256)
```

The [source check](scripts/source-check.py) verifies the pinned
[manifest](config/radio.sha256), both chip inventories and each binary
before downloading build inputs. The [build](scripts/build.sh) copies
only the listed files into `lib/firmware/ath12k/` and checks them again.
The [image verifier](scripts/verify.py) compares the shared root filesystem
of both formats with the same manifest. New build records identify the
repository path, manifest digest and individual hashes. Factory calibration
remains on the device.

## Notices

The board integration is distributed under [GPL-2.0](LICENSE) except where
individual terms apply. The assembled OpenWrt tree includes COPYING and
LICENSES. Linux includes its license texts and syscall exception. Retain
original copyright, attribution and license notices when redistributing.
NSS-DP, NSS-PPE and SSDK declare dual BSD/GPL module licensing. Refer to
the source headers for individual terms. The signed APK index and the
firmware manifest identify the exact distributed packages. See the
[Qualcomm radio firmware notices](firmware/ath12k/NOTICE.md) for the
separately licensed binary files.
