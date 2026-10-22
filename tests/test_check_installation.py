"""Test the preview without referencing real game data."""
import contextlib
import io
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "windows"))
import check_installation


class PreviewTests(unittest.TestCase):
    def test_preview_selects_forever_and_prints_no_file_contents(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            saved = root / "_forever_" / "WTF" / "Account" / "synthetic" / "SavedVariables"
            saved.mkdir(parents=True)
            lua = saved / "GuildLevelTracker.lua"
            lua.write_text("SECRET_TEST_SENTINEL", encoding="utf-8")
            output = io.StringIO()
            with patch.object(sys, "argv", [
                "check_installation.py", "--date", "2026-11-04",
                "--wow-root", str(root)
            ]), contextlib.redirect_stdout(output):
                self.assertEqual(check_installation.main(), 0)
            self.assertIn(str(lua), output.getvalue())
            self.assertNotIn("SECRET_TEST_SENTINEL", output.getvalue())

    def test_transition_day_exits_without_file_selection(self):
        output = io.StringIO()
        with patch.object(sys, "argv", [
            "check_installation.py", "--date", "2026-11-03"
        ]), contextlib.redirect_stdout(output):
            self.assertEqual(check_installation.main(), 1)
        self.assertIn("Selection stopped:", output.getvalue())


if __name__ == "__main__":
    unittest.main()
