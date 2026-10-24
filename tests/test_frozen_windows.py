"""Native frozen EXE acceptance; requires actual Windows and an explicit build."""
from pathlib import Path
import json,os,subprocess,unittest

@unittest.skipUnless(os.name=='nt' and os.environ.get('WLT_TEST_WINDOWS_EXE'),
                     'Actual Windows frozen executable must be supplied')
class FrozenWindowsAcceptance(unittest.TestCase):
    def test_exe_runtime_enrollment_updates_rotation_revocation_and_logout(self):
        from test_oauth_workflow import WorkflowTests
        from credential_vault import load_vault,save_vault
        harness=WorkflowTests();harness.setUp();self.addCleanup(harness.doCleanups)
        harness.client.load,harness.client.save=load_vault,save_vault
        harness.login()  # Mocked Discord + real loopback HTTP + actual Windows DPAPI.
        exe=Path(os.environ['WLT_TEST_WINDOWS_EXE']).resolve()
        self.assertTrue(exe.is_file())
        def run(*args):
            result=subprocess.run([str(exe),*args],capture_output=True,text=True,timeout=30)
            self.assertEqual(result.returncode,0,result.stdout+result.stderr)
            self.assertNotIn(harness.config.client_secret,result.stdout+result.stderr)
            return result
        run('--check-runtime')
        fixture=Path(harness.tmp.name)/'synthetic.lua';fixture.write_text(harness.lua(),encoding='utf-8')
        prefix=('--api',harness.base,'--profile',str(harness.client.folder),'--loopback-test')
        run(*prefix,'enroll','--name','Druid','--realm','Realm','--file',str(fixture))
        fixture.write_text(harness.lua(level=20),encoding='utf-8')
        run(*prefix,'sync','--file',str(fixture))
        with harness.service.lock:
            self.assertTrue(harness.service.sessions)
        run(*prefix,'rotate','--name','Druid','--realm','Realm')
        run(*prefix,'revoke','--name','Druid','--realm','Realm')
        run(*prefix,'logout')
        self.assertNotIn('token',load_vault(harness.client.session_path))
        self.assertNotIn('Druid|Realm',load_vault(harness.client.characters_path))
        from receiver import enrollment as e
        with e.database(harness.path) as con:
            self.assertEqual(con.execute('SELECT level FROM characters').fetchone()[0],20)
