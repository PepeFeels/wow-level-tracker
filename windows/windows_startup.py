"""Per-user startup, containing only a verified installed EXE path."""
import ctypes
import hashlib
import os
from pathlib import Path
import subprocess
import sys

RUN_KEY = r'Software\Microsoft\Windows\CurrentVersion\Run'
VALUE = 'WoWForeverLevelTracker'
INSTALLER_MUTEX = r'Local\WoWForeverLevelTracker.SetupGuard'


class Startup:
    def __init__(self, executable=None, *, registry=None, install_root=None, arguments=()):
        if tuple(arguments) not in ((), ('--background',)):
            raise ValueError('Unsupported product startup arguments')
        self.arguments = tuple(arguments)
        self.executable = Path(executable or sys.executable).resolve()
        self.install_root = Path(install_root or Path(os.environ.get('LOCALAPPDATA', str(Path.home()))) / 'Programs' / VALUE).resolve()
        if registry is None and os.name == 'nt':
            import winreg
            registry = winreg
        self.registry = registry

    def command(self):
        return subprocess.list2cmdline([str(self.executable), *self.arguments])

    def enabled(self):
        if self.registry is None:
            return False
        try:
            with self.registry.OpenKey(self.registry.HKEY_CURRENT_USER, RUN_KEY) as key:
                value, kind = self.registry.QueryValueEx(key, VALUE)
                return kind == self.registry.REG_SZ and value == self.command() and self.executable.is_file()
        except FileNotFoundError:
            return False

    def enable(self):
        if self.registry is None:
            raise RuntimeError('Windows is required')
        if not self.executable.is_relative_to(self.install_root) or self.executable.suffix.lower() != '.exe':
            raise ValueError('Install the verified EXE under LOCALAPPDATA\\Programs\\WoWForeverLevelTracker first')
        if not self.executable.is_file():
            raise ValueError('Installed EXE is missing')
        sums = self.executable.with_name('SHA256SUMS.txt').read_text(encoding='ascii').splitlines()
        expected = hashlib.sha256(self.executable.read_bytes()).hexdigest() + '  ' + self.executable.name
        if expected not in sums:
            raise ValueError('Installed EXE checksum does not match SHA256SUMS.txt')
        try:
            with self.registry.OpenKey(self.registry.HKEY_CURRENT_USER, RUN_KEY) as key:
                previous, kind = self.registry.QueryValueEx(key, VALUE)
            own = self.install_root / 'WoWForeverLevelTracker.exe'
            allowed = {self.command(), str(own), '"' + str(own) + '"',
                       str(own) + ' --background', '"' + str(own) + '" --background'}
            if kind != self.registry.REG_SZ or previous not in allowed:
                raise ValueError('Another installation owns the startup entry; it was preserved')
        except FileNotFoundError:
            pass
        with self.registry.CreateKey(self.registry.HKEY_CURRENT_USER, RUN_KEY) as key:
            self.registry.SetValueEx(key, VALUE, 0, self.registry.REG_SZ, self.command())

    def disable(self):
        if self.registry is None:
            raise RuntimeError('Windows is required')
        try:
            access = self.registry.KEY_QUERY_VALUE | self.registry.KEY_SET_VALUE
            with self.registry.OpenKey(self.registry.HKEY_CURRENT_USER, RUN_KEY, 0, access) as key:
                value, kind = self.registry.QueryValueEx(key, VALUE)
                if kind == self.registry.REG_SZ and value == self.command():
                    self.registry.DeleteValue(key, VALUE)
        except FileNotFoundError:
            pass


class SingleInstance:
    """Windows kernel mutex, released by the OS even after a process crash."""
    def __init__(self):
        self.handle = None
        self.installer_handle = None

    def acquire(self):
        if os.name != 'nt':
            return True
        from ctypes import wintypes
        self.kernel = ctypes.WinDLL('kernel32', use_last_error=True)
        self.kernel.CreateMutexW.argtypes = [ctypes.c_void_p, wintypes.BOOL, wintypes.LPCWSTR]
        self.kernel.CreateMutexW.restype = wintypes.HANDLE
        self.kernel.CloseHandle.argtypes = [wintypes.HANDLE]
        self.kernel.CloseHandle.restype = wintypes.BOOL
        # Local namespace: one GUI per Windows login session and user profile.
        identity = hashlib.sha256(str(Path(os.environ['LOCALAPPDATA']).resolve()).casefold().encode()).hexdigest()
        self.handle = self.kernel.CreateMutexW(None, False, 'Local\\WLT-GUI-' + identity)
        if not self.handle:
            raise ctypes.WinError(ctypes.get_last_error())
        if ctypes.get_last_error() == 183:
            self.close()
            return False
        self.installer_handle = self.kernel.CreateMutexW(None, False, INSTALLER_MUTEX)
        error = ctypes.get_last_error()
        if not self.installer_handle:
            self.close()
            raise ctypes.WinError(error)
        if error == 183:
            self.close()
            return False
        return True

    def close(self):
        if self.installer_handle:
            self.kernel.CloseHandle(self.installer_handle)
            self.installer_handle = None
        if self.handle:
            self.kernel.CloseHandle(self.handle)
            self.handle = None
