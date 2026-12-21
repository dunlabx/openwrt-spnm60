# Source manifest for 1.0.0

| Input | Identity |
|---|---|
| [OpenWrt](https://github.com/openwrt/openwrt/tree/d6f8e7b7bef8307011b7fb58e68370a4ac5e4663) | d6f8e7b7bef8307011b7fb58e68370a4ac5e4663 |
| [Board delta](patches/spnm60du.patch) | Applies to that base. [Expected tree](config/openwrt.tree) |
| [Packages](https://github.com/openwrt/packages/tree/6e46ddbe2ddaee2b4381dbf1a5046ef942b8265b) | 6e46ddbe2ddaee2b4381dbf1a5046ef942b8265b |
| [LuCI](https://github.com/openwrt/luci/tree/d24568155976063c56ad001a0bd5d10ab4880f3e) | d24568155976063c56ad001a0bd5d10ab4880f3e |
| Linux 6.18.66 | SHA-256 `ec20b4abccab56c0656ae93aa869d650b3436edb6a88cf557b66fb44911811a9` |
| OpenVPN backports 7.2.0.2026082800 | SHA-256 `81443f40d1d825e7d2bcb08b34f4f3269d288e4558f04543e4a56f7f697c7c4d` |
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
inputs retain the RC1 label because the release reuses the exact binaries.

## Reconstructing the firmware

Use this tag's [build procedure](README.md#build-on-native-arm64-linux)
and [repository generator](scripts/repositories.sh) for the final defaults.
The public OpenWrt base plus the patch yields tree
`640631455819f77e03159417d7bc007a594625cd`. The same tree is available
as [openwrt-source.tar.xz](https://dunlabx.github.io/openwrt-spnm60-kmods/sources/1.0.0-rc1/openwrt-source.tar.xz).
The installed kernel, modules, APK database and boot components are unchanged.
Only the repository list and board revision strings differ in the final filesystem.
Fresh builds generate their own keys and may differ at the byte level.

The [release](https://github.com/dunlabx/openwrt-spnm60/releases/tag/v1.0.0)
includes `source-inputs-1.0.0.tar` with pinned LuCI and packages feed
snapshots, 56 upstream source downloads, a package license inventory and
internal checksums. Verify the outer archive against `SHA256SUMS`, extract
to an empty directory and run `sha256sum -c SHA256SUMS` there. The files
under `dl/` use the names expected by the OpenWrt recipes. Additional
host tools and compiler prerequisites are fetched during a normal build.
The live package indexes are separate from the pinned build inputs.

## Notices

The board integration is distributed under [GPL-2.0](LICENSE) except where
individual terms apply. The assembled OpenWrt tree includes COPYING and
LICENSES. Linux includes its license texts and syscall exception. Retain
original copyright, attribution and license notices when redistributing.
NSS-DP, NSS-PPE and SSDK declare dual BSD/GPL module licensing. Refer to
the source headers for individual terms. The signed APK index and the
firmware manifest identify the exact distributed packages. The original
radio firmware is separately licensed for inclusion in the images. It is
excluded from these source archives. Factory calibration stays on the device.
