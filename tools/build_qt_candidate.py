"""Build an isolated, unshipped PySide6 Windows development EXE.

Runs no installer, network login, game operation or profile migration.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import platform
import re
import struct
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'windows'))
from addon_manager import FILES, digest, read_regular, trusted_manifest
from bundled_addon import MANIFEST, PIN
from product_version import PRODUCT_NAME, VERSION
from wow_detection import ordinary_path

CLASSES = ('druid', 'hunter', 'mage', 'paladin', 'priest', 'rogue',
           'shaman', 'warlock', 'warrior')


def allowed_data():
    """Exact payload allowlist; never recurse through design, profiles or AddOns."""
    items = [(ROOT / 'windows' / 'qt_prototype.qss', 'windows')]
    items += [(ROOT / 'design' / 'assets' / 'header' / 'back.jpeg', 'design/assets/header'),
              (ROOT / 'design' / 'assets' / 'discord' / 'discord-logo.png', 'design/assets/discord'),
              (ROOT / 'design' / 'references' / 'WoW_Forever_Logo.png', 'design/references')]
    items += [(ROOT / 'design' / 'assets' / 'class' / (name + '.png'), 'design/assets/class')
              for name in CLASSES]
    items += [(ROOT / 'addon' / 'GuildLevelTracker' / name, 'addon/GuildLevelTracker')
              for name in FILES]
    return items


def validate_inputs():
    if os.name != 'nt' or struct.calcsize('P') != 8 or sys.version_info[:2] != (3, 12):
        raise ValueError('Native Windows x64 with Python 3.12 required')
    if sys.prefix == sys.base_prefix or os.environ.get('PYTHONPATH'):
        raise ValueError('Use an isolated Qt build venv without PYTHONPATH')
    import PyInstaller
    import PySide6
    if not PyInstaller.__version__.startswith('6.'):
        raise ValueError('PyInstaller 6.x required')
    if not PySide6.__version__.startswith('6.'):
        raise ValueError('PySide6 6.x required')
    manifest = trusted_manifest(MANIFEST, PIN)
    if set(manifest['files']) != set(FILES):
        raise ValueError('Bundled addon manifest allowlist mismatch')
    for name in FILES:
        source = ROOT / 'addon' / 'GuildLevelTracker' / name
        if digest(read_regular(source)) != manifest['files'][name]:
            raise ValueError('Bundled addon payload differs from verified pin: ' + name)
    for source, destination in allowed_data():
        if not source.is_file() or not ordinary_path(source) or not source.resolve().is_relative_to(ROOT):
            raise ValueError('Missing, redirected or foreign Qt resource: ' + str(source))
        if destination.startswith('addon/') and source.name not in FILES:
            raise ValueError('Unknown addon payload refused')
    return PyInstaller.__version__, PySide6.__version__


def version_resource(path):
    numeric = tuple(int(part) for part in VERSION.split('.')) + (0,)
    path.write_text(
        'VSVersionInfo(ffi=FixedFileInfo(filevers=' + repr(numeric) +
        ',prodvers=' + repr(numeric) +
        ',mask=0x3f,flags=0,OS=0x40004,fileType=1,subtype=0,date=(0,0)),kids=[' +
        'StringFileInfo([StringTable("040904B0",[' +
        'StringStruct("ProductName",' + repr(PRODUCT_NAME) + '),' +
        'StringStruct("FileDescription","Pepe Level Tracker Qt development candidate"),' +
        'StringStruct("FileVersion",' + repr(VERSION) + '),' +
        'StringStruct("ProductVersion",' + repr(VERSION) + ')])]),' +
        'VarFileInfo([VarStruct("Translation",[1033,1200])])])', encoding='utf-8')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tag', default='qt-dev-' + datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S'))
    args = parser.parse_args()
    if not re.fullmatch(r'qt-dev-[0-9]{8}-[0-9]{6}(?:-[a-z0-9]+)?', args.tag):
        raise ValueError('Use a unique qt-dev-YYYYMMDD-HHMMSS tag')
    pyinstaller_version, pyside_version = validate_inputs()
    output = ROOT / 'build' / 'qt-candidates' / args.tag
    if output.exists() or output.is_symlink():
        raise ValueError('Refusing to overwrite an existing Qt candidate')
    output.mkdir(parents=True, exist_ok=False)
    dist, work = output / 'dist', output / 'work'
    work.mkdir()
    version_resource(work / 'product-version.txt')
    command = [sys.executable, '-I', '-B', '-m', 'PyInstaller', '--onefile', '--windowed',
               '--noupx', '--name', 'PepeLevelTrackerQt',
               '--version-file', str(work / 'product-version.txt'),
               '--paths', str(ROOT / 'windows'), '--hidden-import', 'ctypes.wintypes',
               '--distpath', str(dist), '--workpath', str(work / 'pyinstaller'),
               '--specpath', str(work)]
    for source, destination in allowed_data():
        command += ['--add-data', str(source) + ';' + destination]
    command.append(str(ROOT / 'windows' / 'qt_client.py'))
    environment = {**os.environ, 'PYTHONNOUSERSITE': '1',
                   'PYINSTALLER_CONFIG_DIR': str(work / 'cache')}
    with (work / 'pyinstaller.log').open('w', encoding='utf-8') as log:
        subprocess.run(command, cwd=ROOT, env=environment, stdout=log,
                       stderr=subprocess.STDOUT, check=True)
    exe = dist / 'PepeLevelTrackerQt.exe'
    if not exe.is_file() or exe.read_bytes()[:2] != b'MZ':
        raise ValueError('Qt EXE missing or not a Windows PE file')
    from PyInstaller.archive.readers import CArchiveReader
    members = set(CArchiveReader(str(exe)).toc)
    required = {destination.replace('/', '\\') + '\\' + source.name
                for source, destination in allowed_data()}
    missing = sorted(name for name in required if name not in members)
    if missing:
        raise ValueError('Missing frozen resources: ' + ', '.join(missing))
    if not any(name.lower().endswith('platforms\\qwindows.dll') for name in members):
        raise ValueError('Qt Windows platform plugin missing')
    if any(name.lower().endswith(('.dpapi', '.token', '.sqlite', '.db')) or 'guildos' in name.lower()
           for name in members):
        raise ValueError('Forbidden user data or foreign addon in frozen archive')
    subprocess.run([str(exe), '--check-ui'], cwd=output, timeout=120, check=True)
    screenshot = work / 'frozen-ui.png'
    subprocess.run([str(exe), '--capture-ui', str(screenshot)], cwd=output,
                   timeout=120, check=True)
    if not screenshot.is_file():
        raise ValueError('Frozen Qt screenshot missing')
    sha = hashlib.sha256(exe.read_bytes()).hexdigest()
    (dist / 'SHA256SUMS.txt').write_text(sha + '  ' + exe.name + '\n', encoding='ascii')
    evidence = {'version': VERSION, 'python': platform.python_version(),
                'pyinstaller': pyinstaller_version, 'pyside6': pyside_version,
                'exe_sha256': sha, 'exe_bytes': exe.stat().st_size,
                'assets': sorted(required), 'qt_plugin': 'platforms/qwindows.dll',
                'frozen_smoke': 'passed; offline UI only',
                'source': 'windows/qt_client.py', 'status': 'unshipped development candidate'}
    (work / 'evidence.json').write_text(json.dumps(evidence, indent=2) + '\n', encoding='utf-8')
    print(exe)
    print('version=' + VERSION)
    print('sha256=' + sha)


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, subprocess.CalledProcessError, subprocess.TimeoutExpired) as error:
        raise SystemExit(str(error)) from None
