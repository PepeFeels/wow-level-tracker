"""Read-only evidence detects identity/token/unrelated changes, permits level sync."""
import importlib.util
from contextlib import closing
from pathlib import Path
import sqlite3
import tempfile
import unittest

spec = importlib.util.spec_from_file_location('verify_prod_character', Path(__file__).resolve().parents[1] / 'tools/verify_prod_character.py')
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class ProdEvidenceTests(unittest.TestCase):
    def test_read_only_snapshot_masks_only_intended_fields(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'synthetic.db'
            with closing(sqlite3.connect(path)) as con, con:
                con.executescript("""
                    CREATE TABLE characters(character_id TEXT,name TEXT,realm TEXT,level INTEGER,class_name TEXT,updated_at TEXT,claimed_by TEXT);
                    CREATE TABLE character_registrations(character_id TEXT,original_owner TEXT,unregistered_at TEXT);
                    CREATE TABLE client_tokens(token_hash TEXT,created_at TEXT,revoked_at TEXT,character_name TEXT,character_realm TEXT);
                    INSERT INTO characters VALUES('id','Druid','Test-Realm',10,'DRUID','before','user');
                    INSERT INTO character_registrations VALUES('id','user',NULL);
                    INSERT INTO client_tokens VALUES('synthetic-hash','before',NULL,'Druid','Test-Realm');
                """)
            before = module.snapshot(path)
            self.assertEqual(before['active_tokens'], 1)
            with closing(sqlite3.connect(path)) as con, con:
                con.execute("UPDATE characters SET level=11,updated_at='after'")
            after = module.snapshot(path)
            self.assertEqual(before['table_fingerprints'], after['table_fingerprints'])
            self.assertEqual(after['level'], 11)
            with closing(sqlite3.connect(path)) as con, con:
                con.execute("UPDATE character_registrations SET original_owner='different'")
            changed = module.snapshot(path)
            self.assertNotEqual(changed['table_fingerprints'], before['table_fingerprints'])
            with closing(sqlite3.connect(path)) as con, con:
                con.execute("UPDATE client_tokens SET revoked_at='revoked'")
            changed = module.snapshot(path)
            self.assertEqual(changed['active_tokens'], 0)
            self.assertNotEqual(changed['token_state_fingerprint'], before['token_state_fingerprint'])
