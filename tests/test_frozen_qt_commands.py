"""Native frozen Qt command gate; never runs without an explicit built EXE."""
import ctypes
import os
from pathlib import Path
import subprocess
import tempfile
import time
import unittest

@unittest.skipUnless(os.name == 'nt' and os.environ.get('WLT_TEST_QT_EXE'),
                     'Actual native Windows Qt EXE must be supplied')
class FrozenQtCommands(unittest.TestCase):
    def setUp(self):
        self.exe = Path(os.environ['WLT_TEST_QT_EXE']).resolve()
        self.assertTrue(self.exe.is_file())
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.local = Path(self.temp.name) / 'LocalAppData'
        self.local.mkdir()
        self.environment = {**os.environ, 'LOCALAPPDATA': str(self.local)}

    def test_version(self):
        from product_version import DEVELOPMENT_VERSION
        result = subprocess.run([str(self.exe), '--version'], env=self.environment,
                                capture_output=True, text=True, timeout=60)
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stdout.strip(), DEVELOPMENT_VERSION)
        self.assertFalse((self.local / 'WoWForeverLevelTracker').exists())

    def test_offline_ui(self):
        result = subprocess.run([str(self.exe), '--check-ui'], env=self.environment,
                                capture_output=True, text=True, timeout=120)
        self.assertEqual(result.returncode, 0)
        self.assertFalse((self.local / 'WoWForeverLevelTracker').exists())

    def test_offline_timezone(self):
        environment = {**self.environment, 'PYTHONTZPATH': ''}
        result = subprocess.run([str(self.exe), '--check-timezone'], env=environment,
                                capture_output=True, text=True, timeout=60)
        self.assertEqual(result.returncode, 0)
        self.assertFalse((self.local / 'WoWForeverLevelTracker').exists())

    @staticmethod
    def visible_windows(executable):
        user32 = ctypes.WinDLL('user32', use_last_error=True)
        kernel32 = ctypes.WinDLL('kernel32', use_last_error=True)
        user32.GetWindowThreadProcessId.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_ulong)]
        user32.GetWindowThreadProcessId.restype = ctypes.c_ulong
        user32.IsWindowVisible.argtypes = [ctypes.c_void_p]
        user32.IsWindowVisible.restype = ctypes.c_bool
        user32.GetWindowTextLengthW.argtypes = [ctypes.c_void_p]
        user32.GetWindowTextLengthW.restype = ctypes.c_int
        user32.GetWindowTextW.argtypes = [ctypes.c_void_p, ctypes.c_wchar_p, ctypes.c_int]
        user32.GetWindowTextW.restype = ctypes.c_int
        kernel32.OpenProcess.argtypes = [ctypes.c_ulong, ctypes.c_bool, ctypes.c_ulong]
        kernel32.OpenProcess.restype = ctypes.c_void_p
        kernel32.QueryFullProcessImageNameW.argtypes = [ctypes.c_void_p, ctypes.c_ulong,
                                                        ctypes.c_wchar_p, ctypes.POINTER(ctypes.c_ulong)]
        kernel32.QueryFullProcessImageNameW.restype = ctypes.c_bool
        kernel32.CloseHandle.argtypes = [ctypes.c_void_p]
        windows = []
        callback_type = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)
        def visit(hwnd, _):
            owner = ctypes.c_ulong()
            user32.GetWindowThreadProcessId(hwnd, ctypes.byref(owner))
            if user32.IsWindowVisible(hwnd):
                handle = kernel32.OpenProcess(0x1000, False, owner.value)
                if handle:
                    try:
                        length = ctypes.c_ulong(32768)
                        path = ctypes.create_unicode_buffer(length.value)
                        if (kernel32.QueryFullProcessImageNameW(handle, 0, path, ctypes.byref(length))
                                and os.path.normcase(path.value) == os.path.normcase(str(executable))):
                            title = ctypes.create_unicode_buffer(user32.GetWindowTextLengthW(hwnd) + 1)
                            user32.GetWindowTextW(hwnd, title, len(title))
                            windows.append((title.value, hwnd))
                    finally:
                        kernel32.CloseHandle(handle)
            return True
        user32.EnumWindows.argtypes = [callback_type, ctypes.c_void_p]
        user32.EnumWindows.restype = ctypes.c_bool
        user32.EnumWindows(callback_type(visit), 0)
        return windows

    def assert_command_window(self, command, title):
        process = subprocess.Popen([str(self.exe), command], env=self.environment,
                                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try:
            deadline = time.monotonic() + 45
            matched = None
            while time.monotonic() < deadline:
                self.assertIsNone(process.poll(), f'{command} exited before its window appeared')
                matched = next((hwnd for value, hwnd in self.visible_windows(self.exe)
                                if title in value), None)
                if matched is not None:
                    break
                time.sleep(0.2)
            else:
                self.fail(f'{command} did not show its expected native Qt window')
            if command == '--uninstall-options':
                user32 = ctypes.WinDLL('user32', use_last_error=True)
                user32.PostMessageW.argtypes = [ctypes.c_void_p, ctypes.c_ulong,
                                                ctypes.c_void_p, ctypes.c_void_p]
                user32.PostMessageW.restype = ctypes.c_bool
                self.assertTrue(user32.PostMessageW(matched, 0x0010, None, None))  # WM_CLOSE
                self.assertEqual(process.wait(timeout=15), 1)
        finally:
            if process.poll() is None:
                # PyInstaller onefile may run the UI in a child of the bootloader.
                subprocess.run(['taskkill', '/PID', str(process.pid), '/T', '/F'],
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                               timeout=15, check=False)
            process.wait(timeout=15)
        self.assertFalse((self.local / 'WoWForeverLevelTracker').exists())
        self.assertFalse((self.local / 'WoWForeverLevelTracker-Staging').exists())

    def test_onboard_opens_without_profile_write(self):
        self.assert_command_window('--onboard', "Pepe's Level Tracker")

    def test_uninstall_cancel(self):
        self.assert_command_window('--uninstall-options', 'uninstall options')
