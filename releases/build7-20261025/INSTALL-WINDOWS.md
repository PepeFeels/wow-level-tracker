# WoW Forever Level Tracker Build 7 for Windows

## Install and start

1. Extract the release package to a folder writable by your Windows account.
2. Verify `WoWForeverLevelTracker.exe` against `SHA256SUMS.txt` before running it.
3. Start the EXE as your normal Windows user. Do not run it as Administrator.
4. The default WoW root is
   `C:\Program Files (x86)\World of Warcraft\_forever_`.
5. The client looks under
   `WTF\Account\<account name>\SavedVariables\GuildLevelTracker.lua`.
   If it finds more than one account file, select the intended file yourself.
   You may also choose another WoW installation root or an exact SavedVariables
   file in the client.
6. Sign in through Discord only when you are ready to connect to the receiver
   configured by your server operator. The release package does not include
   server credentials or a private profile.

## Use

- Select a character and choose **Enroll selected** to register it with the
  signed-in Discord account.
- Choose **Sync enrolled** for a manual sync. Only enrolled characters from the
  selected SavedVariables file are eligible.
- Automatic sync is off by default. It can be enabled in the client settings.
- Guild overview visibility is controlled per character and requires explicit
  user action.

The client profile and credentials are stored per Windows user using DPAPI.
Build 7 uses `%LOCALAPPDATA%\WoWLevelTracker\Build7`, separate from the older
Build 6 profile. Install it under
`%LOCALAPPDATA%\Programs\WoWForeverLevelTracker\Build7` to keep the executable
separate as well. Its autostart registry value is Build 7-specific. Do not copy
the profile to another Windows account or share it. Uninstalling the EXE does
not remove the profile; use the client’s credential revocation and logout
controls as appropriate before removing local data.

## Scope and verification

Build 7 changes Windows installation discovery and GUI error handling. It does
not change the WoW addon or require a Linux server deployment for the path
selection change. The integrated source was tested with synthetic fixtures and
a loopback receiver. This does not verify a real WoW-generated SavedVariables
file, real Discord OAuth, or a clean-machine installation.
