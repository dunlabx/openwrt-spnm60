#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Extract only the pinned radio inputs from a public, complete SPNM60DU image."""
import hashlib
from pathlib import Path
import re
import subprocess
import sys
import tarfile
import tempfile

SOURCE = Path(__file__).resolve().parents[1]
URL = ('https://github.com/dunlabx/openwrt-spnm60/releases/download/v1.0.0/'
       'openwrt-spnm60du-1.0.0-sysupgrade.bin')
DIGEST = '894ea738ee512bd7730a972cc3577e70679aa87fdc4e6aaed74fca061744c882'
RADIOS = Path('lib/firmware/ath12k')
PEB = 128 * 1024


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def sha(data):
    return hashlib.sha256(data).hexdigest()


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


def manifest():
    files = {}
    for line in (SOURCE / 'config/radio.sha256').read_text().splitlines():
        digest, name = line.split()
        require(re.fullmatch(r'(IPQ5332|QCN6432)/hw1\.0/'
                             r'((board|regdb)\.bin|(iu_fw|q6_fw[012])\.(mdt|b\d\d))',
                             name) and name not in files, 'unexpected radio file')
        files[name] = digest
    require(len(files) == 32, 'incomplete radio manifest')
    return files


def acquire(dest):
    with tempfile.TemporaryDirectory() as tmp:
        image = Path(tmp) / 'image.bin'
        subprocess.run(['curl', '-q', '-fsSL', '--proto', '=https', '--retry', '4',
                        '--max-filesize', '21985618', '-o', image, URL], check=True)
        require(sha(image.read_bytes()) == DIGEST, 'radio source SHA-256')
        squash = Path(tmp) / 'root.squashfs'
        with tarfile.open(image, 'r:') as archive:
            ubi = archive.extractfile('sysupgrade-linksys,spnm60du/root').read()
            squash.write_bytes(rootfs(ubi))
        for name, digest in manifest().items():
            data = subprocess.check_output(['unsquashfs', '-cat', squash, RADIOS / name])
            require(sha(data) == digest, name)
            path = dest / RADIOS / name
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open('xb') as output:
                output.write(data)
            path.chmod(0o644)
            print(digest, name)


if __name__ == '__main__':
    acquire(Path(sys.argv[1]))
