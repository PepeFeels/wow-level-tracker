# Windows installation and use

## Install

1. Extract `WoWForeverLevelTracker-Windows-v0.1.0-beta.zip` to a folder writable by your Windows user, for example `%LOCALAPPDATA%\Programs\WoWForeverLevelTracker\Build7`.
2. Run `WoWForeverLevelTracker.exe` as your normal user. Do not run it as Administrator.
3. Enter the private HTTPS receiver URL provided by the server operator. Select the file at `World of Warcraft\_forever_\WTF\Account\<account name>\SavedVariables\GuildLevelTracker.lua`. If several accounts or files are found, choose the intended account explicitly; the app does not pick an arbitrary account.
4. Choose **Sign in with Discord** and approve the requested Discord identity and guild-membership scopes in your browser.

Build 7 stores its profile in `%LOCALAPPDATA%\WoWLevelTracker\Build7` using Windows DPAPI tied to the current Windows user. This is separate from Build 6's `%LOCALAPPDATA%\WoWLevelTracker` profile. Do not copy either profile or its credential files to another user or share them.

## Enroll and sync

Select one character in the list and choose **Enroll selected**. Enrollment uses its exact name and realm; the receiver reserves that identity for the signing-in Discord account. Enroll no more than five characters for that account. This does not independently prove that the account owns that in-game character.

Choose **Sync enrolled** to send the selected SavedVariables snapshot. Automatic sync is off by default; for this beta, leave it off and sync manually after WoW has written a snapshot. The app never uploads characters that have not been enrolled in this profile.

Characters are private by default. **Show / hide in guild overview** is an explicit per-character consent toggle. The overview contains only character name, class and level. You can hide an entry during a membership-service outage; showing an entry requires a fresh guild-membership check.

## Account recovery and errors

- **Sign in with Discord** creates a 15-minute receiver session. Sign in again if it expires.
- **Rotate token** replaces the selected character credential and recovers from a lost local copy.
- **Revoke token** disables the character credential. It does not free the reserved character name and realm.
- **Log out** clears the Discord login session. Character credentials stay active until individually revoked.
- A five-character limit, guild-membership failure, reserved character, expired login, or lower-than-server level is reported with a specific status. Network ambiguity is not automatically retried.

## Update and uninstall

For an update, close the application and extract the new ZIP over the Build 7 application folder. Preserve `%LOCALAPPDATA%\WoWLevelTracker\Build7`.

Before uninstalling, sign in and revoke each enrolled character token, then log out. Close the app and remove its extracted folder. Remove `GuildLevelTracker` from the WoW `Interface/AddOns` folder only if you no longer want local capture. Remove the DPAPI profile only after revocation is confirmed. The server retains registration history and does not release character identities on uninstall.

## Beta limitations and rollback

The project owner accepts that addon loading and authentic WoW Forever-generated
SavedVariables have not yet been verified. The observed addon Interface value is
not a live runtime test. The `/levels` Discord slash command is not available or
promised in this beta. Continue using Build 6 as fallback: close Build 7 and run
the existing Build 6 application with its original profile. Keep both install
folders and never copy DPAPI credentials between profiles.
