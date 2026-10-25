"""Admin CLI tests against newly created disposable databases only."""
import contextlib
from contextlib import closing
import io
import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from receiver.isolated_receiver import init_test_db, digest
from receiver.character_admin import run


class CharacterAdminTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.db = Path(self.temp.name) / "new-test.db"
        init_test_db(self.db)
        with closing(sqlite3.connect(self.db)) as con, con:
            con.execute("INSERT INTO characters(name,realm,level,claimed_by) VALUES(?,?,?,?)",
                        ("Character1", "RealmA", 24, "user1"))
            con.execute("INSERT INTO characters(name,realm,level,claimed_by) VALUES(?,?,?,?)",
                        ("Character2", "RealmB", 10, "user2"))
            con.execute("INSERT INTO client_tokens(token_hash,character_name,character_realm,created_at) VALUES(?,?,?,?)",
                        (digest("SYNTHETIC"), "Character1", "RealmA", "2026-01-01"))
            self.cid = con.execute("SELECT character_id FROM characters WHERE name='Character1'").fetchone()[0]

    def call(self, *args, confirmation=None):
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            if confirmation is None:
                run(["--db", str(self.db), *args])
            else:
                with patch("builtins.input", return_value=confirmation):
                    run(["--db", str(self.db), *args])
        return output.getvalue()

    def test_unique_random_ids_and_realm_filter(self):
        with closing(sqlite3.connect(self.db)) as con:
            ids = [x[0] for x in con.execute("SELECT character_id FROM characters")]
        self.assertEqual(len(set(ids)), 2)
        self.assertTrue(all(len(x) == 24 for x in ids))
        self.assertIn("Character1", self.call("list", "--realm", "RealmA"))
        self.assertNotIn("Character2", self.call("list", "--realm", "RealmA"))

    def test_reset_keeps_level_and_id_revokes_token(self):
        self.call("reset", "--id", self.cid, confirmation="RESET")
        with closing(sqlite3.connect(self.db)) as con:
            self.assertEqual(con.execute(
                "SELECT character_id,level,claimed_by FROM characters WHERE name='Character1'"
            ).fetchone(), (self.cid, 24, None))
            self.assertEqual(con.execute("SELECT COUNT(*) FROM client_tokens").fetchone()[0], 0)
        self.assertEqual(len(list(self.db.parent.glob("*.bak"))), 1)

    def test_delete_only_selected_id(self):
        self.call("delete", "--id", self.cid, confirmation="DELETE")
        with closing(sqlite3.connect(self.db)) as con:
            self.assertEqual(con.execute("SELECT name FROM characters").fetchall(), [("Character2",)])

    def test_cancel_makes_no_change(self):
        self.call("delete", "--id", self.cid, confirmation="no")
        with closing(sqlite3.connect(self.db)) as con:
            self.assertEqual(con.execute("SELECT COUNT(*) FROM characters").fetchone()[0], 2)
        self.assertFalse(list(self.db.parent.glob("*.bak")))


if __name__ == "__main__":
    unittest.main()
