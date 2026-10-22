"""Candidate per-character token client. Not installed or deployed.

Only run against an explicitly configured test API during migration testing.
Never prints claim codes, shared tokens, or client tokens.
"""
from __future__ import annotations

import json
import os
import re
import urllib.error
import urllib.request
from pathlib import Path

from install_selection import resolve_from_environment

MAX_TEXT = 80
CONFIG_DIR = Path(os.environ.get(
    "WOW_LEVEL_TRACKER_CONFIG_DIR",
    str(Path(os.environ.get("LOCALAPPDATA", str(Path.home() / "AppData" / "Local"))) / "WoWLevelTracker"),
))
ENV_PATH = Path(os.environ.get("WOW_LEVEL_TRACKER_ENV_PATH", str(CONFIG_DIR / "server.env")))
TOKEN_PATH = Path(os.environ.get("WOW_LEVEL_TRACKER_TOKEN_PATH", str(CONFIG_DIR / "client_tokens.json")))


def api_base() -> str:
    # No production default: require an explicit endpoint for this candidate.
    value = os.environ.get("WOW_LEVEL_TRACKER_API_BASE", "").strip().rstrip("/")
    if not value or not (value.startswith("http://127.0.0.1:") or
                         value.startswith("http://localhost:") or
                         value.startswith("https://")):
        raise SystemExit(
            "Set WOW_LEVEL_TRACKER_API_BASE explicitly to the intended test API. "
            "Only local HTTP or HTTPS URLs are supported."
        )
    return value


def string_field(block: str, name: str) -> str | None:
    match = re.search(
        r'\["' + re.escape(name) + r'"\]\s*=\s*("(?:\\.|[^"\\])*")',
        block,
    )
    if not match:
        return None
    try:
        return json.loads(match.group(1))
    except (ValueError, TypeError):
        return None


def parse_characters(text: str) -> list[dict]:
    """Extract complete flat character entries from WoW's SavedVariables."""
    found = {}
    for block in re.findall(r'\["[^"]+"\]\s*=\s*\{([^{}]*)\}', text, re.DOTALL):
        fields = {}
        for name in ("name", "realm", "class"):
            fields[name] = string_field(block, name)
        level_match = re.search(r'\["level"\]\s*=\s*(\d+)', block)
        if level_match:
            fields["level"] = int(level_match.group(1))
        if (
            all(isinstance(fields.get(k), str) and 1 <= len(fields[k]) <= MAX_TEXT
                for k in ("name", "realm", "class"))
            and isinstance(fields.get("level"), int)
            and 1 <= fields["level"] <= 60
        ):
            found.setdefault(token_key(fields["name"], fields["realm"]), fields)
    return list(found.values())


def parse_claims(text: str) -> list[dict]:
    """Parse flat claim entries; do not display their code values."""
    claims = []
    pattern = r'\["([^"]+)"\]\s*=\s*\{([^{}]*\["code"\][^{}]*)\}'
    for match in re.finditer(pattern, text, re.DOTALL):
        key, block = match.groups()
        code = string_field(block, "code")
        if not code or "-" not in key:
            continue
        realm, name = key.rsplit("-", 1)
        if name and realm:
            claims.append({"code": code, "name": name, "realm": realm})
    return claims


def token_key(name: str, realm: str) -> str:
    return name + "|" + realm


def shared_token(path: Path) -> str:
    if not path.is_file():
        raise SystemExit("Missing server.env. No requests sent.")
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        if line.strip().startswith("API_TOKEN="):
            token = line.split("=", 1)[1].strip()
            if token:
                return token
    raise SystemExit("API_TOKEN not found in server.env. No requests sent.")


def load_tokens(path: Path) -> dict[str, str]:
    if not path.exists():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise SystemExit("Cannot read individual tokens. No requests sent.") from exc
    if not isinstance(data, dict) or any(
        not isinstance(k, str) or not isinstance(v, str)
        for k, v in data.items()
    ):
        raise SystemExit("Individual token file format invalid. No requests sent.")
    return data


def save_tokens(path: Path, tokens: dict[str, str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(tokens, ensure_ascii=False, indent=2), encoding="utf-8")
    try:
        os.chmod(temporary, 0o600)
    except OSError:
        pass
    temporary.replace(path)


def post_json(base: str, route: str, token: str, payload: dict) -> tuple[int, dict]:
    request = urllib.request.Request(
        base + route,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json", "Authorization": "Bearer " + token},
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=8) as response:
        try:
            body = json.loads(response.read().decode("utf-8"))
        except (UnicodeDecodeError, ValueError):
            body = {}
        return response.status, body if isinstance(body, dict) else {}


def process(
    text: str, *,
    shared: str,
    tokens: dict[str, str],
    endpoint: str,
    token_path: Path,
    sender=post_json,
) -> dict[str, int]:
    """Claims use shared token; character updates use only bound client tokens."""
    characters = parse_characters(text)
    by_key = {token_key(c["name"], c["realm"]): c for c in characters}
    if not characters:
        raise SystemExit("No complete character records. No requests sent.")

    metrics = {"characters": len(characters), "claimed": 0, "sent": 0,
               "skipped": 0, "failed": 0}
    for claim in parse_claims(text):
        key = token_key(claim["name"], claim["realm"])
        character = by_key.get(key)
        if character is None or tokens.get(key):
            continue
        payload = {**character, "code": claim["code"]}
        try:
            status, body = sender(endpoint, "/claim", shared, payload)
            new_token = body.get("client_token")
            if status != 200 or body.get("status") != "claimed" or not isinstance(new_token, str) or not new_token:
                metrics["failed"] += 1
                continue
            # Save first, then proceed with level update.
            tokens[key] = new_token
            save_tokens(token_path, tokens)
            metrics["claimed"] += 1
        except (OSError, urllib.error.URLError, ValueError):
            metrics["failed"] += 1

    for character in characters:
        token = tokens.get(token_key(character["name"], character["realm"]))
        if not token:
            metrics["skipped"] += 1
            continue
        try:
            status, body = sender(endpoint, "/character", token, character)
            if status == 200 and body.get("status") == "saved":
                metrics["sent"] += 1
            else:
                metrics["failed"] += 1
        except (OSError, urllib.error.URLError, ValueError):
            metrics["failed"] += 1

    return metrics


def main() -> None:
    # Confirm path and configuration before any request.
    selected = resolve_from_environment()
    endpoint = api_base()
    data = selected.read_text(encoding="utf-8-sig")
    shared = shared_token(ENV_PATH)
    tokens = load_tokens(TOKEN_PATH)
    results = process(data, shared=shared, tokens=tokens, endpoint=endpoint, token_path=TOKEN_PATH)
    print("Selected SavedVariables file:", selected)
    print("Result counts (no tokens or claim codes):", results)
    if results["failed"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
