"""Mandatory finite allowlist tests: synthetic IDs only, no real credentials."""
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from pathlib import Path
import json,os,secrets,subprocess,sys,time,unittest
from unittest.mock import Mock,patch
from urllib.parse import parse_qs,urlsplit
from receiver import enrollment as e
from receiver import oauth_receiver as o

class PilotConfigTests(unittest.TestCase):
    def config(self,value):
        return o.Config('111','SYNTHETIC_SECRET','456','http://127.0.0.1:18868',
            'http://127.0.0.1:18868/oauth/callback',True,allowed_discord_user_ids=value)
    def test_missing_malformed_duplicate_and_disable_values_fail_closed(self):
        invalid=(None,'', ' ',123,True,['123'],'*','all','off','disabled','false','0','-123','+123',
            '0123','123.0','1e3','123,123','123,','123,,999','123,999','123 999','123\n999','["123"]',
            '\u0661\u0662\u0663','18446744073709551616','9'*100)
        for value in invalid:
            with self.subTest(value=value):
                with self.assertRaises(ValueError):self.config(value)
    def test_exactly_one_explicit_canonical_numeric_allowlist_is_accepted(self):
        self.assertEqual(self.config(' \t123\n').allowed_discord_user_ids,frozenset({'123'}))
        self.assertEqual(self.config('18446744073709551615').allowed_discord_user_ids,
            frozenset({'18446744073709551615'}))
        self.assertNotIn('allowed_discord_user_ids=',repr(self.config('123')))
    def test_missing_policy_stops_entrypoint_before_database_or_listener(self):
        import tempfile
        with tempfile.TemporaryDirectory() as folder:
            credentials=Path(folder)/'credentials';credentials.mkdir()
            (credentials/'oauth-client-secret').write_text('SYNTHETIC_SECRET',encoding='ascii')
            (credentials/'membership-bot-token').write_text('SYNTHETIC_BOT_TOKEN',encoding='ascii')
            db=Path(folder)/'must-not-be-created.db'
            environment={**os.environ,'PYTHONDONTWRITEBYTECODE':'1',
                'CREDENTIALS_DIRECTORY':str(credentials),
                'WLT_DISCORD_CLIENT_ID':'111',
                'WLT_DISCORD_GUILD_ID':'456','WLT_RECEIVER_ORIGIN':'http://127.0.0.1:18868',
                'WLT_DISCORD_REDIRECT_URI':'http://127.0.0.1:18868/oauth/callback'}
            environment.pop('WLT_DISCORD_CLIENT_SECRET',None)
            environment.pop('WLT_DISCORD_BOT_TOKEN',None)
            environment.pop('WLT_ALLOWED_DISCORD_USER_IDS',None)
            result=subprocess.run([sys.executable,'-B','-m','receiver.oauth_receiver','--db',str(db),
                '--port','18868','--loopback-test'],env=environment,capture_output=True,text=True,timeout=5)
            self.assertNotEqual(result.returncode,0)
            self.assertFalse(db.exists())
            self.assertNotIn('SYNTHETIC_SECRET',result.stdout+result.stderr)
            self.assertNotIn('Traceback',result.stdout+result.stderr)

    def test_systemd_credentials_are_read_from_private_directory_only(self):
        import tempfile
        with tempfile.TemporaryDirectory() as folder:
            credentials=Path(folder)
            (credentials/'oauth-client-secret').write_text('SYNTHETIC_SECRET',encoding='ascii')
            (credentials/'membership-bot-token').write_text('SYNTHETIC_BOT_TOKEN',encoding='ascii')
            with patch.dict(os.environ,{'CREDENTIALS_DIRECTORY':folder,
                    'WLT_DISCORD_CLIENT_SECRET':'ENVIRONMENT_MUST_NOT_BE_USED'}):
                self.assertEqual(o.systemd_credential('oauth-client-secret'),'SYNTHETIC_SECRET')
                self.assertEqual(o.systemd_credential('membership-bot-token'),'SYNTHETIC_BOT_TOKEN')
                with self.assertRaises(ValueError):o.systemd_credential('unknown')

class PilotAuthorizationTests(unittest.TestCase):
    def setUp(self):
        from test_oauth_workflow import WorkflowTests
        self.h=WorkflowTests();self.h.setUp();self.addCleanup(self.h.doCleanups)
        self.session=self.h.login();self.h.client.enroll(self.h.lua(),'Druid','Realm')
        self.token=self.h.client.vault(self.h.client.characters_path)['Druid|Realm']
        self.h.membership.check.reset_mock()
    def post(self,service,route,data,token):
        try:return service.post(route,data,token)
        except o.Denied as error:return error.status,{'status':error.reason}
    def update(self,name='Druid',level=20):
        return {'name':name,'realm':'Realm','class':'DRUID','level':level,'discord_user_id':'123'}
    def seed_other(self):
        code=e.issue_authorization(self.h.path,principal=e.Principal(999,456),name='Other',realm='Realm',session_reference='synthetic')
        status,body=e.redeem(self.h.path,{'name':'Other','realm':'Realm','code':code,'session_reference':'synthetic'})
        self.assertEqual(status,200)
        with e.database(self.h.path) as con:
            con.execute("UPDATE characters SET level=19,class_name='DRUID',is_public=1 WHERE name='Other'")
        return body['client_token']
    def test_allowed_account_can_update_rotate_recover_and_logout(self):
        self.assertEqual(self.h.client.sync(self.h.lua(level=20))['sent'],1)
        self.h.client.credential('Druid','Realm')
        self.assertEqual(self.h.client.sync(self.h.lua(level=20))['sent'],1)
        self.h.client.logout()
        self.assertEqual(self.post(self.h.service,'/enroll',{'name':'New','realm':'Realm'},self.session)[0],401)
    def test_verified_disallowed_oauth_identity_is_denied_before_membership_and_handoff(self):
        data,handoff=self.h.begin();url,name,cookie=self.h.service.browser(data['login_id'])
        query=parse_qs(urlsplit(url).query);self.h.provider.expected_challenge=query['code_challenge'][0]
        self.h.provider.user='999';before=self.h.snapshot();sessions=len(self.h.service.sessions)
        with patch.object(self.h.provider,'member') as member:
            with self.assertRaises(o.Denied) as caught:
                self.h.service.callback({'state':query['state'][0],'code':'synthetic-code',
                    'discord_user_id':'123','WLT_ALLOWED_DISCORD_USER_IDS':'999','allow_all':True},{name:cookie})
            self.assertEqual((caught.exception.status,caught.exception.reason),(403,'unauthorized'))
            member.assert_not_called()
        self.assertEqual(self.h.provider.revoked[-1],'SYNTHETIC_DISCORD_ACCESS')
        with self.assertRaises(o.Denied):self.h.service.handoff(handoff)
        self.assertEqual(len(self.h.service.sessions),sessions)
        self.assertEqual(self.h.snapshot(),before)
    def test_preexisting_ready_handoff_for_disallowed_identity_never_issues_session(self):
        data,handoff=self.h.begin()
        self.h.service.logins[data['login_id']].update(status='ready',principal=e.Principal(999,456))
        before=len(self.h.service.sessions)
        with ThreadPoolExecutor(max_workers=2) as pool:
            def claim(_):
                try:return self.h.service.handoff(handoff)[0]
                except o.Denied as error:return error.status
            self.assertEqual(list(pool.map(claim,range(2))),[403,403])
        self.assertEqual(len(self.h.service.sessions),before)
    def test_stored_session_for_disallowed_or_wrong_guild_principal_is_denied(self):
        before=self.h.snapshot()
        for principal in (e.Principal(999,456),e.Principal(123,999),e.Principal(True,456)):
            token=secrets.token_urlsafe(32)
            self.h.service.sessions[o.digest(token)]={'principal':principal,'expires':time.monotonic()+60,'generation':0}
            for route in ('/enroll','/credentials/rotate','/credentials/revoke','/oauth/logout'):
                with self.subTest(principal=principal,route=route):
                    result=self.post(self.h.service,route,{'name':'Druid','realm':'Realm','discord_user_id':'123'},token)
                    self.assertEqual(result,(403,{'status':'unauthorized'}))
        self.assertEqual(self.h.snapshot(),before)
    def test_existing_character_token_is_blocked_after_explicit_policy_change(self):
        config=replace(self.h.config,allowed_discord_user_ids='999')
        service=o.Service(self.h.path,config,self.h.provider,membership=self.h.membership)
        before=self.h.snapshot()
        result=self.post(service,'/character',self.update(),self.token)
        self.assertEqual(result,(403,{'status':'unauthorized'}))
        self.h.membership.check.assert_not_called()
        self.assertEqual(self.h.snapshot(),before)
    def test_disallowed_registered_owner_cannot_be_forged_in_update_payload(self):
        token=self.seed_other();before=self.h.snapshot()
        result=self.post(self.h.service,'/character',self.update('Other'),token)
        self.assertEqual(result,(403,{'status':'unauthorized'}))
        self.h.membership.check.assert_not_called()
        self.assertEqual(self.h.snapshot(),before)
    def test_allowed_session_cannot_rotate_or_recover_disallowed_owner_credentials(self):
        self.seed_other();before=self.h.snapshot()
        for route in ('/credentials/rotate','/credentials/revoke'):
            result=self.post(self.h.service,route,{'name':'Other','realm':'Realm','owner':'123'},self.session)
            self.assertEqual(result,(403,{'status':'unauthorized'}))
        self.assertEqual(self.h.snapshot(),before)
        self.assertTrue(all(call.args==('123',) for call in self.h.membership.check.call_args_list))
    def test_forged_request_identity_does_not_change_allowed_enrollment_owner(self):
        result=self.post(self.h.service,'/enroll',{'name':'New','realm':'Realm','discord_user_id':'999',
            'guild_id':'999','allowed_discord_user_ids':'999','disable_pilot':True},self.session)
        self.assertEqual(result[0],200)
        with e.database(self.h.path) as con:
            self.assertEqual(con.execute("SELECT claimed_by FROM characters WHERE name='New'").fetchone()[0],'123')
    def test_revoked_token_cannot_bypass_policy_or_trigger_external_lookup(self):
        self.h.client.credential('Druid','Realm',True);self.h.membership.check.reset_mock()
        self.assertEqual(self.post(self.h.service,'/character',self.update(),self.token)[0],401)
        self.h.membership.check.assert_not_called()
    def test_concurrent_allowed_and_disallowed_credentials_preserve_other_owner(self):
        other=self.seed_other();registrations=self.h.snapshot()['character_registrations']
        jobs=[('Druid',level,self.token) for level in range(20,26)]+[('Other',60,other)]*6
        def update(job):
            name,level,token=job
            return name,self.post(self.h.service,'/character',self.update(name,level),token)[0]
        with ThreadPoolExecutor(max_workers=4) as pool:results=list(pool.map(update,jobs))
        self.assertTrue(all(status==403 for name,status in results if name=='Other'))
        self.assertTrue(all(status in (200,409) for name,status in results if name=='Druid'))
        with e.database(self.h.path) as con:
            self.assertEqual(con.execute("SELECT level FROM characters WHERE name='Druid'").fetchone()[0],25)
            self.assertEqual(tuple(con.execute("SELECT level,claimed_by,is_public FROM characters WHERE name='Other'").fetchone()),(19,'999',1))
            self.assertIsNone(con.execute('SELECT revoked_at FROM client_tokens WHERE token_hash=?',(o.digest(other),)).fetchone()[0])
        self.assertEqual(self.h.snapshot()['character_registrations'],registrations)
        self.assertTrue(all(call.args==('123',) for call in self.h.membership.check.call_args_list))
    def test_http_errors_do_not_disclose_configured_id_or_tokens(self):
        import browser_client as w
        self.h.select_pilot('999')
        status,body=w.send(self.h.base,'/character',self.token,self.update())
        self.assertEqual((status,body),(403,{'status':'unauthorized'}))
        response=json.dumps(body)
        for value in ('123','999',self.token,self.session,'allowed_discord_user_ids'):
            self.assertNotIn(value,response)
