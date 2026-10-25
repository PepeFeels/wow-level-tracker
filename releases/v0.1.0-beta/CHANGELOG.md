# 0.1.0-beta — Build 7

- Use `_forever_` as the permanent WoW installation root.
- Keep Build 7 credentials, GUI preferences and startup registration in a profile
  separate from Build 6.
- Require an explicit account/file choice when multiple SavedVariables files are
  found; show a clear path example when the file is missing.
- Parse the supported nested and legacy SavedVariables layouts and fail closed
  on malformed or ambiguous character records.
- Keep automatic sync off by default and retain explicit owner-scoped enrollment,
  sync, visibility, credential rotation and revocation behavior.
- Addon and Windows client packages are separate; the addon performs no network
  requests.
- The project owner accepts that live WoW Forever addon loading and authentic
  SavedVariables persistence are not yet verified. No `/levels` command is
  provided or promised.
