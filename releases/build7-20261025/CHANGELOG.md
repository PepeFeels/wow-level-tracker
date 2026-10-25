# Build 7 changelog

- Make `C:\Program Files (x86)\World of Warcraft\_forever_` the permanent
  default installation root; remove date-based `_classic_beta_` switching.
- Find `GuildLevelTracker.lua` under each account’s `WTF\Account\...\SavedVariables`
  directory and require explicit selection when multiple account files exist.
- Keep manual selection of an alternate installation root or exact file.
- Improve actionable missing-file feedback and GUI handling for installation
  discovery errors.
- Retain Build 6 OAuth, DPAPI credential storage, enrollment, owner-scoped sync,
  token recovery, and explicit visibility controls.
- Isolate Build 7 preferences and DPAPI files under the per-user
  `WoWLevelTracker\Build7` profile and use a separate Build 7 autostart value,
  so the Build 6 profile and autostart entry remain intact.
- Read the prior installed addon's literal top-level character records using its
  class-file token, while excluding its legacy claim-code table from character
  snapshots.
- Add the authenticated, owner-scoped read-only `POST /visibility/status`
  receiver contract to the integrated development source. This does not itself
  deploy or modify a production receiver.

The addon source and its SavedVariables format are unchanged in Build 7.
