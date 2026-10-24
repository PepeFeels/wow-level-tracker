"""Build trusted Lua source locally; no install, sudo, PATH or system changes.
Only for repository-owned synthetic harnesses, never untrusted SavedVariables.
"""
import hashlib,json,shutil,subprocess,tarfile,urllib.request
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
URL='https://www.lua.org/ftp/lua-5.1.5.tar.gz'
SHA256='2640fc56a795f29d28ef15e13c34a47e223960b0240e8cb0a82d9b0738695333'

def main():
    if not shutil.which('make') or not shutil.which('cc'):
        raise SystemExit('Existing make and C compiler required; installs are not performed')
    output=ROOT/'build/lua-runtime-5.1.5-verified'
    if output.exists() or output.is_symlink():
        raise SystemExit('Refusing to overwrite a runtime directory')
    output.mkdir(parents=True,exist_ok=False)
    archive=output/'lua-5.1.5.tar.gz'
    with urllib.request.urlopen(URL,timeout=20) as response:
        if response.geturl()!=URL:raise ValueError('Unexpected download redirect')
        data=response.read(1_000_001)
    if len(data)>1_000_000 or hashlib.sha256(data).hexdigest()!=SHA256:
        raise ValueError('Lua official source checksum mismatch')
    archive.write_bytes(data)
    with tarfile.open(archive) as package:
        for member in package.getmembers():
            target=output/member.name
            if (not target.resolve().is_relative_to(output.resolve()) or
                not (member.name=='lua-5.1.5' or member.name.startswith('lua-5.1.5/')) or not (member.isfile() or member.isdir())):
                raise ValueError('Unexpected source archive entry')
        package.extractall(output,filter='data')
    source=output/'lua-5.1.5'
    # Generic target avoids readline/development-library installation.
    result=subprocess.run(['make','generic'],cwd=source,capture_output=True,text=True,timeout=120)
    (output/'build.log').write_text(result.stdout+result.stderr)
    if result.returncode:raise SystemExit('Local Lua build failed; see build.log')
    lua=source/'src/lua';luac=source/'src/luac'
    version=subprocess.run([str(lua),'-v'],capture_output=True,text=True,check=True)
    (output/'provenance.json').write_text(json.dumps({'url':URL,'source_sha256':SHA256,
        'version':(version.stdout+version.stderr).strip(),
        'binary_sha256':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in (lua,luac)}},indent=2)+'\n')
    print((version.stdout+version.stderr).strip())
    print('Repository-local runtime:',lua)
    print('No system installation performed; target game compatibility remains unknown.')

if __name__=='__main__':main()
