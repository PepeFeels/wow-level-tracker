# Qt v1.1.0 integration and release readiness

Date: 2026-11-01
Branch: `feature/v1.1.0`
Git HEAD: `97089b73fa5fe63e41bc98e6b35782a77d6be2fa` (working tree contains local changes)
Decision: **NOT READY FOR PROD**

## Executive summary

The Qt client now has a separate 1.1.0 version contract, profile-preference continuity, a provenance-gated payload builder, and a Qt-only Inno Setup installer candidate. The final EXE passed 168 required native source tests and all five frozen command tests. Inno Setup 6.7.3 was found with a valid vendor Authenticode signature; the final installer compiled without warnings and its payload manifest and provenance passed verification. The full local suite passed 454 tests with 13 skips. The current tree is not release-ready: no disposable Windows installation VM is available and the app/installer are unsigned. Real OAuth/staging, target WoW Forever runtime compatibility, actual install/upgrade/rollback/uninstall and visual checks at 100/125/150% DPI remain unverified or blocked.

The legacy Tk application version remains `0.2.0`; `windows/WoWForeverLevelTracker.iss` and `tools/build_windows_installer.py` were not changed. The shared `windows/windows_startup.py` gained opt-in Qt startup behavior; default Tk identity and behavior are retained. Qt uses the shared Run value only for verified transition from an owned Tk installation, to avoid two clients starting at sign-in. Unknown values are preserved. The native installer transition and rollback behavior still require Windows VM acceptance.

## Candidate and installer evidence

- Final Qt candidate: `build/qt-candidates/qt-dev-20261101-010350-build7guard/dist/PepeLevelTrackerQt.exe`
- EXE SHA-256: `73b0f613a52614dc9fccc5286cd3d78653c3eec35d4bd0b2f76b669fbb7d48a4`
- Candidate provenance: `build/qt-candidates/qt-dev-20261101-010350-build7guard/work/provenance.json`
- Candidate provenance SHA-256: `23b730d9b70b706cb994adcbffbdd678d127b2573996692d41a45736daf061b0`
- Qt setup candidate: `dist/qt-installers/qt-dev-20261101-010350-build7guard/PepeLevelTrackerQt-1.1.0-Setup.exe`
- Installer SHA-256: `0810dd631f750a8e1bc61d33d2e0270288a33bf09d5a31f482d64a11b795e90d`
- Installer provenance: `dist/qt-installers/qt-dev-20261101-010350-build7guard/installer-provenance.json`
- Installer provenance SHA-256: `900da4b45b9e665b6b4545f54ae652b0e66c2b117566066020e7c29c0cc37f3b`
- Installer script SHA-256: `258d24315f36ba8537412b051388bb1ed410ce3e5f055bae561f23e6525800ac`
- Inno compiler: installed per-user. `ISCC.exe` SHA-256 `0a8757031b33777e4c9cbffee40f11a5062b36d25cbe144c1db73b6102b80ad7`, Authenticode `Valid`, signer Pyrsys B.V. The signed `ISCmplr.dll` identifies compiler version 6.7.3 and is Authenticode `Valid` (SHA-256 `85a1e3090d3a5b85319f001b7c8f9ecfad45f37eff030a67bbe29ef58b7aa2c3`). `ISCC.exe`'s own PE version resource is `0.0.0.0`; exact version was established from the signed compiler module, not that PE field.
- Build runtime: Windows 11 x64, CPython 3.12.10, PyInstaller 6.22.3, PySide6 6.12.0; all 14 locked distributions matched. `pip` is the only additional distribution allowed by the validator.
- Candidate source gate: 168 tests, 0 skipped, 0 failures, 0 errors. Frozen gate: 5/5 (`--version`, `--check-ui`, `--check-timezone`, `--onboard`, `--uninstall-options`), 0 skipped/failures/errors.
- Candidate provenance and Qt installer-builder validation: PASS. Payload manifest: six exact allowlisted files, every SHA-256 recomputed and matched.
- The Qt-to-Tk rollback check uses Inno Setup's documented Pascal Script SHA-256 file function to verify the old Tk EXE against its installed manifest: [official function reference](https://jrsoftware.org/ishelp/topic_isxfunc_getsha256offile.htm).
- EXE and installer report FileVersion/ProductVersion `1.1.0`. PE icon, Qt resources, `qwindows.dll`, and offline `Europe/Stockholm` tzdata are checked by the candidate builder.
- Inno compilation: successful, no warnings. Installer Authenticode: **NotSigned**. EXE Authenticode: **NotSigned**. Hash/provenance establishes recorded byte identity, not publisher authenticity.
- The Qt EXE was started only by the candidate builder's diagnostics/frozen command tests. The installer was never started or installed. No server, Discord, staging, pilot, production, GuildOS, ordinary user profile, real registry startup value or real game data was touched.

The evidence snapshots exact source hashes but does not identify a clean source commit: HEAD is `97089b73fa5fe63e41bc98e6b35782a77d6be2fa` and the working tree is dirty. Before release, create a reviewed clean source revision and bind/sign release evidence to it.
## Test execution

| Verification | Result | Detail |
|---|---|---|
| Full suite, normal Windows account, isolated LOCALAPPDATA | PASS | `python -B -m unittest discover -s tests`; 454 run, 0 failures, 0 errors, 13 skipped |
| Focused integration regression | PASS | `tests.test_windows_startup tests.test_qt_windows_installer`; 28 run, 0 skipped/failures/errors after Build 7 guard |
| Native Qt candidate source tests | PASS | 168 run, 0 skipped/failures/errors; recorded in final candidate provenance |
| Frozen Qt acceptance | PASS | 5/5 commands and GUI-window tests; 0 skipped/failures/errors |
| Tk frozen runtime test | PASS (prior local verification) | Existing 0.2.0 candidate `build/windows-beta/WoWForeverLevelTracker.exe`, SHA-256 `980d024e635ba428eaea698c4c4bfa4e88b7e7956ce5f0dc06cb0c4468873d0a`; one frozen runtime regression passed using the standard Tk test runner |
| Qt provenance plus installer gate | PASS | Final candidate and Inno installer provenance validated against current allowlisted source/assets, compiler hash and Qt installer script hash |
| `git diff --check` | PASS | Only line-ending conversion warnings for existing `tests/test_gui_preferences.py` and `windows/qt_prototype.qss`; no whitespace errors |

### The 13 skips in the full suite

Six are frozen binary tests skipped by generic discovery because no EXE environment variable was supplied: the five tests in `tests/test_frozen_qt_commands.py` and the one test in `tests/test_frozen_windows.py`. The five Qt checks ran in the candidate gate; the Tk runtime check was run separately as recorded above.

Seven require an explicitly trusted Lua runtime and remain unrun:

- `tests/test_addon_client_flow.py::AddonClientFlow::test_actual_addon_snapshot_two_characters_enrollment_sync_and_duplicate_refusal`
- `tests/test_addon_beta.py::AddonBetaTests::test_actual_lua_login_levels_and_unicode`
- `tests/test_addon_beta.py::AddonBetaTests::test_actual_lua_preserves_legacy_key_extra_fields_and_other_characters`
- `tests/test_addon_beta.py::AddonBetaTests::test_actual_lua_refuses_duplicates_in_both_serialization_orders`
- `tests/test_addon_beta.py::AddonBetaTests::test_actual_lua_validates_historical_levels_and_progression`
- `tests/test_addon_beta.py::AddonBetaTests::test_actual_lua_event_failure_survives_status_refresh`
- `tests/test_addon_beta.py::AddonBetaTests::test_actual_lua_preserves_malformed_or_occupied_records`

A generic Lua runtime would only verify synthetic behavior. It would not establish which runtime/API WoW Forever actually ships; that remains a separate game-compatibility gate.

## Implemented and locally verified

- Qt stays separate from the Tk/0.2.0 product version and installer identity.
- The approved Overview/Settings two-page design, responsive Settings columns and existing operations remain in Qt source. Automated Qt tests pass; new candidate command/UI smoke tests pass.
- Automatic sync defaults ON only for a genuinely new Qt profile. The new profile is not written just by opening onboarding/settings; defaults persist when an explicit user action creates it. Older profiles missing the key retain historical OFF. Explicit saved ON/OFF is retained and failed writes restore the visible checkbox state. Existing sync gates remain in place.
- Old Tk non-secret preferences are read-only fallback inputs; old credentials are not silently imported. User is told to sign in again. Legacy profile files remain untouched.
- Qt startup uses one shared product Run value to prevent duplicate application autostarts. Runtime migration requires the exact legacy command, owned marker, non-linked paths and an EXE hash matching the old installation SHA256SUMS file. Modified or unmarked Tk EXEs and foreign commands are refused. Tests cover prior Tk ON/OFF, fresh install, foreign values, missing marker, modified EXE, Build 7 Run key, Qt disable preserving a Tk command and one shared slot. A known separate Build 7 Run value blocks Qt registration. Inno install/rollback behavior compiled, but runtime registry semantics still need VM validation.
- Qt installer payload builder accepts only Qt 1.1.0 candidate provenance and current source hashes, exact allowlisted addon/runtime payloads and fresh output. The payload excludes profile, database and credential data. Negative tests cover mismatched version, changed EXE/addon, incomplete provenance and foreign platform output.
- The Qt Inno source is per-user (`PrivilegesRequired=lowest`), x64/Windows 10+, separate AppId/path/mutex, has an onboarding entry point and does not target game folders, SavedVariables, other addons or GuildOS.
- Addon source files are bundled from the pinned and verified manifest. The client requires a selected verified WoW installation and an explicit addon-install action. AddonManager ownership/hash checks remain the actual mutation boundary.

## Blockers and risks

### P0 ? Release authenticity and native installation acceptance blocked

1. Candidate and installer are unsigned. No approved publisher certificate, signing process, trusted release feed or independent release signature exists. A SHA-256 served from the same untrusted release host is not enough to establish authenticity.
2. No disposable Windows 10/11 VM or isolated standard test account was available for actual install, upgrade, rollback, repair, startup registry and uninstall tests. Do not install on the everyday user profile. The candidate/compiler were exercised on Windows 11 only; Windows 10 runtime and installer compatibility remain unverified.
3. The legacy Build 7 installation identity and exact install layout have not been established in a disposable VM. If the known `WoWForeverLevelTrackerBuild7` Run value exists, Qt hides the autostart installer task and refuses to register its shared Run value, preserving the old entry and preventing a duplicate launch. Build 7 autostart migration is intentionally blocked until that exact installation can be verified.
4. Real Discord OAuth, production-origin safeguards in a signed release, actual member/registration/sync/revocation and outage behavior have not been exercised in an authorized end-to-end run for this new candidate. No server was contacted in this task.
5. WoW Forever's shipped Lua runtime/API version is not established. Seven Lua runtime tests are skipped, and synthetic harness behavior is not proof of game compatibility.

### P1 ? High-risk acceptance remains

- Qt's Inno uninstall and Run-key migration are compile-validated, not execution-validated. VM tests must exercise Cancel, dialog closure, silent uninstall, partial cleanup failure, user-edited/foreign startup values, prior Tk ON/OFF, Qt upgrade ON/OFF, and restoring Tk startup only if the exact old installation still exists and its EXE hash still matches.
- Installation, upgrade and rollback with a synthetic Tk/0.2.0 profile have not been executed. The UI preference compatibility path is tested, but no automatic token migration is intentionally provided; users must sign in again.
- Manual UI review of the latest build at Windows 100%, 125%, 150% scaling and several window widths has not been performed. Automated geometry checks and frozen windows are not a substitute for an actual visual review.
- No real-game discovery/addon install/update/remove has been tested against a disposable WoW Forever installation. SavedVariables/addon preservation needs isolated fixture and native confirmation.
- The local provenance format has hashes and logs but is not itself signed/attested by an independent builder. It is tamper-evident only when the expected evidence hash is obtained through a separately trusted channel.

### P2 ? Documentation and supportability

- User docs describe the intended interaction but there is no signed downloadable release or support/update channel yet.
- Keep version text and changes in roadmap/decisions synchronized with the final reviewed build once installer and manual acceptance are complete.

## Recommended acceptance order

1. Obtain and independently verify a trusted Authenticode signing identity and release-evidence signing/verification design; define how users learn the expected publisher identity.
2. Use only the verified Inno Setup 6.7.3 compiler and hash recorded above. Rebuild from the final clean reviewed source and validate installer provenance.
3. In a disposable Windows 11 x64 VM and a standard no-admin account, test fresh install, first-run onboarding, autostart default ON/OFF, restart, upgrade preserving both choices, same-version repair, Tk-to-Qt transition and rollback. Preserve all unrelated registry values and files.
4. Test uninstall with Cancel/close/error and each explicit cleanup combination; verify partial failure is reported, unknown/modified files survive, and no game/SavedVariables/GuildOS paths are accessed. Test prior Tk startup restoration.
5. Test addon installation/update/remove only in synthetic disposable game trees first, then verify with a separate actual WoW Forever client once compatibility facts are established.
6. Run the seven Lua tests with the game's documented runtime (or a faithfully versioned supported runtime) and separately verify events/API/SavedVariables against the real target client.
7. Perform authorized staging OAuth and end-to-end registration/sync/revocation using synthetic accounts only. Confirm no production fallback and sanitize logs.
8. Manually review new candidate normal GUI, tray, taskbar/title icon, layout and text at 100%, 125%, 150% DPI. Re-run the full suite and candidate provenance gate after every source change.
9. Produce a clean source revision, sign EXE/installer and signed manifest, verify signatures from a clean Windows account, and only then decide whether 1.1.0 can be released.

The step-by-step VM matrix is in `docs/audit/QT-1.1.0-INSTALLATION-ACCEPTANCE-PLAN.md`.

## Current file changes

This worktree retains its existing dirty files and artifacts. Current relevant modified tracked files include `README.md`, `CHANGELOG.md`, `docs/INSTALLATION-1.1.0-SV.md`, `docs/PRODUCT-DECISIONS.md`, `docs/PRODUCT-ROADMAP.md`, `tests/test_frozen_qt_commands.py`, `tests/test_gui_preferences.py`, `tests/test_qt_client.py`, `tests/test_qt_provenance.py`, `tests/test_windows_startup.py`, `tools/build_qt_candidate.py`, `tools/qt_provenance.py`, `windows/gui_preferences.py`, `windows/product_version.py`, `windows/qt_backend.py`, `windows/qt_client.py`, `windows/qt_prototype.py`, `windows/qt_prototype.qss`, and `windows/windows_startup.py`.

Qt-only additions are `installer/WoWForeverLevelTrackerQt.iss`, `tools/build_qt_windows_installer.py`, `tests/test_qt_windows_installer.py`, `docs/USER-GUIDE-1.1.0-SV.md`, and `docs/audit/QT-1.1.0-INSTALLATION-ACCEPTANCE-PLAN.md`. This report is new. The pre-existing `.venv-qt-build/`, unversioned design reference image and two backup files were preserved and not altered. Candidate and installer outputs remain in isolated, unique directories; prior candidates were not overwritten.

## Final assessment

**NOT READY FOR RELEASE / PROD.** The Qt development EXE and local source/integration tests are verified at the levels described above. An installer has been compiled but not installed, upgraded, rolled back or uninstalled. The app and installer are unsigned. WoW Forever Lua compatibility and authorized real staging OAuth remain open. No public distribution, production deployment, merge, commit or push was performed.
