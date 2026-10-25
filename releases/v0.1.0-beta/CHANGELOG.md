# Changelog

## 0.1.0-beta - unreleased

- Add isolated GuildLevelTracker addon candidate with account SavedVariables.
- Capture character name, realm, class token and level with defensive checks.
- Wire candidate login, world-entry and level-up events; preserve other characters.
- Add /wlt status and /wlt help; no networking or credentials.
- Add Unicode/multiple-character/malformed synthetic parser fixtures.
- Add optional mocked Lua event harness and allowlisted deterministic test packaging.

Known blockers: WoW Forever Interface/API unverified, live serialization unverified,
Lua harness not executed without an installed interpreter, Windows ZIP withheld.
No enrollment, Discord authentication, game-ownership proof, or public release.

### Unreleased local review-fixes-1

- Match exact character identity across legacy keys; refuse ambiguous duplicates.
- Preserve existing record tables, unknown fields, other characters and conflicts.
- Validate historical integer levels 1-60; refuse malformed records without repair.
- Separate snapshot/capture status from persistent event registration health.
- Add executable Lua regression scenarios and both duplicate serialization orders.
- Keep target Lua/API/Interface verification blocked; no dependencies installed.
- Preserve original archive and stage corrected test artifact in a separate folder.
