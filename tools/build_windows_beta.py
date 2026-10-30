"""Native Windows x64 build only, from a pre-provisioned locked venv.
Never installs packages, cross-compiles, publishes or changes a service.
"""
import argparse,hashlib,importlib.metadata,io,json,os,platform,struct,subprocess,sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'windows'))
from product_version import VERSION

def normalize(name):return name.lower().replace('_','-').replace('.','-')

def validate_environment(expected):
    if os.name!='nt' or struct.calcsize('P')!=8 or platform.machine().lower() not in ('amd64','x86_64'):
        raise ValueError('Native Windows x64 required; Linux EXEs are not accepted')
    if platform.python_version()!=expected or sys.version_info[:2]!=(3,12):
        raise ValueError('Use the exact declared CPython 3.12 patch version')
    if sys.prefix==sys.base_prefix or os.environ.get('PYTHONPATH'):
        raise ValueError('Clean isolated venv required, without PYTHONPATH')
    configuration=Path(sys.prefix)/'pyvenv.cfg'
    if 'include-system-site-packages = false' not in configuration.read_text().lower():
        raise ValueError('System site packages must be excluded')
    locked=json.loads((ROOT/'windows/build-dependencies.json').read_text())
    installed={normalize(d.metadata['Name']):d.version for d in importlib.metadata.distributions()}
    if set(installed)-set(locked)-{'pip'}:
        raise ValueError('Unexpected build-environment distributions')
    for name,item in locked.items():
        if installed.get(name)!=item['version']:raise ValueError('Missing or mismatched build dependency: '+name)
    return installed

def run_tests(patterns,output):
    loader=unittest.TestLoader();suite=unittest.TestSuite()
    for pattern in patterns:suite.addTests(loader.discover(str(ROOT/'tests'),pattern=pattern))
    log=io.StringIO();result=unittest.TextTestRunner(stream=log,verbosity=2).run(suite)
    output.write_text(log.getvalue(),encoding='utf-8')
    if not result.wasSuccessful() or result.skipped:
        raise ValueError('Required native Windows tests failed or skipped; see '+output.name)
    return {'tests':result.testsRun,'skipped':len(result.skipped),'failures':len(result.failures),'errors':len(result.errors)}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--expected-python',required=True,help='Exact provisioned CPython 3.12.x patch, recorded in provenance')
    args=parser.parse_args()
    installed=validate_environment(args.expected_python)
    sys.path.insert(0,str(ROOT));os.chdir(ROOT)
    os.environ['PYTHONDONTWRITEBYTECODE']='1'
    output,work=ROOT/'build/windows-beta',ROOT/'build/windows-beta-work'
    if output.exists() or work.exists() or output.is_symlink() or work.is_symlink():
        raise ValueError('Refusing to overwrite any prior build; retain it and use a fresh workspace')
    output.mkdir(parents=True,exist_ok=False);work.mkdir(exist_ok=False)
    patterns=['test_installer_safety.py','test_wow_detection.py','test_windows_installer.py','test_gui_client.py','test_preview_windows_gui.py','test_gui_preferences.py','test_windows_startup.py','test_sync_recovery.py','test_receiver_settings.py','test_oauth_workflow.py','test_windows_beta.py','test_credential_vault.py',
        'test_windows_dpapi_client_integration.py','test_install_selection.py','test_profile_paths.py','test_addon_manager.py','test_immersive_state.py',
        'test_immersive_controller.py','test_immersive_native.py','test_unregister.py','test_profile_data.py','test_windows_test_desktop.py',
        'test_savedvariables.py','test_level_client_candidate.py','test_e2e_code_claim.py','test_enrollment.py','test_discord_publisher.py']
    source_results=run_tests(patterns,work/'native-source-tests.log')
    environment={**os.environ,'PYTHONHASHSEED':'0','SOURCE_DATE_EPOCH':'1609459200','PYTHONNOUSERSITE':'1','PYINSTALLER_CONFIG_DIR':str(work/'cache')}
    numeric=tuple(int(part) for part in VERSION.split('.'))+(0,)
    version_file=work/'product-version.txt'
    version_file.write_text(
        'VSVersionInfo(ffi=FixedFileInfo(filevers='+repr(numeric)+',prodvers='+repr(numeric)+
        ',mask=0x3f,flags=0,OS=0x40004,fileType=1,subtype=0,date=(0,0)),kids=['+
        'StringFileInfo([StringTable("040904B0",[StringStruct("ProductName","WoW Forever Level Tracker"),'+
        'StringStruct("FileVersion",'+repr(VERSION)+'),StringStruct("ProductVersion",'+repr(VERSION)+')])]),'+
        'VarFileInfo([VarStruct("Translation",[1033,1200])])])',encoding='utf-8')
    command=[sys.executable,'-I','-B','-m','PyInstaller','--onefile','--windowed','--noupx',
        '--name','WoWForeverLevelTracker','--version-file',str(version_file),'--paths',str(ROOT), '--paths',str(ROOT/'windows'),
        '--collect-all','tzdata','--hidden-import','ctypes.wintypes',
        '--distpath',str(output),'--workpath',str(work/'pyinstaller'),'--specpath',str(work),
        '--hidden-import','tkinter.ttk',str(ROOT/'windows/gui_client.py')]
    with (work/'pyinstaller.log').open('w',encoding='utf-8') as log:
        subprocess.run(command,cwd=ROOT,env=environment,stdout=log,stderr=subprocess.STDOUT,check=True)
    exe=output/'WoWForeverLevelTracker.exe'
    if not exe.is_file() or exe.read_bytes()[:2]!=b'MZ':raise ValueError('Windows executable missing')
    for arguments in (['--check-runtime'], ['--check-ui']):
        result=subprocess.run([str(exe),*arguments],capture_output=True,text=True,timeout=30)
        if result.returncode:raise ValueError('Frozen executable smoke failed')
    os.environ['WLT_TEST_WINDOWS_EXE']=str(exe)
    frozen_results=run_tests(['test_frozen_windows.py'],work/'frozen-acceptance.log')
    sources={}
    for folder in ('windows','receiver','tests','tools','addon','installer'):
        for p in sorted((ROOT/folder).rglob('*')):
            if p.is_file() and '__pycache__' not in p.parts and not p.name.endswith(('.pyc','.before-autosync-fix')):
                sources[p.relative_to(ROOT).as_posix()]=hashlib.sha256(p.read_bytes()).hexdigest()
    provenance={'product_version':VERSION,'python':platform.python_version(),'platform':platform.platform(),
        'build_distributions':installed,'source_sha256':sources,'source_tests':source_results,
        'frozen_tests':frozen_results,'exe_sha256':hashlib.sha256(exe.read_bytes()).hexdigest(),
        'dependency_lock_sha256':hashlib.sha256((ROOT/'windows/requirements-build.lock').read_bytes()).hexdigest(),
        'status':'native synthetic candidate; real OAuth/browser and clean-machine acceptance still required'}
    (work/'provenance.json').write_text(json.dumps(provenance,indent=2)+'\n',encoding='utf-8')
    (output/'SHA256SUMS.txt').write_text(provenance['exe_sha256']+'  '+exe.name+'\n',encoding='ascii')
    print('Native synthetic candidate:',exe)
    print('Not a distribution ZIP or release approval. Evidence retained in build/windows-beta-work.')

if __name__=='__main__':
    try:main()
    except (ValueError,OSError,subprocess.CalledProcessError) as error:
        raise SystemExit(str(error)) from None
