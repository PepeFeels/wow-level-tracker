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

        def fail_after_destination_created(n):
            raise RuntimeError("synthetic interrupted copy")

        with patch.object(migrate_copy.secrets, "token_hex", side_effect=fail_after_destination_created):
            with self.assertRaisesRegex(RuntimeError, "synthetic interrupted copy"):
                migrate(self.source, self.dest)

        self.assertFalse(self.dest.exists())
        self.assertEqual(self.source.read_bytes(), original_bytes)


    def test_destination_created_during_copy_is_not_overwritten(self):
        self.legacy()
        from receiver import migrate_copy
        actual_link = migrate_copy.os.link

        def race_link(src, dst):
            Path(dst).write_bytes(b"RACE_WINNER")
            return actual_link(src, dst)

        with patch.object(migrate_copy.os, "link", side_effect=race_link):
            with self.assertRaises(FileExistsError):
                migrate(self.source, self.dest)
        self.assertEqual(self.dest.read_bytes(), b"RACE_WINNER")
        self.assertFalse(list(self.dest.parent.glob(".wow-migrate-*.db")))

    def test_failure_before_publish_cleans_temp_file(self):
        self.legacy()
        from receiver import migrate_copy
        with patch.object(migrate_copy.os, "link", side_effect=OSError("synthetic failure")):
            with self.assertRaisesRegex(OSError, "synthetic failure"):
                migrate(self.source, self.dest)
        self.assertFalse(self.dest.exists())
        self.assertFalse(list(self.dest.parent.glob(".wow-migrate-*.db")))


    def test_source_replaced_during_copy_is_rejected(self):
        self.legacy()
        from receiver import migrate_copy
        original_identity = migrate_copy.source_identity
        calls = []

        def simulate_source_replacement(path):
            identity = original_identity(path)
            calls.append(identity)
            if len(calls) >= 2:
                # Simulate a different file identity without unlinking an open
                # SQLite database (Windows disallows that operation).
                return (identity[0], identity[1] + 1)
            return identity

        with patch.object(
            migrate_copy, "source_identity", side_effect=simulate_source_replacement
        ):
            with self.assertRaisesRegex(ValueError, "Source file was replaced"):
                migrate(self.source, self.dest)
        self.assertGreaterEqual(len(calls), 2)
        self.assertFalse(self.dest.exists())

    def test_source_symlink_is_rejected(self):
        self.legacy()
        link = self.source.with_name("source-link.db")
        try:
            link.symlink_to(self.source)
        except (OSError, NotImplementedError):
            self.skipTest("Symlinks unavailable in this environment")
        with self.assertRaises(ValueError):
            migrate(link, self.dest)
        self.assertFalse(self.dest.exists())


    def test_sqlite_sidecar_blocks_publication_and_is_cleaned(self):
        self.legacy()
        from receiver import migrate_copy
        original_identity = migrate_copy.assert_source_unchanged
        calls = []

        def inject_sidecar(path, identity):
            original_identity(path, identity)
            calls.append(True)
            # The first identity check happens before mkstemp().
            # The second occurs after the temporary DB has been built.
            if len(calls) == 2:
                temporary_files = list(self.dest.parent.glob(".wow-migrate-*.db"))
                self.assertEqual(len(temporary_files), 1)
                sidecar = Path(str(temporary_files[0]) + "-wal")
                sidecar.write_bytes(b"synthetic uncheckpointed data")

        with patch.object(
            migrate_copy, "assert_source_unchanged", side_effect=inject_sidecar
        ):
            with self.assertRaisesRegex(ValueError, "sidecars remain"):
                migrate(self.source, self.dest)
        self.assertEqual(len(calls), 2)
        self.assertFalse(self.dest.exists())
        self.assertFalse(list(self.dest.parent.glob(".wow-migrate-*")))


if __name__ == "__main__":
    unittest.main()
