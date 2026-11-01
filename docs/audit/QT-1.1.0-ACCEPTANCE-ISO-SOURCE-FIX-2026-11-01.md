# Qt 1.1.0 acceptance ISO source correction — 2026-11-01

Status: **PASS — new ISO built and verified; not mounted in the VM**.

## Root cause

`tools/build_qt_vm_acceptance_iso.ps1` selected the older installer from
`qt-dev-20261101-010350-build7guard` and pinned its SHA-256. The previous ISO
was internally consistent but contained that old installer, even though the
new `autostartfix2` installer existed separately. VirtualBox mounted the ISO
it was given correctly; Windows therefore read the old installer from that
ISO.

## Correction

The ISO builder now requires both `-InstallerPath` and
`-ExpectedInstallerSha256`. It hashes the specified source before creating the
staging directory and stops on mismatch. The ISO is extracted to a separate
verification directory after creation; the exact file allowlist and hashes
are checked, every non-manifest file must match a SHA256SUMS entry, and
user-data-shaped names are rejected. A regression test ensures there is no
hard-coded fallback to the old build directory.

## New ISO evidence

Output directory:
`build/qt-vm-acceptance-20261101-autostartfix2-run2/`

ISO:
`build/qt-vm-acceptance-20261101-autostartfix2-run2/PepeLevelTrackerQt-1.1.0-VM-ACCEPTANCE.iso`

ISO SHA-256:
`2bee5e64b88d1e70635ae41d188fabaa964ecae76e6e6e1b3417ffa1c649b3d2`.

Installer source:
`dist/qt-installers/qt-dev-20261101-124500-autostartfix2/PepeLevelTrackerQt-1.1.0-Setup.exe`

Installer SHA-256, also verified after ISO extraction and in
`SHA256SUMS.txt`:
`0b07944b53b6132f4d7e82525ed71e8255fd0847e4caff0c5f9b97f73928abe6`.

The ISO contains exactly `acceptance.ps1`, `bootstrap.ps1`, `SHA256SUMS.txt`
and `PepeLevelTrackerQt-1.1.0-Setup.exe`. The two script hashes are
`67e029f0d467e7722a53ec923f712050011ac2e6373c7af828dee40f6a79b86c` and
`b0c5763147aca19bf9476ffd93811ca854159a360cecc1c9222b50cfa8ecda38`.
Manifest verification passed for every file. No profile, token, credential or
other user-data-shaped file was included. Earlier ISO files were not changed.

## Tests

`tests.test_qt_windows_installer`: 8 passed, 0 failures. This includes the
regression test for explicit installer source and hash. The ISO builder also
verified the extracted ISO allowlist, installer digest and complete manifest.

The new ISO has not been attached to VirtualBox and I01 has not been rerun.
No VM configuration, snapshot, profile, installer or network state was
changed.
