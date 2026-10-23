"""Fail-closed single-guild authorization for a future Discord claim command.

Call from an authenticated Discord interaction before creating a claim code.
No network calls or bot integration are performed here.
"""
from __future__ import annotations

ALLOWED_GUILD_ID = 1549012880215638086


def may_issue_claim(*, guild_id: int | None, user_id: int | None,
                    member_verified: bool, membership_check_failed: bool = False) -> bool:
    """Allow only a Discord-verified member in the configured guild.

    member_verified must be obtained from trusted Discord interaction/member
    context or a successful Discord membership lookup, never user input.
    """
    return (
        type(guild_id) is int
        and guild_id == ALLOWED_GUILD_ID
        and type(user_id) is int
        and user_id > 0
        and member_verified is True
        and membership_check_failed is False
    )
