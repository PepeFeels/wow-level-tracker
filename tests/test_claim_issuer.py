import tempfile
import unittest
from pathlib import Path

from receiver.guild_access import ALLOWED_GUILD_ID
from receiver.claim_issuer import GuildAccessDenied, issue_claim_code
from receiver.isolated_receiver import _db, digest, init_test_db


class ClaimIssuerTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.db = Path(self.tmp.name) / "isolated.db"
        init_test_db(self.db)

    def issue(self, **overrides):
        options = dict(guild_id=ALLOWED_GUILD_ID, user_id=123, member_verified=True)
        options.update(overrides)
        return issue_claim_code(self.db, **options)

    def test_issued_code_hashed_and_bound_to_user(self):
        code = self.issue()
        with _db(self.db) as con:
            row = con.execute("SELECT * FROM claim_codes").fetchone()
            self.assertEqual(row["code_hash"], digest(code))
            self.assertEqual(row["discord_user_id"], "123")
            self.assertNotEqual(row["code_hash"], code)
            self.assertIsNone(row["used_at"])

    def test_wrong_guild_denied_without_writes(self):
        with self.assertRaises(GuildAccessDenied):
            self.issue(guild_id=999)
        with _db(self.db) as con:
            self.assertEqual(con.execute("SELECT COUNT(*) FROM claim_codes").fetchone()[0], 0)

    def test_dm_denied(self):
        with self.assertRaises(GuildAccessDenied):
            self.issue(guild_id=None)

    def test_unverified_denied(self):
        with self.assertRaises(GuildAccessDenied):
            self.issue(member_verified=False)

    def test_discord_failure_denied(self):
        with self.assertRaises(GuildAccessDenied):
            self.issue(membership_check_failed=True)

    def test_invalid_ttl_denied(self):
        with self.assertRaises(ValueError):
            self.issue(ttl_seconds=3600)

    def test_two_codes_unique(self):
        self.assertNotEqual(self.issue(), self.issue())


if __name__ == "__main__":
    unittest.main()
