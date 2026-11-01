# Qt 1.1.0 Windows acceptance ISO — run3 packaging

Date: 2026-11-01
Branch: `feature/v1.1.0`
Status: **PASS — packaging and host-side checks only; no VM mount or installation performed**

## Cause and changes

The previous run2 acceptance media had stale hash expectations in its acceptance script. The ISO builder also accepted only an installer hash, so it could not bind the installed executable expectation to the test media.

`tools/qt_vm_acceptance.ps1` now requires both `InstallerSha256` and `ExpectedExeSha256`, rejects missing or malformed values before entering the scenario, and compares them to builder-generated `acceptance-config.json` before any scenario action. It verifies the DVD installer hash before scenario actions and uses the configured executable hash for the post-install assertion. I01 prechecks the interactive standard account, loaded profile and matching HKCU hive, non-elevated state, offline adapter state, clean product paths, and absence of a running legacy Tk executable before setup starts. It then checks default autostart, HKCU Run target, fresh-profile `auto_sync`, installed executable hash, version and launch smoke.

`tools/build_qt_vm_acceptance_iso.ps1` now requires explicit installer and executable hashes. It checks both before creating the staging directory: the installer file must match the supplied installer hash, and the installer's packaged `payload/PepeLevelTrackerQt.exe` must match the supplied executable hash. It writes those checked values to `acceptance-config.json` and generates `run-acceptance.ps1`, which forwards both values to `acceptance.ps1`. The acceptance script rejects missing, malformed, or mismatched configuration before setup. The generated ISO is extracted and compared with the staged files; an exact media allowlist and per-file `SHA256SUMS.txt` are enforced.

## Inputs and provenance

| Artifact | Path | SHA-256 |
|---|---|---|
| Qt candidate | `build/qt-candidates/qt-dev-20261101-123300-autostartfix2/dist/PepeLevelTrackerQt.exe` | `49b86e28b993b8a2f609a4e4973d159278abfb13b20d5e0e0ac3df946061bc41` |
| Installer | `dist/qt-installers/qt-dev-20261101-124500-autostartfix2/PepeLevelTrackerQt-1.1.0-Setup.exe` | `0b07944b53b6132f4d7e82525ed71e8255fd0847e4caff0c5f9b97f73928abe6` |
| Packaged Qt executable | `dist/qt-installers/qt-dev-20261101-124500-autostartfix2/payload/PepeLevelTrackerQt.exe` | `49b86e28b993b8a2f609a4e4973d159278abfb13b20d5e0e0ac3df946061bc41` |
| Installer provenance | `dist/qt-installers/qt-dev-20261101-124500-autostartfix2/installer-provenance.json` | identifies Qt 1.1.0 and the same installer/executable hashes |

The installer and its payload were read and hashed; neither was modified.

## Final run3 media

Output directory: `build/qt-vm-acceptance-20261101-autostartfix2-run3-acceptanceconfig/`
ISO: `build/qt-vm-acceptance-20261101-autostartfix2-run3-acceptanceconfig/PepeLevelTrackerQt-1.1.0-VM-ACCEPTANCE.iso`
ISO SHA-256: `28f4b49ffb173cafd353b651da95091003a99f2ca3ef55e2d33b23528b0d14f2`

The extracted ISO contents are under `verified-iso-content/`. The media contains exactly:

| File | SHA-256 |
|---|---|
| `PepeLevelTrackerQt-1.1.0-Setup.exe` | `0b07944b53b6132f4d7e82525ed71e8255fd0847e4caff0c5f9b97f73928abe6` |
| `acceptance.ps1` | `e4d563b4f5bec6014743589f03011d0bdb1cce391b6470fd4fe8e1e7e7d3a366` |
| `acceptance-config.json` | `5611c22c44a1157ebefbeb1f3321a333e7ab24a65f09d90ebde4bc7ced43f9df` |
| `bootstrap.ps1` | `b0c5763147aca19bf9476ffd93811ca854159a360cecc1c9222b50cfa8ecda38` |
| `run-acceptance.ps1` | `a0709ae321e32acaadfaaefbf4dd6877c7ad661de175bd2ed97289cbd8f4a5e3` |

`SHA256SUMS.txt` covers all five files above. Its entries were recomputed from the extracted ISO and all match. Both the JSON configuration and launcher contain the expected hashes. PowerShell parsing reported zero syntax errors for `acceptance.ps1`, `bootstrap.ps1`, and the generated launcher. The media allowlist contains no profile, token, credential, database, or DPAPI-shaped files.

## Verification

- `tests.test_qt_windows_installer`: **11 passed**.
- PowerShell parser: **0 errors** for the builder and all three packaged scripts.
- Negative builder check with an incorrect installer hash: rejected with exit code 1 before creating the output directory.
- Negative builder check with an incorrect expected Qt executable hash: rejected with exit code 1 before creating the output directory.
- Acceptance-script negative checks for a missing EXE hash, a wrong installer hash, and a valid-format but wrong EXE hash all exited with code 1 before setup launch.
- Builder verified the installer file hash, packaged executable hash, extracted ISO files, exact allowlist, and all manifest lines.
- Earlier intermediate run3 directories were left untouched; `run3-acceptanceconfig` is the final media built after all script and builder changes.
- No VirtualBox configuration, snapshot, guest, or VM media was changed. No ISO was mounted and no installation was run.

## Acceptance status

Packaging is **PASS**. Windows installation acceptance remains **NOT RUN**. The run3 ISO is ready for a separately authorized VM mounting and I01 test; this report does not claim any Windows test passed.
