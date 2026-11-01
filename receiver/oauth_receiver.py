"""Isolated receiver-owned OAuth; no schema migrations, deployment or defaults.
PKCE S256: https://discord.com/.well-known/oauth-authorization-server (2026-10-23).
"""
from contextlib import contextmanager
from dataclasses import dataclass, field
from datetime import datetime, timezone
import base64, hashlib, json, os, re, secrets, sqlite3, threading, time
from http.cookies import SimpleCookie, CookieError
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlencode, urlsplit, parse_qs
import urllib.request, urllib.error
from receiver import enrollment as e
from receiver.isolated_receiver import digest, _text
from receiver.membership import DiscordMembership, MembershipUnavailable, RESULT_MAX_AGE

AUTHORIZED_GUILD_ID = '1549012880215638086'
SCOPES = 'identify'
AUTHORIZE = 'https://discord.com/api/oauth2/authorize'
TOKEN = 'https://discord.com/api/oauth2/token'
REVOKE = 'https://discord.com/api/oauth2/token/revoke'
API = 'https://discord.com/api/v10'
MAX_HTTP_WORKERS = 32

class BoundedThreadingHTTPServer(ThreadingHTTPServer):
    """Bound open-request threads so anonymous slow clients cannot grow them forever."""
    request_queue_size=32
    def __init__(self,*args,max_workers=MAX_HTTP_WORKERS,**kwargs):
        if type(max_workers) is not int or not 1<=max_workers<=MAX_HTTP_WORKERS:
            raise ValueError('Invalid HTTP worker bound')
        self.worker_slots=threading.BoundedSemaphore(max_workers)
        super().__init__(*args,**kwargs)
    def process_request(self,request,client_address):
        if not self.worker_slots.acquire(blocking=False):
            self.shutdown_request(request)
            return
        try:
            super().process_request(request,client_address)
        except BaseException:
            self.worker_slots.release()
            raise
    def process_request_thread(self,request,client_address):
        try:
            super().process_request_thread(request,client_address)
        finally:
            self.worker_slots.release()

def systemd_credential(name):
    """Read one named secret from systemd's private credential directory."""
    if name not in ('oauth-client-secret','membership-bot-token'):
        raise ValueError('Unknown systemd credential')
    directory=Path(os.environ['CREDENTIALS_DIRECTORY'])
    if not directory.is_absolute() or directory.is_symlink() or not directory.is_dir():
        raise ValueError('Systemd credential directory is unavailable')
    path=directory/name
    if path.is_symlink() or not path.is_file():
        raise ValueError('Required systemd credential is unavailable')
    value=path.read_text(encoding='ascii')
    if not value or value != value.strip() or any(ord(c)<33 or ord(c)>126 for c in value):
        raise ValueError('Systemd credential has invalid formatting')
    return value

class Denied(Exception):
    def __init__(self, status=403, reason='unauthorized', retry_after=None):
        self.status, self.reason, self.retry_after = status, reason, retry_after

def proof(value):
    return base64.urlsafe_b64encode(hashlib.sha256(value.encode('ascii')).digest()).rstrip(b'=').decode()

def secret_text(value):
    return isinstance(value,str) and re.fullmatch(r'[A-Za-z0-9_-]{43,128}',value) is not None

def origin(value, local=False):
    p = urlsplit(value)
    if p.username or p.password or p.fragment or p.query or not p.hostname or p.scheme not in ('https','http'):
        raise ValueError('Invalid explicit receiver URL')
    if p.scheme != 'https' and not (local and p.hostname == '127.0.0.1'):
        raise ValueError('HTTPS required outside explicit loopback tests')
    _ = p.port
    return p

@dataclass(frozen=True)
class Config:
    client_id: str
    client_secret: str = field(repr=False)
    guild_id: str
    base_url: str
    redirect_uri: str
    allow_loopback_tests: bool = False
    bot_token: str | None = field(default=None,repr=False)
    def __post_init__(self):
        a,b=origin(self.base_url,self.allow_loopback_tests),origin(self.redirect_uri,self.allow_loopback_tests)
        if (a.path not in ('','/') or self.base_url.endswith('/') or
            (a.scheme,a.netloc)!=(b.scheme,b.netloc) or b.path!='/oauth/callback'):
            raise ValueError('Register exactly receiver origin + /oauth/callback')
        if not (isinstance(self.client_id,str) and isinstance(self.guild_id,str) and
                re.fullmatch(r'[1-9][0-9]{0,19}',self.client_id) and
                self.guild_id==AUTHORIZED_GUILD_ID and
                isinstance(self.client_secret,str) and self.client_secret):
            raise ValueError('Explicit application, guild and server secret required')

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None

class DiscordProvider:
    def __init__(self, config):
        self.config=config
        self.opener=urllib.request.build_opener(NoRedirect())
    def request(self,url,*,form=None,token=None):
        headers={'Accept':'application/json','User-Agent':'WoWForeverLevelTracker/0.1'}
        data=None
        if form is not None:
            data=urlencode(form).encode('ascii')
            headers['Content-Type']='application/x-www-form-urlencoded'
        if token is not None:
            headers['Authorization']='Bearer '+token
        try:
            with self.opener.open(urllib.request.Request(url,data=data,headers=headers),timeout=8) as response:
                raw=response.read(65537)
                if len(raw)>65536:
                    raise Denied(502,'discord_unavailable')
                result=json.loads(raw) if raw else {}
                if not isinstance(result,dict):
                    raise ValueError()
                return result
        except urllib.error.HTTPError as exc:
            exc.close()
            raise Denied(403,'discord_rejected') from None
        except (OSError,ValueError):
            raise Denied(502,'discord_unavailable') from None
    def exchange(self,code,verifier):
        return self.request(TOKEN,form={'grant_type':'authorization_code',
            'client_id':self.config.client_id,'client_secret':self.config.client_secret,
            'code':code,'redirect_uri':self.config.redirect_uri,'code_verifier':verifier})
    def identity(self,token):
        return self.request(API+'/users/@me',token=token)
    def revoke(self,token):
        self.request(REVOKE,form={'client_id':self.config.client_id,
            'client_secret':self.config.client_secret,'token':token})

class Service:
    """Bounded single-process transient state; restart invalidates login sessions.
    OAuth tokens are discarded/revoked after identity and membership verification.
    Character registrations and token hashes remain in the unchanged Phase 1 DB.
    """
    def __init__(self,path,config,provider=None,clock=time.monotonic,membership=None):
        self.path,self.config,self.clock=path,config,clock
        self.provider=provider or DiscordProvider(config)
        self.lock=threading.RLock()
        self.logins,self.sessions,self.rates={},{},{}
        self.membership=membership or DiscordMembership(config.guild_id,config.bot_token,clock)
        self.owner_locks=[threading.RLock() for _ in range(64)]
        self.departures={}
        self.departure_serial=0
        with e.database(path) as con:
            e.validate_schema(con)
    def require_principal(self,principal):
        if (not isinstance(principal,e.Principal) or type(principal.discord_user_id) is not int or
                type(principal.guild_id) is not int or principal.guild_id!=int(self.config.guild_id)):
            raise Denied(403,'unauthorized')

    def purge(self):
        now=self.clock()
        for mapping in (self.logins,self.sessions):
            for key in list(mapping):
                if mapping[key]['expires']<=now:
                    del mapping[key]
        for owner in list(self.departures):
            if self.departures[owner][1]<=now:
                del self.departures[owner]
        for key in list(self.rates):
            if self.rates[key][0]+60<=now:
                del self.rates[key]
    def limit(self,key,maximum):
        with self.lock:
            self.purge()
            start,count=self.rates.get(key,(self.clock(),0))
            if count>=maximum or (key not in self.rates and len(self.rates)>=2048):
                raise Denied(429,'rate_limited')
            self.rates[key]=(start,count+1)
    def start(self,data):
        poll,challenge=data.get('poll_secret'),data.get('handoff_challenge')
        if not secret_text(poll) or not secret_text(challenge):
            raise Denied(400,'invalid_request')
        self.limit('oauth-start',20)
        with self.lock:
            self.purge()
            if len(self.logins)>=1024:
                raise Denied(429,'rate_limited')
            login=secrets.token_urlsafe(32)
            self.logins[login]={'poll_hash':digest(poll),'challenge':challenge,
                'expires':self.clock()+300,'status':'new','generation':self.departure_serial}
        return {'login_id':login,'browser_url':self.config.base_url+'/oauth/browser?'+urlencode({'login_id':login})}
    def browser(self,login):
        with self.lock:
            self.purge()
            item=self.logins.get(login)
            if item is None or item['status']!='new':
                raise Denied()
            self.limit('browser:'+digest(login),2)
            cookie,state,verifier=(secrets.token_urlsafe(32) for _ in range(3))
            item.update(status='browser',cookie_hash=digest(cookie),state_hash=digest(state),verifier=verifier)
            url=AUTHORIZE+'?'+urlencode({'client_id':self.config.client_id,
                'response_type':'code','redirect_uri':self.config.redirect_uri,'scope':SCOPES,
                'state':state,'code_challenge':proof(verifier),'code_challenge_method':'S256','prompt':'consent'})
        return url,'wlt_'+login,cookie
    def callback(self,query,cookies):
        state,code=query.get('state'),query.get('code')
        if not secret_text(state):
            raise Denied()
        with self.lock:
            self.purge()
            matches=[(k,v) for k,v in self.logins.items() if v.get('state_hash') and
                     secrets.compare_digest(v['state_hash'],digest(state))]
            if len(matches)!=1:
                raise Denied()
            login,item=matches[0]
            cookie=cookies.get('wlt_'+login,'')
            if item['status']!='browser' or not secret_text(cookie) or not secrets.compare_digest(item['cookie_hash'],digest(cookie)):
                raise Denied()
            self.limit('callback:'+digest(login),2)
            item['status']='verifying'  # Atomic callback claim; handoff remains pending.
            verifier=item.pop('verifier')
            if query.get('iss','https://discord.com')!='https://discord.com' or query.get('error') or not _text(code,2048):
                item['status']='failed'
                raise Denied(403,'login_failed')
        access=None
        try:
            result=self.provider.exchange(code,verifier)
            if not isinstance(result,dict):
                raise Denied(403,'login_failed')
            access=result.get('access_token')
            if (not _text(access,2048) or not isinstance(result.get('token_type'),str) or
                    not isinstance(result.get('scope'),str) or result['token_type'].lower()!='bearer' or
                    not set(SCOPES.split()).issubset(set(result.get('scope','').split()))):
                raise Denied(403,'login_failed')
            user=self.provider.identity(access)
            if not isinstance(user,dict):
                raise Denied(403,'login_failed')
            uid=user.get('id')
            if not isinstance(uid,str) or not re.fullmatch(r'[1-9][0-9]{0,19}',uid) or user.get('bot'):
                raise Denied(403,'login_failed')
            with self.member_guard(uid):
                pass
            principal=e.Principal(int(uid),int(self.config.guild_id))
        except BaseException:
            with self.lock:
                item['status']='failed'
            raise
        finally:
            try:
                if isinstance(access,str) and access:
                    self.provider.revoke(access)
            except BaseException:
                with self.lock:
                    item['status']='failed'
                raise
        with self.lock:
            if self.clock()>=item['expires']:
                item['status']='failed'
                raise Denied(403,'login_expired')
            if self.departures.get(str(principal.discord_user_id),(0,0))[0]>item['generation']:
                item['status']='failed'
                raise Denied(403,'new_authentication_required')
            if item['status']!='verifying':
                raise Denied(403,'new_authentication_required')
            item.update(status='ready',principal=principal)
        return login
    def handoff(self,data):
        login,poll,verifier=(data.get(k) for k in ('login_id','poll_secret','handoff_verifier'))
        if not all(secret_text(v) for v in (login,poll,verifier)):
            raise Denied(400,'invalid_request')
        with self.lock:
            self.purge()
            item=self.logins.get(login)
            if (item is None or not secrets.compare_digest(item['poll_hash'],digest(poll)) or
                    not secrets.compare_digest(item['challenge'],proof(verifier))):
                raise Denied()
            self.limit('handoff:'+digest(login)+':'+digest(poll),75)
            if item['status'] in ('new','browser','verifying'):
                return 202,{'status':'pending'}
            if item['status']!='ready':
                raise Denied(403,'login_failed_or_used')
            principal=item['principal']
        self.require_principal(principal)
        with self.member_guard(str(principal.discord_user_id)):
            pass
        with self.lock:
            item=self.logins.get(login)
            if item is None or item['status']!='ready' or item.get('principal')!=principal:
                raise Denied(403,'login_failed_or_used')
            if len(self.sessions)>=1024:
                raise Denied(429,'rate_limited')
            if self.departures.get(str(item['principal'].discord_user_id),(0,0))[0]>item['generation']:
                raise Denied(403,'new_authentication_required')
            token=secrets.token_urlsafe(32)
            self.sessions[digest(token)]={'principal':principal,'expires':self.clock()+86400,'generation':item['generation']}
            item['status']='consumed'
            return 200,{'status':'authenticated','session_token':token,
                'discord_user_id':str(principal.discord_user_id),'login_id':login,'expires_in':86400}
    def local_principal(self,token):
        """Validate an issued session locally for access-reducing actions only."""
        if not secret_text(token):
            raise Denied(401)
        with self.lock:
            self.purge()
            item=self.sessions.get(digest(token))
            if not item or self.departures.get(str(item['principal'].discord_user_id),(0,0))[0]>item['generation']:
                raise Denied(401)
            self.require_principal(item['principal'])
            principal=item['principal']
        self.limit('session:'+digest(token),240)
        return principal

    def principal(self,token):
        principal=self.local_principal(token)
        # Recheck every authenticated session operation. No client identity header
        # or positive membership cache can preserve access after guild departure.
        with self.member_guard(str(principal.discord_user_id)):
            return principal
    def confirmed_departure(self,owner):
        # Called with the owner stripe held. Persist hiding/revocation in one
        # transaction, then invalidate transient auth. Never change registration,
        # claimed_by, IDs or levels. Rejoin does not undo token revocation.
        with e.database(self.path) as con:
            con.execute('BEGIN IMMEDIATE')
            e.validate_schema(con)
            owned='(c.claimed_by=? OR EXISTS (SELECT 1 FROM character_registrations r WHERE r.character_id=c.character_id AND r.original_owner=?))'
            con.execute('UPDATE characters AS c SET is_public=0 WHERE '+owned,(owner,owner))
            con.execute('UPDATE enrollment_authorizations SET expires_at=? WHERE discord_user_id=? AND used_at IS NULL',
                (datetime.now(timezone.utc).isoformat(),owner))
            con.execute('UPDATE client_tokens SET revoked_at=? WHERE revoked_at IS NULL AND EXISTS '
                '(SELECT 1 FROM characters c WHERE c.name=client_tokens.character_name AND c.realm=client_tokens.character_realm AND '+owned+')',
                (datetime.now(timezone.utc).isoformat(),owner,owner))
        with self.lock:
            self.purge()
            # Epochs need outlive every login/session; bounded to 2048 owners.
            # If full, invalidating all transient auth allows safe epoch reset.
            if owner not in self.departures and len(self.departures)>=2048:
                self.logins.clear();self.sessions.clear();self.departures.clear()
            self.departure_serial+=1
            self.departures[owner]=(self.departure_serial,self.clock()+1200)
            for key in list(self.sessions):
                if str(self.sessions[key]['principal'].discord_user_id)==owner:
                    del self.sessions[key]
            for item in self.logins.values():
                principal=item.get('principal')
                if principal and str(principal.discord_user_id)==owner:
                    item['status']='failed'

    def fresh(self,verified_at):
        if self.clock()-verified_at>=RESULT_MAX_AGE:
            raise Denied(503,'membership_unavailable',5)

    @contextmanager
    def member_guard(self,owner):
        lock=self.owner_locks[int(digest(owner)[:8],16)%len(self.owner_locks)]
        if not lock.acquire(timeout=5):
            raise Denied(503,'membership_busy',5)
        try:
            started=self.clock()
            try:member=self.membership.check(owner)
            except (MembershipUnavailable,OSError,ValueError) as error:
                raise Denied(503,'membership_unavailable',getattr(error,'retry_after',5)) from None
            if type(member) is not bool:
                raise Denied(503,'membership_unavailable',5)
            if not member:
                self.confirmed_departure(owner)
                raise Denied(403,'guild_membership_required')
            self.fresh(started)
            yield started
        finally:lock.release()

    def visibility_status(self,data,token):
        principal=self.principal(token)
        name,realm=data.get('name'),data.get('realm')
        if not _text(name) or not _text(realm):
            raise Denied(400,'invalid_request')
        owner=str(principal.discord_user_id)
        with e.database(self.path) as con:
            e.validate_schema(con)
            row=con.execute(
                'SELECT c.is_public FROM characters c '
                'JOIN character_registrations r ON r.character_id=c.character_id '
                'WHERE c.name=? AND c.realm=? AND c.claimed_by=? '
                'AND r.original_owner=? AND r.unregistered_at IS NULL',
                (name,realm,owner,owner)
            ).fetchone()
        if row is None:
            raise Denied(403,'not_owned')
        if row['is_public'] not in (0,1):
            raise Denied(409,'invalid_visibility_state')
        return 200,{'status':'visibility_status','visible':bool(row['is_public'])}

    def visibility(self,data,token):
        principal=self.local_principal(token)
        name,realm,visible=(data.get(k) for k in ('name','realm','visible'))
        if not _text(name) or not _text(realm) or type(visible) is not bool:
            raise Denied(400,'invalid_request')
        with self.member_guard(str(principal.discord_user_id)) as checked:
            return self._set_visibility(name,realm,principal,visible,checked)

    def visibility_status(self,data,token):
        """Read visibility only for an active character owned by this session."""
        principal=self.principal(token)
        name,realm=data.get('name'),data.get('realm')
        if not _text(name) or not _text(realm):
            raise Denied(400,'invalid_request')
        owner=str(principal.discord_user_id)
        uri=Path(self.path).resolve().as_uri()+'?mode=ro'
        con=sqlite3.connect(uri,uri=True,timeout=5)
        con.row_factory=sqlite3.Row
        try:
            e.validate_schema(con)
            row=con.execute(
                'SELECT c.is_public FROM characters c '
                'JOIN character_registrations r ON r.character_id=c.character_id '
                'WHERE c.name=? AND c.realm=? AND c.claimed_by=? '
                'AND r.original_owner=? AND r.unregistered_at IS NULL',
                (name,realm,owner,owner)
            ).fetchone()
        finally:
            con.close()
        if row is None:
            raise Denied(403,'not_owned')
        if row['is_public'] not in (0,1):
            raise Denied(409,'invalid_visibility_state')
        return 200,{'status':'visibility_status','visible':bool(row['is_public'])}

    def _set_visibility(self,name,realm,principal,visible,checked):
        owner=str(principal.discord_user_id)
        with e.database(self.path) as con:
            con.execute('BEGIN IMMEDIATE')
            e.validate_schema(con)
            row=con.execute('SELECT c.character_id,c.claimed_by,r.original_owner,r.unregistered_at '
                'FROM characters c JOIN character_registrations r ON r.character_id=c.character_id '
                'WHERE c.name=? AND c.realm=?',(name,realm)).fetchone()
            if (row is None or row['original_owner']!=owner or row['claimed_by']!=owner
                    or row['unregistered_at'] is not None):
                raise Denied(403,'not_owned')
            if checked is not None:self.fresh(checked)
            con.execute('UPDATE characters SET is_public=? WHERE character_id=?',
                (int(visible),row['character_id']))
            if checked is not None:self.fresh(checked)
        return 200,{'status':'visibility_updated','visible':visible}

    def character(self,data,token,action):
        name,realm=data.get('name'),data.get('realm')
        if not _text(name) or not _text(realm):
            raise Denied(400,'invalid_request')
        if action=='update':
            if not secret_text(token):raise Denied(401)
            # Authenticate locally before spending a Discord API lookup.
            with e.database(self.path) as con:
                e.validate_schema(con)
                row=con.execute('SELECT c.claimed_by,r.original_owner,r.unregistered_at '
                    'FROM client_tokens t JOIN characters c ON c.name=t.character_name AND c.realm=t.character_realm '
                    'JOIN character_registrations r ON r.character_id=c.character_id '
                    'WHERE t.token_hash=? AND t.revoked_at IS NULL AND c.name=? AND c.realm=?',
                    (digest(token),name,realm)).fetchone()
            if row is None:raise Denied(401)
            self.limit('character:'+digest(token),120)
            if row['original_owner']!=row['claimed_by'] or row['unregistered_at'] is not None:
                raise Denied(403,'not_owned')
            owner=row['original_owner']
        else:
            principal=(self.local_principal(token) if action in ('revoke','rotate')
                else self.principal(token))
            owner=str(principal.discord_user_id)
        # Logout/revocation only remove capabilities. They remain available during
        # a Discord outage after local session and ownership validation.
        if action=='revoke':return self._character(data,token,action,owner=owner)
        if action=='unregister':return self._character(data,token,action,owner=owner)
        with self.member_guard(owner) as checked:
            if action!='update':self.local_principal(token)  # Recheck session after the fresh membership lookup.
            return self._character(data,token,action,checked)

    def _character(self,data,token,action,checked=None,owner=None):
        name,realm=data.get('name'),data.get('realm')
        if not _text(name) or not _text(realm):
            raise Denied(400,'invalid_request')
        if action!='update':
            if owner is None:
                principal=self.local_principal(token) if action=='rotate' else self.principal(token)
                owner=str(principal.discord_user_id)
        else:
            if not secret_text(token):raise Denied(401)
            if type(data.get('level')) is not int or not 1<=data['level']<=60 or not _text(data.get('class')):
                raise Denied(400,'invalid_request')
        with e.database(self.path) as con:
            con.execute('BEGIN IMMEDIATE')
            e.validate_schema(con)
            if action=='update':
                bound=con.execute('SELECT character_name,character_realm FROM client_tokens WHERE token_hash=? AND revoked_at IS NULL',(digest(token),)).fetchone()
                if bound is None:
                    raise Denied(401)
                if (bound['character_name'],bound['character_realm'])!=(name,realm):
                    raise Denied(403,'wrong_character')
            row=con.execute('SELECT c.*,r.original_owner,r.unregistered_at FROM characters c '
                'LEFT JOIN character_registrations r ON r.character_id=c.character_id WHERE c.name=? AND c.realm=?',(name,realm)).fetchone()
            if (action == 'unregister' and row is not None and
                    row['original_owner'] == owner and row['claimed_by'] == owner and
                    row['unregistered_at'] is not None):
                return 200, {'status': 'unregistered', 'name': name, 'realm': realm}
            if (row is None or row['original_owner'] is None or row['unregistered_at'] is not None or
                    row['claimed_by']!=row['original_owner'] or (owner is not None and owner!=row['original_owner'])):
                raise Denied(403,'not_owned')
            if checked is not None:self.fresh(checked)
            if action=='update':
                previous=row['level']
                if previous is not None and (type(previous) is not int or not 1<=previous<=60):
                    raise Denied(409,'incompatible_stored_level')
                if previous is not None and data['level']<previous:
                    raise Denied(409,'level_regression')
                con.execute('UPDATE characters SET level=?,class_name=?,updated_at=? WHERE character_id=?',
                    (data['level'],data['class'],datetime.now(timezone.utc).isoformat(),row['character_id']))
                self.fresh(checked)
                return 200,{'status':'saved'}
            con.execute('UPDATE client_tokens SET revoked_at=? WHERE character_name=? AND character_realm=? AND revoked_at IS NULL',
                (datetime.now(timezone.utc).isoformat(),name,realm))
            if action == 'unregister':
                con.execute('UPDATE character_registrations SET unregistered_at=? WHERE character_id=?',
                            (datetime.now(timezone.utc).isoformat(), row['character_id']))
                con.execute('UPDATE characters SET is_public=0 WHERE character_id=?', (row['character_id'],))
                return 200, {'status': 'unregistered', 'name': name, 'realm': realm}
            if action=='revoke':
                return 200,{'status':'revoked'}
            new=secrets.token_urlsafe(32)
            con.execute('INSERT INTO client_tokens(token_hash,character_name,character_realm,created_at) VALUES (?,?,?,?)',
                (digest(new),name,realm,datetime.now(timezone.utc).isoformat()))
            self.fresh(checked)
            return 200,{'status':'rotated','name':name,'realm':realm,'client_token':new}
    def post(self,route,data,token=None):
        if not isinstance(data,dict):
            raise Denied(400,'invalid_request')
        if route=='/oauth/start':
            return 200,self.start(data)
        if route=='/oauth/handoff':
            return self.handoff(data)
        if route=='/visibility/status':
            return self.visibility_status(data,token)
        if route=='/visibility':
            return self.visibility(data,token)
        if route=='/visibility/status':
            return self.visibility_status(data,token)
        if route=='/oauth/logout':
            self.local_principal(token)
            with self.lock:
                self.sessions.pop(digest(token),None)
            return 200,{'status':'logged_out'}
        if route == '/registrations/unregister':
            return self.character(data, token, 'unregister')
        if route=='/enroll':
            principal=self.local_principal(token)
            self.limit('enroll:'+digest(token),20)
            if not _text(data.get('name')) or not _text(data.get('realm')):
                raise Denied(400,'invalid_request')
            with self.member_guard(str(principal.discord_user_id)) as checked:
                self.local_principal(token)
                code=e.issue_authorization(self.path,principal=principal,name=data['name'],realm=data['realm'],session_reference=digest(token))
                self.fresh(checked)
                return e.redeem(self.path,{'name':data['name'],'realm':data['realm'],
                    'code':code,'session_reference':digest(token),'purpose':'enroll'},
                    authorize=lambda:(self.local_principal(token),self.fresh(checked)))
        if route in ('/character','/credentials/rotate','/credentials/revoke'):
            return self.character(data,token,{'/character':'update','/credentials/rotate':'rotate','/credentials/revoke':'revoke'}[route])
        raise Denied(404,'not_found')

def create_handler(service):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*args):
            pass  # Never log callback query strings, credentials or user data.
        def setup(self):
            super().setup()
            self.connection.settimeout(10)
        def reply(self,status,body,headers=None,content_type='application/json'):
            payload=body.encode('utf-8') if isinstance(body,str) else json.dumps(body).encode()
            self.send_response(status)
            for k,v in {'Content-Type':content_type,'Content-Length':str(len(payload)),
                'Cache-Control':'no-store','Referrer-Policy':'no-referrer','X-Content-Type-Options':'nosniff',
                'Content-Security-Policy':"default-src 'none'; frame-ancestors 'none'",**(headers or {})}.items():
                self.send_header(k,v)
            self.end_headers()
            self.wfile.write(payload)
        def dispatch(self,method):
            try:
                if self.headers.get_all('Host',[])!=[urlsplit(service.config.base_url).netloc]:
                    raise Denied(400,'invalid_host')
                if self.headers.get('Origin') not in (None,service.config.base_url):
                    raise Denied(403,'invalid_origin')
                if method=='POST':
                    if self.headers.get('Content-Type')!='application/json' or self.headers.get('Transfer-Encoding'):
                        raise Denied(400,'invalid_request')
                    lengths=self.headers.get_all('Content-Length',[])
                    if len(lengths)!=1 or not lengths[0].isdigit() or not 0<int(lengths[0])<=16384:
                        raise Denied(400,'invalid_request')
                    data=json.loads(self.rfile.read(int(lengths[0])))
                    auth=self.headers.get_all('Authorization',[])
                    if len(auth)>1:
                        raise Denied(400,'invalid_request')
                    token=auth[0][7:] if auth and auth[0].startswith('Bearer ') else None
                    status,body=service.post(self.path,data,token)
                    return self.reply(status,body)
                parsed=urlsplit(self.path)
                if parsed.scheme or parsed.netloc or parsed.fragment:
                    raise Denied(400,'invalid_request')
                raw=parse_qs(parsed.query,keep_blank_values=True,strict_parsing=True)
                if any(len(v)!=1 for v in raw.values()):
                    raise Denied(400,'invalid_request')
                query={k:v[0] for k,v in raw.items()}
                if parsed.path=='/oauth/browser' and set(query)=={'login_id'}:
                    url,name,value=service.browser(query['login_id'])
                    secure='; Secure' if service.config.base_url.startswith('https:') else ''
                    return self.reply(302,{'status':'continue_in_browser'},{'Location':url,
                        'Set-Cookie':name+'='+value+'; HttpOnly; SameSite=Lax; Path=/oauth/callback; Max-Age=300'+secure})
                if parsed.path=='/oauth/callback':
                    cookie=SimpleCookie();cookie.load(self.headers.get('Cookie',''))
                    login=service.callback(query,{k:v.value for k,v in cookie.items()})
                    nonce=secrets.token_urlsafe(18)
                    page=callback_success_page(nonce)
                    return self.reply(200,page,{
                        'Set-Cookie':'wlt_'+login+'=; HttpOnly; SameSite=Lax; Path=/oauth/callback; Max-Age=0',
                        'Content-Security-Policy':"default-src 'none'; style-src 'nonce-"+nonce+
                            "'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'; object-src 'none'"},
                        'text/html; charset=utf-8')
                raise Denied(404,'not_found')
            except Denied as exc:
                headers={'Retry-After':str(exc.retry_after)} if exc.retry_after is not None else None
                return self.reply(exc.status,{'status':exc.reason},headers)
            except (ValueError,TypeError,UnicodeError,CookieError):
                return self.reply(400,{'status':'invalid_request'})
            except (sqlite3.Error,OSError):
                return self.reply(503,{'status':'temporarily_unavailable'})
        def do_GET(self):self.dispatch('GET')
        def do_POST(self):self.dispatch('POST')
    return Handler


def callback_success_page(nonce):
    """Return the static, self-contained browser page shown after OAuth success."""
    return '''<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="color-scheme" content="dark">
  <title>Discord authentication successful! | WoW Forever Level Tracker</title>
  <style nonce="'''+nonce+'''">
    :root { color-scheme: dark; font-family: Georgia, "Palatino Linotype", serif; background: #101214; color: #eee9dc; }
    * { box-sizing: border-box; }
    body { min-height: 100vh; margin: 0; display: grid; place-items: center; padding: 24px;
      background-color: #101214; background-image: repeating-linear-gradient(135deg, #ffffff04 0 1px, transparent 1px 9px); }
    main { width: min(100%, 560px); text-align: center; padding: clamp(32px, 8vw, 64px) clamp(24px, 7vw, 56px);
      background: #191b1b; border: 1px solid #74613b; outline: 1px solid #74613b33; outline-offset: 6px;
      box-shadow: 0 18px 60px #0009; }
    .brand { margin: 0 0 32px; color: #c6a85e; font: 600 0.76rem/1.4 system-ui, sans-serif; letter-spacing: .16em; text-transform: uppercase; }
    .success-mark { width: 54px; height: 54px; margin: 0 auto 24px; display: grid; place-items: center;
      border: 1px solid #6b956b; border-radius: 50%; color: #a4c99a; font: 28px/1 system-ui, sans-serif; }
    h1 { margin: 0; color: #f0e5c4; font-size: clamp(1.65rem, 5vw, 2.2rem); font-weight: 500; line-height: 1.2; }
    .message { margin: 20px 0 0; color: #d5d0c5; font: 1rem/1.65 system-ui, sans-serif; }
    .instruction { margin: 12px 0 0; color: #aaa69c; font: .92rem/1.6 system-ui, sans-serif; }
    @media (max-width: 420px) { body { padding: 20px; } main { padding-inline: 22px; } }
  </style>
</head>
<body>
  <main>
    <p class="brand">WoW Forever Level Tracker</p>
    <div class="success-mark" aria-hidden="true">✓</div>
    <h1>Discord authentication successful!</h1>
    <p class="message">Your Discord account has been verified.</p>
    <p class="instruction">You can now return to WoW Forever Level Tracker. This window is no longer needed. You may close this tab manually.</p>
  </main>
</body>
</html>'''


def main():
    """Explicit manual localhost development runner. Never creates/migrates a DB."""
    import argparse
    from http.server import ThreadingHTTPServer
    parser=argparse.ArgumentParser(description=main.__doc__)
    parser.add_argument('--db',required=True)
    parser.add_argument('--port',type=int,required=True)
    parser.add_argument('--loopback-test',action='store_true')
    args=parser.parse_args()
    if not 1024<=args.port<=65535:
        raise SystemExit('Explicit unprivileged port required')
    try:
        config=Config(os.environ['WLT_DISCORD_CLIENT_ID'],systemd_credential('oauth-client-secret'),
            os.environ['WLT_DISCORD_GUILD_ID'],os.environ['WLT_RECEIVER_ORIGIN'],
            os.environ['WLT_DISCORD_REDIRECT_URI'],args.loopback_test,
            systemd_credential('membership-bot-token'))
        service=Service(args.db,config)
    except (KeyError,ValueError,sqlite3.Error,OSError):
        raise SystemExit('Invalid explicit development configuration or Phase 1 database') from None
    if args.loopback_test and config.base_url!='http://127.0.0.1:'+str(args.port):
        raise SystemExit('Loopback origin must exactly match the selected listener port')
    server=BoundedThreadingHTTPServer(('127.0.0.1',args.port),create_handler(service))
    print('Isolated OAuth receiver started on loopback; no deployment performed.')
    try:server.serve_forever()
    except KeyboardInterrupt:pass
    finally:server.server_close()

if __name__=='__main__':main()
