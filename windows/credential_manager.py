"""Windows Credential Manager, exact receiver/profile-scoped generic credentials.

Legacy DPAPI remains read-only fallback in the same explicitly selected profile.
No enumeration, cross-account migration or plaintext secret file is performed.
"""
import ctypes
import hashlib
import json
import os
from pathlib import Path

from credential_vault import load_vault

PREFIX = 'WoWForeverLevelTracker/v2/'
MAX_BLOB = 2560
NAMES = {'oauth_session.dpapi', 'oauth_characters.dpapi', 'receiver_settings.dpapi'}


def target(path):
    path = Path(path)
    if path.name not in NAMES:
        raise ValueError('Unknown product credential name')
    identity = os.path.normcase(str(path.absolute()))
    return PREFIX + hashlib.sha256(identity.encode('utf-8')).hexdigest()


class NativeCredentials:
    def __init__(self):
        if os.name != 'nt':
            raise RuntimeError('Windows Credential Manager required')
        from ctypes import wintypes as w
        class Credential(ctypes.Structure):
            _fields_ = [('Flags', w.DWORD), ('Type', w.DWORD), ('TargetName', w.LPWSTR),
                        ('Comment', w.LPWSTR), ('LastWritten', w.FILETIME),
                        ('CredentialBlobSize', w.DWORD), ('CredentialBlob', ctypes.POINTER(w.BYTE)),
                        ('Persist', w.DWORD), ('AttributeCount', w.DWORD), ('Attributes', ctypes.c_void_p),
                        ('TargetAlias', w.LPWSTR), ('UserName', w.LPWSTR)]
        self.Credential = Credential
        self.api = ctypes.WinDLL('Advapi32', use_last_error=True)
        self.api.CredWriteW.argtypes = [ctypes.POINTER(Credential), w.DWORD]
        self.api.CredWriteW.restype = w.BOOL
        self.api.CredReadW.argtypes = [w.LPCWSTR, w.DWORD, w.DWORD, ctypes.POINTER(ctypes.POINTER(Credential))]
        self.api.CredReadW.restype = w.BOOL
        self.api.CredDeleteW.argtypes = [w.LPCWSTR, w.DWORD, w.DWORD]
        self.api.CredDeleteW.restype = w.BOOL
        self.api.CredFree.argtypes = [ctypes.c_void_p]
        self.api.CredFree.restype = None

    def read(self, name):
        pointer = ctypes.POINTER(self.Credential)()
        if not self.api.CredReadW(name, 1, 0, ctypes.byref(pointer)):
            error = ctypes.get_last_error()
            if error == 1168:
                return None
            raise OSError('Credential Manager read failed')
        try:
            item = pointer.contents
            if item.Type != 1 or item.CredentialBlobSize > MAX_BLOB:
                raise ValueError('Invalid product credential')
            return ctypes.string_at(item.CredentialBlob, item.CredentialBlobSize)
        finally:
            self.api.CredFree(pointer)

    def write(self, name, payload):
        blob = (ctypes.c_ubyte * len(payload)).from_buffer_copy(payload)
        item = self.Credential()
        item.Type, item.Persist = 1, 2  # Generic; current user, local machine persistence.
        item.TargetName, item.UserName = name, 'WoWForeverLevelTracker'
        item.CredentialBlobSize, item.CredentialBlob = len(payload), blob
        if not self.api.CredWriteW(ctypes.byref(item), 0):
            raise OSError('Credential Manager write failed')

    def delete(self, name):
        if not self.api.CredDeleteW(name, 1, 0) and ctypes.get_last_error() != 1168:
            raise OSError('Credential Manager removal failed')


class CredentialStore:
    def __init__(self, backend=None):
        self.backend = backend

    def native(self):
        if self.backend is None:
            self.backend = NativeCredentials()
        return self.backend

    def load(self, path):
        name = target(path)
        raw = self.native().read(name)
        if raw is None:
            return load_vault(Path(path))  # Existing DPAPI file is never changed.
        if len(raw) > MAX_BLOB:
            raise ValueError('Credential exceeds size limit')
        value = json.loads(raw)
        self.validate(value)
        return value

    @staticmethod
    def validate(value):
        if not isinstance(value, dict) or any(not isinstance(k, str) or not isinstance(v, str)
                                              for k, v in value.items()):
            raise ValueError('Invalid credential mapping')

    def save(self, path, value):
        self.validate(value)
        name = target(path)
        raw = json.dumps(value, ensure_ascii=False, separators=(',', ':')).encode('utf-8')
        if len(raw) > MAX_BLOB:
            raise ValueError('Credential exceeds Windows size limit')
        # Save an empty mapping as a tombstone: deleting the entry would cause
        # fallback to an old DPAPI login/token on the next launch.
        self.native().write(name, raw)


STORE = CredentialStore()
