"""Read-only selector preview; never reads Lua contents or sends HTTP."""
from __future__ import annotations

import argparse
from pathlib import Path

from install_selection import (
    DEFAULT_WOW_ROOT,
    SelectionError,
    resolve_lua_path,
)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Preview which local WoW Forever SavedVariables file would be selected."
    )
    parser.add_argument(
        "--wow-root", type=Path, default=DEFAULT_WOW_ROOT,
        help="WoW Forever installation root (defaults to the standard _forever_ path).",
    )
    parser.add_argument(
        "--lua-path", type=Path,
        help="Select one exact SavedVariables file instead of searching accounts.",
    )
    args = parser.parse_args()

    try:
        path = resolve_lua_path(
            wow_root=args.wow_root,
            explicit_path=args.lua_path,
        )
    except SelectionError as exc:
        print(f"Selection stopped: {exc}")
        return 1

    print(f"Selected file: {path}")
    print("Read-only preview; no game data, tokens or credentials were read.")
    print("No HTTP requests and no production changes.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
