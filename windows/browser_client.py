"""Explicit isolated receiver-owned browser login CLI. No embedded Discord secret.
Use --help. No legacy /claim fallback, automatic enrollment or auto-start install.
"""
import argparse
import base64
import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import time
import sys
from urllib.parse import urlsplit, parse_qs
import urllib.request, urllib.error
import webbrowser
from email.utils import parsedate_to_datetime
from credential_vault import load_vault, save_vault
from profile_paths import build7_profile_path
from install_selection import SelectionError, resolve_from_environment
from savedvariables import read_file, read_database, characters_from_database, valid_text

class WorkflowError(Exception):pass

class RequestError(WorkflowError):
    def __init__(self, message, status):
        super().__init__(message)
        self.status = status
        self.permanent = status in (400, 401, 403, 404, 409)

def announce(message):
    if sys.stdout is not None:
        try:print(message)
        except OSError:pass

def secure_text(value):
    return isinstance(value,str) and re.fullmatch(r'[A-Za-z0-9_-]{43,128}',value) is not None

def endpoint(value,local=False):
    p=urlsplit(value)
    if (p.username or p.password or not p.hostname or p.query or p.fragment or p.path not in ('','/')
            or value.endswith('/') or p.scheme not in ('https','http')):
        raise WorkflowError('Invalid receiver origin')
    if p.scheme!='https' and not (local and p.hostname=='127.0.0.1'):
        raise WorkflowError('HTTPS required except explicit loopback tests')
    try:_=p.port
    except ValueError:raise WorkflowError('Invalid receiver port') from None
    return value

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,req,fp,code,msg,headers,newurl):return None

class ReceiverBody(dict):
    retry_after = 0

def retry_seconds(value):
    if not isinstance(value, str) or len(value) > 128:
        return 0
    try:
        if value.isdecimal():
            return min(int(value), 2**31 - 1)
        return max(0, parsedate_to_datetime(value).timestamp() - time.time())
    except (ValueError, TypeError, OverflowError):
        return 0

def send(base,route,token,data):
    deadline = time.monotonic() + 30
    headers={'Content-Type':'application/json','Accept':'application/json'}
    if token is not None:headers['Authorization']='Bearer '+token
    request=urllib.request.Request(base+route,data=json.dumps(data).encode(),headers=headers)
    opener=urllib.request.build_opener(NoRedirect())
    try:
        response=opener.open(request,timeout=10)
    except urllib.error.HTTPError as error:
        response=error
    except OSError:raise WorkflowError('Receiver connection failed; no automatic retry') from None
    try:
        with response:
            chunks, size = [], 0
            while True:
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    raise WorkflowError('Receiver request timed out')
                sock = getattr(getattr(getattr(response, 'fp', None), 'raw', None), '_sock', None)
                if sock is not None:
                    sock.settimeout(min(10, remaining))
                chunk = response.read1(min(8192, 65537 - size))
                if not chunk:
                    break
                chunks.append(chunk)
                size += len(chunk)
                if size > 65536:
                    raise WorkflowError('Receiver response too large')
            raw = b''.join(chunks)
            body=json.loads(raw)
            if not isinstance(body,dict):raise WorkflowError('Invalid receiver response')
            body = ReceiverBody(body)
            body.retry_after = retry_seconds(response.headers.get('Retry-After'))
            return response.code,body
    except (OSError,ValueError):raise WorkflowError('Invalid receiver response') from None

class Client:
    def __init__(self,base,folder,*,local=False,sender=send,load=load_vault,save=save_vault):
        self.base=endpoint(base,local)
        self.folder=Path(folder)
        self.sender,self.load,self.save=sender,load,save
        self.session_path=self.folder/'oauth_session.dpapi'
        self.characters_path=self.folder/'oauth_characters.dpapi'
        self.synced_records={}
        self.rejected_records={}
        self.retry_not_before = 0
    def vault(self,path):
        try:data=self.load(path)
        except (OSError,ValueError,RuntimeError):raise WorkflowError('Cannot read encrypted profile') from None
        if data and data.get('_endpoint')!=self.base:
            raise WorkflowError('Profile belongs to another receiver; use a separate profile')
        return data
    def persist(self,path,data):
        try:self.save(path,{'_endpoint':self.base,**data})
        except (OSError,ValueError,RuntimeError):raise WorkflowError('Cannot save encrypted profile; stop and sign in again if needed') from None
    def request(self,route,token,data,expected):
        if time.monotonic() < self.retry_not_before:
            raise WorkflowError('Receiver requested a pause; waiting before retry')
        status,body=self.sender(self.base,route,token,data)
        if status in (429, 503):
            delay = getattr(body, 'retry_after', 0)
            if type(delay) in (int, float) and delay > 0:
                self.retry_not_before = time.monotonic() + delay
        if status!=200 or body.get('status')!=expected:
            # Map only known, non-sensitive receiver statuses to actionable advice.
            messages={
                'character_limit_reached':'The Discord account already has five enrolled characters.',
                'guild_membership_required':'The signed-in account is not an active member of this guild.',
                'membership_unavailable':'Discord membership could not be checked; try again later.',
                'level_regression':'The saved level is below the server snapshot; no data was changed.',
                'already_claimed':'This character name and realm are already reserved.',
                'not_owned':'This character is not enrolled by the signed-in account.',
                'wrong_character':'This credential belongs to a different character.',
                'login_expired':'The login expired; sign in again.',
                'unauthorized':'Discord authorization was denied for this account.',
            }
            detail=messages.get(body.get('status'))
            if detail: raise RequestError(detail, status)
            raise RequestError('Request rejected (HTTP '+str(status)+'); no automatic retry', status)
        return body
    def session(self):
        data=self.vault(self.session_path)
        if not secure_text(data.get('token')):
            raise WorkflowError('Sign in first')
        try:expires=float(data.get('expires','0'))
        except ValueError:raise WorkflowError('Sign in again') from None
        if expires<=time.time():raise WorkflowError('Login expired; sign in again')
        return data
    def login(self,open_browser=None,timeout=300,interval=1):
        poll,verifier=secrets.token_urlsafe(32),secrets.token_urlsafe(32)
        challenge=base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).rstrip(b'=').decode()
        status,start=self.sender(self.base,'/oauth/start',None,{'poll_secret':poll,'handoff_challenge':challenge})
        login,url=start.get('login_id'),start.get('browser_url')
        if status!=200 or not secure_text(login) or not isinstance(url,str):
            raise WorkflowError('Cannot start login')
        p,b=urlsplit(url),urlsplit(self.base)
        if ((p.scheme,p.netloc)!=(b.scheme,b.netloc) or p.path!='/oauth/browser' or p.fragment
                or parse_qs(p.query)!={'login_id':[login]}):
            raise WorkflowError('Unexpected browser redirect refused')
        try:
            opened=(open_browser or webbrowser.open)(url)
        except (OSError,webbrowser.Error):
            raise WorkflowError('Browser could not be opened') from None
        if not opened:raise WorkflowError('Browser could not be opened')
        deadline=time.monotonic()+min(timeout,300)
        while time.monotonic()<deadline:
            status,body=self.sender(self.base,'/oauth/handoff',None,{'login_id':login,
                'poll_secret':poll,'handoff_verifier':verifier})
            if status==202 and body.get('status')=='pending':
                time.sleep(interval);continue
            if (status!=200 or body.get('status')!='authenticated' or body.get('login_id')!=login
                    or not secure_text(body.get('session_token')) or type(body.get('expires_in')) is not int
                    or not 1<=body['expires_in']<=86400 or not isinstance(body.get('discord_user_id'),str)
                    or not body['discord_user_id'].isdecimal()):
                raise WorkflowError('Login denied or expired')
            chars=self.vault(self.characters_path)
            if chars.get('_user') not in (None,body['discord_user_id']):
                raise WorkflowError('Another Discord account owns this profile; use a separate profile')
            self.persist(self.session_path,{'token':body['session_token'],'_user':body['discord_user_id'],
                'expires':str(time.time()+body['expires_in'])})
            return body['discord_user_id']
        raise WorkflowError('Login timed out; start a new login')
    def records(self,text):
        records=characters_from_database(read_database(text))
        if not records:raise WorkflowError('No valid character records')
        return records
    def store_token(self,body,session,name,realm):
        if body.get('name')!=name or body.get('realm')!=realm or not secure_text(body.get('client_token')):
            raise WorkflowError('Invalid character credential response')
        chars=self.vault(self.characters_path)
        if chars.get('_user') not in (None,session['_user']):raise WorkflowError('Profile account mismatch')
        chars.update({'_user':session['_user'],name+'|'+realm:body['client_token']})
        self.persist(self.characters_path,chars)
    def enroll(self,text,name,realm):
        records=self.records(text)  # Validate entire file before reading credentials/network.
        record=next((c for c in records if (c['name'],c['realm'])==(name,realm)),None)
        if record is None:raise WorkflowError('Selected character is absent')
        session=self.session()
        body=self.request('/enroll',session['token'],{'name':name,'realm':realm},'claimed')
        self.store_token(body,session,name,realm)  # Persist first; no update on storage failure.
        return self.request('/character',body['client_token'],record,'saved')
    def sync(self,text,*,skip_unchanged=False):
        records=self.records(text)
        chars=self.vault(self.characters_path)
        counts={'sent':0,'skipped':0,'failed':0}
        for record in records:
            token=chars.get(record['name']+'|'+record['realm'])
            if not token:counts['skipped']+=1;continue
            if not secure_text(token):raise WorkflowError('Invalid stored credential')
            key=record['name']+'|'+record['realm']
            fingerprint=hashlib.sha256((token+json.dumps(record,sort_keys=True)).encode()).hexdigest()
            token_stamp = hashlib.sha256(token.encode()).hexdigest()
            if self.rejected_records.get(key) in (('token', token_stamp), ('snapshot', fingerprint)):
                counts['failed'] += 1
                continue
            if skip_unchanged and self.synced_records.get(key)==fingerprint:
                counts['skipped']+=1;continue
            try:
                self.request('/character',token,record,'saved');counts['sent']+=1
                self.synced_records[key]=fingerprint
            except RequestError as error:
                if error.permanent:
                    self.rejected_records[key] = ('token', token_stamp) if error.status in (401, 403) else ('snapshot', fingerprint)
                counts['failed'] += 1
            except WorkflowError:counts['failed']+=1
        return counts
    def credential(self,name,realm,revoke=False):
        if not valid_text(name) or not valid_text(realm):raise WorkflowError('Invalid identity')
        session=self.session()
        body=self.request('/credentials/'+('revoke' if revoke else 'rotate'),session['token'],
            {'name':name,'realm':realm},'revoked' if revoke else 'rotated')
        if not revoke:
            self.store_token(body,session,name,realm)
        else:
            chars=self.vault(self.characters_path)
            if chars.get('_user') not in (None,session['_user']):raise WorkflowError('Profile account mismatch')
            chars.pop(name+'|'+realm,None)
            self.persist(self.characters_path,chars)
    def visibility(self,name,realm,visible):
        if type(visible) is not bool or not valid_text(name) or not valid_text(realm):
            raise WorkflowError('Invalid character visibility request')
        session=self.session()
        body=self.request('/visibility',session['token'],
            {'name':name,'realm':realm,'visible':visible},'visibility_updated')
        if body.get('visible') is not visible:
            raise WorkflowError('Receiver returned an invalid visibility response')

    def unregister(self, name, realm):
        """Additive staging API. Old receivers reject it; never fall back to delete/revoke."""
        if not valid_text(name) or not valid_text(realm):
            raise WorkflowError('Invalid character identity')
        session = self.session()
        chars = self.vault(self.characters_path)
        if chars.get('_user') not in (None, session['_user']):
            raise WorkflowError('Profile account mismatch')
        body = self.request('/registrations/unregister', session['token'],
                            {'name': name, 'realm': realm}, 'unregistered')
        if body.get('name') != name or body.get('realm') != realm:
            raise WorkflowError('Unregistration not acknowledged for this character')
        chars.pop(name + '|' + realm, None)
        self.persist(self.characters_path, chars)
        self.synced_records.pop(name + '|' + realm, None)

    def visibility_status(self,name,realm):
        if not valid_text(name) or not valid_text(realm):
            raise WorkflowError('Invalid character visibility request')
        session=self.session()
        body=self.request('/visibility/status',session['token'],
            {'name':name,'realm':realm},'visibility_status')
        if type(body.get('visible')) is not bool:
            raise WorkflowError('Receiver returned an invalid visibility status')
        return body['visible']

    def logout(self):
        data=self.vault(self.session_path)
        try:
            if secure_text(data.get('token')):
                status,body=self.sender(self.base,'/oauth/logout',data['token'],{})
                if status!=401 and (status!=200 or body.get('status')!='logged_out'):
                    raise WorkflowError('Remote logout unconfirmed; session will expire')
        finally:
            # Clear local login even when expired/offline; character tokens are separate.
            self.persist(self.session_path,{})

def check_runtime():
    """Network-free frozen Windows smoke check; only disposable synthetic data."""
    import tempfile
    from zoneinfo import ZoneInfo
    if os.name != 'nt':raise WorkflowError('Windows runtime required')
    ZoneInfo('Europe/Stockholm')
    webbrowser.get()  # Resolve the controller; do not open a browser.
    with tempfile.TemporaryDirectory() as folder:
        path=Path(folder)/'synthetic.dpapi'
        data={'synthetic':'WLT_RUNTIME_TEST_ONLY'}
        save_vault(path,data)
        if load_vault(path)!=data or b'WLT_RUNTIME_TEST_ONLY' in path.read_bytes():
            raise WorkflowError('DPAPI smoke check failed')
        from credential_manager import CredentialStore, NativeCredentials, target
        native = NativeCredentials()
        store = CredentialStore(native)
        credential_path = Path(folder) / 'oauth_session.dpapi'
        try:
            store.save(credential_path, {'synthetic': 'SYNTHETIC_FROZEN_CREDENTIAL_CHECK'})
            if (store.load(credential_path) != {'synthetic': 'SYNTHETIC_FROZEN_CREDENTIAL_CHECK'} or
                    credential_path.exists()):
                raise WorkflowError('Credential Manager smoke check failed')
        finally:
            native.delete(target(credential_path))


def main():
    import sys
    if sys.argv[1:]==['--check-runtime']:
        try:check_runtime()
        except (WorkflowError,OSError,ValueError,RuntimeError,webbrowser.Error):
            raise SystemExit('Windows runtime check failed') from None
        announce('Windows DPAPI, Credential Manager, timezone data and browser-controller resolution passed.')
        return
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--api',required=True,help='Explicit receiver origin; no default')
    parser.add_argument('--profile',type=Path,default=build7_profile_path())
    parser.add_argument('--loopback-test',action='store_true',help='Allow HTTP 127.0.0.1 only')
    sub=parser.add_subparsers(dest='action',required=True)
    sub.add_parser('login');sub.add_parser('logout')
    sub.add_parser('sync').add_argument('--file',type=Path)
    for action in ('enroll','rotate','revoke'):
        item=sub.add_parser(action)
        item.add_argument('--name',required=True);item.add_argument('--realm',required=True)
        if action=='enroll':item.add_argument('--file',type=Path)
    args=parser.parse_args()
    client=Client(args.api,args.profile,local=args.loopback_test)
    args.profile.mkdir(parents=True,exist_ok=True)
    lock=args.profile/'oauth-client.lock'
    try:
        stream=lock.open('x')
    except FileExistsError:raise SystemExit('Another operation or stale lock exists; stop and inspect locally')
    try:
        with stream:
            if args.action=='login':client.login();announce('Discord sign-in completed.')
            elif args.action=='logout':client.logout();announce('Login session revoked. Character credentials remain active.')
            elif args.action in ('rotate','revoke'):
                client.credential(args.name,args.realm,args.action=='revoke');announce('Character credential operation completed.')
            else:
                text=read_file(args.file or resolve_from_environment())
                if args.action=='enroll':client.enroll(text,args.name,args.realm);announce('Character enrolled and snapshot saved.')
                else:
                    result=client.sync(text);announce('Sync result: '+str(result))
                    if result['failed']:raise WorkflowError('Some updates failed; no automatic retry')
    except SelectionError as error:
        raise SystemExit(str(error)) from None
    except (WorkflowError,ValueError,OSError,RuntimeError):
        raise SystemExit('Operation failed. No automatic retry; retain backups and use login/rotation for recovery.') from None
    finally:lock.unlink()

if __name__=='__main__':main()
