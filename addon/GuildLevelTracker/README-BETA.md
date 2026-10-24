# WoW Forever Level Tracker addon 0.1.0-beta

LOCAL TEST CANDIDATE: live compatibility is blocked. The repository provides no
verified WoW Forever Interface value or API contract. The manifest intentionally
omits Interface; do not guess a number or present this ZIP as a working release.

After compatibility has been verified and a new reviewed package built:
1. Exit WoW. Back up any existing GuildLevelTracker addon and SavedVariables locally.
2. Extract the GuildLevelTracker folder into the selected game's Interface/AddOns.
   The final path must be Interface/AddOns/GuildLevelTracker/GuildLevelTracker.toc,
   without an extra ZIP-name folder.
3. Select the addon on the character screen. Use /wlt help and /wlt status.
4. Log out cleanly; inspect the local SavedVariables privately. Do not upload it.
5. Switch characters and confirm old entries survive. Verify a real level-up.

This addon only records character name, realm, class token and level (1-60).
It does not authenticate Discord, register ownership, upload, or store credentials.
Commands and APIs are candidate implementations pending manual game verification.
The Windows client is not included or ready for distribution.

For updates, exit WoW and replace only this addon folder from a verified version.
Keep SavedVariables; never replace them with repository fixtures. This version
preserves other character records and refuses malformed database containers.

## Unreleased local review-fixes-1

Existing records are found by exact name AND realm, including legacy keys.
A unique compatible record is updated in place: only name, realm, class and level
change. Extra fields and other records stay intact. Stored levels must already
be integer numbers 1-60; malformed levels are preserved with an incompatibility
message. Lower normal levels remain rejected.

If duplicate identities, malformed levels or occupied keys are reported:
- Stop any existing Windows uploader; older parsers can select the first duplicate.
  The review-2 candidate rejects the whole batch, but is not a released client.
- Exit WoW fully before touching files. Copy the entire addon folder and account
  SavedVariables to a private, dated backup; verify the copy opens and keep it.
- Inspect a SECOND working copy offline. Compare every matching name/realm entry
  against the character shown in game. Keep all original records and unknown
  fields in the backup. Do not simply keep the first entry or highest level.
- Resolve only that working copy into one verified record, retaining needed
  unknown fields. If evidence conflicts or you cannot preserve the data, stop;
  do not guess or upload the file. Never share real SavedVariables for support.
- Only after checking the repair and retaining the untouched backup, replace
  the active file while WoW is closed. Reopen, run /wlt status, log out, and
  privately verify persistence. Restore the backup while closed if anything is
  unexpected. No automated deletion, migration or repair is included.

Status now separately reports the last successful snapshot, capture problem,
event registration health and API-call health. A manual refresh does not erase
a failed event registration. Callable APIs do not prove game compatibility.

No expected WoW Forever Lua version is established by repository evidence.
Host Lua tests are synthetic diagnostics only. No interpreter is installed here,
so executable regressions remain skipped and Lua syntax is not runtime-validated.
The Interface value remains omitted and live testing remains blocked.

The original local ZIP/checksum are preserved. A corrected, UNRELEASED test ZIP
is staged separately under dist/v0.1.0-beta/review-fixes-1 only after available
Python validation. Its 0.1.0-beta version does not identify a public release.

Unknown nested fields are preserved too. The review-2 Windows candidate reads
bounded nested literal tables and uploads only the four managed fields. Older
regex clients may skip nested records. Retaining data takes priority over flattening
or deletion. Actual game serialization and the new client remain unverified.
