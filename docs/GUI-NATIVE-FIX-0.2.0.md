# ver2 / 0.2.0: native GUI failure investigation

## Evidence and scope

The user reports a Windows CPython 3.12.10 native run with 181 tests and three
GUI assertion failures: initial client area 1092x718 instead of 1100x720, and
the second preview row ending at 118 in a 117-pixel table in receiver-expanded
state at 100% DPI for requested 1403x925 and 1100x720 windows. The full Windows
log, actual desktop size and window-manager limits were not supplied.

Only `windows/gui_client.py` changes product behavior. Existing native tests and
build gates are unchanged. No new privileges, screen settings, account, SSH
configuration, production service or GitHub publication are involved.

## Layout defect and candidate correction

The Treeview requested only one data row (`height=1`). The outer canvas sizes
its content using requested height, so the second row has no guaranteed minimum
space. A second-row bbox can exist even when the row is clipped at the bottom.
Requesting two rows lets Tk include both rows, the heading and theme borders in
the layout's natural minimum, rather than adding a guessed pixel offset.

The receiver editor also always gridded an empty error label. An empty ttk Label
still requests font-line height. The fix grids that row only for a nonempty
error message, and removes it when the error is cleared. This recovers genuine
unused space while retaining wrapped validation errors and small-window scrolling.

The reported Windows clipping is consistent with these defects; whether this
candidate resolves the complete native matrix must be verified on Windows.

## Initial geometry: unresolved environment versus initialization diagnosis

The code requests 1100x720 and never later requests 1092x718. The same reported
118-pixel row endpoint for two requested window sizes suggests that actual window
sizes may be constrained; this is an inference, not a confirmed diagnosis.
Tk's Windows window manager computes client maximums from system tracking limits
minus decorative frame dimensions; see the primary implementation's `GetMaxSize`
and `SetLimits` in
https://github.com/tcltk/tk/blob/core-8-6-branch/win/tkWinWm.c.
Do not hardcode larger maximums, disable decorations, add pixel offsets, force
repeated resizes or relax geometry assertions to hide the failure.

Run this diagnostic under the same Windows test account/session and Python:

```powershell
& $buildPython -I -c "import tkinter as tk; r=tk.Tk(); print('Tk', r.tk.call('info','patchlevel')); print('screen', r.winfo_screenwidth(), r.winfo_screenheight(), 'max-before', r.maxsize()); r.geometry('1100x720'); r.update(); print('actual', r.geometry(), 'client', r.winfo_width(), r.winfo_height(), 'max-after', r.maxsize(), 'scaling', r.tk.call('tk','scaling')); r.destroy()"
```

Return this output with the native failure log. This distinguishes a desktop/WM
limit from application initialization behavior without changing either one.
No speculative code change is made for the first failure pending that evidence.

## Linux results executed for this change

Project venv, three separate unittest discovery runs:

- `test_gui_client.py`: 25 run, 24 passed, 1 native Windows skip.
- `test_preview_windows_gui.py`: 7 run, 5 passed, 2 native Windows skips.
- `test_gui_preferences.py`: 6 run, 6 passed.
- `compileall` for `windows/gui_client.py` and `git diff --check`: passed.

Total: 38 run, 35 passed, 0 failures/errors, 3 skipped. Linux has no tkinter or
display here; controller tests use their existing synthetic widget boundary.
These runs do not prove native rendering. Windows rerun remains
**BLOCKED — MANUAL VERIFICATION REQUIRED**. The prior SSH socket denial is not
bypassed or retried as part of this focused source fix.

## Transfer and Windows rerun

Use the new source-verification ZIP and its MANIFEST.json/SHA256SUMS.txt supplied
with this fix. The previous ZIP predates this change. Transfer through the
existing approved operator path; no GitHub push is needed. Verify ZIP SHA-256,
expand to a **new** directory under WLTTest, then verify all FILES.sha256 entries
using the existing handoff procedure. Do not copy into prior build output or
overwrite previous failure logs. SOURCE-GIT.json records the base commit and
uncommitted worktree status; this is a working-tree source candidate.

From the new source root, with the existing approved Python 3.12.10 build venv:

```powershell
& $buildPython -I -B -m unittest discover -s tests -p test_gui_client.py -v
if ($LASTEXITCODE) { throw 'GUI tests failed: retain logs' }
& $buildPython -I -B -m unittest discover -s tests -p test_preview_windows_gui.py -v
if ($LASTEXITCODE) { throw 'Preview matrix failed: retain logs' }
& $buildPython -I -B tools/build_windows_beta.py --expected-python 3.12.10
if ($LASTEXITCODE) { throw 'Native build failed: retain logs' }
```

Run in the isolated interactive Windows desktop session, without real data or
credentials. All native tests must execute without skips, including the full
state/size/DPI matrix and repeated receiver expansion/collapse. Also verify that
an invalid receiver displays a wrapped error and that clearing/saving a valid
receiver reclaims the empty error row, using only an approved test receiver.
Return actual window sizes and the second-row bbox/table height for failing
cases. Build fresh EXE/provenance and then use the existing Inno builder only if
the required native tests pass. Old provenance must never be reused or edited.
