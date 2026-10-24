"""Windows-only DPAPI credential vault for the tracker candidate.

This module is not a complete authentication flow. It protects local per-character
bearer tokens for the current Windows user and deliberately refuses plaintext files.
"""
from __future__ import annotations

import base64
import json
import os
import tempfile
from pathlib import Path

MAGIC = "WLT-DPAPI-v1:"


def _crypt(data: bytes, *, decrypt: bool) -> bytes:
    if os.name != "nt":
        raise RuntimeError("DPAPI storage requires Windows")
    import ctypes
    from ctypes import wintypes

    class DATA_BLOB(ctypes.Structure):
        _fields_ = [("cbData", wintypes.DWORD), ("pbData", ctypes.POINTER(ctypes.c_byte))]

    def blob(value: bytes):
        buffer = ctypes.create_string_buffer(value)
        return DATA_BLOB(len(value), ctypes.cast(buffer, ctypes.POINTER(ctypes.c_byte))), buffer

    source, keepalive = blob(data)
    destination = DATA_BLOB()
    crypt32 = ctypes.WinDLL("crypt32", use_last_error=True)
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    crypt32.CryptProtectData.argtypes = [ctypes.POINTER(DATA_BLOB), wintypes.LPCWSTR,
        ctypes.POINTER(DATA_BLOB), ctypes.c_void_p, ctypes.c_void_p,
        wintypes.DWORD, ctypes.POINTER(DATA_BLOB)]
    crypt32.CryptUnprotectData.argtypes = [ctypes.POINTER(DATA_BLOB),
        ctypes.POINTER(wintypes.LPWSTR), ctypes.POINTER(DATA_BLOB),
        ctypes.c_void_p, ctypes.c_void_p, wintypes.DWORD, ctypes.POINTER(DATA_BLOB)]
    crypt32.CryptProtectData.restype = wintypes.BOOL
    crypt32.CryptUnprotectData.restype = wintypes.BOOL
    kernel32.LocalFree.argtypes = [ctypes.c_void_p]
    kernel32.LocalFree.restype = ctypes.c_void_p
    # UI_FORBIDDEN prevents credential prompts in the background agent.
    flags = 0x1
    if decrypt:
        description = wintypes.LPWSTR()
        ok = crypt32.CryptUnprotectData(ctypes.byref(source), ctypes.byref(description),
            None, None, None, flags, ctypes.byref(destination))
        if description:
            kernel32.LocalFree(ctypes.cast(description, ctypes.c_void_p))
    else:
        ok = crypt32.CryptProtectData(ctypes.byref(source), "WoW Level Tracker",
            None, None, None, flags, ctypes.byref(destination))
    if not ok:
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        return ctypes.string_at(destination.pbData, destination.cbData)
    finally:
        kernel32.LocalFree(ctypes.cast(destination.pbData, ctypes.c_void_p))


def save_vault(path: Path, tokens: dict[str, str]) -> None:
    if not isinstance(tokens, dict) or any(
        not isinstance(k, str) or not isinstance(v, str) for k, v in tokens.items()
    ):
        raise ValueError("Invalid credential mapping")
    payload = MAGIC + base64.b64encode(
        _crypt(json.dumps(tokens, ensure_ascii=False).encode("utf-8"), decrypt=False)
    ).decode("ascii")
    path.parent.mkdir(parents=True, exist_ok=True)
    descriptor, temporary = tempfile.mkstemp(prefix=path.name + ".", suffix=".tmp", dir=path.parent)
    tmp = Path(temporary)
    try:
        with os.fdopen(descriptor, "w", encoding="ascii") as stream:
            stream.write(payload)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)


def load_vault(path: Path) -> dict[str, str]:
    if not path.exists():
        return {}
    with path.open("rb") as stream:
        raw = stream.read(1_048_577)
    if len(raw) > 1_048_576:
        raise ValueError("Credential file exceeds size limit")
    data = raw.decode("ascii")
    if not data.startswith(MAGIC):
        raise ValueError("Plaintext or unknown token file refused; manual migration required")
    result = json.loads(_crypt(base64.b64decode(data[len(MAGIC):], validate=True),
                               decrypt=True).decode("utf-8"))
    if not isinstance(result, dict) or any(
        not isinstance(k, str) or not isinstance(v, str) for k, v in result.items()
    ):
        raise ValueError("Invalid credential mapping")
    return result
