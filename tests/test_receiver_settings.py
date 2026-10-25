"""Synthetic receiver profile and transactional selection tests."""
import sys
import tempfile
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'windows'))
from receiver_settings import ReceiverSettings, DEFAULT_RECEIVER
from browser_client import WorkflowError


class ReceiverTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.data = {}
        self.settings = ReceiverSettings(self.tmp.name,
            load=lambda p: dict(self.data.get(p, {})),
            save=lambda p, d: self.data.__setitem__(p, dict(d)))

    def test_default_and_restart_and_isolation(self):
        self.assertEqual(self.settings.current(), DEFAULT_RECEIVER)
        a = self.settings.select(DEFAULT_RECEIVER)
        a.persist(a.characters_path, {'A|Realm': 'synthetic'})
        a.persist(a.session_path, {'token': 'synthetic-session'})
        b = self.settings.select('https://other.invalid')
        self.assertEqual(b.vault(b.characters_path), {})
        self.assertEqual(b.vault(b.session_path), {})
        self.assertEqual(self.settings.current(), b.base)
        self.assertEqual(self.settings.select(a.base).vault(a.characters_path)['A|Realm'], 'synthetic')

    def test_failed_save_keeps_setting_and_vaults(self):
        self.settings.select(DEFAULT_RECEIVER)
        before = dict(self.data)
        def fail(*args):
            raise OSError('synthetic write failure')
        self.settings.save = fail
        with self.assertRaises(OSError):
            self.settings.select('https://other.invalid')
        self.assertEqual(self.data, before)
        self.assertEqual(self.settings.current(), DEFAULT_RECEIVER)

    def test_legacy_binding_preserved_without_copy(self):
        root = Path(self.tmp.name)
        self.data[root / 'oauth_characters.dpapi'] = {'_endpoint': DEFAULT_RECEIVER, 'A|R': 'synthetic'}
        self.assertEqual(self.settings.profile(DEFAULT_RECEIVER), root)
        self.assertNotEqual(self.settings.profile('https://other.invalid'), root)
        self.data[root / 'oauth_session.dpapi'] = {'_endpoint': 'https://other.invalid'}
        with self.assertRaises(WorkflowError):
            self.settings.select(DEFAULT_RECEIVER)

    def test_invalid_and_mismatched_target_rejected_before_save(self):
        for origin in ('http://example.com', 'https://example.com/path', 'https://a@b'):
            with self.assertRaises(WorkflowError):
                self.settings.select(origin)
        target = self.settings.client(DEFAULT_RECEIVER)
        self.data[target.characters_path] = {'_endpoint': 'https://wrong.invalid'}
        with self.assertRaises(WorkflowError):
            self.settings.select(DEFAULT_RECEIVER)
        self.assertNotIn(self.settings.path, self.data)

    def test_startup_select_persists_missing_settings_without_credentials(self):
        client = self.settings.select(self.settings.current())
        self.assertEqual(self.data, {self.settings.path: {'receiver': DEFAULT_RECEIVER}})
        self.assertEqual(self.settings.select(self.settings.current()).folder, client.folder)

    def test_explicit_legacy_folder_is_pinned_on_restart_without_copy(self):
        legacy = (Path(self.tmp.name) / 'old-build-2-profile').resolve()
        credentials = legacy / 'oauth_characters.dpapi'
        self.data[credentials] = {'_endpoint': DEFAULT_RECEIVER, '_user': 'user', 'Druid|Test-Realm': 'synthetic'}
        before = dict(self.data[credentials])
        client = self.settings.select(DEFAULT_RECEIVER, profile=legacy)
        restarted = ReceiverSettings(self.tmp.name, load=self.settings.load, save=self.settings.save)
        self.assertEqual(restarted.select(restarted.current()).folder.resolve(), legacy.resolve())
        self.assertIn('Druid|Test-Realm', client.vault(client.characters_path))
        self.assertEqual(self.data[credentials], before)
        self.assertEqual(len(self.data), 2)
        other = self.settings.select('https://other.invalid')
        self.assertEqual(other.vault(other.characters_path), {})
        self.assertEqual(self.settings.select(DEFAULT_RECEIVER).folder.resolve(), legacy.resolve())

    def test_legacy_wrong_receiver_empty_or_account_conflict_cannot_change_selection(self):
        self.settings.select(DEFAULT_RECEIVER)
        before = dict(self.data)
        legacy = (Path(self.tmp.name) / 'legacy').resolve()
        with self.assertRaises(WorkflowError):
            self.settings.select(DEFAULT_RECEIVER, profile=legacy)
        self.assertEqual(self.data, before)
        self.data[legacy / 'oauth_characters.dpapi'] = {'_endpoint': 'https://wrong.invalid'}
        with self.assertRaises(WorkflowError):
            self.settings.select(DEFAULT_RECEIVER, profile=legacy)
        self.assertEqual(self.data[self.settings.path], before[self.settings.path])
        self.data[legacy / 'oauth_characters.dpapi'] = {'_endpoint': DEFAULT_RECEIVER, '_user': 'A'}
        self.data[legacy / 'oauth_session.dpapi'] = {'_endpoint': DEFAULT_RECEIVER, '_user': 'B'}
        with self.assertRaises(WorkflowError):
            self.settings.select(DEFAULT_RECEIVER, profile=legacy)
        self.assertEqual(self.data[self.settings.path], before[self.settings.path])

    def test_deleted_pinned_profile_does_not_silently_create_new_credentials(self):
        legacy = (Path(self.tmp.name) / 'legacy').resolve()
        self.data[legacy / 'oauth_characters.dpapi'] = {'_endpoint': DEFAULT_RECEIVER, 'Druid|Test-Realm': 'synthetic'}
        self.settings.select(DEFAULT_RECEIVER, profile=legacy)
        del self.data[legacy / 'oauth_characters.dpapi']
        before = dict(self.data)
        with self.assertRaises(WorkflowError):
            self.settings.select(self.settings.current())
        self.assertEqual(self.data, before)

    @unittest.skipUnless(sys.platform == 'win32', 'Native Windows DPAPI required')
    def test_native_dpapi_profile_restart_and_receiver_switch(self):
        from credential_vault import save_vault, load_vault
        legacy = (Path(self.tmp.name) / 'native-legacy').resolve()
        path = legacy / 'oauth_characters.dpapi'
        save_vault(path, {'_endpoint': DEFAULT_RECEIVER, 'Druid|Test-Realm': 'synthetic-only'})
        original = path.read_bytes()
        settings = ReceiverSettings(self.tmp.name)
        settings.select(DEFAULT_RECEIVER, profile=legacy)
        settings.select('https://other.invalid')
        settings.select(DEFAULT_RECEIVER)
        restarted = ReceiverSettings(self.tmp.name)
        client = restarted.select(restarted.current())
        self.assertEqual(client.folder.resolve(), legacy.resolve())
        self.assertIn('Druid|Test-Realm', load_vault(client.characters_path))
        self.assertEqual(path.read_bytes(), original)
