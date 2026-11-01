# Qt 1.1.0 run6 — robust Uninstall registry scanning

Date: 2026-11-01
Branch: `feature/v1.1.0`
Status: **PASS — regression checks and run6 packaging verified; not mounted in the VM**

## Reproduction and cause

The previous `Assert-WltUninstallRecord` called `[IO.Path]::GetFullPath()` on every registry entry's `InstallLocation` and `UninstallString` while searching HKCU's Uninstall key. An unrelated synthetic entry with `UninstallString` `"C:\Vendor\Bad|Path\unins000.exe"` reproduced the reported exception:

`Exception calling "GetFullPath" with "1" argument(s): "Ogiltiga tecken i sökvägen."`

## Correction

The search now identifies candidate product records using the exact Inno Setup product ID first, then safe string-only comparisons of product DisplayName and exact expected install/uninstaller strings. It never parses or normalizes paths from unrelated registry entries.

Once the exact product-ID entry is selected, the verifier requires exactly one matching candidate and checks its exact product ID, DisplayName, DisplayVersion, InstallLocation, and quoted UninstallString. Path fields are compared directly with the known expected strings; malformed or altered values in our own entry fail validation. Missing, duplicate, or manipulated records remain rejected.

## Regression results

`tests/qt_vm_acceptance_checks_regression.ps1` passed **14 cases**: exact product record and irrelevant invalid uninstaller path accepted; wrong product name/version/install folder/uninstaller, invalid paths in the product's own install/uninstaller fields, missing record, duplicate records, and invalid autosync states rejected; persisted boolean `auto_sync=true` accepted.

Combined `tests.test_gui_preferences tests.test_qt_windows_installer`: **23 passed**. PowerShell parser: **0 syntax errors** for the acceptance script, checks module, ISO builder, and regression script.

## Run6 artifact verification

Output directory: `build/qt-vm-acceptance-20261101-autostartfix2-run6-invalid-uninstall-entries/`
ISO: `build/qt-vm-acceptance-20261101-autostartfix2-run6-invalid-uninstall-entries/PepeLevelTrackerQt-1.1.0-VM-ACCEPTANCE.iso`
ISO SHA-256: `b24098c5a3379cc522e362b4df27f8a8bb9a2844f83eb1c67ba85c2515694748`

| Artifact | SHA-256 |
|---|---|
| Installer | `0b07944b53b6132f4d7e82525ed71e8255fd0847e4caff0c5f9b97f73928abe6` |
| Qt EXE | `49b86e28b993b8a2f609a4e4973d159278abfb13b20d5e0e0ac3df946061bc41` |
| Packaged `checks.ps1` | `cfd8bf8bfb71c1bf43b5de4107dd36396d0d44340f86c946928ceb80322f74ec` |

The run6 ISO was extracted to `verified-iso-content/`. Its exact file allowlist and every `SHA256SUMS.txt` entry match the extracted content. The configured installer and Qt EXE hashes are correct. All packaged scripts parse without errors. No profile, token, credential, database, or DPAPI-shaped file is present.

The installer and Qt EXE were not modified. No VM action, ISO mount, snapshot restore, installation, or uninstallation was performed. Run4 and run5 artifacts remain unchanged.
