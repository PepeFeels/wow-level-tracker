"""Qt installer contract/payload tests; no native installer is run here."""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'tools'), str(ROOT / 'windows')]
import build_qt_windows_installer as installer
from product_version import (DEVELOPMENT_VERSION, QT_INSTALLATION_ID,
                             QT_INSTALLER_MUTEX, QT_RELEASE_VERSION,
                             QT_STARTUP_VALUE, VERSION)


class QtInstallerContractTests(unittest.TestCase):
    def test_qt_release_contract_does_not_change_legacy_version(self):
        self.assertEqual(QT_RELEASE_VERSION, '1.1.0')
        self.assertEqual(DEVELOPMENT_VERSION, QT_RELEASE_VERSION)
        self.assertEqual(VERSION, '0.2.0')
        self.assertNotEqual(QT_INSTALLATION_ID, 'WoWForeverLevelTracker.Product')
        self.assertEqual(QT_STARTUP_VALUE, 'WoWForeverLevelTracker')
        self.assertNotEqual(QT_INSTALLER_MUTEX, 'Local\\WoWForeverLevelTracker.SetupGuard')

    def test_qt_installer_is_per_user_and_preserves_foreign_data(self):
        text = (ROOT / 'installer/WoWForeverLevelTrackerQt.iss').read_text(encoding='utf-8')
        for required in ('PrivilegesRequired=lowest', 'ArchitecturesAllowed=x64os',
                         'MinVersion=10.0', 'Name: "autostart"',
                         'Check: CanRegisterQtStartup',
                         'ValueName: "WoWForeverLevelTracker"', 'CanRegisterQtStartup',
                         'Parameters: "--onboard"', "'--uninstall-options'",
                         'OwnedQtLocation', 'OwnedLegacyTkLocation',
                         'payload-manifest.json', 'GuildLevelTracker\\Tracker.lua',
                         QT_INSTALLER_MUTEX):
            self.assertIn(required, text)
        for forbidden in ('[InstallDelete]', '[UninstallDelete]', 'SavedVariables',
                          'WTF', 'GuildOS'):
            self.assertNotIn(forbidden, text)
        self.assertIn('QtOwnedAtSetupStart := DirExists(', text)
        self.assertIn('LegacyOwnedAtSetupStart := OwnedLegacyTkLocation;', text)
        self.assertIn('Result := not QtOwnedAtSetupStart and not LegacyOwnedAtSetupStart;', text)
        self.assertIn("RegValueExists(HKCU, 'Software\\Microsoft\\Windows\\CurrentVersion\\Run', 'WoWForeverLevelTrackerBuild7')", text)
        self.assertIn('Result := False; { Preserve every unrecognized Run entry. }', text)
        self.assertIn("'WoWForeverLevelTracker'", text)
        self.assertIn('QtLegacyProductId', text)
        self.assertIn('RegWriteStringValue', text)
        self.assertIn('if OwnedLegacyTkLocation then', text)
        self.assertIn('RegDeleteValue(HKCU', text)
        self.assertNotIn('ValueName: "PepeLevelTrackerQt"', text)

    def test_qt_process_has_distinct_instance_and_installer_mutexes(self):
        from windows_startup import INSTALLER_MUTEX, SingleInstance
        from product_version import QT_INSTANCE_NAME
        qt = SingleInstance(QT_INSTANCE_NAME, QT_INSTALLER_MUTEX)
        tk = SingleInstance()
        self.assertNotEqual(qt.instance_name, tk.instance_name)
        self.assertEqual(qt.installer_mutex, QT_INSTALLER_MUTEX)
        self.assertEqual(tk.installer_mutex, INSTALLER_MUTEX)

    def test_payload_is_exactly_allowlisted_and_hash_manifest_matches(self):
        with tempfile.TemporaryDirectory() as folder:
            base = Path(folder)
            exe = base / 'PepeLevelTrackerQt.exe'
            exe.write_bytes(b'MZsynthetic-qt-candidate')
            addon_files = ('GuildLevelTracker.toc', 'Tracker.lua')
            proof = {'exe_sha256': hashlib.sha256(exe.read_bytes()).hexdigest(),
                     'source_sha256': {
                         (Path('addon') / 'GuildLevelTracker' / name).as_posix():
                         installer.digest(ROOT / 'addon' / 'GuildLevelTracker' / name)
                         for name in addon_files}}
            payload, manifest_path = installer.stage_payload(exe, proof, base / 'output')
            manifest = json.loads(manifest_path.read_text(encoding='utf-8'))
            expected = {'PepeLevelTrackerQt.exe', 'product.json', 'installation-owner.txt',
                        'SHA256SUMS.txt',
                        'addon/GuildLevelTracker/GuildLevelTracker.toc',
                        'addon/GuildLevelTracker/Tracker.lua'}
            self.assertEqual(set(manifest['files']), expected)
            self.assertEqual(manifest['client_type'], 'Qt')
            self.assertEqual(manifest['product_version'], QT_RELEASE_VERSION)
            for relative, digest in manifest['files'].items():
                if relative != 'SHA256SUMS.txt':
                    self.assertEqual(installer.digest(payload / relative), digest)
            sums = (payload / 'SHA256SUMS.txt').read_text(encoding='ascii')
            self.assertIn(manifest['files']['PepeLevelTrackerQt.exe'] +
                          '  PepeLevelTrackerQt.exe', sums)
            self.assertFalse(any(path.suffix.lower() in ('.dpapi', '.token', '.db', '.sqlite')
                                 for path in payload.rglob('*') if path.is_file()))

    def test_payload_rejects_changed_executable_and_addon(self):
        with tempfile.TemporaryDirectory() as folder:
            base = Path(folder)
            exe = base / 'PepeLevelTrackerQt.exe'
            exe.write_bytes(b'MZcandidate')
            proof = {'exe_sha256': '0' * 64, 'source_sha256': {}}
            with self.assertRaisesRegex(ValueError, 'candidate changed'):
                installer.stage_payload(exe, proof, base / 'changed-exe')
            proof['exe_sha256'] = installer.digest(exe)
            proof['source_sha256'] = {'addon/GuildLevelTracker/Tracker.lua': '0' * 64}
            with self.assertRaisesRegex(ValueError, 'addon source changed'):
                installer.stage_payload(exe, proof, base / 'changed-addon')

    def test_candidate_validation_keeps_qt_provenance_gate_and_script_hash(self):
        with tempfile.TemporaryDirectory() as folder:
            base = Path(folder)
            candidate = base / 'PepeLevelTrackerQt.exe'
            candidate.write_bytes(b'MZcandidate')
            evidence = base / 'provenance.json'
            proof = {'client_type': 'Qt', 'product_version': QT_RELEASE_VERSION,
                     'source_sha256': {installer.ISS.relative_to(ROOT).as_posix():
                                       installer.digest(installer.ISS)}}
            evidence.write_text('{}', encoding='utf-8')
            with patch.object(installer, 'validate_candidate', return_value=proof) as validate:
                result = installer.validate_qt_candidate(candidate, evidence)
            self.assertIs(result, proof)
            validate.assert_called_once()
            self.assertEqual(validate.call_args.kwargs['root'], ROOT)
            bad = dict(proof, product_version='0.2.0')
            with patch.object(installer, 'validate_candidate', return_value=bad):
                with self.assertRaisesRegex(ValueError, 'Qt 1.1.0'):
                    installer.validate_qt_candidate(candidate, evidence)
            bad = dict(proof, source_sha256={})
            with patch.object(installer, 'validate_candidate', return_value=bad):
                with self.assertRaisesRegex(ValueError, 'does not cover'):
                    installer.validate_qt_candidate(candidate, evidence)

    def test_non_windows_build_stops_before_output_creation(self):
        with tempfile.TemporaryDirectory() as folder:
            base = Path(folder)
            output = base / 'not-created'
            with patch.object(installer.os, 'name', 'posix'):
                with self.assertRaisesRegex(ValueError, 'Native Windows'):
                    installer.build(base / 'candidate.exe', base / 'proof.json',
                                    base / 'ISCC.exe', output, '0' * 64)
            self.assertFalse(output.exists())

    def test_vm_iso_builder_requires_explicit_installer_and_hash(self):
        text = (ROOT / 'tools/build_qt_vm_acceptance_iso.ps1').read_text(encoding='utf-8')
        self.assertIn('[string]$InstallerPath', text)
        self.assertIn('[string]$ExpectedInstallerSha256', text)
        self.assertIn('[string]$ExpectedExeSha256', text)
        self.assertEqual(text.count("[ValidatePattern('^[0-9a-fA-F]{64}$')]"), 4)
        self.assertEqual(text.count('[Parameter(Mandatory = $true)]'), 7)
        self.assertIn("$sourceHash -ne $ExpectedInstallerSha256.ToLowerInvariant()", text)
        self.assertIn("$expectedExeHash = $ExpectedExeSha256.ToLowerInvariant()", text)
        self.assertIn("$payloadExeHash -ne $expectedExeHash", text)
        self.assertIn("throw 'Installer payload EXE SHA-256 mismatch; ISO build stopped'", text)
        self.assertLess(text.index('$sourceHash ='), text.index('$stage ='))
        self.assertLess(text.index('$payloadExeHash ='), text.index('$stage ='))
        self.assertIn("throw 'Installer SHA-256 mismatch; ISO build stopped'", text)
        self.assertNotIn('qt-dev-20261101-010350-build7guard', text)
        self.assertIn("$manifestLine = $actualHash + '  ' + $name", text)
        self.assertNotIn("'bootstrap.ps1'", text)
        self.assertIn("'identity.ps1'", text)
        self.assertIn("'hash-config.ps1'", text)
        self.assertIn('Assert-WltAcceptanceHashConsistency', text)
        self.assertLess(text.index('Assert-WltAcceptanceHashConsistency'), text.index('$stage ='))
        self.assertIn("'checks.ps1'", text)
        self.assertIn("'acceptance.ps1'", text)
        self.assertIn("'suite.ps1'", text)
        self.assertIn("'addon-acceptance.ps1'", text)
        self.assertNotIn("'run-acceptance.ps1'", text)
        self.assertIn("'acceptance-config.json'", text)
        self.assertIn("$payloadManifest.files.PSObject.Properties[$relative]", text)
        self.assertIn("$baselineInstallerHash -ne $ExpectedBaselineInstallerSha256.ToLowerInvariant()", text)
        self.assertIn("baseline_exe_sha256=$expectedBaselineExeHash", text)

    def test_vm_iso_hash_consistency_rejects_stale_suite_constants(self):
        helper = (ROOT / 'tools/qt_vm_hash_config.ps1').read_text(encoding='utf-8')
        suite = (ROOT / 'tools/qt_vm_acceptance_suite.ps1').read_text(encoding='utf-8')
        self.assertIn('Get-FileHash -LiteralPath $InstallerPath', helper)
        self.assertIn('$Config.installer_sha256.ToLowerInvariant() -ne $actual', helper)
        self.assertIn('hard-coded installer hash', helper)
        self.assertIn('$installerHash = [string]$config.installer_sha256', suite)
        self.assertNotRegex(suite, r"(?im)^\s*\$installerHash\s*=\s*['\"][0-9a-f]{64}['\"]")
        powershell = shutil.which('powershell.exe')
        if powershell is None:
            self.skipTest('Windows PowerShell is required for hash-consistency regression cases')
        result = subprocess.run(
            [powershell, '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File',
             str(ROOT / 'tests/qt_vm_hash_config_regression.ps1')],
            cwd=ROOT, text=True, capture_output=True, timeout=30)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn('PASS: actual installer hash', result.stdout)

    def test_acceptance_suite_has_separate_approval_gates_and_safe_i09_i11(self):
        suite = (ROOT / 'tools/qt_vm_acceptance_suite.ps1').read_text(encoding='utf-8')
        addon = (ROOT / 'tools/qt_vm_addon_acceptance.ps1').read_text(encoding='utf-8')
        for approval in ('ApproveTestMutations','ApproveInstallerChanges','ApproveRegistryChanges',
                         'ApproveProcessTermination','ApproveInstallerDowngrade','ApproveAddonInstall','ApproveUninstall'):
            self.assertIn(f'[switch]${approval}', suite)
        installer_gate = next(line for line in suite.splitlines()
                              if '-not $ApproveInstallerChanges' in line)
        self.assertNotIn("'I05'", installer_gate)
        self.assertIn("Invoke-Child $acceptance $preflightArgs", suite)
        self.assertIn('Test-CleanBaseline $scenario', suite)
        self.assertIn('StopReason=$stopReason', suite)
        self.assertIn('suite-summary.json', suite)
        self.assertIn('finally {', suite)
        self.assertIn('BaselineInstallerSha256=$config.baseline_installer_sha256', suite)
        self.assertIn('Assert-ProductRecord ([string]$config.baseline_product_version)', suite)
        self.assertIn("Assert-ProductRecord '1.1.0'", suite)
        self.assertIn('ProfileHashPreserved=$true', suite)
        self.assertIn('run8-current-install.log', suite)
        self.assertIn('GetCanonicalCurrentUserKeyName()', addon)
        self.assertIn('Get-LocalUser -Name \'WLTInstallerTest\'', addon)
        self.assertIn('Synthetic-WoW-I11-', addon)
        self.assertIn('UnrelatedSyntheticAddon', addon)
        self.assertIn('SavedVariables changed', addon)
        self.assertIn('WriteAllBytes($prefsPath, $originalPrefsBytes)', addon)
        self.assertNotIn('Remove-Item -Recurse', suite + addon)

    def test_vm_acceptance_requires_both_valid_hashes_before_installation(self):
        text = (ROOT / 'tools/qt_vm_acceptance.ps1').read_text(encoding='utf-8')
        self.assertIn('[Parameter(Mandatory = $true)]\n    [string]$InstallerSha256', text)
        self.assertIn('[Parameter(Mandatory = $true)]\n    [string]$ExpectedExeSha256', text)
        self.assertIn("$InstallerSha256 -notmatch $hashPattern -or $ExpectedExeSha256 -notmatch $hashPattern", text)
        self.assertIn('Acceptance hash configuration is missing or invalid; no installation was started.', text)
        self.assertIn('Acceptance configuration file is missing; no installation was started.', text)
        self.assertIn('$config.exe_sha256.ToLowerInvariant() -ne $ExpectedExeSha256.ToLowerInvariant()', text)
        self.assertLess(text.index("throw 'Acceptance hash configuration is missing"), text.index('function Invoke-Setup'))
        self.assertLess(text.index("Assert ((Get-FileHash -LiteralPath $installer"), text.index("switch ($Scenario)"))
        self.assertLess(text.index("Assert (-not (Test-Path -LiteralPath $install))"), text.index('Invoke-Setup | Out-Null', text.index("'I01' {")))
        self.assertIn("-ExpectedProductId 'PepeFeels.WoWForeverLevelTracker.Qt_is1'", text)
        self.assertIn('-ExpectedDisplayName "Pepe\'s Level Tracker version 1.1.0"', text)
        self.assertIn("-ExpectedDisplayVersion '1.1.0'", text)
        self.assertIn("-ExpectedUninstallString $expectedUninstallString", text)

    def test_vm_acceptance_checks_interactive_standard_offline_profile_and_autosync(self):
        text = (ROOT / 'tools/qt_vm_acceptance.ps1').read_text(encoding='utf-8')
        for check in ("-ExpectedUsername 'WLTInstallerTest'",
                      "-not $principal.IsInRole",
                      "-ExpectedProfile 'C:\\Users\\WLTInstallerTest'",
                      'HKEY_USERS\\$identitySid',
                      'GetCanonicalCurrentUserKeyName()',
                      'ProfileList',
                      'SessionId -ne 0',
                      'Guest network adapter is up',
                      'Assert-WltAutoSyncPreference -PreferencePath $preferencePath -ExpectedValue $true',
                      'startup-default-on;autosync-default-on-after-normal-first-start;exact-uninstall-record'):
            self.assertIn(check, text)
        self.assertLess(text.index('Start-Process -FilePath $exe -WorkingDirectory $install -PassThru'),
                        text.index('Assert-WltAutoSyncPreference -PreferencePath $preferencePath'))
        self.assertIn("$preferences.saved_file", text)

    def test_vm_identity_verifier_rejects_wrong_sid_hive_and_profile(self):
        text = (ROOT / 'tools/qt_vm_identity.ps1').read_text(encoding='utf-8')
        acceptance = (ROOT / 'tools/qt_vm_acceptance.ps1').read_text(encoding='utf-8')
        self.assertIn('RegOpenCurrentUser', text)
        self.assertIn('NtQueryKey', text)
        self.assertIn('CurrentHkcuCanonicalName -ine $expectedHkcuName', text)
        self.assertIn('if (-not $UserHiveLoaded)', text)
        self.assertIn('$CurrentSid -cne $ExpectedSid', text)
        self.assertIn('$profileListPath -ine $expectedPath', text)
        self.assertNotIn("(Get-Item 'HKCU:\\').Name", acceptance)

        powershell = shutil.which('powershell.exe')
        if powershell is None:
            self.skipTest('Windows PowerShell is required for identity regression cases')
        result = subprocess.run(
            [powershell, '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File',
             str(ROOT / 'tests/qt_vm_identity_regression.ps1')],
            cwd=ROOT, text=True, capture_output=True, timeout=30)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn('correct user, SID, loaded hive, and profile', result.stdout)
        self.assertIn('wrong process SID', result.stdout)
        self.assertIn('unloaded SID hive', result.stdout)
        self.assertIn('wrong ProfileList mapping', result.stdout)

    def test_vm_uninstall_and_autosync_regression_cases(self):
        checks_source = (ROOT / 'tools/qt_vm_acceptance_checks.ps1').read_text(encoding='utf-8')
        self.assertIn('$_.KeyName -ieq $ExpectedProductId', checks_source)
        search = checks_source[checks_source.index('$records = @('):checks_source.index('if ($records.Count')]
        self.assertNotIn('ConvertTo-WltComparablePath', search)
        self.assertLess(checks_source.index('$record = $records[0]'),
                        checks_source.index('$actualInstall = ConvertTo-WltComparablePath'))
        powershell = shutil.which('powershell.exe')
        if powershell is None:
            self.skipTest('Windows PowerShell is required for acceptance-check regressions')
        result = subprocess.run(
            [powershell, '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File',
             str(ROOT / 'tests/qt_vm_acceptance_checks_regression.ps1')],
            cwd=ROOT, text=True, capture_output=True, timeout=30)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        cases = {row['Case']: row['Result'] for row in json.loads(result.stdout)}
        self.assertEqual(cases['exact product uninstall record'], 'PASS')
        self.assertEqual(cases['InstallLocation trailing slash'], 'PASS')
        self.assertEqual(cases['ignore irrelevant invalid uninstall path'], 'PASS')
        self.assertEqual(cases['ignore irrelevant invalid install path'], 'PASS')
        for name in ('wrong product name', 'wrong product version', 'wrong install folder',
                     'wrong uninstaller', 'invalid product install path',
                     'invalid product uninstaller path', 'missing product record', 'duplicate product records',
                     'autosync OFF', 'autosync missing', 'autosync is not boolean'):
            self.assertEqual(cases[name], 'REJECTED')

    def test_vm_acceptance_has_no_stale_build7_hash_provenance(self):
        acceptance = (ROOT / 'tools/qt_vm_acceptance.ps1').read_text(encoding='utf-8').lower()
        builder = (ROOT / 'tools/build_qt_vm_acceptance_iso.ps1').read_text(encoding='utf-8').lower()
        for stale in ('0810dd631f750a8e1bc61d33d2e0270288a33bf09d5a31f482d64a11b795e90d',
                      '73b0f613a52614dc9fccc5286cd3d78653c3eec35d4bd0b2f76b669fbb7d48a4',
                      'qt-dev-20261101-010350-build7guard'):
            self.assertNotIn(stale, acceptance)
            self.assertNotIn(stale, builder)

    def test_i05_does_not_run_repair_and_inno_errors_include_log_diagnostics(self):
        acceptance = (ROOT / 'tools/qt_vm_acceptance.ps1').read_text(encoding='utf-8')
        suite = (ROOT / 'tools/qt_vm_acceptance_suite.ps1').read_text(encoding='utf-8')
        builder = (ROOT / 'tools/build_qt_vm_acceptance_iso.ps1').read_text(encoding='utf-8')
        diagnostics = (ROOT / 'tools/qt_vm_installer_diagnostics.ps1').read_text(encoding='utf-8')
        i05 = acceptance[acceptance.index("        'I05' {"):acceptance.index("        'I06' {")]
        self.assertNotIn('Invoke-Setup', i05)
        self.assertIn('Assert-CurrentQtInstall', i05)
        self.assertIn("(Get-Run $runName) -eq $expectedRun", i05)
        self.assertIn('Get-WltInnoLogDiagnostics', acceptance)
        self.assertIn('Get-WltInnoLogDiagnostics', suite)
        self.assertIn('DiagnosticLines', diagnostics)
        self.assertIn('installer-diagnostics.ps1', builder)
        self.assertLess(suite.index("'I11'", suite.index('$canonicalOrder')),
                        suite.index("'I06'", suite.index('$canonicalOrder')))
        self.assertIn('verified current install, recognized Run state and no running Qt process', suite)
        powershell = shutil.which('powershell.exe')
        if powershell is None:
            self.skipTest('Windows PowerShell is required for installer diagnostics regression cases')
        result = subprocess.run(
            [powershell, '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File',
             str(ROOT / 'tests/qt_vm_installer_diagnostics_regression.ps1')],
            cwd=ROOT, text=True, capture_output=True, timeout=30)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn('PASS: Inno log diagnosis', result.stdout)


if __name__ == '__main__':
    unittest.main()
