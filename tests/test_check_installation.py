"""Test the read-only preview without referencing real game data."""
import contextlib
import io
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "windows"))
import check_installation  # noqa: E402


class PreviewTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name) / "_forever_"

    def _make(self, account="synthetic"):
        saved = self.root / "WTF" / "Account" / account / "SavedVariables"
        saved.mkdir(parents=True, exist_ok=True)
        lua = saved / "GuildLevelTracker.lua"
        lua.write_text("SECRET_TEST_SENTINEL", encoding="utf-8")
        return lua

    def test_preview_uses_forever_root_and_prints_no_file_contents(self):
        lua = self._make()
        output = io.StringIO()
        with patch.object(sys, "argv", [
            "check_installation.py", "--wow-root", str(self.root),
        ]), contextlib.redirect_stdout(output):
            self.assertEqual(check_installation.main(), 0)
        self.assertIn(str(lua), output.getvalue())
        self.assertNotIn("SECRET_TEST_SENTINEL", output.getvalue())
        self.assertIn("No HTTP requests", output.getvalue())

    def test_preview_reports_expected_path_when_missing(self):
        output = io.StringIO()
        with patch.object(sys, "argv", [
            "check_installation.py", "--wow-root", str(self.root),
        ]), contextlib.redirect_stdout(output):
            self.assertEqual(check_installation.main(), 1)
        self.assertIn("Selection stopped:", output.getvalue())
        self.assertIn("<account name>", output.getvalue())
        self.assertIn("GuildLevelTracker.lua", output.getvalue())

    def test_preview_accepts_an_exact_file_from_another_install(self):
        manual = Path(self.temp.name) / "other-install" / "GuildLevelTracker.lua"
        manual.parent.mkdir()
        manual.write_text("SECRET_TEST_SENTINEL", encoding="utf-8")
        output = io.StringIO()
        with patch.object(sys, "argv", [
            "check_installation.py", "--wow-root", str(self.root),
            "--lua-path", str(manual),
        ]), contextlib.redirect_stdout(output):
            self.assertEqual(check_installation.main(), 0)
        self.assertIn(str(manual), output.getvalue())
        self.assertNotIn("SECRET_TEST_SENTINEL", output.getvalue())


if __name__ == "__main__":
    unittest.main()
