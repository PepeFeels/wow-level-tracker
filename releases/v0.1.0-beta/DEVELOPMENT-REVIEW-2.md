# BETA development review 2 - packages blocked

Scope: planning/secure-tracker-rollout-20261023, base HEAD
4835e2549fd927c956c87506a7c2d671f3705175. Development repository only.
WoW Forever BETA is closed; no live client testing was attempted.
No existing extraction/Discord demonstration validates this new candidate.

## Implemented and inspected

- Addon captures exact name/realm, class token and integer level 1-60 in
  GuildLevelTrackerDB.characters. It preserves legacy keys, unknown fields and
  other characters, and refuses ambiguous identities or decreasing levels.
- Candidate API/event wiring and /wlt help/status exist; live support is unverified.
- Windows file selection, per-character DPAPI storage and a legacy /claim then
  /character test client exist. Localhost legacy end-to-end tests use synthetic
  identities and mocked vault writes on Linux.
- Phase 1 enrollment has a versioned disposable schema, exact character/session
  authorization binding, five-slot quota, immutable owner history, private default,
  atomic redemption and token issuance. Synthetic Principal is not authentication.
- Panel rendering is implemented; no complete browser-auth-to-panel integration
  is implemented in this repository.

## Changes in this review

windows/savedvariables.py replaces extraction by regex with a bounded,
non-executing literal-data reader. Exactly one GuildLevelTrackerDB assignment is
accepted. Unsupported executable syntax, trailing data, duplicate fields/keys,
malformed entries and duplicate exact identities reject the whole upload batch.
Limits: 1 MiB input, 32 levels of nesting, 10,000 table fields. UTF-8 and Lua decimal
byte escapes are supported; unknown literal escapes fail closed. Managed strings
follow the addon's byte limits and forbidden delimiters. Numeric prefixes and
non-integer levels cannot be silently truncated. Nested extras can be read without
being uploaded or modifying the source file. This is a restricted grammar, not
support for arbitrary Lua source or all possible game serialization formats.

windows/level_client_candidate.py validates characters and legacy claims together
before any request or token mutation, and bounds the file read. Its legacy
transport remains a development diagnostic; it is not browser authentication.
tests/test_savedvariables.py adds adversarial zero-request and preservation tests.
The duplicate fixture expectation in tests/test_addon_beta.py now requires refusal
in both orders. No addon logic or Phase 1 enrollment code was changed.

## Exact release blockers

WoWForeverLevelTracker-Addon-v0.1.0-beta.zip: NOT COMPLETE / NOT DISTRIBUTABLE.
The manifest deliberately has no Interface value. Exact target client, Lua version,
API returns, callback signature and persistence remain unverified. No standalone
Lua interpreter/compiler or lupa package was found in the current environment.
Six executable harness tests skip. The closed BETA prevents live checks, but it
is not a reason to fabricate a compatibility value or claim runtime validation.
Existing addon archives are preserved local test artifacts, not completed releases.

WoWForeverLevelTracker-Windows-v0.1.0-beta.zip: NOT PRODUCED / NOT DISTRIBUTABLE.
Necessary backend components are missing:
- Trusted Discord browser OAuth adapter, callback/state security, verified guild
  identity and cryptographically secure session/device binding.
- A reviewed browser-to-client authorization delivery contract. The Phase 1
  Principal constructor and matching session_reference do not supply this.
- Authenticated character updates compatible with the enrollment schema: the
  Phase 1 handler exposes /enroll only; the legacy handler rejects that schema.
- Recovery/lost-response handling, membership lifecycle and explicit visibility
  consent needed before connecting the private enrollment data to Discord display.
The Windows candidate still sends /claim and /character; swapping route names
would not bridge these missing contracts. No endpoints or fake login were added.
A Windows executable/installation validation is also missing; DPAPI requires real
Windows tests. The existing preview builder is not a completed BETA installer.

## Packaging and installation verification

The existing addon builder's synthetic package test checks deterministic contents,
CRC, source bytes, exact three-file allowlist, SHA-256 manifest and overwrite
refusal, using disposable test directories. Those temporary test ZIPs are not
release deliverables. The manual addon installation path is documented as
<selected game>/Interface/AddOns/GuildLevelTracker/GuildLevelTracker.toc;
compatibility verification must precede installation. No truthful end-user
Windows authentication/install instructions can be finalized for the missing flow.

No new release ZIPs were built. Do not distribute either candidate. No server,
receiver, database, credentials or user data were added to an archive.

## Safe continuation without live WoW

First specify and implement the trusted browser-auth adapter and enrollment-schema
update contract in isolated development with disposable databases; test the full
synthetic browser/client/enrollment/update flow. Do not route around this blocker
with legacy claims. Separately provide an already available compatible Lua runtime
or authorize a repository-local runtime so the unchanged harness can execute.
Obtain target build/API evidence from trusted captured client material when
available. A real Windows clean-install/DPAPI check remains necessary before a
Windows private BETA. Deployment is outside this task.

Original edited files and a SHA-256 inventory are preserved under
 dist/v0.1.0-beta/development-review-2/original/
 dist/v0.1.0-beta/development-review-2/before-sha256.json
The final synthetic test log and preservation check are stored beside them.

## Final validation

Full suite: 127 tests, 117 passed, 10 skipped, zero failures.
Six Lua tests and four Windows DPAPI tests remain skipped.
All 62 pre-existing inventoried files remain present; only the four
planned files changed. Phase 1 work and both original archives/checksums
are unchanged. git diff --check passed. Full log and preservation results:
 dist/v0.1.0-beta/development-review-2/tests.log
 dist/v0.1.0-beta/development-review-2/verification.json
