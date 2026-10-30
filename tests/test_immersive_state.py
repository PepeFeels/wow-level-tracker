"""No network or credentials: stable writes, success semantics, bounded logs."""
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'windows'))
from sync_state import StableSnapshot, SyncJournal
from credential_manager import CredentialStore, target


class ImmersiveStateTests(unittest.TestCase):
    def test_stable_snapshot_restarts_after_each_write(self):
        now = [0]
        state = StableSnapshot(clock=lambda: now[0])
        self.assertFalse(state.observe('first'))
        now[0] = 1
        self.assertFalse(state.observe('first'))
        self.assertFalse(state.observe('second'))
        now[0] = 2
        self.assertFalse(state.observe('second'))
        now[0] = 3
        self.assertTrue(state.observe('second'))

    def test_failure_and_skips_never_claim_success_and_history_is_bounded(self):
        with tempfile.TemporaryDirectory() as folder:
            journal = SyncJournal(folder)
            self.assertEqual(journal.last_success(), 'Never')
            journal.record({'sent': 0, 'skipped': 1, 'failed': 0})
            self.assertEqual(journal.last_success(), 'Never')
            journal.record({'sent': 1, 'skipped': 0, 'failed': 1})
            self.assertEqual(journal.last_success(), 'Never')
            journal.record({'sent': 1, 'skipped': 0, 'failed': 0})
            stamp = journal.last_success()
            for _ in range(120):
                journal.record({'sent': 0, 'skipped': 0, 'failed': 1})
            self.assertEqual(SyncJournal(folder).last_success(), stamp)
            self.assertEqual(len(json.loads(journal.log.read_text())), 100)
            with self.assertRaises(ValueError):
                journal.record({'sent': 0, 'failed': 0, 'skipped': 0, 'token': 'SYNTHETIC_NOT_A_TOKEN'})

    def test_credential_store_has_no_plaintext_file_and_tombstone_prevents_legacy_revival(self):
        class Backend:
            def __init__(self): self.values = {}
            def read(self, key): return self.values.get(key)
            def write(self, key, raw): self.values[key] = raw
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'oauth_session.dpapi'
            backend = Backend()
            store = CredentialStore(backend)
            self.assertEqual(store.load(path), {})
            store.save(path, {'token': 'SYNTHETIC_TEST_TOKEN'})
            self.assertFalse(path.exists())
            self.assertEqual(CredentialStore(backend).load(path), {'token': 'SYNTHETIC_TEST_TOKEN'})
            store.save(path, {})
            path.write_bytes(b'legacy must not be loaded after logout')
            self.assertEqual(CredentialStore(backend).load(path), {})
            self.assertNotEqual(target(path), target(Path(folder) / 'other/oauth_session.dpapi'))
            with self.assertRaises(ValueError): store.save(path, {'invalid': 1})
            with self.assertRaises(ValueError): store.save(path, {'large': 'x' * 3000})
            with self.assertRaises(ValueError): store.save(path.with_name('foreign'), {})
