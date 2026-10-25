"""Ubuntu-only admin CLI for disposable isolated tracker databases.

Never point this tool at production. All mutations require exact ID and backup.
"""
from __future__ import annotations

import argparse
from contextlib import closing
import re
import sqlite3
import sys
from datetime import datetime, timezone
from pathlib import Path

ID_RE = re.compile(r"[0-9a-f]{24}\Z")


def connect(path):
    if not path.is_file() or path.is_symlink():
        raise ValueError("Existing regular SQLite test DB required")
    con = sqlite3.connect(f"file:{path}?mode=rw", uri=True, timeout=10)
    con.row_factory = sqlite3.Row
    return con


def backup_database(con, path):
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    destination = path.with_name(path.name + "." + stamp + ".bak")
    if destination.exists():
        raise FileExistsError(destination)
    with closing(sqlite3.connect(destination)) as backup:
        con.backup(backup)
    destination.chmod(0o600)
    return destination


def run(argv=None):
    parser = argparse.ArgumentParser(description="Isolated staging DB admin; NOT production")
    parser.add_argument("--db", type=Path, required=True, help="Explicit disposable staging SQLite DB")
    sub = parser.add_subparsers(dest="action", required=True)
    sub.add_parser("list").add_argument("--realm")
    for action in ("show", "reset", "delete"):
        sub.add_parser(action).add_argument("--id", required=True)
    args = parser.parse_args(argv)
    path = args.db.expanduser().resolve(strict=True)
    if args.action != "list" and not ID_RE.fullmatch(args.id):
        parser.error("ID must be exactly 24 lowercase hexadecimal characters")
    with closing(connect(path)) as con:
        columns = {row["name"] for row in con.execute("PRAGMA table_info(characters)")}
        if "character_id" not in columns:
            raise ValueError("Unsupported DB schema; do not migrate an existing database here")
        if args.action == "list":
            query = "SELECT character_id,name,realm,level,claimed_by FROM characters"
            params = ()
            if args.realm:
                query += " WHERE realm=?"
                params = (args.realm,)
            for row in con.execute(query + " ORDER BY realm,name", params):
                print("\t".join(str(row[key] if row[key] is not None else "-")
                                for key in ("character_id", "name", "realm", "level", "claimed_by")))
            return
        row = con.execute("SELECT * FROM characters WHERE character_id=?", (args.id,)).fetchone()
        if row is None:
            raise ValueError("Character ID not found")
        print(f"{row['character_id']}  {row['name']} @ {row['realm']}  owner={row['claimed_by'] or '-'}")
        if args.action == "show":
            return
        if input(f"Type {args.action.upper()} to confirm: ").strip() != args.action.upper():
            print("Cancelled")
            return
        backup = backup_database(con, path)
        print(f"SQLite backup created: {backup}")
        with con:
            con.execute("BEGIN IMMEDIATE")
            current = con.execute("SELECT name,realm FROM characters WHERE character_id=?", (args.id,)).fetchone()
            if current is None:
                raise ValueError("Character disappeared; no changes made")
            name, realm = current["name"], current["realm"]
            con.execute("DELETE FROM client_tokens WHERE character_name=? AND character_realm=?", (name, realm))
            if args.action == "reset":
                con.execute("UPDATE characters SET claimed_by=NULL WHERE character_id=?", (args.id,))
            else:
                con.execute("DELETE FROM characters WHERE character_id=?", (args.id,))
            con.execute("DELETE FROM claim_codes WHERE claimed_name=? AND claimed_realm=?", (name, realm))
        print(f"{args.action.upper()} completed for ID {args.id}")


if __name__ == "__main__":
    try:
        run()
    except (ValueError, OSError, sqlite3.Error) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        raise SystemExit(1)
