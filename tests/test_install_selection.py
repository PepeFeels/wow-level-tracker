"""All tests use fake installations and synthetic empty Lua files."""
import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "windows"))
from install_selection import SelectionError, resolve_lua_path, select_mode


class TestModeSelection(unittest.TestCase):
    def test_beta_last_day(self):
        self.assertEqual(select_mode(date(2026, 11, 2)), "beta")

    def test_transition_day_blocked(self):
        with self.assertRaises(SelectionError):
            select_mode(date(2026, 11, 3))

    def test_forever_first_day(self):
        self.assertEqual(select_mode(date(2026, 11, 4)), "forever")

    def test_manual_override(self):
        self.assertEqual(select_mode(date(2026, 11, 3), "beta"), "beta")
        self.assertEqual(select_mode(date(2026, 10, 22), "forever"), "forever")

    def test_invalid_override(self):
        with self.assertRaises(SelectionError):
            select_mode(date(2026, 11, 2), "latest")


class TestSavedVariablesPaths(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.beta = self._make("_classic_beta_", "137951462#1")
        self.forever = self._make("_forever_", "137951462#2")

    def tearDown(self):
        self.temp.cleanup()

    def _make(self, install, account):
        folder = self.root / install / "WTF" / "Account" / account / "SavedVariables"
        folder.mkdir(parents=True, exist_ok=True)
        path = folder / "GuildLevelTracker.lua"
        path.write_text("-- synthetic placeholder only\n", encoding="utf-8")
        return path

    def test_beta_and_forever_account_folders(self):
        self.assertEqual(
            resolve_lua_path(wow_root=self.root, today=date(2026, 11, 2)),
            self.beta,
        )
        self.assertEqual(
            resolve_lua_path(wow_root=self.root, today=date(2026, 11, 4)),
            self.forever,
        )

    def test_transition_day_no_automatic_selection(self):
        with self.assertRaises(SelectionError):
            resolve_lua_path(wow_root=self.root, today=date(2026, 11, 3))

    def test_manual_forever_override(self):
        self.assertEqual(
            resolve_lua_path(
                wow_root=self.root, today=date(2026, 10, 22), mode="forever"
            ),
            self.forever,
        )

    def test_explicit_path_wins(self):
        self.assertEqual(
            resolve_lua_path(
                wow_root=self.root, today=date(2026, 11, 3),
                explicit_path=self.beta,
            ),
            self.beta,
        )

    def test_multiple_accounts_rejected(self):
        self._make("_classic_beta_", "another-account")
        with self.assertRaisesRegex(SelectionError, "Found 2"):
            resolve_lua_path(wow_root=self.root, today=date(2026, 11, 2))

    def test_missing_file_rejected(self):
        self.beta.unlink()
        with self.assertRaises(SelectionError):
            resolve_lua_path(wow_root=self.root, today=date(2026, 11, 2))


if __name__ == "__main__":
    unittest.main()
