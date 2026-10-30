"""Source-only transfer reproduces all bytes and omits private/runtime material."""
import hashlib
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
import zipfile
ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('local_package_verification',ROOT/'tools/package_local_candidates.py')
packager = importlib.util.module_from_spec(spec)
spec.loader.exec_module(packager)


class VerificationPackageTests(unittest.TestCase):
    def source_files(self):
        # Include all maintained source fixtures and no local runtime/build state.
        return [p.relative_to(ROOT).as_posix() for folder in ('windows','receiver','tests','tools','addon','panel','docs','releases','installer','.github')
                for p in (ROOT/folder).rglob('*') if p.is_file() and '__pycache__' not in p.parts
                and not p.name.endswith('.before-autosync-fix')] + ['AGENTS.md','README.md','CHANGELOG.md','requirements-panel.txt','.gitignore','.gitattributes']

    def test_source_archive_reproducible_and_manifest_matches_every_member(self):
        with tempfile.TemporaryDirectory() as directory:
            outputs = [packager.package_source_verification(Path(directory)/name,files=self.source_files()) for name in ('first','second')]
            manifests = [json.loads((output/'MANIFEST.json').read_text()) for output in outputs]
            self.assertEqual(manifests[0]['archive_sha256'],manifests[1]['archive_sha256'])
            archive=outputs[0]/manifests[0]['archive']
            with zipfile.ZipFile(archive) as z:
                self.assertEqual(set(z.namelist()),set(manifests[0]['files']))
                for name,entry in manifests[0]['files'].items():
                    self.assertEqual(hashlib.sha256(z.read(name)).hexdigest(),entry['sha256'])
                    self.assertFalse(name.endswith(('.exe','.dpapi','.db','.env','.before-autosync-fix')))
                self.assertIn('AGENTS.md',z.namelist())
                self.assertIn('.gitattributes',z.namelist())
                self.assertIn('tools/verify_windows_candidate.ps1',z.namelist())
                self.assertNotIn('deploy/pilot/install-isolated-oauth-pilot.sh',z.namelist())

    def test_private_and_binary_paths_are_omitted_before_read(self):
        with tempfile.TemporaryDirectory() as directory:
            output=packager.package_source_verification(Path(directory)/'safe',files=self.source_files()+[
                '.aws/credentials','windows/profile/oauth_characters.dpapi','windows/gui_preferences.json',
                '.env','build/old.exe','tests/test_gui_client.py.before-autosync-fix'])
            manifest=json.loads((output/'MANIFEST.json').read_text())
            for name in ('.aws/credentials','windows/profile/oauth_characters.dpapi','windows/gui_preferences.json','.env','build/old.exe'):
                self.assertIn(name,manifest['excluded_files'])

    def test_missing_inputs_or_existing_output_are_not_overwritten(self):
        with tempfile.TemporaryDirectory() as directory:
            output=Path(directory)/'existing'
            output.mkdir()
            sentinel=output/'preserve.txt'
            sentinel.write_text('synthetic')
            with self.assertRaises(ValueError):
                packager.package_source_verification(output,files=self.source_files())
            self.assertEqual(sentinel.read_text(),'synthetic')
            with self.assertRaisesRegex(ValueError,'Missing verification'):
                packager.package_source_verification(Path(directory)/'missing',files=['README.md'])

    def test_token_shaped_literal_is_rejected_without_creating_archive(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)/'source'
            (root/'windows').mkdir(parents=True)
            (root/'windows/leak.py').write_text('value=' + repr('z'*43))
            output = Path(directory)/'export'
            with self.assertRaisesRegex(ValueError, 'token-shaped'):
                packager.package_source_verification(output,root=root,files=['windows/leak.py'])
            self.assertFalse(output.exists())
