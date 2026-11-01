"""Strict local Qt candidate evidence checks; no installer integration yet."""
import hashlib
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'windows'))
from product_version import QT_RELEASE_VERSION
from wow_detection import ordinary_path

SOURCE_ROOTS = ('windows', 'addon', 'installer', 'tools', 'tests')
REQUIRED_SOURCES = {
    'windows/product_version.py', 'windows/qt_client.py', 'windows/qt_backend.py',
    'windows/qt_prototype.py', 'windows/qt_prototype.qss',
    'windows/requirements-qt-build.lock', 'windows/uninstall_options.py',
    'addon/GuildLevelTracker/GuildLevelTracker.toc',
    'addon/GuildLevelTracker/Tracker.lua',
    'installer/WoWForeverLevelTracker.iss',
    'installer/WoWForeverLevelTrackerQt.iss',
    'tools/build_qt_candidate.py', 'tools/qt_provenance.py',
    'tools/build_qt_windows_installer.py',
    'tests/test_qt_client.py', 'tests/test_frozen_qt_commands.py',
    'tests/test_qt_windows_installer.py',
    'tests/test_uninstall_options.py',
}
COMMANDS = ('--version', '--check-ui', '--check-timezone', '--onboard', '--uninstall-options')
FROZEN_METHODS = {
    '--version': 'test_version', '--check-ui': 'test_offline_ui',
    '--check-timezone': 'test_offline_timezone',
    '--onboard': 'test_onboard_opens_without_profile_write',
    '--uninstall-options': 'test_uninstall_cancel',
}
HEX = re.compile(r'[0-9a-f]{64}\Z')
LOCK_LINE = re.compile(r'([A-Za-z0-9][A-Za-z0-9._-]*)==([0-9]+(?:\.[0-9]+)*) '
                       r'--hash=sha256:([0-9a-f]{64})\Z')
# Exact reviewed PyPI wheel filename and SHA-256 for CPython 3.12, Windows x64.
APPROVED_WHEELS = {
    'pyinstaller': ('6.22.3', 'pyinstaller-6.22.3-py3-none-win_amd64.whl', '500bd58c7bf7e584a8435adccbd763a0b918d5c12b08d74ff50fd79b2915458b'),
    'pyside6': ('6.12.0', 'pyside6-6.12.0-cp310-abi3-win_amd64.whl', '31a8d2893f2f28ab483b1534dde0438f27af6e234593de30425cb4729052d8f8'),
    'pyside6-addons': ('6.12.0', 'pyside6_addons-6.12.0-cp310-abi3-win_amd64.whl', '98d8d62010da6605344cee83e5c96fb846170a1f2d924523f10f5d92078b02b0'),
    'pyside6-essentials': ('6.12.0', 'pyside6_essentials-6.12.0-cp310-abi3-win_amd64.whl', 'c9a95102aa23c1f86516a30d5a9be37552d324eee7e567eb7508973f1218cb42'),
    'pyside6-pdf': ('6.12.0.140', 'pyside6_pdf-6.12.0.140-cp310-abi3-win_amd64.whl', '4971ba1a0ca15e7c29cfd808e9600aeb46b2305dad01456eb09fa3197166268e'),
    'pyside6-webengine': ('6.12.0.140', 'pyside6_webengine-6.12.0.140-cp310-abi3-win_amd64.whl', 'f9b61b1d457a591ee590a6b80515f25a3e61e2576a2a0a70566380f9d9de4ab0'),
    'shiboken6': ('6.12.0', 'shiboken6-6.12.0-cp310-abi3-win_amd64.whl', 'a1906cb8116869178c64b6bab52623bbc8b4ceed7b30bfc3c9aa0f6e67f6438e'),
    'altgraph': ('0.17.5', 'altgraph-0.17.5-py2.py3-none-any.whl', 'f3a22400bce1b0c701683820ac4f3b159cd301acab067c51c653e06961600597'),
    'packaging': ('26.3', 'packaging-26.3-py3-none-any.whl', 'd7193f7c8e4e93f444fde0262bf90af30e16fa0ad0ad44cb553c87339b23cd1c'),
    'pefile': ('2024.8.26', 'pefile-2024.8.26-py3-none-any.whl', '76f8b485dcd3b1bb8166f1128d395fa3d87af26360c2358fb75b80019b957c6f'),
    'pyinstaller-hooks-contrib': ('2026.9', 'pyinstaller_hooks_contrib-2026.9-py3-none-any.whl', 'fb3e67dd64122561724c48ad0366ac9e8c16e638b63bf7d85de03bf3fdbf06c3'),
    'pywin32-ctypes': ('0.2.3', 'pywin32_ctypes-0.2.3-py3-none-any.whl', '8a1513379d709975552d202d942d9837758905c8d01eb82b8bcc30918929e7b8'),
    'setuptools': ('84.2.1', 'setuptools-84.2.1-py3-none-any.whl', 'ca140b45d5325a9478f880e351484f62fef15f336462e449ca0c03c873d589c2'),
    'tzdata': ('2025.2', 'tzdata-2025.2-py2.py3-none-any.whl', '1a403fada01ff9221ca8044d701868fa132215d84beb92242d9acd2147f667a8'),
}


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def locked_versions(root=ROOT):
    locked = {}
    for number, line in enumerate((Path(root) / 'windows/requirements-qt-build.lock').read_text(encoding='utf-8').splitlines(), 1):
        line = line.strip()
        if line and not line.startswith('#'):
            match = LOCK_LINE.fullmatch(line)
            if match is None:
                raise ValueError(f'Invalid Qt wheel pin or SHA-256 at line {number}')
            raw_name, version, sha = match.groups()
            name = raw_name.lower().replace('_', '-').replace('.', '-')
            if name in locked or name not in APPROVED_WHEELS or (version, sha) != (
                    APPROVED_WHEELS[name][0], APPROVED_WHEELS[name][2]):
                raise ValueError(f'Unapproved Qt wheel pin at line {number}')
            locked[name] = version
    if set(locked) != set(APPROVED_WHEELS):
        raise ValueError('Qt build lock must contain all 14 approved distributions')
    return locked


def source_hashes(root=ROOT, *, assets=()):
    """Hash the exact source tree and Qt assets, rejecting linked entries."""
    root = Path(root)
    paths = []
    for folder in SOURCE_ROOTS:
        source_root = root / folder
        if not source_root.is_dir() or not ordinary_path(source_root):
            raise ValueError('Missing or linked Qt source root: ' + folder)
        for path in sorted(source_root.rglob('*')):
            if '__pycache__' in path.parts or path.name.endswith(('.pyc', '.before-autosync-fix')):
                continue
            if not ordinary_path(path):
                raise ValueError('Linked Qt source refused: ' + str(path))
            if path.is_file():
                paths.append(path)
            elif not path.is_dir():
                raise ValueError('Nonregular Qt source refused: ' + str(path))
    for path in assets:
        path = Path(path)
        if not path.is_file() or not ordinary_path(path) or not path.resolve().is_relative_to(root.resolve()):
            raise ValueError('Missing, linked or foreign Qt asset: ' + str(path))
        paths.append(path)
    result = {path.relative_to(root).as_posix(): digest(path) for path in paths}
    if not REQUIRED_SOURCES.issubset(result):
        raise ValueError('Required Qt, addon, installer or test source missing')
    return result


def valid_tests(value):
    return (isinstance(value, dict) and type(value.get('tests')) is int and value['tests'] > 0
            and all(type(value.get(key)) is int and value[key] == 0
                    for key in ('skipped', 'failures', 'errors')))


def validate_candidate(candidate, evidence, *, root=ROOT, assets=()):
    """Validate recorded bytes and test gates; a local JSON file is not a signature."""
    candidate, evidence = Path(candidate), Path(evidence)
    for path in (candidate, evidence):
        if not path.is_file() or not ordinary_path(path):
            raise ValueError('Regular unlinked Qt candidate and provenance required')
    proof = json.loads(evidence.read_text(encoding='utf-8'))
    if not isinstance(proof, dict) or type(proof.get('schema')) is not int or proof['schema'] != 1 or proof.get('client_type') != 'Qt':
        raise ValueError('Invalid Qt provenance or client type')
    if proof.get('product_version') != QT_RELEASE_VERSION or proof.get('exe_sha256') != digest(candidate):
        raise ValueError('Qt version or EXE hash mismatch')
    if (candidate.name != 'PepeLevelTrackerQt.exe' or proof.get('exe_bytes') != candidate.stat().st_size
            or proof.get('source') != 'windows/qt_client.py'
            or proof.get('qt_plugin') != 'platforms/qwindows.dll'
            or proof.get('exe_icon_source') != 'design/references/WoW_Forever_Logo.png'
            or proof.get('exe_icon_source_sha256') != digest(Path(root) / 'design/references/WoW_Forever_Logo.png')
            or proof.get('dependency_lock_sha256') != digest(Path(root) / 'windows/requirements-qt-build.lock')):
        raise ValueError('Qt candidate identity or build lock mismatch')
    distributions = proof.get('build_distributions')
    locked = locked_versions(root)
    if (not isinstance(proof.get('python'), str) or not re.fullmatch(r'3\.12\.\d+', proof['python'])
            or not isinstance(proof.get('platform'), str) or not proof['platform'].lower().startswith('windows')
            or not isinstance(distributions, dict)
            or set(distributions) - set(locked) - {'pip'}
            or any(distributions.get(name) != version for name, version in locked.items())
            or proof.get('pyinstaller') != locked['pyinstaller']
            or proof.get('pyside6') != locked['pyside6']):
        raise ValueError('Qt native build environment differs from the lock')
    if candidate.read_bytes()[:2] != b'MZ':
        raise ValueError('Native Windows Qt executable required')
    if any(not valid_tests(proof.get(name)) for name in ('source_tests', 'frozen_tests')):
        raise ValueError('Native Qt tests missing, failed or skipped')
    if proof['frozen_tests']['tests'] != len(COMMANDS):
        raise ValueError('Native frozen Qt command count mismatch')
    for name, filename in (('source_test_log_sha256', 'native-source-tests.log'),
                           ('frozen_test_log_sha256', 'frozen-acceptance.log')):
        log = evidence.parent / filename
        if (not log.is_file() or not ordinary_path(log) or
                proof.get(name) != digest(log)):
            raise ValueError('Qt native test log missing or changed')
        content = log.read_text(encoding='utf-8')
        group = 'source_tests' if name.startswith('source_') else 'frozen_tests'
        count = re.search(r'(?m)^Ran (\d+) tests? in ', content)
        if (count is None or int(count.group(1)) != proof[group]['tests'] or
                not re.search(r'(?m)^OK$', content) or re.search(r'(?m)^FAILED', content)):
            raise ValueError('Qt native test summary differs from provenance')
        if group == 'frozen_tests' and any(not re.search(
                r'(?m)^' + re.escape(method) + r' \([^\n]*\) \.\.\. ok$', content)
                for method in FROZEN_METHODS.values()):
            raise ValueError('Required frozen Qt command test result missing')
    commands = proof.get('frozen_commands')
    if not isinstance(commands, dict) or set(commands) != set(COMMANDS) or any(
            commands[name] != 'passed' for name in COMMANDS):
        raise ValueError('Required frozen Qt command checks missing')
    recorded = proof.get('source_sha256')
    current = source_hashes(root, assets=assets)
    expected_assets = sorted(str(Path(path).relative_to(root).as_posix()) for path in assets)
    if proof.get('asset_sources') != expected_assets:
        raise ValueError('Qt asset allowlist mismatch')
    if not isinstance(recorded, dict) or set(recorded) != set(current) or any(
            not isinstance(value, str) or not HEX.fullmatch(value) or value != current[name]
            for name, value in recorded.items()):
        raise ValueError('Qt source snapshot missing or changed')
    return proof
