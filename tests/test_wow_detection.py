"""Synthetic installations on any filesystem; no real game or credentials."""
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import MagicMock, patch
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'windows'))
from wow_detection import discover_installations, validate_installation, preselected, default_roots, registry_locations
from gui_preferences import GuiPreferences


class DetectionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve()

    def game(self, path, executable='Wow.exe', shared=False):
        path = self.root / path
        path.mkdir(parents=True)
        (path / executable).write_bytes(b'MZsynthetic')
        ((path.parent if shared else path) / 'Data').mkdir(exist_ok=True)
        return path

    def test_one_installation_selected_without_name_assumption(self):
        game = self.game('Custom Games/Unusual-client')
        items = discover_installations([game.parent], registry_paths=[])
        self.assertEqual([item.root for item in items], [game])
        self.assertEqual(preselected(items).root, game)
        self.assertEqual(items[0].addons, game / 'Interface/AddOns')
        self.assertFalse(items[0].addons.exists())  # Discovery never creates game files.

    def test_variants_shared_data_multiple_installations_no_guess(self):
        first = self.game('Battle.net/My WoW/variant-one', shared=True)
        second = self.game('Battle.net/My WoW/variant-two', 'WowClassic.exe', shared=True)
        items = discover_installations([first.parent], registry_paths=[first])
        self.assertEqual(len(items), 2)
        self.assertIsNone(preselected(items))
        self.assertEqual(preselected(items, str(second)).root, second)

    def test_remembered_alias_is_canonicalized_before_comparing_verified_candidates(self):
        first = self.game('first')
        self.game('second')
        intermediate = self.root / 'intermediate'
        intermediate.mkdir()
        alias = intermediate / '..' / first.name
        items = discover_installations([self.root], registry_paths=[])
        self.assertEqual(len(items), 2)
        self.assertIsNone(preselected(items))
        self.assertEqual(preselected(items, str(alias)).root, first)

    def test_stale_or_false_candidates_are_not_selected(self):
        empty = self.root / 'Fake WoW'
        empty.mkdir()
        (empty / 'Wow.exe').write_bytes(b'not PE')
        (empty / 'Data').mkdir()
        self.assertEqual(discover_installations([empty], remembered=self.root/'missing', registry_paths=[]), [])
        self.assertIsNone(preselected([]))
        with self.assertRaises(ValueError):
            validate_installation(empty)
        (empty / 'Wow.exe').write_bytes(b'MZ')
        (empty / 'Data').rmdir()
        with self.assertRaises(ValueError):
            validate_installation(empty)

    def test_remembered_and_manual_path_persistence_preserve_preferences(self):
        game = self.game('other drive/Client')
        preferences = GuiPreferences(self.root / 'profile')
        preferences.set_automatic(True)
        preferences.select_installation(game)
        self.assertEqual(GuiPreferences(self.root/'profile').wow_root(), str(game))
        self.assertTrue(preferences.automatic())
        items = discover_installations([], remembered=preferences.wow_root(), registry_paths=[])
        self.assertEqual(preselected(items, preferences.wow_root()).root, game)
        before = preferences.path.read_bytes()
        with self.assertRaises(ValueError):
            preferences.select_installation(self.root/'missing')
        self.assertEqual(before, preferences.path.read_bytes())

    def test_alternative_drive_and_program_files_hints(self):
        drive = self.root/'E'
        game = self.game('E/Games/World of Warcraft/client', shared=True)
        hints = default_roots({'ProgramFiles': str(self.root/'Programs')}, [drive])
        items = discover_installations(hints, registry_paths=[])
        self.assertEqual(items[0].root, game)

    def test_linked_directory_rejected_without_host_symlink_privileges(self):
        linked = self.game('linked')
        with patch.object(Path, 'is_symlink', lambda path: path == linked):
            with self.assertRaises(ValueError):
                validate_installation(linked)
            self.assertEqual(discover_installations([linked], registry_paths=[]), [])

    def test_registry_hints_are_read_only_filtered_and_deduplicated(self):
        registry = MagicMock()
        registry.QueryInfoKey.return_value = (1, 0, 0)
        registry.EnumKey.return_value = 'synthetic-game'
        game = self.game('Registry WoW')
        registry.QueryValueEx.side_effect = lambda key, name: ('World of Warcraft' if name == 'DisplayName' else str(game), 1)
        paths = registry_locations(registry)
        self.assertTrue(paths)
        self.assertEqual(len(discover_installations([], registry_paths=paths)), 1)
        registry.CreateKey.assert_not_called()
        registry.SetValueEx.assert_not_called()
