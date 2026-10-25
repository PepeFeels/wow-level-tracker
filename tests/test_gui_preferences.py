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
