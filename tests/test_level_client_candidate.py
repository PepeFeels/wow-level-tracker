"""Candidate client tests; no real tokens, WoW data or network calls."""
import io
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "windows"))
import level_client_candidate as client


SYNTHETIC_LUA = """
GuildLevelTrackerDB = {
 ["characters"] = {
  ["Druid"] = { ["name"] = "Druid", ["realm"] = "Test-Realm",
    ["class"] = "DRUID", ["level"] = 19 },
  ["Hunter"] = { ["name"] = "Hunter", ["realm"] = "Test-Realm",
    ["class"] = "HUNTER", ["level"] = 8 },
 },
 ["claim"] = {
  ["Test-Realm-Druid"] = { ["code"] = "SYNTHETIC_CODE_ONLY", ["createdAt"] = "2026-10-22" },
 }
}
"""


class ClientTests(unittest.TestCase):
    def test_character_and_claim_parsing(self):
        characters = client.parse_characters(SYNTHETIC_LUA)
        self.assertEqual(len(characters), 2)
        self.assertEqual(client.parse_claims(SYNTHETIC_LUA), [
            {"code": "SYNTHETIC_CODE_ONLY", "name": "Druid", "realm": "Test-Realm"}
        ])

    def test_claim_requires_no_shared_token_and_updates_use_per_character_tokens(self):
        requests = []

        def sender(endpoint, route, token, payload):
            requests.append((route, token, dict(payload)))
            if route == "/claim":
                return 200, {"status": "claimed", "client_token": "SYNTHETIC_DRUID_TOKEN"}
            return 200, {"status": "saved"}

        with tempfile.TemporaryDirectory() as folder:
            token_file = Path(folder) / "client_tokens.dpapi"
            tokens = {"Hunter|Test-Realm": "SYNTHETIC_HUNTER_TOKEN"}
            with patch.object(client, "save_vault") as save_mock:
                stats = client.process(
                    SYNTHETIC_LUA,
                tokens=tokens, endpoint="http://127.0.0.1:8768",
                token_path=token_file, sender=sender,
            )
            save_mock.assert_called_once()
            self.assertEqual(stats, {
                "characters": 2, "claimed": 1, "sent": 2, "skipped": 0, "failed": 0
            })
            self.assertEqual(len(requests), 3)
            self.assertEqual(requests[0][0:2], ("/claim", None))
            self.assertNotIn("code", requests[1][2])
            self.assertNotIn("code", requests[2][2])
            self.assertEqual(
                {(route, token) for route, token, _ in requests if route == "/character"},
                {("/character", "SYNTHETIC_DRUID_TOKEN"),
                 ("/character", "SYNTHETIC_HUNTER_TOKEN")},
            )
            self.assertEqual(save_mock.call_args.args[1]["Druid|Test-Realm"],
                             "SYNTHETIC_DRUID_TOKEN")

    def test_claim_has_no_authorization_header(self):
        with patch.object(client.urllib.request, "urlopen") as urlopen:
            response = urlopen.return_value.__enter__.return_value
            response.status = 200
            response.read.return_value = b'{"status":"claimed"}'
            client.post_json("http://127.0.0.1:8768", "/claim", None, {
                "name": "Character1", "code": "SYNTHETIC_CLAIM"
            })
            sent = urlopen.call_args.args[0]
            self.assertIsNone(sent.get_header("Authorization"))
            self.assertEqual(sent.get_method(), "POST")

    def test_post_json_closes_http_error_and_reraises_same_exception(self):
        for route, token, code in (
            ("/claim", None, 403),
            ("/character", "SYNTHETIC_TOKEN", 401),
        ):
            with self.subTest(route=route):
                response = io.BytesIO(b"not json")
                error = client.urllib.error.HTTPError(
                    "http://127.0.0.1" + route, code, "Rejected", {}, response,
                )
                self.addCleanup(error.close)
                with patch.object(client.urllib.request, "urlopen", side_effect=error):
                    with self.assertRaises(client.urllib.error.HTTPError) as caught:
                        client.post_json("http://127.0.0.1", route, token, {})
                self.assertIs(caught.exception, error)
                self.assertEqual(caught.exception.code, code)
                self.assertTrue(response.closed)

    def test_process_closes_http_errors_and_preserves_failure_counts(self):
        responses = [io.BytesIO(b"not json"), io.BytesIO(b"not json")]
        errors = [
            client.urllib.error.HTTPError(
                "http://127.0.0.1" + route, code, "Rejected", {}, response,
            )
            for route, code, response in zip(
                ("/claim", "/character"), (403, 401), responses,
            )
        ]
        for error in errors:
            self.addCleanup(error.close)
        tokens = {"Hunter|Test-Realm": "SYNTHETIC_HUNTER_TOKEN"}
        with tempfile.TemporaryDirectory() as folder:
            with patch.object(client.urllib.request, "urlopen", side_effect=errors) as urlopen:
                stats = client.process(
                    SYNTHETIC_LUA, tokens=tokens,
                    endpoint="http://127.0.0.1",
                    token_path=Path(folder) / "unused.dpapi",
                )
            self.assertEqual(urlopen.call_count, 2)
        self.assertEqual(stats, {
            "characters": 2, "claimed": 0, "sent": 0, "skipped": 1, "failed": 2,
        })
        self.assertEqual(tokens, {"Hunter|Test-Realm": "SYNTHETIC_HUNTER_TOKEN"})
        self.assertTrue(all(response.closed for response in responses))

    def test_missing_individual_token_skips_character(self):
        calls = []

        def sender(endpoint, route, token, payload):
            calls.append((route, token))
            return 200, {"status": "saved"}

        synthetic_no_claim = SYNTHETIC_LUA.replace(
            '["code"] = "SYNTHETIC_CODE_ONLY"', '["note"] = "no claim"'
        )
        with tempfile.TemporaryDirectory() as folder:
            stats = client.process(
                synthetic_no_claim,
                tokens={}, endpoint="http://127.0.0.1:8768",
                token_path=Path(folder) / "tokens.json", sender=sender,
            )
        self.assertEqual(stats["skipped"], 2)
        self.assertEqual(calls, [])

    def test_no_production_endpoint_by_default(self):
        with patch.dict(client.os.environ, {"WOW_LEVEL_TRACKER_API_BASE": ""}):
            with self.assertRaises(SystemExit):
                client.api_base()

    def test_token_file_errors_fail_closed(self):
        with tempfile.TemporaryDirectory() as folder:
            invalid = Path(folder) / "tokens.dpapi"
            invalid.write_text("not json", encoding="utf-8")
            with self.assertRaises(SystemExit):
                client.load_tokens(invalid)

    def test_incomplete_character_causes_no_requests(self):
        with tempfile.TemporaryDirectory() as folder:
            with self.assertRaises(SystemExit):
                client.process(
                    '["name"] = "Incomplete"',
                    tokens={},
                    endpoint="http://127.0.0.1:8768",
                    token_path=Path(folder) / "tokens.json",
                    sender=lambda *_: self.fail("Unexpected request"),
                )


if __name__ == "__main__":
    unittest.main()
