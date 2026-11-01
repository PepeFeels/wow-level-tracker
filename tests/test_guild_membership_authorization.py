"""Guild membership is the sole account policy; synthetic identities only."""
from pathlib import Path
import secrets, sys, time, unittest
import socket, threading
from http.server import BaseHTTPRequestHandler
from unittest.mock import Mock
from receiver import oauth_receiver as o
sys.path.insert(0,str(Path(__file__).resolve().parent))


class GuildAuthorizationTests(unittest.TestCase):
    def setUp(self):
        from test_oauth_workflow import WorkflowTests
        self.h=WorkflowTests();self.h.setUp();self.addCleanup(self.h.doCleanups)
        self.h.provider.user='999'  # Not the historical pilot account.
        self.session=self.h.login('999')
        self.h.membership.check.reset_mock()

    def call(self,route='/oauth/logout',data=None,token=None):
        try:return self.h.service.post(route,data or {},self.session if token is None else token)
        except o.Denied as error:return error.status,{'status':error.reason}

    def test_any_verified_guild_member_can_authenticate_without_user_allowlist(self):
        self.assertEqual(self.h.service.config.guild_id,o.AUTHORIZED_GUILD_ID)
        self.assertFalse(hasattr(self.h.service.config,'allowed_discord_user_ids'))
        self.assertEqual(self.call('/enroll',{'name':'Synthetic','realm':'Test'})[0],200)
        self.assertGreaterEqual(self.h.membership.check.call_count,1)
        self.assertTrue(all(call.args==('999',) for call in self.h.membership.check.call_args_list))

    def test_receiver_rejects_a_different_configured_guild(self):
        with self.assertRaises(ValueError):
            o.Config('111','SYNTHETIC_SECRET','456','http://127.0.0.1:18868',
                'http://127.0.0.1:18868/oauth/callback',True)

    def test_nonmember_is_denied_during_oauth_before_session_issuance(self):
        self.h.membership.check.return_value=False
        data,handoff=self.h.begin();url,name,cookie=self.h.service.browser(data['login_id'])
        from urllib.parse import parse_qs,urlsplit
        query=parse_qs(urlsplit(url).query);self.h.provider.expected_challenge=query['code_challenge'][0]
        with self.assertRaises(o.Denied) as caught:
            self.h.service.callback({'state':query['state'][0],'code':'synthetic-code'},{name:cookie})
        self.assertEqual(caught.exception.status,403)
        with self.assertRaises(o.Denied):self.h.service.handoff(handoff)
        self.assertFalse(self.h.service.sessions)

    def test_departure_blocks_authenticated_api_and_invalidates_session(self):
        self.h.membership.check.return_value=False
        self.assertEqual(self.call('/enroll',{'name':'Synthetic','realm':'Test'})[0],403)
        self.assertEqual(self.call('/enroll',{'name':'Synthetic','realm':'Test'})[0],401)

    def test_discord_api_failure_fails_closed_without_session_mutation(self):
        self.h.membership.check.side_effect=o.MembershipUnavailable(8)
        before=dict(self.h.service.sessions)
        self.assertEqual(self.call('/enroll',{'name':'Synthetic','realm':'Test'})[0],503)
        self.assertEqual(self.h.service.sessions,before)

    def test_invalid_bearer_is_rejected_before_discord_lookup(self):
        self.h.membership.check.reset_mock()
        self.assertEqual(self.call(token='SYNTHETIC_INVALID_TOKEN')[0],401)
        self.h.membership.check.assert_not_called()

    def test_spoofed_request_identity_does_not_replace_session_identity(self):
        result=self.call('/enroll',{'name':'Synthetic','realm':'Test','discord_user_id':'123','guild_id':'999'})
        self.assertEqual(result[0],200)
        from receiver import enrollment as e
        with e.database(self.h.path) as con:
            self.assertEqual(con.execute("SELECT claimed_by FROM characters WHERE name='Synthetic'").fetchone()[0],'999')


class RateLimitIdentityTests(unittest.TestCase):
    def setUp(self):
        from test_oauth_workflow import WorkflowTests
        self.h=WorkflowTests();self.h.setUp();self.addCleanup(self.h.doCleanups)

    def test_proxy_headers_are_not_used_as_rate_limit_identity(self):
        import inspect
        source=inspect.getsource(o.create_handler)
        self.assertNotIn('X-Forwarded-For',source)
        self.assertNotIn("'ip:'",source)
        self.assertIn("'session:'+digest(token)",inspect.getsource(o.Service.local_principal))

    def test_unique_rate_limit_keys_have_a_fixed_cap_and_expire(self):
        for index in range(2048):self.h.service.limit('synthetic:'+str(index),1)
        with self.assertRaises(o.Denied):self.h.service.limit('attacker-new-id',1)
        self.assertLessEqual(len(self.h.service.rates),2048)
        self.h.service.rates={key:(time.monotonic()-61,count) for key,(_,count) in self.h.service.rates.items()}
        self.h.service.limit('after-expiry',1)
        self.assertEqual(self.h.service.rates,{'after-expiry':(self.h.service.rates['after-expiry'][0],1)})

    def test_invalid_browser_and_callback_ids_do_not_consume_valid_login_limits(self):
        before=dict(self.h.service.rates)
        with self.assertRaises(o.Denied):self.h.service.browser(secrets.token_urlsafe(32))
        with self.assertRaises(o.Denied):self.h.service.callback({'state':secrets.token_urlsafe(32)}, {})
        self.assertEqual(self.h.service.rates,before)

    def test_pilot_unit_delivers_only_named_private_credentials(self):
        unit=(Path(__file__).resolve().parents[1]/'deploy/pilot/wlt-oauth-receiver.service').read_text(encoding='utf-8')
        self.assertIn('LoadCredential=oauth-client-secret:/etc/wlt-level-tracker/credentials/oauth-client-secret',unit)
        self.assertIn('LoadCredential=membership-bot-token:/etc/wlt-level-tracker/credentials/membership-bot-token',unit)


class BoundedHTTPServerTests(unittest.TestCase):
    def test_excess_open_requests_are_dropped_at_fixed_worker_limit(self):
        entered=threading.Event();release=threading.Event()
        class Handler(BaseHTTPRequestHandler):
            def log_message(self,*args):pass
            def do_GET(self):
                entered.set();release.wait(3)
                self.send_response(200);self.end_headers()
                try:self.wfile.write(b'ok')
                except OSError:pass
        server=o.BoundedThreadingHTTPServer(('127.0.0.1',0),Handler,max_workers=1)
        runner=threading.Thread(target=server.serve_forever,daemon=True);runner.start()
        first=second=None
        try:
            first=socket.create_connection(server.server_address,timeout=2)
            first.sendall(b'GET / HTTP/1.0\r\nHost: localhost\r\n\r\n')
            self.assertTrue(entered.wait(2))
            second=socket.create_connection(server.server_address,timeout=2)
            second.settimeout(2)
            second.sendall(b'GET / HTTP/1.0\r\nHost: localhost\r\n\r\n')
            self.assertEqual(second.recv(1),b'')
        finally:
            release.set()
            if first:first.close()
            if second:second.close()
            server.shutdown();server.server_close();runner.join(timeout=2)
