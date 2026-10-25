# WoW Forever Level Tracker

WoW Forever Level Tracker is a Windows companion and addon beta for recording
character snapshots and synchronizing only characters explicitly enrolled by
the signed-in Discord account.

## Build 7 Windows beta

Build 7 uses a dedicated `%LOCALAPPDATA%\WoWLevelTracker\Build7` profile and a
separate autostart entry, leaving Build 6's profile and installation available
as a fallback. The app discovers SavedVariables under
`World of Warcraft\_forever_\WTF\Account\<account>\SavedVariables` and asks the
user to choose when more than one account/file is present.

The project owner accepts that live WoW Forever addon loading and a freshly
generated SavedVariables file have not yet been verified. This beta does not
claim in-game compatibility. The addon TOC uses Interface `16001`, observed in
the existing Forever installation. See the prerelease installation guide for
the accepted limitation and Build 6 rollback steps.

Automatic sync is off by default. The app stores credentials with Windows DPAPI
under the current Windows user and sends only manually selected enrolled
characters. Character data is self-declared game data, not proof of in-game
ownership; server authorization binds registrations and updates to the Discord
account that enrolled the character. Never share profile files or real
SavedVariables.

No `/levels` Discord slash command is included or promised. The existing guild
overview publisher is a separate integration.

## Install

Use the Windows and addon ZIPs attached to the `v0.1.0-beta` GitHub prerelease
and verify their hashes against its `SHA256SUMS.txt`. Extract the Windows ZIP to
a user-writable folder and run the executable without Administrator privileges.
Install the addon under the Forever client's `Interface\AddOns` folder; see
`releases/v0.1.0-beta/INSTALL-ADDON.md` for the precise directory layout.

Keep Build 6 installed as fallback. For rollback, close Build 7 and start Build
6 with its original profile. Do not copy DPAPI credentials between profiles.

## Development and server

Run Python tests with `python -m unittest discover -s tests -v`. Lua 5.1
regressions run in the dedicated GitHub Actions workflow. These synthetic
tests do not establish game runtime compatibility. Server deployment guidance
is in [docs/SERVER-INSTALL.md](docs/SERVER-INSTALL.md); this beta release does
not require a Linux PROD update.
