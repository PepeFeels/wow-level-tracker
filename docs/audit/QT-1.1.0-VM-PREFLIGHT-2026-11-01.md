# Qt 1.1.0 Windows 11 VM preflight — 2026-11-01

Status: **BLOCKED — MANUAL VERIFICATION REQUIRED**. No installation or guest change was made.

## Verified local artifacts

| Artifact | SHA-256 | Result |
|---|---|---|
| `dist/qt-installers/qt-dev-20261101-010350-build7guard/PepeLevelTrackerQt-1.1.0-Setup.exe` | `0810dd631f750a8e1bc61d33d2e0270288a33bf09d5a31f482d64a11b795e90d` | Present; hash matches |
| `build/qt-candidates/qt-dev-20261101-010350-build7guard/dist/PepeLevelTrackerQt.exe` | `73b0f613a52614dc9fccc5286cd3d78653c3eec35d4bd0b2f76b669fbb7d48a4` | Present; hash matches |

Both files report `NotSigned`. Installer provenance, candidate provenance, installer script and payload manifest hashes match the recorded values. All five product files in the payload SHA256SUMS list match. This is artifact integrity evidence, not installation acceptance.

## VM and isolation

Read-only `VBoxManage` inspection found `WLT-Windows11-Test`, UUID `ba827b39-7381-4e46-b23b-264064eb09b6`, configured as Windows 11 x64, currently `poweroff`. The current snapshot is `WLT-v0.2.0-Before-Install-Test`, UUID `b508dc3c-4413-4ae3-b4a5-ee14849a1679`. Two earlier snapshots also exist. Snapshot restore capability and an independent snapshot backup have **not** been tested.

The VM currently has a connected NAT adapter with a localhost SSH port forward, bidirectional clipboard, clipboard file transfers and host-to-guest drag and drop. These settings violate the isolation required by the [installation acceptance plan](QT-1.1.0-INSTALLATION-ACCEPTANCE-PLAN.md). No VM configuration was changed. No shared folder was listed by `showvminfo`; this alone does not prove the guest has no other transfer path.

Because the guest is off, its effective identity, standard test account, elevation, actual OS build, installed programs, user profiles, tokens and production data remain unverified. A snapshot description claims the clean base had no real WoW installation; this is historical text, not a guest inventory. The active snapshot is a v0.2.0 pre-install test state and may contain older build artifacts. The host's `WLTInstallerTest` account is not a substitute for a verified guest account.

## Transfer and execution gate

Transfer only the verified installer and `tools/qt_vm_readonly_preflight.ps1` using a separately approved offline path after VM isolation is corrected. Rehash the installer in the guest; the script does this and reports guest OS, account, admin token, session, profile paths and adapter state without reading credentials or registry values. Review guest profiles, installed software, secret-bearing locations and snapshot backup manually before proceeding. Never transfer real profiles, credentials, game data or GuildOS material. No network transfer, shared folder or clipboard transfer is authorized by this preflight.

Before I01, record the VM snapshot ID and a separately held backup, prove outbound network and host integration are disabled, confirm a disposable non-admin local guest account, and confirm the guest contains only synthetic data. Any ambiguity keeps installation blocked.

## Acceptance matrix

All scenarios are pending. Use synthetic data, hash fixtures before and after, record the guest Run key only, sanitize logs, and restore a verified snapshot between destructive scenarios. The exact procedures and expected results are in the acceptance plan.

| Group | IDs | Planned checks | Automatable evidence | Current status |
|---|---|---|---|---|
| Fresh install | I01–I03 | Default ON, selected OFF, foreign Run value preservation; per-user path and shortcuts | Installer exit code, file hashes, uninstall record, guest Run value | BLOCKED |
| Autostart | I04–I05 | OFF/ON persistence and sign-in behavior; one Qt instance | Guest Run diff, process count, startup observation | BLOCKED |
| Upgrade and repair | I06, I09–I10 | Preserve ON/OFF, Qt profile and synthetic DPAPI; only non-secret Tk fallback | Fixture hashes, settings readback, Run diff | BLOCKED |
| Legacy transition | I07–I08 | Verified Tk migration; Build 7, foreign, modified and redirected targets refused | Ownership/hash checks, Run diff, sentinel hashes | BLOCKED |
| Addon safety | I11 | Explicit install only to owned disposable GuildLevelTracker tree | Allowlist and sentinel hashes; reparse refusal | BLOCKED |
| Cancel and uninstall | I12–I13 | Cancel/failure preservation; each cleanup choice; partial failure | Exit code, pre/post hashes, guest Run diff, sanitized logs | BLOCKED |
| Rollback | I14 | Restore only verified Tk startup; preserve foreign value | Tk EXE hash and owner marker, Run diff | BLOCKED |
| Visual | I15 | DPI, window size, tray and keyboard | Screenshots/geometry can be collected; visual review needed | BLOCKED |
| Compatibility | I16 | Repeat on Windows 10 x64 | Same scripts and fixture comparisons | BLOCKED; no Windows 10 VM verified |

The read-only preflight and hash checks are automatable now; installer behavior, sign-in, DPAPI continuity, UI and snapshot recovery require the isolated guest. Do not mark any I01–I16 case passed until executed.
