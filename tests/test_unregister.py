"""Disposable local OAuth receiver only; no external identity or production data."""
import sys
from pathlib import Path
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'windows'))
import browser_client as w
import test_oauth_workflow as fixture


class UnregistrationTests(unittest.TestCase):
    def setUp(self):
        self.flow = fixture.WorkflowTests()
        self.flow.setUp()
        self.addCleanup(self.flow.doCleanups)

    def test_ack_revokes_tokens_hides_character_reserves_owner_and_retries_idempotently(self):
        f = self.flow
        token = f.login()
        f.client.enroll(f.lua(), 'Druid', 'Realm')
        f.client.visibility('Druid', 'Realm', True)
        f.client.unregister('Druid', 'Realm')
        self.assertNotIn('Druid|Realm', f.client.vault(f.client.characters_path))
        code, body = f.service.post('/registrations/unregister', {'name': 'Druid', 'realm': 'Realm'}, token)
        self.assertEqual((code, body['status']), (200, 'unregistered'))
        with fixture.e.database(f.path) as con:
            self.assertEqual(tuple(con.execute('SELECT claimed_by,is_public FROM characters').fetchone()), ('123', 0))
            self.assertIsNotNone(con.execute('SELECT unregistered_at FROM character_registrations').fetchone()[0])
            self.assertEqual(con.execute('SELECT COUNT(*) FROM client_tokens WHERE revoked_at IS NULL').fetchone()[0], 0)
        with self.assertRaises(w.WorkflowError):
            f.client.enroll(f.lua(), 'Druid', 'Realm')

    def test_not_owned_refused_and_old_receiver_never_removes_local_credential(self):
        f = self.flow
        token = f.login()
        f.client.enroll(f.lua(), 'Druid', 'Realm')
        before = f.snapshot()
        with self.assertRaises(fixture.o.Denied):
            f.service.post('/registrations/unregister', {'name': 'Other', 'realm': 'Realm'}, token)
        self.assertEqual(f.snapshot(), before)
        with patch.object(f.client, 'sender', return_value=(404, {'status': 'not_found'})):
            with self.assertRaises(w.WorkflowError):
                f.client.unregister('Druid', 'Realm')
        self.assertIn('Druid|Realm', f.client.vault(f.client.characters_path))
        self.assertEqual(f.snapshot(), before)


class PermanentSyncFailures(unittest.TestCase):
    def test_auth_error_suppresses_retries_until_token_changes(self):
        f = fixture.WorkflowTests()
        text = f.lua()
        vault = {'_endpoint': 'https://synthetic.invalid', 'Druid|Realm': 'a' * 43}
        sender = Mock(return_value=(401, {'status': 'unauthorized'}))
        client = w.Client('https://synthetic.invalid', 'unused', sender=sender,
                          load=lambda _: dict(vault), save=Mock())
        self.assertEqual(client.sync(text)['failed'], 1)
        self.assertEqual(client.sync(text)['failed'], 1)
        self.assertEqual(sender.call_count, 1)
        vault['Druid|Realm'] = 'b' * 43
        sender.return_value = (200, {'status': 'saved'})
        self.assertEqual(client.sync(text)['sent'], 1)
        self.assertEqual(sender.call_count, 2)

    def test_permanent_snapshot_failure_can_recover_on_changed_valid_data(self):
        f = fixture.WorkflowTests()
        sender = Mock(return_value=(409, {'status': 'level_regression'}))
        client = w.Client('https://synthetic.invalid', 'unused', sender=sender,
                          load=lambda _: {'_endpoint': 'https://synthetic.invalid', 'Druid|Realm': 'a' * 43}, save=Mock())
        client.sync(f.lua(level=19))
        client.sync(f.lua(level=19))
        self.assertEqual(sender.call_count, 1)
        sender.return_value = (200, {'status': 'saved'})
        self.assertEqual(client.sync(f.lua(level=20))['sent'], 1)
