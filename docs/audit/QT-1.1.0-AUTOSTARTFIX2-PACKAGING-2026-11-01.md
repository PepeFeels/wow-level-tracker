# Qt 1.1.0 autostartfix2 packaging verification — 2026-11-01

Status: **PACKAGING PASS; VM INSTALL ACCEPTANCE NOT RUN**

Branch: `feature/v1.1.0`.

## Verified input

The corrected Qt candidate is
`build/qt-candidates/qt-dev-20261101-123300-autostartfix2/dist/PepeLevelTrackerQt.exe`.
Its SHA-256 is
`49b86e28b993b8a2f609a4e4973d159278abfb13b20d5e0e0ac3df946061bc41`.
The candidate provenance records 168 source tests and five frozen tests, with
zero skips, failures or errors.

The previously observed fresh-install autostart defect was corrected in the Qt
Inno script by capturing verified Qt and legacy ownership in `InitializeSetup`,
before `[Files]` creates the destination. A clean install can therefore default
autostart ON while repair continues to preserve a prior OFF choice. Tk sources
and artifacts were not changed for this correction.

## New installer

Path:
`dist/qt-installers/qt-dev-20261101-124500-autostartfix2/PepeLevelTrackerQt-1.1.0-Setup.exe`

Installer SHA-256:
`0b07944b53b6132f4d7e82525ed71e8255fd0847e4caff0c5f9b97f73928abe6`.

Installer provenance records product version 1.1.0, the corrected candidate
SHA-256 above, and the approved Inno compiler SHA-256
`0a8757031b33777e4c9cbffee40f11a5062b36d25cbe144c1db73b6102b80ad7`.
The installer script hash is
`4f6b3fb7e37573bab157f0a489b5ffd98a3b7ad53dcc3d3c5cf4f40c0dd7d657`.
The embedded payload manifest hash is
`97b17c67089bab8dc506ee501a8383ab20a7872718dcd3f4880475475b33fdf1`.

The payload allowlist contains the Qt EXE, checksums, manifest, product
metadata, owner marker and exactly two `GuildLevelTracker` addon files. The
embedded Qt EXE hash matches the corrected candidate. No profile, token,
Credential Manager export, DPAPI file or user data is packaged. The copied Inno
script contains `QtOwnedAtSetupStart`, `LegacyOwnedAtSetupStart` and
`InitializeSetup`.

## New offline transfer ISO

Path:
`build/qt-vm-acceptance-20261101-autostartfix2-run1/PepeLevelTrackerQt-1.1.0-VM-ACCEPTANCE.iso`

ISO SHA-256:
`ed7030d308579b058d3a0a36043fc06fe883dea569940673675e21026b1b1b15`.

The ISO contains exactly `PepeLevelTrackerQt-1.1.0-Setup.exe`,
`acceptance.ps1`, `bootstrap.ps1` and `SHA256SUMS.txt`. Each extracted ISO file
matched its staged SHA-256. The installer entry in the manifest is
`0810dd631f750a8e1bc61d33d2e0270288a33bf09d5a31f482d64a11b795e90d`.
The scripts contain no credentials; the bootstrap prompts for a secure string.
The earlier candidate, installer and transfer ISOs were preserved.

## Automated checks

- Candidate provenance gate: 168 source tests and five frozen tests passed,
  zero skipped.
- Installer contract, Windows startup and GUI preferences: 38 tests passed.
- Installer creation: passed with the existing approved Inno compiler.
- Payload and ISO extraction/hash verification: passed.

## VM status and acceptance boundary

Read-only VBoxManage checks found VM `WLT-Windows11-Test` running at snapshot
`WLT-v1.1.0-Interactive-Standard-Baseline-20261101`, UUID
`8ef10b15-4a67-443c-8eec-3249f4826192`. All eight network slots are `none`;
clipboard, clipboard file transfer, drag-and-drop, USB and VRDE are off. No VM
configuration, snapshot or guest installation was changed in this packaging
step. The new ISO has **not** been attached and no installation was run.

I01 is therefore **BLOCKED — MANUAL VERIFICATION REQUIRED** until the new ISO
is mounted and the installer runs in an interactively loaded
`WLTInstallerTest` profile. The first post-install check must confirm
`HKCU\Software\Microsoft\Windows\CurrentVersion\Run` contains the exact Qt
`--background` command in that same profile. I02–I16 have not been rerun with
this candidate. Windows 10 I16 still requires a separate Windows 10 VM.
