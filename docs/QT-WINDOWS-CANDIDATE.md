# Qt Windows development candidate — phase 3.1

The separate build entry point is `tools/build_qt_candidate.py`. It uses
`windows/qt_client.py`, PyInstaller 6.22.3 and PySide6 6.12.0 on native Windows
x64 with CPython 3.12.10. The Tk build entry point and build script are
unchanged. The candidate is not an installer, release or installed-client
replacement.

Build from the repository root in the provisioned `.venv-qt`:

```powershell
.\.venv-qt\Scripts\python.exe -m pip install -r windows\requirements-qt-build.lock
.\.venv-qt\Scripts\python.exe tools\build_qt_candidate.py
```

The builder refuses to overwrite a previous candidate. It validates the
existing pinned GuildLevelTracker manifest and copies only QSS, the approved
logo, background, Discord image, nine named class PNGs and the two pinned
GuildLevelTracker payload files. It does not recurse through design,
SavedVariables, AddOns, user profiles or test fixtures. PyInstaller's PySide6
hooks supply Qt platform files; the archive check requires `qwindows.dll`.

Candidate: `build/qt-candidates/qt-dev-20261030-203816/dist/PepeLevelTrackerQt.exe`

- Product/file version: **0.2.0** from `windows/product_version.py`.
- Size: **58,416,559 bytes**.
- SHA-256: `db59d9d511aaf38f985fa64ee8186474665eb19bd62e8def98061729ebbedc5a`.
- Evidence: `build/qt-candidates/qt-dev-20261030-203816/work/evidence.json`.
- Frozen UI capture: `build/qt-candidates/qt-dev-20261030-203816/work/frozen-ui.png`.

The EXE passed `--check-ui` and `--capture-ui` in frozen mode. Those switches
create no product profile and make no network call; they verify Qt startup,
QSS and all image files. A separate launch in normal client mode used a fresh
isolated `LOCALAPPDATA` under this candidate directory; the process remained
alive and created only its owned product profile marker. It was stopped after
the smoke test. The normal launch did not log into Discord or touch a game.

The preceding `qt-dev-20261030-203548` attempt built an EXE but failed its
frozen UI test because the QSS path assumed the source directory. The frozen
resource root was corrected before this new candidate; the failed attempt is
retained as development evidence.

Native credential/OAuth, staging sync, actual game install, clean-machine
startup, autostart and tray/reboot acceptance remain **BLOCKED — MANUAL
VERIFICATION REQUIRED**. The current source autostart gate intentionally
requires a verified installed EXE and was not bypassed. Class artwork
redistribution rights also remain to be reviewed before any publication.
