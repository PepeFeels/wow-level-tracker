"""End-to-end code-only claims over localhost against a disposable SQLite database."""
import sqlite3
import sys
import tempfile
import threading
import unittest
from unittest.mock import patch
from pathlib import Path
from datetime import datetime, timedelta, timezone
from http.server import ThreadingHTTPServer

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "receiver"))
sys.path.insert(0, str(ROOT / "windows"))

import isolated_receiver as backend
import level_client_candidate as client


class CodeOnlyEndToEnd(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / "synthetic.db"
        backend.init_test_db(self.path)
        now = datetime.now(timezone.utc)
        con = sqlite3.connect(self.path)
        try:
            with con:
                con.execute(
                    "INSERT INTO characters(name,realm,class_name,level,claimed_by,is_public,ownership_approved_by) "
                    "VALUES(?,?,?,?,NULL,0,?)",
                    ("Character1", "TestRealm", "DRUID", 1, "synthetic-discord-1"),
                )
                con.execute(
                    "INSERT INTO claim_codes(code_hash,discord_user_id,created_at,expires_at) "
                    "VALUES(?,?,?,?)",
                    (backend.digest("SYNTHETIC_ONETIME_CODE"), "synthetic-discord-1",
                     now.isoformat(), (now + timedelta(minutes=10)).isoformat()),
                )
        finally:
            con.close()

        self.http = ThreadingHTTPServer(
            ("127.0.0.1", 0),
            backend.create_handler(self.path),
        )
        self.thread = threading.Thread(target=self.http.serve_forever, daemon=True)
        self.thread.start()
        self.addCleanup(self.http.server_close)
        self.addCleanup(self.http.shutdown)
        self.url = "http://127.0.0.1:" + str(self.http.server_port)
        self.tokens_path = Path(self.tmp.name) / "individual.dpapi"

    def lua(self, level):
        return (
            'GuildLevelTrackerDB = {\n'
            '  ["characters"] = { ["x"] = { ["name"] = "Character1", '
            '["realm"] = "TestRealm", ["class"] = "DRUID", '
            f'["level"] = {level} }} }},\n'
            '  ["claims"] = { ["TestRealm-Character1"] = '
            '{ ["code"] = "SYNTHETIC_ONETIME_CODE" } }\n'
            '}\n'
        )

    def test_claim_once_and_update_twice_without_server_secret(self):
        tokens = {}
        with patch.object(client, "save_vault") as save_mock:
            first = client.process(self.lua(25), tokens=tokens, endpoint=self.url,
                                   token_path=self.tokens_path)
        save_mock.assert_called_once()
        self.assertEqual(first, {
            "characters": 1, "claimed": 1, "sent": 1,
            "skipped": 0, "failed": 0,
        })
        second = client.process(self.lua(26), tokens=tokens,
                                endpoint=self.url, token_path=self.tokens_path)
        self.assertEqual(second, {
            "characters": 1, "claimed": 0, "sent": 1,
            "skipped": 0, "failed": 0,
        })
        con = sqlite3.connect(self.path)
        try:
            with con:
                row = con.execute(
                    "SELECT level,claimed_by,is_public FROM characters "
                    "WHERE name='Character1'"
                ).fetchone()
                active = con.execute(
                    "SELECT COUNT(*) FROM client_tokens WHERE revoked_at IS NULL"
                ).fetchone()[0]
                used = con.execute(
                    "SELECT used_at FROM claim_codes"
                ).fetchone()[0]
            self.assertEqual(row, (26, "synthetic-discord-1", 0))
            self.assertEqual(active, 1)
            self.assertIsNotNone(used)
        finally:
            con.close()


if __name__ == "__main__":
    unittest.main()
