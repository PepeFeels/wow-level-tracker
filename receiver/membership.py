"""Fresh server-side Discord membership lookup. No positive/stale cache or retries.
A bot credential is server-only; OAuth user tokens are never retained here.
"""
import json,math,queue,re,threading,time
import urllib.request,urllib.error

API='https://discord.com/api/v10'
SOCKET_TIMEOUT=4
RESULT_MAX_AGE=5
BODY_LIMIT=65536

class MembershipUnavailable(Exception):
    def __init__(self,retry_after=5):
        self.retry_after=bounded_retry(retry_after)

def bounded_retry(value):
    if type(value) not in (int,float) or not math.isfinite(value):return 5
    return max(1,min(60,math.ceil(value)))

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,req,fp,code,msg,headers,newurl):return None

class DiscordMembership:
    def __init__(self,guild_id,bot_token,clock=time.monotonic):
        self.guild_id,self.bot_token,self.clock=guild_id,bot_token,clock
        self.opener=urllib.request.build_opener(NoRedirect())
        self.slots=threading.BoundedSemaphore(8)

    def read_json(self,response,started):
        chunks=[];size=0
        read=getattr(response,'read1',response.read)
        while True:
            if self.clock()-started>=SOCKET_TIMEOUT:raise MembershipUnavailable()
            chunk=read(min(4096,BODY_LIMIT+1-size))
            if not isinstance(chunk,bytes):raise MembershipUnavailable()
            if not chunk:break
            size+=len(chunk)
            if size>BODY_LIMIT:raise MembershipUnavailable()
            chunks.append(chunk)
        if self.clock()-started>=SOCKET_TIMEOUT:raise MembershipUnavailable()
        data=json.loads(b''.join(chunks))
        if not isinstance(data,dict):raise MembershipUnavailable()
        return data

    def check(self,owner):
        """Wall-clock bounded caller even if DNS/HTTP does not honor its timeout.
        At most eight daemon lookups can remain in flight; excess work fails closed.
        Late results have no side effects and are never used to authorize requests.
        """
        if not self.slots.acquire(blocking=False):raise MembershipUnavailable()
        completed=queue.Queue(maxsize=1)
        def lookup():
            try:
                try:result=(True,self._check(owner))
                except Exception as error:
                    result=(False,error if isinstance(error,MembershipUnavailable) else MembershipUnavailable())
                completed.put_nowait(result)
            finally:self.slots.release()
        try:threading.Thread(target=lookup,daemon=True).start()
        except RuntimeError:
            self.slots.release();raise MembershipUnavailable() from None
        try:success,result=completed.get(timeout=SOCKET_TIMEOUT)
        except queue.Empty:raise MembershipUnavailable() from None
        if not success:raise result
        return result

    def _check(self,owner):
        """True=verified full member; False=confirmed nonmember/pending screening.
        Everything uncertain (including generic 404/401/403) raises unavailable.
        """
        if (not isinstance(self.bot_token,str) or not self.bot_token or
            any(ord(c)<33 or ord(c)>126 for c in self.bot_token) or
            not re.fullmatch(r'[1-9][0-9]{0,19}',str(owner)) or
            not re.fullmatch(r'[1-9][0-9]{0,19}',str(self.guild_id))):
            raise MembershipUnavailable()
        request=urllib.request.Request(API+'/guilds/'+self.guild_id+'/members/'+str(owner),
            headers={'Authorization':'Bot '+self.bot_token,'Accept':'application/json',
                     'User-Agent':'WoWForeverLevelTracker/0.1'})
        started=self.clock()
        try:
            try:response=self.opener.open(request,timeout=SOCKET_TIMEOUT)
            except urllib.error.HTTPError as error:response=error
            with response:
                status=response.getcode()
                body=self.read_json(response,started)
            if status==404 and type(body.get('code')) is int and body['code']==10007:
                return False  # Official Unknown Member, not Unknown Guild/missing access.
            if status==429:raise MembershipUnavailable(bounded_retry(body.get('retry_after',5)))
            if status!=200:raise MembershipUnavailable()
            user=body.get('user')
            if not isinstance(user,dict) or user.get('id')!=str(owner):raise MembershipUnavailable()
            pending=body.get('pending',False)
            if type(pending) is not bool:raise MembershipUnavailable()
            return not pending
        except (OSError,ValueError,TypeError):
            raise MembershipUnavailable() from None
