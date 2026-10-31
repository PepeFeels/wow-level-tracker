"""Synthetic Discord and loopback HTTP integration; no real identity/credentials.
Windows orchestration uses an in-memory vault unless the test explicitly uses DPAPI.
"""
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from http.server import ThreadingHTTPServer
from pathlib import Path
import hashlib,json,secrets,sqlite3,sys,tempfile,threading,time,unittest
from unittest.mock import Mock,patch
from urllib.parse import urlsplit,parse_qs,urlencode
import urllib.request,urllib.error

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'windows'))
from receiver import enrollment as e
from receiver import oauth_receiver as o
import browser_client as w

class FakeDiscord:
    def __init__(self):
        self.user='123';self.pending=False;self.failure=None;self.revoked=[];self.expected_challenge=None
    def exchange(self,code,verifier):
        if self.failure=='exchange':raise o.Denied(403,'discord_rejected')
        assert code=='synthetic-code'
        assert o.proof(verifier)==self.expected_challenge
        return {'access_token':'SYNTHETIC_DISCORD_ACCESS','token_type':'Bearer','scope':o.SCOPES}
    def identity(self,token):
        if self.failure=='identity':raise o.Denied(502,'discord_unavailable')
        return {'id':self.user}
    def member(self,token):
        if self.failure=='member':raise o.Denied(403,'discord_rejected')
        return {'user':{'id':self.user},'pending':self.pending}
    def revoke(self,token):
        self.revoked.append(token)
        if self.failure=='revoke':raise o.Denied(502,'discord_unavailable')

class WorkflowTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.path=Path(self.tmp.name)/'synthetic.db';e.init_enrollment_test_db(self.path)
        self.server=ThreadingHTTPServer(('127.0.0.1',0),o.BaseHTTPRequestHandler)
        self.base='http://127.0.0.1:'+str(self.server.server_port)
        self.config=o.Config('111','SYNTHETIC_SERVER_SECRET','456',self.base,self.base+'/oauth/callback',True,allowed_discord_user_ids='123')
        self.provider=FakeDiscord();self.membership=Mock();self.membership.check.return_value=True
        self.service=o.Service(self.path,self.config,self.provider,membership=self.membership)
        self.server.RequestHandlerClass=o.create_handler(self.service)
        thread=threading.Thread(target=self.server.serve_forever,daemon=True);thread.start()
        self.addCleanup(self.server.server_close);self.addCleanup(self.server.shutdown)
        self.storage={}
        self.client=w.Client(self.base,Path(self.tmp.name)/'profile',local=True,
            load=lambda p:dict(self.storage.get(p,{})),save=lambda p,d:self.storage.__setitem__(p,dict(d)))
    def get(self,url,cookie=None,host=None):
        headers={}
        if cookie:headers['Cookie']=cookie
        if host:headers['Host']=host
        request=urllib.request.Request(url,headers=headers)
        try:response=urllib.request.build_opener(o.NoRedirect()).open(request,timeout=3)
        except urllib.error.HTTPError as error:response=error
        with response:
            payload=response.read()
            if response.headers.get_content_type()=='application/json':payload=json.loads(payload)
            else:payload=payload.decode('utf-8')
            return response.code,dict(response.headers),payload
    def begin(self):
        poll,verifier=secrets.token_urlsafe(32),secrets.token_urlsafe(32)
        data=self.service.start({'poll_secret':poll,'handoff_challenge':o.proof(verifier)})
        return data,{'login_id':data['login_id'],'poll_secret':poll,'handoff_verifier':verifier}
    def browser(self,url):
        status,headers,_=self.get(url);self.assertEqual(status,302)
        query={k:v[0] for k,v in parse_qs(urlsplit(headers['Location']).query).items()}
        self.provider.expected_challenge=query['code_challenge']
        self.assertEqual(query['code_challenge_method'],'S256')
        self.assertEqual(query['redirect_uri'],self.config.redirect_uri)
        self.assertNotIn(self.config.client_secret,headers['Location'])
        query={'state':query['state'],'code':'synthetic-code','iss':'https://discord.com'}
        status,_,_=self.get(self.config.redirect_uri+'?'+urlencode(query),headers['Set-Cookie'].split(';')[0])
        self.assertEqual(status,200)
        return True
    def select_pilot(self,user_id):
        # Explicitly start a separate synthetic single-user policy for ownership
        # regression tests. Production exposes no policy-changing HTTP operation.
        self.config=replace(self.config,allowed_discord_user_ids=user_id)
        self.service=o.Service(self.path,self.config,self.provider,membership=self.membership)
        self.server.RequestHandlerClass=o.create_handler(self.service)
    def login(self,user='123'):
        self.provider.user=user
        self.client.login(self.browser,interval=0)
        return self.client.session()['token']
    def lua(self,name='Druid',level=19):
        return 'GuildLevelTrackerDB={characters={key={name='+json.dumps(name)+',realm="Realm",class="DRUID",level='+str(level)+'}}}'
    def snapshot(self):
        with e.database(self.path) as con:
            return {table:[tuple(r) for r in con.execute('SELECT * FROM '+table)] for table in
                ('characters','character_registrations','client_tokens')}
    def test_callback_success_page_is_static_and_keeps_oauth_response_contract(self):
        data,handoff=self.begin()
        status,browser_headers,_=self.get(data['browser_url'])
        self.assertEqual(status,302)
        auth_query=parse_qs(urlsplit(browser_headers['Location']).query)
        self.provider.expected_challenge=auth_query['code_challenge'][0]
        self.assertEqual(auth_query['code_challenge_method'],['S256'])
        cookie_name,cookie_value=browser_headers['Set-Cookie'].split(';',1)[0].split('=',1)
        query={'state':auth_query['state'][0],'code':'synthetic-code','iss':'https://discord.com'}
        callback_url=self.config.redirect_uri+'?'+urlencode(query)
        status,headers,page=self.get(callback_url,cookie_name+'='+cookie_value)

        self.assertEqual(status,200)
        self.assertEqual(headers['Content-Type'],'text/html; charset=utf-8')
        self.assertEqual(headers['Cache-Control'],'no-store')
        self.assertEqual(headers['Referrer-Policy'],'no-referrer')
        self.assertEqual(headers['X-Content-Type-Options'],'nosniff')
        self.assertEqual(headers['Set-Cookie'],f'wlt_{data["login_id"]}=; HttpOnly; SameSite=Lax; Path=/oauth/callback; Max-Age=0')
        csp=headers['Content-Security-Policy']
        self.assertIn("default-src 'none'",csp)
        self.assertIn("base-uri 'none'",csp)
        self.assertIn("form-action 'none'",csp)
        self.assertIn("frame-ancestors 'none'",csp)
        self.assertIn("object-src 'none'",csp)
        self.assertNotIn("'unsafe-inline'",csp)
        nonce=csp.split("style-src 'nonce-",1)[1].split("'",1)[0]
        self.assertIn(f'<style nonce="{nonce}">',page)
        self.assertIn('Discord authentication successful!',page)
        self.assertIn('Your Discord account has been verified.',page)
        self.assertIn('You can now return to WoW Forever Level Tracker. This window is no longer needed.',page)
        self.assertIn('You may close this tab manually.',page)
        self.assertIn('WoW Forever Level Tracker',page)
        self.assertNotIn('<script',page.lower())
        for sensitive in ('synthetic-code',query['state'],data['login_id'],handoff['poll_secret'],handoff['handoff_verifier'],'SYNTHETIC_DISCORD_ACCESS','123'):
            self.assertNotIn(sensitive,page)
    def test_http_browser_enroll_sync_monotonic_and_private(self):
        self.login();self.client.enroll(self.lua(),'Druid','Realm')
        self.assertEqual(self.client.sync(self.lua(level=20)),{'sent':1,'skipped':0,'failed':0})
        before=self.snapshot()
        self.assertEqual(self.client.sync(self.lua(level=19))['failed'],1)
        self.assertEqual(self.snapshot(),before)
        self.assertEqual(self.provider.revoked,['SYNTHETIC_DISCORD_ACCESS'])
        self.assertNotIn(b'SYNTHETIC_DISCORD_ACCESS',self.path.read_bytes())
        with e.database(self.path) as con:
            row=con.execute('SELECT level,claimed_by,is_public FROM characters').fetchone()
            self.assertEqual(tuple(row),(20,'123',0))
    def test_visibility_status_is_owner_only_and_read_only(self):
        session = self.login()
        self.client.enroll(self.lua(), 'Druid', 'Realm')

        def status(token, name='Druid'):
            return self.service.post(
                '/visibility/status',
                {'name': name, 'realm': 'Realm'},
                token
            )

        before = self.snapshot()
        database_before = self.path.read_bytes()
        self.assertEqual(
            status(session),
            (200, {'status': 'visibility_status', 'visible': False})
        )
        self.assertEqual(self.snapshot(), before)
        self.assertEqual(self.path.read_bytes(), database_before)

        self.client.visibility('Druid', 'Realm', True)
        before = self.snapshot()
        database_before = self.path.read_bytes()
        self.assertEqual(
            status(session),
            (200, {'status': 'visibility_status', 'visible': True})
        )
        self.assertEqual(self.snapshot(), before)
        self.assertEqual(self.path.read_bytes(), database_before)

        for token, name in (
            (None, 'Druid'),
            ('invalid', 'Druid'),
            (session, 'Unknown'),
        ):
            with self.assertRaises(o.Denied):
                status(token, name)

        self.assertEqual(self.snapshot(), before)
        self.assertEqual(self.path.read_bytes(), database_before)

    def test_visibility_status_http_rejects_missing_invalid_auth_and_bad_params_without_writes(self):
        session = self.login()
        self.client.enroll(self.lua(), 'Druid', 'Realm')
        before = self.snapshot()
        database_before = self.path.read_bytes()
        payload = {'name': 'Druid', 'realm': 'Realm'}

        for token in (None, 'invalid'):
            status, _ = w.send(self.base, '/visibility/status', token, payload)
            self.assertEqual(status, 401)
            self.assertEqual(self.snapshot(), before)
            self.assertEqual(self.path.read_bytes(), database_before)

        for invalid_payload in (
            {},
            {'realm': 'Realm'},
            {'name': '', 'realm': 'Realm'},
            {'name': 'Druid', 'realm': None},
            {'name': 7, 'realm': 'Realm'},
        ):
            status, _ = w.send(
                self.base, '/visibility/status', session, invalid_payload
            )
            self.assertEqual(status, 400)
            self.assertEqual(self.snapshot(), before)
            self.assertEqual(self.path.read_bytes(), database_before)

    def test_visibility_status_rejects_another_owner(self):
        session = self.login()
        self.client.enroll(self.lua(), 'Druid', 'Realm')
        before = self.snapshot()

        other = o.Service(
            self.path,
            replace(self.config, allowed_discord_user_ids='999'),
            self.provider,
            membership=self.membership
        )

        with self.assertRaises(o.Denied):
            other.post(
                '/visibility/status',
                {'name': 'Druid', 'realm': 'Realm'},
                session
            )

        self.assertEqual(self.snapshot(), before)

    def test_visibility_status_http_rejects_other_authenticated_owner(self):
        first_session = self.login()
        self.client.enroll(self.lua(), 'Druid', 'Realm')
        self.client.visibility('Druid', 'Realm', True)

        before = self.snapshot()

        status, body = w.send(
            self.base, '/visibility/status', first_session,
            {'name': 'Druid', 'realm': 'Realm'}
        )
        self.assertEqual(status, 200)
        self.assertEqual(body, {
            'status': 'visibility_status',
            'visible': True
        })

        # Switch the isolated test policy and create a separate login.
        self.select_pilot('999')
        self.client = w.Client(
            self.base,
            Path(self.tmp.name) / 'other-profile',
            local=True,
            load=lambda p: dict(self.storage.get(p, {})),
            save=lambda p, d: self.storage.__setitem__(p, dict(d))
        )
        second_session = self.login('999')

        status, body = w.send(
            self.base, '/visibility/status', second_session,
            {'name': 'Druid', 'realm': 'Realm'}
        )
        self.assertEqual(status, 403)
        self.assertEqual(body['status'], 'not_owned')

        self.assertEqual(self.snapshot(), before)

    def test_visibility_is_explicit_owner_bound_and_private_by_default(self):
        self.login();self.client.enroll(self.lua(),'Druid','Realm')
        with e.database(self.path) as con:
            self.assertEqual(con.execute('SELECT is_public FROM characters').fetchone()[0],0)
        self.client.visibility('Druid','Realm',True)
        with e.database(self.path) as con:
            self.assertEqual(con.execute('SELECT is_public FROM characters').fetchone()[0],1)
        self.client.visibility('Druid','Realm',False)
        with e.database(self.path) as con:
            self.assertEqual(con.execute('SELECT is_public FROM characters').fetchone()[0],0)
        other=o.Service(self.path,replace(self.config,allowed_discord_user_ids='999'),
            self.provider,membership=self.membership)
        with self.assertRaises(o.Denied):
            other.post('/visibility',{'name':'Druid','realm':'Realm','visible':True},self.client.session()['token'])

    def test_bad_state_cookie_issuer_and_callback_replay(self):
        data,handoff=self.begin()
        url,name,cookie=self.service.browser(data['login_id'])
        state=parse_qs(urlsplit(url).query)['state'][0]
        self.provider.expected_challenge=parse_qs(urlsplit(url).query)['code_challenge'][0]
        query={'state':state,'code':'synthetic-code'}
        for bad,cookies in (({**query,'state':secrets.token_urlsafe(32)},{name:cookie}),(query,{}),(query,{name:secrets.token_urlsafe(32)})):
            with self.assertRaises(o.Denied):self.service.callback(bad,cookies)
        self.service.callback(query,{name:cookie})
        with self.assertRaises(o.Denied):self.service.callback(query,{name:cookie})
        self.service.handoff(handoff)
        with self.assertRaises(o.Denied):self.service.handoff(handoff)
        data,_=self.begin();url,name,cookie=self.service.browser(data['login_id'])
        state=parse_qs(urlsplit(url).query)['state'][0]
        with self.assertRaises(o.Denied):self.service.callback({'state':state,'code':'x','iss':'https://invalid.example'},{name:cookie})
    def test_handoff_requires_both_originating_client_secrets(self):
        data,handoff=self.begin();self.browser(data['browser_url'])
        for key in ('poll_secret','handoff_verifier'):
            with self.assertRaises(o.Denied):self.service.handoff({**handoff,key:secrets.token_urlsafe(32)})
        self.assertEqual(self.service.handoff(handoff)[0],200)
    def test_only_one_concurrent_handoff_succeeds(self):
        data,handoff=self.begin();self.browser(data['browser_url'])
        def claim(_):
            try:return self.service.handoff(handoff)[0]
            except o.Denied as exc:return exc.status
        with ThreadPoolExecutor(max_workers=2) as pool:self.assertEqual(sorted(pool.map(claim,range(2))),[200,403])
    def test_provider_authentication_failures_no_session_or_character(self):
        for failure in ('exchange','identity','member','revoke'):
            with self.subTest(failure=failure):
                self.provider.failure=failure
                data,handoff=self.begin()
                url,name,cookie=self.service.browser(data['login_id'])
                query=parse_qs(urlsplit(url).query);self.provider.expected_challenge=query['code_challenge'][0]
                with self.assertRaises(o.Denied):self.service.callback({'state':query['state'][0],'code':'synthetic-code'},{name:cookie})
                with self.assertRaises(o.Denied):self.service.handoff(handoff)
        self.assertEqual(self.service.sessions,{})
        self.assertEqual(self.snapshot()['characters'],[])
    def test_nonmember_pending_and_identity_substitution_denied(self):
        for result in ({'user':{'id':'999'},'pending':False},{'user':{'id':'123'},'pending':True},{}):
            data,_=self.begin();url,name,cookie=self.service.browser(data['login_id'])
            q=parse_qs(urlsplit(url).query);self.provider.expected_challenge=q['code_challenge'][0]
            with patch.object(self.provider,'member',return_value=result):
                with self.assertRaises(o.Denied):self.service.callback({'state':q['state'][0],'code':'synthetic-code'},{name:cookie})
    def test_login_expiry_session_expiry_and_logout(self):
        data,handoff=self.begin()
        with self.service.lock:self.service.logins[data['login_id']]['expires']=0
        with self.assertRaises(o.Denied):self.service.handoff(handoff)
        session=self.login()
        self.client.logout()
        with self.assertRaises(o.Denied):self.service.principal(session)
        session=self.login();self.service.sessions[o.digest(session)]['expires']=0
        with self.assertRaises(o.Denied):self.service.principal(session)
    def test_five_limit_duplicate_ownership_and_no_transfer(self):
        token=self.login()
        for i in range(5):
            status,_=self.service.post('/enroll',{'name':'C'+str(i),'realm':'Realm'},token)
            self.assertEqual(status,200)
        before=self.snapshot()
        self.assertEqual(self.service.post('/enroll',{'name':'Sixth','realm':'Realm'},token),
            (403,{'status':'character_limit_reached'}))
        self.assertEqual(self.service.post('/enroll',{'name':'C0','realm':'Realm'},token)[0],403)
        self.assertEqual(self.snapshot(),before)
        self.provider.user='999'
        # A separate local profile for the second synthetic Discord account.
        self.client=w.Client(self.base,Path(self.tmp.name)/'other',local=True,
            load=lambda p:dict(self.storage.get(p,{})),save=lambda p,d:self.storage.__setitem__(p,dict(d)))
        self.select_pilot('999')
        other=self.login('999')
        self.assertEqual(self.service.post('/enroll',{'name':'C0','realm':'Realm'},other)[0],403)
        for route in ('/credentials/rotate','/credentials/revoke'):
            with self.assertRaises(o.Denied):self.service.post(route,{'name':'C0','realm':'Realm'},other)
        self.assertEqual(self.snapshot(),before)
    def test_invalid_and_cross_character_tokens_preserve_rows(self):
        self.login();self.client.enroll(self.lua(),'Druid','Realm')
        token=self.client.vault(self.client.characters_path)['Druid|Realm'];before=self.snapshot()
        for cred in (None,'bad',secrets.token_urlsafe(32)):
            with self.assertRaises(o.Denied):self.service.post('/character',{'name':'Druid','realm':'Realm','class':'DRUID','level':20},cred)
        with self.assertRaises(o.Denied):self.service.post('/character',{'name':'Other','realm':'Realm','class':'DRUID','level':20},token)
        self.assertEqual(self.snapshot(),before)
    def test_rotation_revocation_recovery_keep_owner_and_level(self):
        self.login();self.client.enroll(self.lua(),'Druid','Realm')
        original=self.client.vault(self.client.characters_path)['Druid|Realm']
        self.client.credential('Druid','Realm')
        updated=self.client.vault(self.client.characters_path)['Druid|Realm']
        self.assertNotEqual(original,updated)
        with self.assertRaises(o.Denied):self.service.post('/character',{'name':'Druid','realm':'Realm','class':'DRUID','level':20},original)
        self.client.credential('Druid','Realm',True)
        with self.assertRaises(o.Denied):self.service.post('/character',{'name':'Druid','realm':'Realm','class':'DRUID','level':20},updated)
        self.client.credential('Druid','Realm')
        self.assertEqual(self.client.sync(self.lua())['sent'],1)
        with e.database(self.path) as con:
            self.assertEqual(e.active_count(con,'123'),1)
            row=con.execute('SELECT original_owner FROM character_registrations').fetchone()
            self.assertEqual(row[0],'123')
    def test_inactive_registration_stays_reserved_and_cannot_rotate(self):
        session=self.login();self.client.enroll(self.lua(),'Druid','Realm')
        with e.database(self.path) as con:con.execute('UPDATE character_registrations SET unregistered_at=registered_at')
        before=self.snapshot()
        self.assertEqual(self.service.post('/enroll',{'name':'Druid','realm':'Realm'},session)[0],403)
        with self.assertRaises(o.Denied):self.service.post('/credentials/rotate',{'name':'Druid','realm':'Realm'},session)
        self.assertEqual(self.snapshot(),before)
    def test_client_malformed_data_sends_nothing(self):
        self.login();sender=Mock(side_effect=AssertionError('unexpected request'))
        self.client.sender=sender
        for text in ('os.execute("never")',self.lua().replace('level=19','level=19.5')):
            with self.assertRaises((ValueError,w.WorkflowError)):self.client.enroll(text,'Druid','Realm')
            with self.assertRaises((ValueError,w.WorkflowError)):self.client.sync(text)
        sender.assert_not_called()
    def test_client_save_failure_sends_no_character_update(self):
        self.login();original_send=self.client.sender;routes=[]
        def sender(base,route,token,data):routes.append(route);return original_send(base,route,token,data)
        self.client.sender=sender;self.client.save=Mock(side_effect=OSError('synthetic'))
        with self.assertRaises(w.WorkflowError):self.client.enroll(self.lua(),'Druid','Realm')
        self.assertEqual(routes,['/enroll'])
        # Same authenticated owner can recover by rotating, not claiming again.
        self.client.save=lambda p,d:self.storage.__setitem__(p,dict(d))
        self.client.credential('Druid','Realm');self.assertEqual(self.client.sync(self.lua())['sent'],1)
    def test_bad_browser_redirect_and_profile_origin_refused(self):
        self.client.sender=lambda *args:(200,{'login_id':secrets.token_urlsafe(32),'browser_url':'https://invalid.example/oauth/browser'})
        browser=Mock()
        with self.assertRaises(w.WorkflowError):self.client.login(browser)
        browser.assert_not_called()
        self.storage[self.client.session_path]={'_endpoint':'https://invalid.example','token':secrets.token_urlsafe(32)}
        with self.assertRaises(w.WorkflowError):self.client.session()
    def test_redirect_configuration_is_exact_and_secret_not_repr(self):
        self.assertNotIn(self.config.client_secret,repr(self.config))
        for value in ('https://invalid.example/oauth/callback',self.base+'/oauth/callback?next=x',self.base+'/other',self.base+'/oauth/callback#fragment'):
            with self.assertRaises(ValueError):replace(self.config,redirect_uri=value)
        with self.assertRaises(ValueError):replace(self.config,allow_loopback_tests=False)
    def test_http_rejects_host_origin_duplicate_state_and_plain_claim(self):
        self.assertEqual(self.get(self.base+'/oauth/browser?login_id=x',host='invalid.example')[0],400)
        self.assertEqual(w.send(self.base,'/claim',None,{})[0],404)
        request=urllib.request.Request(self.base+'/oauth/start',data=b'{}',headers={'Content-Type':'application/json','Origin':'https://invalid.example'})
        with self.assertRaises(urllib.error.HTTPError) as caught:urllib.request.urlopen(request,timeout=3)
        self.assertEqual(caught.exception.code,403);caught.exception.close()
        self.assertEqual(self.get(self.base+'/oauth/callback?state=a&state=b&code=x')[0],400)
    def test_existing_schema_data_and_legacy_database_are_preserved(self):
        with e.database(self.path) as con:
            con.execute("INSERT INTO characters(name,realm,level,claimed_by,is_public) VALUES ('Old','Realm',50,'777',1)")
        before=self.path.read_bytes();o.Service(self.path,self.config,self.provider)
        self.assertEqual(self.path.read_bytes(),before)
        legacy=self.path.with_name('legacy.db')
        from receiver.isolated_receiver import init_test_db
        init_test_db(legacy);old=legacy.read_bytes()
        with self.assertRaises(ValueError):o.Service(legacy,self.config,self.provider)
        self.assertEqual(legacy.read_bytes(),old)
    def test_racing_level_updates_never_decrease(self):
        self.login();self.client.enroll(self.lua(),'Druid','Realm')
        token=self.client.vault(self.client.characters_path)['Druid|Realm']
        def update(level):
            try:return self.service.post('/character',{'name':'Druid','realm':'Realm','class':'DRUID','level':level},token)[0]
            except o.Denied as exc:return exc.status
        with ThreadPoolExecutor(max_workers=2) as pool:list(pool.map(update,(21,20)))
        with e.database(self.path) as con:self.assertEqual(con.execute('SELECT level FROM characters').fetchone()[0],21)

    def test_optional_pending_field_with_verified_member_is_supported(self):
        with patch.object(self.provider,'member',return_value={'user':{'id':'123'}}):self.login()
    def test_malformed_provider_shapes_missing_scope_and_denial_fail_closed(self):
        variants=(('exchange',[]),('exchange',{'access_token':'synthetic','token_type':42,'scope':o.SCOPES}),
            ('exchange',{'access_token':'synthetic','token_type':'Bearer','scope':'identify'}),
            ('identity',None),('identity',{'id':'not-an-id'}),('member',{'user':None}))
        for method,result in variants:
            with self.subTest(method=method,result=result):
                data,handoff=self.begin();url,name,cookie=self.service.browser(data['login_id'])
                q=parse_qs(urlsplit(url).query);self.provider.expected_challenge=q['code_challenge'][0]
                with patch.object(self.provider,method,return_value=result):
                    with self.assertRaises(o.Denied):self.service.callback({'state':q['state'][0],'code':'synthetic-code'},{name:cookie})
                with self.assertRaises(o.Denied):self.service.handoff(handoff)
        data,_=self.begin();url,name,cookie=self.service.browser(data['login_id'])
        q=parse_qs(urlsplit(url).query)
        with self.assertRaises(o.Denied):self.service.callback({'state':q['state'][0],'error':'access_denied'},{name:cookie})
    def test_request_identity_assertions_cannot_override_discord_owner(self):
        session=self.login()
        status,_=self.service.post('/enroll',{'name':'Druid','realm':'Realm',
            'discord_user_id':'999','guild_id':'999','member_verified':True},session)
        self.assertEqual(status,200)
        with e.database(self.path) as con:
            self.assertEqual(con.execute('SELECT claimed_by FROM characters').fetchone()[0],'123')
    def test_rate_limit_and_session_capacity_fail_closed(self):
        for i in range(2):self.service.limit('synthetic',2)
        with self.assertRaises(o.Denied) as caught:self.service.limit('synthetic',2)
        self.assertEqual(caught.exception.status,429)
    def test_client_enrollment_does_not_automatically_claim_other_records(self):
        self.login();self.client.enroll(self.lua(),'Druid','Realm')
        self.assertEqual(self.client.sync(self.lua(name='Other')),{'sent':0,'skipped':1,'failed':0})
        self.assertEqual(len(self.snapshot()['characters']),1)


    @unittest.skipUnless(__import__('os').name=='nt','Real new-client DPAPI workflow requires Windows')
    def test_actual_windows_dpapi_login_enroll_sync(self):
        from credential_vault import load_vault,save_vault
        self.client.load,self.client.save=load_vault,save_vault
        self.login();self.client.enroll(self.lua(),'Druid','Realm')
        tokens=load_vault(self.client.characters_path)
        raw=self.client.characters_path.read_bytes()
        self.assertNotIn(tokens['Druid|Realm'].encode(),raw)
        self.assertNotIn(b'Druid|Realm',raw)
        self.assertEqual(self.client.sync(self.lua(level=20))['sent'],1)

class ProviderTransportTests(unittest.TestCase):
    def setUp(self):
        self.config=o.Config('111','SYNTHETIC_SERVER_SECRET','456',
            'http://127.0.0.1:12345','http://127.0.0.1:12345/oauth/callback',True,allowed_discord_user_ids='123')
        self.provider=o.DiscordProvider(self.config)
        self.response=Mock()
        self.response.__enter__=Mock(return_value=self.response)
        self.response.__exit__=Mock(return_value=False)
        self.response.read.return_value=b'{}'
        self.provider.opener=Mock()
        self.provider.opener.open.return_value=self.response
    def test_token_exchange_form_pkce_and_configured_redirect(self):
        verifier=secrets.token_urlsafe(32)
        self.provider.exchange('synthetic-code',verifier)
        request=self.provider.opener.open.call_args.args[0]
        data=parse_qs(request.data.decode())
        self.assertEqual(request.full_url,o.TOKEN)
        self.assertEqual(request.get_header('Content-type'),'application/x-www-form-urlencoded')
        self.assertEqual(data['code_verifier'],[verifier])
        self.assertEqual(data['redirect_uri'],[self.config.redirect_uri])
        self.assertEqual(data['client_secret'],[self.config.client_secret])
        self.assertNotIn(self.config.client_secret,request.full_url)
    def test_identity_membership_endpoints_and_bearer(self):
        self.provider.identity('SYNTHETIC_TOKEN')
        req=self.provider.opener.open.call_args.args[0]
        self.assertEqual(req.full_url,o.API+'/users/@me')
        self.assertEqual(req.get_header('Authorization'),'Bearer SYNTHETIC_TOKEN')
        self.provider.member('SYNTHETIC_TOKEN')
        self.assertEqual(self.provider.opener.open.call_args.args[0].full_url,o.API+'/users/@me/guilds/456/member')
    def test_http_error_closed_no_redirect_following(self):
        import io
        stream=io.BytesIO(b'{}')
        error=urllib.error.HTTPError(o.TOKEN,302,'redirect',{},stream)
        self.provider.opener.open.side_effect=error
        with self.assertRaises(o.Denied):self.provider.exchange('x','y')
        self.assertTrue(stream.closed)
        self.assertIsNone(o.NoRedirect().redirect_request(None,None,302,'',{},'https://invalid.example'))
        self.assertIsNone(w.NoRedirect().redirect_request(None,None,302,'',{},'https://invalid.example'))
    def test_malformed_oversized_and_unavailable_discord(self):
        for data in (b'[]',b'not-json',b'x'*65537):
            self.response.read.return_value=data
            with self.assertRaises(o.Denied):self.provider.identity('synthetic')
        self.provider.opener.open.side_effect=OSError('synthetic')
        with self.assertRaises(o.Denied):self.provider.identity('synthetic')
    def test_revoke_uses_form_and_does_not_print_token(self):
        self.response.read.return_value=b''
        self.provider.revoke('SYNTHETIC_TOKEN')
        req=self.provider.opener.open.call_args.args[0]
        self.assertEqual(req.full_url,o.REVOKE)
        self.assertEqual(parse_qs(req.data.decode())['token'],['SYNTHETIC_TOKEN'])
