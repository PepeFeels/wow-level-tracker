# Qt 1.1.0 Windows VM readiness — 2026-11-01

Status: **BLOCKED before first installation**. No application was installed or uninstalled, no account was created, no process was stopped, and no guest registry/profile/snapshot was changed.

## PASS

- Active branch is `feature/v1.1.0`.
- `WLT-Windows11-Test` is running with all eight VirtualBox network adapters set to `none`. Guest Additions reports zero guest network adapters.
- VirtualBox XML contains zero shared folders and zero USB filters. Drag and drop, clipboard file transfer, USB, VRDE and microphone input are disabled.
- The separate pre-isolation backup still exists at `D:\WLT-VM-Backups\WLT-Windows11-Test-pre-isolation-20261101`: 15 files, 73,813,275,248 bytes. Its retained manifest SHA-256 remains `bc55bb637231d5269f7d2f89f702b088e213611be27aec097103bcd050214210`.
- Qt installer SHA-256 remains `0810dd631f750a8e1bc61d33d2e0270288a33bf09d5a31f482d64a11b795e90d`; Qt EXE remains `73b0f613a52614dc9fccc5286cd3d78653c3eec35d4bd0b2f76b669fbb7d48a4`.
- A transfer ISO was built at `build/qt-vm-transfer-20261101/PepeLevelTrackerQt-1.1.0-VM-TRANSFER.iso`, SHA-256 `9bfe4e6c03d95013f930012b941febbeaa79519d1ecaa69a511fa8243ed12315`. Host extraction verified its exact three-file allowlist and byte hashes. It has not been attached to the VM.
- `tools/qt_vm_phase_a_readonly.ps1` is syntax-valid and limited to exact product paths, exact Run values and exact calculated Credential Manager targets. It emits no credential contents and makes no guest writes.
- `tools/prepare_qt_vm_standard_account.ps1` is syntax-valid and deliberately stops before account creation. Plan mode selected guest account name `WLTInstallerTest`, localized Users group SID `S-1-5-32-545`, and forbids Administrators SID `S-1-5-32-544`.

## WARN

- VirtualBox now reports `clipboard=bidirectional`. Clipboard file transfer remains off, but bidirectional text clipboard violates the acceptance isolation plan. It was previously disabled. This phase did not change it.
- The current authenticated guest is `DESKTOP-OLCCU1S\WLTTest`, which is a member of Administrators. It is useful only for preserving and auditing the existing v0.2.0 state; it is not the required standard acceptance identity.
- A host account named `WLTInstallerTest` exists, but it is irrelevant to guest acceptance. Guest account existence and membership remain unverified.
- The first VirtualBox keyboard injection changed hyphens to plus signs under the Swedish keyboard layout, so PowerShell rejected the command. A second encoded attempt was manually aborted and the PowerShell window closed. No Phase A evidence was produced. No further keyboard injection is authorized or planned.
- The two v0.2.0 processes still fit one PyInstaller onefile logical instance. Formal evidence must count a stable process tree, not raw EXE rows: one bootloader root plus one application child is one logical instance. More than one stable root or more than one application child is a duplicate. A transient rejected second launch must be observed until it exits before counting.

## BLOCKED

- Phase A guest evidence remains incomplete: installed v0.2.0 hash/manifest/owner, reparse chain, exact Run and Build 7 absence, module-backed process roles, preferences, exact Credential Manager target existence, and pre-test installation/profile/registry hashes have not been collected by the prepared script.
- `WLTInstallerTest` has not been created or verified inside the guest. Account creation requires a separately authorized elevated action and a password supplied without logging it.
- The transfer ISO cannot be attached while VM configuration changes are forbidden. Attaching it must be separately authorized after clipboard isolation is restored.
- Existing v0.2.0 processes have not been stopped. Before any Qt upgrade, the user must exit v0.2.0 normally and verify that both onefile processes leave together. Tk and Qt must never have live application children at the same time.

## Standard-account design

Use one local guest account named `WLTInstallerTest`. Create it as a member of the built-in Users group only and prove it is absent from Administrators. Its HKCU, `%LOCALAPPDATA%`, Credential Manager namespace and per-user program directory are separate from `WLTTest`, so a clean Qt installation cannot alter `WLTTest`'s v0.2.0 Run value or profile.

Use snapshots to derive two scenarios from the same standard-account base:

1. **Clean base:** account has an initialized Windows profile, no tracker installation, no tracker Run values and synthetic data only. Use for fresh install ON/OFF tests.
2. **Owned v0.2.0 base:** from the clean base, install the independently verified v0.2.0 artifact under `WLTInstallerTest`, seed only synthetic preferences/credentials/game fixtures, then snapshot with autostart ON. Derive OFF from a separate snapshot after an explicit product UI change. Never copy `WLTTest` profile or credentials.

The separately authorized account-creation phase should use an elevated local
PowerShell console and a password entered as `SecureString`, never a logged or
hard-coded password:

```powershell
$credential = Get-Credential -UserName 'WLTInstallerTest' -Message 'Disposable local VM test account'
New-LocalUser -Name 'WLTInstallerTest' -Password $credential.Password -Description 'Disposable WLT installer acceptance account'
$users = ([Security.Principal.SecurityIdentifier]'S-1-5-32-545').Translate([Security.Principal.NTAccount]).Value
Add-LocalGroupMember -Group $users -Member 'WLTInstallerTest'
$admins = ([Security.Principal.SecurityIdentifier]'S-1-5-32-544').Translate([Security.Principal.NTAccount]).Value
if (Get-LocalGroupMember -Group $admins -Member 'WLTInstallerTest' -ErrorAction SilentlyContinue) {
    throw 'WLTInstallerTest must not be an administrator'
}
```

These commands were documented only; they were not run.

## Test order

1. Restore clipboard mode to disabled and reverify all isolation fields. Do not enable network, shared folders or drag and drop.
2. Run `tools/qt_vm_phase_a_readonly.ps1` manually in the existing authenticated `WLTTest` session and export only its redacted JSON by an approved offline route. Do not use keyboard injection.
3. Create and interactively initialize `WLTInstallerTest` under separate approval; verify a filtered non-admin token, Users membership, no Administrators membership, clean profile and no real credentials/data.
4. Take a clean standard-account snapshot and retain its UUID. Attach the verified read-only transfer ISO under separate approval. Rehash the installer inside the guest before every scenario.
5. **Fresh ON:** install as standard user with default autostart. Verify one shared Run value, per-user Qt path, no elevation and no profile creation from onboarding alone. Count one onefile root plus one Qt application child as one logical instance.
6. Restore clean snapshot. **Fresh OFF:** deselect autostart and verify no shared Run value.
7. Restore clean snapshot, prepare the synthetic owned v0.2.0 base, and snapshot it. Exit v0.2.0 normally before each Qt install; verify both Tk onefile processes are gone.
8. **Upgrade ON:** verify exact owned v0.2.0 Run entry becomes the exact Qt Run entry; legacy installation/profile hashes stay unchanged. Start Qt only after Tk is absent.
9. Restore owned base and derive **Upgrade OFF** through the product UI; verify OFF remains OFF after Qt installation.
10. From separate Qt snapshots, run **repair** with startup ON and OFF and verify choices/profile hashes remain unchanged.
11. Test **rollback** only after Qt is fully exited. Uninstall Qt without cleanup and verify exact owned Tk startup restoration only when permitted by the recorded case.
12. Test **uninstall** default, each explicit cleanup choice, cancel and injected failure in separate restored snapshots. Verify allowlisted product data only and preserve every unrelated sentinel.

No scenario may contact staging or production. Network remains absent throughout these installer cases. GuildOS is outside every inventory, fixture and operation.
