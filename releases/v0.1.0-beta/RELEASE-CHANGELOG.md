# WoW Forever Level Tracker 0.1.0-beta — Windows prerelease

- Build 7 uses a separate per-user profile and startup entry, preserving Build 6.
- SavedVariables discovery targets the permanent `_forever_` installation and
  requires explicit account selection when more than one account is found.
- The client supports the addon's nested and legacy SavedVariables layouts and
  rejects ambiguous/malformed character batches before sending.
- Discord OAuth, DPAPI credential storage, explicit enrollment, owner-scoped
  updates and visibility controls are covered by regression and isolated
  client/receiver acceptance tests.
- Automatic sync is off by default. A user-triggered sync sends only enrolled
  records from the selected SavedVariables file.
- Addon declares the observed Interface value `16001`. WoW Forever addon loading
  and authentic SavedVariables generation remain unverified and are an
  explicitly accepted beta risk.
- No `/levels` Discord slash command is included or promised.

Build 6 remains available as a separate fallback. See the installation guide
for profile isolation and rollback instructions.
