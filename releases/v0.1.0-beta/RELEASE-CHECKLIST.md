# v0.1.0-beta release checklist

Current status: BLOCKED. Neither ZIP is approved for private BETA distribution.
All existing uncommitted work and old internal artifacts must remain preserved.

Required gates in release-readiness.json (each requires status=passed and a real,
reviewable evidence reference; flags are records of review, not proof by themselves):
- [ ] addon_target_evidence: exact target build, Interface, Lua/API/event contract.
- [ ] lua_regressions: syntax and every harness scenario executed on a compatible
      runtime. Synthetic host success does not establish in-game compatibility.
- [ ] browser_auth: actual trusted Discord browser adapter, state/session/device
      binding, verified guild identity, cancellation and expiry/replay tests.
- [ ] enrollment_updates: enrollment-schema-compatible authenticated updates;
      no legacy /claim fallback or invented endpoints.
- [ ] auth_recovery_privacy: lost-response/recovery, membership lifecycle, original
      ownership reservation and explicit visibility consent behavior tested.
- [ ] windows_runtime: real DPAPI and clean Windows install/run/update/remove tests.
- [ ] windows_build: reviewed toolchain/dependency locks, build provenance and
      validated application executable. Existing preview builder is insufficient.
- [ ] content_privacy_review: inspect exact inputs and executable provenance for
      secrets, credentials, user data and server configuration; automated pattern
      scans alone cannot certify this. License/dependency redistribution reviewed.
- [ ] end_to_end: isolated synthetic browser -> client -> enroll -> update -> panel
      tests, failure cases and safe offline behavior. No PROD/staging access.
- [ ] synthetic_tests: relevant suites pass, with no skipped required release checks.

Packaging process (local only; requires completed implementation first):
1. Preserve and inspect the complete worktree; do not discard or commit it.
2. Complete the gates above. Record runtime/build evidence and exact source hashes.
   Finish public INSTALL-*.md, RELEASE-CHANGELOG.md and RELEASE-NOTES.md. Remove
   their HOLD/DRAFT markers only when their claims are actually verified.
3. Produce the validated executable using the reviewed Windows build process at
   build/windows-beta/WoWForeverLevelTracker.exe. Do not rename the legacy preview
   executable to satisfy this requirement. No completed Windows build recipe is
   claimed today; freeze dependencies/toolchain and validate it before this gate.
4. Review every input listed by tools/prepare_beta_release.py INPUTS. Put each
   SHA-256 in reviewed_input_sha256 in release-readiness.json; include release
   notes. Changed bytes invalidate approval. Keep the record internal.
5. Run .venv/bin/python -B tools/prepare_beta_release.py --check
   Current expected result: nonzero exit with blockers and no output directory.
6. After all gates pass, run .venv/bin/python -B tools/prepare_beta_release.py
   Output: dist/release-candidates/v0.1.0-beta/ (must not already exist).
   For a repeatability check use --output dist/release-candidates/repeat-v0.1.0-beta
   and compare both ZIP bytes and SHA256SUMS.txt. Never overwrite old candidates.
7. Inspect ZIP CRCs, exact allowlisted member names and source byte equality. The
   assembler checks these automatically, uses fixed timestamp/permissions/member
   order and ZIP_STORED, then creates SHA256SUMS.txt. Repeatable archive assembly
   does not establish bit-for-bit reproducible Windows executable builds.
8. Independently verify SHA256SUMS.txt against both ZIPs (sha256sum -c on Linux;
   Get-FileHash -Algorithm SHA256 on Windows). Repeat the privacy review against
   the actual bytes. Keep build/evidence logs internal, outside release assets.
9. Test installation from each ZIP following its included instructions. Confirm
   addon root GuildLevelTracker/GuildLevelTracker.toc and Tracker.lua; default
   C:\Program Files (x86)\World of Warcraft\_forever_\Interface\AddOns.
   Default location is requested documentation, not proof of the real game folder.

Publication boundary:
- [ ] Both packages ready; remaining limitations explicitly accepted and disclosed.
- [ ] Present concrete final release notes, ZIP paths/hashes and evidence to owner.
- [ ] Obtain explicit approval for the actual GitHub publication and any necessary
      commit/push/tag operations. None are authorized by this checklist.
- [ ] Only after approval: target PepeFeels/wow-level-tracker, tag v0.1.0-beta,
      mark as prerelease, attach exactly both final ZIPs and SHA256SUMS.txt.
      Use reviewed RELEASE-NOTES.md as the body, not as an extra archive.
- [ ] Exclude every file under dist/v0.1.0-beta, internal archives, backups, test
      data, patches, evidence records, logs, server files and credentials.

Do not create even a GitHub draft or tag now. No upload commands are run by the
packager. Actual publication approval is requested only for a concrete ready pair.
