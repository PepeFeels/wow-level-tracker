"""Publish a PNG overview from the isolated OAuth staging database.

The first POST is deliberately one shot: an uncertain result requires manual
reconciliation instead of risking duplicate messages or exposing private rows.
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import re
import sqlite3
import urllib.error
import urllib.request

from panel.renderer import render_panel
from receiver import enrollment

CHANNEL_ID = "1566027274179055676"
SNOWFLAKE = re.compile(r"[0-9]{15,25}\Z")
MAX_CHARACTERS = 80
SAFE_DISCORD_MESSAGES = {
    "Invalid Form Body", "401: Unauthorized", "Missing Access",
    "Missing Permissions", "Unknown Channel", "Unknown Message",
    "You are being rate limited.",
}


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def public_characters(database_path: Path) -> list[dict]:
    """Open the existing schema read only and require an explicit public flag."""
    path = Path(database_path)
    if path.is_symlink() or not path.is_file():
        raise ValueError("Staging database must be an existing regular file")
    con = sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True, timeout=5)
    con.row_factory = sqlite3.Row
    try:
        enrollment.validate_schema(con)
        rows = con.execute("""
            SELECT c.name, c.class_name, c.level
            FROM characters AS c
            JOIN character_registrations AS r ON r.character_id=c.character_id
            WHERE c.is_public=1 AND r.unregistered_at IS NULL
              AND c.claimed_by=r.original_owner
            ORDER BY c.level DESC, c.name COLLATE NOCASE
        """).fetchall()
    finally:
        con.close()
    if len(rows) > MAX_CHARACTERS:
        raise ValueError("Too many public characters for one PNG")
    result = []
    for row in rows:
        name, klass, level = row["name"], row["class_name"], row["level"]
        if (not isinstance(name, str) or not name.strip()
                or not isinstance(klass, str) or not klass.strip()
                or type(level) is not int or not 1 <= level <= 60):
            raise ValueError("Invalid public character; refusing to publish partial panel")
        result.append({"name": name.strip(), "class": klass.strip(), "level": level})
    return result


def _state_path(state_dir: Path) -> Path:
    path = Path(state_dir)
    if path.is_symlink() or not path.is_dir():
        raise ValueError("Staging state directory must already exist")
    if os.name == "posix" and path.stat().st_mode & 0o077:
        raise ValueError("Staging state directory must have mode 0700")
    return path / "message.json"


def _read_state(path: Path) -> dict | None:
    if not path.exists():
        return None
    if path.is_symlink() or not path.is_file() or (os.name == "posix" and path.stat().st_mode & 0o077):
        raise ValueError("Unsafe staging message state")
    state = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(state, dict) or state.get("channel_id") != CHANNEL_ID:
        raise ValueError("Invalid staging message state")
    if state.get("status") == "pending" and set(state) == {"channel_id", "status"}:
        raise RuntimeError("First post needs manual reconciliation; no automatic retry")
    if (state.get("status") != "ready" or set(state) != {"channel_id", "status", "message_id"}
            or not isinstance(state.get("message_id"), str)
            or not SNOWFLAKE.fullmatch(state["message_id"])):
        raise ValueError("Invalid staging message state")
    return state


def _write_state(path: Path, state: dict) -> None:
    encoded = (json.dumps(state, sort_keys=True) + "\n").encode("utf-8")
    temporary = path.with_name("message.json.tmp")
    if temporary.exists() or temporary.is_symlink():
        raise ValueError("Unexpected staging state temporary file")
    fd = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(encoded)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
    finally:
        if temporary.exists():
            temporary.unlink()


def _multipart(image: bytes) -> tuple[bytes, str]:
    boundary = "wlt-staging-panel-boundary"
    payload = {
        "content": "WoW Forever Level Tracker · Staging",
        "embeds": [{"image": {"url": "attachment://panel.png"}}],
        "attachments": [{"id": 0, "filename": "panel.png"}],
        "allowed_mentions": {"parse": []},
    }
    body = (
        f"--{boundary}\r\nContent-Disposition: form-data; name=\"payload_json\"\r\n"
        "Content-Type: application/json\r\n\r\n"
    ).encode() + json.dumps(payload, ensure_ascii=False).encode() + (
        f"\r\n--{boundary}\r\nContent-Disposition: form-data; name=\"files[0]\"; "
        "filename=\"panel.png\"\r\nContent-Type: image/png\r\n\r\n"
    ).encode() + image + f"\r\n--{boundary}--\r\n".encode()
    return body, f"multipart/form-data; boundary={boundary}"


def _http_diagnostic(error: urllib.error.HTTPError) -> str:
    """Use only bounded, recognized Discord fields; never expose response text."""
    status = error.code if type(error.code) is int else "unknown"
    diagnostic = f"HTTP {status}"
    try:
        data = json.loads(error.read(4096))
    except (OSError, ValueError, TypeError):
        return diagnostic
    if not isinstance(data, dict):
        return diagnostic
    code = data.get("code")
    if type(code) is int and 0 <= code <= 9999999:
        diagnostic += f", Discord code {code}"
    message = data.get("message")
    if isinstance(message, str) and message in SAFE_DISCORD_MESSAGES:
        diagnostic += f", {message}"
    return diagnostic


def _send(token: str, image: bytes, message_id: str | None) -> str:
    if not token or any(c.isspace() for c in token):
        raise ValueError("Invalid bot credential")
    url = f"https://discord.com/api/v10/channels/{CHANNEL_ID}/messages"
    if message_id is not None:
        url += f"/{message_id}"
    body, content_type = _multipart(image)
    request = urllib.request.Request(
        url, data=body, method="PATCH" if message_id else "POST",
        headers={"Authorization": "Bot " + token, "Content-Type": content_type,
                 "Accept": "application/json", "User-Agent": "WoWLevelTracker-Staging/0.2.0"},
    )
    operation = "PATCH" if message_id else "POST"
    try:
        with urllib.request.build_opener(NoRedirect()).open(request, timeout=15) as response:
            if response.status not in (200, 201):
                raise RuntimeError(f"Discord {operation} outcome uncertain: HTTP {response.status}; inspect channel manually")
            reply = json.loads(response.read(65537))
    except urllib.error.HTTPError as exc:
        diagnostic = _http_diagnostic(exc)
        category = "HTTP rejection" if 400 <= exc.code < 500 else "outcome uncertain after HTTP response"
        raise RuntimeError(f"Discord {operation} {category}: {diagnostic}; inspect channel manually") from None
    except (urllib.error.URLError, OSError) as exc:
        raise RuntimeError(f"Discord {operation} network failure; outcome uncertain, inspect channel manually") from None
    except ValueError:
        raise RuntimeError(f"Discord {operation} response invalid; outcome uncertain, inspect channel manually") from None
    if (not isinstance(reply, dict) or reply.get("channel_id") != CHANNEL_ID
            or not isinstance(reply.get("id"), str) or not SNOWFLAKE.fullmatch(reply["id"])
            or (message_id is not None and reply["id"] != message_id)):
        raise RuntimeError(f"Discord {operation} returned an unexpected message; outcome uncertain, inspect channel manually")
    return reply["id"]


def run(database_path: Path, state_dir: Path, credential_path: Path) -> tuple[int, str]:
    state_path = _state_path(state_dir)
    state = _read_state(state_path)
    credential = Path(credential_path)
    if credential.is_symlink() or not credential.is_file():
        raise ValueError("Bot credential must be a regular file")
    token = credential.read_text(encoding="ascii")
    characters = public_characters(database_path)
    owners = ([{"discord_user_id": "staging", "display_name": "Staging characters",
                "characters": characters}] if characters else [])
    image_path = Path(state_dir) / "panel.png"
    if image_path.is_symlink():
        raise ValueError("Staging panel image must not be a symlink")
    render_panel(owners, output_path=image_path)
    message_id = state["message_id"] if state else None
    if state is None:
        _write_state(state_path, {"channel_id": CHANNEL_ID, "status": "pending"})
    confirmed = _send(token, image_path.read_bytes(), message_id)
    if state is None:
        _write_state(state_path, {"channel_id": CHANNEL_ID, "status": "ready", "message_id": confirmed})
    return len(characters), confirmed


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database", type=Path, required=True)
    parser.add_argument("--state-dir", type=Path, required=True)
    args = parser.parse_args()
    credentials = os.environ.get("CREDENTIALS_DIRECTORY")
    if not credentials:
        parser.error("CREDENTIALS_DIRECTORY is required")
    try:
        count, _ = run(args.database, args.state_dir, Path(credentials) / "membership-bot-token")
    except (OSError, ValueError, RuntimeError, sqlite3.Error) as exc:
        raise SystemExit(f"Staging panel stopped: {exc}") from None
    print(f"Staging panel updated with {count} public characters")


if __name__ == "__main__":
    main()
