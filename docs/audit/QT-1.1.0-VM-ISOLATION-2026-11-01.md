# Qt 1.1.0 VM isolation and guest access — 2026-11-01

Status: **BLOCKED — MANUAL VERIFICATION REQUIRED** before any Level Tracker installation.

## Backup before changes

The powered-off VM `WLT-Windows11-Test` (UUID `ba827b39-7381-4e46-b23b-264064eb09b6`) was copied to `D:\WLT-VM-Backups\WLT-Windows11-Test-pre-isolation-20261101` before configuration changes. The copy contains 15 files totaling 73,813,275,248 bytes, including the base VDI and all three snapshot VDI files. Every copied file matched the source by length and SHA-256. The per-file evidence is in `build/vm-preflight-20261101-backup-hashes.json` (SHA-256 `bc55bb637231d5269f7d2f89f702b088e213611be27aec097103bcd050214210`). This verifies copy integrity; restoration was not attempted, and no existing snapshot was changed, deleted or restored.

The pre-change snapshot chain was:

| Snapshot | UUID |
|---|---|
| Windows 11 - Clean Install | `f1a177dc-a75e-451a-a86a-cb5236e4339c` |
| WLT v0.2.0 - Build Environment | `184c158d-7e4e-456b-89c0-0afcb17fcc3c` |
| WLT-v0.2.0-Before-Install-Test (current) | `b508dc3c-4413-4ae3-b4a5-ee14849a1679` |

## Isolation performed on this VM only

After the backup verified, VirtualBox was set to `nic1=none`, cable disconnected, `clipboard=disabled`, `clipboard_file_transfers=off`, and `draganddrop=disabled`. `showvminfo` confirmed all eight network adapter slots are `none`, and the clipboard, file transfer and drag and drop settings are disabled. XML inspection found zero shared-folder elements and zero USB filters. VirtualBox reports USB and VRDE off; microphone input is off. The VirtualBox Guest Additions ISO remains attached as a virtual optical disk; it contains no host profile or project files. No host network setting or other VM was changed.

The isolated VM was started headless. A VirtualBox query in the same host execution context confirmed `VMState=running` and the disabled integration settings. A sandboxed VirtualBox query misleadingly returned the prior `poweroff` state; do not use that query context to infer runtime state. Console screenshots showed Windows 11 boot, then the sign-in screen for `WLTTest`. The VM is left running at sign-in.

## Guest verification stop

No known, verified guest credential or safe guest-control session is available. `WLTTest` is visible at sign-in, but its standard-user status, group membership, session, profiles, token locations, installed programs and presence of production data are **not verified**. Guest property text reporting Windows 11 and build `10.0.26300.9457` is not a substitute for a logged-in, current guest check. The prepared `tools/qt_vm_readonly_preflight.ps1` was not transferred or run. No Level Tracker installer was transferred, installed or uninstalled. No guest registry value was read or changed. No GuildOS path or data was accessed.

The guest-data gate cannot be completed safely without an authorized way to sign in to a disposable, non-admin local account and inspect it. Do not infer that the visible `WLTTest` account is disposable or clean from its name or from snapshot descriptions.

## Prepared transfer method

Once guest identity and data isolation are verified, create a single-purpose, read-only ISO containing only the SHA-256-verified Qt installer, the read-only preflight script and a checksum manifest. Verify the ISO content on the host, attach it only to this VM's virtual optical drive, and rehash the installer in the guest before execution. Keep network, clipboard, drag and drop and shared folders disabled. No ISO was created or attached in this phase; the existing Guest Additions ISO was left untouched. The first installation requires the owner's separate approval.
