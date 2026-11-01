# Windows product roadmap

## OAuth staging v2 Ubuntu completion audit — 2026-11-01

Read-only Ubuntu verification confirmed that the five installed runtime files
and systemd unit match the approved archive, Python 3.14 imports pass, and the
unit remains disabled/inactive with no listener on 18871. The available SSH
identity has neither sudo nor read access to the protected ZIP, database or env,
so database schema and Client/Guild ID equality remain blocked. Existing private
HTTPS routes target 18868/18869 while 443 remains on Home Assistant; none targets
18871, and no route change is authorized. No configuration, credential, service,
route, database or integration changed. First private test is **NO-GO**; see
`docs/audit/OAUTH-STAGING-V2-UBUNTU-COMPLETION-2026-11-01.md`.

## Isolated OAuth staging v2 package — 2026-11-01

Prepared a new undeployed source package for `127.0.0.1:18871` using only
`/opt/wlt-oauth-staging-v2`, `/var/lib/wlt-oauth-staging-v2/staging.db`,
`/etc/wlt-oauth-staging-v2` and `wlt-oauth-staging-v2.service`. The unit hides
the existing 18870 staging and pilot code/data trees and grants write access
only to its own data directory. External systemd credentials, hash/manifest
preflight, approval-gated Ubuntu commands and preservation-only rollback are
documented. Four v2 isolation tests and 74 selected synthetic authorization
tests passed; packaging smoke and integrity checks passed on Python 3.12.10.
Nothing was transferred, installed, started, enabled, committed or published.

## Isolated guild-authorization staging package — 2026-11-01

Prepared an undeployed, allowlisted OAuth staging ZIP for loopback
`127.0.0.1:18870` with a dedicated synthetic `staging.db`, nonsecret environment
template, systemd credential delivery and installation/rollback instructions.
The service can write only `/var/lib/wlt-oauth-staging` and cannot access the
known pilot state directory. The current `oauth_receiver.py` differs from the
reported 2026-10-24 server hash; `membership.py` is identical. Seventy-four
selected synthetic tests, syntax compilation, manifest/member verification and
an extracted-package smoke passed on Python 3.12.10. Native DPAPI and Ubuntu
Python 3.14.4/systemd checks remain manual gates. No server, route, service,
GuildOS component, installer, commit or release was changed.

## Discord guild membership authorization — 2026-11-01

The development receiver now authorizes membership in Discord guild
`1549012880215638086` instead of a per-user allowlist. It verifies membership
server-side with its systemd-provided bot credential on OAuth, handoff and each
authenticated data/capability operation; local logout and owner-scoped token
revocation remain available during Discord outages because they only reduce
access. Uncertain Discord responses fail closed. OAuth uses
`identify` only. Rate limits do not trust forwarded client-IP headers. The
Tailscale receiver address/callback contract remains unchanged, and no live
service, Tailscale route, Funnel route or Discord registration was changed. See
`docs/audit/DISCORD-GUILD-MEMBERSHIP-AUTHORIZATION-2026-11-01.md`.

## Qt 1.1.0 private beta safety review — 2026-11-01

Final package review confirmed per-user install, onboarding, autostart and
autosync gating. The Windows client reads SavedVariables without writing them;
addon placement is explicit and allowlisted to two product files. `Interface:
16001` matches reports for WoW Forever beta 1.60.1 but is not a compatibility
guarantee. A user-reported beta issue describes SavedVariables not reloading
after restart, while this addon initializes an empty database if the game
runtime global is nil. Therefore addon trials must use a disposable game profile
and synthetic data until persistence is verified. The customer bundle now says
this prominently and excludes internal test-run documentation. No binaries
were rebuilt. See the final preparation audit and package `KNOWN-LIMITATIONS.md`.

## Qt 1.1.0 private beta preparation — 2026-11-01

Prepared a local review package for a limited group of known recipients using
the existing Tailscale receiver. Its address is intentional and accepted for
this distribution; the configuration was left unchanged. The Run15 installer
and Qt EXE hashes were reverified and staged with a two-file beta addon archive,
user documentation and checksums. Operator-reported Run15 results are I05,
I06, I09, I11 and I13 PASS; I01 PASS applies to an earlier installer. The full
suite is not green, the addon TOC interface value and real game behavior remain
unverified, and several acceptance cases are outstanding. Candidate remains
unsigned and unpublished. See
`docs/audit/QT-1.1.0-FINAL-PREPARATION-2026-11-01.md`.

## Qt 1.1.0 Run15 installer hash consistency — 2026-11-01

Run13's installer and acceptance config had the corrected installer hash, but
the suite retained the prior hash literal. The suite now derives the current
installer hash from its config, and the ISO builder checks the actual installer,
generated config and test-script references before staging. Run15 is separately
built and its extracted manifest/configuration verified; it has not been
mounted or run. See
`docs/audit/QT-1.1.0-RUN15-INSTALLER-HASH-CONSISTENCY-2026-11-01.md`.

## Qt 1.1.0 Run13 Inno setup initialization fix — 2026-11-01

Run12 I06 exposed an early-callback failure: `InitializeSetup` reached an
ownership helper that expanded `{app}` before Inno initialized the app path.
The callback now checks the owner marker at the fixed per-user default path;
later install and uninstall checks retain their selected-path ownership and
reparse protections. I05 no longer requires installer-change approval because
it does not invoke Setup. A new installer and separately hashed Run13 ISO were
compiled and locally verified with the unchanged Qt EXE. VM installation
acceptance is still required for every Setup scenario (I01, I02, I03, I06,
I08, I09, I10 and I13); clean-start scenarios need a verified clean baseline.
Run13 has not been mounted. See
`docs/audit/QT-1.1.0-RUN13-INNO-INITIALIZESETUP-FIX-2026-11-01.md`.

## Qt 1.1.0 Run12 I05 / Inno diagnostics — 2026-11-01

Run11 I05 unnecessarily invoked Setup repair before the background
single-instance test; that call returned exit code 1 and prevented the actual
I05 assertions. I05 now verifies the existing I01 installation and autostart,
then tests process behavior without invoking Setup. Setup failures in repair or
package replacement scenarios now include Inno log diagnostics. Run12 is
locally packaged and verified but has not been mounted or run in Windows; the
old Run11 exit code's underlying Inno cause remains unknown because its log was
not available. Remaining clean-baseline requirements and test results are in
`docs/audit/QT-1.1.0-RUN12-I05-INNO-DIAGNOSTICS-2026-11-01.md`.

## Qt 1.1.0 Run11 suite — 2026-11-01

Run11 is the current verified acceptance package. Its in-guest orchestrator
checks the interactive standard account, HKCU/profile identity, offline state,
artifact hashes and ISO manifest before each case; records PASS/FAIL/BLOCKED;
and gates process stop, installer replacement, registry changes, addon install
and uninstall separately. I09 tests package replacement from the previous
same-version Build 7 Qt installer; I11 uses a synthetic tree and the actual Qt
GUI. Run11 is not mounted or run. The operator reports Run7 AccountCheck and
I01 PASS. See `docs/audit/QT-1.1.0-RUN11-ACCEPTANCE-SUITE-2026-11-01.md`.

## Qt 1.1.0 Run10 acceptance automation — 2026-11-01

Prepared a single `suite.ps1` runner and a real interactive I11 synthetic-addon
test in a new, separately hashed Run10 ISO. It verifies the logged-in standard
account and ISO manifest before each scenario, records PASS/FAIL/BLOCKED and
diagnostics, and gates installer, registry, process, addon and uninstall
mutations with explicit approval switches. I09 updates from the earlier
same-version Build 7 package; this verifies package replacement but not a
semantic version increase. Run10 has not been mounted or run in Windows. The
operator reports Run7 AccountCheck and I01 PASS. Remaining Windows cases are
still unexecuted; see `docs/audit/QT-1.1.0-RUN10-ACCEPTANCE-SUITE-2026-11-01.md`.

## Qt 1.1.0 publication checkpoint — 2026-11-01

Run7 I01 is reported by the operator as PASS (exit 0); this workspace did not
independently repeat it. Current candidate and installer hashes were
recomputed. Focused Qt, installer-safety, addon, source-package and PowerShell
acceptance regressions pass, but the broad local suite previously reported
190 errors and has not been rerun after the narrow source-package scanner fix.
SSH to the test guest's existing `127.0.0.1:2222` forward is unavailable, so
the remaining Windows scenarios, including addon installation, upgrade, repair
and uninstall, remain **BLOCKED — MANUAL VERIFICATION REQUIRED**. The Qt EXE
and installer remain unsigned test candidates; v1.1.0 is **NOT READY TO
PUBLISH**. See `docs/audit/QT-1.1.0-RELEASE-READINESS-2026-11-01.md` and the
local-only draft in `docs/release/v1.1.0-github-release-draft.md`.

## Qt 1.1.0 VM readiness follow-up — 2026-11-01

The pre-isolation VM backup and both final artifact hashes remain valid. A
three-file, host-verified transfer ISO and read-only guest preflight script are
prepared but not attached or run. Network/shared folders/drag-and-drop remain
off, but VirtualBox text clipboard has returned to bidirectional and must be
disabled before acceptance. Guest Phase A evidence and a non-admin guest
`WLTInstallerTest` account remain **BLOCKED — MANUAL VERIFICATION REQUIRED**.
No install, account creation, process stop or guest mutation occurred. See
`docs/audit/QT-1.1.0-VM-READINESS-2026-11-01.md`.

## Qt 1.1.0 VM preflight — 2026-11-01

The VM was subsequently backed up to D: with all 15 files SHA-256 verified,
isolated from network/clipboard/drag-and-drop/shared folders, and started.
It reached the `WLTTest` sign-in screen. No verified guest credential is
available, so account privilege, profiles and sensitive-data inventory remain
**BLOCKED — MANUAL VERIFICATION REQUIRED**. No installer was transferred or
run. See `docs/audit/QT-1.1.0-VM-ISOLATION-2026-11-01.md`.

Both final candidate SHA-256 values and the installer payload/provenance hashes
were reverified. Read-only VirtualBox inspection found `WLT-Windows11-Test`
powered off with three snapshots, but its current NAT connection, bidirectional
clipboard, clipboard file transfers and drag and drop violate the required
offline isolation. Guest identity, disposable account, data inventory and
independent snapshot backup remain unverified. Installation acceptance I01–I16
is **BLOCKED — MANUAL VERIFICATION REQUIRED**. See
`docs/audit/QT-1.1.0-VM-PREFLIGHT-2026-11-01.md`. At that initial preflight,
no guest or VM configuration was changed and no installer was run.

## Current Qt 1.1.0 integration status ? 2026-11-01

The final Qt candidate passed 168 required native source tests and all five frozen
command tests under CPython 3.12.10. The full local suite passed 454 tests with
13 skips. The final Qt-only Inno Setup installer compiled successfully without
warnings using signed Inno Setup 6.7.3. Candidate and installer payload provenance
passed verification. A known Build 7 Run entry is conservatively blocked from Qt autostart until its identity is verified. A Windows 11 VM was found but fails the isolation preflight, so
install/upgrade/rollback/uninstall and DPI acceptance remain unexecuted. The
EXE and installer are unsigned; seven Lua-runtime checks remain blocked because
no Lua runtime is available. This is not a PROD-ready release. See
`docs/audit/PHASE-1.1-QT-INTEGRATION.md` and
`docs/audit/QT-1.1.0-INSTALLATION-ACCEPTANCE-PLAN.md` for hashes and test gates.
## Current state

Discord staging PNG panel source, isolated unit/timer templates and synthetic
tests are prepared on `feature/v1.1.0`; see
[Discord staging panel](DISCORD-STAGING-PANEL.md). The operator reports an Ubuntu
staging service and two failed publication attempts. The private state remains
`pending` without a message ID, and the timer is disabled. Source diagnostics
now distinguish Discord HTTP errors from uncertain transport outcomes. Ubuntu
tests identified urllib's default User-Agent as the cause of HTTP 403; the
staging client now sends an explicit User-Agent for POST and PATCH. Live post/edit
acceptance remains **BLOCKED — MANUAL VERIFICATION REQUIRED**.

The latest verified Windows Qt/OAuth staging results and the next-session plan
are recorded in [the 2026-10-30 checkpoint](DEVELOPMENT-CHECKPOINT-2026-10-30.md).
The earlier phase notes below describe the state at their respective times.

Qt phase 3.4 produced an offline [OAuth staging ZIP package](QT-OAUTH-STAGING-PACKAGE.md)
from an explicit runtime allowlist, with per-file SHA-256 manifest and an
external ZIP hash. It was smoke-tested with Python 3.12.10; Ubuntu and Python
3.14.4 checks remain manual gates before any deployment.

Qt phase 3.3 has a prepared, undeployed [isolated OAuth staging plan](QT-OAUTH-STAGING-PREP.md)
and systemd credential templates. A guarded staging launch mode is in source;
the phase 3.1 EXE predates it and requires a later rebuild before staging use.
Ubuntu, Tailscale and Discord provisioning remain unapproved and unverified.

Qt phase 3.2 local staging [inventory](QT-STAGING-INVENTORY.md) is complete.
OAuth service credentials, distinct HTTPS origin, disposable database and
standard Windows test profile remain unverified external gates.

Qt phase 3.1 has a separate frozen Windows development candidate. See
[Qt Windows candidate](QT-WINDOWS-CANDIDATE.md). It is not a release or
installed-client replacement.

Qt phase 2.2 has a synthetic Windows integration suite and a controlled
[staging test plan](QT-STAGING-TEST-PLAN.md). Real end-to-end acceptance is
blocked pending staging accounts, receiver and disposable game/test machine.

Phase 2.1 audit: native DPAPI tests pass under ordinary user PowerShell; the
Discord display-name contract remains an approval-dependent presentation gap.

PySide6 phase 2 has an integrated source candidate, but is not accepted as a
working Windows replacement. See [Qt phase 2](QT-PHASE-2.md) for blockers.

PySide6 phase 1.1 visual prototype captured and reviewed locally; see
[phase 1.1](QT-PHASE-1-1.md). Backend integration remains outside this phase.

PySide6 migration phase 1: separate offline prototype and architecture note
added on `feature/v1.1.0`; native GUI/screenshot acceptance remains blocked.
See [Qt phase 1](QT-PHASE-1.md). No phase 2 integration is authorized.

- Version: **0.2.0 — development foundations; milestone not accepted on Windows**.
- Branch: `feature/v1.1.0`, created locally from `fix/issue-15-formatting` on
  2026-10-30. This is a development target, not a claim that the product is
  already version 1.1.0 or ready for ordinary users.
- Baseline: `64dbefa3491f280a2de8426202e412d1e5f522f2`.
- Target: 1.1.0 only after automated, native/manual and publication gates pass.
- Latest task authorizes this isolated development branch and a draft PR for
  Issue #15. The GitHub connector has repository access; shell SSH remains blocked.
  No merge, release, deployment, panel/GuildOS edits or Build 7 replacement.

## Focused gap analysis and completed source work

Issue #15 is now the main specification. Its complete inventory, requirement
coverage, external blockers and native acceptance handoff are in
[Immersive Classic development and acceptance](ISSUE-15-IMMERSIVE-CLASSIC.md).
Classic Navy shell, tray implementation, Credential Manager integration, setup,
stable-write observation, sync diagnostics, explicit acknowledged unregister,
addon transactions and opt-in uninstall cleanup have source implementations.
They are not install acceptance. Native EXE build and frozen development checks
now pass in Windows CI. Signed/channel-aware application updating is
not implemented pending approved trust/signing/feed resources. Cinzel is not
bundled. No verified Setup or RC has been produced. Earlier milestone rows
below remain historical planning and must not override this Issue #15 audit.

Existing: Tk GUI, per-receiver profile reuse, DPAPI, OAuth/enrollment,
character-token sync, bounded retries, autostart and single-instance guard.
These are reused; historical tests are not current acceptance evidence.

Added in 0.2.0: authoritative version, title/About and native version metadata;
read-only installation discovery using registry/standard/alternative-drive hints,
nonstandard client layouts, persistent validated choice and GUI Browse/selection;
Inno Setup foundation with per-user shortcuts, product-only uninstall, fallback
protection, startup cleanup and bundled addon assets; provenance-gated installer
builder; manual-only Windows candidate CI; targeted detection/installer tests.

## Milestones and remaining requirements

| Version | Status / next requirements |
|---|---|
| 0.2.x | Source foundations implemented. Native compiler, installer smoke, fresh install, upgrade, repair, uninstall, detection, UI/DPI and version-resource acceptance blocked. |
| 0.3.x | Transactional addon install/update/repair, ownership checks, replaced-file backups, rollback, running-game deferral, narrow elevation for protected folders; real TOC/API verification. |
| 0.4.x | Reuse startup; minimized launch, tray Open/Pause/Resume, restart recovery and real Windows login/reboot tests. |
| 0.5.x | Reuse sync; multi-account SavedVariables discovery/choice, last-sync status, consent gating and outage acceptance. No real-time gameplay promise. |
| 0.6.x | Guided Discord connection/registration/reconnection and explicit auto-sync consent using existing OAuth. |
| 0.7.x | Final status/settings layout and comprehensive native readability/DPI tests. |
| 0.8.x | Authenticated update manifest/artifacts, approved updates, upgrade recovery, addon coordination and native repair/uninstall acceptance. |
| 0.9.x | Full Python/Lua/native suites, clean-machine and Build 7 upgrade testing without damaging fallback. |
| 1.0.0 | Stable release candidate only after explicit acceptance approval. |
| 1.1.0 | All release criteria including real game/Discord/sync/reboot/update checks and publication approval. |

## Test status

Latest Windows CI is **green**: native build/frozen acceptance run 41098194825,
CPython 3.12.10 and locked dependencies. Windows full-source preview run
41098194641: **356 run, 348 passed, 8 optional skips, zero failures/errors**.
Strict original GUI tests and new high-DPI matrix passed after canonical path,
LF checkout and temporary hosted-desktop fixes. Desktop restoration was verified.
A native EXE/evidence ZIP is linked with its checksum in the Issue #15 audit.
There is no Setup installer yet. WLTTest install/uninstall/login/upgrade, real
staging Discord, signed updater and Forever acceptance remain blocked. Records
below retain the preceding failed/pending phases rather than overriding this result.

PR #16 is open as draft. Initial GitHub Linux+Lua CI: **352 run, 333 passed,
19 skips, zero failures/errors**. Initial Windows preview CI failed (45
subtest/assertion failures, 1 error, 8 skips); native builder correctly stopped
without EXE. Follow-up addresses canonical 8.3 paths, exact LF checkout bytes
and a sufficient temporary supported desktop on disposable GitHub-hosted runners
only. It does not relax tests or application geometry. Rerun required; see the
Issue #15 audit for actual run IDs and results.
Follow-up Linux regression after those fixes: **356 run, 337 passed, 19 skips,
zero failures/errors**. Frozen Credential Manager smoke is now required in
addition to legacy DPAPI checks; Windows rerun is pending.

Issue #15 review regression: **349 run, 330 passed, 19 native/frozen skips,
0 failures/errors**, evidence `build/issue15-review-linux/results.json` and
`regression.log`. Six focused Immersive controller tests passed after the final
setup change. Compilation, diff checks and four source-package tests passed.
Native tests are **BLOCKED — MANUAL VERIFICATION REQUIRED**, not passed.
This was a historical checkpoint. Later Qt candidate/installer evidence is recorded at the top of this roadmap and in the audit report; signing and real Discord acceptance remain outstanding.
After the full run, startup/receiver follow-up executed 20 tests: 17 passed,
3 native skips, zero failures/errors. Foreign generic startup entries are now
refused even for manual enable; Build 7's separate value remains preserved.
The older results below are historical checkpoints, not current RC acceptance.

Focused native GUI follow-up: user reports a CPython 3.12.10 Windows run of
181 tests with three GUI failures. A minimal source candidate requests two table
rows and removes the unused receiver-error row; original native tests are
unchanged. Initial geometry failure awaits actual desktop/maxsize diagnostics.
Relevant Linux verification: **38 run, 35 passed, 3 native skips, 0 errors/failures**.
Windows rerun is **BLOCKED — MANUAL VERIFICATION REQUIRED**; no passing Windows
result is inferred. See [GUI fix handoff](GUI-NATIVE-FIX-0.2.0.md).

Current ver2 regression (2026-10-30, project venv, Linux Python 3.14.4,
Pillow 11.3.0 and existing verified Lua 5.1.5): **311 run, 295 passed,
0 failures, 0 errors, 16 skipped**. Evidence:
`build/ver2-linux-verified-20261030/results.json` and `regression.log`.
The skipped native Windows/frozen tests remain **BLOCKED — MANUAL VERIFICATION
REQUIRED**. Targeted installer/safety/source-package tests: **18 passed**.
`compileall` and `git diff --check` passed. Earlier attempts with sandbox-blocked
sockets and system Python without Pillow failed; they are not acceptance evidence.
No native EXE/installer has been built or installed. VM startup and prerequisites
are detailed in [Version 2 handoff](VER2-WINDOWS-HANDOFF.md).

Historical full Python/Lua regression from the unpacked source verification archive
(2026-10-28, Linux Python 3.14.4): **310 run, 294 passed, 0 failures, 0 errors,
16 skipped**. Skips require native Windows DPAPI/Tk/mutex or a frozen Windows EXE.
The existing verified Lua 5.1.5 ran all Lua scenarios. Evidence:
`build/product-0.2.0-installer-verification-20261028/results.json` and `regression.log`.
Targeted installer/safety/source-package tests: **18 passed, 0 failed, 0 skipped**.
Archive tests check reproducible source ZIP bytes, per-file manifests, private-file
exclusion and refusal to overwrite existing output; installer tests use a simulated
compiler, never a real Windows installation. `compileall` and `git diff --check`
passed. Native Windows/PowerShell/Inno execution has NOT occurred; no real EXE or
installer was built. The prior 300-test run remains historical evidence only.

## BLOCKED — MANUAL VERIFICATION REQUIRED

- VM startup is now explicitly approved for WLT-Windows11-Test, but the current
  environment has no VirtualBox executable or usable host connection. The
  discovered protected IPC module allows ping only. No VM was started; no native
  tests ran. See VER2-WINDOWS-HANDOFF.md for access findings and next steps.
- Subsequent user-supplied existing SSH tunnel: WLTTest@127.0.0.1:2223. The
  connection attempt exits 255 before authentication because the local SSH
  client rejects permissions on /etc/ssh/ssh_config.d/20-systemd-ssh-proxy.conf.
  No protected-file change or configuration bypass was attempted. The existing
  source archive and all 137 members were reverified; native build/tests remain
  blocked pending a limited approved handoff. WLTTest differs from the current
  verifier's required WLTInstallerTest account and needs isolated-account review.
- Native Windows 10/11 x64 compilation, PE resources, frozen DPAPI/Tk acceptance,
  GUI fit/readability at supported DPI, registry discovery and mutex lifecycle.
- Provision an approved Inno Setup compiler and its independently verified SHA-256.
- Fresh install without Python; informed onboarding; same-version repair; uninstall
  with profile/SavedVariables/fallback startup preserved; supported upgrades.
- Build 7 inventory and isolated upgrade/rollback test. Never overwrite fallback.
- Real Forever client executable/data layout, addon TOC/API, addon loading,
  SavedVariables generation, Discord enrollment and token sync against an approved
  test receiver. No production test has been performed.
- Windows sign-out/login/reboot and background recovery.
- Code signing and trusted update metadata; final release publication approval.

## Known risks

- Native installer/GUI behavior, safe same-version repair and upgrade rollback are
  unverified. The installer is not ready for ordinary users or public distribution.
- Structural discovery does not prove Forever compatibility or select which of
  several WoW accounts should sync. No addon/game files are modified at this stage.
- The guild-membership policy change is development-only and not deployed. The
  server bot credential and API access must be verified before the service can
  start; no public Funnel activation is authorized.
- The new Settings choices and onboarding entry point need native layout/DPI tests.
- Signed artifacts, authenticated update manifests, and byte-for-byte installer
  reproducibility have no evidence yet. Compiler hash is supplied out of band.

## Installer verification preparation

Permanent GuildOS non-management instructions are in AGENTS.md, with targeted
installer safety tests. Existing source packaging/verifier tools now prepare an
isolated account, provenance-checked compiler/build, exact product ownership and
synthetic preservation fixtures. See
[Windows installer verification](WINDOWS-INSTALLER-VERIFICATION.md) for prerequisites,
GitHub dispatch blockers, exact local commands and the acceptance matrix.
No native build, installation or acceptance has been executed in this session.
Forward upgrade/Build 7 migration is not implemented or inferred from reinstall.

## v1.1.0 development session — 2026-10-30

- The requested local branch `feature/v1.1.0` was created from the clean
  `fix/issue-15-formatting` head. `main` was not changed.
- Replaced the stale root README with an accurate product/status overview and
  added `docs/INSTALLATION-1.1.0-SV.md`. These documents describe intended use
  and acceptance; they do not represent a built installer or passed tests.
- No native build or regression could run in this environment: `py.exe` and
  `python.exe` are Windows Store stubs that Windows refuses to execute, and no
  `ISCC.exe` was found in PATH. Existing historical evidence remains historical.
- No verified Inno Setup compiler/hash, approved staging OAuth/test receiver,
  isolated Windows account/VM, or live Forever test client is available here.
  Installer creation, staging Discord and panel verification, login/reboot,
  upgrade/repair/uninstall and game compatibility therefore remain
  **BLOCKED — MANUAL VERIFICATION REQUIRED**. No product version bump is made
  until the persistent release gates have actual passing evidence.
The currently prepared path requires the separate WLTInstallerTest account/VM.

## Next engineering action

Obtain native evidence for 0.2.0 before accepting its user-facing milestone and
advancing the patch version. Do not run tests on a production client. In a fresh
Windows source checkout and pre-provisioned locked CPython 3.12.10 build venv:

```powershell
& $buildPython -I -B tools/build_windows_beta.py --expected-python 3.12.10
& $buildPython tools/build_windows_installer.py --candidate build/windows-beta/WoWForeverLevelTracker.exe --evidence build/windows-beta-work/provenance.json --compiler $approvedIscc --compiler-sha256 $approvedIsccSha256 --output dist/windows-installer-candidate
```

Both builders refuse previous output. Review `provenance.json`, native test logs,
installer compiler log, `installer-provenance.json` and SHA256SUMS. These commands
produce an unsigned candidate only; installation requires the isolated Windows
acceptance procedure, not an assumption that compilation succeeded.
