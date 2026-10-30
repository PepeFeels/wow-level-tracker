# Development checkpoint — 2026-10-30

Branch: `feature/v1.1.0`. Product version: **0.2.0 development candidate**;
the v1.1.0 target is unfinished. This checkpoint records the completed
Windows and isolated staging verification reported on 2026-10-30. It is not
installer acceptance, a release, or production deployment.

## Windows Qt client

- The new Qt client runs from Python source.
- A standalone Windows EXE was built with PyInstaller **6.22.3** under build
  tag `qt-dev-20261030-214921`.
- `build/qt-candidates/qt-dev-20261030-214921/dist/PepeLevelTrackerQt.exe`
  has SHA-256 `e89279517006c50a4751221f5a5c4a6553b85ce2d27b4d44fe2b23fe3fe248ec`
  (rechecked locally at checkpoint time). The binary is a local build artifact
  and is excluded from Git.
- The EXE starts with `--staging-receiver` using a separate staging profile.
  Discord login succeeded there.

## Isolated staging receiver

- Host: `nololinux-server`.
- Service: `wlt-oauth-staging.service`.
- Private staging origin: `https://nololinux-server.tailccff07.ts.net:10000`.
- Staging SQLite database: `/var/lib/wlt-oauth-staging/staging.db`.
- Staging is separate from production. Existing Discord and server functions
  must remain untouched. No production configuration is part of this checkpoint.

## Verified end-to-end behavior

- Discord OAuth login succeeded.
- The Windows client read `GuildLevelTracker.lua`.
- `Character2` on `StagingTest` was registered from the Windows client.
- Manual synchronization worked; level **10 → 11** was verified in staging SQLite.
- Automatic synchronization worked; level **11 → 12** was verified in staging SQLite.
- The character remained private (`is_public=0`).
- Automatic synchronization was disabled and the test client closed afterward.

The character table did not refresh immediately when the SavedVariables file
changed. Selecting the file again displayed the correct level. Automatic
synchronization still worked. Investigate whether the table should refresh
automatically in a later development session.

## Checkpoint test run

Run locally on 2026-10-30 with `.venv-qt/Scripts/python.exe`:

| Suite | Result |
| --- | --- |
| `test_qt_client.py` | 13 passed |
| `test_installer_safety.py` | 5 passed |
| `test_addon_manager.py` | 7 passed |
| `test_oauth_workflow.py` | 34 run: 33 passed, 1 error |

The OAuth error was `test_actual_windows_dpapi_login_enroll_sync`: the sandbox
Windows token could not save a DPAPI-encrypted test profile (`WorkflowError:
Cannot save encrypted profile`). This environment's token/profile mismatch is
recorded in `QT-PHASE-2.md`. The native DPAPI path remains **BLOCKED — MANUAL
VERIFICATION REQUIRED** in an ordinary isolated Windows test account. No
installer installation or clean-machine acceptance was run for this checkpoint.

## Storage and safety boundary

Git saves reviewed source, assets, templates, tests and documentation. It does
**not** save the staging server's SQLite database, its service state or secret
files, the locally built EXE, Windows client profiles, DPAPI-protected login
data, OAuth tokens, or local game SavedVariables. Preserve those separately
under their existing ownership and access controls; do not copy them into Git.
No installer operation may copy, migrate, delete or manage SavedVariables or
GuildOS. Installer acceptance requires a separate standard Windows test account
or disposable VM and synthetic data.

## Resume next session

1. Check `feature/v1.1.0`, `git status`, the checkpoint commit and remote head.
2. Read-only verify that `wlt-oauth-staging.service` and
   `/var/lib/wlt-oauth-staging/staging.db` remain intact. Do not expose secrets
   or database contents in logs or Git.
3. Prepare a separate Discord test panel using approved staging resources.
4. Confirm that the existing Discord panel remains unaffected.
5. Test panel updates from the staging database with a private test character.
6. Continue installer, autostart and safe SavedVariables handling, using the
   explicit product allowlist and isolated Windows acceptance environment.
7. Continue toward final version 1.1.0 only as acceptance gates pass.

The first action is step 1: inspect the branch and checkpoint before changing
anything. No panel, installer or product functionality was added by this
checkpoint task.
