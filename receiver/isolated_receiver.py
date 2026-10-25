"""Isolated test receiver for per-character credentials.

NOT a drop-in production replacement. Requires an explicit disposable SQLite DB.
Never migrate a live database with this module.
"""
from __future__ import annotations

import hashlib
from contextlib import closing, contextmanager
import json
import os
import threading
import time
from collections import deque
import secrets
import sqlite3
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path


def digest(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def _text(value: object, max_length: int = 80) -> bool:
    return isinstance(value, str) and 0 < len(value) <= max_length


@contextmanager
def _db(path: Path):
    """Commit/rollback and ALWAYS close, including on Windows file-locking SQLite."""
    connection = sqlite3.connect(str(path), timeout=5)
    connection.row_factory = sqlite3.Row
    try:
        with connection:
            yield connection
    finally:
        connection.close()


def _require_legacy_schema(path: Path):
    """Never run legacy writers against the isolated versioned enrollment schema."""
    path = Path(path)
    if not path.exists():
        return
    with closing(sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)) as con:
        if con.execute("""
            SELECT 1 FROM sqlite_master WHERE type='table' AND name IN
            ('tracker_enrollment_schema','enrollment_authorizations','character_registrations')
        """).fetchone():
            raise ValueError("Versioned enrollment DB requires its separate enrollment API")


def init_test_db(path: Path) -> None:
    """For disposable test databases only, not for production migration."""
    _require_legacy_schema(path)
    with _db(path) as con:
        con.executescript("""
        CREATE TABLE IF NOT EXISTS characters (
          character_id TEXT NOT NULL UNIQUE DEFAULT (lower(hex(randomblob(12)))),
          name TEXT NOT NULL,
          realm TEXT NOT NULL,
          class_name TEXT,
          level INTEGER,
          updated_at TEXT,
          claimed_by TEXT,
          is_public INTEGER DEFAULT 1,
          PRIMARY KEY(name, realm)
        );
        CREATE TABLE IF NOT EXISTS claim_codes (
          code_hash TEXT PRIMARY KEY,
          discord_user_id TEXT NOT NULL,
          created_at TEXT NOT NULL,
          expires_at TEXT NOT NULL,
          used_at TEXT,
          claimed_name TEXT,
          claimed_realm TEXT
        );
        CREATE TABLE IF NOT EXISTS client_tokens (
          token_hash TEXT PRIMARY KEY,
          character_name TEXT NOT NULL,
          character_realm TEXT NOT NULL,
          created_at TEXT NOT NULL,
          revoked_at TEXT
        );
        """)


def create_handler(db_path: Path):
    """Create a standard-library HTTP handler bound only to a chosen test DB."""
    if not db_path.is_file():
        raise FileNotFoundError("Explicit test DB must already exist.")
    _require_legacy_schema(db_path)

    # In-process defense in depth for the localhost test receiver only.
    # Public ingress needs durable, identity-aware and proxy-level rate limiting.
    attempts = {}
    attempt_lock = threading.Lock()

    def limited(ip: str) -> bool:
        now = time.monotonic()
        with attempt_lock:
            # Avoid unbounded memory for this disposable test process.
            if len(attempts) > 1024:
                for old_ip in list(attempts):
                    if not attempts[old_ip] or now - attempts[old_ip][-1] > 60:
                        del attempts[old_ip]
            window = attempts.setdefault(ip, deque())
            while window and now - window[0] >= 60:
                window.popleft()
            if len(window) >= 30:
                return True
            window.append(now)
            return False

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, format, *args):
            # Avoid accidentally logging body, auth headers or claim codes.
            pass

        def reply(self, status: int, payload: dict):
            encoded = json.dumps(payload).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(encoded)))
            self.end_headers()
            self.wfile.write(encoded)

        def do_POST(self):
            if self.path not in ("/claim", "/character"):
                return self.reply(404, {"status": "not_found"})
            try:
                length = int(self.headers.get("Content-Length", "0"))
                if length <= 0 or length > 16_384:
                    return self.reply(400, {"status": "invalid_request"})
                payload = json.loads(self.rfile.read(length))
                if not isinstance(payload, dict):
                    return self.reply(400, {"status": "invalid_request"})
            except (ValueError, UnicodeDecodeError):
                return self.reply(400, {"status": "invalid_request"})

            if self.path == "/claim":
                if limited(self.client_address[0]):
                    return self.reply(429, {"status": "rate_limited"})
                return self.handle_claim(payload)

            auth = self.headers.get("Authorization", "")
            if not auth.startswith("Bearer "):
                return self.reply(401, {"status": "unauthorized"})
            bearer = auth[7:]
            if not bearer:
                return self.reply(401, {"status": "unauthorized"})
            return self.handle_character(bearer, payload)

        def handle_claim(self, data: dict):
            name, realm, code = (data.get(key) for key in ("name", "realm", "code"))
            if not all(_text(field) for field in (name, realm)) or not _text(code, 256):
                return self.reply(400, {"status": "invalid_request"})
            with _db(db_path) as con:
                con.execute("BEGIN IMMEDIATE")
                code_row = con.execute(
                    """SELECT discord_user_id, used_at, expires_at FROM claim_codes
                       WHERE code_hash = ?""", (digest(code),)
                ).fetchone()
                if code_row is None:
                    return self.reply(403, {"status": "invalid_claim"})
                if code_row["used_at"] is not None:
                    return self.reply(409, {"status": "claim_already_used"})
                try:
                    expiry = datetime.fromisoformat(code_row["expires_at"])
                    if expiry.tzinfo is None:
                        expiry = expiry.replace(tzinfo=timezone.utc)
                except (TypeError, ValueError):
                    return self.reply(403, {"status": "invalid_claim"})
                if datetime.now(timezone.utc) >= expiry:
                    return self.reply(403, {"status": "claim_expired"})
                character = con.execute(
                    "SELECT claimed_by FROM characters WHERE name=? AND realm=?",
                    (name, realm)
                ).fetchone()
                if character is not None and character["claimed_by"] is not None:
                    return self.reply(403, {"status": "already_claimed"})
                used = con.execute(
                    """UPDATE claim_codes SET used_at=CURRENT_TIMESTAMP,
                       claimed_name=?, claimed_realm=?
                       WHERE code_hash=? AND used_at IS NULL""",
                    (name, realm, digest(code))
                )
                if used.rowcount != 1:
                    return self.reply(403, {"status": "invalid_claim"})
                if character is None:
                    con.execute(
                        "INSERT INTO characters(name,realm,claimed_by) VALUES (?,?,?)",
                        (name, realm, code_row["discord_user_id"])
                    )
                else:
                    con.execute(
                        "UPDATE characters SET claimed_by=? WHERE name=? AND realm=? AND claimed_by IS NULL",
                        (code_row["discord_user_id"], name, realm)
                    )
                con.execute(
                    """UPDATE client_tokens SET revoked_at=CURRENT_TIMESTAMP
                       WHERE character_name=? AND character_realm=?
                       AND revoked_at IS NULL""",
                    (name, realm)
                )
                token = secrets.token_urlsafe(32)
                con.execute(
                    """INSERT INTO client_tokens
                       (token_hash,character_name,character_realm,created_at,revoked_at)
                       VALUES (?,?,?,?,NULL)""",
                    (digest(token), name, realm,
                     datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S"))
                )
            return self.reply(200, {"status": "claimed", "name": name,
                                    "realm": realm, "client_token": token})

        def handle_character(self, token: str, data: dict):
            name, realm = data.get("name"), data.get("realm")
            level = data.get("level")
            class_name = data.get("class", data.get("class_name"))
            if (not _text(name) or not _text(realm) or
                type(level) is not int or not 1 <= level <= 60 or
                not _text(class_name)):
                return self.reply(400, {"status": "invalid_request"})
            with _db(db_path) as con:
                bound = con.execute(
                    """SELECT character_name, character_realm FROM client_tokens
                       WHERE token_hash=? AND revoked_at IS NULL""",
                    (digest(token),)
                ).fetchone()
                if bound is None:
                    return self.reply(401, {"status": "unauthorized"})
                if (bound["character_name"] != name or
                        bound["character_realm"] != realm):
                    return self.reply(403, {"status": "wrong_character"})
                updated = con.execute(
                    """UPDATE characters SET level=?, class_name=?,
                       updated_at=CURRENT_TIMESTAMP
                       WHERE name=? AND realm=? AND claimed_by IS NOT NULL""",
                    (level, class_name, name, realm)
                )
                if updated.rowcount != 1:
                    return self.reply(403, {"status": "not_claimed"})
            return self.reply(200, {"status": "saved"})

    return Handler


def main():
    """Manual local-only test runner, never a production service."""
    db = os.environ.get("WOW_TEST_RECEIVER_DB", "")
    if not db:
        raise SystemExit("Set explicit WOW_TEST_RECEIVER_DB.")
    path = Path(db).resolve()
    if not path.is_file():
        raise SystemExit("Test DB does not exist; create synthetic DB explicitly.")
    port = int(os.environ.get("WOW_TEST_RECEIVER_PORT", "8768"))
    if not 1024 <= port <= 65535:
        raise SystemExit("Invalid test port.")
    server = ThreadingHTTPServer(("127.0.0.1", port), create_handler(path))
    print(f"Isolated test receiver listening on 127.0.0.1:{port}")
    server.serve_forever()


if __name__ == "__main__":
    main()
