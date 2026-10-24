# WoW Forever Level Tracker v0.1.0-beta

DRAFT / HOLD - do not publish as a usable release.
Repository: PepeFeels/wow-level-tracker. Intended tag: v0.1.0-beta.
Intended GitHub release type: prerelease (not latest stable).

The planned distribution has two separate installation packages:
- WoWForeverLevelTracker-Addon-v0.1.0-beta.zip
- WoWForeverLevelTracker-Windows-v0.1.0-beta.zip
- SHA256SUMS.txt covering exactly those two ZIPs

Neither package is ready. Browser Discord authentication and a compatible
backend update flow are missing. Addon compatibility, Lua execution and Windows
runtime/installation validation are incomplete. The WoW Forever BETA is closed;
no live compatibility success is claimed. No release assets or hashes are promised
until both packages pass verification. See RELEASE-CHECKLIST.md internally.

The addon records local character snapshots. The Windows candidate safely parses
supported SavedVariables data, but its legacy test transport is not the promised
browser-authenticated product. Character data is self-declared, not ownership proof.

Before publication replace this hold with the actually verified build/platforms,
feature scope, authentication steps, known limitations, final checksums and tested
installation instructions from INSTALL-ADDON.md and INSTALL-WINDOWS.md. Do not
publish unfinished instructions or internal development review material.

Default addon destination:
C:\Program Files (x86)\World of Warcraft\_forever_\Interface\AddOns
Confirm the actual installation location; this default is not client-build evidence.
Back up existing addon/SavedVariables privately before installation or updates.

Never upload internal test archives, review patches, development backups, logs,
databases, SavedVariables, credentials or server configuration as release assets.
No commit, tag, push, GitHub draft/release creation or upload is authorized yet.
