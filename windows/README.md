# Windows client path selection (test-only module)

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
