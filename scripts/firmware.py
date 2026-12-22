#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Shared checks for the repository and finished firmware."""
import hashlib
from pathlib import Path

SOURCE = Path(__file__).resolve().parents[1]
RADIO_SOURCE = Path('firmware/ath12k')
RADIOS = Path('lib') / RADIO_SOURCE
RADIO_MANIFEST = SOURCE / 'config/radio.sha256'


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def manifest():
    """Pin the original file list before using any relative paths from it."""
    data = RADIO_MANIFEST.read_bytes()
    require(sha(data) == '471beae0030a6130741a4a98ff40f055efb617970348bad3e94e13db53fee2f0',
            'radio inventory differs from the original release')
    files = {name: digest for digest, name in (line.split() for line in data.decode().splitlines())}
    for chip in ('IPQ5332', 'QCN6432'):
        sums = SOURCE / RADIO_SOURCE / chip / 'SHA256SUMS'
        expected = ''.join(f'{digest}  {name.split("/", 1)[1]}\n'
                           for name, digest in files.items() if name.startswith(chip + '/'))
        require(sums.read_bytes() == expected.encode(), str(sums))
    return files
