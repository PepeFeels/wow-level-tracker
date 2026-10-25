import unittest

from receiver.guild_access import ALLOWED_GUILD_ID, may_issue_claim


class GuildAccessTests(unittest.TestCase):
    def test_verified_member_allowed(self):
        self.assertTrue(may_issue_claim(guild_id=ALLOWED_GUILD_ID, user_id=123, member_verified=True))

    def test_other_guild_denied(self):
        self.assertFalse(may_issue_claim(guild_id=123, user_id=123, member_verified=True))

    def test_dm_denied(self):
        self.assertFalse(may_issue_claim(guild_id=None, user_id=123, member_verified=True))

    def test_unverified_member_denied(self):
        self.assertFalse(may_issue_claim(guild_id=ALLOWED_GUILD_ID, user_id=123, member_verified=False))

    def test_failed_lookup_denied(self):
        self.assertFalse(may_issue_claim(guild_id=ALLOWED_GUILD_ID, user_id=123, member_verified=True, membership_check_failed=True))

    def test_missing_identity_denied(self):
        self.assertFalse(may_issue_claim(guild_id=ALLOWED_GUILD_ID, user_id=None, member_verified=True))

    def test_boolean_ids_denied(self):
        self.assertFalse(may_issue_claim(guild_id=True, user_id=123, member_verified=True))
        self.assertFalse(may_issue_claim(guild_id=ALLOWED_GUILD_ID, user_id=True, member_verified=True))


if __name__ == "__main__":
    unittest.main()
