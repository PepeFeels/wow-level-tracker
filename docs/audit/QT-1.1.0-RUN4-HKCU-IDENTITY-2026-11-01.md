# Qt 1.1.0 run4 — HKCU identity correction

Date: 2026-11-01
Branch: `feature/v1.1.0`
Status: **PASS — identity fix and run4 packaging verified; not mounted in the VM**

## Root cause

The previous `Account-Assertions` compared:

```powershell
(Get-Item 'HKCU:\').Name -like "HKEY_USERS\$identitySid*"
```

PowerShell's Registry provider reports the root key's display name as `HKEY_CURRENT_USER`. That is an alias, not the underlying hive path, so it cannot match `HKEY_USERS\<SID>`. The check therefore rejected a correct interactive session even when the process SID matched, the `HKEY_USERS\<SID>` hive existed, and the profile mapping was correct.

## Correction and retained safeguards

`tools/qt_vm_identity.ps1` now uses the read-only Win32 `RegOpenCurrentUser` call and `NtQueryKey(KeyNameInformation)` to retrieve the current process's canonical registry object name. The verifier requires that name to equal `\REGISTRY\USER\<expected SID>`. It separately checks:

- The account name is `WLTInstallerTest` and the process token SID equals the recorded test-account SID.
- `HKEY_USERS\<SID>` is present (loaded hive).
- The canonical HKCU object name resolves to that exact SID.
- `USERPROFILE`, the SID's `ProfileList\ProfileImagePath`, and `C:\Users\WLTInstallerTest` all resolve to the same profile.
- The pre-existing non-administrator and interactive-session checks still pass before installation.

The flawed provider-name comparison was replaced, not the user, SID, hive, profile, or privilege checks. If native key-name lookup fails, the verifier fails closed. `tools/build_qt_vm_acceptance_iso.ps1` includes `identity.ps1` in the media allowlist and checksum manifest; the installer and application were not changed.

## Regression and syntax checks

`tests/qt_vm_identity_regression.ps1` exercises five synthetic cases:

1. Correct username, SID, loaded hive, and profile: **PASS**.
2. Wrong process SID: **REJECTED**.
3. Unloaded user hive: **REJECTED**.
4. Wrong ProfileList profile path: **REJECTED**.
5. HKCU canonical path mapped to another SID: **REJECTED**.

Results: `tests.test_qt_windows_installer` **12 passed**; identity regression cases **5/5 expected outcomes**; PowerShell parser **0 errors** for the acceptance script, identity helper, ISO builder, regression script, and packaged scripts. A host-only native API probe returned `\REGISTRY\USER\.DEFAULT` for the sandbox process, demonstrating that the helper reads the canonical object name rather than the PowerShell provider alias. This is not guest evidence.

## Run4 artifact verification

Output directory: `build/qt-vm-acceptance-20261101-autostartfix2-run4-hkcuidentity/`
ISO: `build/qt-vm-acceptance-20261101-autostartfix2-run4-hkcuidentity/PepeLevelTrackerQt-1.1.0-VM-ACCEPTANCE.iso`
ISO SHA-256: `39a653172f6c4df27b5bb971578ac5228335927dd885dadd5be196dbc55c80e0`

| Artifact | SHA-256 |
|---|---|
| Installer | `0b07944b53b6132f4d7e82525ed71e8255fd0847e4caff0c5f9b97f73928abe6` |
| Qt executable | `49b86e28b993b8a2f609a4e4973d159278abfb13b20d5e0e0ac3df946061bc41` |
| Packaged `acceptance.ps1` | `118cebd3d914219e668a2d9c99801c89fe26b09803140db5f8d0da25570fea20` |
| Packaged `identity.ps1` | `f3b8fc7ca1e79cfdac478f042f28dbbc75d67fa9bc71e2ea8383319e857e052b` |
| `acceptance-config.json` | `5611c22c44a1157ebefbeb1f3321a333e7ab24a65f09d90ebde4bc7ced43f9df` |

Run4 was extracted to `verified-iso-content/`. The configured installer and EXE hashes match the requested values; all `SHA256SUMS.txt` entries match the extracted files; the exact allowlist and all packaged PowerShell syntax checks pass. No profile, token, credential, database, or DPAPI-shaped file is present.

No VM configuration, account, profile, registry, snapshot, or guest state was changed. The ISO was not mounted, and no installation was attempted. This report does not claim I01 passed.
