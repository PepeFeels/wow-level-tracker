# Windows client 0.2.0 — Version 2 development

For the new Immersive Classic entry point and changed defaults, use
[Issue #15 development and acceptance](../docs/ISSUE-15-IMMERSIVE-CLASSIC.md).
It documents the owned profile, Credential Manager, tray, setup, opt-in cleanup,
standard WLTTest verification and native release blockers. The path-selection
and earlier ver2 notes below describe legacy behavior.

Branch: `ver2`. Not production; native installer acceptance is pending.
Use the [installation guide](../docs/INSTALLATION-0.2.0-SV.md) and
[isolated Windows build/test procedure](../docs/WINDOWS-INSTALLER-VERIFICATION.md).
The GUI starts with an empty SavedVariables path for a fresh profile, restores
only an explicit saved selection, and keeps the private receiver editor collapsed.
Credentials use per-user Windows DPAPI. Autostart and automatic sync are opt-in.
Autosync checks every five seconds and pauses five minutes after three failures
before retrying unchanged content. WoW must write a new snapshot for new levels
to be available. Closing the window exits the app.

## Legacy date-based path selection (test-only module)

The isolated install_selection.py module selects a path only. It does not
read game data, send HTTP requests, read credentials, or modify clients.

- Through 2026-11-02, automatic mode picks _classic_beta_.
- On 2026-11-03, automatic mode stops intentionally.
- From 2026-11-04, automatic mode picks _forever_.
- Dates are evaluated in Europe/Stockholm.
- WOW_LEVEL_TRACKER_MODE=beta or forever overrides date for supervised testing.
- WOW_LEVEL_TRACKER_LUA_PATH overrides the full file path.
- WOW_LEVEL_TRACKER_WOW_ROOT overrides the World of Warcraft root folder.
- If multiple SavedVariables files exist in the selected installation,
  selection stops instead of guessing.

On Windows, Python may need the tzdata package for zoneinfo support.
Tests inject dates and use synthetic files.

Not yet connected to the live client. Integrate only after full migration tests.
