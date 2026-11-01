# Qt 1.1.0 run7 — InstallLocation comparison and SSH status

Date: 2026-11-01
Branch: `feature/v1.1.0`
Status: **PASS — test correction and run7 packaging verified; VM execution blocked by SSH handshake failure**

## SSH and identity check

The attempted SSH target was `WLTInstallerTest@127.0.0.1:2222`, with `BatchMode=yes` and a five-second connection timeout. TCP probing did not establish a usable service. OpenSSH then reported:

```text
Connecting to 127.0.0.1 [127.0.0.1] port 2222.
Connection established.
kex_exchange_identification: write: Connection refused
banner exchange: Connection to UNKNOWN port -1: Connection refused
```

The connection closed during SSH key exchange, before a host-key exchange or authentication. Therefore no remote Windows account or session identity could be verified. No guest command or acceptanstest was run over SSH; no password or permission was changed.

## InstallLocation reproduction and correction

A regression entry with the correct Qt product ID and `InstallLocation` ending in `\` failed on the run6 comparison, even though both paths normalize to the same location. The run6 code compared the raw strings with `-ine`, which rejects the trailing separator.

The search still selects product candidates by exact product ID first and uses raw string checks for unrelated entries, so invalid paths belonging to other programs never reach path parsing. Only after the exact product record is selected does the verifier normalize its `InstallLocation`. Invalid product-owned paths return a validation failure; trailing-separator variants of the expected product directory compare equal after normalization. UninstallString remains exact and malformed values in the Qt record remain rejected.

The regression was run before and after the correction:

- Before: trailing-slash case failed with `Qt uninstall InstallLocation mismatch.`
- After: trailing-slash case passes; invalid product-owned paths are rejected; irrelevant invalid uninstall strings are ignored.

`tests/qt_vm_acceptance_checks_regression.ps1`: **16 expected outcomes**. It covers both irrelevant invalid InstallLocation and UninstallString values. Combined `tests.test_gui_preferences tests.test_qt_windows_installer`: **23 passed**. PowerShell syntax parser: **0 errors** for source and packaged scripts.

## Run7 media

Output directory: `build/qt-vm-acceptance-20261101-autostartfix2-run7-installlocation-normalize/`
ISO: `build/qt-vm-acceptance-20261101-autostartfix2-run7-installlocation-normalize/PepeLevelTrackerQt-1.1.0-VM-ACCEPTANCE.iso`
ISO SHA-256: `6ca9582790e7bf645ba97e0c4bf59d434fec7cb311c36e12133f84cb98e97f50`

| Artifact | SHA-256 |
|---|---|
| Installer | `0b07944b53b6132f4d7e82525ed71e8255fd0847e4caff0c5f9b97f73928abe6` |
| Expected Qt EXE | `49b86e28b993b8a2f609a4e4973d159278abfb13b20d5e0e0ac3df946061bc41` |
| Packaged `checks.ps1` | `d41ff63431d86acdcd640405dadab0dcbdb37355fc11192457ab0af3cad15863` |

The ISO was extracted and its exact file allowlist and every SHA256SUMS entry were verified. All packaged scripts parse without errors; no profile, token, credential, database, or DPAPI-shaped files were included. Run4, run5, and run6 artifacts and the installer/EXE remain unchanged. Run7 was not mounted.
