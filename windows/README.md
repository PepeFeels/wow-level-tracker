# Windows client SavedVariables selection — Build 7 candidate

The permanent default installation root is:

```text
C:\Program Files (x86)\World of Warcraft\_forever_
```

The selector looks only under:

```text
<WoW Forever root>\WTF\Account\<account name>\SavedVariables\GuildLevelTracker.lua
```

The selected WoW Forever root can be overridden with
`WOW_LEVEL_TRACKER_WOW_ROOT`. To choose an exact account file, set
`WOW_LEVEL_TRACKER_LUA_PATH`. The exact-file override takes precedence over
account discovery.

If no file exists, the client reports the expected path and suggests checking
that the addon has saved data after a clean logout. If more than one account
file exists, selection stops rather than guessing; choose the intended file
explicitly with `WOW_LEVEL_TRACKER_LUA_PATH`.
The GUI's Browse dialog starts in the standard account directory when it
exists, and users can browse to another installation or select an exact file.

The selector only chooses a path. It does not read credentials, change game
files, or send HTTP requests. The Build 7 candidate changes no authentication,
credential, sync, or API behavior.

Read-only preview from the candidate root:

```powershell
py windows/check_installation.py
py windows/check_installation.py --wow-root 'D:\Games\World of Warcraft\_forever_'
py windows/check_installation.py --lua-path 'D:\Games\World of Warcraft\_forever_\WTF\Account\<account name>\SavedVariables\GuildLevelTracker.lua'
```

The alternate root must point to the WoW installation directory that contains
`WTF`, normally its `_forever_` directory. The exact-file option can select a
file from any installation or account without searching other accounts.
