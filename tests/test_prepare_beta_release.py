"""Packaging mechanics only. All inputs/Interface/executable are synthetic.

These passing tests never mark the actual product as ready and create no release.
"""
import hashlib
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('prepare_beta_release', ROOT / 'tools/prepare_beta_release.py')
builder = importlib.util.module_from_spec(spec)
spec.loader.exec_module(builder)


class ReleaseAssemblyTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        for name in builder.INPUTS:
            p = self.root / name
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(b'Synthetic documentation only.\n')
        (self.root / 'addon/GuildLevelTracker/GuildLevelTracker.toc').write_text(
            '# Synthetic test Interface, NOT a WoW Forever value\n'
            '## Interface: 99999\n## Version: 0.1.0-beta\n'
            '## SavedVariables: GuildLevelTrackerDB\nTracker.lua\n')
        (self.root / builder.EXE).write_bytes(b'MZSYNTHETIC_NOT_EXECUTABLE')
        self.state = {'tag': builder.TAG, 'gates': {
            name: {'status':'passed', 'evidence':'synthetic test mechanics only'}
            for name in builder.GATES}, 'accepted_risks': {}, 'reviewed_input_sha256': {
                name: hashlib.sha256((self.root/name).read_bytes()).hexdigest()
                for name in builder.INPUTS}}
        self.save()

    def save(self):
        (self.root / builder.RELEASE / 'release-readiness.json').write_text(json.dumps(self.state))

    def test_both_archives_reproducible_allowlisted_and_checksummed(self):
        # Stray sensitive-looking data must never be swept into the archive.
        (self.root/'server.env').write_text('SYNTHETIC_SERVER_CONFIG=DO_NOT_PACKAGE')
        (self.root/'backups').mkdir()
        (self.root/'backups/private.lua').write_text('synthetic excluded data')
        a = builder.assemble(self.root, Path('dist/release-candidates/a'))
        b = builder.assemble(self.root, Path('dist/release-candidates/b'))
        self.assertEqual(sorted(p.name for p in a.iterdir()), sorted(
            [*builder.PACKAGES, 'SHA256SUMS.txt', 'RELEASE-NOTES.md']))
        for name,mapping in builder.PACKAGES.items():
            self.assertEqual((a/name).read_bytes(), (b/name).read_bytes())
            with zipfile.ZipFile(a/name) as z:
                self.assertIsNone(z.testzip())
                self.assertEqual(sorted(z.namelist()), sorted(mapping))
                for member,source in mapping.items():
                    self.assertEqual(z.read(member),(self.root/source).read_bytes())
            digest=hashlib.sha256((a/name).read_bytes()).hexdigest()
            self.assertIn(digest+'  '+name, (a/'SHA256SUMS.txt').read_text().splitlines())
        self.assertEqual((a/'SHA256SUMS.txt').read_bytes(), (b/'SHA256SUMS.txt').read_bytes())

    def test_missing_gate_prevents_either_zip_and_creates_nothing(self):
        self.state['gates']['browser_auth']['status']='blocked'
        self.save()
        with self.assertRaisesRegex(ValueError, 'browser_auth'):
            builder.assemble(self.root, Path('dist/release-candidates/blocked'))
        self.assertFalse((self.root/'dist').exists())

    def test_exact_project_owner_runtime_waiver_is_limited_to_addon_target(self):
        self.state['gates']['addon_target_evidence'] = {
            'status':'waived', 'evidence':'Owner accepted only addon runtime uncertainty'}
        self.state['accepted_risks'] = {
            'addon_target_evidence': dict(builder.RUNTIME_WAIVER)}
        self.save()
        self.assertEqual(builder.inspect(self.root)[0], [])
        self.state['gates']['browser_auth'] = {
            'status':'waived', 'evidence':'Not accepted'}
        self.state['accepted_risks']['browser_auth'] = dict(builder.RUNTIME_WAIVER)
        self.save()
        blockers,_=builder.inspect(self.root)
        self.assertTrue(any('Only the documented' in item for item in blockers))
        self.assertTrue(any('browser_auth' in item for item in blockers))

    def test_runtime_waiver_requires_exact_scope_and_evidence(self):
        self.state['gates']['addon_target_evidence'] = {
            'status':'waived', 'evidence':'Owner accepted only addon runtime uncertainty'}
        self.state['accepted_risks'] = {
            'addon_target_evidence': {**builder.RUNTIME_WAIVER, 'scope':'all release checks'}}
        self.save()
        blockers,_=builder.inspect(self.root)
        self.assertTrue(any('addon_target_evidence' in item for item in blockers))

    def test_stale_source_hash_blocks_assembly(self):
        (self.root/'addon/GuildLevelTracker/Tracker.lua').write_text('changed source')
        with self.assertRaisesRegex(ValueError,'SHA-256'):
            builder.assemble(self.root, Path('dist/release-candidates/stale'))

    def test_missing_exe_and_missing_interface_are_blockers(self):
        (self.root/builder.EXE).unlink()
        p=self.root/'addon/GuildLevelTracker/GuildLevelTracker.toc'
        p.write_text(p.read_text().replace('## Interface: 99999\n',''))
        blockers,_=builder.inspect(self.root)
        self.assertTrue(any('executable is missing' in item for item in blockers))
        self.assertTrue(any('Interface is absent' in item for item in blockers))

    def test_refuses_overwrite(self):
        output=builder.assemble(self.root,Path('dist/release-candidates/original'))
        before={p.name:p.read_bytes() for p in output.iterdir()}
        with self.assertRaises(FileExistsError):
            builder.assemble(self.root,output)
        self.assertEqual(before,{p.name:p.read_bytes() for p in output.iterdir()})

    def test_refuses_output_outside_dedicated_tree(self):
        for path in (Path('dist/v0.1.0-beta'),Path('dist/release-candidates/../elsewhere')):
            with self.subTest(path=path), self.assertRaises(ValueError):
                builder.assemble(self.root,path)

    def test_symlink_input_refused_even_with_matching_bytes(self):
        source=self.root/builder.EXE
        destination=self.root/'synthetic-exe'
        source.rename(destination)
        try:
            source.symlink_to(destination)
        except OSError:
            self.skipTest('Symlink creation unavailable')
        blockers,_=builder.inspect(self.root)
        self.assertTrue(any('Symlink' in item for item in blockers))

    def test_credential_pattern_and_unfinished_docs_block(self):
        for name,data in ((builder.EXE,b'MZ-----BEGIN '+b'PRIVATE KEY-----'),
                          (builder.RELEASE+'INSTALL-WINDOWS.md',b'HOLD: not ready')):
            p=self.root/name
            old=p.read_bytes()
            p.write_bytes(data)
            self.state['reviewed_input_sha256'][name]=hashlib.sha256(data).hexdigest()
            self.save()
            self.assertTrue(builder.inspect(self.root)[0])
            p.write_bytes(old)
            self.state['reviewed_input_sha256'][name]=hashlib.sha256(old).hexdigest()
