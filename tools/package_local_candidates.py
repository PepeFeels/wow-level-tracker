"""Assemble install-shaped local candidate ZIPs; never publish a GitHub release."""
import argparse
import hashlib
from pathlib import Path
import re
import zipfile

ROOT=Path(__file__).resolve().parents[1]
VERSION='0.1.0-beta'
TAG='v'+VERSION
EXE=Path('build/windows-beta/WoWForeverLevelTracker.exe')

def _bytes(path):
    p=Path(path)
    if p.is_symlink() or not p.is_file():
        raise ValueError('Missing regular package input: '+str(p))
    data=p.read_bytes()
    for pattern in (rb'-----BEGIN (?:RSA |EC |OPENSSH |DSA )?PRIVATE KEY-----\s*[\r\n]+[A-Za-z0-9+/=]{40,}',
                    rb'\bAKIA[0-9A-Z]{16}\b',rb'\bgh[pousr]_[A-Za-z0-9]{30,}\b',
                    rb'\bgithub_pat_[A-Za-z0-9_]{30,}\b',
                    rb'(?i)authorization\s*:\s*bearer\s+[A-Za-z0-9._~+/=-]{24,}'):
        if re.search(pattern,data):
            raise ValueError('Potential credential material in package input: '+str(p))
    return data

def _write_zip(path,members):
    with zipfile.ZipFile(path,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
        for name,data in sorted(members.items()):
            info=zipfile.ZipInfo(name,date_time=(1980,1,1,0,0,0))
            info.create_system=3;info.external_attr=0o100644<<16
            z.writestr(info,data)
    with zipfile.ZipFile(path) as z:
        if z.testzip() is not None or sorted(z.namelist())!=sorted(members):
            raise ValueError('ZIP validation failed')
        if any(z.read(k)!=v for k,v in members.items()):
            raise ValueError('ZIP payload mismatch')

def package(root=ROOT,output=None,exe_path=None):
    root=Path(root).resolve()
    if output is None:raise ValueError('Choose a new output directory under dist/local-candidates')
    output=Path(output)
    if not output.is_absolute():output=root/output
    base=(root/'dist/local-candidates').resolve()
    if output.exists() or output.is_symlink() or not output.resolve().is_relative_to(base) or output.resolve()==base:
        raise ValueError('Output must be a new child of dist/local-candidates')
    exe=Path(exe_path) if exe_path else root/EXE
    exe_data=_bytes(exe)
    if not exe_data.startswith(b'MZ'):
        raise ValueError('Windows PE executable is missing; Windows build is required')
    addon=root/'addon/GuildLevelTracker'
    install=root/'releases'/TAG/'INSTALL-ADDON.md'
    win_install=root/'releases'/TAG/'INSTALL-WINDOWS.md'
    change=root/'releases'/TAG/'RELEASE-CHANGELOG.md'
    toc=_bytes(addon/'GuildLevelTracker.toc')
    lua=_bytes(addon/'Tracker.lua')
    if b'## SavedVariables: GuildLevelTrackerDB' not in toc or b'Tracker.lua' not in toc:
        raise ValueError('Addon SavedVariables/TOC contract failed')
    addon_members={
        'GuildLevelTracker/GuildLevelTracker.toc':toc,
        'GuildLevelTracker/Tracker.lua':lua,
        'GuildLevelTracker/README.md':_bytes(install),
        'GuildLevelTracker/CHANGELOG.md':_bytes(change),
    }
    windows_members={
        'WoWForeverLevelTracker/WoWForeverLevelTracker.exe':exe_data,
        'WoWForeverLevelTracker/INSTALL.md':_bytes(win_install),
        'WoWForeverLevelTracker/CHANGELOG.md':_bytes(change),
        'WoWForeverLevelTracker/COMPATIBILITY-STATUS.txt':(
            'Local candidate only. Real Discord OAuth, clean-machine Windows acceptance, '
            'and WoW Forever in-game compatibility are not certified.\n').encode(),
    }
    output.parent.mkdir(parents=True,exist_ok=True)
    output.mkdir(parents=True,exist_ok=False)
    packages={
        'WoWForeverLevelTracker-Addon-'+TAG+'.zip':addon_members,
        'WoWForeverLevelTracker-Windows-'+TAG+'.zip':windows_members,
    }
    sums=[]
    for name,members in sorted(packages.items()):
        target=output/name;_write_zip(target,members)
        sums.append(hashlib.sha256(target.read_bytes()).hexdigest()+'  '+name)
    (output/'SHA256SUMS.txt').write_text('\n'.join(sums)+'\n',encoding='ascii')
    return output

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output',type=Path,required=True)
    p.add_argument('--exe',type=Path)
    args=p.parse_args()
    result=package(output=args.output,exe_path=args.exe)
    print('Local candidate packages created:',result)
    print('Not published. Real OAuth and addon compatibility remain unverified.')

if __name__=='__main__':main()
