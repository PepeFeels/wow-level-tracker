# Windows GUI V2 — isolated preview

Run from the repository root on Windows with CPython 3.12+ and its bundled
Tcl/Tk installed. No third-party Python package, EXE build, receiver or Discord
account is needed. These commands use synthetic in-memory data only:

```powershell
py -3 tools/preview_windows_gui.py --state filled --size 1100x720
py -3 tools/preview_windows_gui.py --state receiver-expanded --size 1403x925
py -3 tools/preview_windows_gui.py --state first-launch --size 1100x720
```

The first command opens the collapsed design. `Edit private receiver` expands
it within the connection panel; `Hide private receiver` collapses it. Discord
stays visible. Preview actions cannot execute network/profile operations;
saving a receiver is blocked, even if the method is called directly. The normal
production constructor, real preferences, DPAPI and file watcher are not used.
The synthetic receiver hostname deliberately matches the established project
default; no server is contacted.

Other `--state` values: `persisted`, `missing-file`, `signed-out`, `signed-in`,
`busy`. `--visibility Shown|Hidden|Unavailable` controls the enrolled synthetic
character's server-status example. The unregistered row stays `Unavailable`.
No API exists for global membership totals, so `MEMBERS` shows a dash;
`CHARACTERS` is the actual number of parsed local records, including in preview.

For layout checks use `--size 1403x925|1100x720|900x650|800x600` and
`--dpi 100|125|150`. This sets Tk pixels per point for a repeatable font/geometry
check; also check actual Windows display scaling and assistive technology on a
Windows desktop. Small windows at high DPI can scroll the upper content while
keeping actions, the checkbox and the status below it visible. A horizontal
scrollbar preserves readable table columns when their minimum widths do not fit.

Capture both expanded and collapsed states with Windows GDI (BMP, no Pillow):

```powershell
py -3 tools/preview_windows_gui.py --state filled --size 1403x925 --dpi 100 --screenshots .\artifacts\gui-v2
py -3 tools/preview_windows_gui.py --state filled --size 1100x720 --dpi 100 --screenshots .\artifacts\gui-v2
```

These commands exit after capture. Four files are produced:
`1403x925-100-collapsed.bmp`, `1403x925-100-expanded.bmp`,
`1100x720-100-collapsed.bmp`, `1100x720-100-expanded.bmp`.
Capture targets only the synthetic preview window with `PrintWindow`, including
its native titlebar. `--size` sets Tk's client area; Windows adds native window
borders/titlebar, so the captured full-window dimensions will be slightly larger.
Use a desktop large enough for the requested window. Compare the results with
`/home/codex-dev/wlt-backups/gui-v2-before-codex-20261024/design-reference.png`
and the primary requirements in `GUI_DESIGN_V2.md`.

## Implementation and limits

The existing Tkinter/ttk framework remains in use. The layout now has distinct
white connection and character panels, a light statistics card, a large heading,
consistent original line icons, in-panel receiver settings and responsive action
buttons in the specified order. The file field is genuinely empty on a clean
profile, with a visual placeholder and permanent installation guidance. Only
explicitly selected, parsed files are saved through the existing preferences.
The addon declares account-wide `SavedVariables: GuildLevelTrackerDB`, so the
help points to `WTF/Account/<YourAccount>/SavedVariables`, not a character folder.

Native ttk Treeview holds all six text columns and keyboard selection. Canvas
adornments provide class badges, bold names/levels, green/gray enrollment markers
and visibility switches. Clicking a known visibility state uses the same existing
server-authoritative action as the button. Unknown status never appears Hidden.
Focus and selection stay on the native table; Windows screen-reader behavior of
the adorned table still requires manual validation.

Remaining visual differences: ttk's `clam` controls have square corners rather
than true Fluent rounded corners; the original geometric crest/class icons are
fallbacks, not the reference's WoW emblem or illustrated portraits. No licensed
reference assets were found or added. Font rasterization, native titlebar icon,
subpixel spacing and exact reference proportions are not pixel-matched. A safe
next step is to supply licensed image assets and, if desired, review a ttk theme
with rounded widget elements while retaining the existing workflow and framework.
No framework migration is required for the present implementation.

## Validation on the development host

This Linux environment has neither Tkinter nor a Windows desktop. No actual GUI
screenshots have been produced, no screenshot diff has been performed, and
Windows geometry/DPI/accessibility and GDI capture remain unverified. Do not treat
the runnable preview as evidence that native visual acceptance has passed.

Controller, parser, receiver configuration, vault safety and OAuth regression
checks are recorded in `GUI_DESIGN_V2_REVIEW.md`. Native tests cover every preview
state at both requested sizes plus 900×650 and 800×600, at 100/125/150% Tk scaling:

```powershell
py -3 -m unittest discover -s tests -p test_preview_windows_gui.py -v
py -3 -m unittest discover -s tests -p test_gui_client.py -v
py -3 -m unittest discover -s tests -p test_gui_preferences.py -v
```
