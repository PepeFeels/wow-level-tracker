# Qt 1.1.0 Run11 acceptance suite — 2026-11-01

Status: **READY FOR OPERATOR-RUN TESTS; NOT MOUNTED OR EXECUTED IN THE VM**.
Run11 supersedes the earlier Run10 package after tightening uninstall-record
checks and removing the scenario launcher that could bypass the orchestrator.
The previous ISO and its evidence remain preserved.

## Verified package

- ISO: `build/qt-vm-acceptance-20261101-release-suite-run11/PepeLevelTrackerQt-1.1.0-VM-ACCEPTANCE.iso`
- ISO SHA-256: `3e256def8f5910e3822c00464c00b3d421a1d656e82cdd0f321f37d2a9710f9c`
- Current installer: `0b07944b53b6132f4d7e82525ed71e8255fd0847e4caff0c5f9b97f73928abe6`
- Current Qt EXE: `49b86e28b993b8a2f609a4e4973d159278abfb13b20d5e0e0ac3df946061bc41`
- Previous Build 7 baseline installer: `0810dd631f750a8e1bc61d33d2e0270288a33bf09d5a31f482d64a11b795e90d`
- Previous Build 7 Qt EXE: `73b0f613a52614dc9fccc5286cd3d78653c3eec35d4bd0b2f76b669fbb7d48a4`
- `suite.ps1` SHA-256 for in-guest media identification: `ed6ff3db913ea8aca8eb6f94f4ce96d19f94c29536df7f3462ebcdebd8832dd4`

The ISO was independently rehashed after extraction. All eight payload files
match `SHA256SUMS.txt`; all five extracted PowerShell files parse with zero
errors. The ISO contains no profiles, credentials, tokens, DPAPI files,
SQLite files or databases. It contains only the current and baseline installers,
hash configuration, orchestrator, I11 helper and acceptance checks.

## Safeguards and scenario order

The single entry point is `suite.ps1`. Before writing evidence, it requires the
interactive `WLTInstallerTest` account, matching local SID, loaded hive,
canonical HKCU, correct ProfileList path, standard/non-elevated token, no
Administrators group membership, and no enabled network adapter. It verifies
both installer hashes and every ISO manifest entry. It repeats AccountCheck
before each scenario and stores a JSON summary plus per-scenario stdout/stderr
under `%LOCALAPPDATA%\WLT-AcceptanceEvidence\Suite-*`.

Unexpected FAIL stops later scenarios. Missing approval or unsuitable baseline
is recorded as BLOCKED without cleanup. Clean-start cases check product files,
profiles, uninstall records, Run values, and legacy process state before any
mutation. They will block against the existing I01 profile. No snapshots,
other accounts, WLTTest, or other installations are touched.

Approval switches are separate: test-profile mutations, installer changes,
registry changes, process termination, baseline replacement, addon installation,
and uninstall. I13 requires `-ApproveUninstall`; this switch is deliberately
omitted from the initial command. Qt process cleanup targets only this exact
per-user Qt EXE. I06 restores its original Run choice. I09 restores the current
candidate after the Build 7 baseline attempt, including its failure path.

I09 exercises an actual in-place package update from the verified prior Build 7
Qt installer to the corrected candidate, checking exact uninstall metadata,
old/new EXE hashes, startup choice, and the entire owned Qt profile hash. Both
packages report DisplayVersion 1.1.0, so this is package replacement testing,
not a semantic version increase.

I11 creates a uniquely named synthetic game tree in the test user's Documents,
points the existing Qt preferences there temporarily, and opens the actual
client UI. One GUI confirmation is still required: select **Settings → Setup →
Install addon**, confirm the displayed synthetic destination, then exit through
the tray menu. The test checks the exact two addon hashes, owner marker, no
unexpected addon files, unchanged unrelated-addon and SavedVariables sentinels,
and restores the original preferences bytes after normal app exit. It never
terminates the app.

## Local verification

- Focused Python tests: **66 passed, 0 failed** for the Qt client, installer,
  addon manager, installer safety and source-package suites.
- Final acceptance-related Python regression tests after Run11 source changes:
  **18 passed, 0 failed**.
- PowerShell acceptance checks: 16 expected outcomes.
- PowerShell identity checks: valid identity PASS; wrong SID, unloaded hive,
  wrong ProfileList and wrong HKCU mapping REJECTED.
- Current source scripts and extracted ISO scripts: **0 syntax errors**.
- Run7 I01 and AccountCheck are still operator-reported PASS; no Run11 guest
  test was performed.

## Expected run results before any command

Given the current operator-reported I01 state:

- I02, I03, I08 and I10 will be BLOCKED because they require a clean baseline.
- I05, I06, I09 and I11 can run after the Qt app is exited normally.
- I13 will be BLOCKED until `-ApproveUninstall` is explicitly added.

The first command is recorded in the completion message. Do not add the
uninstall approval switch unless you explicitly authorize I13.
