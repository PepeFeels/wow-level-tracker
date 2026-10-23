"""Unit tests for the DPAPI vault boundary (platform-independent safety checks)."""
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "windows"))
from credential_vault import load_vault, save_vault


class CredentialVaultTests(unittest.TestCase):
    def test_missing_vault(self):
        with tempfile.TemporaryDirectory() as directory:
            self.assertEqual(load_vault(Path(directory) / "missing.dpapi"), {})

    def test_rejects_plaintext(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "tokens.dpapi"
            path.write_text('{"character":"secret"}', encoding="utf-8")
            with self.assertRaises(ValueError):
                load_vault(path)

    def test_rejects_non_string_credentials(self):
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaises(ValueError):
                save_vault(Path(directory) / "tokens.dpapi", {"character": 123})

    @unittest.skipUnless(sys.platform == "win32", "DPAPI requires Windows")
    def test_windows_roundtrip(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "tokens.dpapi"
            tokens = {"Character1|Realm1": "synthetic-test-token"}
            save_vault(path, tokens)
            self.assertNotIn("synthetic-test-token", path.read_text())
            self.assertEqual(load_vault(path), tokens)


if __name__ == "__main__":
    unittest.main()
