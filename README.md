# WoW Forever Level Tracker

**Immersive Classic development — Issue #15.** Current work is on
`feature/issue-15-immersive-classic`, application version **0.2.0**.
The Classic Navy shell and isolated workflows now pass Windows development CI,
including the locked native EXE build and frozen checks. Installer acceptance
and signed application updates are still blocked. There is **no verified release
candidate or Setup installer** from this work.
See the [requirement/test/Windows handoff matrix](docs/ISSUE-15-IMMERSIVE-CLASSIC.md).
The Version 2 and beta notes below are historical and do not establish readiness
of this new entry point. No production release or deployment is authorized.

**Version 2 — under development, not production.** Development branch: `ver2`.
The application version remains **0.2.0**. Native Windows installer acceptance
is pending; no tested Windows EXE or Setup artifact is available from this work.
See the [0.2.0 installation guide](docs/INSTALLATION-0.2.0-SV.md),
[VM handoff](docs/VER2-WINDOWS-HANDOFF.md) and [current roadmap](docs/PRODUCT-ROADMAP.md).
The beta instructions below describe historical 0.1.0 packages.

A small World of Warcraft Forever addon and Windows companion for capturing a character snapshot, signing in with Discord, and synchronizing only enrolled characters to a private receiver.

## What the product does

- The addon records character name, class token, and level in `GuildLevelTrackerDB` SavedVariables. It never contacts Discord or uploads game data.
- The Windows app opens Discord in the default browser, stores login and character credentials with Windows DPAPI, and syncs only characters the signed-in Discord account enrolled. It supports up to five characters per account.
- A server-side receiver verifies the Discord account and guild membership on each protected operation. Character ownership is bound to the Discord account that enrolled the name and realm.
- Owners can opt each enrolled character into or out of a Discord level overview. Only character name, class, and level are published.

`Character1`, `Character2`, and `Character3` in examples are placeholders, not live characters. This repository does not contain real Discord credentials. Do not publish either package until a real Discord app, controlled Windows OAuth, receiver deployment, and target-game compatibility have been verified.

## Install the addon

1. Download `WoWForeverLevelTracker-Addon-v0.1.0-beta.zip` and extract `GuildLevelTracker` to the Forever client's `Interface/AddOns/` directory. The result must be `.../Interface/AddOns/GuildLevelTracker/GuildLevelTracker.toc` and `Tracker.lua`.
2. Start the game and enable the addon for the character.
3. `/wlt status` reports capture and event status. Character data is saved by WoW when it writes SavedVariables (normally on logout/exit).

The correct Forever install path and Interface number have not yet been confirmed against a live client. The addon archive is install-shaped, but in-game compatibility remains unverified.

## Install and use the Windows app

1. Extract `WoWForeverLevelTracker-Windows-v0.1.0-beta.zip` to a user-writable folder and run `WoWForeverLevelTracker.exe` as the normal Windows user.
2. Enter the private HTTPS receiver address supplied by the server operator; there is no public default.
3. Choose the Forever `GuildLevelTracker.lua` SavedVariables file and select **Sign in with Discord**. Complete the browser consent for the configured test application.
4. Select one character and choose **Enroll selected**. Enrollment is self-declared name and realm, not proof of in-game ownership. Repeat for no more than five characters.
5. Choose **Sync enrolled** or enable automatic sync. The app watches the selected SavedVariables file for changes; WoW may not write a new snapshot until logout/exit.
6. **Show / hide in guild overview** is explicit per-character consent. Hidden is the default.

The app retains separate DPAPI-encrypted login and character-token files under `%LOCALAPPDATA%\WoWLevelTracker`. **Log out** clears the Discord receiver session but does not revoke character credentials. Use **Revoke token** for each character before removing the profile. Rotation recovers a lost local token while retaining the same account ownership.

### Update and uninstall

- Update by closing the app and extracting the new ZIP over the app folder. Keep the `%LOCALAPPDATA%\WoWLevelTracker` profile; it contains the encrypted credentials.
- To uninstall, revoke each enrolled character token while signed in, log out, close the app, remove the extracted app folder, then remove the addon folder from `Interface/AddOns` if desired. Remove the local profile only after revocation is confirmed. Server-side registrations remain reserved and are not deleted by uninstall.

## Server operator

See [docs/SERVER-INSTALL.md](docs/SERVER-INSTALL.md) for the isolated receiver, private HTTPS ingress, secrets, Discord webhook overview, logs, restart and rollback. Do not point the pilot at a production/staging database or service.

## Current release status

The source and synthetic tests implement the flow, but no real Discord OAuth or live Windows DPAPI/browser run has been performed here. The native Windows artifact must be built on Windows. WoW Forever Interface/API compatibility is unverified. These packages are local candidates until those checks pass and a release is explicitly approved.
