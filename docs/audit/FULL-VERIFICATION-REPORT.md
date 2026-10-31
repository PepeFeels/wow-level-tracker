# Full verification and compatibility audit

**Date:** 2026-10-31

**Repository/branch:** `PepeFeels/wow-level-tracker`, `feature/v1.1.0`

**Product version:** `0.2.0` (`windows/product_version.py`)
**Decision:** **NOT READY** for end-to-end acceptance, controlled staging operation, or a Qt installer/release. Local synthetic and static checks are useful development evidence, but the target game, staging deployment, current frozen client and native installer are not accepted.

This audit examined the existing working tree without changing production code, server configuration, Discord registrations, game data or GuildOS. Existing uncommitted changes predate this report and were preserved. Repository documentation added for this audit consists of this report and [the test inventory](TEST-INVENTORY.md); ignored local test logs and temporary synthetic data were also created under `build/audit-20261031/`. No installer or release was built or run. The attempted Qt candidate build stopped at its dependency gate before PyInstaller.

## Result accounting

The [inventory](TEST-INVENTORY.md) has **70 audit checks**: **32 PASS, 5 FAIL, 26 BLOCKED, 7 UNVERIFIED**. These statuses refer to the method in each row. A PASS from static inspection or a synthetic unittest is not proof of native, staging or WoW Forever operation.

The full local Python suite ran **416 tests: 403 passed, 0 failed, 0 errors, 13 skipped** (`build/audit-20261031/full-unittest.log`). The 13 skips comprise **7 requiring a Lua runtime** and **6 requiring a native frozen EXE**. The skipped capabilities remain blocked despite the suite's exit code 0. The full suite used synthetic data and `LOCALAPPDATA` under `build/audit-20261031/`; DPAPI exercised the current interactive Windows identity, not a disposable Windows test account. No live provider or server test was performed.

| Area | Local evidence | Acceptance gap |
| --- | --- | --- |
| A Windows GUI | Qt fake-backend, profile, sync, startup and error tests passed | Native normal GUI, reboot/tray, shutdown under load and real installation paths not tested |
| B Discord/OAuth | Synthetic OAuth/PKCE/state/ownership/error and DPAPI tests passed | No isolated staging login, membership or real Discord error test |
| C Addon/Lua | Static safety review and Python fixtures passed | No Lua runtime execution or actual WoW Forever API/event/persistence verification |
| D Installer | Static Inno and allowlist safety tests passed | No clean Windows 11 install/upgrade/uninstall; Qt currently rejected as payload |
| E Frozen EXE | Historical candidate hash matched historical provenance | Current source mismatches that provenance; new build stopped before PyInstaller; six frozen tests skipped |
| F Staging | Source/template review only | No verified host, service, DB, TLS route, logs or restart test |
| G Security | Synthetic DPAPI, OAuth and path safety tests passed | Deployed permissions, TLS, real logs, signing and races not checked |
| H Regression | 403/416 local tests passed; AST, pip and diff checks passed | 13 skipped critical tests; build environment violates exact lock |

## Executed checks and limits

1. `& .\.venv-qt-build\Scripts\python.exe -B -m unittest discover -s tests -v` with `LOCALAPPDATA` set to `build/audit-20261031/LocalAppData`: **416 run, 403 pass, 13 skip, 0 fail/error**. The console output was saved locally as `build/audit-20261031/full-unittest.log`. This includes Qt, installer, panel, OAuth, startup, DPAPI, addon fixtures and other discovered tests; test discovery is not native acceptance.
2. `& .\.venv-qt-build\Scripts\python.exe -B tools\build_qt_candidate.py --expected-python 3.12.10`: **failed before source tests/PyInstaller** with `Qt build dependencies differ from the pinned lock`. The environment has **Pillow 11.3.0** in addition to the 14 pinned distributions. The gate was not bypassed; no new EXE or provenance was produced by this attempt.
3. `& .\.venv-qt-build\Scripts\python.exe -m pip check`: **passed** (`No broken requirements found`). This checks dependency consistency, not the exact build lock.
4. Python `ast.parse` over `windows/*.py`, `receiver/*.py`, `tools/*.py`, `tests/*.py`: **99 files parsed** without syntax error. The full unittest discovery also exercised imports needed by the tests.
5. `git diff --check`: **exit 0**; Git emitted a line-ending warning for `windows/requirements-qt-build.lock`, not a whitespace failure. `windows/product_version.py` still declares `VERSION = '0.2.0'`.
6. Read-only historical candidate inspection: `build/qt-candidates/qt-dev-20261031-124408/dist/PepeLevelTrackerQt.exe` matched its recorded SHA-256 (`74e936fdc9119627f4e4ccdc8a4631e85f0364262ad65a05dd5a9315490eff79`). Its evidence claims 129 source and 5 frozen tests passed for that older snapshot. `qt_provenance.validate_candidate` against the **current** source rejected it with `Qt source snapshot missing or changed`. Historical evidence was not treated as current acceptance.

No real game files, SavedVariables, production profile, live registration, staging database, Linux service or Discord account were modified or queried. There was no Windows installer, uninstall, signed binary, Defender/SmartScreen or separate-account test. Unavailable critical tests are **BLOCKED — MANUAL VERIFICATION REQUIRED**.

## Concrete findings, ordered by priority

### P0 — acceptance blockers

1. **Actual WoW Forever compatibility unproven.** `addon/GuildLevelTracker/Tracker.lua` uses candidate APIs `UnitName`, `GetRealmName`, `UnitClass`, `UnitLevel`, `CreateFrame`, `RegisterEvent`, `SetScript` and events `ADDON_LOADED`, `PLAYER_LOGIN`, `PLAYER_ENTERING_WORLD`, `PLAYER_LEVEL_UP`. `GuildLevelTracker.toc` declares interface `16001`, but this is not proof of the target client's Lua version, API availability or SavedVariables timing. No Lua runtime is installed for the seven skipped tests; no game session occurred. Obtain target-client documentation or a controlled in-game test, run the Lua harness, then verify event and disk behavior with synthetic characters. Do not infer compatibility from Python fixtures.
2. **Qt cannot enter the existing installer pipeline.** `tools/build_windows_installer.py:34-35` explicitly rejects `client_type='Qt'`; `installer/WoWForeverLevelTracker.iss` is still the Tk payload contract. A separate reviewed Qt installer integration and native install/upgrade/uninstall acceptance are required. Preserve the Tk fallback until accepted.
3. **No current-source frozen Qt candidate.** The exact-lock check in `tools/build_qt_candidate.py:82-84` rejected the build environment due to extra Pillow 11.3.0. The old candidate's source hashes do not match the current working tree. Recreate an isolated 14-package build environment from verified wheel hashes; rerun the unmodified build gate and all frozen commands. Do not remove the gate or present the old EXE as current.
4. **Staging and real Discord flow not verified.** `docs/QT-STAGING-INVENTORY.md` records unverified host, OAuth application, callback, TLS, credentials, test guild/account and Windows test identity. Its deployment review also notes that the pilot service template lacks `LoadCredential=` directives although the OAuth receiver expects systemd credentials. Align the credential-delivery plan and approve an isolated staging topology before any network test. Never direct the client at production for this audit.
5. **Native installer and data preservation not accepted.** The Inno source uses a per-user path and product allowlists, and synthetic safety tests pass, but clean Windows 11, upgrade from Tk/Build 7, DPAPI continuity, cancel/failure recovery and both uninstall choices require a disposable standard account or VM. No live uninstall or game file operation is authorized by this report.

### P1 — required before a credible pilot

6. **Requested timezone CLI differs from implementation.** `windows/qt_client.py:421` recognizes `--check-timezone`; `--timezone` is rejected by the argument gate near line 445. Decide the public command contract and align CLI and frozen tests in a separately reviewed code change. The current frozen timezone test uses `--check-timezone` and was skipped here.
7. **Native lifecycle coverage is incomplete.** The five frozen Qt command tests cover version, offline UI, offline timezone, onboarding and canceling uninstall. They do not establish `--background`, normal GUI exit, repeated starts, a single-instance mutex, bad arguments, missing resources/dependencies or close-during-sync. No mutex primitive was found in `windows/qt_client.py`; treat single-instance behavior as unverified pending design and native test.
8. **Separate-account DPAPI/installer tests outstanding.** DPAPI calls in `windows/credential_vault.py` passed with synthetic credentials under the current interactive identity. That does not establish another user's Windows profile, upgrade preservation or cross-user isolation. Run those only in a disposable standard account or VM, with its own `LOCALAPPDATA` and synthetic credentials.
9. **Deployment security is source-only.** OAuth tests simulate state/PKCE, expiry, membership denial, rate limits, rotation and provider faults. Staging TLS certificate, file/DB permissions, systemd unit/restart, log redaction, deployed HMAC/replay configuration and real Discord 403/429/503 behavior were not inspected. Check deployed controls read-only after staging is identified.

### P2 — hygiene and follow-up

10. **Untracked local artifacts need review before any commit.** `git status --short` includes `.venv-qt-build/`, two `*.backup-before-*` files, three untracked test/provenance files and an untracked design image. The design image and existing changes were left untouched. Review intent and ignore rules before staging files; never commit the virtual environment or accidental backups.
11. **Unsigned distribution remains a separate trust task.** The builder records SHA-256 and provenance and checks native Qt resources, `qwindows.dll` and bundled `tzdata`, but none of those is a publisher-authenticated update mechanism. Require independently trusted code signing or an authenticated release manifest pinned to a separately distributed key before executing downloaded installers. No update acceptance was performed in this audit.

## Security and addon boundary

`windows/credential_vault.py` uses Windows DPAPI with `CRYPTPROTECT_UI_FORBIDDEN`, rejects plaintext/unknown vault files and atomically replaces its own vault. Synthetic tests cover encryption and failure behavior. `receiver/oauth_receiver.py` and related local tests cover PKCE/state, expiry, token hashing, ownership, membership and request limits in a local fake-provider/SQLite setup. Actual deployed credentials, OS permissions, TLS and logs remain unverified.

`windows/addon_manager.py`, `windows/profile_data.py`, `windows/uninstall_options.py`, the Inno source and installer safety tests use product-scoped allowlists, ownership and redirected-path checks. Shared uninstall cleanup preflights requested addon/profile choices, then rechecks during each operation; it explicitly allows a **partial cleanup on a later error** and gives no atomic rollback guarantee. Unknown/modified files are expected to be preserved. These are code/test findings, not proof against every filesystem race in a native install.

**GuildOS is entirely outside product management.** No GuildOS file, configuration, addon data or SavedVariables may be changed, installed, migrated, repaired or deleted. Installer and addon acceptance must continue to test foreign targets and preservation of unrelated synthetic files. `Tracker.lua` only manages its own `GuildLevelTrackerDB` structure; installer operations must never copy, migrate or delete SavedVariables.

## WoW Forever compatibility statement

**UNVERIFIED.** Static review finds Lua 5.1-style syntax and standard-library use (`type`, `pcall`, `ipairs`, `pairs`, `string`, `math`, `tonumber`, `table.concat`) and guards for unknown/malformed structures, duplicate name/realm records, occupied keys, invalid levels and level regression. A successful Python fixture test establishes only the fixture contract. The actual Lua runtime, all listed game APIs/events, event arguments, save-to-disk timing and behavior in WoW Forever require direct target verification. No API from another WoW edition is treated as confirmed for this client.

## Next development phase and acceptance order

1. Preserve this report and the current worktree. Separately review any proposed code change; create a safe restore point before approved changes.
2. Confirm the exact target WoW Forever build/Lua/API contract. Run the seven skipped Lua tests with a real Lua runtime and then an isolated in-game test using synthetic characters and SavedVariables.
3. Recreate a clean, hash-verified 14-distribution Qt build environment without Pillow; build a fresh current-source EXE, verify provenance/resources and run all six skipped frozen tests plus lifecycle tests. Keep the Tk reserve.
4. Review and implement Qt installer payload/provenance support, then test clean install, upgrade, reinstall, cancel, failure and uninstall in a disposable standard-account Windows 11 VM. Verify profile/DPAPI/autostart preservation and foreign-file safety.
5. Approve isolated staging topology and credential delivery; inspect service, DB, HTTPS, logs and permissions read-only. Only then run synthetic-account OAuth, membership, sync and fault tests against staging.
6. Review signing/update trust, Defender/SmartScreen and release criteria separately. This audit does not authorize a release.

**Final assessment: NOT READY.** Local automated coverage is substantial, but the missing real Lua/game, staging, current frozen EXE and native installer evidence prevents a stronger compatibility claim.
