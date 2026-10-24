"""Disposable Phase 1 self-declaration enrollment; no OAuth or membership checks.

The caller of issue_authorization is a trusted internal authentication adapter.
Constructing Principal does not authenticate anyone. Never expose issuance as HTTP.
"""
from __future__ import annotations

from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler
import json
from pathlib import Path
import secrets
import sqlite3

from receiver.isolated_receiver import digest, _text

VERSION = 1
MAX_ACTIVE = 5
SCHEMA = """
CREATE TABLE tracker_enrollment_schema (
    singleton INTEGER PRIMARY KEY CHECK(singleton=1),
    version INTEGER NOT NULL CHECK(version=1)
);
INSERT INTO tracker_enrollment_schema VALUES (1,1);
CREATE TABLE characters (
    character_id TEXT NOT NULL UNIQUE DEFAULT (lower(hex(randomblob(12)))),
    name TEXT NOT NULL, realm TEXT NOT NULL, class_name TEXT, level INTEGER,
    updated_at TEXT, claimed_by TEXT, is_public INTEGER DEFAULT 0,
    PRIMARY KEY(name,realm)
);
CREATE TABLE claim_codes (
    code_hash TEXT PRIMARY KEY, discord_user_id TEXT NOT NULL,
    created_at TEXT NOT NULL, expires_at TEXT NOT NULL, used_at TEXT,
    claimed_name TEXT, claimed_realm TEXT
);
CREATE TABLE client_tokens (
    token_hash TEXT PRIMARY KEY, character_name TEXT NOT NULL,
    character_realm TEXT NOT NULL, created_at TEXT NOT NULL, revoked_at TEXT
);
CREATE TABLE character_registrations (
    character_id TEXT PRIMARY KEY NOT NULL REFERENCES characters(character_id),
    original_owner TEXT NOT NULL CHECK(length(original_owner)>0),
    registered_at TEXT NOT NULL,
    unregistered_at TEXT,
    CHECK(unregistered_at IS NULL OR unregistered_at>=registered_at)
);
CREATE INDEX registration_owner ON character_registrations(original_owner,unregistered_at);
CREATE TRIGGER immutable_original_owner
BEFORE UPDATE OF original_owner ON character_registrations
WHEN NEW.original_owner != OLD.original_owner
BEGIN SELECT RAISE(ABORT,'Original owner is reserved'); END;
CREATE TRIGGER retain_registration_history BEFORE DELETE ON character_registrations
BEGIN SELECT RAISE(ABORT,'Registration history is retained'); END;
CREATE TABLE enrollment_authorizations (
    code_hash TEXT PRIMARY KEY NOT NULL,
    discord_user_id TEXT NOT NULL CHECK(length(discord_user_id)>0),
    guild_id TEXT NOT NULL CHECK(length(guild_id)>0),
    intended_name TEXT NOT NULL CHECK(length(intended_name) BETWEEN 1 AND 80),
    intended_realm TEXT NOT NULL CHECK(length(intended_realm) BETWEEN 1 AND 80),
    purpose TEXT NOT NULL CHECK(purpose='enroll'),
    session_reference TEXT NOT NULL CHECK(length(session_reference) BETWEEN 1 AND 256),
    created_at TEXT NOT NULL, expires_at TEXT NOT NULL,
    used_at TEXT,
    character_id TEXT REFERENCES characters(character_id),
    CHECK((used_at IS NULL AND character_id IS NULL) OR
          (used_at IS NOT NULL AND character_id IS NOT NULL))
);
"""

# Compare schema definitions too, so a version marker cannot bless partial tables.
def _signature(con):
    return sorted(tuple(row) for row in con.execute(
        "SELECT type,name,sql FROM sqlite_master WHERE name NOT LIKE 'sqlite_%'"
    ))


@contextmanager
def database(path):
    # mode=rw never creates or migrates an existing database.
    con = sqlite3.connect(Path(path).resolve().as_uri() + "?mode=rw", uri=True, timeout=5)
    con.row_factory = sqlite3.Row
    try:
        con.execute("PRAGMA foreign_keys=ON")
        with con:
            yield con
    finally:
        con.close()


def validate_schema(con):
    reference = sqlite3.connect(":memory:")
    try:
        reference.executescript(SCHEMA)
        expected = _signature(reference)
    finally:
        reference.close()
    if _signature(con) != expected:
        raise ValueError("Unsupported enrollment schema; no automatic migration")
    if [tuple(row) for row in con.execute(
        "SELECT singleton,version FROM tracker_enrollment_schema"
    )] != [(1, VERSION)]:
        raise ValueError("Unsupported enrollment schema version")


def init_enrollment_test_db(path: Path):
    """Create a NEW disposable DB only. Refuse every existing file, even empty."""
    path = Path(path)
    with path.open("xb"):
        pass
    with database(path) as con:
        con.executescript(SCHEMA)


@dataclass(frozen=True)
class Principal:
    """Trusted caller's identity facts, NOT a proof of authentication/membership."""
    discord_user_id: int
    guild_id: int


def issue_authorization(path, *, principal, name, realm, session_reference,
                        ttl_seconds=600):
    if (not isinstance(principal, Principal) or
        type(principal.discord_user_id) is not int or principal.discord_user_id <= 0 or
        type(principal.guild_id) is not int or principal.guild_id <= 0):
        raise ValueError("Trusted principal required")
    if not _text(name) or not _text(realm) or not _text(session_reference, 256):
        raise ValueError("Invalid character/session binding")
    if type(ttl_seconds) is not int or not 60 <= ttl_seconds <= 900:
        raise ValueError("Invalid code lifetime")
    code = secrets.token_urlsafe(32)
    now = datetime.now(timezone.utc)
    with database(path) as con:
        validate_schema(con)
        con.execute("""INSERT INTO enrollment_authorizations
            (code_hash,discord_user_id,guild_id,intended_name,intended_realm,
             purpose,session_reference,created_at,expires_at)
            VALUES (?,?,?,?,?,'enroll',?,?,?)""",
            (digest(code), str(principal.discord_user_id), str(principal.guild_id),
             name, realm, session_reference, now.isoformat(),
             (now + timedelta(seconds=ttl_seconds)).isoformat()))
    return code


def active_count(con, owner):
    # UNION deduplicates legacy ownership and new registration by character ID.
    # Historical inactive registration rows do not occupy active slots.
    return con.execute("""SELECT COUNT(*) FROM (
        SELECT c.character_id FROM characters c
        WHERE c.claimed_by=? AND NOT EXISTS (
            SELECT 1 FROM character_registrations r
            WHERE r.character_id=c.character_id AND r.unregistered_at IS NOT NULL)
        UNION
        SELECT character_id FROM character_registrations
        WHERE original_owner=? AND unregistered_at IS NULL
    )""", (owner, owner)).fetchone()[0]


def redeem(path, data, *, authorize=None):
    """Return (HTTP status, body). No request-supplied identity is authoritative."""
    if not isinstance(data, dict):
        return 400, {"status": "invalid_request"}
    name, realm, code, session = (data.get(k) for k in
                                  ("name", "realm", "code", "session_reference"))
    if (not _text(name) or not _text(realm) or not _text(code, 256) or
        not _text(session, 256)):
        return 400, {"status": "invalid_request"}
    with database(path) as con:
        con.execute("BEGIN IMMEDIATE")
        validate_schema(con)
        if authorize is not None:
            authorize()
        auth = con.execute(
            "SELECT * FROM enrollment_authorizations WHERE code_hash=?", (digest(code),)
        ).fetchone()
        if auth is None:
            return 403, {"status": "invalid_claim"}
        if auth["used_at"] is not None:
            return 409, {"status": "claim_already_used"}
        if auth["purpose"] != "enroll":
            return 403, {"status": "invalid_claim"}
        try:
            expires = datetime.fromisoformat(auth["expires_at"])
            if expires.tzinfo is None:
                raise ValueError("Timezone required")
        except (ValueError, TypeError):
            return 403, {"status": "invalid_claim"}
        now = datetime.now(timezone.utc)
        if now >= expires:
            return 403, {"status": "claim_expired"}
        if auth["intended_name"] != name or auth["intended_realm"] != realm:
            return 403, {"status": "claim_character_mismatch"}
        if auth["session_reference"] != session or data.get("purpose", "enroll") != "enroll":
            return 403, {"status": "invalid_claim"}
        char = con.execute(
            "SELECT * FROM characters WHERE name=? AND realm=?", (name, realm)
        ).fetchone()
        registration = None if char is None else con.execute(
            "SELECT * FROM character_registrations WHERE character_id=?",
            (char["character_id"],)
        ).fetchone()
        # Reservation survives future unregister. Re-enrollment is future work,
        # even for the original owner. No identity is ever reassigned here.
        if registration is not None or (char is not None and char["claimed_by"] is not None):
            return 403, {"status": "already_claimed"}
        owner = auth["discord_user_id"]
        if active_count(con, owner) >= MAX_ACTIVE:
            return 403, {"status": "character_limit_reached"}
        if char is None:
            con.execute(
                "INSERT INTO characters(name,realm,claimed_by,is_public) VALUES (?,?,?,0)",
                (name, realm, owner))
            cid = con.execute(
                "SELECT character_id FROM characters WHERE name=? AND realm=?", (name, realm)
            ).fetchone()[0]
        else:
            cid = char["character_id"]
            con.execute(
                "UPDATE characters SET claimed_by=?,is_public=0 WHERE character_id=?",
                (owner, cid))
        con.execute("""INSERT INTO character_registrations
            (character_id,original_owner,registered_at) VALUES (?,?,?)""",
            (cid, owner, now.isoformat()))
        con.execute("""UPDATE enrollment_authorizations SET used_at=?,character_id=?
            WHERE code_hash=? AND used_at IS NULL""", (now.isoformat(), cid, digest(code)))
        con.execute("""UPDATE client_tokens SET revoked_at=?
            WHERE character_name=? AND character_realm=? AND revoked_at IS NULL""",
            (now.isoformat(), name, realm))
        token = secrets.token_urlsafe(32)
        con.execute("""INSERT INTO client_tokens
            (token_hash,character_name,character_realm,created_at)
            VALUES (?,?,?,?)""", (digest(token), name, realm, now.isoformat()))
        if authorize is not None:
            authorize()  # Reject/roll back if external authorization aged out before commit.
    return 200, {"status": "claimed", "name": name, "realm": realm, "client_token": token}


def create_enrollment_handler(path):
    """Local synthetic /enroll ONLY; no generic /claim or server runner."""
    path = Path(path)
    with database(path) as con:
        validate_schema(con)

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, format, *args):
            pass

        def reply(self, status, body):
            encoded = json.dumps(body).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(encoded)))
            self.end_headers()
            self.wfile.write(encoded)

        def do_POST(self):
            if self.path != "/enroll":
                return self.reply(404, {"status": "not_found"})
            try:
                length = int(self.headers.get("Content-Length", "0"))
                if not 0 < length <= 16_384:
                    return self.reply(400, {"status": "invalid_request"})
                data = json.loads(self.rfile.read(length))
            except (ValueError, UnicodeDecodeError):
                return self.reply(400, {"status": "invalid_request"})
            try:
                status, body = redeem(path, data)
            except sqlite3.Error:
                status, body = 503, {"status": "temporarily_unavailable"}
            except ValueError:
                status, body = 503, {"status": "unsupported_schema"}
            # redeem has released its transaction before network writes.
            return self.reply(status, body)

    return Handler
