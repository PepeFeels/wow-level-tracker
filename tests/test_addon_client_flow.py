"""Execute the actual addon in Lua and feed its output to the isolated client/API."""
from pathlib import Path
import os,subprocess,unittest
from unittest.mock import Mock

ROOT=Path(__file__).resolve().parents[1]

@unittest.skipUnless(os.environ.get('WLT_TEST_LUA'),'Explicit trusted synthetic Lua runtime required')
class AddonClientFlow(unittest.TestCase):
    def test_actual_addon_snapshot_two_characters_enrollment_sync_and_duplicate_refusal(self):
        from test_oauth_workflow import WorkflowTests
        from receiver import enrollment as e
        helper=WorkflowTests();helper.setUp();self.addCleanup(helper.doCleanups)
        lua=os.environ['WLT_TEST_LUA']
        result=subprocess.run([lua,str(ROOT/'tests/addon_beta_harness.lua'),
            str(ROOT/'addon/GuildLevelTracker/Tracker.lua'),'normal'],
            capture_output=True,text=True,encoding='utf-8',check=True,timeout=10)
        helper.login()
        text=result.stdout
        helper.client.enroll(text,'Druid','Test-Realm')
        helper.client.enroll(text,'\u00c9owyn','R\u00eaalm')
        self.assertEqual(helper.client.sync(text),{'sent':2,'skipped':0,'failed':0})
        with e.database(helper.path) as con:
            rows=[tuple(r) for r in con.execute('SELECT name,realm,class_name,level,claimed_by,is_public FROM characters ORDER BY name')]
            self.assertEqual(rows,[('Druid','Test-Realm','DRUID',20,'123',0),
                ('\u00c9owyn','R\u00eaalm','HUNTER',8,'123',0)])
        before=helper.snapshot()
        sender=Mock(side_effect=AssertionError('Ambiguous data must not send'))
        helper.client.sender=sender
        duplicate=(ROOT/'tests/fixtures/addon_beta/duplicate_legacy_first.lua').read_text()
        with self.assertRaises(ValueError):helper.client.sync(duplicate)
        sender.assert_not_called()
        self.assertEqual(helper.snapshot(),before)
