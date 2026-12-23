#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Release gate. Exercise the actual LuCI backend in disposable ARM64 roots."""
import concurrent.futures
import json
from pathlib import Path
import shutil
import subprocess
import tempfile

from firmware import require, sha
from verify import ABI, FEEDS, OUT, PIN, RELEASE, run

WANTED = ('iptables-zz-legacy ip6tables-zz-legacy xtables-legacy kmod-tun kmod-wireguard '
          'wireguard-tools luci-proto-wireguard tailscale sqm-scripts luci-app-sqm '
          'kmod-sched-cake').split()
# Retain every published feed. Adding an ABI must never replace an existing one.
CATALOGS = {
    '4b249e7e0537a469b92ab2db872bdcb1': (182, '8e611a40d753cc09b1363e4504eae8d0d933ab78f920a7e68aa5573e4dab373c'),
    '7f43c4ee58c72efa39eb5a2f5b22ffe3': (12, '29c0b9b543532f8eb2d83853c10e19e427cab4533d3f89391b6a8ada02afeca2')
}
HELPER = '/usr/libexec/package-manager-call'


def target(root, *args):
    return run('chroot', root, '/bin/sh', '-ec', 'PATH=/usr/sbin:/usr/bin:/sbin:/bin; exec "$@"',
               'sh', *args)


def luci(root, *args):
    result = json.loads(target(root, HELPER, *args))
    if args[0] in ('install', 'update'):
        require(result.get('code') == 0, str(result))
    return result


def installed(root):
    return {p['name']: p['version'] for p in luci(root, 'list-installed')}


def catalogs(root):
    require(ABI in CATALOGS, 'publish and pin the new ABI before releasing firmware')
    for abi, (count, digest) in CATALOGS.items():
        base = FEEDS[-1].replace(ABI, abi).rsplit('/', 1)[0]
        directory = root / 'tmp' / abi
        directory.mkdir()

        def get(name):
            path = directory / name
            run('curl', '-qfsSL', '--proto', '=https', '--retry', '4', '-o', path, base + '/' + name)
            return sha(path.read_bytes())

        require(get('SHA256SUMS') == digest, 'catalog checksum list changed')
        lines = (directory / 'SHA256SUMS').read_text().splitlines()
        sums = {line.split()[1]: line.split()[0] for line in lines}
        with concurrent.futures.ThreadPoolExecutor(5) as workers:
            require(dict(zip(sums, workers.map(get, sums))) == sums, 'published file digest')
        files = sorted(directory.glob('*.apk'))
        require(len(files) == count, 'module catalog size')
        target(root, 'apk', 'verify', '/tmp/' + abi + '/packages.adb',
               *['/tmp/' + abi + '/' + p.name for p in files])
        if abi == ABI:
            names = json.loads((OUT / 'packages.json').read_text())
            data = json.loads((directory / 'MANIFEST.json').read_text())
            require({p['name'] for p in data['packages']} == set(names), 'package names')
            for p in data['packages']:
                local = names[p['name']]
                require(PIN in p['depends'] and set(p['depends']) == set(local['depends'])
                        and p['version'] == local['version'], p['name'])
            modules = json.loads((OUT / 'elf.json').read_text())
            for package in data['packages']:
                dest = root / 'tmp/check'
                dest.mkdir()
                target(root, 'apk', '--no-network', 'extract', '--destination', '/tmp/check',
                       '/tmp/' + abi + '/' + package['file'])
                actual = sorted(sha(p.read_bytes()) for p in dest.rglob('*.ko'))
                expected = sorted(m['sha256'] for m in modules.values()
                                  if m['owner'] == package['name'])
                require(actual == expected, 'module content requires review: ' + package['name'])
                shutil.rmtree(dest)
            target(root, 'apk', '--no-network', '--repositories-file', '/tmp/module.list',
                   'add', '--simulate', *sorted(names))
        print('PASS published checksums and signatures', abi, count)
        shutil.rmtree(directory)


def test(root):
    run('unsquashfs', '-no-progress', '-excludes', '-d', root, OUT / 'root.squashfs', 'dev/console')
    (root / 'dev/null').touch()
    for name in ('lock', 'run', 'state', 'log'):
        (root / 'tmp' / name).mkdir(parents=True, exist_ok=True)
    shutil.copyfile('/etc/resolv.conf', root / 'tmp/resolv.conf')
    conf = root / 'etc/apk/repositories.d'
    shutil.copytree(conf, root / 'rom/etc/apk/repositories.d')
    target(root, 'sh', '-ec', '. /etc/uci-defaults/98_spnm60_apk')
    require((conf / 'distfeeds.list').read_text().splitlines() == FEEDS, 'unexpected sources')
    before = installed(root)
    require(not set(WANTED).intersection(before) and len(before) == 151 and
            {'nano', 'libncurses6', 'terminfo'} <= before.keys(), 'unexpected preinstall')
    protected = {p.relative_to(root): sha(p.read_bytes()) for p in root.rglob('*')
                 if p.is_file() and not p.is_symlink() and
                 (p.suffix == '.ko' or p.name.startswith('spnm60') or 'firmware' in p.parts)}
    require(sum(p.suffix == '.ko' for p in protected) == 53, 'module count')
    print(luci(root, 'update'))
    available = luci(root, 'list-available')
    require(set(WANTED) <= {p['name'] for p in available}, 'missing selections')
    (OUT / 'luci-packages.json').write_text(json.dumps([available, luci(root, 'list-installed')]))
    for name in WANTED:
        target(root, 'apk', 'add', '--simulate', name)
    (root / 'tmp/module.list').write_text('/tmp/' + ABI + '/packages.adb\n')
    catalogs(root)
    response = luci(root, 'install', *WANTED)
    after = installed(root)
    require(before.items() <= after.items() and set(WANTED) <= after.keys(), 'package replacement')
    require(all(sha((root / p).read_bytes()) == h for p, h in protected.items()), 'protected files')
    require(PIN in (root / 'etc/apk/world').read_text().splitlines(), 'kernel pin')
    record = dict(original=len(before), selections=WANTED, added=sorted(after.keys() - before.keys()),
                  response=response)
    (OUT / 'luci-install.json').write_text(json.dumps(record, indent=2))
    print('PASS LuCI handler', len(before), 'original,', len(after) - len(before), 'added')


if __name__ == '__main__':
    subprocess.run(['sha256sum', '-c', 'SHA256SUMS'], cwd=RELEASE, check=True)
    info = json.loads((RELEASE / 'BUILD_MANIFEST.json').read_text())
    require(sha((OUT / 'root.squashfs').read_bytes()) == info['filesystem_sha256'], 'root digest')
    with tempfile.TemporaryDirectory() as tmp:
        test(Path(tmp) / 'system')
