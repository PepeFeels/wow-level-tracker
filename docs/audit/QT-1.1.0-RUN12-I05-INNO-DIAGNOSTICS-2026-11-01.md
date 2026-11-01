# Qt 1.1.0 Run12 I05 / installer diagnostics — 2026-11-01

Status: **PASS — local test package built and verified; no VM changes or guest
acceptance execution performed.**

## Run11 I05 finding

I05 started with an already installed and verified v1.1.0, but called
`Invoke-Setup` before exercising the background start and single-instance
behavior. That repair/install invocation was outside I05's stated purpose and
returned exit code 1 in Run11. The post-failure observations (the correct Qt
EXE and uninstall entry remained, Run pointed to the Qt EXE, and no Qt process
was running) are consistent with I05 having failed during this unnecessary
installer invocation, before its process assertions.

The Run11 Inno log contents were not available for this investigation. The
underlying reason for that specific Inno exit code therefore remains
**unverified**; no claim is made that it was a mutex, installation conflict,
parameter, or installer defect. New failures now include the requested Inno
log path and filtered diagnostic lines, while preserving the full log in the
test evidence directory. Secret-like `token`, `secret`, `password` and
`authorization` values in diagnostic lines are redacted.

## Changes

- I05 now requires the verified current install and its exact Qt `--background`
  Run value. It does not run Setup/repair. Its process-tree and repeated-start
  assertions remain in place.
- Setup and uninstall invocations use Windows argument quoting for log paths
  and report the Inno log path plus useful error lines on nonzero exit.
- The suite uses the same diagnostics for I09 baseline/current/recovery runs.
- I11 is ordered before I06 repair attempts, so the addon scenario can run
  before installer repair risks state. After I06 or I09 failure only, the suite
  records the failure and proceeds when it verifies current EXE/owner/product
  state, a recognized Qt Run value (ON or OFF), and no active Qt process. If
  any verification fails, later scenarios are blocked.
- The diagnostics helper is included in the ISO manifest.

## Run12 package

- ISO: `build/qt-vm-acceptance-20261101-run12-i05-inno-diagnostics/PepeLevelTrackerQt-1.1.0-VM-ACCEPTANCE.iso`
- ISO SHA-256: `5402aa75ce9c0746cffd4d055405518a3b6636fcf3cafeafc9439cfd32cc0e75`
- Installer SHA-256: `0b07944b53b6132f4d7e82525ed71e8255fd0847e4caff0c5f9b97f73928abe6`
- Payload / expected Qt EXE SHA-256: `49b86e28b993b8a2f609a4e4973d159278abfb13b20d5e0e0ac3df946061bc41`
- Build 7 baseline installer SHA-256: `0810dd631f750a8e1bc61d33d2e0270288a33bf09d5a31f482d64a11b795e90d`
- Extracted ISO manifest: 9 payload entries verified; installer hash matches;
  all 6 PowerShell scripts parse with zero errors; no profile, credential,
  token, DPAPI, SQLite or database-shaped files found.
- ISO builder independently extracted and verified each file against staged
  bytes and `SHA256SUMS.txt`; a separate post-build check repeated manifest and
  ISO SHA-256 verification.

## Local test results

- `tests.test_qt_windows_installer`: **15 passed**.
- Inno diagnostics PowerShell regression: **PASS** for quoting arguments with
  spaces, capturing an installer error line, redacting a synthetic password,
  and reporting a missing log.
- Acceptance uninstall/autosync PowerShell regression: **16 expected results**
  (4 PASS, 12 REJECTED).
- Identity regression: **5 expected outcomes** (valid account PASS; wrong SID,
  unloaded hive, wrong ProfileList, and wrong HKCU mapping rejected).
- PowerShell parser: **0 errors** in source and extracted ISO scripts.
- `git diff --check`: passed; Git emitted only existing line-ending notices.

## Remaining acceptance environment requirements

I02, I03, I08 and I10 still require a verified clean product baseline; the
existing I01 installation is not clean. I05, I06, I09 and I11 require the
current verified installation and a normally exited app. I13 is destructive
and remains gated by explicit `-ApproveUninstall`. Run12 has not been mounted;
all further Windows acceptance remains **BLOCKED — MANUAL VERIFICATION
REQUIRED** until an operator runs the suite in the interactive standard-user
session. No installer, VM, snapshot, profile or registry state was changed.
