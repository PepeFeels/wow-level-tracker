# PySide6 controlled staging test plan

## Scope and current evidence

The source entry point is `windows/qt_client.py`. `windows/qt_prototype.py`
remains the offline design preview; Tk remains the packaged fallback. No
installer, production server, real profile or game installation was used in
phase 2.2. Automated Qt tests use a temporary owned profile, synthetic
SavedVariables and a fake receiver transport. The real `Client` OAuth and
registration methods are exercised without a network connection.

Results on this Windows workspace with `.venv-qt`:

| Test set | Environment | Result |
| --- | --- | --- |
| `test_qt_client.py` | synthetic profile and fake transport | 10/10 pass |
| `test_receiver_settings.py` | ordinary `noa` user | 9/9 pass |
| `test_oauth_workflow.py` | ordinary `noa` user; local synthetic receiver | 34/34 pass |
| SavedVariables, WoW detection, sync recovery, startup, addon manager, installer safety | synthetic local tests | 47/47 pass |

DPAPI tests must run under the ordinary signed-in Windows account. The Codex
sandbox token does not match its profile and fails at `CryptProtectData`.
Elevation is neither required nor desired.

## Resources required before real staging

1. A disposable Windows VM or separate standard test account with its own
   loaded profile and `LOCALAPPDATA`; permission to run the source Qt client
   and create only its product-owned profile there.
2. A staging receiver origin with valid TLS, isolated staging database and
   logs, fixed test guild ID, staging OAuth client ID/secret and registered
   callback URL. The credentials stay on the staging server; the Qt client
   receives none of the OAuth secret. The receiver must be reachable from
   the test VM and must never point to production.
3. A disposable Discord test account that belongs to the staging guild,
   permission to perform real browser login and logout, and a way to reset
   synthetic registrations on the isolated receiver. No automated test may
   use that account or its tokens.
4. A synthetic `GuildLevelTracker.lua` fixture under the VM's test data, plus
   a separately approved disposable WoW test installation if actual folder
   detection or addon installation is to be tested. No real game profile,
   GuildOS files or SavedVariables may be modified by setup actions.
5. For native autostart/reboot acceptance, a later approved, verified product
   EXE under the product's per-user install root with matching `SHA256SUMS.txt`.
   The source Python launch cannot pass the existing startup ownership gate.
   This is separate from this no-installer phase.

## Manual staging sequence

Use a standard account and capture only redacted screenshots and fixed sync
counts/timestamps. Never record bearer tokens, OAuth codes or private receiver
secrets in evidence.

1. Verify branch/source digest and test VM identity. Confirm the receiver URL
   is the approved staging origin and the product profile is empty and owned.
2. Launch the rebuilt Qt client with `--staging-receiver` and the approved
   HTTPS staging origin in a separate Windows test profile; verify logged-out
   state, neutral installation state,
   no automatic network call and no product/game file write on startup.
3. Select a synthetic WoW folder through Browse. Verify validation rejects
   foreign, linked or invalid folders and no addon file changes occur. Select
   the synthetic SavedVariables file and confirm name, realm, class and level.
4. Sign in through the staging browser. Verify the displayed numeric Discord
   ID matches the staging account; the ID remains the security principal.
   Log out and repeat to verify session state and protected token handling.
5. Register one explicitly selected synthetic character after confirmation.
   Check the receiver owns it, then test the five-character limit with a sixth
   attempt. Unregister one after its separate warning and verify server
   acknowledgment and retained game data.
6. Run Sync now. Check sent/skipped/failed counts, receiver snapshot and
   last-success evidence. Interrupt staging network access, retry, restore it,
   and confirm that the GUI stays responsive and recovers without leaking data.
7. Enable automatic sync explicitly. Write a new synthetic snapshot to the
   disposable fixture, wait for stable-write observation and check one update.
   Pause and resume via tray, then verify no sync while paused.
8. Test Settings, Setup, receiver selection, window close/open from tray, and
   process restart. Verify profile separation and no silent migration.
9. Only after separate approval in the disposable VM, test the verified
   GuildLevelTracker addon install/removal against a synthetic game tree.
   Confirm unrelated files and all SavedVariables are preserved. Do not touch
   GuildOS. Test autostart/reboot only after the verified EXE gate exists.

## Exit criteria and current blockers

Record each step as PASS only after execution. Real Discord login, live staging
sync, actual game interaction, tray persistence across reboot, native autostart
and addon installation are **BLOCKED — MANUAL VERIFICATION REQUIRED** pending
the resources and approvals above. Discord display name remains optional and
requires a separately approved API extension; the verified ID is shown now.
