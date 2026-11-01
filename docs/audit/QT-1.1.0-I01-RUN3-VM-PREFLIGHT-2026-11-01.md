# I01 run3 — VirtualBox preflight

Date: 2026-11-01
VM: `WLT-Windows11-Test` (`ba827b39-7381-4e46-b23b-264064eb09b6`)
Result: **BLOCKED — stopped before mounting run3 or running the installer**

## Verified artifacts

The requested run3 ISO exists and its host SHA-256 matches:

`build/qt-vm-acceptance-20261101-autostartfix2-run3-acceptanceconfig/PepeLevelTrackerQt-1.1.0-VM-ACCEPTANCE.iso`
SHA-256: `28f4b49ffb173cafd353b651da95091003a99f2ca3ef55e2d33b23528b0d14f2`

The ISO's extracted `acceptance-config.json` names installer SHA-256 `0b07944b53b6132f4d7e82525ed71e8255fd0847e4caff0c5f9b97f73928abe6` and Qt EXE SHA-256 `49b86e28b993b8a2f609a4e4973d159278abfb13b20d5e0e0ac3df946061bc41`. These were not checked inside Windows because the guest was not started.

## VM and snapshot evidence

- Initial `VBoxManage showvminfo` reported `VMState="poweroff"` and current snapshot `WLT-v1.1.0-Interactive-Standard-Baseline-20261101`, UUID `8ef10b15-4a67-443c-8eec-3249f4826192`.
- Snapshot listing identifies this as the interactive standard-user baseline created before Qt installation scenarios. Existing snapshots were not deleted.
- Current attached DVD was still the old run1 ISO: `build/qt-vm-acceptance-20261101-autostartfix2-run1/PepeLevelTrackerQt-1.1.0-VM-ACCEPTANCE.iso`.
- Network adapters 1–8 were `none`; drag-and-drop was `disabled`; clipboard file transfer was `off`; USB passthrough was `off`; VRDE was `off`. No shared-folder entries appeared in the machine-readable configuration.
- **Clipboard text sharing was `bidirectional`**, so isolation did not pass.
- The interactive user, loaded profile, account privileges, product files, product registry values, and cleanliness of `WLTInstallerTest` were not verified in the guest. Snapshot metadata alone was not treated as proof of cleanliness.

## Why execution stopped

The requested restore command was:

`VBoxManage snapshot "WLT-Windows11-Test" restore "8ef10b15-4a67-443c-8eec-3249f4826192"`

It failed while writing `<VM-owner-profile>\VirtualBox VMs\WLT-Windows11-Test\WLT-Windows11-Test.vbox-tmp` with `VERR_ACCESS_DENIED (Access denied.)` / `E_FAIL (0x80004005)`. The observed sandbox ACL grants only `ReadAndExecute, Synchronize`; the VM owner and Administrators have `FullControl`.

An elevated retry returned `VBOX_E_INVALID_VM_STATE (0x80bb0002)`, stating the machine was running. A subsequent read-only check reported the VM powered off, with the same current snapshot and run1 ISO still attached. No successful restore, remount, or VM configuration change was verified. No user data or snapshots were deleted.

Since the restore could not be verified and clipboard isolation was not satisfied, no guest start or I01 installation was attempted. No installer hash, installed EXE hash, autostart, autosync, HKCU, or process result is claimed.

## Required manual intervention

From the Windows account that owns the VirtualBox VM files, grant the VirtualBox operation write access to the VM's `.vbox` settings and run the restore for the exact snapshot UUID above. Then set that VM's shared clipboard to **Disabled** and attach the run3 ISO, without changing network, shared-folder, drag-and-drop, USB, or VRDE isolation. Start Windows and sign in interactively as `WLTInstallerTest`; verify the account/profile and clean product state there before running the run3 launcher. Do not use run1/run2 media.

No commit, push, merge, release, other VM, GuildOS, Linux host, staging, or production resource was touched.
