# Pepe's Level Tracker 1.1.0 — final private beta preparation

Date: 2026-11-01
Branch: `feature/v1.1.0`
Status: **LOCAL PRIVATE-BETA REVIEW PACKAGE PREPARED; NOT PUBLISHED**

## Distribution decision

The owner has specified a limited group of known recipients using Tailscale.
The existing private Tailscale receiver address in the client is intentional
and accepted for this distribution. It is not classified as a secret or a
release blocker. The existing endpoint/configuration was not changed. The
package must not be repurposed for public distribution or exposed to the public
internet. Authentication and receiver authorization remain required.

## Candidate artifacts

Local review directory:
`dist/release-candidates/PepeLevelTracker-v1.1.0-private-beta-review1/`

- Installer: `PepeLevelTrackerQt-1.1.0-Setup.exe`
- Installer SHA-256: `9aa55924bbb30ecf1ce49c1d9df046b30e6663c2c8577401f034a91231f1cc94`
- Qt executable SHA-256: `49b86e28b993b8a2f609a4e4973d159278abfb13b20d5e0e0ac3df946061bc41`
- Addon archive: `GuildLevelTracker-addon-0.1.0-beta.zip`
- Addon archive SHA-256: `fb27a0b2db3340ebf015814b9a28b4b71a43d1fb0446d307f6b34b40290cee2e`
- Per-file manifest: `SHA256SUMS.txt` (11 entries; all verified)
- Candidate metadata: `candidate-manifest.json`

The installer and Qt EXE are unsigned. SHA-256 values were recomputed from the
files staged in the bundle. The addon ZIP contains exactly
`GuildLevelTracker/GuildLevelTracker.toc` and `GuildLevelTracker/Tracker.lua`.
The archive is explicitly labeled beta; its current TOC says `Interface:
16001`, which has not been verified against the target game. Do not claim live
WoW Forever compatibility until that is resolved and tested.

## Package contents and security review

The review bundle contains the installer, the two-file addon archive, README,
installation/user/troubleshooting guides, release-note draft, known
limitations, candidate manifest and checksum list. It excludes VM ISO files,
test harnesses, profiles, SavedVariables, DPAPI/Credential Manager material,
build environments and backup files.

Focused checks:

- Installer SHA-256 matches the preserved Run15 installer candidate and its
  recorded Qt EXE payload hash.
- Installer and addon archive binary scans found zero Windows user-path
  matches, credential-assignment patterns or bearer-token patterns.
- Text documentation scan found no local user paths or secret-pattern matches.
- Addon ZIP allowlist and every SHA256SUMS entry verified successfully.
- No credential, API key or authentication token is intended to be packaged.
- No project source, installer or runtime configuration was changed to alter
  the existing Tailscale endpoint.
- Source review confirms the client sends its stored access token as a Bearer
  authorization header and handles membership/ownership denials. The checked-in
  receiver code contains active guild-membership and character-owner checks.
  This is source evidence only; no live receiver request or production access
  was made, so runtime authorization remains untested in this review.

These pattern scans are focused checks, not a formal proof that arbitrary
secrets cannot exist. The installer is not Authenticode signed; a separately
communicated hash confirms integrity only, not publisher identity.

## Windows acceptance evidence

The operator reports the following results:

- I01: PASS on an earlier installer candidate; **not rerun on the exact Run15
  installer**.
- AccountCheck: PASS.
- I05: PASS.
- I06: PASS on Run15.
- I09: PASS on Run15.
- I11: PASS (synthetic addon installation).
- I13: PASS on Run15; program files were removed and the Qt profile preserved.

These are operator-reported results, not independently repeated in this
preparation. No VM was accessed or changed in this turn. No additional VM tests
are planned by this task.

Not verified: I02, I03, I08, I10, I12, I14, I15 and I16; fresh I01 using the
exact Run15 installer; actual WoW Forever addon loading, API compatibility,
serialization and level-up capture; and Windows 10 compatibility. The complete
repository suite is not passing as a whole: the historical broad run recorded
460 tests, 13 skips and 190 errors, and was not rerun after subsequent changes.
Do not represent it as green.

## Repository review and exclusions

The working tree already contains two commits ahead of `origin/feature/v1.1.0`
and numerous pre-existing modified and untracked development files. No commit,
push, merge, tag or publication was made. The release bundle deliberately
excludes `.venv-qt-build`, backup copies, design references, VM tools/ISOs and
acceptance automation. Review source ownership with `git status --short` before
any later commit.

## Remaining gates before distribution

1. Decide whether to Authenticode-sign the installer and EXE; both currently
   report unsigned. For private beta, if proceeding unsigned, share hashes via
   a separate trusted channel and recipients must verify them.
2. Resolve the addon TOC `Interface` value and verify addon load/save behavior
   on the actual target game version before advertising it as compatible.
3. Run the missing high-value Windows scenarios in a disposable standard-user
   profile, especially clean I01 on this exact installer, I02/I03 startup
   behavior, I08/I10 legacy handling and I12/I14 rollback behavior.
4. Triage the historical broad-suite errors and run the relevant complete
   regression suite before claiming overall test readiness.
5. Review the local bundle and approve the recipient list/distribution channel.

## Final private-beta packaging review follow-up

- The installer is per-user (`PrivilegesRequired=lowest`), runs the onboarding
  UI after install, and offers autostart. A clean install normally selects
  autostart; the installer intentionally preserves an unrecognized existing
  Run entry instead of replacing it. New profiles default autosync ON, but
  sending still requires Tailscale, Discord sign-in, explicit character
  registration and a stable file change.
- Installer source owns only the application payload and the two addon files.
  Addon installation is an explicit in-app action. The Windows app parses the
  selected SavedVariables file without executing Lua or writing it. The addon
  uses the game's normal `GuildLevelTrackerDB` SavedVariables mechanism and
  preserves records/fields it can parse; it does not copy or delete the file.
- `Interface: 16001` is consistent with reports identifying WoW Forever beta
  client 1.60.1, but these are user-submitted reports on Blizzard-hosted forums,
  not a Blizzard compatibility guarantee. No game session was run.
- A Blizzard-hosted beta forum report describes SavedVariables not reloading
  after restart in client 1.60.1.69913. The addon's current behavior creates an
  empty database when the runtime global is nil, so use with an existing real
  profile remains a data-integrity risk until persistence is verified. The
  updated package instructs recipients to use only a disposable profile and
  synthetic character, back up first, and stop if records fail to persist.
- The customer bundle was tightened to exclude internal test-run details. Its
  manifest lists artifacts and package scope, and its checksum list was
  regenerated after documentation updates. Binary/artifact hashes are
  unchanged.

Evidence references: [Blizzard beta information](https://worldofwarcraft.blizzard.com/en-us/news/24304160/),
[beta interface and compatibility report](https://us.forums.blizzard.com/en/wow/t/wow-forever-beta-addon-feedback/2385926),
[beta SavedVariables persistence report](https://us.forums.blizzard.com/en/wow/t/savedvariables-never-load-in-the-beta-%E2%80%94-all-addon-settings-reset-on-login-69913/2354798).

No GitHub Release, upload, commit, push, merge, tag, server access or VM action
was performed. The bundle is a local review candidate, not an authorized
publication.
