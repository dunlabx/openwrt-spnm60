#!/usr/bin/env python3
"""Check the actual ELF files and export only the optional APKs."""
import hashlib, json, re, shutil, subprocess, tempfile
from pathlib import Path

work, out = Path('/build/openwrt'), Path('/out')
apk = work / 'staging_dir/host/bin/apk'
kernel = work / 'build_dir/target-aarch64_cortex-a53_musl/linux-qualcommbe_ipq53xx/linux-6.18.66'
images = work / 'bin/targets/qualcommbe/ipq53xx'
abi = (kernel / '.vermagic').read_text().strip()
pin = f'kernel=6.18.66~{abi}-r1'
optional = sorted(re.findall(r'^CONFIG_PACKAGE_(kmod-.*)=m$', (work/'.config').read_text(), re.M))
manifest = (images/'openwrt-qualcommbe-ipq53xx-linksys_spnm60du_qsdk.manifest').read_text()
installed = {line.split(' - ')[0] for line in manifest.splitlines()}
assert len(optional) == 182 and not installed.intersection(optional)
assert pin.replace('=', ' - ') in manifest.splitlines()
root = work/'build_dir/target-aarch64_cortex-a53_musl/root-qualcommbe'
dest = out/'matched-apks'
dest.mkdir(exist_ok=True)
assert (root/'etc/apk/keys/public-key.pem').read_bytes() == (Path(__file__).resolve().parents[1]/'config/release-key.pem').read_bytes()
assert not list(root.rglob('*.apk'))
assert (kernel/'Module.symvers').read_bytes() == (out/'Module.symvers').read_bytes()

def run(*args):
    return subprocess.check_output(args, text=True)
def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()
def modname(name):
    return name.replace('-', '_')
builtin = {modname(Path(s).stem) for s in (kernel/'modules.builtin').read_text().splitlines()}
exports = {line.split()[1] for line in (kernel/'Module.symvers').read_text().splitlines()}
for symvers in sorted(kernel.parent.glob('qca-*/**/Module.symvers')):
    exports.update(line.split()[1] for line in symvers.read_text().splitlines())
    shutil.copy(symvers,out/(symvers.relative_to(kernel.parent).parts[0]+'.symvers'))
provided, mods = set(), {}
def inspect(module, owner):
    info = run('readelf', '-p', '.modinfo', module)
    assert 'vermagic=6.18.66 SMP mod_unload aarch64' in info, module
    assert 'AArch64' in run('readelf', '-h', module)
    size = int(re.search(r'\.gnu\.linkonce\.this_module\s+PROGBITS\s+\S+\s+\S+\s+(\S+)', run('readelf','-SW',module))[1],16)
    assert size == 704, (module, size)
    name = modname(re.search(r'\]\s+name=(\S+)',info)[1])
    assert name not in mods, name
    deps = re.search(r'\]\s+depends=([^\n]*)',info)
    symbols = run('nm',module).splitlines()
    provided.update(s.split()[-1].removeprefix('__ksymtab_') for s in symbols if ' __ksymtab_' in s)
    mods[name] = dict(owner=owner, size=size, sha256=sha(module),
                      depends=[modname(d) for d in deps[1].strip().split(',') if d] if deps else [],
                      imports=[s.split()[-1] for s in symbols if s.strip().startswith('U ')])
for module in sorted((root/'lib/modules').rglob('*.ko')):
    inspect(module,'firmware')
packages, sums = {}, []
with tempfile.TemporaryDirectory() as d:
    tmp = Path(d)
    keys = tmp/'keys'
    keys.mkdir()
    shutil.copy(work/'public-key.pem', keys)
    for name in optional:
        package, = (images/'packages').glob(name+'-6.18.66*.apk')
        target = tmp/name
        target.mkdir()
        info = json.loads(run(apk,'adbdump','--format','json',package))['info']
        assert info['name']==name and info['arch']=='aarch64_cortex-a53' and pin in info['depends'], name
        run(apk,'--keys-dir',keys,'--no-network','verify',package)
        run(apk,'--keys-dir',keys,'--no-network','extract','--destination',target,package)
        for path in sorted(target.rglob('*')):
            if path.is_file():
                assert str(path.relative_to(target)).startswith(('lib/modules/6.18.66/', 'etc/modules.d/', 'etc/modules-boot.d/', 'etc/hotplug.d/iface/15-teql', 'etc/sysctl.d/11-br-netfilter.conf', 'lib/apk/packages/'+name+'.')), path
                if path.suffix == '.ko':
                    inspect(path,name)
        shutil.copy(package,dest)
        sums.append(f'{sha(package)}  {package.name}\n')
        packages[name]=info
assert len(list(dest.glob('*.apk'))) == len(optional)
missing = {n: sorted(set(m['depends']) - mods.keys() - builtin) for n,m in mods.items()}
assert not any(missing.values()), {k:v for k,v in missing.items() if v}
unknown = {sym for m in mods.values() for sym in m['imports']} - exports - provided
assert not unknown, sorted(unknown)[:30]
(dest/'SHA256SUMS').write_text(''.join(sorted(sums,key=lambda s:s[66:])))
(out/'packages.json').write_text(json.dumps(packages,indent=2)+'\n')
(out/'elf.json').write_text(json.dumps(mods,indent=2)+'\n')
print('Verified APKs',len(optional),'ELFs',len(mods),'firmware ELFs',sum(m['owner']=='firmware' for m in mods.values()))
