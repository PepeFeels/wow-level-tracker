"""Safe SavedVariables selection for the WoW Forever installation. No uploads."""
from __future__ import annotations

import os
from pathlib import Path

DEFAULT_WOW_ROOT = Path(
    r"C:\Program Files (x86)\World of Warcraft\_forever_"
)


class SelectionError(ValueError):
    """No safe, unambiguous SavedVariables file could be selected."""


def expected_savedvariables_example(wow_root: Path = DEFAULT_WOW_ROOT) -> Path:
    """Return the documented account-file shape under an installation root."""
    return (
        Path(wow_root) / "WTF" / "Account" / "<account name>" /
        "SavedVariables" / "GuildLevelTracker.lua"
    )


def resolve_lua_path(
    *,
    wow_root: Path = DEFAULT_WOW_ROOT,
    explicit_path: str | Path | None = None,
) -> Path:
    """Return an explicit file or the only matching account file; never guess."""
    if explicit_path:
        path = Path(explicit_path)
        if not path.is_file():
            raise SelectionError(f"Explicit SavedVariables file not found: {path}")
        return path

    account_root = Path(wow_root) / "WTF" / "Account"
    matches = sorted(
        path for path in account_root.glob("*/SavedVariables/GuildLevelTracker.lua")
        if path.is_file()
    )
    if not matches:
        expected = expected_savedvariables_example(wow_root)
        raise SelectionError(
            "No GuildLevelTracker.lua found. Expected a file like "
            f"{expected}. Check that the addon has saved data after a clean logout, "
            "or set WOW_LEVEL_TRACKER_WOW_ROOT or WOW_LEVEL_TRACKER_LUA_PATH."
        )
    if len(matches) != 1:
        raise SelectionError(
            f"Found {len(matches)} SavedVariables files under {account_root}; "
            "select the intended account with WOW_LEVEL_TRACKER_LUA_PATH."
        )
    return matches[0]


def resolve_from_environment() -> Path:
    """Local file selection only, with no networking or credential reads."""
    wow_root = Path(os.environ.get(
        "WOW_LEVEL_TRACKER_WOW_ROOT", str(DEFAULT_WOW_ROOT)
    ))
    explicit_path = os.environ.get("WOW_LEVEL_TRACKER_LUA_PATH")
    return resolve_lua_path(wow_root=wow_root, explicit_path=explicit_path)
