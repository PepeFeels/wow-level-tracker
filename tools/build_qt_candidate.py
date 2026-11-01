"""Build an isolated, unshipped PySide6 Windows development EXE.

Runs no installer, network login, game operation or profile migration.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import importlib.metadata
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
sys.path.insert(0, str(ROOT / 'tools'))
from addon_manager import FILES, digest, read_regular, trusted_manifest
from bundled_addon import MANIFEST, PIN
from product_version import QT_RELEASE_VERSION, PRODUCT_NAME
from wow_detection import ordinary_path
from build_windows_beta import run_tests
from qt_provenance import COMMANDS, locked_versions, source_hashes, validate_candidate

CLASSES = ('druid', 'hunter', 'mage', 'paladin', 'priest', 'rogue',
           'shaman', 'warlock', 'warrior')
SOURCE_TESTS = ('test_qt_client.py', 'test_uninstall_options.py',
                'test_profile_data.py', 'test_addon_manager.py',
                'test_installer_safety.py', 'test_windows_installer.py',
                'test_qt_windows_installer.py',
                'test_windows_startup.py', 'test_gui_preferences.py',
                'test_receiver_settings.py', 'test_oauth_workflow.py',
                'test_windows_dpapi_client_integration.py',
                'test_qt_provenance.py')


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


def has_frozen_timezone(members):
    return any(name.replace('\\', '/').lower() == 'tzdata/zoneinfo/europe/stockholm'
               for name in members)


def make_icon(source, destination):
    """Build a multi-size ICO from the exact existing tray/logo artwork."""
    from PySide6.QtCore import QBuffer, QByteArray, QIODevice, Qt
    from PySide6.QtGui import QColor, QImage, QPainter

    original = QImage(str(source))
    if original.isNull():
        raise ValueError('Existing product logo cannot be loaded for EXE icon')
    entries = []
    for size in (16, 24, 32, 48, 64, 128, 256):
        canvas = QImage(size, size, QImage.Format_RGBA8888)
        canvas.fill(QColor(0, 0, 0, 0))
        painter = QPainter(canvas)
        scaled = original.scaled(size, size, Qt.KeepAspectRatio, Qt.SmoothTransformation)
        painter.drawImage((size - scaled.width()) // 2, (size - scaled.height()) // 2, scaled)
        painter.end()
        data = QByteArray()
        buffer = QBuffer(data)
        if not buffer.open(QIODevice.WriteOnly) or not canvas.save(buffer, 'PNG'):
            raise ValueError('Could not encode product logo ICO image')
        entries.append((size, bytes(data)))
    offset = 6 + 16 * len(entries)
    directory = bytearray(struct.pack('<HHH', 0, 1, len(entries)))
    payload = bytearray()
    for size, data in entries:
        directory.extend(struct.pack('<BBBBHHII', size if size < 256 else 0,
                                     size if size < 256 else 0, 0, 0, 1, 32,
                                     len(data), offset + len(payload)))
        payload.extend(data)
    Path(destination).write_bytes(directory + payload)
    return Path(destination)


def has_pe_icon(exe):
    """Require both executable icon resource types in the PE resource tree."""
    import pefile
    pe = pefile.PE(str(exe), fast_load=False)
    if not hasattr(pe, 'DIRECTORY_ENTRY_RESOURCE'):
        return False
    types = {entry.id for entry in pe.DIRECTORY_ENTRY_RESOURCE.entries if entry.id is not None}
    return 3 in types and 14 in types  # RT_ICON and RT_GROUP_ICON


def pyinstaller_command(work, dist):
    command = [sys.executable, '-I', '-B', '-m', 'PyInstaller', '--onefile', '--windowed',
               '--noupx', '--name', 'PepeLevelTrackerQt',
               '--icon', str(Path(work) / 'PepeLevelTracker.ico'),
               '--version-file', str(work / 'product-version.txt'),
               '--paths', str(ROOT / 'windows'), '--collect-all', 'tzdata',
               '--hidden-import', 'ctypes.wintypes',
               '--distpath', str(dist), '--workpath', str(work / 'pyinstaller'),
               '--specpath', str(work)]
    for source, destination in allowed_data():
        command += ['--add-data', str(source) + ';' + destination]
    command.append(str(ROOT / 'windows' / 'qt_client.py'))
    return command


def validate_inputs(expected_python='3.12.10'):
    if (os.name != 'nt' or struct.calcsize('P') != 8 or
            platform.machine().lower() not in ('amd64', 'x86_64') or
            sys.version_info[:2] != (3, 12) or platform.python_version() != expected_python):
        raise ValueError('Native Windows x64 with the declared CPython 3.12 patch required')
    if sys.prefix == sys.base_prefix or os.environ.get('PYTHONPATH'):
        raise ValueError('Use an isolated Qt build venv without PYTHONPATH')
    if 'include-system-site-packages = false' not in (Path(sys.prefix) / 'pyvenv.cfg').read_text().lower():
        raise ValueError('Qt build venv must exclude system site packages')
    locked = locked_versions(ROOT)
    installed = {item.metadata['Name'].lower().replace('_', '-').replace('.', '-'): item.version
                 for item in importlib.metadata.distributions()}
    if set(installed) - set(locked) - {'pip'} or any(installed.get(name) != version for name, version in locked.items()):
        raise ValueError('Qt build dependencies differ from the pinned lock')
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
    return PyInstaller.__version__, PySide6.__version__, installed


def version_resource(path):
    numeric = tuple(int(part) for part in QT_RELEASE_VERSION.split('.')) + (0,)
    path.write_text(
        'VSVersionInfo(ffi=FixedFileInfo(filevers=' + repr(numeric) +
        ',prodvers=' + repr(numeric) +
        ',mask=0x3f,flags=0,OS=0x40004,fileType=1,subtype=0,date=(0,0)),kids=[' +
        'StringFileInfo([StringTable("040904B0",[' +
        'StringStruct("ProductName",' + repr(PRODUCT_NAME) + '),' +
        'StringStruct("FileDescription","Pepe Level Tracker Qt development candidate"),' +
        'StringStruct("FileVersion",' + repr(QT_RELEASE_VERSION) + '),' +
        'StringStruct("ProductVersion",' + repr(QT_RELEASE_VERSION) + ')])]),' +
        'VarFileInfo([VarStruct("Translation",[1033,1200])])])', encoding='utf-8')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tag', default='qt-dev-' + datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S'))
    parser.add_argument('--expected-python', default='3.12.10')
    args = parser.parse_args()
    if not re.fullmatch(r'qt-dev-[0-9]{8}-[0-9]{6}(?:-[a-z0-9]+)?', args.tag):
        raise ValueError('Use a unique qt-dev-YYYYMMDD-HHMMSS tag')
    pyinstaller_version, pyside_version, installed = validate_inputs(args.expected_python)
    sys.path.insert(0, str(ROOT))
    assets = tuple(source for source, _ in allowed_data())
    sources = source_hashes(ROOT, assets=assets)
    output = ROOT / 'build' / 'qt-candidates' / args.tag
    if output.exists() or output.is_symlink():
        raise ValueError('Refusing to overwrite an existing Qt candidate')
    output.mkdir(parents=True, exist_ok=False)
    dist, work = output / 'dist', output / 'work'
    work.mkdir()
    source_results = run_tests(SOURCE_TESTS, work / 'native-source-tests.log')
    if source_hashes(ROOT, assets=assets) != sources:
        raise ValueError('Qt sources changed during native source tests')
    version_resource(work / 'product-version.txt')
    make_icon(ROOT / 'design' / 'references' / 'WoW_Forever_Logo.png', work / 'PepeLevelTracker.ico')
    command = pyinstaller_command(work, dist)
    environment = {**os.environ, 'PYTHONNOUSERSITE': '1',
                   'PYINSTALLER_CONFIG_DIR': str(work / 'cache')}
    with (work / 'pyinstaller.log').open('w', encoding='utf-8') as log:
        subprocess.run(command, cwd=ROOT, env=environment, stdout=log,
                       stderr=subprocess.STDOUT, check=True)
    exe = dist / 'PepeLevelTrackerQt.exe'
    if not exe.is_file() or exe.read_bytes()[:2] != b'MZ':
        raise ValueError('Qt EXE missing or not a Windows PE file')
    if not has_pe_icon(exe):
        raise ValueError('Qt EXE is missing RT_ICON or RT_GROUP_ICON resources')
    from PyInstaller.archive.readers import CArchiveReader
    members = set(CArchiveReader(str(exe)).toc)
    required = {destination.replace('/', '\\') + '\\' + source.name
                for source, destination in allowed_data()}
    missing = sorted(name for name in required if name not in members)
    if missing:
        raise ValueError('Missing frozen resources: ' + ', '.join(missing))
    if not any(name.lower().endswith('platforms\\qwindows.dll') for name in members):
        raise ValueError('Qt Windows platform plugin missing')
    if not has_frozen_timezone(members):
        raise ValueError('Frozen Europe/Stockholm timezone data missing')
    if any(name.lower().endswith(('.dpapi', '.token', '.sqlite', '.db')) or 'guildos' in name.lower()
           for name in members):
        raise ValueError('Forbidden user data or foreign addon in frozen archive')
    subprocess.run([str(exe), '--check-ui'], cwd=output, timeout=120, check=True)
    subprocess.run([str(exe), '--check-timezone'], cwd=output,
                   env={**environment, 'PYTHONTZPATH': ''}, timeout=120, check=True)
    screenshot = work / 'frozen-ui.png'
    subprocess.run([str(exe), '--capture-ui', str(screenshot)], cwd=output,
                   timeout=120, check=True)
    if not screenshot.is_file():
        raise ValueError('Frozen Qt screenshot missing')
    os.environ['WLT_TEST_QT_EXE'] = str(exe)
    frozen_results = run_tests(['test_frozen_qt_commands.py'], work / 'frozen-acceptance.log')
    if frozen_results['tests'] != len(COMMANDS):
        raise ValueError('Required frozen Qt command suite is incomplete')
    if source_hashes(ROOT, assets=assets) != sources:
        raise ValueError('Qt sources changed during native frozen tests')
    sha = hashlib.sha256(exe.read_bytes()).hexdigest()
    (dist / 'SHA256SUMS.txt').write_text(sha + '  ' + exe.name + '\n', encoding='ascii')
    evidence = {'schema': 1, 'client_type': 'Qt', 'product_version': QT_RELEASE_VERSION,
                'python': platform.python_version(), 'platform': platform.platform(),
                'pyinstaller': pyinstaller_version, 'pyside6': pyside_version,
                'build_distributions': installed,
                'exe_sha256': sha, 'exe_bytes': exe.stat().st_size,
                'exe_icon_source': 'design/references/WoW_Forever_Logo.png',
                'exe_icon_source_sha256': hashlib.sha256((ROOT / 'design' / 'references' / 'WoW_Forever_Logo.png').read_bytes()).hexdigest(),
                'assets': sorted(required), 'qt_plugin': 'platforms/qwindows.dll',
                'asset_sources': sorted(source.relative_to(ROOT).as_posix() for source in assets),
                'source_sha256': sources, 'source_tests': source_results,
                'frozen_tests': frozen_results,
                'frozen_commands': {name: 'passed' for name in COMMANDS},
                'source_test_log_sha256': hashlib.sha256((work / 'native-source-tests.log').read_bytes()).hexdigest(),
                'frozen_test_log_sha256': hashlib.sha256((work / 'frozen-acceptance.log').read_bytes()).hexdigest(),
                'dependency_lock_sha256': hashlib.sha256((ROOT / 'windows' / 'requirements-qt-build.lock').read_bytes()).hexdigest(),
                'source': 'windows/qt_client.py', 'status': 'unshipped development candidate'}
    provenance = work / 'provenance.json'
    provenance.write_text(json.dumps(evidence, indent=2) + '\n', encoding='utf-8')
    validate_candidate(exe, provenance, root=ROOT, assets=assets)
    print(exe)
    print('version=' + QT_RELEASE_VERSION)
    print('sha256=' + sha)


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, subprocess.CalledProcessError, subprocess.TimeoutExpired) as error:
        raise SystemExit(str(error)) from None
