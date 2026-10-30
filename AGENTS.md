# Permanent development instructions

## Absolute project rule: GuildOS

GuildOS is a separate third-party project. We do not own or maintain it.
Under no circumstances may this project modify, install, update, uninstall,
migrate, overwrite, delete, or otherwise manage GuildOS or its files,
configuration, addon data, or SavedVariables. Never treat GuildOS as a product
component, dependency to repair, migration source, or uninstall target.
This applies to v0.2.0 through v1.1.0 and every later version.
If an implementation would require changing GuildOS, STOP and report the
external dependency. Do not proceed or propose a workaround that manages it.

All install/update/repair/migration/uninstall code must use an explicit allowlist
limited to our WoW Forever Level Tracker application and GuildLevelTracker addon.
Reject unverified destinations, symlink/junction redirection and unknown ownership.
Do not recurse over a game's AddOns directory for modification or deletion.
Never copy, migrate or delete SavedVariables as an installer operation.
Installer safety tests must cover this boundary, including packaging allowlists,
foreign destinations, ownership and preservation of unrelated synthetic files.

## Development and acceptance

Use docs/PRODUCT-ROADMAP.md and docs/PRODUCT-DECISIONS.md as the persistent state.
Work on the authorized development branch. No push, merge, release publication,
live server/service/panel changes, or Build 7 replacement without explicit approval.
Use a separate standard Windows test account or disposable VM for installer tests;
never use real credentials, live registration or real game data for destructive tests.
Do not mark a test passed unless executed. Mark unavailable critical tests as
BLOCKED — MANUAL VERIFICATION REQUIRED. Compilation alone is not install acceptance.
