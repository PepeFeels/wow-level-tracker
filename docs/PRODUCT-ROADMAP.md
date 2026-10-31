# Windows product roadmap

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
No new native EXE, Inno installer, signing or real Discord result is available.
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
- Existing receiver policy is pilot-restricted. Public Discord onboarding requires
  a development-only policy review; do not weaken or change live authorization.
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
