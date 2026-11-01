"""SavedVariables selection is explicit, durable and independent of credentials."""
import json
import sys
import tempfile
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'windows'))
from gui_preferences import GuiPreferences


class PreferencesTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.settings = GuiPreferences(self.root / 'user')

    def file(self, directory):
        path = self.root / directory / 'GuildLevelTracker.lua'
        path.parent.mkdir()
        path.write_text('GuildLevelTrackerDB = {}')
        return path

    def test_first_start_is_empty_and_writes_nothing(self):
        self.assertEqual(self.settings.saved_file(), '')
        self.assertFalse(self.settings.path.exists())

    def test_selection_and_restart(self):
        path = self.file('account')
        self.settings.select_file(path)
        self.assertEqual(GuiPreferences(self.settings.path.parent).saved_file(), str(path))
        self.assertEqual(json.loads(self.settings.path.read_text()), {'saved_file': str(path)})

    def test_missing_file_is_retained_without_fallback_and_can_be_replaced(self):
        old = self.file('old')
        self.settings.select_file(old)
        old.unlink()
        self.assertEqual(self.settings.saved_file(), str(old))
        new = self.file('new')
        self.settings.select_file(new)
        self.assertEqual(self.settings.saved_file(), str(new))

    def test_change_file_and_user_isolation(self):
        self.settings.select_file(self.file('first'))
        second = self.file('second')
        self.settings.select_file(second)
        self.assertEqual(self.settings.saved_file(), str(second))
        self.assertEqual(GuiPreferences(self.root / 'other-user').saved_file(), '')

    def test_invalid_selection_preserves_previous(self):
        path = self.file('valid')
        self.settings.select_file(path)
        with self.assertRaises(ValueError):
            self.settings.select_file(self.root / 'missing.lua')
        self.assertEqual(self.settings.saved_file(), str(path))

    def test_automatic_sync_survives_restart_and_file_changes(self):
        self.assertFalse(self.settings.automatic())
        self.settings.set_automatic(True)
        self.settings.select_file(self.file('auto'))
        self.assertTrue(GuiPreferences(self.settings.path.parent).automatic())
        self.settings.set_automatic(False)
        self.assertFalse(self.settings.automatic())
        self.assertTrue(self.settings.saved_file())

    def test_new_profile_default_is_in_memory_until_an_explicit_preference_write(self):
        profile = self.root / 'new-profile'
        settings = GuiPreferences(profile, default_auto_sync=True)
        self.assertTrue(settings.automatic())
        self.assertFalse(profile.exists())

        selected = self.file('new-account')
        settings.select_file(selected)
        self.assertTrue(json.loads(settings.path.read_text())['auto_sync'])
        restarted = GuiPreferences(profile)
        self.assertTrue(restarted.automatic())
        restarted.set_automatic(False)
        self.assertFalse(GuiPreferences(profile).automatic())

    def test_existing_preferences_without_auto_sync_keep_the_legacy_off_default(self):
        profile = self.root / 'existing-profile'
        profile.mkdir()
        settings = GuiPreferences(profile)
        settings.path.write_text('{"saved_file":""}', encoding='utf-8')
        self.assertFalse(settings.automatic())
        self.assertEqual(json.loads(settings.path.read_text()), {'saved_file': ''})

    def test_legacy_preferences_are_read_only_until_new_profile_is_explicitly_created(self):
        legacy = self.root / 'WoWLevelTracker' / 'gui_preferences.json'
        legacy.parent.mkdir()
        legacy.write_text('{"auto_sync":false,"saved_file":"C:/Synthetic/GuildLevelTracker.lua","wow_root":"C:/Synthetic/WoW"}', encoding='utf-8')
        target = self.root / 'WoWForeverLevelTracker'
        settings = GuiPreferences(target, default_auto_sync=False, legacy_preferences=legacy)
        before = legacy.read_bytes()
        self.assertFalse(settings.automatic())
        self.assertEqual(settings.saved_file(), 'C:/Synthetic/GuildLevelTracker.lua')
        self.assertFalse(target.exists())
        self.assertEqual(legacy.read_bytes(), before)
        settings.initialize_new_profile_defaults()
        self.assertFalse(settings.automatic())
        self.assertEqual(settings.saved_file(), 'C:/Synthetic/GuildLevelTracker.lua')
        self.assertEqual(legacy.read_bytes(), before)

    def test_legacy_missing_autosync_key_keeps_off_and_explicit_on_is_preserved(self):
        legacy = self.root / 'legacy.json'
        legacy.write_text('{"saved_file":""}', encoding='utf-8')
        target = self.root / 'new-profile'
        settings = GuiPreferences(target, default_auto_sync=False, legacy_preferences=legacy)
        self.assertFalse(settings.automatic())
        settings.initialize_new_profile_defaults()
        self.assertFalse(GuiPreferences(target).automatic())
        other = self.root / 'legacy-on.json'
        other.write_text('{"auto_sync":true}', encoding='utf-8')
        imported = GuiPreferences(self.root / 'from-on', legacy_preferences=other)
        self.assertTrue(imported.automatic())
