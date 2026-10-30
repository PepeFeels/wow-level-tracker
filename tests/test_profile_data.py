"""Exact local cleanup uses a temporary LOCALAPPDATA and synthetic credentials."""
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'windows'))
import profile_data as p


class ProfileDataTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.env = patch.dict(os.environ, {'LOCALAPPDATA': self.temp.name})
        self.env.start()
        self.addCleanup(self.env.stop)
        self.store = Mock()

    def test_cleanup_is_separate_confirmed_and_preserves_unknown_files(self):
        root = p.ensure_owned()
        (root / 'gui_preferences.json').write_text('{}')
        unknown = root / 'GuildLevelTracker.lua'
        unknown.write_bytes(b'synthetic game data remains')
        foreign = Path(self.temp.name) / 'Unrelated/settings.txt'
        foreign.parent.mkdir()
        foreign.write_bytes(b'unrelated')
        with self.assertRaises(ValueError):
            p.cleanup(store=self.store)
        self.store.native.assert_not_called()
        p.cleanup(confirmed=True, store=self.store)
        self.assertFalse((root / 'gui_preferences.json').exists())
        self.assertEqual(unknown.read_bytes(), b'synthetic game data remains')
        self.assertEqual(foreign.read_bytes(), b'unrelated')
        self.assertTrue((root / p.MARKER).is_file())
        self.assertEqual(self.store.native().delete.call_count, 3)

    def test_missing_or_foreign_owner_and_wrong_destination_never_delete(self):
        root = p.profile_root()
        root.mkdir()
        (root / 'gui_preferences.json').write_bytes(b'unknown')
        with self.assertRaises(ValueError): p.ensure_owned()
        with self.assertRaises(ValueError): p.cleanup(confirmed=True, store=self.store)
        (root / p.MARKER).write_bytes(b'foreign')
        with self.assertRaises(ValueError): p.cleanup(confirmed=True, store=self.store)
        with self.assertRaises(ValueError): p.cleanup(confirmed=True, root=Path(self.temp.name), store=self.store)
        self.store.native.assert_not_called()
        self.assertEqual((root / 'gui_preferences.json').read_bytes(), b'unknown')

    def test_owned_receiver_and_diagnostics_cleanup_and_empty_directories(self):
        root = p.ensure_owned()
        for group, names in (('receivers', ('oauth_session.dpapi', 'oauth_characters.dpapi')),
                             ('diagnostics', ('sync-events.json', 'sync-status.json'))):
            folder = root / group / ('a' * 64)
            folder.mkdir(parents=True)
            for name in names:
                (folder / name).write_bytes(b'synthetic')
        p.cleanup(confirmed=True, store=self.store)
        self.assertFalse(root.exists())
        self.assertEqual(self.store.native().delete.call_count, 5)

    def test_trust_pin_matches_exact_bundled_source(self):
        import addon_manager as a
        from bundled_addon import MANIFEST, PIN
        manifest = a.trusted_manifest(MANIFEST, PIN)
        for name, expected in manifest['files'].items():
            source = Path(__file__).resolve().parents[1] / 'addon/GuildLevelTracker' / name
            self.assertEqual(a.digest(source.read_bytes()), expected)
