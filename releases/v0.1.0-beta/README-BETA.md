# WoW Forever Level Tracker beta

Build 7 is a prerelease for Windows and the GuildLevelTracker addon. It is not
a stable release. See `INSTALL-WINDOWS.md` and `INSTALL-ADDON.md` before use.

The project owner accepts the limited risk that live WoW Forever addon loading
and SavedVariables generation are not yet verified. This is disclosed rather
than represented as a passing runtime test. The addon uses the observed
Interface value `16001`; the Windows parser regression and Lua 5.1 synthetic
harness do not prove in-game compatibility.

The Windows app uses Discord OAuth, DPAPI-backed credentials and owner-scoped
enrollment/update operations. Automatic sync is off by default. Users should
manually review the selected character before synchronizing. Character names
and realms are self-declared, not proof of in-game ownership.

No `/levels` Discord slash command is included or promised. Build 6 remains a
separate fallback with its existing install and credential profile.
