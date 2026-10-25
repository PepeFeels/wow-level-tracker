# Build 7 beta release checks

This checklist applies to the Windows and addon prerelease packages. The
project owner explicitly accepts only the remaining WoW Forever runtime risk:
live addon loading and newly generated SavedVariables persistence. That risk is
recorded as a waiver for `addon_target_evidence`; no other gate may be waived.

## Required checks

- [ ] Lua 5.1 regression workflow runs the addon harness and full synthetic suite.
- [ ] Browser authentication, enrollment, update, recovery, privacy, and
      owner-isolation regressions pass. Prior Build 6 PROD OAuth/enrollment is
      supporting history, not a Build 7 live write authorization.
- [ ] Build 7 profile isolation and autostart behavior pass without overwriting
      Build 6's profile or startup entry.
- [ ] The exact Windows EXE hash and build provenance match the approved artifact.
- [ ] The EXE runs from a user-writable folder without Administrator rights.
- [ ] All package inputs are allowlisted and reviewed for secrets, personal
      profiles, databases, credentials, and SavedVariables.
- [ ] ZIP CRC, member allowlist, embedded EXE SHA-256, and SHA256SUMS verify.
- [ ] All non-waived readiness gates contain concrete evidence and exact input
      hashes. The assembler accepts only the single documented addon-runtime
      waiver and refuses any other waived gate.
- [ ] GitHub prerelease assets are downloaded after upload and their hashes
      match the local reviewed ZIPs.

## Explicitly not claimed

- No authentic WoW Forever login/logout SavedVariables generation has been
  observed for this candidate. The owner accepts this beta risk.
- No `/levels` Discord slash command is provided or promised. The overview
  publisher is separate from the Windows client.
- No PROD receiver, database, service, HTTPS, or network update is part of this
  client release.

Do not alter or replace Build 6. Keep both app folders and profiles. Roll back by
closing Build 7 and launching Build 6 with its original profile. Do not copy
DPAPI data between profiles.
