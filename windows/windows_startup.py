"""Per-user startup, containing only a verified installed EXE path."""
import ctypes
import hashlib
import os
from pathlib import Path
import subprocess
import sys
from product_version import INSTALLATION_ID, OWNER_MARKER
from wow_detection import ordinary_path

RUN_KEY = r'Software\Microsoft\Windows\CurrentVersion\Run'
VALUE = 'WoWForeverLevelTracker'
INSTALLER_MUTEX = r'Local\WoWForeverLevelTracker.SetupGuard'


class Startup:
    def __init__(self, executable=None, *, registry=None, install_root=None, arguments=(),
                 value_name=VALUE, qt_mode=False):
        if tuple(arguments) not in ((), ('--background',)):
            raise ValueError('Unsupported product startup arguments')
        self.arguments = tuple(arguments)
        if not isinstance(value_name, str) or not value_name or '\\' in value_name:
            raise ValueError('Invalid product startup value')
        self.value_name = value_name
        if type(qt_mode) is not bool:
            raise ValueError('Invalid startup migration mode')
        self.qt_mode = qt_mode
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
                value, kind = self.registry.QueryValueEx(key, self.value_name)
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
        if self.qt_mode and self._legacy_build7_startup_exists():
            raise ValueError('A legacy Build 7 startup entry exists; it was preserved')
        try:
            with self.registry.OpenKey(self.registry.HKEY_CURRENT_USER, RUN_KEY) as key:
                previous, kind = self.registry.QueryValueEx(key, self.value_name)
            owned_name = 'WoWForeverLevelTracker.exe' if self.value_name == VALUE else self.executable.name
            own = self.install_root / owned_name
            allowed = {self.command(), str(own), '"' + str(own) + '"',
                       str(own) + ' --background', '"' + str(own) + '" --background'}
            if self.qt_mode and self._owned_legacy_startup(previous, kind):
                allowed.add(previous)
            if kind != self.registry.REG_SZ or previous not in allowed:
                raise ValueError('Another installation owns the startup entry; it was preserved')
        except FileNotFoundError:
            pass
        with self.registry.CreateKey(self.registry.HKEY_CURRENT_USER, RUN_KEY) as key:
            self.registry.SetValueEx(key, self.value_name, 0, self.registry.REG_SZ, self.command())

    def _legacy_build7_startup_exists(self):
        if self.registry is None:
            return False
        try:
            with self.registry.OpenKey(self.registry.HKEY_CURRENT_USER, RUN_KEY) as key:
                self.registry.QueryValueEx(key, 'WoWForeverLevelTrackerBuild7')
            return True
        except FileNotFoundError:
            return False

    def _owned_legacy_startup(self, previous, kind):
        if kind != self.registry.REG_SZ:
            return False
        local_data = Path(os.environ.get('LOCALAPPDATA', str(Path.home())))
        legacy_root = local_data / 'Programs' / 'WoWForeverLevelTracker'
        legacy_exe = legacy_root / 'WoWForeverLevelTracker.exe'
        marker = legacy_root / OWNER_MARKER
        sums = legacy_root / 'SHA256SUMS.txt'
        if (not self.qt_mode or not ordinary_path(legacy_root) or
                not ordinary_path(marker) or not ordinary_path(legacy_exe) or
                not ordinary_path(sums) or not legacy_exe.is_file() or not sums.is_file()):
            return False
        try:
            if marker.read_bytes() != INSTALLATION_ID.encode('ascii'):
                return False
            expected = hashlib.sha256(legacy_exe.read_bytes()).hexdigest() + '  ' + legacy_exe.name
            if sums.read_text(encoding='ascii').splitlines() != [expected]:
                return False
        except (OSError, UnicodeError):
            return False
        commands = {str(legacy_exe), '"' + str(legacy_exe) + '"',
                    str(legacy_exe) + ' --background',
                    '"' + str(legacy_exe) + '" --background'}
        return previous in commands

    def disable(self):
        if self.registry is None:
            raise RuntimeError('Windows is required')
        try:
            access = self.registry.KEY_QUERY_VALUE | self.registry.KEY_SET_VALUE
            with self.registry.OpenKey(self.registry.HKEY_CURRENT_USER, RUN_KEY, 0, access) as key:
                value, kind = self.registry.QueryValueEx(key, self.value_name)
                if kind == self.registry.REG_SZ and value == self.command():
                    self.registry.DeleteValue(key, self.value_name)
        except FileNotFoundError:
            pass


class SingleInstance:
    """Windows kernel mutex, released by the OS even after a process crash."""
    def __init__(self, instance_name='WLT-GUI', installer_mutex=INSTALLER_MUTEX):
        if not isinstance(instance_name, str) or not instance_name or any(
                char not in 'abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-.'
                for char in instance_name):
            raise ValueError('Invalid single-instance identity')
        self.instance_name = instance_name
        if not isinstance(installer_mutex, str) or not installer_mutex.startswith('Local\\'):
            raise ValueError('Invalid installer guard identity')
        self.installer_mutex = installer_mutex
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
        ctypes.set_last_error(0)
        self.handle = self.kernel.CreateMutexW(None, False, 'Local\\' + self.instance_name + '-' + identity)
        if not self.handle:
            raise ctypes.WinError(ctypes.get_last_error())
        if ctypes.get_last_error() == 183:
            self.close()
            return False
        ctypes.set_last_error(0)
        self.installer_handle = self.kernel.CreateMutexW(None, False, self.installer_mutex)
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
