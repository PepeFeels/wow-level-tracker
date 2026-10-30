# PySide6 GUI phase 1

Run `python windows/qt_prototype.py` in an environment with PySide6 installed.
The prototype imports only Qt and Python standard library modules. It does not
read product profiles, game files, credentials or SavedVariables and does not
connect to Discord or a receiver. Buttons that imply product actions are disabled.

## Existing architecture

- `windows/gui_client.py` is the Tk entry point and combines the original UI,
  background queue, Discord workflow client, SavedVariables reading, preference
  storage and synchronization scheduling. Its `main()` starts `ImmersiveWindow`.
- `windows/immersive_client.py` subclasses that window and adds the Classic
  shell, tray, stable snapshot watching, setup and installation controls.
- `windows/gui_table.py` draws Tk canvas adornments over a `ttk.Treeview`.
- `windows/browser_client.py`, `savedvariables.py`, `sync_state.py`, credential
  and receiver modules, addon manager, detection and startup modules can remain
  intact. A later phase needs a narrow Qt controller adapter around them.
- `tools/build_windows_beta.py` freezes `windows/gui_client.py` with Tk imports.
  Its build list and frozen acceptance tests remain unchanged in phase 1.
  Native GUI/startup tests are in `tests/test_gui_client.py`,
  `test_immersive_*.py`, `test_windows_startup.py` and `test_frozen_windows.py`.

## Visual assets and deviations

The requested class source is `orourkek/Wow-Icons`, `images/class/64`.
The repository declares Unlicense, but that declaration does not establish
ownership or redistribution rights for Blizzard artwork. Distribution review
is required before packaging. The prototype looks for the actual nine PNGs
under `windows/qt_assets/class/<lowercase class>.png`; no generated replacements
are used. Missing icons leave the icon cells empty. The class column uses
square icons and the character column clips the same PNG to a circle.

No verified WoW Forever logo asset exists in this repository. `WF` is a
temporary text mark; a verified `windows/qt_assets/wow_forever.png` is used
automatically if provided. There was no supplied pixel design reference, so
spacing and colors follow the written requirements only. The Settings, Setup
and About pages are visual placeholders; synchronization is intentionally
inactive. No Qt packaging or installer changes were made.

## Acceptance status

The screenshot target is a 1920 × 1080 desktop. Capture requires a local
PySide6 installation and a usable desktop, neither of which can be created by
this phase without separate permission for installation. Until an actual
capture is made, screenshot verification is **BLOCKED — MANUAL VERIFICATION
REQUIRED**. Tk launch verification and test results must likewise reflect
only commands actually executed.
