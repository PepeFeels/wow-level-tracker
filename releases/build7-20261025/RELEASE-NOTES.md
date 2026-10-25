# WoW Forever Level Tracker Build 7

This local release candidate contains the integrated Windows Build 7 client,
its SHA-256 manifest, installation guide, changelog, and build provenance.

## Verification

- Full source regression: 286 tests, 276 passed, 0 failures, 0 errors, 10 skips.
- Native build gate: 161 tests, 0 skips, 0 failures, 0 errors.
- Frozen EXE acceptance: 1 passed against an isolated loopback receiver with
  synthetic Discord/provider responses and a synthetic character. Enrollment,
  level update, token rotation/revocation, logout, DPAPI persistence, and local
  cleanup were exercised.
- The EXE runtime and UI startup smoke checks passed.
- EXE SHA-256 is recorded in `SHA256SUMS.txt`.

## Known verification limits

- The skips include addon Lua-runtime checks, synthetic addon/client flow, and
  symlink-specific checks unavailable in this environment.
- No authentic WoW-generated SavedVariables file was tested.
- The frozen integration test uses local synthetic services; it does not test
  real Discord OAuth or contact production.
- The previously documented production receiver comparison is not a new live
  `/visibility/status` probe. No production request or write was made here.

This is a local candidate only. It has not been pushed, merged, tagged,
published, or deployed.
