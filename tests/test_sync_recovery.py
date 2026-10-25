"""No real credentials or network: partial success, recovery, expired session."""
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'windows'))
from browser_client import Client, WorkflowError


class SyncRecoveryTests(unittest.TestCase):
    def test_partial_failure_retry_deduplicates_successful_records(self):
        with tempfile.TemporaryDirectory() as folder:
            sender = Mock(side_effect=[(200, {'status': 'saved'}), WorkflowError('Network unavailable'), (200, {'status': 'saved'})])
            vault = {'_endpoint': 'https://synthetic.invalid', 'A|Realm': 'a' * 43, 'B|Realm': 'b' * 43}
            client = Client('https://synthetic.invalid', folder, sender=sender, load=lambda path: dict(vault), save=Mock())
            client.session = Mock(side_effect=WorkflowError('Login expired'))
            text = 'GuildLevelTrackerDB={characters={a={name="A",realm="Realm",class="DRUID",level=10},b={name="B",realm="Realm",class="DRUID",level=20}}}'
            self.assertEqual(client.sync(text, skip_unchanged=True), {'sent': 1, 'skipped': 0, 'failed': 1})
            self.assertEqual(client.sync(text, skip_unchanged=True), {'sent': 1, 'skipped': 1, 'failed': 0})
            self.assertEqual(client.sync(text, skip_unchanged=True), {'sent': 0, 'skipped': 2, 'failed': 0})
            self.assertEqual(sender.call_count, 3)
            client.session.assert_not_called()
            client.save.assert_not_called()
            with self.assertRaises((WorkflowError, ValueError)):
                client.sync('GuildLevelTrackerDB={', skip_unchanged=True)
            self.assertEqual(sender.call_count, 3)
            sender.side_effect = None
            sender.return_value = (200, {'status': 'saved'})
            self.assertEqual(client.sync(text.replace('level=10', 'level=11'), skip_unchanged=True), {'sent': 1, 'skipped': 1, 'failed': 0})
