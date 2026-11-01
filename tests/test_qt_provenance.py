"""Structural Qt evidence tests with synthetic bytes; no native acceptance claim."""
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
sys.path.insert(0, str(ROOT / 'windows'))

import build_qt_candidate as builder
import qt_provenance as proof_tools
from product_version import DEVELOPMENT_VERSION, VERSION


class QtProvenanceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.exe = self.root / 'PepeLevelTrackerQt.exe'
        self.exe.write_bytes(b'MZsynthetic-test-only')
        self.evidence = self.root / 'provenance.json'
        self.assets = tuple(source for source, _ in builder.allowed_data())
        self.sources = proof_tools.source_hashes(ROOT, assets=self.assets)
        self.source_log = self.root / 'native-source-tests.log'
        self.frozen_log = self.root / 'frozen-acceptance.log'
        self.source_log.write_text('Ran 1 test in 0.001s\n\nOK\n', encoding='utf-8')
        self.frozen_log.write_text(''.join(
            f'{method} (test_frozen_qt_commands.FrozenQtCommands.{method}) ... ok\n'
            for method in proof_tools.FROZEN_METHODS.values()) +
            f'Ran {len(proof_tools.COMMANDS)} tests in 0.001s\n\nOK\n', encoding='utf-8')
        self.record = {
            'schema': 1, 'client_type': 'Qt', 'product_version': DEVELOPMENT_VERSION,
            'python': '3.12.10', 'platform': 'Windows-11-synthetic',
            'pyinstaller': proof_tools.locked_versions(ROOT)['pyinstaller'],
            'pyside6': proof_tools.locked_versions(ROOT)['pyside6'],
            'build_distributions': proof_tools.locked_versions(ROOT),
            'source': 'windows/qt_client.py', 'exe_sha256': proof_tools.digest(self.exe),
            'exe_bytes': self.exe.stat().st_size,
            'source_sha256': self.sources,
            'source_tests': {'tests': 1, 'skipped': 0, 'failures': 0, 'errors': 0},
            'frozen_tests': {'tests': len(proof_tools.COMMANDS), 'skipped': 0, 'failures': 0, 'errors': 0},
            'frozen_commands': {name: 'passed' for name in proof_tools.COMMANDS},
            'asset_sources': sorted(source.relative_to(ROOT).as_posix() for source in self.assets),
            'qt_plugin': 'platforms/qwindows.dll',
            'exe_icon_source': 'design/references/WoW_Forever_Logo.png',
            'exe_icon_source_sha256': proof_tools.digest(ROOT / 'design/references/WoW_Forever_Logo.png'),
            'dependency_lock_sha256': proof_tools.digest(ROOT / 'windows/requirements-qt-build.lock'),
            'source_test_log_sha256': proof_tools.digest(self.source_log),
            'frozen_test_log_sha256': proof_tools.digest(self.frozen_log),
        }
        self.write()

    def write(self):
        self.evidence.write_text(json.dumps(self.record), encoding='utf-8')

    def validate(self):
        return proof_tools.validate_candidate(self.exe, self.evidence, root=ROOT, assets=self.assets)

    def test_structural_fixture_matches_exact_current_sources(self):
        # This fixture checks the parser only. It has not run a frozen EXE.
        self.assertEqual(self.validate()['client_type'], 'Qt')

    def test_wrong_version_hash_type_or_schema_refused(self):
        for key, value in (('product_version', '0.0.0'), ('exe_sha256', '0' * 64),
                           ('client_type', 'Tk'), ('client_type', None), ('schema', True),
                           ('platform', 'Linux-synthetic'), ('pyside6', '0.0.0')):
            with self.subTest(key=key, value=value):
                old = self.record[key]
                self.record[key] = value
                self.write()
                with self.assertRaises(ValueError):
                    self.validate()
                self.record[key] = old

    def test_missing_or_failed_tests_and_commands_refused(self):
        for change in ('missing_source', 'missing_frozen', 'skipped', 'failure', 'command', 'count'):
            with self.subTest(change=change):
                before = json.loads(json.dumps(self.record))
                if change == 'missing_source':
                    self.record.pop('source_tests')
                elif change == 'missing_frozen':
                    self.record.pop('frozen_tests')
                elif change == 'skipped':
                    self.record['source_tests']['skipped'] = 1
                elif change == 'failure':
                    self.record['frozen_tests']['failures'] = 1
                elif change == 'command':
                    self.record['frozen_commands'].pop('--uninstall-options')
                elif change == 'count':
                    self.record['frozen_tests']['tests'] = 1
                self.write()
                with self.assertRaises(ValueError):
                    self.validate()
                self.record = before

    def test_source_addon_installer_asset_and_log_tampering_refused(self):
        for path in ('windows/qt_client.py', 'addon/GuildLevelTracker/Tracker.lua',
                     'installer/WoWForeverLevelTracker.iss', 'tools/build_qt_candidate.py',
                     'tests/test_qt_client.py'):
            with self.subTest(path=path):
                self.record['source_sha256'][path] = '0' * 64
                self.write()
                with self.assertRaises(ValueError):
                    self.validate()
                self.record['source_sha256'][path] = self.sources[path]
        self.record['source_sha256'].pop('windows/qt_backend.py')
        self.write()
        with self.assertRaises(ValueError):
            self.validate()
        self.record['source_sha256'] = dict(self.sources)
        self.record['asset_sources'].pop()
        self.write()
        with self.assertRaises(ValueError):
            self.validate()
        self.record['asset_sources'] = sorted(source.relative_to(ROOT).as_posix() for source in self.assets)
        self.write()
        self.frozen_log.write_text('tampered', encoding='utf-8')
        with self.assertRaises(ValueError):
            self.validate()
        self.frozen_log.write_text(f'Ran {len(proof_tools.COMMANDS)} tests in 0.001s\n\nOK\n', encoding='utf-8')
        self.record['frozen_test_log_sha256'] = proof_tools.digest(self.frozen_log)
        self.write()
        with self.assertRaisesRegex(ValueError, 'command test result missing'):
            self.validate()

    def test_missing_or_linked_source_and_candidate_refused(self):
        with patch.object(proof_tools, 'REQUIRED_SOURCES', proof_tools.REQUIRED_SOURCES | {'windows/missing-qt.py'}):
            with self.assertRaises(ValueError):
                proof_tools.source_hashes(ROOT, assets=self.assets)
        original = proof_tools.ordinary_path
        with patch.object(proof_tools, 'ordinary_path', side_effect=lambda path:
                          Path(path).name != 'qt_client.py' and original(path)):
            with self.assertRaises(ValueError):
                self.validate()
        with patch.object(proof_tools, 'ordinary_path', side_effect=lambda path:
                          Path(path) != self.exe and original(path)):
            with self.assertRaises(ValueError):
                self.validate()

    def test_builder_native_gate_uses_real_runner_and_no_skips(self):
        self.assertIn('test_qt_client.py', builder.SOURCE_TESTS)
        self.assertIn('test_uninstall_options.py', builder.SOURCE_TESTS)
        self.assertIn('test_qt_provenance.py', builder.SOURCE_TESTS)
        self.assertEqual(proof_tools.COMMANDS,
                         ('--version', '--check-ui', '--check-timezone', '--onboard', '--uninstall-options'))
        with self.assertRaisesRegex(ValueError, 'declared CPython'):
            builder.validate_inputs('3.12.999')

    def test_exact_hash_locked_wheels_and_complete_versions(self):
        versions = proof_tools.locked_versions(ROOT)
        self.assertEqual(len(versions), 14)
        self.assertEqual(set(versions), set(proof_tools.APPROVED_WHEELS))
        self.assertEqual(versions['pyside6-pdf'], '6.12.0.140')
        self.assertEqual(versions['pyside6-webengine'], '6.12.0.140')
        self.assertEqual(versions['tzdata'], '2025.2')
        for name, (version, wheel, sha) in proof_tools.APPROVED_WHEELS.items():
            with self.subTest(name=name):
                self.assertEqual(versions[name], version)
                self.assertTrue(wheel.endswith(('-win_amd64.whl', '-none-any.whl')))
                self.assertRegex(sha, r'\A[0-9a-f]{64}\Z')

    def test_lock_rejects_wrong_hash_missing_package_version_and_extra(self):
        lock = (ROOT / 'windows/requirements-qt-build.lock').read_text(encoding='utf-8')
        lines = lock.splitlines()
        first = next(index for index, line in enumerate(lines) if line.startswith('PyInstaller=='))
        cases = {
            'wrong_hash': lines[:first] + [lines[first][:-64] + '0' * 64] + lines[first + 1:],
            'bad_hash_syntax': lines[:first] + [lines[first].replace('--hash=sha256:', '--hash=sha1:')] + lines[first + 1:],
            'missing_package': [line for line in lines if not line.startswith('tzdata==')],
            'wrong_version': [line.replace('PyInstaller==6.22.3', 'PyInstaller==6.22.2') for line in lines],
            'duplicate': lines + [lines[first]],
            'unknown_package': lines + ['Pillow==11.3.0 --hash=sha256:' + '0' * 64],
        }
        folder = self.root / 'windows'
        folder.mkdir()
        for name, changed in cases.items():
            with self.subTest(name=name):
                (folder / 'requirements-qt-build.lock').write_text('\n'.join(changed) + '\n', encoding='utf-8')
                with self.assertRaises(ValueError):
                    proof_tools.locked_versions(self.root)

    def test_timezone_collection_and_archive_gate(self):
        command = builder.pyinstaller_command(self.root / 'work', self.root / 'dist')
        self.assertEqual(command[command.index('--collect-all') + 1], 'tzdata')
        self.assertEqual(command[command.index('--icon') + 1], str(self.root / 'work/PepeLevelTracker.ico'))
        self.assertEqual(command[-1], str(ROOT / 'windows/qt_client.py'))
        self.assertTrue(builder.has_frozen_timezone({'tzdata\\zoneinfo\\Europe\\Stockholm'}))
        for members in ({'tzdata/zoneinfo/Europe/Berlin'},
                        {'other/tzdata/zoneinfo/Europe/Stockholm'}, set()):
            with self.subTest(members=members):
                self.assertFalse(builder.has_frozen_timezone(members))

    def test_qt_development_version_is_shared_and_product_version_is_unchanged(self):
        self.assertEqual(VERSION, '0.2.0')
        self.assertEqual(DEVELOPMENT_VERSION, '1.1.0')
        version_file = self.root / 'product-version.txt'
        builder.version_resource(version_file)
        resource = version_file.read_text(encoding='utf-8')
        self.assertIn('filevers=(1, 1, 0, 0)', resource)
        self.assertIn('prodvers=(1, 1, 0, 0)', resource)
        self.assertIn('"FileVersion",\'1.1.0\'', resource)
        self.assertIn('"ProductVersion",\'1.1.0\'', resource)

    def test_existing_product_logo_generates_multisize_ico_and_pe_icon_gate(self):
        import struct
        from types import SimpleNamespace
        icon = builder.make_icon(ROOT / 'design/references/WoW_Forever_Logo.png', self.root / 'product.ico')
        data = icon.read_bytes()
        reserved, kind, count = struct.unpack_from('<HHH', data)
        self.assertEqual((reserved, kind, count), (0, 1, 7))
        for index, size in enumerate((16, 24, 32, 48, 64, 128, 256)):
            width, height, _colors, _reserved, _planes, bits, length, offset = struct.unpack_from(
                '<BBBBHHII', data, 6 + index * 16)
            self.assertEqual((width or 256, height or 256, bits), (size, size, 32))
            self.assertEqual(data[offset:offset + 8], b'\x89PNG\r\n\x1a\n')
            self.assertGreater(length, 8)
        pefile = SimpleNamespace(PE=lambda _path, fast_load=False: SimpleNamespace(
            DIRECTORY_ENTRY_RESOURCE=SimpleNamespace(entries=[
                SimpleNamespace(id=3), SimpleNamespace(id=14)])))
        with patch.dict(sys.modules, {'pefile': pefile}):
            self.assertTrue(builder.has_pe_icon(self.exe))
            pefile.PE = lambda _path, fast_load=False: SimpleNamespace(
                DIRECTORY_ENTRY_RESOURCE=SimpleNamespace(entries=[SimpleNamespace(id=3)]))
            self.assertFalse(builder.has_pe_icon(self.exe))

    def test_provenance_requires_existing_logo_source_for_exe_icon(self):
        self.record['exe_icon_source_sha256'] = '0' * 64
        self.write()
        with self.assertRaisesRegex(ValueError, 'identity or build lock'):
            self.validate()

    def test_provenance_rejects_missing_or_wrong_build_distribution(self):
        for name, change in (('tzdata', None), ('pyside6-pdf', '6.12.0.1')):
            with self.subTest(name=name):
                original = self.record['build_distributions'].get(name)
                if change is None:
                    self.record['build_distributions'].pop(name)
                else:
                    self.record['build_distributions'][name] = change
                self.write()
                with self.assertRaisesRegex(ValueError, 'build environment differs'):
                    self.validate()
                self.record['build_distributions'][name] = original


if __name__ == '__main__':
    unittest.main()
