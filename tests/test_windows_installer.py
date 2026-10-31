"""Installer policy/version/provenance tests. Never compile or install an EXE."""
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import patch
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'windows'))
from product_version import VERSION
from windows_startup import INSTALLER_MUTEX
spec = importlib.util.spec_from_file_location('windows_installer_builder', ROOT/'tools/build_windows_installer.py')
builder = importlib.util.module_from_spec(spec)
spec.loader.exec_module(builder)


class InstallerTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.exe = self.root/'candidate.exe'
        self.exe.write_bytes(b'MZsynthetic')
        self.evidence = self.root/'provenance.json'
        self.proof = {'product_version': VERSION, 'exe_sha256': builder.digest(self.exe),
                      'source_tests': {'tests': 1, 'failures': 0, 'errors': 0, 'skipped': 0},
                      'frozen_tests': {'tests': 1, 'failures': 0, 'errors': 0, 'skipped': 0},
                      'source_sha256': {p.relative_to(ROOT).as_posix(): builder.digest(p)
                                       for folder in ('windows','addon','installer') for p in (ROOT/folder).rglob('*')
                                       if p.is_file() and '__pycache__' not in p.parts and not p.name.endswith('.before-autosync-fix')}}
        self.write()

    def write(self):
        self.evidence.write_text(json.dumps(self.proof))

    def test_verified_candidate_matches_current_product_sources(self):
        self.assertEqual(builder.validate_candidate(self.exe, self.evidence)['product_version'], VERSION)

    def test_reject_tampered_stale_or_untested_candidate(self):
        for modification in ('hash','version','skipped','missing','source'):
            with self.subTest(modification=modification):
                old = json.loads(json.dumps(self.proof))
                if modification == 'hash': self.proof['exe_sha256'] = 'wrong'
                elif modification == 'version': self.proof['product_version'] = '0.0.0'
                elif modification == 'skipped': self.proof['frozen_tests']['skipped'] = 1
                elif modification == 'missing': self.proof.pop('source_tests')
                elif modification == 'source': self.proof['source_sha256'].pop('windows/product_version.py')
                self.write()
                with self.assertRaises(ValueError): builder.validate_candidate(self.exe, self.evidence)
                self.proof = old

    def test_qt_evidence_is_not_yet_accepted_by_installer_builder(self):
        self.proof['client_type'] = 'Qt'
        self.write()
        with self.assertRaisesRegex(ValueError, 'Qt installer integration is not enabled'):
            builder.validate_candidate(self.exe, self.evidence)

    def test_installer_policy_has_no_game_or_profile_deletion(self):
        text = (ROOT/'installer/WoWForeverLevelTracker.iss').read_text()
        for required in ('PrivilegesRequired=lowest','MinVersion=10.0','ArchitecturesAllowed=x64os',
                         'AppMutex='+INSTALLER_MUTEX, 'UsePreviousAppDir=yes', 'Parameters: "--onboard"',
                         'CompareText(Existing, Target)', 'AppVersion={#ProductVersion}', '{localappdata}\\Programs\\WoWForeverLevelTracker'):
            self.assertIn(required, text)
        for forbidden in ('[InstallDelete]', '[UninstallDelete]', 'WTF', 'SavedVariables', 'GuildOS'):
            self.assertNotIn(forbidden, text)
        # Addon files are bundled under app, not written into an unverified game.
        self.assertIn('DestDir: "{app}\\addon\\GuildLevelTracker"', text)

    def test_linux_builder_refuses_without_creating_output(self):
        output = self.root/'never-created'
        with patch.object(builder.os, 'name', 'posix'):
            with self.assertRaisesRegex(ValueError, 'Native Windows'):
                builder.build(self.exe, self.evidence, self.root/'ISCC.exe', output, '0'*64)
        self.assertFalse(output.exists())

    def test_authoritative_version_used_by_application_and_build(self):
        import re
        self.assertRegex(VERSION, r'^\d+\.\d+\.\d+$')
        self.assertIn('## ' + VERSION, (ROOT/'CHANGELOG.md').read_text())
        for name in ('windows/gui_client.py','tools/build_windows_beta.py','tools/build_windows_installer.py'):
            self.assertIn('from product_version import ', (ROOT/name).read_text())


    def test_simulated_compiler_keeps_version_checksums_and_old_output(self):
        compiler = self.root/'ISCC.exe'
        compiler.write_bytes(b'MZsynthetic-compiler')
        output = self.root/'fresh-output'
        def compile_fixture(command, **kwargs):
            (output/f'WoWForeverLevelTracker-{VERSION}-Setup.exe').write_bytes(b'MZsynthetic-installer')
        with patch.object(builder, 'os', SimpleNamespace(name='nt')), patch.object(builder, 'OUTPUT_ROOT', self.root), patch.object(builder.subprocess, 'run', side_effect=compile_fixture) as compile_call:
            artifact = builder.build(self.exe, self.evidence, compiler, output, builder.digest(compiler))
            self.assertEqual(artifact.name, f'WoWForeverLevelTracker-{VERSION}-Setup.exe')
            proof = json.loads((output/'installer-provenance.json').read_text())
            self.assertEqual(proof['product_version'], VERSION)
            self.assertEqual(proof['exe_sha256'], builder.digest(self.exe))
            self.assertIn('unsigned development candidate', proof['status'])
            self.assertEqual((output/'payload/installation-owner.txt').read_text(), 'WoWForeverLevelTracker.Product')
            self.assertEqual({p.name for p in (output/'payload/addon/GuildLevelTracker').iterdir()}, {'GuildLevelTracker.toc','Tracker.lua'})
            before = {p.relative_to(output): p.read_bytes() for p in output.rglob('*') if p.is_file()}
            with self.assertRaisesRegex(ValueError, 'new output'):
                builder.build(self.exe, self.evidence, compiler, output, builder.digest(compiler))
            self.assertEqual(before, {p.relative_to(output): p.read_bytes() for p in output.rglob('*') if p.is_file()})
            compile_call.assert_called_once()

    def test_unapproved_compiler_never_creates_output(self):
        compiler = self.root/'ISCC.exe'
        compiler.write_bytes(b'MZsynthetic-compiler')
        output = self.root/'never-created'
        with patch.object(builder, 'os', SimpleNamespace(name='nt')), patch.object(builder.subprocess, 'run') as compile_call:
            with self.assertRaisesRegex(ValueError, 'independently approved'):
                builder.build(self.exe, self.evidence, compiler, output, '0'*64)
            self.assertFalse(output.exists())
            compile_call.assert_not_called()

    def test_invalid_provenance_mapping_is_rejected(self):
        self.evidence.write_text('[]')
        with self.assertRaisesRegex(ValueError, 'Invalid native'):
            builder.validate_candidate(self.exe, self.evidence)

    def test_compiler_cannot_write_to_foreign_namespace(self):
        compiler = self.root/'ISCC.exe'
        compiler.write_bytes(b'MZsynthetic-compiler')
        foreign = self.root/'ForeignTarget'
        foreign.mkdir()
        sentinel = foreign/'preserve.txt'
        sentinel.write_text('Synthetic unrelated file')
        with patch.object(builder, 'os', SimpleNamespace(name='nt')), patch.object(builder.subprocess, 'run') as compile_call:
            with self.assertRaisesRegex(ValueError, 'checkout dist'):
                builder.build(self.exe, self.evidence, compiler, foreign/'output', builder.digest(compiler))
            compile_call.assert_not_called()
        self.assertEqual(sentinel.read_text(), 'Synthetic unrelated file')
        self.assertFalse((foreign/'output').exists())

    def test_linked_addon_source_rejected_before_staging(self):
        with patch.object(builder, 'ordinary_path', lambda path: Path(path).name != 'Tracker.lua'):
            with self.assertRaisesRegex(ValueError, 'Linked product'):
                builder.validate_candidate(self.exe, self.evidence)
