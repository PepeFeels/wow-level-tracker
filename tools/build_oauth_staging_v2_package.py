"""Build and verify the allowlisted OAuth staging-v2 ZIP. No deployment."""

import ast
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import zipfile


ROOT = Path(__file__).resolve().parents[1]
PAYLOAD = (
    'receiver/oauth_receiver.py',
    'receiver/enrollment.py',
    'receiver/isolated_receiver.py',
    'receiver/membership.py',
    'tools/init_oauth_staging_v2_db.py',
    'deploy/staging/oauth-v2/wlt-oauth-staging-v2.service',
    'deploy/staging/oauth-v2/receiver.env.example',
    'docs/OAUTH-STAGING-V2-PACKAGE.md',
)
LOCAL_MODULES = frozenset(PAYLOAD[:5])
MANIFEST = 'MANIFEST.json'


def version():
    source = (ROOT / 'windows/product_version.py').read_text(encoding='utf-8')
    for node in ast.parse(source).body:
        if isinstance(node, ast.Assign) and any(
            isinstance(target, ast.Name) and target.id == 'VERSION'
            for target in node.targets
        ):
            value = ast.literal_eval(node.value)
            if isinstance(value, str) and re.fullmatch(r'\d+\.\d+\.\d+', value):
                return value
    raise ValueError('Central product version is unavailable')


def input_bytes(name):
    path = ROOT / name
    if (not path.is_file() or path.is_symlink()
            or (hasattr(path, 'is_junction') and path.is_junction())
            or not path.resolve().is_relative_to(ROOT.resolve())):
        raise ValueError(f'Untrusted package input: {name}')
    return path.read_bytes()


def verify_import_closure(files):
    for name in LOCAL_MODULES:
        tree = ast.parse(files[name], filename=name)
        for node in ast.walk(tree):
            modules = []
            if isinstance(node, ast.Import):
                modules = [alias.name for alias in node.names]
            elif isinstance(node, ast.ImportFrom) and node.module:
                modules = [node.module]
                if node.module in ('receiver', 'tools'):
                    modules += [node.module + '.' + alias.name for alias in node.names]
            for module in modules:
                if module.startswith(('receiver.', 'tools.')):
                    if module.replace('.', '/') + '.py' not in LOCAL_MODULES:
                        raise ValueError(f'Unpackaged local import in {name}: {module}')


def verify_templates(files):
    unit = files['deploy/staging/oauth-v2/wlt-oauth-staging-v2.service'].decode('utf-8')
    env = files['deploy/staging/oauth-v2/receiver.env.example'].decode('utf-8')
    expected = (
        'User=wlt-oauth-staging-v2',
        'Group=wlt-oauth-staging-v2',
        'WorkingDirectory=/opt/wlt-oauth-staging-v2',
        'EnvironmentFile=/etc/wlt-oauth-staging-v2/receiver.env',
        'LoadCredential=oauth-client-secret:/etc/wlt-oauth-staging-v2/credentials/oauth-client-secret',
        'LoadCredential=membership-bot-token:/etc/wlt-oauth-staging-v2/credentials/membership-bot-token',
        '--db /var/lib/wlt-oauth-staging-v2/staging.db --port 18871',
        'ProtectSystem=strict',
        'ReadOnlyPaths=/opt/wlt-oauth-staging-v2',
        'ReadWritePaths=/var/lib/wlt-oauth-staging-v2',
        'InaccessiblePaths=-/opt/wlt-oauth-staging -/var/lib/wlt-oauth-staging -/opt/wlt-level-tracker -/var/lib/wlt-level-tracker',
    )
    if any(value not in unit for value in expected) or unit.count('LoadCredential=') != 2:
        raise ValueError('Staging-v2 isolation or credential delivery changed')
    forbidden = (
        '--port 18870',
        '--db /var/lib/wlt-oauth-staging/staging.db',
        'WLT_DISCORD_CLIENT_SECRET=',
        'WLT_DISCORD_BOT_TOKEN=',
    )
    if any(value in unit or value in env for value in forbidden):
        raise ValueError('Protected staging resource or secret variable in v2 template')
    if ('<separate-staging-v2-application-id>' not in env
            or '<approved-staging-v2-host>' not in env):
        raise ValueError('Nonsecret placeholders are missing')


def zip_entry(name, data):
    info = zipfile.ZipInfo(name, date_time=(2020, 1, 1, 0, 0, 0))
    info.compress_type = zipfile.ZIP_DEFLATED
    info.external_attr = 0o100644 << 16
    return info, data


def verify_zip(path, files):
    with zipfile.ZipFile(path) as archive:
        if archive.namelist() != sorted((*files, MANIFEST)):
            raise ValueError('Unexpected or missing ZIP member')
        manifest = json.loads(archive.read(MANIFEST))
        if manifest['version'] != version() or set(manifest['files']) != set(files):
            raise ValueError('Manifest does not match the v2 allowlist')
        for name, expected in manifest['files'].items():
            data = archive.read(name)
            if (data != files[name] or len(data) != expected['bytes']
                    or hashlib.sha256(data).hexdigest() != expected['sha256']):
                raise ValueError(f'ZIP member failed verification: {name}')
        if archive.testzip() is not None:
            raise ValueError('ZIP CRC check failed')


def smoke_zip(path):
    with tempfile.TemporaryDirectory(prefix='wlt-oauth-v2-package-') as folder:
        destination = Path(folder)
        with zipfile.ZipFile(path) as archive:
            for name in archive.namelist():
                target = destination / name
                if not target.resolve().is_relative_to(destination.resolve()):
                    raise ValueError('Unsafe ZIP path')
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(archive.read(name))
        code = (
            'from pathlib import Path; '
            'import receiver.oauth_receiver as o; import receiver.enrollment; '
            'import receiver.isolated_receiver, receiver.membership; '
            'from tools.init_oauth_staging_v2_db import initialize; '
            'p=initialize(Path("synthetic-v2.db")); '
            'c=o.Config("111","SYNTHETIC_ONLY","1549012880215638086",'
            '"http://127.0.0.1:18871","http://127.0.0.1:18871/oauth/callback",'
            'True,"SYNTHETIC_ONLY"); o.Service(p,c); '
            'print("offline staging-v2 packaged smoke OK")'
        )
        subprocess.run([sys.executable, '-B', '-c', code], cwd=destination,
                       check=True, timeout=30)


def main():
    files = {name: input_bytes(name) for name in PAYLOAD}
    verify_import_closure(files)
    verify_templates(files)
    release = version()
    manifest = {
        'format': 'wlt-oauth-staging-v2-1',
        'version': release,
        'files': {name: {'bytes': len(files[name]),
                         'sha256': hashlib.sha256(files[name]).hexdigest()}
                  for name in sorted(files)},
    }
    entries = dict(files)
    entries[MANIFEST] = (json.dumps(manifest, indent=2, sort_keys=True) + '\n').encode('utf-8')
    stamp = datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S')
    output = ROOT / 'build' / 'oauth-staging-v2' / f'v{release}-{stamp}'
    output.mkdir(parents=True, exist_ok=False)
    zip_path = output / f'wlt-oauth-staging-v2-v{release}.zip'
    with zipfile.ZipFile(zip_path, 'x', compression=zipfile.ZIP_DEFLATED,
                         compresslevel=9) as archive:
        for name in sorted(entries):
            info, data = zip_entry(name, entries[name])
            archive.writestr(info, data, compress_type=zipfile.ZIP_DEFLATED,
                             compresslevel=9)
    verify_zip(zip_path, files)
    smoke_zip(zip_path)
    digest = hashlib.sha256(zip_path.read_bytes()).hexdigest()
    (output / 'SHA256SUMS.txt').write_text(f'{digest}  {zip_path.name}\n', encoding='ascii')
    print(f'ZIP: {zip_path}')
    print(f'SHA-256: {digest}')
    print(f'Members: {len(entries)}')
    print(f'Verified offline with Python {sys.version.split()[0]}')


if __name__ == '__main__':
    main()
