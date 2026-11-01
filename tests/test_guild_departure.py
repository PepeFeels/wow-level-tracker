"""Isolated membership enforcement: no real bot, Discord user or live database."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import io,json,secrets,threading,time,unittest
from unittest.mock import Mock,patch
from urllib.parse import parse_qs,urlsplit
import urllib.error,urllib.request
from receiver import enrollment as e
from receiver import oauth_receiver as o
from receiver.membership import DiscordMembership,MembershipUnavailable

class DepartureTests(unittest.TestCase):
    def setUp(self):
        from test_oauth_workflow import WorkflowTests
        self.h=WorkflowTests();self.h.setUp();self.addCleanup(self.h.doCleanups)
        self.session=self.h.login()
        self.h.client.enroll(self.h.lua(),'Druid','Realm')
        self.token=self.h.client.vault(self.h.client.characters_path)['Druid|Realm']
        self.h.membership.check.reset_mock()
    def call(self,route='/character',data=None,token=None):
        if data is None:data={'name':'Druid','realm':'Realm','class':'DRUID','level':20}
        try:return self.h.service.post(route,data,self.token if token is None else token)
        except o.Denied as error:return error.status,{'status':error.reason}
    def public(self):
        with e.database(self.h.path) as con:con.execute('UPDATE characters SET is_public=1')
    def test_every_update_rechecks_member_with_no_positive_cache(self):
        self.assertEqual(self.call()[0],200)
        self.assertEqual(self.call(data={'name':'Druid','realm':'Realm','class':'DRUID','level':21})[0],200)
        self.assertEqual(self.h.membership.check.call_args_list,[unittest.mock.call('123'),unittest.mock.call('123')])
    def test_departure_hides_all_owned_characters_revokes_tokens_preserves_registrations(self):
        self.h.client.enroll(self.h.lua(name='Other'),'Other','Realm');self.public()
        before=self.h.snapshot();self.h.membership.check.return_value=False
        self.assertEqual(self.call(),(403,{'status':'guild_membership_required'}))
        after=self.h.snapshot()
        self.assertEqual(after['character_registrations'],before['character_registrations'])
        with e.database(self.h.path) as con:
            self.assertEqual(con.execute('SELECT COUNT(*) FROM characters WHERE is_public!=0').fetchone()[0],0)
            self.assertEqual(con.execute('SELECT COUNT(*) FROM client_tokens WHERE revoked_at IS NULL').fetchone()[0],0)
            self.assertEqual(e.active_count(con,'123'),2)
            self.assertEqual([tuple(r) for r in con.execute('SELECT name,level,claimed_by FROM characters ORDER BY name')],
                             [('Druid',19,'123'),('Other',19,'123')])
        self.assertEqual(self.h.service.sessions,{})
        self.assertEqual(self.call()[0],401)
    def test_outage_fails_closed_without_revoking_or_hiding_and_retries_are_bounded(self):
        self.public();before=self.h.snapshot()
        self.h.membership.check.side_effect=MembershipUnavailable(9999)
        request=urllib.request.Request(self.h.base+'/character',data=json.dumps(
            {'name':'Druid','realm':'Realm','class':'DRUID','level':20}).encode(),
            headers={'Content-Type':'application/json','Authorization':'Bearer '+self.token})
        with self.assertRaises(urllib.error.HTTPError) as caught:urllib.request.urlopen(request,timeout=3)
        with caught.exception as response:
            self.assertEqual(response.code,503)
            self.assertEqual(response.headers['Retry-After'],'60')
            body=json.load(response);self.assertEqual(body,{'status':'membership_unavailable'})
        self.assertEqual(self.h.snapshot(),before)
        self.assertEqual(self.h.membership.check.call_count,1)
        self.h.membership.check.side_effect=None
        self.assertEqual(self.call()[0],200)
    def test_local_logout_remains_available_during_discord_outage(self):
        self.h.membership.check.side_effect=MembershipUnavailable(5)
        self.assertEqual(self.call('/oauth/logout',{},self.session)[0],200)
        self.h.membership.check.assert_not_called()
        self.assertEqual(self.call('/enroll',{'name':'New','realm':'Realm'},self.session)[0],401)
    def test_owner_credential_revocation_remains_available_during_discord_outage(self):
        self.h.membership.check.side_effect=MembershipUnavailable(5)
        result=self.call('/credentials/revoke',{'name':'Druid','realm':'Realm'},self.session)
        self.assertEqual(result[0],200)
        self.h.membership.check.assert_not_called()
        with e.database(self.h.path) as con:
            self.assertIsNotNone(con.execute('SELECT revoked_at FROM client_tokens WHERE token_hash=?',
                (o.digest(self.token),)).fetchone()[0])
    def test_membership_dependent_writes_still_fail_closed_during_outage(self):
        self.h.membership.check.side_effect=MembershipUnavailable(5)
        self.assertEqual(self.call('/credentials/rotate',{'name':'Druid','realm':'Realm'},self.session)[0],503)
        self.assertEqual(self.call('/registrations/unregister',{'name':'Druid','realm':'Realm'},self.session)[0],503)
    def test_rejoin_requires_fresh_same_owner_login_and_token_rotation_stays_private(self):
        self.public();self.h.membership.check.return_value=False
        self.assertEqual(self.call()[0],403)
        self.h.membership.check.return_value=True
        self.assertEqual(self.call()[0],401)
        self.assertEqual(self.call('/credentials/rotate',{'name':'Druid','realm':'Realm'},self.session)[0],401)
        self.h.login();self.h.client.credential('Druid','Realm')
        new=self.h.client.vault(self.h.client.characters_path)['Druid|Realm']
        self.assertNotEqual(new,self.token)
        self.assertEqual(self.call(token=new)[0],200)
        self.assertEqual(self.call(data={'name':'Druid','realm':'Realm','class':'DRUID','level':18},token=new)[0],409)
        with e.database(self.h.path) as con:
            row=con.execute('SELECT claimed_by,level,is_public FROM characters').fetchone()
            self.assertEqual(tuple(row),('123',20,0))
    def test_other_discord_identity_cannot_recover_reserved_character(self):
        self.h.membership.check.return_value=False;self.call();self.h.membership.check.return_value=True
        import browser_client as w
        self.h.client=w.Client(self.h.base,Path(self.h.tmp.name)/'other-profile',local=True,
            load=lambda p:dict(self.h.storage.get(p,{})),save=lambda p,d:self.h.storage.__setitem__(p,dict(d)))
        self.h.select_pilot('999')
        other=self.h.login('999');before=self.h.snapshot()
        self.assertEqual(self.call('/credentials/rotate',{'name':'Druid','realm':'Realm'},other)[0],403)
        self.assertEqual(self.call('/enroll',{'name':'Druid','realm':'Realm'},other)[0],403)
        self.assertEqual(self.h.snapshot(),before)
    def test_revoked_and_invalid_tokens_never_query_discord(self):
        self.h.client.credential('Druid','Realm',True)
        self.h.membership.check.reset_mock()
        self.assertEqual(self.call()[0],401)
        self.assertEqual(self.call(token=secrets.token_urlsafe(32))[0],401)
        self.h.membership.check.assert_not_called()
    def test_restart_cannot_resurrect_predeparture_tokens(self):
        self.h.membership.check.return_value=False;self.call()
        self.h.membership.check.return_value=True
        service=o.Service(self.h.path,self.h.config,self.h.provider,membership=self.h.membership)
        with self.assertRaises(o.Denied) as caught:
            service.post('/character',{'name':'Druid','realm':'Realm','class':'DRUID','level':20},self.token)
        self.assertEqual(caught.exception.status,401)
    def test_new_enrollment_and_rotation_are_blocked_on_departure(self):
        self.h.membership.check.return_value=False
        self.assertEqual(self.call('/enroll',{'name':'New','realm':'Realm'},self.session)[0],403)
        with e.database(self.h.path) as con:self.assertEqual(con.execute('SELECT COUNT(*) FROM characters').fetchone()[0],1)
        self.assertEqual(self.call('/credentials/rotate',{'name':'Druid','realm':'Realm'},self.session)[0],401)
    def test_concurrent_old_token_update_cannot_survive_departure_then_rejoin(self):
        entered=threading.Event();release=threading.Event();second_started=threading.Event();calls=[0]
        def check(owner):
            calls[0]+=1
            if calls[0]==1:
                entered.set();self.assertTrue(release.wait(3));return False
            return True  # Simulated rejoin before the queued request proceeds.
        self.h.membership.check.side_effect=check
        def second():second_started.set();return self.call()
        with ThreadPoolExecutor(max_workers=2) as pool:
            first=pool.submit(self.call);self.assertTrue(entered.wait(3))
            queued=pool.submit(second);self.assertTrue(second_started.wait(3));release.set()
            self.assertEqual(first.result(timeout=5)[0],403)
            self.assertEqual(queued.result(timeout=5)[0],401)
        with e.database(self.h.path) as con:self.assertEqual(con.execute('SELECT level FROM characters').fetchone()[0],19)
    def test_concurrent_member_updates_remain_monotonic(self):
        def update(level):return self.call(data={'name':'Druid','realm':'Realm','class':'DRUID','level':level})[0]
        with ThreadPoolExecutor(max_workers=2) as pool:statuses=list(pool.map(update,(21,20)))
        self.assertIn(200,statuses)
        with e.database(self.h.path) as con:self.assertEqual(con.execute('SELECT level FROM characters').fetchone()[0],21)
    def test_slow_positive_result_cannot_authorize(self):
        now=[time.monotonic()];self.h.service.clock=lambda:now[0]
        def slow(owner):now[0]+=6;return True
        self.h.membership.check.side_effect=slow
        before=self.h.snapshot()
        self.assertEqual(self.call(),(503,{'status':'membership_unavailable'}))
        self.assertEqual(self.h.snapshot(),before)
    def test_enrollment_freshness_checked_inside_transaction_and_rolls_back(self):
        now=[time.monotonic()];self.h.service.clock=lambda:now[0]
        original=e.secrets.token_urlsafe;calls=[0]
        def token(*args):
            calls[0]+=1
            value=original(*args)
            if calls[0]==2:now[0]+=6  # Expire the check after DB writes, before commit.
            return value
        before=self.h.snapshot()
        with patch.object(e.secrets,'token_urlsafe',side_effect=token):
            self.assertEqual(self.call('/enroll',{'name':'New','realm':'Realm'},self.session)[0],503)
        self.assertEqual(self.h.snapshot(),before)
    def test_predeparture_browser_auth_and_handoff_cannot_recover_after_rejoin(self):
        data,handoff=self.h.begin()
        url,name,cookie=self.h.service.browser(data['login_id'])
        query=parse_qs(urlsplit(url).query)
        self.h.provider.expected_challenge=query['code_challenge'][0]
        self.h.membership.check.return_value=False;self.call();self.h.membership.check.return_value=True
        with self.assertRaises(o.Denied) as caught:
            self.h.service.callback({'state':query['state'][0],'code':'synthetic-code'},{name:cookie})
        self.assertEqual(caught.exception.reason,'new_authentication_required')
        with self.assertRaises(o.Denied):self.h.service.handoff(handoff)
        self.h.login()  # New browser flow succeeds, with the exact original owner.
    def test_missing_bot_configuration_fails_closed_for_existing_tokens(self):
        service=o.Service(self.h.path,self.h.config,self.h.provider)
        before=self.h.snapshot()
        with self.assertRaises(o.Denied) as caught:
            service.post('/character',{'name':'Druid','realm':'Realm','class':'DRUID','level':20},self.token)
        self.assertEqual(caught.exception.status,503)
        self.assertEqual(self.h.snapshot(),before)

    def test_departure_does_not_hide_or_revoke_another_owner(self):
        other=secrets.token_urlsafe(32)
        with e.database(self.h.path) as con:
            con.execute("INSERT INTO characters(name,realm,level,claimed_by,is_public) VALUES ('Unrelated','Realm',31,'999',1)")
            cid=con.execute("SELECT character_id FROM characters WHERE name='Unrelated'").fetchone()[0]
            con.execute("INSERT INTO character_registrations VALUES (?, '999', '2026-01-01', NULL)",(cid,))
            con.execute("INSERT INTO client_tokens VALUES (?, 'Unrelated','Realm','2026-01-01',NULL)",(o.digest(other),))
        registrations=self.h.snapshot()['character_registrations']
        self.h.membership.check.return_value=False;self.assertEqual(self.call()[0],403)
        with e.database(self.h.path) as con:
            self.assertEqual(tuple(con.execute("SELECT level,claimed_by,is_public FROM characters WHERE name='Unrelated'").fetchone()),(31,'999',1))
            self.assertIsNone(con.execute('SELECT revoked_at FROM client_tokens WHERE token_hash=?',(o.digest(other),)).fetchone()[0])
        self.assertEqual(self.h.snapshot()['character_registrations'],registrations)
    def test_membership_network_wait_does_not_hold_sqlite_write_lock(self):
        import sqlite3
        entered=threading.Event();release=threading.Event()
        def check(owner):entered.set();self.assertTrue(release.wait(3));return True
        self.h.membership.check.side_effect=check
        with ThreadPoolExecutor(max_workers=1) as pool:
            future=pool.submit(self.call);self.assertTrue(entered.wait(3))
            try:
                connection=sqlite3.connect(self.h.path,timeout=0.2)
                try:connection.execute('BEGIN IMMEDIATE');connection.rollback()
                finally:connection.close()
            finally:release.set()
            self.assertEqual(future.result(timeout=5)[0],200)
    def test_ready_predeparture_handoff_is_not_reusable_after_rejoin(self):
        data,handoff=self.h.begin();self.h.browser(data['browser_url'])
        self.h.membership.check.return_value=False;self.call();self.h.membership.check.return_value=True
        with self.assertRaises(o.Denied):self.h.service.handoff(handoff)

    def test_unused_predeparture_enrollment_authorization_is_expired(self):
        code=e.issue_authorization(self.h.path,principal=e.Principal(123,int(o.AUTHORIZED_GUILD_ID)),
            name='Unclaimed',realm='Realm',session_reference='synthetic-old-session')
        self.h.membership.check.return_value=False;self.assertEqual(self.call()[0],403)
        self.h.membership.check.return_value=True
        status,body=e.redeem(self.h.path,{'name':'Unclaimed','realm':'Realm',
            'code':code,'session_reference':'synthetic-old-session'})
        self.assertEqual((status,body),(403,{'status':'claim_expired'}))
        with e.database(self.h.path) as con:
            self.assertEqual(con.execute('SELECT COUNT(*) FROM characters').fetchone()[0],1)

class MembershipTransportTests(unittest.TestCase):
    def checker(self,status,body):
        checker=DiscordMembership('456','SYNTHETIC_BOT_TOKEN')
        raw=body if isinstance(body,bytes) else json.dumps(body).encode()
        class Response(io.BytesIO):
            def getcode(self):return status
        response=Response(raw)
        checker.opener=Mock();checker.opener.open.return_value=response
        return checker,response
    def test_member_endpoint_bot_header_and_single_request_timeout(self):
        checker,_=self.checker(200,{'user':{'id':'123'},'pending':False})
        self.assertTrue(checker.check('123'))
        request=checker.opener.open.call_args.args[0]
        self.assertEqual(request.full_url,'https://discord.com/api/v10/guilds/456/members/123')
        self.assertEqual(request.get_header('Authorization'),'Bot SYNTHETIC_BOT_TOKEN')
        self.assertNotIn('SYNTHETIC_BOT_TOKEN',request.full_url)
        self.assertEqual(checker.opener.open.call_args.kwargs['timeout'],4)
        self.assertEqual(checker.opener.open.call_count,1)
    def test_only_unknown_member_404_is_confirmed_departure(self):
        checker,response=self.checker(404,{'code':10007})
        self.assertFalse(checker.check('123'));self.assertTrue(response.closed)
        for status,body in ((404,{'code':10004}),(404,{}),(403,{'code':10007}),
            (401,{}),(500,{}),(302,{}),(200,{'user':{'id':'999'}}),(200,{}),
            (200,{'user':{'id':'123'},'pending':'false'}),(200,b'not-json'),(200,b'[]'),(200,b'x'*65537)):
            with self.subTest(status=status,body=str(body)[:60]):
                checker,response=self.checker(status,body)
                with self.assertRaises(MembershipUnavailable):checker.check('123')
                self.assertTrue(response.closed)
    def test_pending_is_denied_and_optional_pending_is_supported(self):
        checker,_=self.checker(200,{'user':{'id':'123'},'pending':True})
        self.assertFalse(checker.check('123'))
        checker,_=self.checker(200,{'user':{'id':'123'}})
        self.assertTrue(checker.check('123'))
    def test_rate_limit_has_bounded_retry_after_no_retry_and_closes_http_error(self):
        checker=DiscordMembership('456','SYNTHETIC_BOT_TOKEN')
        checker.opener=Mock();stream=io.BytesIO(b'{"retry_after":9999}')
        checker.opener.open.side_effect=urllib.error.HTTPError('https://discord.com/api/v10/guilds/456/members/123',429,'limited',{},stream)
        with self.assertRaises(MembershipUnavailable) as caught:checker.check('123')
        self.assertEqual(caught.exception.retry_after,60)
        self.assertTrue(stream.closed);self.assertEqual(checker.opener.open.call_count,1)
    def test_network_outage_and_missing_credential_are_not_departure(self):
        checker=DiscordMembership('456','SYNTHETIC_BOT_TOKEN');checker.opener=Mock()
        checker.opener.open.side_effect=TimeoutError('synthetic')
        with self.assertRaises(MembershipUnavailable):checker.check('123')
        missing=DiscordMembership('456',None);missing.opener=Mock()
        with self.assertRaises(MembershipUnavailable):missing.check('123')
        missing.opener.open.assert_not_called()
    def test_slow_body_is_rejected(self):
        checker,_=self.checker(200,{'user':{'id':'123'}})
        ticks=iter((0,5));checker.clock=lambda:next(ticks)
        with self.assertRaises(MembershipUnavailable):checker.check('123')

    def test_wall_clock_timeout_and_bounded_workers_discard_late_success(self):
        checker=DiscordMembership('456','SYNTHETIC_BOT_TOKEN')
        checker.slots=threading.BoundedSemaphore(1)
        entered=threading.Event();release=threading.Event()
        def slow(owner):entered.set();release.wait(3);return True
        checker._check=Mock(side_effect=slow)
        try:
            with patch('receiver.membership.SOCKET_TIMEOUT',0.05):
                before=time.monotonic()
                with self.assertRaises(MembershipUnavailable):checker.check('123')
                self.assertLess(time.monotonic()-before,1)
                self.assertTrue(entered.is_set())
                with self.assertRaises(MembershipUnavailable):checker.check('123')
                self.assertEqual(checker._check.call_count,1)
        finally:release.set()
