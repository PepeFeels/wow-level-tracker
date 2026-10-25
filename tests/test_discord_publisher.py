import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock,patch
from receiver import enrollment as e
from panel import publish_discord as publisher

class PublisherTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.db=Path(self.temp.name)/'pilot.db';e.init_enrollment_test_db(self.db)
        code=e.issue_authorization(self.db,principal=e.Principal(123,456),name='Character1',
            realm='Realm1',session_reference='synthetic-session')
        status,body=e.redeem(self.db,{'name':'Character1','realm':'Realm1','code':code,
            'session_reference':'synthetic-session'})
        self.assertEqual(status,200)
        with e.database(self.db) as con:
            con.execute("UPDATE characters SET class_name='MAGE',level=12 WHERE name='Character1'")
        self.webhook='https://discord.com/api/webhooks/123456789012345678/'+('x'*30)

    def test_private_by_default_and_public_payload_contains_only_character_fields(self):
        self.assertEqual(publisher.read_public_characters(self.db),[])
        with e.database(self.db) as con:
            con.execute('UPDATE characters SET is_public=1')
        rows=publisher.read_public_characters(self.db)
        self.assertEqual(rows,[{'name':'Character1','class':'MAGE','level':12}])
        body=publisher.payload(rows)
        self.assertEqual(set(body),{'embeds','allowed_mentions'})
        self.assertEqual(body['embeds'][0]['fields'],[
            {'name':'Character1','value':'MAGE · Level 12','inline':True}])
        self.assertNotIn('discord_user_id',json.dumps(body))

    def test_new_message_then_update_existing_message(self):
        response=Mock();response.__enter__=Mock(return_value=response);response.__exit__=Mock(return_value=False)
        response.read.return_value=json.dumps({'id':'12345678901234567'}).encode()
        with patch.object(publisher.urllib.request,'build_opener') as build:
            opener=build.return_value;opener.open.return_value=response
            count,message=publisher.publish(self.db,self.webhook)
        self.assertEqual((count,message),(0,'12345678901234567'))
        request=opener.open.call_args.args[0]
        self.assertEqual(request.get_method(),'POST')
        self.assertTrue(request.full_url.endswith('?wait=true'))
        with patch.object(publisher.urllib.request,'build_opener') as build:
            opener=build.return_value;opener.open.return_value=response
            count,message=publisher.publish(self.db,self.webhook,'12345678901234567')
        self.assertEqual((count,message),(0,'12345678901234567'))
        self.assertEqual(opener.open.call_args.args[0].get_method(),'PATCH')

    def test_webhook_redirect_is_not_followed(self):
        with patch.object(publisher.urllib.request,'urlopen',side_effect=AssertionError('unsafe default transport')) as old:
            with patch.object(publisher.urllib.request,'build_opener') as build:
                opener=build.return_value
                opener.open.side_effect=__import__('urllib.error').error.URLError('redirect blocked')
                with self.assertRaises(RuntimeError):publisher.publish(self.db,self.webhook)
                opener.open.assert_called_once()
            old.assert_not_called()

    def test_webhook_destination_is_narrowly_validated(self):
        for url in ('http://discord.com/api/webhooks/123456789/secretsecretsecretsecret',
                    'https://evil.example/api/webhooks/123456789/secretsecretsecretsecret',
                    'https://discord.com/api/webhooks/123456789/secretsecretsecretsecret?x=y'):
            with self.subTest(url=url),self.assertRaises(ValueError):publisher.webhook_endpoint(url)

if __name__=='__main__':unittest.main()
