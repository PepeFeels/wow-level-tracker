"""Safe SavedVariables selection for WoW Forever level tracker. No uploads."""
from __future__ import annotations

import os
from datetime import date, datetime
from pathlib import Path
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

STOCKHOLM = "Europe/Stockholm"
BETA_LAST_DATE = date(2026, 11, 2)
FOREVER_FIRST_DATE = date(2026, 11, 4)
DEFAULT_WOW_ROOT = Path(r"C:\Program Files (x86)\World of Warcraft")
INSTALL_DIRS = {"beta": "_classic_beta_", "forever": "_forever_"}


class SelectionError(ValueError):
    """No safe, unambiguous SavedVariables file could be selected."""


def select_mode(today: date, override: str = "auto") -> str:
    """Choose beta or Forever based on the supplied Swedish local date."""
    mode = override.strip().lower()
    if mode in INSTALL_DIRS:
        return mode
    if mode != "auto":
        raise SelectionError("WOW_LEVEL_TRACKER_MODE must be auto, beta, or forever.")
    if today <= BETA_LAST_DATE:
        return "beta"
    if today >= FOREVER_FIRST_DATE:
        return "forever"
    raise SelectionError(
        "November 3, 2026 is the beta-to-Forever transition day. "
        "Automatic selection is disabled. Use manual mode only when needed."
    )


def stockholm_date() -> date:
    try:
        return datetime.now(ZoneInfo(STOCKHOLM)).date()
    except ZoneInfoNotFoundError as exc:
        raise SelectionError(
            "Europe/Stockholm timezone data unavailable. Install Python tzdata."
        ) from exc


def resolve_lua_path(
    *,
    wow_root: Path = DEFAULT_WOW_ROOT,
    today: date | None = None,
    mode: str = "auto",
    explicit_path: str | Path | None = None,
) -> Path:
    """Return exactly one file; stop if no unambiguous choice exists."""
    if explicit_path:
        path = Path(explicit_path)
        if not path.is_file():
            raise SelectionError("Explicit SavedVariables path does not exist.")
        return path

    chosen = select_mode(today if today is not None else stockholm_date(), mode)
    account_root = wow_root / INSTALL_DIRS[chosen] / "WTF" / "Account"
    matches = sorted(
        path for path in account_root.glob("*/SavedVariables/GuildLevelTracker.lua")
        if path.is_file()
    )
    if not matches:
        raise SelectionError(
            f"No GuildLevelTracker.lua found for {chosen}. "
            "Check installation or use WOW_LEVEL_TRACKER_LUA_PATH."
        )
    if len(matches) != 1:
        raise SelectionError(
            f"Found {len(matches)} SavedVariables files for {chosen}; "
            "set WOW_LEVEL_TRACKER_LUA_PATH to pick one explicitly."
        )
    return matches[0]


def resolve_from_environment() -> Path:
    """Local file selection only, with no networking or credential reads."""
    wow_root = Path(os.environ.get(
        "WOW_LEVEL_TRACKER_WOW_ROOT", str(DEFAULT_WOW_ROOT)
    ))
    return resolve_lua_path(
        wow_root=wow_root,
        mode=os.environ.get("WOW_LEVEL_TRACKER_MODE", "auto"),
        explicit_path=os.environ.get("WOW_LEVEL_TRACKER_LUA_PATH"),
    )
