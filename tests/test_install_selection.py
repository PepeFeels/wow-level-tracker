"""Path selection tests use fake installations and synthetic empty Lua files."""
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "windows"))
from install_selection import (  # noqa: E402
    DEFAULT_WOW_ROOT,
    SelectionError,
    expected_savedvariables_example,
    resolve_from_environment,
    resolve_lua_path,
)


class TestSavedVariablesPaths(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name) / "_forever_"
        self.first = self._make("account-one")

    def _make(self, account):
        folder = self.root / "WTF" / "Account" / account / "SavedVariables"
        folder.mkdir(parents=True, exist_ok=True)
        path = folder / "GuildLevelTracker.lua"
        path.write_text("-- synthetic placeholder only\n", encoding="utf-8")
        return path

    def test_default_root_is_permanently_forever_install(self):
        self.assertEqual(
            DEFAULT_WOW_ROOT,
            Path(r"C:\Program Files (x86)\World of Warcraft\_forever_"),
        )

    def test_searches_account_savedvariables_under_forever_root(self):
        self.assertEqual(resolve_lua_path(wow_root=self.root), self.first)

    def test_custom_installation_root_is_supported(self):
        self.assertEqual(resolve_lua_path(wow_root=self.root), self.first)

    def test_multiple_accounts_are_rejected_with_explicit_selection_advice(self):
        self._make("account-two")
        with self.assertRaisesRegex(SelectionError, "Found 2") as caught:
            resolve_lua_path(wow_root=self.root)
        self.assertIn("WOW_LEVEL_TRACKER_LUA_PATH", str(caught.exception))

    def test_missing_file_reports_expected_path_and_manual_options(self):
        missing_root = Path(self.temp.name) / "empty-forever"
        with self.assertRaises(SelectionError) as caught:
            resolve_lua_path(wow_root=missing_root)
        message = str(caught.exception)
        self.assertIn("WTF", message)
        self.assertIn("<account name>", message)
        self.assertIn(str(expected_savedvariables_example(missing_root)), message)
        self.assertIn("WOW_LEVEL_TRACKER_WOW_ROOT", message)
        self.assertIn("WOW_LEVEL_TRACKER_LUA_PATH", message)

    def test_explicit_file_wins_and_other_installation_roots_work(self):
        manual = Path(self.temp.name) / "separate-install" / "GuildLevelTracker.lua"
        manual.parent.mkdir()
        manual.write_text("-- exact synthetic file\n", encoding="utf-8")
        self.assertEqual(
            resolve_lua_path(wow_root=Path("unused"), explicit_path=manual), manual
        )

    def test_missing_explicit_file_is_an_actionable_error(self):
        missing = Path(self.temp.name) / "missing.lua"
        with self.assertRaisesRegex(SelectionError, "Explicit SavedVariables file not found"):
            resolve_lua_path(wow_root=self.root, explicit_path=missing)

    def test_environment_supports_custom_root_and_exact_file(self):
        with patch.dict(os.environ, {
            "WOW_LEVEL_TRACKER_WOW_ROOT": str(self.root),
            "WOW_LEVEL_TRACKER_LUA_PATH": "",
        }, clear=False):
            self.assertEqual(resolve_from_environment(), self.first)

        manual = Path(self.temp.name) / "manual.lua"
        manual.write_text("-- exact synthetic file\n", encoding="utf-8")
        with patch.dict(os.environ, {
            "WOW_LEVEL_TRACKER_WOW_ROOT": str(Path(self.temp.name) / "wrong-root"),
            "WOW_LEVEL_TRACKER_LUA_PATH": str(manual),
        }, clear=False):
            self.assertEqual(resolve_from_environment(), manual)


if __name__ == "__main__":
    unittest.main()
