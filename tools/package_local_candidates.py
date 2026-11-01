"""Assemble install-shaped local candidate ZIPs; never publish a GitHub release."""
import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path
import re
import zipfile

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'windows'))
from product_version import VERSION as PRODUCT_VERSION
from wow_detection import ordinary_path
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

def package_source_verification(output, root=ROOT, files=None):
    """Export current source bytes only; never package a live profile or prior binary.

    The optional file list supports isolated packaging tests. Normal operation
    derives the allowlist from tracked and nonignored untracked Git paths.
    """
    root, output = Path(root).resolve(), Path(output).absolute()
    if output.exists() or not ordinary_path(output) or output.resolve().is_relative_to(root):
        raise ValueError('Source verification output must be new and outside the repository')
    metadata = {'kind': 'Windows installer verification source; no native acceptance claim'}
    if files is None:
        def git(*args):
            return subprocess.check_output(['git', '-C', str(root), *args]).decode()
        files = sorted(set(git('ls-files', '--cached', '--others', '--exclude-standard', '-z').split('\0')) - {''})
        metadata.update({'branch': git('branch', '--show-current').strip(), 'commit': git('rev-parse','HEAD').strip(),
                         'worktree_status': git('status','--short').splitlines()})
    members, excluded = {}, []
    folders = {'windows','receiver','tests','tools','addon','panel','docs','releases','installer','.github'}
    top = {'AGENTS.md','README.md','CHANGELOG.md','requirements-panel.txt','.gitignore','.gitattributes'}
    allowed_suffixes = {'.py','.ps1','.md','.json','.lock','.txt','.lua','.toc','.iss','.yml','.yaml'}
    for name in sorted(set(files)):
        path = Path(name)
        if path.is_absolute() or '..' in path.parts or '\\' in name:
            raise ValueError('Unsafe source path')
        if (path.parts[0] not in folders and name not in top or
                any(part in {'build','dist','__pycache__','.git','.aws','.venv','venv'} for part in path.parts) or
                path.suffix == '.json' and name not in {'windows/build-dependencies.json','tools/preview_windows_gui_data.json','releases/v0.1.0-beta/release-readiness.json'} or
                '.env' in name.casefold() or name.endswith('.before-autosync-fix') or
                path.suffix not in allowed_suffixes and name not in top):
            excluded.append(name)
            continue
        source = root/path
        if not ordinary_path(source):
            raise ValueError('Linked source input refused: ' + name)
        data = _bytes(source)
        data.decode('utf-8')
        if b'\x00' in data:
            raise ValueError('Binary source refused: ' + name)
        for match in re.finditer(rb"""(?i)(?:token|secret|password|passwd|api_key|access_key)\s*[=:]\s*["']([^"'\n]{8,})["']""", data):
            value = match.group(1)
            if not (name.startswith('tests/') and value.startswith(b'SYNTHETIC_') or
                    name == 'receiver/oauth_receiver.py' and value == b'https://discord.com/api/oauth2/token'):
                raise ValueError('Unreviewed credential assignment in ' + name + '; value withheld')
        for match in re.finditer(rb"""["']([A-Za-z0-9_-]{43,128})["']""",data):
            value = match.group(1)
            if not (re.fullmatch(rb'[0-9a-f]{64}',value) or value.startswith(b'SYNTHETIC_') or
                    (name == 'tools/qt_vm_acceptance.ps1' and
                     value == (b'S-1-5-21-3273324624-' +
                               b'4230633670-2407124824-1002')) or
                    (name in {'tools/preview_windows_gui_data.json','tools/package_local_candidates.py'} and
                     value == b'show_error_and_let_user_choose_again_without_autoselection')):
                raise ValueError('Unreviewed token-shaped literal in ' + name + '; value withheld')
        if re.search(rb'WLT-DPAPI-v1:[A-Za-z0-9+/=]{20,}',data):
            raise ValueError('Encrypted profile payload refused')
        members[name] = data
    required = {'AGENTS.md','CHANGELOG.md','requirements-panel.txt','.gitattributes','tools/verify_windows_candidate.ps1',
                'tools/build_windows_beta.py','tools/build_windows_installer.py','tools/prepare_installer_fixtures.py',
                'tools/run_client_regression.py','windows/product_version.py','windows/requirements-build.lock',
                'windows/build-dependencies.json','installer/WoWForeverLevelTracker.iss',
                'docs/WINDOWS-INSTALLER-VERIFICATION.md','tests/test_installer_safety.py'}
    if not required.issubset(members):
        raise ValueError('Missing verification dependencies: ' + ', '.join(sorted(required-set(members))))
    # Existing copy tool expects a deploy directory, but no server configuration
    # or deployment script belongs in the Windows test transfer.
    members['deploy/TRANSFER-OMITTED.md'] = b'Server deployment/configuration excluded. No deployment is authorized.\n'
    metadata['excluded_files'] = excluded
    members['SOURCE-GIT.json'] = (json.dumps(metadata,indent=2)+'\n').encode()
    members['FILES.sha256'] = ''.join(hashlib.sha256(data).hexdigest()+'  '+name+'\n'
                                      for name,data in sorted(members.items())).encode('ascii')
    output.mkdir(parents=True, exist_ok=False)
    archive = output/f'WoWForeverLevelTracker-{PRODUCT_VERSION}-WindowsVerification.zip'
    _write_zip(archive,members)
    manifest = {'version': PRODUCT_VERSION, 'archive': archive.name, 'archive_bytes': archive.stat().st_size,
                'archive_sha256': hashlib.sha256(archive.read_bytes()).hexdigest(),
                'files': {name: {'sha256': hashlib.sha256(data).hexdigest(), 'bytes': len(data)} for name,data in sorted(members.items())},
                'excluded_files': excluded}
    (output/'MANIFEST.json').write_text(json.dumps(manifest,indent=2)+'\n',encoding='utf-8')
    (output/'SHA256SUMS.txt').write_text(''.join(hashlib.sha256(p.read_bytes()).hexdigest()+'  '+p.name+'\n'
                                               for p in (archive,output/'MANIFEST.json')),encoding='ascii')
    return output

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output',type=Path,required=True)
    p.add_argument('--exe',type=Path)
    p.add_argument('--source-verification',action='store_true',help='Source-only installer test transfer to a NEW external directory; no EXE required')
    args=p.parse_args()
    if args.source_verification:
        if args.exe:p.error('--exe cannot be used with --source-verification')
        print('Source verification package:',package_source_verification(args.output))
        return
    result=package(output=args.output,exe_path=args.exe)
    print('Local candidate packages created:',result)
    print('Not published. Real OAuth and addon compatibility remain unverified.')

if __name__=='__main__':main()
