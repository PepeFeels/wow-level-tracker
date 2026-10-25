# Windows installation and use

## Install

1. Extract `WoWForeverLevelTracker-Windows-v0.1.0-beta.zip` to a folder writable by your Windows user.
2. Run `WoWForeverLevelTracker.exe`. Do not run it as Administrator.
3. Enter the private HTTPS receiver URL provided by your server operator and select the file under `World of Warcraft\_forever_\WTF\Account\<account name>\SavedVariables\GuildLevelTracker.lua`. If you have multiple WoW accounts, select the intended account file explicitly; the selector does not choose among multiple matches.
4. Choose **Sign in with Discord** and approve the requested Discord identity and guild-membership scopes in the browser.

The app stores its profile in `%LOCALAPPDATA%\WoWLevelTracker` using Windows DPAPI, tied to the current Windows user. Do not copy that folder to another Windows account or share it.

## Enroll and sync

Select one character in the list and choose **Enroll selected**. Enrollment uses its exact name and realm; the receiver reserves that identity for the signing-in Discord account. Enroll no more than five characters for that account. This does not independently prove that the account owns that in-game character.

Choose **Sync enrolled** to send the selected SavedVariables snapshot. Or enable automatic sync to watch the chosen file for changes. WoW often writes the file at logout or exit, so sync after a saved snapshot is available. The app never uploads characters that have not been enrolled in this profile.

Characters are private by default. **Show / hide in guild overview** is an explicit per-character consent toggle. The overview contains only character name, class and level. You can hide an entry during a membership-service outage; showing an entry requires a fresh guild-membership check.

## Account recovery and errors

- **Sign in with Discord** creates a 15-minute receiver session. Sign in again if it expires.
- **Rotate token** replaces the selected character credential and recovers from a lost local copy.
- **Revoke token** disables the character credential. It does not free the reserved character name and realm.
- **Log out** clears the Discord login session. Character credentials stay active until individually revoked.
- A five-character limit, guild-membership failure, reserved character, expired login, or lower-than-server level is reported with a specific status. Network ambiguity is not automatically retried.

## Update and uninstall

For an update, close the application and extract the new ZIP over the existing application folder. Preserve `%LOCALAPPDATA%\WoWLevelTracker`.

Before uninstalling, sign in and revoke each enrolled character token, then log out. Close the app and remove its extracted folder. Remove `GuildLevelTracker` from the WoW `Interface/AddOns` folder only if you no longer want local capture. Remove the DPAPI profile only after revocation is confirmed. The server retains registration history and does not release character identities on uninstall.

## Compatibility note

This ZIP is a locally prepared candidate. Real Discord OAuth, a clean Windows machine/browser acceptance, and in-game WoW Forever API/Interface compatibility must be verified before public distribution.
