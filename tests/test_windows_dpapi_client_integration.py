"""Windows-only real DPAPI integration tests with synthetic credentials."""
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "windows"))
import level_client_candidate as client

LUA = '''
GuildLevelTrackerDB = {
 ["characters"] = {
  ["one"] = { ["name"] = "Character1", ["realm"] = "TestRealm",
              ["class"] = "DRUID", ["level"] = 25 }
 },
 ["claims"] = {
  ["TestRealm-Character1"] = { ["code"] = "SYNTHETIC_CODE" }
 }
}
'''
TOKEN = "SYNTHETIC_SECRET_TOKEN_FOR_DPAPI_TEST_ONLY"


@unittest.skipUnless(os.name == "nt", "Real DPAPI integration requires Windows")
class WindowsDPAPIClientIntegration(unittest.TestCase):
    def test_claim_persists_encrypted_token_and_reloads_for_next_update(self):
        requests = []

        def sender(endpoint, route, token, payload):
            requests.append((route, token))
            if route == "/claim":
                return 200, {"status": "claimed", "client_token": TOKEN}
            return 200, {"status": "saved"}

        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "client_tokens.dpapi"
            tokens = client.load_tokens(path)
            first = client.process(LUA, tokens=tokens, endpoint="http://127.0.0.1:1",
                                   token_path=path, sender=sender)
            self.assertEqual(first["claimed"], 1)
            self.assertEqual(first["sent"], 1)
            self.assertTrue(path.exists())
            self.assertNotIn(TOKEN.encode("ascii"), path.read_bytes())
            self.assertNotIn(b"Character1|TestRealm", path.read_bytes())
            self.assertEqual(client.load_tokens(path)["Character1|TestRealm"], TOKEN)

            second = client.process(LUA, tokens=client.load_tokens(path),
                                    endpoint="http://127.0.0.1:1",
                                    token_path=path, sender=sender)
            self.assertEqual(second["claimed"], 0)
            self.assertEqual(second["sent"], 1)
            self.assertEqual([route for route, _ in requests],
                             ["/claim", "/character", "/character"])

    def test_save_failure_does_not_update_character_or_mutate_token_map(self):
        requests = []

        def sender(endpoint, route, token, payload):
            requests.append((route, token))
            if route == "/claim":
                return 200, {"status": "claimed", "client_token": TOKEN}
            return 200, {"status": "saved"}

        with tempfile.TemporaryDirectory() as folder:
            tokens = {}
            with patch.object(client, "save_vault", side_effect=OSError("synthetic failure")):
                with self.assertRaises(SystemExit):
                    client.process(LUA, tokens=tokens, endpoint="http://127.0.0.1:1",
                                   token_path=Path(folder) / "client_tokens.dpapi",
                                   sender=sender)
            self.assertEqual(tokens, {})
            self.assertEqual(requests, [("/claim", None)])

    def test_legacy_plaintext_file_refused(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "client_tokens.dpapi"
            (Path(folder) / "client_tokens.json").write_text(
                '{"Character1|TestRealm":"SYNTHETIC"}', encoding="utf-8")
            with self.assertRaises(SystemExit):
                client.load_tokens(path)
