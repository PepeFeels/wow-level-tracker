# Read-only Windows file selection preview

The preview checks which SavedVariables file **would** be selected without
reading that file's contents, reading any tokens, sending any network requests,
or updating the installed client.

From the repository root in PowerShell:

```powershell
py windows/check_installation.py
py windows/check_installation.py --date 2026-11-02
py windows/check_installation.py --date 2026-11-03
py windows/check_installation.py --date 2026-11-04
py windows/check_installation.py --mode forever
```

On Windows, install `tzdata` if Python cannot resolve Europe/Stockholm.
The code is not automatically installed on any Windows or Ubuntu machine.
The real client migration and token exchange are **not** part of this PR.
