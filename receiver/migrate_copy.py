"""Copy-only, fail-closed migration of legacy isolated tracker SQLite databases.

Never edits the source. Never replaces an existing destination. Only the
explicitly supported legacy characters schema is accepted.
"""
from __future__ import annotations

import argparse
import os
import tempfile
from contextlib import closing
from pathlib import Path
import secrets
import stat
import sqlite3
import sys

from .isolated_receiver import init_test_db

CHARACTER_COLUMNS = {
    "name", "realm", "class_name", "level", "updated_at",
    "claimed_by", "is_public", "character_id",
}
TABLE_COLUMNS = {
    "claim_codes": {
        "code_hash", "discord_user_id", "created_at", "expires_at",
        "used_at", "claimed_name", "claimed_realm",
    },
    "client_tokens": {
        "token_hash", "character_name", "character_realm",
        "created_at", "revoked_at",
    },
}


def columns(con, table):
    return {r[1] for r in con.execute(f"PRAGMA table_info({table})")}


def verify(con):
    if con.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
        raise ValueError("SQLite integrity_check failed")
    tables = {r[0] for r in con.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"
    )}
    if "characters" not in tables:
        raise ValueError("Missing characters table")
    source_cols = columns(con, "characters")
    if not {"name", "realm"}.issubset(source_cols):
        raise ValueError("Missing required name/realm columns")
    if source_cols - CHARACTER_COLUMNS:
        raise ValueError(f"Unknown characters columns: {sorted(source_cols - CHARACTER_COLUMNS)}")
    for table, supported in TABLE_COLUMNS.items():
        if table in tables and columns(con, table) != supported:
            raise ValueError(f"Unsupported {table} schema; manual review required")
    if tables - {"characters", *TABLE_COLUMNS}:
        raise ValueError(f"Unknown tables: {sorted(tables - {'characters', *TABLE_COLUMNS})}")
    if con.execute(
        "SELECT COUNT(*) FROM characters WHERE name IS NULL OR realm IS NULL"
    ).fetchone()[0]:
        raise ValueError("Null character identity")
    if con.execute(
        "SELECT COUNT(*) FROM (SELECT name,realm,COUNT(*) n FROM characters GROUP BY name,realm HAVING n>1)"
    ).fetchone()[0]:
        raise ValueError("Duplicate character identities")
    return tables, source_cols


def source_identity(source: Path):
    """Reject symlinks and record source file identity without following links."""
    info = source.lstat()
    if not stat.S_ISREG(info.st_mode):
        raise ValueError("Source must be a regular file, not a symlink")
    return (info.st_dev, info.st_ino)


def assert_source_unchanged(source: Path, identity):
    if source_identity(source) != identity:
        raise ValueError("Source file was replaced during migration")


def migrate(source: Path, destination: Path):
    if source.resolve() == destination.resolve():
        raise ValueError("Source and destination must differ")
    if source.is_symlink() or not source.is_file() or destination.exists() or destination.is_symlink():
        raise ValueError("Source must be an existing regular file; destination must not exist")
    identity = source_identity(source)
    with closing(sqlite3.connect(source.as_uri() + "?mode=ro", uri=True)) as old:
        # Pin one consistent read snapshot across all tables. A concurrent
        # writer may commit, but its later changes cannot enter this copy.
        old.execute("BEGIN")
        tables, source_cols = verify(old)
        assert_source_unchanged(source, identity)
        # Work in the destination directory so publication is same-filesystem.
        # A crash before publication leaves only a recognizable hidden temp file.
        fd, temp_name = tempfile.mkstemp(
            prefix=".wow-migrate-", suffix=".db", dir=destination.parent
        )
        temporary = Path(temp_name)
        try:
            if os.name != "nt":
                os.fchmod(fd, 0o600)
            os.close(fd)
            fd = -1
            init_test_db(temporary)
            with closing(sqlite3.connect(temporary)) as new:
                with new:
                    rows = old.execute("SELECT * FROM characters").fetchall()
                    names = [desc[0] for desc in old.execute("SELECT * FROM characters LIMIT 0").description]
                    for values in rows:
                        record = dict(zip(names, values))
                        character_id = record.get("character_id") or secrets.token_hex(12)
                        new.execute(
                            """INSERT INTO characters
                            (character_id,name,realm,class_name,level,updated_at,claimed_by,is_public)
                            VALUES (?,?,?,?,?,?,?,?)""",
                            (character_id, record["name"], record["realm"],
                             record.get("class_name"), record.get("level"),
                             record.get("updated_at"), record.get("claimed_by"),
                             record.get("is_public", 1)),
                        )
                    for table in TABLE_COLUMNS:
                        if table in tables:
                            cols = sorted(TABLE_COLUMNS[table])
                            quoted = ",".join(cols)
                            placeholders = ",".join("?" for _ in cols)
                            for row in old.execute(f"SELECT {quoted} FROM {table}"):
                                new.execute(
                                    f"INSERT INTO {table} ({quoted}) VALUES ({placeholders})", row
                                )
                if new.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
                    raise ValueError("Destination integrity check failed")
                if new.execute("SELECT COUNT(*) FROM characters").fetchone()[0] != len(rows):
                    raise ValueError("Character count mismatch")
            # Never publish a database whose SQLite sidecars remain active.
            # They can contain uncheckpointed transactions.
            sidecars = [Path(str(temporary) + suffix)
                        for suffix in ("-journal", "-wal", "-shm")]
            if any(sidecar.exists() for sidecar in sidecars):
                raise ValueError("SQLite temporary sidecars remain; refusing publication")
            # Reject a changed source pathname before publication.
            assert_source_unchanged(source, identity)
            # Persist the completed SQLite file before making it visible.
            with open(temporary, "r+b") as finished:
                os.fsync(finished.fileno())
            # Atomic no-clobber publication. Unlike os.replace(), os.link()
            # fails if another process created destination in the meantime.
            os.link(temporary, destination)
            temporary.unlink()
            if os.name == "posix":
                directory_fd = os.open(destination.parent, os.O_RDONLY)
                try:
                    os.fsync(directory_fd)
                finally:
                    os.close(directory_fd)
            old.rollback()
            print(f"Verified copy: {len(rows)} characters; source unchanged")
            print(f"New database: {destination}")
        finally:
            if fd >= 0:
                os.close(fd)
            temporary.unlink(missing_ok=True)
            # These names are unique to our mkstemp-created database.
            for suffix in ("-journal", "-wal", "-shm"):
                Path(str(temporary) + suffix).unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description="Create a separate migrated SQLite copy; NEVER in-place")
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--destination", type=Path, required=True)
    args = parser.parse_args()
    try:
        migrate(args.source.expanduser(), args.destination.expanduser())
    except (ValueError, OSError, sqlite3.Error) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        raise SystemExit(1)


if __name__ == "__main__":
    main()
