# WoW Forever Level Tracker v0.1.0-beta

Windows companion and addon beta prerelease for `PepeFeels/wow-level-tracker`.
This is a prerelease, not the stable/latest release.

The Windows companion uses a dedicated Build 7 profile, DPAPI-protected local
credentials, Discord OAuth and explicit per-character enrollment. It synchronizes
only enrolled characters when the user starts a manual sync. The default is
manual sync; automatic sync is off.

The addon records local character snapshots in SavedVariables. The observed
manifest Interface is `16001`, but WoW Forever runtime loading and a freshly
generated SavedVariables file have not been verified. The project owner explicitly
accepts this limited runtime risk for the beta. Do not treat that acceptance as
evidence that the addon works in-game.

Character names and realms are self-declared game data, not proof of in-game
ownership. Receiver authorization binds registrations and updates to the signed-in
Discord owner. Discord `/levels` is not available or promised by this release.

Install only the Windows and addon ZIPs attached to this prerelease, and verify
each against `SHA256SUMS.txt`. Preserve Build 6 and use the documented rollback
if the beta fails. Keep credentials and real SavedVariables private.
