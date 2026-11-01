# Qt 1.1.0 isolated Windows installation acceptance plan

Status: **Prepared, not executed**
Target: unsigned development installer `qt-dev-20261101-010350-build7guard`
Required environment: disposable Windows 11 x64 VM (then Windows 10 x64 compatibility VM), standard non-admin test account, VM snapshots, synthetic profiles and game trees only.

## Safety setup and evidence

1. Use a VM that has no shared folders, clipboard, credentials, game account, Discord login or production connectivity. Disable outbound network except a separately authorized staging test phase. Do not use the ordinary Windows profile.
2. Snapshot the clean VM. Use a disposable local Windows test account. Confirm `whoami`, session, OS build and that the account is not elevated. Keep a copy of the snapshot outside the guest.
3. Record the installer, embedded Qt EXE, candidate provenance, installer provenance and payload-manifest SHA-256 values. Verify Authenticode reports NotSigned; this is a test artifact, not user-distributable software.
4. Create synthetic fixtures only: an empty profile; a Qt profile with synthetic preference values and test DPAPI blobs; an owned Tk profile with generated owner marker and matching SHA256SUMS; a modified Tk executable with stale hash; foreign registry values; and disposable game-like trees with sentinel addon files and SavedVariables. Do not copy real user profiles or WoW files.
5. Before and after each scenario, export the test account's Run key and hash every fixture file. Do not inspect or modify the host's real Run key.
6. Capture setup/uninstall logs only after sanitizing usernames, paths and all secret-shaped values. The product must never be given real credentials.

## Acceptance cases

| ID | Scenario and procedure | Required result |
|---|---|---|
| I01 | Fresh install in clean standard account; keep default tasks; inspect install path, shortcuts, uninstall record, Run value, and profile before/after opening onboarding. | No elevation; exact per-user Qt directory; version 1.1.0; one Qt startup value ON by default; shortcuts/uninstall record correct; no profile created just by onboarding; no game files touched. |
| I02 | Repeat fresh install with startup task explicitly deselected. | No Qt Run value; UI reflects OFF; no duplicate value. |
| I03 | Fresh install with a foreign command already in `WoWForeverLevelTracker` Run value. | Installer and app preserve the exact foreign value. The installer does not offer an unusable autostart task; after setup the Qt checkbox shows OFF; toggling cannot alter the foreign entry, and status remains OFF. |
| I04 | Install verified Qt; set startup OFF in app; restart app and sign out/in (VM snapshot only). | OFF survives restart; no Qt startup process. |
| I05 | Install verified Qt; set startup ON in app; restart/sign in. | Exactly one Qt instance starts in background; tray is available; no Tk process also starts. Repeated starts remain single-instance. |
| I06 | Upgrade installed Qt with startup ON, then with startup OFF. | Each existing choice remains unchanged through repair/upgrade. The installer does not silently enable or disable the Run value. |
| I07 | Install Tk/0.2.0 from a separately verified artifact in the same synthetic account, with exact owner marker and matching EXE hash. Test old startup ON and OFF, then install Qt. | ON migrates to the one Qt command; OFF remains OFF. Tk binaries/profile remain byte-identical. On Qt uninstall, a still-valid old Tk installation regains startup only if Qt was still the current startup owner; explicit Qt OFF remains OFF. |
| I08 | Repeat I07 with Build 7/unmarked installation, foreign command, missing owner marker, modified Tk EXE, missing/mismatched SHA256SUMS, and symlink/junction redirection. | Qt refuses to replace the startup entry or trust the target; foreign values/files remain byte-identical. The installer hides/disables its autostart task while the Build 7 Run value exists, preventing dual autostart. Report unsupported Build 7 migration; no fallback. |
| I09 | Seed a Qt profile with synthetic SavedVariables path, receiver choice, auto-sync OFF, startup OFF and synthetic DPAPI data; upgrade. | Profile and secret fixture hashes unchanged; settings read back; auto-sync/autostart OFF remain OFF. No token is silently imported from the Tk profile. |
| I10 | Seed a legacy Tk profile with synthetic non-secret settings and credentials. Install Qt and open Settings. | Only non-secret preferences may be read as fallback; Tk profile is byte-identical; credentials are not imported; user is told to sign in again. |
| I11 | Install addon into a disposable, validated WoW-like tree with an explicit user action. Include an unrelated addon and SavedVariables sentinel. Repeat with a modified owned addon and a reparse-point destination. | Only the allowlisted GuildLevelTracker files are installed/updated; unrelated files and SavedVariables hashes are unchanged. Modified/redirected targets are refused. |
| I12 | Cancel, close, or force a controlled error in the uninstall-options dialog. | Uninstaller aborts before any optional cleanup or product uninstall. Profile, addon and startup state remain unchanged. |
| I13 | Uninstall with no cleanup options, then with each explicit cleanup option separately, then both together. Inject a synthetic failure after the first authorized cleanup. | Default preserves profile/addon/game/SavedVariables. Explicit cleanup removes only verified owned data. Unknown/modified/reparse targets are refused. Partial cleanup error is reported; no false rollback/atomicity claim. Qt Run is removed only if it is still the exact Qt command; verified Tk Run restoration follows I07. |
| I14 | Roll back from Qt to Tk after I07; repeat with Qt Run edited to a foreign value and with Tk EXE altered after Qt install. | Only verified old Tk startup is restored; foreign Run value stays untouched; modified Tk does not receive startup. Qt uninstall never deletes a Tk or foreign command. |
| I15 | Repeat normal, onboarding, settings and tray use at 100%, 125%, 150% DPI with 1024x768, 1366x768 and 1920x1080 windows. | Three/two/one column transitions are correct; no clipped controls/text; icon/title/taskbar/Alt+Tab/tray icons match; accessibility and keyboard navigation work. |
| I16 | Run all cases on Windows 10 x64 using the same disposable setup after Windows 11 passes. | Same per-user, autostart, profile, addon and uninstall results. Any unsupported behavior blocks Windows 10 support claim. |

## Required test records

For each ID, record build hashes, VM snapshot ID, account privilege check, pre/post registry and fixture hashes, exact user action, exit status, sanitized log path and PASS/FAIL/BLOCKED. A successful compile or source test does not count as install acceptance. Restore the VM snapshot after destructive scenarios; do not try to repair test state by deleting broad directories or registry branches.

## Follow-on OAuth and actual game gates

Do not add real OAuth to these offline installer cases. After isolation is proven and separately authorized, use staging-only credentials and a synthetic Discord test account for OAuth, membership, registration, sync and revoke. Actual WoW Forever Lua/API compatibility needs a separate real client test using synthetic characters and non-production data. Never use production credentials or modify GuildOS.

## Current blockers

- No disposable Windows VM/access path has been verified; all I01?I16 are pending.
- The installed compiler produced the installer, but neither unsigned artifact is suitable for ordinary-user distribution.
- Build 7's exact layout/ownership marker is not established. I08 must pass without weakening refusal behavior before claiming autostart migration support for it.
- Real staging OAuth and actual WoW Forever runtime compatibility are separate manual acceptance points.
