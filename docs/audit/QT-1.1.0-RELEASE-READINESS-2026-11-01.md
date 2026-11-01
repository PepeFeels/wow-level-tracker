# Qt 1.1.0 release readiness checkpoint — 2026-11-01

Status: **NOT READY TO PUBLISH**. This is a local audit/draft only; no commit,
tag, release, upload, VM change, or production access was performed.

## Candidate identity

| Artifact | Path | SHA-256 | Result |
|---|---|---|---|
| Qt EXE | `build/qt-candidates/qt-dev-20261101-123300-autostartfix2/dist/PepeLevelTrackerQt.exe` | `49b86e28b993b8a2f609a4e4973d159278abfb13b20d5e0e0ac3df946061bc41` | PASS, hash recomputed |
| Inno installer | `dist/qt-installers/qt-dev-20261101-124500-autostartfix2/PepeLevelTrackerQt-1.1.0-Setup.exe` | `0b07944b53b6132f4d7e82525ed71e8255fd0847e4caff0c5f9b97f73928abe6` | PASS, hash recomputed |
| Run7 acceptance ISO | `build/qt-vm-acceptance-20261101-autostartfix2-run7-installlocation-normalize/PepeLevelTrackerQt-1.1.0-VM-ACCEPTANCE.iso` | `6ca9582790e7bf645ba97e0c4bf59d434fec7cb311c36e12133f84cb98e97f50` | PASS, hash recomputed |

Installer provenance calls this an **unsigned test candidate** and explicitly
does not verify installation acceptance or signing. The installer payload
manifest contains the Qt EXE, product metadata, owner marker, and exactly the
two allowlisted `GuildLevelTracker` addon files. This proves packaging only;
it does not prove installation into a WoW tree.

## Executed local verification

- Focused Python suite: 62 tests passed, 0 failed.
- Qt client/synthetic integration suite: 36 tests passed, 0 failed; it covers
  persisted autosync defaults, gated automatic sends, preference/profile
  preservation, and synthetic backend delegation.
- Addon/installer safety suite: 50 tests, 43 passed, 7 skipped, 0 failed.
- PowerShell parser: 0 syntax errors in `qt_vm_acceptance.ps1`,
  `qt_vm_acceptance_checks.ps1`, `qt_vm_acceptance_bootstrap.ps1`, and
  `qt_vm_acceptance_checks_regression.ps1`.
- Acceptance-check regressions: 16 expected outcomes; correct uninstall record,
  trailing slash, irrelevant invalid paths, malformed/duplicate product records,
  and autosync boolean cases behaved as expected.
- Source-verification package tests: 4 passed after narrowing a scanner
  exception for the fixed, non-secret SID of `WLTInstallerTest` to the single
  acceptance script. The generic token-shaped-literal rejection test still
  passes.
- `git diff --check`: passed (only line-ending normalization warnings).
- Broader full suite previously run in this workspace: 460 tests, 13 skipped,
  190 errors. Two source-package errors were reproduced and fixed as above, but
  the entire suite has not been rerun since that fix. Other observed error
  classes include unavailable DPAPI/Credential Manager in the sandbox identity
  and missing Tcl `init.tcl`. The full suite is **not a pass** and still needs a
  supported Windows user environment plus a clean complete rerun.

## I02/I03/I05/I06/I08/I09/I10/I13 execution plan

Do not combine state-changing scenarios in one profile. `I02`, `I03`, `I08`,
and `I10` begin from a clean product state; `I03`/`I08` add registry fixtures,
and `I10` adds a synthetic legacy profile. `I05` exercises live process
singleton behavior and terminates its test process. `I06` performs repeated
repair/setup while changing startup state. `I09` writes a synthetic Qt profile
and DPAPI fixture; the current script does not establish a true prior Qt
installation before seeding, so it is not valid upgrade evidence until fixed.
`I13` uninstalls and is destructive. Keep each clean-state scenario on a
separate disposable VM/profile baseline, and take independent evidence before
and after. No snapshot restore is authorized in this task.

| Scenario | Clean product state? | Can share a profile/run? | Main risk / gate |
|---|---:|---|---|
| I02 startup OFF | Yes | No, isolate from other clean installs | Installs product; changes HKCU and files |
| I03 foreign Run preservation | Yes | No | Writes foreign HKCU Run fixture |
| I05 singleton/background | Installed product required | Only after a verified install, in a dedicated run | Starts and stops processes; ensure no concurrent Tk/Qt sync |
| I06 repair ON/OFF | Installed product required | Internally sequential; dedicated profile only | Repeated setup/registry mutations |
| I08 Build 7 startup refusal | Yes | No | Writes synthetic Run entry; never use WLTTest |
| I09 existing Qt profile preservation | Existing Qt profile required | No, until harness establishes real pre-upgrade state | Current harness seeds profile without prior install; currently invalid as upgrade test |
| I10 legacy preference fallback | Clean product; synthetic legacy fixture | Dedicated profile only | Creates synthetic legacy profile and game file |
| I13 uninstall preservation | Installed product required | Last test in its own disposable baseline | Destructive uninstall; explicit authorization required |

The shortest safe sequence is two clean baselines plus isolated installed-state
baselines: (A) I02, (B) I03, (C) I08, (D) I10, (E) I01 then I05 and I06, (F)
true v0.2.0 synthetic upgrade then corrected I09, and (G) fresh install then
I13 last. The current VM access is unavailable, and snapshots may not be
restored under the current authorization. Do not run the scenario launcher
against a potentially dirty account.

The acceptance plan's addon test is **I11**, not among the requested IDs. The
installer packages addon files under its per-user application directory; actual
copy/update/refusal behavior in a disposable WoW-like tree remains unverified.
The run7 `I01` result is reported by the owner as PASS (exit 0), but this audit
did not independently re-run it.

## VM access and safe handoff

Read-only TCP check to `127.0.0.1:2222` returned `False`; SSH was not attempted.
No account identity/session can be verified from this host right now. The
existing Windows session must remain interactive as `WLTInstallerTest`; do not
run via GuestControl or as another account.

After the VM console is available and the mounted verified ISO is confirmed,
run this account/session preflight in an interactive PowerShell window before
any scenario:

```powershell
& 'D:\run-acceptance.ps1' -Scenario AccountCheck
```

If the ISO has another drive letter, substitute its verified letter. It checks
identity, privilege, session, offline state and hashes, and creates an
acceptance-evidence directory under the current test profile; it does not
install the product. Each installation, repair, process-stop, profile-fixture,
or uninstall scenario requires its own clean state and explicit approval where
destructive actions are involved.

## Release blockers

P0 blockers: signed/publisher-verified installer; supported full suite passing;
native Windows acceptance for upgrade/repair/uninstall and actual addon install;
synthetic credential/profile preservation; test of no cross-client concurrent
sync; and validated Windows-user documentation. Staging OAuth and real game
compatibility are separate gates and must not be inferred from offline tests.
The existing README, Swedish installation guide, and user guide already state
that this is an unsigned development candidate and do not claim release-ready
acceptance. A GitHub Release text draft is in
`docs/release/v1.1.0-github-release-draft.md`; do not publish it until blockers
are closed and publication is separately approved.
