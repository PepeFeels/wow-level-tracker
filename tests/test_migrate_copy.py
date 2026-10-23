"""Copy-only migration tests. All databases are synthetic temporary files."""
import sqlite3
from contextlib import closing
import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path

from receiver.migrate_copy import migrate
from receiver.isolated_receiver import init_test_db


class MigrationTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.source = Path(self.temp.name) / "old.db"
        self.dest = Path(self.temp.name) / "new.db"

    def legacy(self):
        with closing(sqlite3.connect(self.source)) as con, con:
            con.execute("""CREATE TABLE characters (
                name TEXT, realm TEXT, class_name TEXT, level INTEGER,
                updated_at TEXT, claimed_by TEXT, is_public INTEGER,
                PRIMARY KEY(name,realm))""")
            con.execute("""INSERT INTO characters VALUES
                ('Character1','TestRealm','DRUID',25,'2026-01-01','user1',0)""")

    def test_copy_preserves_owner_level_and_privacy(self):
        self.legacy()
        before = self.source.read_bytes()
        migrate(self.source, self.dest)
        self.assertEqual(self.source.read_bytes(), before)
        with closing(sqlite3.connect(self.dest)) as con, con:
            row = con.execute("""SELECT character_id,name,realm,class_name,
                level,claimed_by,is_public FROM characters""").fetchone()
            self.assertEqual(len(row[0]), 24)
            self.assertEqual(row[1:], ('Character1','TestRealm','DRUID',25,'user1',0))
            self.assertEqual(con.execute("PRAGMA integrity_check").fetchone()[0], "ok")

    def test_existing_destination_is_never_overwritten(self):
        self.legacy()
        self.dest.write_bytes(b"KEEP")
        with self.assertRaises(ValueError):
            migrate(self.source, self.dest)
        self.assertEqual(self.dest.read_bytes(), b"KEEP")

    def test_unknown_column_fails_closed(self):
        self.legacy()
        with closing(sqlite3.connect(self.source)) as con, con:
            con.execute("ALTER TABLE characters ADD COLUMN important_custom_data TEXT")
        with self.assertRaises(ValueError):
            migrate(self.source, self.dest)
        self.assertFalse(self.dest.exists())

    def test_new_schema_preserves_existing_id(self):
        init_test_db(self.source)
        with closing(sqlite3.connect(self.source)) as con, con:
            con.execute("INSERT INTO characters(name,realm,level) VALUES('Character1','TestRealm',10)")
            original = con.execute("SELECT character_id FROM characters").fetchone()[0]
        migrate(self.source, self.dest)
        with closing(sqlite3.connect(self.dest)) as con, con:
            self.assertEqual(con.execute(
                "SELECT character_id FROM characters").fetchone()[0], original)


    def test_concurrent_wal_commit_keeps_one_snapshot(self):
        self.legacy()
        with closing(sqlite3.connect(self.source)) as setup, setup:
            setup.execute("PRAGMA journal_mode=WAL")
        from receiver import migrate_copy
        original_verify = migrate_copy.verify
        wrote = []

        def verify_then_write(reader):
            result = original_verify(reader)
            # The migration read transaction is already pinned by verify().
            # WAL permits a second connection to commit concurrently.
            with closing(sqlite3.connect(self.source, timeout=2)) as writer, writer:
                writer.execute(
                    "UPDATE characters SET level=60 WHERE name='Character1'"
                )
            wrote.append(True)
            return result

        with patch.object(migrate_copy, "verify", side_effect=verify_then_write):
            migrate(self.source, self.dest)

        self.assertTrue(wrote)
        with closing(sqlite3.connect(self.source)) as con:
            self.assertEqual(con.execute(
                "SELECT level FROM characters").fetchone()[0], 60)
        with closing(sqlite3.connect(self.dest)) as con:
            self.assertEqual(con.execute(
                "SELECT level FROM characters").fetchone()[0], 25)


    def test_failure_during_copy_removes_destination(self):
        self.legacy()
        original_bytes = self.source.read_bytes()
        from receiver import migrate_copy
        original_token = migrate_copy.secrets.token_hex

        def fail_after_destination_created(n):
            raise RuntimeError("synthetic interrupted copy")

        with patch.object(migrate_copy.secrets, "token_hex", side_effect=fail_after_destination_created):
            with self.assertRaisesRegex(RuntimeError, "synthetic interrupted copy"):
                migrate(self.source, self.dest)

        self.assertFalse(self.dest.exists())
        self.assertEqual(self.source.read_bytes(), original_bytes)


if __name__ == "__main__":
    unittest.main()
