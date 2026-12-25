#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Limit distribution builds to reviewed inputs from a clean Git checkout."""
from pathlib import Path
import re
import subprocess
from firmware import RADIO_SOURCE, SOURCE, manifest, require, sha

def git(*args):
    return subprocess.check_output(['git', '-c', f'safe.directory={SOURCE}', '-C', SOURCE,
                                    *args], text=True).strip()

require(not git('status', '--porcelain', '--untracked-files=no'), 'modified build inputs')
allowed = set('''.dockerignore .gitattributes .gitignore Dockerfile LICENSE README.md SOURCES.md build.sh
config/boot-ack.sha256 config/openwrt.tree config/radio.sha256 config/release-key.pem
firmware/ath12k/NOTICE.md firmware/ath12k/IPQ5332/SHA256SUMS firmware/ath12k/QCN6432/SHA256SUMS
config/router.seed config/version files/etc/board.d/03_spnm60_lan files/etc/config/dhcp
files/etc/config/ubihealthd files/etc/uci-defaults/98_spnm60_apk
files/etc/uci-defaults/99_fix14_default_wifi files/lib/upgrade/keep.d/spnm60du-repositories
patches/spnm60du.patch patches/dfs-return.patch patches/wcss-recovery.patch scripts/build.sh scripts/catalog.py scripts/check-config.py
scripts/download.sh scripts/export.sh scripts/firmware.py scripts/prepare.sh
scripts/release.sh scripts/repositories.sh scripts/source-check.py scripts/verify.py
scripts/test-dfs.c scripts/test-dfs.sh scripts/test-dfs.uc scripts/test-packages.py'''.split())
for version in ('v1.0.0', 'v1.0.1', 'v1.0.3'):
    allowed.update(f'reproducibility/{version}/{name}' for name in
                   ('BUILD_MANIFEST.json', 'package.manifest', 'SHA256SUMS'))
for version in ('v1.0.1', 'v1.0.3'):
    allowed.update(f'reproducibility/{version}/{name}' for name in
                   ('Module.symvers', 'kernel.abi', 'kernel.config', 'kernel.config.set',
                    'openwrt.config'))
radios = {str(RADIO_SOURCE / name): digest for name, digest in manifest().items()}
allowed.update(radios)
tracked = set(git('ls-files').splitlines())
require(tracked == allowed, f'unreviewed release paths: {tracked ^ allowed}')
for name in tracked:
    path = SOURCE / name
    require(path.is_file() and not path.is_symlink(), name)
    data = path.read_bytes()
    if name in radios:
        require(sha(data) == radios[name], f'radio SHA-256 mismatch: {name}')
    else:
        require(b'\0' not in data, name)
    require(not re.search(
        rb'-----BEGIN [^\n]*PRIV[A]TE KEY|/Use[r]s/[^/]+/|github_pat_\w{10,}|gh[pousr]_\w{20,}',
        data), name)
for area in ('files', 'scripts', 'config', 'patches', 'firmware', 'reproducibility'):
    for path in (SOURCE / area).rglob('*'):
        require(not path.is_symlink(), str(path))
        if not path.is_dir():
            require(str(path.relative_to(SOURCE)) in tracked, str(path))
for name, digest in {
    'config/router.seed': 'd5e44e265c871bd53a59d915d7750f6230dfce4fb0355b75e1a6a42636e5b712',
    'config/boot-ack.sha256': 'ed9d9da954154384771414fe6bd70af534918bdb9bd4a8f9cb9d2a00bfb38fba',
    'config/release-key.pem': '01ad84805fced34a130b9530a3ba235c61d170cc18c6d78771a22a4674d83158',
    'patches/dfs-return.patch': '9d0e06bbc263e91d250bc27287cbc4a337b8ca4d6ecf59e7c496e75358661b24',
    'patches/wcss-recovery.patch': '0b40492e8bec493d87ce7be1bd24672bfc225d5552886bd96e0dc4a553b112b9',
    'patches/spnm60du.patch': '86a0578d7cbd8129f7e2166f590d3f731fc5a7831f7434de23e59ae9bb4a4c92',
}.items():
    require(sha((SOURCE / name).read_bytes()) == digest, name)
require(re.fullmatch(r'\d+\.\d+\.\d+', (SOURCE / 'config/version').read_text().strip()),
        'invalid version')
print('Reviewed board source', git('rev-parse', 'HEAD'), 'and verified', len(radios), 'radio files')
