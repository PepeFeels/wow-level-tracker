"""HTTP-level tests run only against synthetic temp databases on localhost."""
import hashlib
import io
from contextlib import contextmanager
import json
import sqlite3
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from unittest.mock import patch
from datetime import datetime, timedelta, timezone
from http.server import ThreadingHTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "receiver"))
from isolated_receiver import create_handler, digest, init_test_db


@contextmanager
def open_test_db(path):
    """Close DB handles explicitly; SQLite files are not deletable while open on Windows."""
    con = sqlite3.connect(path)
    try:
        with con:
            yield con
    finally:
        con.close()


class ReceiverTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db = Path(self.tmp.name) / "synthetic-test.db"
        init_test_db(self.db)
        self.addCleanup(self.tmp.cleanup)
        with open_test_db(self.db) as con:
            for name, klass in [("Druid", "DRUID"), ("Hunter", "HUNTER")]:
                con.execute(
                    "INSERT INTO characters(name,realm,class_name,level,claimed_by) VALUES (?,?,?,?,NULL)",
                    (name, "Test-Realm", klass, 8)
                )
            con.execute(
                "INSERT INTO claim_codes(code_hash,discord_user_id,created_at,expires_at) VALUES (?,?,?,?)",
                (digest("SYNTHETIC_CLAIM"), "synthetic-discord-id",
                 "2026-01-01 00:00:00",
                 (datetime.now(timezone.utc) + timedelta(days=1)).strftime("%Y-%m-%d %H:%M:%S"))
            )
        self.server = ThreadingHTTPServer(
            ("127.0.0.1", 0),
            create_handler(self.db)
        )
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)

    def post(self, route, token, data):
        headers = {"Content-Type": "application/json"}
        if token is not None:
            headers["Authorization"] = "Bearer " + token
        req = urllib.request.Request(
            f"http://127.0.0.1:{self.server.server_port}{route}",
            method="POST",
            data=json.dumps(data).encode("utf-8"),
            headers=headers,
        )
        try:
            with urllib.request.urlopen(req, timeout=3) as response:
                return response.status, json.load(response)
        except urllib.error.HTTPError as error:
            with error:
                return error.code, json.loads(error.read())

    def test_post_closes_http_error_after_parsing(self):
        for code in (400, 401, 403, 409, 429):
            with self.subTest(code=code):
                response = io.BytesIO(b'{"status":"rejected"}')
                error = urllib.error.HTTPError(
                    "http://127.0.0.1/claim", code, "Rejected", {}, response,
                )
                self.addCleanup(error.close)
                with patch.object(urllib.request, "urlopen", side_effect=error):
                    self.assertEqual(
                        self.post("/claim", None, {}),
                        (code, {"status": "rejected"}),
                    )
                self.assertTrue(response.closed)

    def test_post_closes_http_error_when_json_parsing_raises(self):
        response = io.BytesIO(b"not json")
        error = urllib.error.HTTPError(
            "http://127.0.0.1/claim", 403, "Forbidden", {}, response,
        )
        self.addCleanup(error.close)
        with patch.object(urllib.request, "urlopen", side_effect=error):
            with self.assertRaises(json.JSONDecodeError):
                self.post("/claim", None, {})
        self.assertTrue(response.closed)

    def test_claim_and_per_character_authorization(self):
        druid = {"name": "Druid", "realm": "Test-Realm", "class": "DRUID", "level": 12}
        hunter = {"name": "Hunter", "realm": "Test-Realm", "class": "HUNTER", "level": 14}
        self.assertEqual(self.post("/character", "SYNTHETIC_SHARED_TOKEN", druid)[0], 401)
        self.assertEqual(self.post("/claim", None, {**druid, "code": "INVALID_CODE"})[0], 403)
        status, result = self.post("/claim", None, {**druid, "code": "SYNTHETIC_CLAIM"})
        self.assertEqual(status, 200)
        self.assertEqual(result["status"], "claimed")
        token = result["client_token"]
        self.assertTrue(len(token) >= 32)

        self.assertEqual(self.post("/character", token, druid)[0], 200)
        self.assertEqual(self.post("/character", token, hunter)[0], 403)
        with open_test_db(self.db) as con:
            hashes_before = con.execute(
                "SELECT token_hash FROM client_tokens WHERE character_name='Druid' AND revoked_at IS NULL ORDER BY token_hash"
            ).fetchall()
        repeat_status, repeat_body = self.post(
            "/claim", None, {**druid, "code": "SYNTHETIC_CLAIM"}
        )
        self.assertEqual(repeat_status, 409)
        self.assertEqual(repeat_body["status"], "claim_already_used")
        with open_test_db(self.db) as con:
            hashes_after = con.execute(
                "SELECT token_hash FROM client_tokens WHERE character_name='Druid' AND revoked_at IS NULL ORDER BY token_hash"
            ).fetchall()
        self.assertEqual(hashes_before, hashes_after)
        self.assertEqual(len(hashes_after), 1)

        with open_test_db(self.db) as con:
            level, owner = con.execute(
                "SELECT level,claimed_by FROM characters WHERE name='Druid'"
            ).fetchone()
            hunter_level = con.execute(
                "SELECT level FROM characters WHERE name='Hunter'"
            ).fetchone()[0]
            stored_hash = con.execute("SELECT token_hash FROM client_tokens").fetchone()[0]
        self.assertEqual((level, owner, hunter_level), (12, "synthetic-discord-id", 8))
        self.assertEqual(stored_hash, hashlib.sha256(token.encode()).hexdigest())
        self.assertNotEqual(stored_hash, token)

    def test_claim_without_bearer_token_creates_scoped_token(self):
        with open_test_db(self.db) as con:
            before = con.execute("SELECT COUNT(*) FROM client_tokens").fetchone()[0]
        status, data = self.post("/claim", None, {
            "name": "Druid", "realm": "Test-Realm",
            "class": "DRUID", "level": 10, "code": "SYNTHETIC_CLAIM"
        })
        self.assertEqual(status, 200)
        self.assertTrue(data.get("client_token"))
        with open_test_db(self.db) as con:
            after = con.execute("SELECT COUNT(*) FROM client_tokens").fetchone()[0]
        self.assertEqual(after, before + 1)

    def test_rate_limit_returns_429(self):
        data = {"name": "Hunter", "realm": "Test-Realm", "code": "WRONG"}
        codes = [self.post("/claim", None, data)[0] for _ in range(32)]
        self.assertIn(429, codes)

    def test_revoked_token_is_rejected(self):
        token = "SYNTHETIC_REVOKED_TOKEN"
        with open_test_db(self.db) as con:
            con.execute("UPDATE characters SET claimed_by='synthetic-discord-id' WHERE name='Druid'")
            con.execute(
                "INSERT INTO client_tokens(token_hash,character_name,character_realm,created_at,revoked_at) VALUES (?,?,?,?,?)",
                (digest(token), "Druid", "Test-Realm", "2026-01-01 00:00:00", "2026-01-02 00:00:00")
            )
        self.assertEqual(self.post("/character", token, {
            "name": "Druid", "realm": "Test-Realm", "class": "DRUID", "level": 20
        })[0], 401)

    def test_claimed_character_cannot_reclaim_or_rotate_token(self):
        old = "SYNTHETIC_OLD_TOKEN"
        with open_test_db(self.db) as con:
            con.execute("UPDATE characters SET claimed_by='synthetic-discord-id' WHERE name='Druid'")
            con.execute(
                "INSERT INTO client_tokens(token_hash,character_name,character_realm,created_at) VALUES (?,?,?,?)",
                (digest(old), "Druid", "Test-Realm", "2026-01-01 00:00:00")
            )
        data = {"name": "Druid", "realm": "Test-Realm", "class": "DRUID", "level": 19, "code": "SYNTHETIC_CLAIM"}
        status, result = self.post("/claim", None, data)
        self.assertEqual((status, result["status"]), (403, "already_claimed"))
        payload = {"name": "Druid", "realm": "Test-Realm", "class": "DRUID", "level": 19}
        self.assertEqual(self.post("/character", old, payload)[0], 200)
        with open_test_db(self.db) as con:
            self.assertIsNone(con.execute(
                "SELECT used_at FROM claim_codes WHERE code_hash=?",
                (digest("SYNTHETIC_CLAIM"),)).fetchone()[0])
            self.assertEqual(con.execute(
                "SELECT COUNT(*) FROM client_tokens WHERE revoked_at IS NULL"
            ).fetchone()[0], 1)

    def test_invalid_or_unclaimed_character(self):
        payload = {"name": "Hunter", "realm": "Test-Realm", "class": "HUNTER", "level": 12}
        self.assertEqual(self.post("/character", "UNKNOWN_TOKEN", payload)[0], 401)
        self.assertEqual(self.post("/claim", None, {
            **payload, "code": "BAD_CODE"
        })[0], 403)

    def test_iso8601_expired_claim_is_rejected_without_consuming_code(self):
        # The Discord bot writes aware ISO 8601 timestamps using isoformat().
        # Lexical comparisons against SQLite-style timestamps incorrectly
        # treat past ISO timestamps on the same day as future dates.
        code = "EXPIRED_ISO_CLAIM"
        with open_test_db(self.db) as con:
            con.execute(
                "INSERT INTO claim_codes(code_hash,discord_user_id,created_at,expires_at) "
                "VALUES (?,?,?,?)",
                (digest(code), "synthetic-user",
                 (datetime.now(timezone.utc) - timedelta(minutes=20)).isoformat(),
                 (datetime.now(timezone.utc) - timedelta(minutes=1)).isoformat()),
            )
        status, body = self.post("/claim", None, {
            "name": "Hunter", "realm": "Test-Realm",
            "class": "HUNTER", "level": 10, "code": code,
        })
        self.assertEqual(status, 403)
        self.assertEqual(body["status"], "claim_expired")
        with open_test_db(self.db) as con:
            self.assertIsNone(con.execute(
                "SELECT used_at FROM claim_codes WHERE code_hash=?", (digest(code),)
            ).fetchone()[0])
            self.assertIsNone(con.execute(
                "SELECT claimed_by FROM characters WHERE name='Hunter'"
            ).fetchone()[0])

    def test_iso8601_future_claim_is_accepted(self):
        code = "FUTURE_ISO_CLAIM"
        with open_test_db(self.db) as con:
            con.execute(
                "INSERT INTO claim_codes(code_hash,discord_user_id,created_at,expires_at) "
                "VALUES (?,?,?,?)",
                (digest(code), "synthetic-second-user",
                 datetime.now(timezone.utc).isoformat(),
                 (datetime.now(timezone.utc) + timedelta(minutes=10)).isoformat()),
            )
        status, response = self.post("/claim", None, {
            "name": "Hunter", "realm": "Test-Realm",
            "class": "HUNTER", "level": 10, "code": code,
        })
        self.assertEqual(status, 200)
        self.assertEqual(response["status"], "claimed")

    def test_second_user_cannot_claim_existing_character(self):
        druid = {"name": "Druid", "realm": "Test-Realm", "code": "SYNTHETIC_CLAIM"}
        self.assertEqual(self.post("/claim", None, druid)[0], 200)
        with open_test_db(self.db) as con:
            con.execute(
                "INSERT INTO claim_codes(code_hash,discord_user_id,created_at,expires_at) VALUES(?,?,?,?)",
                (digest("SECOND_CODE"), "other-discord-id",
                 datetime.now(timezone.utc).isoformat(),
                 (datetime.now(timezone.utc) + timedelta(minutes=10)).isoformat()))
        status, body = self.post("/claim", None, {**druid, "code": "SECOND_CODE"})
        self.assertEqual((status, body["status"]), (403, "already_claimed"))
        with open_test_db(self.db) as con:
            self.assertIsNone(con.execute(
                "SELECT used_at FROM claim_codes WHERE code_hash=?",
                (digest("SECOND_CODE"),)).fetchone()[0])

    def test_new_character_created_only_after_valid_claim(self):
        data = {"name": "CharacterNew", "realm": "FreshRealm", "code": "BAD_CODE"}
        self.assertEqual(self.post("/claim", None, data)[0], 403)
        with open_test_db(self.db) as con:
            self.assertEqual(con.execute(
                "SELECT COUNT(*) FROM characters WHERE name=? AND realm=?",
                ("CharacterNew", "FreshRealm")).fetchone()[0], 0)
        data["code"] = "SYNTHETIC_CLAIM"
        status, body = self.post("/claim", None, data)
        self.assertEqual(status, 200)
        self.assertEqual(body["status"], "claimed")
        with open_test_db(self.db) as con:
            row = con.execute(
                "SELECT character_id,claimed_by,level FROM characters WHERE name=? AND realm=?",
                ("CharacterNew", "FreshRealm")).fetchone()
            self.assertEqual(len(row[0]), 24)
            self.assertEqual(row[1:], ("synthetic-discord-id", None))
        self.assertEqual(self.post("/character", body["client_token"], {
            "name": "CharacterNew", "realm": "FreshRealm",
            "class": "DRUID", "level": 12
        })[0], 200)

    def test_failed_claim_does_not_create_character_or_consume_code(self):
        code = "EXPIRED_NEW_CHARACTER"
        with open_test_db(self.db) as con:
            con.execute(
                "INSERT INTO claim_codes(code_hash,discord_user_id,created_at,expires_at) VALUES (?,?,?,?)",
                (digest(code), "test-user",
                 datetime.now(timezone.utc).isoformat(),
                 (datetime.now(timezone.utc) - timedelta(minutes=1)).isoformat()))
        status, body = self.post("/claim", None, {
            "name": "NeverCreated", "realm": "FreshRealm", "code": code})
        self.assertEqual((status, body["status"]), (403, "claim_expired"))
        with open_test_db(self.db) as con:
            self.assertEqual(con.execute(
                "SELECT COUNT(*) FROM characters WHERE name='NeverCreated'"
            ).fetchone()[0], 0)
            self.assertIsNone(con.execute(
                "SELECT used_at FROM claim_codes WHERE code_hash=?", (digest(code),)
            ).fetchone()[0])

    def claim_unicode_character(self):
        character = {
            "name": "\u00c9owyn", "realm": "R\u00eaalm",
            "class": "DRUID", "level": 12,
        }
        status, body = self.post("/claim", None, {
            **character, "code": "SYNTHETIC_CLAIM",
        })
        self.assertEqual((status, body["status"]), (200, "claimed"))
        return character, body["client_token"]

    def test_unicode_identity_claim_and_update(self):
        character, token = self.claim_unicode_character()
        status, body = self.post("/character", token, character)
        self.assertEqual((status, body["status"]), (200, "saved"))
        with open_test_db(self.db) as con:
            row = con.execute(
                "SELECT level,claimed_by FROM characters WHERE name=? AND realm=?",
                (character["name"], character["realm"]),
            ).fetchone()
        self.assertEqual(row, (12, "synthetic-discord-id"))

    def test_unicode_identity_mismatches_do_not_update(self):
        character, token = self.claim_unicode_character()
        self.assertEqual(self.post("/character", token, character)[0], 200)
        for changes in (
            {"name": "\u00c9owen"},
            {"realm": "R\u00ea alm"},
            {"name": "\u00e9owyn"},
            {"realm": "r\u00eaalm"},
            {"name": "E\u0301owyn"},
            {"realm": "Re\u0302alm"},
        ):
            with self.subTest(changes=changes):
                status, body = self.post(
                    "/character", token, {**character, **changes, "level": 30},
                )
                self.assertEqual((status, body["status"]), (403, "wrong_character"))
                with open_test_db(self.db) as con:
                    row = con.execute(
                        "SELECT level,claimed_by FROM characters WHERE name=? AND realm=?",
                        (character["name"], character["realm"]),
                    ).fetchone()
                self.assertEqual(row, (12, "synthetic-discord-id"))

    def test_unicode_identity_unknown_and_revoked_tokens_rejected(self):
        character, token = self.claim_unicode_character()
        status, body = self.post("/character", "UNKNOWN_TOKEN", character)
        self.assertEqual((status, body["status"]), (401, "unauthorized"))
        with open_test_db(self.db) as con:
            con.execute(
                "UPDATE client_tokens SET revoked_at=CURRENT_TIMESTAMP WHERE token_hash=?",
                (digest(token),),
            )
        status, body = self.post("/character", token, character)
        self.assertEqual((status, body["status"]), (401, "unauthorized"))
        with open_test_db(self.db) as con:
            row = con.execute(
                "SELECT level,claimed_by FROM characters WHERE name=? AND realm=?",
                (character["name"], character["realm"]),
            ).fetchone()
        self.assertEqual(row, (None, "synthetic-discord-id"))

    def test_invalid_level_rejected(self):
        payload = {"name": "Druid", "realm": "Test-Realm", "class": "DRUID", "level": 999}
        self.assertEqual(self.post("/character", "ANY_TOKEN", payload)[0], 400)


if __name__ == "__main__":
    unittest.main()
