"""Platform boundary tests; Windows-only cases never simulate a real Windows pass."""
from pathlib import Path
import base64,os,secrets,sys,tempfile,unittest,webbrowser
from unittest.mock import Mock,patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'windows'))
import browser_client as w
import credential_vault as v

class ClientBoundaryTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.memory={};self.sender=Mock()
        self.client=w.Client('https://receiver.invalid',self.tmp.name,sender=self.sender,
            load=lambda p:dict(self.memory.get(p,{})),save=lambda p,d:self.memory.__setitem__(p,dict(d)))
        self.token=secrets.token_urlsafe(32)
        self.memory[self.client.session_path]={'_endpoint':self.client.base,'token':self.token,'expires':'0'}
        self.memory[self.client.characters_path]={'_endpoint':self.client.base,'_user':'123','Druid|Realm':'SYNTHETIC_TOKEN'}
    def test_expired_remote_session_clears_local_login_only(self):
        self.sender.return_value=(401,{'status':'unauthorized'})
        characters=dict(self.memory[self.client.characters_path])
        self.client.logout()
        self.assertNotIn('token',self.memory[self.client.session_path])
        self.assertEqual(self.memory[self.client.characters_path],characters)
    def test_offline_logout_clears_local_but_reports_remote_unconfirmed(self):
        self.sender.side_effect=w.WorkflowError('offline')
        with self.assertRaises(w.WorkflowError):self.client.logout()
        self.assertNotIn('token',self.memory[self.client.session_path])
        self.assertIn('Druid|Realm',self.memory[self.client.characters_path])
    def test_remote_logout_failure_is_not_reported_as_success(self):
        self.sender.return_value=(503,{'status':'temporarily_unavailable'})
        with self.assertRaises(w.WorkflowError):self.client.logout()
        self.assertNotIn('token',self.memory[self.client.session_path])
    def test_browser_false_and_exception_stop_before_handoff(self):
        login=secrets.token_urlsafe(32)
        self.sender.return_value=(200,{'login_id':login,'browser_url':self.client.base+'/oauth/browser?login_id='+login})
        for side in (None,OSError('synthetic')):
            self.sender.reset_mock()
            browser=Mock(return_value=False,side_effect=side)
            with self.assertRaises(w.WorkflowError):self.client.login(browser)
            self.assertEqual(self.sender.call_count,1)
            self.assertNotIn('synthetic',str(self.memory))
    def test_default_browser_dispatch_is_runtime_patchable(self):
        login=secrets.token_urlsafe(32)
        self.sender.return_value=(200,{'login_id':login,'browser_url':self.client.base+'/oauth/browser?login_id='+login})
        with patch.object(w.webbrowser,'open',return_value=False) as browser:
            with self.assertRaises(w.WorkflowError):self.client.login()
        browser.assert_called_once()

class VisibilityClientTests(unittest.TestCase):
    def test_status_requires_strict_boolean_and_authenticated_session(self):
        sender = Mock()
        client = w.Client('https://receiver.invalid', 'synthetic-unused', sender=sender)
        with patch.object(client, 'session', return_value={'token': 'synthetic'}):
            for value in (True, False):
                sender.return_value = (200, {'status': 'visibility_status', 'visible': value})
                self.assertIs(client.visibility_status('A', 'Realm'), value)
            for value in (None, 0, 1, 'true', []):
                sender.return_value = (200, {'status': 'visibility_status', 'visible': value})
                with self.assertRaises(w.WorkflowError):
                    client.visibility_status('A', 'Realm')
            sender.return_value = (404, {'status': 'not_found'})
            with self.assertRaises(w.WorkflowError):
                client.visibility_status('A', 'Realm')
        sender.reset_mock()
        with patch.object(client, 'session', side_effect=w.WorkflowError('expired')):
            with self.assertRaises(w.WorkflowError):
                client.visibility_status('A', 'Realm')
        sender.assert_not_called()

    def test_missing_status_endpoint_fails_closed_without_retry(self):
        sender = Mock(return_value=(404, {'status': 'not_found'}))
        client = w.Client('https://receiver.invalid', 'synthetic-unused', sender=sender)
        with patch.object(client, 'session', return_value={'token': 'synthetic'}):
            with self.assertRaisesRegex(
                w.WorkflowError, r'HTTP 404.*no automatic retry'
            ):
                client.visibility_status('A', 'Realm')
        sender.assert_called_once_with(
            'https://receiver.invalid', '/visibility/status', 'synthetic',
            {'name': 'A', 'realm': 'Realm'}
        )

class VaultSafetyTests(unittest.TestCase):
    def test_existing_old_temporary_file_is_preserved(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'vault.dpapi';other=path.with_name(path.name+'.tmp')
            other.write_bytes(b'SYNTHETIC_UNRELATED_FILE')
            with patch.object(v,'_crypt',return_value=b'encrypted-only'):
                v.save_vault(path,{'synthetic':'value'})
            self.assertEqual(other.read_bytes(),b'SYNTHETIC_UNRELATED_FILE')
            self.assertEqual(len(list(Path(folder).iterdir())),2)
    def test_replace_failure_preserves_previous_vault_and_cleans_own_temp(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'vault.dpapi';path.write_bytes(b'SYNTHETIC_PREVIOUS')
            with patch.object(v,'_crypt',return_value=b'encrypted-only'),patch.object(v.os,'replace',side_effect=OSError('synthetic')):
                with self.assertRaises(OSError):v.save_vault(path,{'synthetic':'value'})
            self.assertEqual(path.read_bytes(),b'SYNTHETIC_PREVIOUS')
            self.assertEqual(list(Path(folder).iterdir()),[path])
    def test_oversized_ciphertext_rejected_before_decryption(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'vault.dpapi';path.write_bytes(b'x'*1_048_577)
            with patch.object(v,'_crypt') as crypt:
                with self.assertRaises(ValueError):v.load_vault(path)
            crypt.assert_not_called()

@unittest.skipUnless(os.name=='nt','Windows platform APIs required')
class WindowsPlatformTests(unittest.TestCase):
    def test_actual_dpapi_update_roundtrip_no_plaintext_and_corruption_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'vault.dpapi'
            first={'synthetic':'SYNTHETIC_FIRST_TOKEN'};second={'synthetic':'SYNTHETIC_SECOND_TOKEN'}
            v.save_vault(path,first);self.assertEqual(v.load_vault(path),first)
            v.save_vault(path,second);self.assertEqual(v.load_vault(path),second)
            raw=path.read_bytes()
            self.assertNotIn(b'SYNTHETIC_',raw)
            encrypted=bytearray(base64.b64decode(raw[len(v.MAGIC):]));encrypted[len(encrypted)//2]^=1
            path.write_bytes(v.MAGIC.encode()+base64.b64encode(encrypted))
            with self.assertRaises((OSError,ValueError)):v.load_vault(path)
    def test_windows_browser_controller_dispatches_exact_uri_without_opening_browser(self):
        # Verify the Windows boundary without launching a real interactive browser.
        with patch.object(os,'startfile') as start:
            self.assertTrue(webbrowser.WindowsDefault().open('https://receiver.invalid/oauth/browser?login_id=synthetic'))
        start.assert_called_once_with('https://receiver.invalid/oauth/browser?login_id=synthetic')
    def test_runtime_check_actual_dpapi_timezone_and_controller_resolution(self):
        w.check_runtime()
