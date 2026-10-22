"""Read-only selector preview; never reads Lua contents or sends HTTP."""
from __future__ import annotations

import argparse
from datetime import date
from pathlib import Path

from install_selection import SelectionError, resolve_lua_path, stockholm_date


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Preview which local WoW SavedVariables file would be selected."
    )
    parser.add_argument("--mode", choices=("auto", "beta", "forever"), default="auto")
    parser.add_argument("--date", help="Override Swedish local date for testing, YYYY-MM-DD")
    parser.add_argument("--wow-root", type=Path)
    parser.add_argument("--lua-path", type=Path)
    args = parser.parse_args()

    try:
        today = date.fromisoformat(args.date) if args.date else stockholm_date()
        options = {"today": today, "mode": args.mode}
        if args.wow_root:
            options["wow_root"] = args.wow_root
        if args.lua_path:
            options["explicit_path"] = args.lua_path
        path = resolve_lua_path(**options)
    except (ValueError, SelectionError) as exc:
        print(f"Selection stopped: {exc}")
        return 1

    print(f"Swedish selection date: {today.isoformat()}")
    print(f"Selected file: {path}")
    print("Read-only preview; no game data, tokens or credentials were read.")
    print("No HTTP requests and no production changes.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
