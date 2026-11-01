# Qt 1.1.0 Run13 Inno InitializeSetup fix — 2026-11-01

Status: **PASS for local installer compilation and Run13 package integrity;
BLOCKED — MANUAL VERIFICATION REQUIRED for Windows VM acceptance.** No VM,
account, profile, registry value, snapshot or DPAPI data was changed.

## Root cause and fix

Run12 I06 logged `InitializeSetup raised an exception (fatal)` because the
callback evaluated `OwnedQtLocation`. That helper expanded `{app}` to find the
owner marker, but Inno Setup does not initialize `{app}` until after
`InitializeSetup`.

The installer now has `OwnedQtLocationAt(Path)`. `InitializeSetup` captures
the prior-install ownership state using the fixed per-user default destination
under `{localappdata}`, which is available at that stage. Later callbacks
continue checking the selected `{app}` through `OwnedQtLocation`,
`SafeQtLocation` and the existing reparse/owner checks. `InitializeSetup` is
the only early callback; it and its call path no longer expand `{app}`. Other
uses are declarative setup entries or callbacks after app-directory
initialization, including `PrepareToInstall` and uninstall callbacks.

The suite's installer-change approval gate no longer applies to I05 because I05
does not invoke Setup. I05 still requires explicit test-mutation and
process-termination approvals; installer, registry and uninstall scenarios
retain their separate gates.

## Candidate and package

The Qt executable was reused without a rebuild. Its previously verified
candidate SHA-256 remains:
`49b86e28b993b8a2f609a4e4973d159278abfb13b20d5e0e0ac3df946061bc41`.
Runtime, addon and asset source hashes still match that candidate's provenance;
current source drift is confined to the Inno script and acceptance/test
packaging. The previous candidate's 168 source tests and 5 frozen EXE tests
remain historical evidence for this unchanged Qt binary.

- Installer: `dist/qt-installers/qt-dev-20261101-initialize-setup-fix/PepeLevelTrackerQt-1.1.0-Setup.exe`
- Installer SHA-256: `9aa55924bbb30ecf1ce49c1d9df046b30e6663c2c8577401f034a91231f1cc94`
- Compiler: verified installed Inno Setup 6.7.3 `ISCC.exe`; SHA-256
  `0a8757031b33777e4c9cbffee40f11a5062b36d25cbe144c1db73b6102b80ad7`,
  Authenticode signature Valid.
- Compiler log reports successful compile and verification. It packages the
  exact expected Qt EXE and only the existing allowlisted application/addon
  payload files.
- Run13 ISO:
  `build/qt-vm-acceptance-20261101-run13-initialize-setup-fix/PepeLevelTrackerQt-1.1.0-VM-ACCEPTANCE.iso`
- ISO SHA-256:
  `cafa741d7e93fc3d2b627075d49d631c75d1187d84b02123cbb2d0d585765edb`
- ISO contains 9 manifest entries. Independent ISO SHA-256 and extracted
  `SHA256SUMS.txt` verification passed. Configured installer and EXE hashes
  match the artifacts. No profile-, credential-, token-, DPAPI-, SQLite- or
  database-shaped file was found.

## Local test results

- Installer safety and Windows installer contract tests: **22 PASS**,
  including fresh/owned callback path, no early `{app}` expansion, and no
  `-ApproveInstallerChanges` requirement for I05.
- PowerShell acceptance-check regression: **16 expected outcomes**.
- PowerShell account identity regression: **5 expected outcomes**.
- PowerShell Inno diagnostics regression: **PASS**.
- PowerShell parser: **0 errors** across source and extracted ISO scripts.
- Inno Setup compile: **PASS**.
- `git diff --check`: **PASS** (only existing line-ending notices).

A new full native source-suite evidence refresh was attempted without rebuilding
Qt. It did not pass on the host: DPAPI integration tests returned WinError 2,
and the initial base-Python attempt lacked the locked PySide6 environment. No
DPAPI or product code was changed. The earlier recorded 168/5 candidate test
results are preserved as historical results; this audit does not claim a new
full-suite pass.

## Windows scenarios to rerun

Because the changed callback executes for every Setup invocation, rerun every
scenario that installs or repairs with the new installer: **I01, I02, I03,
I06, I08, I09, I10 and I13**. I06 is the direct repair regression. I01 and
I02/I03/I08/I10 require a verified clean product baseline; the current I01
profile cannot be treated as clean. I09 needs its synthetic Build 7 baseline.
I13 includes uninstall and remains subject to explicit uninstall approval.

**I05** does not execute Setup and its Run12 process result remains valid for
the unchanged Qt EXE, if recorded PASS; the new no-installer-approval behavior
is locally regression-tested. **AccountCheck** is unaffected. **I11** is
unaffected by the Inno callback and may retain a prior PASS for this exact EXE;
otherwise it remains unexecuted. No prior PASS is substituted for testing the
new installer where the callback runs.

Run13 is not mounted. No commit, push, merge, tag, release or publication was
performed. Release readiness still depends on the new installer VM scenarios,
especially I01, I06 and I09, followed by the remaining P0 acceptance cases.
