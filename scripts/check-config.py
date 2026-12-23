#!/usr/bin/env python3
from pathlib import Path
import sys
def packages(filename):
    return dict(line.split('=', 1) for line in Path(filename).read_text().splitlines()
                if line.startswith('CONFIG_') and '=' in line)
seed, actual = map(packages, sys.argv[1:])
for key, value in seed.items():
    if key.startswith('CONFIG_PACKAGE_kmod-') or 'DEVICE_linksys' in key:
        if actual.get(key) != value:
            sys.exit(f'{key}: expected {value}, got {actual.get(key)}')
for package in ('nano', 'libncurses', 'terminfo'):
    if actual.get('CONFIG_PACKAGE_' + package) != 'y':
        sys.exit(f'Missing {package}')
for package in ('tcpdump','spnm60du-boot-ack-observer','kmod-ath12k','kmod-mac80211',
                'kmod-cfg80211','kmod-qca8k','kmod-qcom-ppe','kmod-bluetooth'):
    if 'CONFIG_PACKAGE_' + package in actual:
        sys.exit(f'Unexpected package {package}')
for key in ('ALL_KMODS','KERNEL_KPROBES','KERNEL_FTRACE','KERNEL_PERF_EVENTS','KERNEL_SLUB_DEBUG'):
    if 'CONFIG_' + key in actual:
        sys.exit(f'Unexpected option {key}')
print('Optional kmods:', sum(v == 'm' and k.startswith('CONFIG_PACKAGE_kmod-')
                             for k,v in actual.items()))
