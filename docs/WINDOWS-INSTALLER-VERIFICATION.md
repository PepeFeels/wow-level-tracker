# v0.2.0 Windows installer verification — isolated account only

Status: **BLOCKED — MANUAL VERIFICATION REQUIRED**. No native installer or
Windows install/repair/uninstall result has been produced on Linux. 0.2.0 is not
accepted. This guide is for development testing, not ordinary-player setup.

## Non-negotiable scope

GuildOS is a separate third-party product. Never install, update, repair, migrate,
uninstall, overwrite or otherwise manage it, its configuration, addons or
SavedVariables. Only our application and GuildLevelTracker belong to this product.
The permanent rule is in `AGENTS.md`.

Do not use your normal Windows/Build 7 account for these tests. Use a new standard
local account named **WLTInstallerTest**, or a disposable Windows 10/11 x64 VM
with that account and a snapshot. Log in interactively as that account; do not use
RunAs inside your normal Build 7 session. Create the account through Windows Settings;
creating the test account may require the machine owner, but running our app does
not require admin. Do not copy Build 7, credentials, DPAPI files or real game data
into it. Do not uninstall, move, change or inspect real GuildOS files. Tests use
new synthetic game folders only. Current setup bundles our addon under the app;
it does not install an addon into any game folder.

## GitHub workflow audit and exact missing prerequisites

Read-only remote checks during preparation found default branch `main`, no
`.github/workflows/windows-installer-candidate.yml` there (404), and no remote
`feature/v0.2.0-windows-product` branch. No push or workflow dispatch was performed.
The workflow describes a real native pipeline, but **no successful run exists as
evidence in this session**. It can proceed only after:

1. Explicit approval to transfer source to GitHub. For a new manual workflow,
   the workflow must be on the default branch; any merge is separately approval-
   gated. A feature-branch push alone does not establish manual dispatch.
2. Actions and the used actions must be allowed by repository/organization policy;
   a runner and appropriate execution permissions must be available. Repo access
   was confirmed; Actions policy, quota and runner availability were not checked.
3. The runner must have an approved Inno Setup 6 compiler (6.3+ for `x64os`) at
   `${ProgramFiles(x86)}\Inno Setup 6\ISCC.exe`, with a trusted exact binary SHA-256.
   `windows-latest` is mutable; preinstallation/version/hash are not assumed.
   The workflow stops if missing or mismatched and downloads no compiler.
4. CPython 3.12.10 x64, the declared hash-locked Windows wheels, Pillow 11.3.0 in
   the separate regression venv, and permitted package/action download access.
5. All relevant native source tests must pass with **zero skips**, then frozen
   EXE acceptance and actual Inno compilation must pass. Full pre-build regression
   lists platform/optional Lua/frozen skips explicitly; they are not passes.
6. Fresh install, GUI, reboot, upgrade, repair/uninstall need separate native
   acceptance. CI compilation/artifact upload alone does not satisfy them.

GitHub reference: https://docs.github.com/en/actions/how-tos/manage-workflow-runs/manually-run-a-workflow
Inno references: https://jrsoftware.org/ishelp/topic_setup_appmutex.htm and
https://jrsoftware.org/ishelp/topic_archidentifiers.htm

The local transfer below avoids any GitHub push/merge requirement. No GitHub
credentials, signing certificate or Discord token is required to build locally.

## 1. Transfer and unpack

Copy the source ZIP, MANIFEST.json and SHA256SUMS.txt supplied with this handoff
to WLTInstallerTest (USB/shared source archive is fine). If SSH access exists,
use the exact scp command from the handoff. Do not copy SSH private keys from your
normal account. The archive has no .git, venv, binaries, DPAPI, database, live
config or old build output. SOURCE-GIT.json records the source provenance.

In PowerShell under WLTInstallerTest:

```powershell
$ErrorActionPreference = 'Stop'
if ([Security.Principal.WindowsIdentity]::GetCurrent().Name.Split('\')[-1] -ne 'WLTInstallerTest') { throw 'Use the isolated WLTInstallerTest account' }
$zip = Read-Host 'Full path to the transferred WindowsVerification.zip'
$expectedZipSha256 = Read-Host 'Archive SHA-256 from the Codex handoff'
if ((Get-FileHash -LiteralPath $zip -Algorithm SHA256).Hash -ne $expectedZipSha256) { throw 'Archive checksum mismatch' }
$source = Join-Path $env:USERPROFILE ('wlt-installer-source-' + [guid]::NewGuid().ToString('N'))
if (Test-Path -LiteralPath $source) { throw 'Source destination already exists' }
Expand-Archive -LiteralPath $zip -DestinationPath $source
Set-Location $source
foreach ($line in Get-Content -LiteralPath 'FILES.sha256') {
    if ($line -notmatch '^([a-f0-9]{64})  (.+)$') { throw 'Invalid manifest' }
    $hash = $Matches[1]; $name = $Matches[2]
    if ($name -match '(^/|^[A-Za-z]:|(^|/)\.\.(/|$)|\x5c)') { throw 'Unsafe manifest path' }
    if ((Get-FileHash -LiteralPath (Join-Path $source $name) -Algorithm SHA256).Hash -ne $hash) { throw "Mismatch: $name" }
}
```

The ZIP digest authenticates the transferred bytes against the handoff, not a
publisher signature. Review native build provenance separately.

## 2. Provision prerequisites and build (no installation yet)

Provision exact CPython **3.12.10 x64** and a trusted **Inno Setup 6.3+** compiler
for this test account/VM. Use official distributions and verify their provenance
and signatures before approving ISCC.exe's SHA-256. Merely hashing an unknown
local binary does not make it trusted. No compiler/Python distribution is bundled.
Do not reuse or modify your normal account's existing venvs or Build 7.

```powershell
$basePython = Read-Host 'Full path to independently provisioned CPython 3.12.10 python.exe'
$pythonVersion = & $basePython -I -c 'import platform; print(platform.python_version())'
if ($LASTEXITCODE -ne 0 -or $pythonVersion -ne '3.12.10') { throw 'Exact CPython 3.12.10 required' }
$venv = Join-Path $env:USERPROFILE ('wlt-build-020-' + [guid]::NewGuid().ToString('N'))
if (Test-Path -LiteralPath $venv) { throw 'Venv already exists' }
& $basePython -m venv $venv
if ($LASTEXITCODE) { throw 'Build venv creation failed' }
$buildPython = Join-Path $venv 'Scripts\python.exe'
& $buildPython -m pip install --require-hashes --only-binary=:all: --disable-pip-version-check -r windows/requirements-build.lock
if ($LASTEXITCODE) { throw 'Locked dependencies failed' }
$iscc = Read-Host 'Full path to the trusted Inno Setup ISCC.exe'
$approvedIsccSha256 = Read-Host 'Independently approved SHA-256 for that exact ISCC.exe'
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\tools\verify_windows_candidate.ps1 -Source $source -Python $buildPython -ExpectedPython 3.12.10 -InstallerVerification -InnoCompiler $iscc -InnoCompilerSha256 $approvedIsccSha256
if ($LASTEXITCODE) { throw 'Verification/build failed: retain logs; do not install' }
```

ExecutionPolicy Bypass applies to this child process only, after source-integrity
checking; no persistent PowerShell policy is changed. The existing verifier is
reused: it creates a unique candidate copy, separate regression venv, full source
regression, native EXE/frozen tests and installer build, then synthetic fixtures.
No installer is run by the script. The installer builder restricts output to a
fresh child of that checkout's dist, verifies source/EXE/compiler checksums and
stops on any failed or skipped native required test. Optional Lua is not bundled;
use the verifier's existing `-Lua` option if a trusted Windows Lua is available.

Copy the **candidate root directory** printed by the script into:

```powershell
$candidate = Read-Host 'Full wlt-verified-candidate directory printed by the script'
$summary = Get-Content -LiteralPath (Join-Path $candidate 'verification-summary.json') -Raw | ConvertFrom-Json
if ($summary.version -ne '0.2.0') { throw 'Unexpected candidate version' }
$installer = $summary.installer
if ((Get-FileHash -LiteralPath $installer -Algorithm SHA256).Hash -ne $summary.installer_sha256) { throw 'Installer checksum mismatch' }
$fixtures = $summary.fixture_root
$installed = Join-Path $env:LOCALAPPDATA 'Programs\WoWForeverLevelTracker'
$profile = Join-Path $env:LOCALAPPDATA 'WoWLevelTracker'
$evidence = Join-Path $candidate 'manual-evidence'
New-Item -ItemType Directory -Path $evidence -ErrorAction Stop | Out-Null
```

Retain regression-evidence, build/windows-beta-work logs/provenance,
dist/windows-installer-candidate logs/provenance and verification-summary.json.
The summary says **BUILT ONLY**, never that manual acceptance passed.

## 3. Manual acceptance matrix

Record PASS/FAIL/BLOCKED for each row, Windows build, actual DPI, compiler version,
installer/EXE SHA-256 and time in a text file in manual-evidence. Do not record
credentials. Keep all failures/logs; never change hashes/manifests to bypass gates.

| Test | Procedure and required result |
|---|---|
| Foreign target | Run the installer with `/DIR` pointing ONLY to fixtures/ForeignTarget. Setup must refuse before changing any fixture. Do not point it at any real addon, GuildOS, Build 7 or game directory. |
| Fresh install | Run normally as WLTInstallerTest, no elevation. Fixed per-user product directory, Start menu shortcut, exact version and own bundled addon files; no automatic autostart. |
| Ownership | In an additional disposable VM snapshot, an unknown pre-existing default product directory must be refused, even if it contains product.json. Never use a real fallback to test this. |
| WoW discovery | Browse synthetic Games/Client-A and confirm; restart and check persistence. Browse Games to discover two variants: chooser must not guess. Reject ForeignTarget. Standard/registry/real-client discovery remains a separately approved read-only/native test. |
| GUI | Native preview suite plus actual installed UI: 100%, 125%, 150% DPI, 1100x720 and 800x600; receiver expanded/collapsed, all controls and rows readable. About and PE version both 0.2.0. |
| Profile | Choose the synthetic Lua file. No Connect Discord, enrollment, rotation, revocation or sync against PROD. No token is copied. A fresh account has no registered characters; no automatic upload should occur. |
| Single instance | Launch installed EXE twice: one GUI window (PyInstaller can have a parent/child process pair). Close before repair/uninstall. |
| Autostart | Explicitly enable in GUI, inspect this account's HKCU Run target, disable/re-enable, sign out/in as WLTInstallerTest; one visible GUI window. Minimized/tray behavior is not implemented yet and must not be marked passed. Real reboot is a separate test, not inferred from logon. |
| Repair/reinstall | Close app, hash this test account's profile and fixture files, run SAME installer, verify EXE hash/version restored and profile/game fixture hashes preserved. This tests reinstall repair, not forward upgrade. |
| Forward upgrade | **BLOCKED** until a genuinely newer verified installer exists. Use only this disposable product installation and synthetic profile; do not fake version metadata or label same-version reinstall an upgrade. |
| Build 7 migration | **BLOCKED**. No Build 7 migration is implemented/authorized by this test. Use an approved isolated surrogate plan later; never change real Build 7 or real registration. |
| Uninstall | Close app; use its own Apps & Features entry or unins000.exe. Own application/startup removed, synthetic profile preserved byte-for-byte, game fixture manifest unchanged. Do not remove profile or game data to obtain a clean test result. |
| Foreign startup | Separate VM snapshot: a startup value redirected to another synthetic application must survive this uninstaller. Do not target real Build 7 for this test. |
| Junction protection | **BLOCKED** unless disposable VM and required link privileges are available. Test only synthetic redirections; install/uninstall must refuse. Never link to any real third-party/game/user directory. |

Exact commands for the basic non-destructive test sequence (same PowerShell):

```powershell
# Refusal test: intentionally wrong synthetic target. Record the expected refusal.
$foreign = Join-Path $fixtures 'ForeignTarget'
Start-Process -FilePath $installer -ArgumentList @('/NORESTART', ('/DIR="{0}"' -f $foreign), ('/LOG="{0}"' -f (Join-Path $evidence 'foreign-target.log'))) -Wait
& $buildPython (Join-Path $candidate 'tools/prepare_installer_fixtures.py') --output $fixtures --verify
if ($LASTEXITCODE) { throw 'Fixture changed: stop' }

# Fresh installation. Default setup may launch onboarding; choose ONLY Client-A.
Start-Process -FilePath $installer -ArgumentList @('/NORESTART', ('/LOG="{0}"' -f (Join-Path $evidence 'install.log'))) -Wait
$nativeProof = Get-Content (Join-Path $candidate 'build/windows-beta-work/provenance.json') -Raw | ConvertFrom-Json
$installedExe = Join-Path $installed 'WoWForeverLevelTracker.exe'
if ((Get-FileHash $installedExe -Algorithm SHA256).Hash -ne $nativeProof.exe_sha256) { throw 'Installed EXE mismatch' }
(Get-Item $installedExe).VersionInfo | Select-Object FileVersion,ProductVersion
Get-Content -LiteralPath (Join-Path $installed 'installation-owner.txt')

# After explicitly enabling autostart in GUI (same test account only):
$run = Get-ItemProperty -LiteralPath 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Run'
$value = $run.PSObject.Properties['WoWForeverLevelTracker'].Value
if ($value -ne $installedExe -and $value -ne ('"' + $installedExe + '"')) { throw 'Startup target mismatch' }
# After sign-out/sign-in and launching twice, exactly one visible GUI is expected:
$visibleWindows = @(Get-Process -Name WoWForeverLevelTracker -ErrorAction SilentlyContinue | Where-Object { $_.MainWindowHandle -ne 0 })
if ($visibleWindows.Count -ne 1) { throw 'Expected one GUI window; inspect native evidence' }

# After GUI checks and closing the app, save test-profile hashes (never contents).
function Get-TestProfileHashes {
    $items = [ordered]@{}
    if (Test-Path -LiteralPath $profile) {
        Get-ChildItem -LiteralPath $profile -Recurse -File | Sort-Object FullName | ForEach-Object {
            $items[$_.FullName.Substring($profile.Length)] = (Get-FileHash -LiteralPath $_.FullName -Algorithm SHA256).Hash
        }
    }
    return ($items | ConvertTo-Json -Compress)
}
$beforeRepair = Get-TestProfileHashes
$beforeRepair | Set-Content -LiteralPath (Join-Path $evidence 'profile-before-repair.json')
Start-Process -FilePath $installer -ArgumentList @('/NORESTART', ('/LOG="{0}"' -f (Join-Path $evidence 'repair.log'))) -Wait
# Close onboarding again before comparing; record any legitimate app preference write.
if ((Get-TestProfileHashes) -ne $beforeRepair) { throw 'Profile changed: inspect; do not delete it' }
& $buildPython (Join-Path $candidate 'tools/prepare_installer_fixtures.py') --output $fixtures --verify
if ($LASTEXITCODE) { throw 'Fixture changed: stop' }

# Close GUI; perform explicit uninstall of ONLY this new test installation.
$beforeUninstall = Get-TestProfileHashes
$uninstaller = Join-Path $installed 'unins000.exe'
Start-Process -FilePath $uninstaller -ArgumentList @('/NORESTART', ('/LOG="{0}"' -f (Join-Path $evidence 'uninstall.log'))) -Wait
if (Test-Path -LiteralPath $installedExe) { throw 'Uninstall did not remove the product EXE' }
if ((Get-TestProfileHashes) -ne $beforeUninstall) { throw 'Test-profile data changed: stop' }
& $buildPython (Join-Path $candidate 'tools/prepare_installer_fixtures.py') --output $fixtures --verify
if ($LASTEXITCODE) { throw 'Fixture changed: stop' }
```

During reinstall, uncheck the post-install launch checkbox if checking profile
byte preservation; otherwise the GUI can legitimately update preferences. Do not
compare while a process is running. Windows startup registration must be checked
in the isolated account only; original account's HKCU is not part of this test.

## Return evidence and stop

Return regression results/skip reasons, native-source-tests.log,
frozen-acceptance.log, compiler.log, both provenance JSONs, summary and manual
PASS/FAIL/BLOCKED matrix. Do not send profiles, DPAPI files, tokens, real
SavedVariables or private config. Provide screenshots only with synthetic data.

A compiled installer is not approval of 0.2.0. Signing, real-game compatibility,
true upgrade and any other critical blocked test must remain explicitly pending.
