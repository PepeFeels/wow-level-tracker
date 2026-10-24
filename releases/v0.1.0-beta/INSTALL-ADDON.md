# WoW Forever Level Tracker addon 0.1.0-beta

HOLD: installation instructions prepared for a future verified candidate.
This package is not currently ready for private BETA use. Client Interface/API
compatibility and Lua execution remain unverified; the BETA is closed.

Default requested installation directory:

    C:\Program Files (x86)\World of Warcraft\_forever_\Interface\AddOns

This is the intended default for the release instructions, not verified evidence
that the installed client uses _forever_. Confirm the actual game directory and
supported client build before installing. For a custom location, use the same
Interface\AddOns suffix beneath that installation. Do not install into another
WoW flavor just because its directory exists.

After compatibility and both package release gates pass:
1. Download WoWForeverLevelTracker-Addon-v0.1.0-beta.zip and SHA256SUMS.txt from
   the project's approved GitHub prerelease. Verify the ZIP SHA-256 locally:
   Get-FileHash .\WoWForeverLevelTracker-Addon-v0.1.0-beta.zip -Algorithm SHA256
2. Exit WoW. Privately back up the existing GuildLevelTracker folder and account
   SavedVariables. Never replace SavedVariables with repository fixtures.
3. Extract GuildLevelTracker directly into AddOns. The resulting files must include:
   <game>\Interface\AddOns\GuildLevelTracker\GuildLevelTracker.toc
   <game>\Interface\AddOns\GuildLevelTracker\Tracker.lua
   Avoid an extra ZIP-name folder. A system-protected game directory may request
   Windows permission for this copy; the Windows tracker must run as your user.
4. Enable the addon in the supported client's addon list. Use /wlt help and
   /wlt status. Confirm the displayed name, realm, class and level privately.
5. After clean logout/reload, verify persistence in the selected account's
   WTF\Account\<account>\SavedVariables\GuildLevelTracker.lua. Persistence timing
   remains to be validated. Keep backups private; do not upload real game files.

The addon records local self-declared data only. It does not authenticate Discord,
prove game ownership, enroll characters, or upload. The separate Windows package
must supply its own verified authentication/enrollment instructions.
If conflicts or malformed records appear, stop uploading and retain all originals.
Do not resolve ownership conflicts by selecting the first or highest-level record.

For updates, exit WoW and replace only the addon folder after backup; preserve
SavedVariables. To remove, exit WoW and remove the addon folder. Retain or privately
remove its SavedVariables only after deciding whether you need the saved history.
