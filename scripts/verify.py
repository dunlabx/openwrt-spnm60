#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Verify the two finished images and run first-boot tests on a disposable root."""
import json
import os
from pathlib import Path
import shutil
import stat
import subprocess
import tarfile
import tempfile
import time

from firmware import RADIO_MANIFEST, RADIO_SOURCE, RADIOS, SOURCE, manifest, require, sha

OUT = Path('/out')
RELEASE = OUT / 'release'
VERSION = (SOURCE / 'config/version').read_text().strip()
TREE = (SOURCE / 'config/openwrt.tree').read_text().strip()
ABI = (OUT / 'kernel.abi').read_text().strip()
REV = f'spnm60du-{VERSION}-{TREE[:12]}'
PIN = f'kernel=6.18.66~{ABI}-r1'
ARCH = 'aarch64_cortex-a53'
FEEDS = [f'https://downloads.openwrt.org/snapshots/packages/{ARCH}/{name}/packages.adb'
         for name in 'base packages luci routing telephony video'.split()] + [
    'https://downloads.openwrt.org/snapshots/targets/qualcommax/ipq50xx/packages/packages.adb',
    f'https://dunlabx.github.io/openwrt-spnm60-kmods/kmods/6.18.66-1-{ABI}/packages.adb']
PREFIX = 'sysupgrade-linksys,spnm60du/'
PEB = 128 * 1024


def run(*args):
    return subprocess.check_output(args, text=True).strip()


def rootfs(ubi):
    """Read the dynamic ubi_rootfs volume using this board's 2 KiB page geometry."""
    require(0 < len(ubi) <= 162 * 1024**2 and len(ubi) % PEB == 0, 'UBI size')
    blocks = {}
    for start in range(0, len(ubi), PEB):
        block = ubi[start:start + PEB]
        vid = block[2048:2112]
        require(block[:4] == b'UBI#' and vid[:4] == b'UBI!', 'UBI header')
        key = (int.from_bytes(vid[8:12], 'big'), int.from_bytes(vid[12:16], 'big'))
        require(key not in blocks, 'duplicate erase block')
        blocks[key] = (vid[5], block[4096:])
    tables = [blocks[0x7fffefff, n][1][:128 * 172] for n in (0, 1)]
    require(tables[0] == tables[1], 'volume table mismatch')
    for vol in range(128):
        record = tables[0][vol * 172:(vol + 1) * 172]
        if record[16:16 + int.from_bytes(record[14:16], 'big')] == b'ubi_rootfs':
            count = int.from_bytes(record[:4], 'big')
            require(0 < count <= len(blocks) and
                    sum(k[0] == vol for k in blocks) == count, 'root volume size')
            require(all(blocks[vol, i][0] == 1 for i in range(count)), 'volume type')
            data = b''.join(blocks[vol, i][1] for i in range(count))
            size = int.from_bytes(data[40:48], 'little')
            require(data[:4] == b'hsqs' and 96 <= size <= len(data), 'SquashFS bounds')
            return data[:size]
    raise ValueError('missing ubi_rootfs')


def check_overlay_modes(root):
    # A checkout may legitimately use a private umask. Only Git records
    # which regular files should be executable in this reviewed overlay.
    entries = run('git', '-c', f'safe.directory={SOURCE}', '-C', SOURCE,
                  'ls-tree', '-r', '-t', 'HEAD:files')
    expected = {'.': stat.S_IFDIR | 0o755}
    for line in entries.splitlines():
        fields, name = line.split('\t', 1)
        mode = int(fields.split()[0], 8)
        require(mode in (0o040000, 0o100755, 0o100644), f'overlay type {name}')
        expected[name] = stat.S_IFDIR | 0o755 if stat.S_ISDIR(mode) else mode
    for name, mode in expected.items():
        st = (root / name).lstat()
        require((st.st_mode, st.st_uid, st.st_gid) == (mode, 0, 0),
                f'rootfs /{name} mode {st.st_mode:o}, expected {mode:o} and root ownership')
    print('PASS root and overlay permissions', len(expected))


def check_ubusd(root):
    # procd drops privileges before exec and waits for ubus before init.
    # Exercise both the loader and the socket in the extracted filesystem.
    accounts = (root / 'etc/passwd').read_text().splitlines()
    user = [s.split(':') for s in accounts if s.startswith('ubus:')]
    require(len(user) == 1 and user[0][2:4] == ['81', '81'] and
            user[0][5] == '/var/run/ubus', 'ubus service identity')
    home = root / 'tmp/run/ubus'
    home.mkdir(mode=0o755, parents=True)
    os.chown(home, 81, 81)
    sock = home / 'ubus.sock'
    with subprocess.Popen(['chroot', '--userspec=81:81', '--groups=81', root,
                           '/sbin/ubusd'], stdin=subprocess.DEVNULL) as daemon:
        try:
            deadline = time.monotonic() + 5
            while not sock.is_socket():
                require(daemon.poll() is None, f'ubusd exited {daemon.returncode}')
                require(time.monotonic() < deadline, 'ubus socket timeout')
                time.sleep(0.05)
            subprocess.run(['chroot', root, '/bin/ubus', 'list'], check=True,
                           stdout=subprocess.DEVNULL, timeout=5)
            require(daemon.poll() is None, 'ubusd exited during client call')
        finally:
            if daemon.poll() is None:
                daemon.terminate()
                try:
                    daemon.wait(timeout=2)
                except subprocess.TimeoutExpired:
                    daemon.kill()
                    daemon.wait()
    print('PASS packaged ubusd running as 81:81 and ubus client round trip')


def defaults(root):
    def shell(*args):
        return run('chroot', root, '/bin/sh', '-ec',
                   'export PATH=/usr/sbin:/usr/bin:/sbin:/bin\n' + '\n'.join(args))

    (root / 'dev/null').touch()
    require('9.2' in shell('/usr/bin/nano --version'), 'nano executable')
    require('dfs_restore=1' in (root / 'usr/share/hostap/hostapd.uc').read_text(),
            'hostapd DFS configuration')
    (root / 'tmp/sysinfo').mkdir(parents=True)
    (root / 'tmp/sysinfo/board_name').write_text('linksys,spnm60du-qsdk\n')
    (root / 'tmp/lock').mkdir()
    (root / 'tmp/run').mkdir(exist_ok=True)
    conf = root / 'etc/apk/repositories.d'
    dist = conf / 'distfeeds.list'
    legacy = root / 'etc/apk/repositories'
    require(dist.read_text().splitlines() == FEEDS, 'repository defaults')
    for path in [legacy, *conf.glob('*.list')]:
        if path.exists() and path != dist:
            require(not any(s.strip() and not s.lstrip().startswith('#')
                            for s in path.read_text().splitlines()), str(path))
    shutil.copytree(conf, root / 'rom/etc/apk/repositories.d')
    migrate = '. /etc/uci-defaults/98_spnm60_apk'
    shell('/bin/config_generate', migrate)
    require(dist.read_text().splitlines() == FEEDS, 'fresh feeds')
    wanted = {'network.lan.ipaddr': '192.168.1.1/24', 'network.lan.proto': 'static',
              'network.lan.device': 'br-lan', 'network.wan.device': 'eth0',
              'network.wan.proto': 'dhcp', 'dhcp.lan.start': '100',
              'dhcp.lan.limit': '150', 'dhcp.lan.leasetime': '12h',
              'dhcp.lan.dhcpv4': 'server', 'dhcp.lan.interface': 'lan'}
    for key, val in wanted.items():
        require(shell('uci get ' + key) == val, key)
    require('eth1' in shell('uci get network.@device[0].ports').split(), 'LAN port')
    shell('uci set network.lan.ipaddr=10.22.33.1/24', 'uci set dhcp.lan.start=22',
          'uci set network.wan.metric=7', 'uci commit', 'rm /etc/board.json')
    saved = {p: p.read_bytes() for p in (root / 'etc/config').glob('*')
             if p.name in ('network', 'dhcp')}
    paths = [dist, conf / 'customfeeds.list', conf / 'user.list', legacy]
    for i, path in enumerate(paths):
        path.write_text(f'@qualcommax {FEEDS[-2]}\n{FEEDS[-1].replace(ABI, "old")}\n'
                        f'{FEEDS[0]}\n# keep\nhttps://example.org/user/{i}\n')
    for _ in range(2):
        shell('/bin/config_generate', migrate)
        require(all(p.read_bytes() == data for p, data in saved.items()), 'retained settings')
        for i, path in enumerate(paths):
            expected = (FEEDS if i == 0 else []) + ['# keep', f'https://example.org/user/{i}']
            require(list(filter(None, path.read_text().splitlines())) == expected, str(path))
    print('PASS fresh UCI, retained network, DHCP and custom repositories')


def check_root(root):
    require((root / 'etc/openwrt_version').read_text().strip() == REV, 'release revision')
    require(PIN in (root / 'etc/apk/world').read_text().splitlines(), 'kernel dependency')
    keys = {p.name: sha(p.read_bytes()) for p in (root / 'etc/apk/keys').iterdir()}
    require(keys == {
        'openwrt-snapshots.pem': 'ec0b8a34856a67c124dcc3bfc6717b4c0b7e60c237028f26b5daf0eb489f4bae',
        'public-key.pem': sha((SOURCE / 'config/release-key.pem').read_bytes())
    }, 'APK verification keys')
    require({str(p.relative_to(root / RADIOS)): sha(p.read_bytes())
             for p in (root / RADIOS).rglob('*') if p.is_file() and not p.is_symlink()}
            == manifest(), 'radio contents')
    for p in root.rglob('*'):
        require(not p.name.endswith(('.apk', '.key')) and 'private-key' not in p.name
                and not (p.name.startswith('spnm60') and
                         ('diag' in p.name or 'observer' in p.name)), str(p))
    init = 'etc/init.d/spnm60-boot-ack'
    require((root / 'etc/rc.d/S99spnm60-boot-ack').readlink() == Path('../init.d/spnm60-boot-ack')
            and sha((root / init).read_bytes()) in (SOURCE / 'config/boot-ack.sha256').read_text()
            and (root / 'usr/sbin/spnm60-boot-ack').is_file(), 'boot acknowledgement')
    for p in (SOURCE / 'files').rglob('*'):
        if p.is_file():
            require((root / p.relative_to(SOURCE / 'files')).read_bytes() == p.read_bytes(), str(p))
    defaults(root)
    return keys


def validate(tmp):
    base = RELEASE / f'openwrt-spnm60du-{VERSION}'
    factory = Path(str(base) + '-factory.img')
    update = Path(str(base) + '-sysupgrade.bin')
    fit, ubi = tmp / 'kernel', tmp / 'root'
    with tarfile.open(update, 'r:') as t:
        names = ['CONTROL', 'SHA256SUMS', 'kernel', 'root']
        require(t.getnames() == [PREFIX + n for n in names] and all(m.isfile() for m in t),
                'upgrade members')
        for name in names:
            (tmp / name).write_bytes(t.extractfile(PREFIX + name).read())
    require((tmp / 'CONTROL').read_text() == 'BOARD=linksys,spnm60du\n', 'upgrade board')
    require((tmp / 'SHA256SUMS').read_text() ==
            ''.join(f'{sha(p.read_bytes())}  {p.name}\n' for p in (ubi, fit)), 'upgrade digests')
    run('staging_dir/host/bin/fwtool', '-i', tmp / 'meta', update)
    meta = json.loads((tmp / 'meta').read_text())
    require(meta['version']['revision'] == REV and
            meta['version']['target'] == 'qualcommbe/ipq53xx' and
            'linksys,spnm60du-qsdk' in meta['supported_devices'], 'upgrade metadata')
    validator = tmp / 'validate'
    run('cc', '-O2', '-std=c11', '-o', validator,
        'package/utils/spnm60du-upgrade-tools/src/spnm60du-upgrade.c')
    report = json.loads(run('python3', 'scripts/spnm60du-factory-contract.py',
                            '--image', factory, '--kernel', fit, '--expected-ubi', ubi,
                            '--ubi-validator', validator, '--source-date-epoch',
                            os.environ['SOURCE_DATE_EPOCH']))
    details = json.loads(run('python3', 'scripts/spnm60du-fit-contract.py', fit))
    require(details['payloads']['fdt']['sha256'] ==
            '2d3acca68bd4697f0771eee020dd265e3f2d21a55e527066968aa6584b1640df', 'board DTB')
    squash = OUT / 'root.squashfs'
    squash.write_bytes(rootfs(ubi.read_bytes()))
    root = tmp / 'system'
    run('unsquashfs', '-no-progress', '-excludes', '-d', root, squash, 'dev/console')
    check_overlay_modes(root)
    check_ubusd(root)
    keys = check_root(root)
    return dict(kernel_fit=details, ubi_sha256=report['pre_fit_ubi_sha256'],
                ubi_bytes=ubi.stat().st_size, filesystem_sha256=sha(squash.read_bytes()),
                public_keys_sha256=keys)


if __name__ == '__main__':
    with tempfile.TemporaryDirectory() as work:
        result = validate(Path(work))
    packages = (RELEASE / 'package.manifest').read_text().splitlines()
    optional = json.loads((OUT / 'packages.json').read_text())
    installed = {s.split(' - ')[0] for s in packages}
    require(len(installed) == 151 and len(optional) == 182 and not installed.intersection(optional)
            and {'kmod-ath12k-native', 'kmod-qca-ssdk', 'kmod-qca-nss-dp', 'kmod-qca-nss-ppe',
                 'luci-app-package-manager', 'spnm60du-boot-ack', 'nano', 'libncurses6', 'terminfo'} <= installed, 'base packages')
    result.update(firmware_source_commit=run('git', '-c', f'safe.directory={SOURCE}', '-C',
                                             SOURCE, 'rev-parse', 'HEAD'),
                  release_tag='v' + VERSION, firmware_revision=REV, openwrt_source_tree=TREE,
                  kernel='6.18.66', kernel_abi=ABI, apk_kernel_pin=PIN,
                  source_date_epoch=int(os.environ['SOURCE_DATE_EPOCH']),
                  architecture=ARCH, target='qualcommbe/ipq53xx', repositories=FEEDS,
                  installed_packages=len(installed), optional_packages=len(optional),
                  radio_source=str(RADIO_SOURCE), radio_manifest_sha256=sha(RADIO_MANIFEST.read_bytes()),
                  radio_sha256=manifest(),
                  lan='192.168.1.1/24', hardware_acceptance='pending',
                  artifacts={p.name: dict(bytes=p.stat().st_size, sha256=sha(p.read_bytes()))
                             for p in sorted(RELEASE.iterdir()) if p.is_file()
                             and p.name not in ('SHA256SUMS', 'BUILD_MANIFEST.json')})
    (RELEASE / 'BUILD_MANIFEST.json').write_text(json.dumps(result, indent=2) + '\n')
    print('PASS Factory, Sysupgrade, FIT, DTB, UBI, Boot ACK, radios and package defaults')
