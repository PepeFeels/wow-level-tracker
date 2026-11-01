# Qt 1.1.0 run5 — uninstall registration and autosync acceptance checks

Date: 2026-11-01
Branch: `feature/v1.1.0`
Status: **PASS — run5 packaging and host-side regression checks; not mounted in the VM**

## Root cause: uninstall entry expectation

I01 previously searched HKCU's Uninstall keys for an exact `DisplayName` of `Pepe's Level Tracker`. Inno Setup registers the actual product as:

- Key: `PepeFeels.WoWForeverLevelTracker.Qt_is1`
- DisplayName: `Pepe's Level Tracker version 1.1.0`
- DisplayVersion: `1.1.0`
- InstallLocation: `%LOCALAPPDATA%\Programs\PepeLevelTrackerQt`
- UninstallString: quoted path to `unins000.exe` in that install directory

The old expectation did not match the valid Inno Setup record and therefore failed I01 despite the installed EXE, hash, and Run entry being correct.

`tools/qt_vm_acceptance_checks.ps1` now filters product-related uninstall entries by product key, product display-name prefix, expected install location, or expected uninstaller path. It requires exactly one matching record and then checks the exact key name, product display name, version, install location, and quoted uninstaller path. This catches missing, duplicate, or malformed records.

## Autosync measurement

The former I01 sequence read `gui_preferences.json` before first normal application startup. Its later `--capture-ui` launch explicitly avoids profile creation and preference writes, so it could not establish the new-profile default.

I01 now verifies that the Qt profile and preference file are absent after installation, launches the installed EXE normally with no command-line mode, waits for its new-profile initialization, and requires `auto_sync` to be a JSON boolean `true`. It also requires `saved_file` to remain empty, confirms the Qt process is running and no legacy Tk executable is running, then checks the preference again after the offline UI smoke. With no SavedVariables file configured and the guest offline, the test does not initiate a sync.

## Regression results

`tests/qt_vm_acceptance_checks_regression.ps1`: **11 expected outcomes**:

- Exact Inno Setup product record: **PASS**.
- Wrong product name, version, install folder, uninstaller, missing entry, and duplicate entry: **all rejected**.
- Persisted boolean `auto_sync=true`: **PASS**.
- `auto_sync=false`, missing `auto_sync`, and a string instead of a JSON boolean: **all rejected**.

`tests.test_qt_windows_installer`: **13 passed**, including the SID/profile tests. PowerShell parser: **0 syntax errors** for the source acceptance/builder/helpers/regression scripts and the extracted run5 scripts.

Combined `tests.test_gui_preferences tests.test_qt_windows_installer`: **23 passed**.

## Run5 artifact verification

Output directory: `build/qt-vm-acceptance-20261101-autostartfix2-run5-uninstall-autosync/`
ISO: `build/qt-vm-acceptance-20261101-autostartfix2-run5-uninstall-autosync/PepeLevelTrackerQt-1.1.0-VM-ACCEPTANCE.iso`
ISO SHA-256: `b0c310681144d1c0728811d65a36e5701ea4f1ff9018df5c4b30c22571c870ce`

| Artifact | SHA-256 |
|---|---|
| Installer | `0b07944b53b6132f4d7e82525ed71e8255fd0847e4caff0c5f9b97f73928abe6` |
| Qt EXE | `49b86e28b993b8a2f609a4e4973d159278abfb13b20d5e0e0ac3df946061bc41` |
| `acceptance.ps1` | `a24e695fc1b4cd4a14830480c2f0c1cc10dade5a9396d5054797dfd0e20d4874` |
| `checks.ps1` | `6ef63ce7012b87d9cf0f5061cf9aec54fba3b1f48bff7b6e1a9ffc029dc13f20` |
| `identity.ps1` | `f3b8fc7ca1e79cfdac478f042f28dbbc75d67fa9bc71e2ea8383319e857e052b` |
| `acceptance-config.json` | `5611c22c44a1157ebefbeb1f3321a333e7ab24a65f09d90ebde4bc7ced43f9df` |

The ISO was extracted to `verified-iso-content/`. Its exact allowlist and every `SHA256SUMS.txt` entry were verified against the extracted files. All packaged PowerShell scripts parse without errors. No profile, token, credential, database, or DPAPI-shaped files were included. The installer and Qt EXE were unchanged.

No VM operation, installation, uninstallation, snapshot restore, or ISO mount was performed. Run5 packaging is ready for a separately authorized I01 rerun; Windows acceptance has not yet passed.
