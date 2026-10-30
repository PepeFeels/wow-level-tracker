# PySide6 phase 2 development status

Run the new client with `.\.venv-qt\Scripts\python.exe .\windows\qt_client.py`.
The offline design preview remains `windows/qt_prototype.py`; the Tk entry point
and PyInstaller configuration remain unchanged. Do not package or replace an
installed client from this source work.

`windows/qt_backend.py` is the Qt-free bridge. It delegates profile ownership,
receiver selection, Credential Manager, Discord OAuth, SavedVariables parsing,
WoW detection/validation, registration, unregister, sync, journal, startup and
addon operations to the existing modules. `windows/qt_client.py` binds Qt
widgets and runs network operations in a single worker thread. User actions
select installations and files explicitly. Addon install/remove require a
separate confirmation in the UI and retain `AddonManager` allowlists.

Automated Qt tests use a synthetic backend and temporary owned profile. They
make no receiver request and touch no real game data. The Windows client was
shown with a fake backend; `design/qt-phase-2-synthetic.png` is that capture.
The actual product profile, Discord sign-in, live receiver, game installation,
addon operation, tray persistence and reboot were not exercised.

## Blocking acceptance gaps

### Phase 2.1 investigation

The OAuth receiver calls Discord `/users/@me` in `Provider.identity()` with
the `identify` scope, validates `user.id`, then compares the guild member's
`user.id` with it. The handoff returns only `discord_user_id`, and the client
stores it as `_user`. Neither server nor client currently persists a verified
username or global display name. The UI therefore continues to show the ID.
The smallest future change, subject to separate API approval, is to accept a
bounded, sanitized `global_name` or `username` from that same verified provider
response, keep `id` as the sole principal, and return an optional presentation
field in the handoff. The client would store it only in its protected session
profile and fall back to the ID. No client-supplied identity should be trusted.

The sandbox process has identity `CodexSandboxOffline` while `USERPROFILE` and
`APPDATA` point to `C:\Users\noa`. `CryptProtectData` fails there with
WinError 2 before a vault file is written; PowerShell's `ProtectedData.Protect`
fails under that same token. Ordinary PowerShell outside the sandbox runs as
`noa`; the identical synthetic protection call succeeds. Under that profile,
`test_receiver_settings.py` passes 9/9 and `test_oauth_workflow.py` passes
34/34 with `.venv-qt`. No DPAPI code change is indicated. Administrator mode
was not run; normal user execution already succeeds and is the intended model.

- The existing OAuth handoff returns a numeric Discord user ID. It provides
  no verified display name. The Qt client shows that real ID. Showing a real
  username requires an approved API contract or another verified existing
  source; this task does not authorize changing the server contract.
- A separate Windows test account or disposable VM, staging receiver/OAuth
  resources and synthetic game installation are required for safe end-to-end
  acceptance. Until then, native login, registration, sync, install and tray
  acceptance are **BLOCKED — MANUAL VERIFICATION REQUIRED**.
- Native DPAPI tests fail only under the mismatched sandbox token/profile.
  They pass under the ordinary `noa` profile; keep the code unchanged.
- Packaging and frozen startup for the Qt entry point are not implemented;
  installer work was explicitly excluded. Tk remains the packaged fallback.

This is an integrated development candidate, not an accepted Windows client.
