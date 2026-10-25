"""Publish an opt-in level overview through a dedicated Discord webhook."""
import json
import os
import re
import urllib.error
import urllib.request
from urllib.parse import urlsplit

from receiver import enrollment

MAX_OVERVIEW_CHARACTERS = 25  # One Discord embed; avoid silent truncation.


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def read_public_characters(database_path):
    with enrollment.database(database_path) as con:
        enrollment.validate_schema(con)
        rows = con.execute("""SELECT c.name,c.class_name,c.level
            FROM characters c JOIN character_registrations r ON r.character_id=c.character_id
            WHERE c.is_public=1 AND r.unregistered_at IS NULL
              AND c.claimed_by=r.original_owner AND c.level BETWEEN 1 AND 60
              AND c.class_name IS NOT NULL
            ORDER BY c.level DESC,c.name COLLATE NOCASE""").fetchall()
    result=[]
    for row in rows:
        name,klass,level=row['name'],row['class_name'],row['level']
        if not isinstance(name,str) or not name.strip() or not isinstance(klass,str) or not klass.strip():
            continue
        if type(level) is not int or not 1<=level<=60:
            continue
        result.append({'name':name.strip()[:80],'class':klass.strip()[:80],'level':level})
    if len(result)>MAX_OVERVIEW_CHARACTERS:
        raise ValueError('More than 25 opted-in characters; create a reviewed paginated overview before publishing')
    return result


def webhook_endpoint(value):
    parsed=urlsplit(value or '')
    if (parsed.scheme!='https' or parsed.hostname!='discord.com' or parsed.query or parsed.fragment
            or parsed.username or parsed.password
            or not re.fullmatch(r'/api/webhooks/[0-9]{5,25}/[A-Za-z0-9_.-]{20,}',parsed.path)):
        raise ValueError('Configure a dedicated discord.com webhook URL')
    return value


def payload(characters):
    fields=[{'name':c['name'],'value':f"{c['class']} · Level {c['level']}",'inline':True}
            for c in characters]
    embed={'title':'WoW Forever Guild Levels','fields':fields}
    if not fields:
        embed['description']='No characters have opted in.'
    return {'embeds':[embed],'allowed_mentions':{'parse':[]}}


def publish(database_path, webhook_url, message_id=None):
    characters=read_public_characters(database_path)
    base=webhook_endpoint(webhook_url)
    if message_id is not None:
        if not re.fullmatch(r'[0-9]{5,25}',message_id):
            raise ValueError('Invalid overview message ID')
        url=base+'/messages/'+message_id
        method='PATCH'
    else:
        url=base+'?wait=true'
        method='POST'
    request=urllib.request.Request(url,data=json.dumps(payload(characters)).encode('utf-8'),
        headers={'Content-Type':'application/json','Accept':'application/json'},method=method)
    try:
        opener=urllib.request.build_opener(NoRedirect())
        with opener.open(request,timeout=10) as response:
            body=json.loads(response.read(65537))
    except urllib.error.HTTPError as error:
        error.close()
        raise RuntimeError('Discord webhook publish failed; no automatic retry') from None
    except (urllib.error.URLError,OSError,ValueError):
        raise RuntimeError('Discord webhook publish failed; no automatic retry') from None
    created=body.get('id') if isinstance(body,dict) else None
    if message_id is None and (not isinstance(created,str) or not re.fullmatch(r'[0-9]{5,25}',created)):
        raise RuntimeError('Discord did not confirm the overview message')
    return len(characters),created


def main():
    database_path=os.environ.get('WLT_PILOT_DATABASE')
    webhook=os.environ.get('WLT_DISCORD_WEBHOOK_URL')
    message_id=os.environ.get('WLT_DISCORD_OVERVIEW_MESSAGE_ID') or None
    if not database_path or not webhook:
        raise SystemExit('Set WLT_PILOT_DATABASE and WLT_DISCORD_WEBHOOK_URL in the private publisher environment.')
    try:
        count,created=publish(database_path,webhook,message_id)
    except (OSError,ValueError,RuntimeError):
        raise SystemExit('Overview publish failed. Check configuration and channel access; no secret was logged.') from None
    if created:
        print(f'Published {count} opted-in characters. Set WLT_DISCORD_OVERVIEW_MESSAGE_ID={created} to update this message next time.')
    else:
        print(f'Updated the existing overview with {count} opted-in characters.')


if __name__=='__main__':
    main()
