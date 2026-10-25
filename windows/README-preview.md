# Read-only Build 7 SavedVariables path preview

The preview checks the file selector without reading SavedVariables contents,
credentials or tokens, sending network requests, or changing a game installation.

The default search root is permanently:

```text
C:\Program Files (x86)\World of Warcraft\_forever_
```

Run from the candidate root in PowerShell:

```powershell
py windows/check_installation.py
py windows/check_installation.py --wow-root 'D:\Games\World of Warcraft\_forever_'
py windows/check_installation.py --lua-path 'D:\Games\World of Warcraft\_forever_\WTF\Account\<account name>\SavedVariables\GuildLevelTracker.lua'
```

`--wow-root` selects a different installation root. `--lua-path` selects one
exact file and takes precedence over account discovery. Multiple account files
cause a safe stop until one is selected explicitly. A missing file reports the
expected `WTF\Account\<account name>\SavedVariables\GuildLevelTracker.lua`
path and suggests checking that WoW has completed a clean logout.
