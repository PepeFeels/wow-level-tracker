"""Per-user Win32 tray icon. No external packages, shell commands or threads."""
import ctypes
import hashlib
import os
from pathlib import Path
import queue

STATES = {'active': (67, 171, 102), 'waiting': (233, 199, 128),
          'syncing': (80, 148, 231), 'error': (218, 79, 79), 'disabled': (141, 149, 160)}


def class_name():
    profile = str(Path(os.environ.get('LOCALAPPDATA', str(Path.home()))).absolute()).casefold()
    return 'WLT.Immersive.Tray.' + hashlib.sha256(profile.encode()).hexdigest()[:24]


def request_open():
    if os.name != 'nt':
        return False
    from ctypes import wintypes as w
    user = ctypes.WinDLL('user32', use_last_error=True)
    user.FindWindowW.argtypes = [w.LPCWSTR, w.LPCWSTR]
    user.FindWindowW.restype = w.HWND
    user.PostMessageW.argtypes = [w.HWND, w.UINT, w.WPARAM, w.LPARAM]
    user.PostMessageW.restype = w.BOOL
    hwnd = user.FindWindowW(class_name(), None)
    return bool(hwnd and user.PostMessageW(hwnd, 0x8002, 0, 0))


class TrayIcon:
    def __init__(self):
        if os.name != 'nt':
            raise RuntimeError('Windows tray required')
        from ctypes import wintypes as w
        self.events = queue.Queue()
        self.state, self.hwnd, self.icon, self.registered = None, None, None, False
        self.user = ctypes.WinDLL('user32', use_last_error=True)
        self.shell = ctypes.WinDLL('shell32', use_last_error=True)
        self.kernel = ctypes.WinDLL('kernel32', use_last_error=True)
        self.callback_type = ctypes.WINFUNCTYPE(ctypes.c_ssize_t, w.HWND, w.UINT, w.WPARAM, w.LPARAM)
        class WNDCLASS(ctypes.Structure):
            _fields_ = [('style', w.UINT), ('lpfnWndProc', self.callback_type), ('cbClsExtra', ctypes.c_int),
                        ('cbWndExtra', ctypes.c_int), ('hInstance', w.HINSTANCE), ('hIcon', w.HICON),
                        ('hCursor', w.HANDLE), ('hbrBackground', w.HBRUSH), ('lpszMenuName', w.LPCWSTR),
                        ('lpszClassName', w.LPCWSTR)]
        class GUID(ctypes.Structure):
            _fields_ = [('Data1', w.DWORD), ('Data2', w.WORD), ('Data3', w.WORD), ('Data4', w.BYTE * 8)]
        class NOTIFY(ctypes.Structure):
            _fields_ = [('cbSize', w.DWORD), ('hWnd', w.HWND), ('uID', w.UINT), ('uFlags', w.UINT),
                        ('uCallbackMessage', w.UINT), ('hIcon', w.HICON), ('szTip', w.WCHAR * 128),
                        ('dwState', w.DWORD), ('dwStateMask', w.DWORD), ('szInfo', w.WCHAR * 256),
                        ('uVersion', w.UINT), ('szInfoTitle', w.WCHAR * 64), ('dwInfoFlags', w.DWORD),
                        ('guidItem', GUID), ('hBalloonIcon', w.HICON)]
        self.user.DefWindowProcW.argtypes = [w.HWND, w.UINT, w.WPARAM, w.LPARAM]
        self.user.DefWindowProcW.restype = ctypes.c_ssize_t
        self.user.RegisterClassW.argtypes = [ctypes.POINTER(WNDCLASS)]
        self.user.RegisterClassW.restype = w.ATOM
        self.user.UnregisterClassW.argtypes = [w.LPCWSTR, w.HINSTANCE]
        self.user.UnregisterClassW.restype = w.BOOL
        self.user.CreateWindowExW.argtypes = [w.DWORD, w.LPCWSTR, w.LPCWSTR, w.DWORD,
                                            ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int,
                                            w.HWND, w.HMENU, w.HINSTANCE, ctypes.c_void_p]
        self.user.CreateWindowExW.restype = w.HWND
        self.user.DestroyWindow.argtypes = [w.HWND]
        self.user.DestroyWindow.restype = w.BOOL
        self.user.DestroyIcon.argtypes = [w.HICON]
        self.user.DestroyIcon.restype = w.BOOL
        self.user.RegisterWindowMessageW.argtypes = [w.LPCWSTR]
        self.user.RegisterWindowMessageW.restype = w.UINT
        self.user.CreateIcon.argtypes = [w.HINSTANCE, ctypes.c_int, ctypes.c_int, w.BYTE, w.BYTE,
                                        ctypes.POINTER(w.BYTE), ctypes.POINTER(w.BYTE)]
        self.user.CreateIcon.restype = w.HICON
        self.kernel.GetModuleHandleW.argtypes = [w.LPCWSTR]
        self.kernel.GetModuleHandleW.restype = w.HMODULE
        self.shell.Shell_NotifyIconW.argtypes = [w.DWORD, ctypes.POINTER(NOTIFY)]
        self.shell.Shell_NotifyIconW.restype = w.BOOL
        self.module = self.kernel.GetModuleHandleW(None)
        self.taskbar = self.user.RegisterWindowMessageW('TaskbarCreated')
        def handle(hwnd, message, wp, lp):
            if message == 0x8002:
                self.events.put('open')
                return 0
            if message == 0x8001:
                event = lp & 0xffff
                if event in (0x203, 0x400, 0x401):  # Double click, select, keyboard select.
                    self.events.put('open')
                elif event in (0x205, 0x7b):  # Context menu; dispatched on Tk's thread.
                    self.events.put('menu')
                return 0
            if message == self.taskbar and self.state:
                self.registered = False
                try:
                    self.set_state(self.state)
                except OSError:
                    self.events.put('open')
                return 0
            return self.user.DefWindowProcW(hwnd, message, wp, lp)
        self.callback = self.callback_type(handle)
        wc = WNDCLASS()
        wc.lpfnWndProc, wc.hInstance, wc.lpszClassName = self.callback, self.module, class_name()
        if not self.user.RegisterClassW(ctypes.byref(wc)):
            raise OSError('Tray window registration failed')
        self.hwnd = self.user.CreateWindowExW(0, class_name(), '', 0, 0, 0, 0, 0, None, None, self.module, None)
        self.data = NOTIFY()
        self.data.cbSize, self.data.hWnd, self.data.uID = ctypes.sizeof(NOTIFY), self.hwnd, 1
        self.data.uFlags, self.data.uCallbackMessage = 1 | 2 | 4, 0x8001
        if not self.hwnd:
            self.close()
            raise OSError('Tray window creation failed')
        try:
            self.set_state('waiting')
        except Exception:
            self.close()
            raise

    def set_state(self, state):
        if state == self.state and self.registered:
            return
        rgb = STATES[state]
        pixels = []
        # Original shield/W pixel emblem, generated in process; no external asset.
        for y in range(16):
            for x in range(16):
                shield = 2 <= x <= 13 and 1 <= y <= 10 or 10 < y <= 14 and abs(x - 7.5) <= 14 - y
                letter = shield and (x in (4, 11) and 4 <= y <= 9 or y == 10 and x in (5, 10) or
                                    x in (6, 9) and y in (8, 9) or x in (7, 8) and y in (6, 7))
                red, green, blue = (228, 233, 240) if letter else rgb if shield else (16, 27, 43)
                pixels.extend((blue, green, red, 255))
        mask = (ctypes.c_ubyte * 32)()
        color = (ctypes.c_ubyte * len(pixels))(*pixels)
        icon = self.user.CreateIcon(self.module, 16, 16, 1, 32, mask, color)
        if not icon:
            raise OSError('Tray icon creation failed')
        old = self.icon
        self.data.hIcon, self.data.szTip = icon, 'WoW Forever Level Tracker: ' + state
        if not self.shell.Shell_NotifyIconW(1 if self.registered else 0, ctypes.byref(self.data)):
            self.user.DestroyIcon(icon)
            self.data.hIcon = old
            raise OSError('Windows tray unavailable; keep the application visible')
        if not self.registered:
            self.data.uVersion = 4
            if not self.shell.Shell_NotifyIconW(4, ctypes.byref(self.data)):
                # The legacy callback event numbers are supported too.
                self.data.uVersion = 0
        self.registered, self.icon, self.state = True, icon, state
        if old:
            self.user.DestroyIcon(old)

    def close(self):
        if self.registered:
            self.shell.Shell_NotifyIconW(2, ctypes.byref(self.data))
            self.registered = False
        if self.hwnd:
            self.user.DestroyWindow(self.hwnd)
            self.hwnd = None
        if self.icon:
            self.user.DestroyIcon(self.icon)
            self.icon = None
        self.user.UnregisterClassW(class_name(), self.module)
