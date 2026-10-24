# 0.1.0-beta - unreleased

HOLD: both packages must pass the release checklist before distribution.

Implemented candidate changes:
- Local addon snapshots of exact character name/realm, class and level 1-60.
- Preserve legacy records and extra fields; refuse conflicting identities/levels.
- /wlt help/status and candidate login/world-entry/level-up event handlers.
- Bounded non-executing Windows SavedVariables parser; reject duplicate or malformed
  batches before requests, and support nested literal extras and UTF-8 escapes.
- Development DPAPI vault and legacy claim/update diagnostic; these are not a
  completed Discord browser-authentication flow.
- Isolated Phase 1 enrollment foundation and synthetic regression tests.

Not implemented or verified for release: browser-auth adapter, enrollment-compatible
updates and lifecycle/privacy integration, Windows install/runtime validation,
addon target compatibility, and executable Lua regressions. Earlier demonstrations
of extraction/Discord display do not establish this candidate's readiness.
