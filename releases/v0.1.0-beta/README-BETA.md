> CURRENT STATUS: Both requested BETA packages remain blocked. See
> [development review 2](DEVELOPMENT-REVIEW-2.md) for current implementation,
> parsing changes, exact backend blockers and verification limits. Older artifact
> descriptions below are historical local test candidates, not release approval.

# WoW Forever Level Tracker BETA v0.1.0-beta

Status: local addon test package prepared; NOT approved for public distribution.
WoW Forever Interface/API compatibility is UNVERIFIED. No numeric Interface
value is available from repository evidence. No game client was accessed.

## Artifacts

- WoWForeverLevelTracker-Addon-v0.1.0-beta.zip: generated under dist/v0.1.0-beta,
  contains ONLY GuildLevelTracker/GuildLevelTracker.toc, Tracker.lua,
  and README-BETA.md. It is a LOCAL TEST artifact, not a verified working addon.
- WoWForeverLevelTracker-Windows-v0.1.0-beta.zip: RESERVED NAME, NOT PRODUCED.
  No placeholder or misleading user-ready Windows archive is created.

## Compatibility gate before in-game testing

Obtain the exact target WoW Forever build and Interface value from trusted
target-client evidence. Review supported API/event signatures for that build.
Record the evidence, update the manifest in a separate reviewed change, and
build a new candidate. Do not guess an Interface value or bypass compatibility
warnings. No repository evidence currently verifies UnitName, GetRealmName,
UnitClass, UnitLevel, CreateFrame or the chosen event callback signatures.
The Lua code guards unavailable APIs and event registration, but that does not
establish compatibility. No Lua runtime was available for execution here.

## Manual installation after the compatibility gate

1. Exit the selected game client. Keep a private backup of any existing
   GuildLevelTracker addon folder and its SavedVariables.
2. Extract the addon ZIP so the final path is
   <chosen game>/Interface/AddOns/GuildLevelTracker/GuildLevelTracker.toc.
3. Enable it on the character screen. Run /wlt help and /wlt status.
4. Verify name, realm, uppercase class token and level against the game.
5. After a clean logout/reload, privately inspect the account SavedVariables.
   Expected filename: WTF/Account/<account>/SavedVariables/GuildLevelTracker.lua.
   Actual filename, serializer and flush timing require game verification.
6. Log into a second character, then the first again; verify both records survive.
7. Gain a level; verify the event snapshot and post-logout persisted level.
8. Test missing data/unsupported API cases and watch for Lua errors.
   Never share real SavedVariables or unredacted local paths in bug reports.

## SavedVariables contract

GuildLevelTrackerDB = {
    ["characters"] = {
        ["Test-Realm-Druid"] = {
            ["name"] = "Druid", ["realm"] = "Test-Realm",
            ["class"] = "DRUID", ["level"] = 19,
        },
    },
}

The Windows candidate now reads bounded literal tables with name, realm, class
and integer level 1-60; invalid or ambiguous batches are rejected. Raw Unicode fixtures pass through the existing parser.
The addon stores no claim codes, tokens, Discord IDs or account IDs and makes
no network requests. The restricted literal reader is not a general Lua interpreter; actual game
serialization still needs validation. The addon rejects unsupported text characters rather than inventing
an adapter. Synthetic fixtures are not evidence of live game serialization.

Review 2 hardens Windows parsing. No browser authentication adapter was added. Characters can be parsed,
but absent credentials they are skipped. This addon does not enroll users.
The existing client uses legacy /claim; Phase 1 /enroll is a separate contract.

## Why the Windows ZIP is blocked

- No validated installer, supported Windows matrix, scheduler or clean-install test.
- The standalone build requires Python/PyInstaller/tzdata; build and dependency
  verification on Windows have not been performed for this BETA.
- DPAPI Windows-only tests cannot be validated by this Ubuntu test run.
- Discord browser authentication, recovery, membership enforcement and visibility
  consent are not integrated. The backend contract is not a release-ready service.
- No verified HTTPS endpoint or coordinated backend/client cutover exists.
Do not distribute source scripts as a supposedly user-ready Windows release.

## Versions and manual updates

Archive name, manifest Version, build script VERSION and changelog identify
0.1.0-beta. Publish any changed package under a new reviewed version; never replace
an already distributed file silently. Before updates, exit WoW and back up locally.
Replace only the addon folder; retain SavedVariables. The addon preserves other
character entries. There is no auto-updater, installer or credential provisioning.

## Local archive and SHA-256 procedure (not publication)

From the repository root with the existing environment:
    .venv/bin/python -B tools/build_addon_beta.py --test-archive

The builder uses an explicit three-file allowlist, deterministic ZIP metadata,
refuses overwrite, and writes dist/v0.1.0-beta/SHA256SUMS.txt.
It never scans the working tree for release contents or builds a Windows ZIP.
Verify in that directory:
    sha256sum -c SHA256SUMS.txt
On Windows:
    Get-FileHash .\\WoWForeverLevelTracker-Addon-v0.1.0-beta.zip -Algorithm SHA256

Compare against a separately trusted announcement; a checksum is not a signature.
No .venv, databases, SavedVariables fixtures, receiver code, credentials, or
environment configuration belong in the archive. dist/ is ignored by Git.

## Review artifacts

The task report includes a complete working-tree patch, including preserved
Phase 1 changes and all newly added text files, under dist/v0.1.0-beta/review.patch.
It is a local review artifact, never an addon ZIP member.

## Unreleased review-fixes-1 candidate

Addon fixes preserve legacy keys and unknown fields, refuse duplicate identities,
validate historical levels and retain event health after manual refresh.
Read addon/GuildLevelTracker/README-BETA.md for the private-backup conflict
resolution procedure. Do not run the Windows uploader on duplicate records.
Those historical fixes did not change Windows/backend code. Review 2 separately
hardens Windows parsing; no automatic data repair is included.

No expected target Lua version or Interface value is established. Host Lua is
absent; executable regressions skip. Python fixture/static checks are not Lua
execution. Compatibility, actual event arguments and serialization remain blockers.

The original ZIP, SHA256SUMS.txt and review.patch remain unchanged.
After focused/full Python checks, create only a separate LOCAL TEST candidate:
    .venv/bin/python -B -c 'from pathlib import Path; from tools.build_addon_beta import build; print(build(Path("dist/v0.1.0-beta/review-fixes-1")))'
This never overwrites the old candidate. Verify its three-file allowlist and new
SHA-256 manifest before independent review. No candidate is ready for public use.
The complete addon-specific before/after patch is stored as
dist/v0.1.0-beta/review-fixes-1/addon-specific.patch; it excludes Phase 1 work.
