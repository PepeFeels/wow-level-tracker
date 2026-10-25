# Windows client validation and release limits

This document records the integrated Build 7 Windows candidate. It is evidence
for local synthetic testing, not approval for production deployment.

## Client and installation selection

The Windows client is a native Tk GUI. It stores per-user preferences and
credentials using Windows DPAPI, supports optional per-user startup, and leaves
automatic sync off by default. The application has no background service or
scheduler. OAuth, enrollment, character ownership checks, token recovery,
manual sync, and visibility controls are implemented in the Windows client and
receiver source.

The permanent default WoW root is
`C:\Program Files (x86)\World of Warcraft\_forever_`. The selector searches
`WTF\Account\<account name>\SavedVariables\GuildLevelTracker.lua`; it stops
when multiple account files are found. Users may choose another root or an
exact file. Missing-file errors include an example expected path. The path
selection change removes date and timezone dependence and does not itself
change credentials or sync policy.

## Build and test evidence

The integrated candidate was built on native Windows x64 with CPython 3.12.10
and the locked PyInstaller 6.22.3 environment. The builder uses PyInstaller
one-file windowed mode and refuses to overwrite prior output.

- Full regression: 286 tests, 276 passed, 0 failures, 0 errors, 10 skipped.
- Native build gate: 161 tests, no skips, failures, or errors.
- Frozen EXE acceptance: 1 passed using a local loopback receiver, synthetic
  provider responses, a synthetic character, and Windows DPAPI.
- EXE runtime and UI-startup checks passed.
- The EXE SHA-256 and source-file hashes are recorded in the build provenance
  and `SHA256SUMS.txt` next to the artifact.

The frozen acceptance covers login protocol simulation, enrollment, a level
update, token rotation and revocation, logout, and local credential cleanup.
The test does not contact production or perform real Discord OAuth.

## Remaining verification limits

- No authentic WoW-generated SavedVariables file was available. Parser and
  installation selection tests use synthetic fixtures; actual game-file
  compatibility remains unverified.
- The skips include addon Lua-runtime checks and symlink cases unavailable in
  the environment. No Lua version is asserted to match WoW Forever's runtime.
- A clean-machine installation and real default-browser OAuth test have not
  been performed.
- Existing Build 6 review notes compare the installed receiver source and
  report the visibility status route. No live `/visibility/status` request was
  performed in this release-preparation run.
- Build 7 has not been deployed. No GitHub push, merge, tag, or release was
  performed by the build process.

Do not describe this candidate as verified against authentic WoW data or real
Discord OAuth. Keep Build 6 available as the fallback until the remaining
checks and the controlled rollout are complete.
