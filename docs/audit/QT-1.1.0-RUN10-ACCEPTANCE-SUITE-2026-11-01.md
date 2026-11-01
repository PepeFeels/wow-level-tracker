# Qt 1.1.0 Run10 acceptance suite — 2026-11-01

Status: **PACKAGED AND LOCALLY VERIFIED; NOT RUN IN THE VM**. The ISO was not
mounted and no Windows installation, registry, profile, process, or addon tree
was changed during this preparation.

## Artifacts and integrity

| Item | SHA-256 |
|---|---|
| ISO: `build/qt-vm-acceptance-20261101-release-suite-run10/PepeLevelTrackerQt-1.1.0-VM-ACCEPTANCE.iso` | `e599e76a7f058c03cb8f0b6da97c992a3c6a5987a8b5340bc71f87cec316540d` |
| Current installer | `0b07944b53b6132f4d7e82525ed71e8255fd0847e4caff0c5f9b97f73928abe6` |
| Current Qt EXE | `49b86e28b993b8a2f609a4e4973d159278abfb13b20d5e0e0ac3df946061bc41` |
| Prior Build 7 installer used as I09 baseline | `0810dd631f750a8e1bc61d33d2e0270288a33bf09d5a31f482d64a11b795e90d` |
| Prior Build 7 Qt EXE | `73b0f613a52614dc9fccc5286cd3d78653c3eec35d4bd0b2f76b669fbb7d48a4` |

The ISO has nine files including `SHA256SUMS.txt`. The manifest was checked
against every extracted file; all PowerShell scripts parse with zero syntax
errors. The installer and prior baseline hashes and both embedded EXE hashes
match the acceptance configuration. The only packaged addon payload hashes are:

- `GuildLevelTracker.toc`: `8ea5a849cd8175c224e89f973a2f99994a57c596892ff704afd5365f3c81f41b`
- `Tracker.lua`: `c6fa26f3c1c339b4f0adbf23b4794acebc8fa7249dcb618c22192bf8a043b3b6`

No profile, token, credential, DPAPI, SQLite, or database file was included.
The older run8 and run9 ISO directories and all earlier candidates remain intact.

## Orchestrator safeguards

Run `suite.ps1` as the interactive `WLTInstallerTest` standard user. It verifies
the local account SID, loaded user hive, canonical HKCU, ProfileList mapping,
interactive session, non-admin token and Administrators membership, offline
network adapters, ISO manifest, both installer hashes, and current package
configuration before it creates evidence. It repeats `AccountCheck` before
every requested scenario. Failures stop later scenarios; precondition or
approval gaps are recorded as BLOCKED. Results and child stdout/stderr are
written beneath `%LOCALAPPDATA%\WLT-AcceptanceEvidence\Suite-*`.

Mutating scenarios require explicit switches for test mutations, installer
changes, registry changes, process termination, replacing the installed build
with the older baseline, addon installation, and uninstall. The I05/I10
process cleanup selects only the exact Qt EXE under the current test account;
it never terminates Tk or other processes. I06 restores its original exact Qt
Run value after checking ON and OFF behavior. I09 always attempts to restore
the current candidate after a baseline failure. I13 is last and requires the
separate `-ApproveUninstall` switch.

The clean-start cases I02, I03, I08 and I10 stop as BLOCKED when the existing
I01 install/profile is present. They do not clear the profile or uninstall to
manufacture a clean state. They need a separate clean standard-user baseline.
I05, I06, I09 and I11 can use the current I01 installation after the Qt app is
closed normally. I13 is excluded from the initial command unless uninstall is
explicitly approved.

### I09 scope

No prior Qt version installer exists in the verified local artifacts. Run10
uses the verified earlier Build 7 installer (same product identity and
DisplayVersion 1.1.0) to test package replacement/update into the corrected
1.1.0 candidate. It verifies old/new EXE hashes, exact startup choice and
byte-hash preservation of the existing owned synthetic Qt profile. This is
real in-place package update coverage, but **not a semantic version increase**;
a future-version-to-future-version upgrade still needs a genuine lower-version
Qt artifact.

### I11 scope

I11 creates a unique WoW-like tree only beneath the current test user's
`Documents`, writes a minimal synthetic `Wow.exe`, unrelated-addon sentinel,
and SavedVariables sentinel, then opens the installed Qt UI. The operator must
click **Settings → Setup → Install addon**, verify the displayed synthetic
target and accept the app's confirmation. The script then verifies the exact
two packaged addon hashes, the product owner marker, no extra target files, and
unchanged foreign addon/SavedVariables hashes. It tells the operator to exit
through the tray menu; it never force-stops the GUI. It restores the original
preferences bytes after normal exit.

## Verification

- PowerShell parser on the four source scripts: **0 errors**.
- Extracted Run10 ISO PowerShell parser: **0 errors across all packaged scripts**.
- Focused Python regression suites: **66 passed, 0 failed** across Qt installer,
  source-package safety, installer safety, addon manager and Qt client tests.
- Acceptance check regression script: 16 expected results.
- Identity regression script: correct user/SID/hive/profile PASS; wrong SID,
  unloaded hive, wrong ProfileList and wrong HKCU mapping rejected.
- Run7 I01 and Run7 AccountCheck remain **operator-reported PASS**; they were not
  rerun by this packaging task.

No VM acceptance case is claimed as newly passed. In particular, Run10 I05,
I06, I09 and I11 await execution in WLTInstallerTest; I02/I03/I08/I10 await a
clean baseline; and I13 awaits separate uninstall approval.
