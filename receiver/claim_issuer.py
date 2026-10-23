"""Discord-side claim-code issuance service for isolated staging.

Integrate only with an authenticated Discord slash-command handler.
Never accept guild_id, user_id or member_verified from a Discord message body.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from pathlib import Path
import secrets

from receiver.guild_access import may_issue_claim
from receiver.isolated_receiver import _db, digest


class GuildAccessDenied(PermissionError):
    pass


def issue_claim_code(
    db_path: Path, *, guild_id: int | None, user_id: int | None,
    member_verified: bool, membership_check_failed: bool = False,
    ttl_seconds: int = 600,
) -> str:
    """Return code to the requesting member only; store its hash in test DB."""
    if not may_issue_claim(
        guild_id=guild_id, user_id=user_id, member_verified=member_verified,
        membership_check_failed=membership_check_failed
    ):
        raise GuildAccessDenied("Discord guild membership not verified")
    if type(ttl_seconds) is not int or not 60 <= ttl_seconds <= 900:
        raise ValueError("Invalid code lifetime")
    code = secrets.token_urlsafe(32)
    now = datetime.now(timezone.utc)
    with _db(Path(db_path)) as con:
        con.execute(
            """INSERT INTO claim_codes
               (code_hash, discord_user_id, created_at, expires_at)
               VALUES (?, ?, ?, ?)""",
            (digest(code), str(user_id), now.isoformat(),
             (now + timedelta(seconds=ttl_seconds)).isoformat())
        )
    return code
