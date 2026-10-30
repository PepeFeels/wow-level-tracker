"""Temporary display mode for the disposable GitHub-hosted GUI test runner only.

Never changes an application's wm limits or test assertions. No registry-persistent
mode flag, privilege elevation, network access or arbitrary command is supported.
"""
import argparse
from contextlib import contextmanager
import ctypes
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]


def hosted_runner(environ):
    return (environ.get('GITHUB_ACTIONS') == 'true' and
            environ.get('RUNNER_ENVIRONMENT') == 'github-hosted' and
            environ.get('RUNNER_OS') == 'Windows')


def dimensions(mode):
    return mode.dmPelsWidth, mode.dmPelsHeight


@contextmanager
def test_desktop(backend, minimum=(1600, 1050)):
    original = backend.current()
    screen = backend.screen()
    print('GUI test desktop before:', screen, flush=True)
    changed = False
    try:
        if screen[0] < minimum[0] or screen[1] < minimum[1]:
            modes = sorted((m for m in backend.modes()
                            if dimensions(m)[0] >= minimum[0] and dimensions(m)[1] >= minimum[1]
                            and m.dmBitsPerPel == 32), key=lambda m: m.dmPelsWidth * m.dmPelsHeight)
            selected = next((m for m in modes if backend.apply(m, test=True)), None)
            if selected is None:
                raise RuntimeError('BLOCKED: hosted desktop has no supported mode for strict GUI tests')
            changed = True  # Restore even if an attempted change reports failure.
            if not backend.apply(selected):
                raise RuntimeError('BLOCKED: temporary hosted display mode change failed')
        actual = backend.screen()
        print('GUI test desktop ready:', actual, flush=True)
        if actual[0] < minimum[0] or actual[1] < minimum[1]:
            raise RuntimeError('BLOCKED: actual GUI test desktop remains too small')
        yield
    finally:
        if changed:
            if not backend.apply(original):
                raise RuntimeError('Hosted test desktop restoration failed')
            print('GUI test desktop restored:', backend.screen(), flush=True)


class NativeDesktop:
    def __init__(self):
        if os.name != 'nt':
            raise RuntimeError('Windows required')
        from ctypes import wintypes as w
        class Mode(ctypes.Structure):
            _fields_ = [('dmDeviceName', w.WCHAR * 32), ('dmSpecVersion', w.WORD),
                        ('dmDriverVersion', w.WORD), ('dmSize', w.WORD), ('dmDriverExtra', w.WORD),
                        ('dmFields', w.DWORD), ('displayUnion', w.BYTE * 16),
                        ('dmColor', w.SHORT), ('dmDuplex', w.SHORT), ('dmYResolution', w.SHORT),
                        ('dmTTOption', w.SHORT), ('dmCollate', w.SHORT), ('dmFormName', w.WCHAR * 32),
                        ('dmLogPixels', w.WORD), ('dmBitsPerPel', w.DWORD), ('dmPelsWidth', w.DWORD),
                        ('dmPelsHeight', w.DWORD), ('dmDisplayFlags', w.DWORD), ('dmDisplayFrequency', w.DWORD),
                        ('dmICMMethod', w.DWORD), ('dmICMIntent', w.DWORD), ('dmMediaType', w.DWORD),
                        ('dmDitherType', w.DWORD), ('dmReserved1', w.DWORD), ('dmReserved2', w.DWORD),
                        ('dmPanningWidth', w.DWORD), ('dmPanningHeight', w.DWORD)]
        if ctypes.sizeof(Mode) != 220:
            raise RuntimeError('Unexpected Windows DEVMODE ABI')
        self.Mode = Mode
        self.api = ctypes.WinDLL('user32', use_last_error=True)
        self.api.EnumDisplaySettingsW.argtypes = [w.LPCWSTR, w.DWORD, ctypes.POINTER(Mode)]
        self.api.EnumDisplaySettingsW.restype = w.BOOL
        self.api.ChangeDisplaySettingsW.argtypes = [ctypes.POINTER(Mode), w.DWORD]
        self.api.ChangeDisplaySettingsW.restype = w.LONG
        self.api.GetSystemMetrics.argtypes = [ctypes.c_int]
        self.api.GetSystemMetrics.restype = ctypes.c_int

    def read(self, index):
        mode = self.Mode()
        mode.dmSize = ctypes.sizeof(self.Mode)
        return mode if self.api.EnumDisplaySettingsW(None, index, ctypes.byref(mode)) else None

    def current(self):
        mode = self.read(0xffffffff)
        if mode is None:
            raise RuntimeError('Cannot read hosted display mode')
        return mode

    def screen(self):
        return self.api.GetSystemMetrics(0), self.api.GetSystemMetrics(1)

    def modes(self):
        for index in range(1024):
            mode = self.read(index)
            if mode is None:
                break
            yield mode

    def apply(self, mode, test=False):
        mode.dmFields = 0x007c0000  # Five documented display fields; never registry flags.
        return self.api.ChangeDisplaySettingsW(ctypes.byref(mode), 2 if test else 0) == 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--python', default=sys.executable)
    parser.add_argument('--action', choices=('native', 'preview'), required=True)
    args = parser.parse_args()
    if not hosted_runner(os.environ):
        raise SystemExit('Refused: this helper is only for a disposable GitHub-hosted Windows runner')
    if args.action == 'native':
        command = [args.python, '-I', '-B', str(ROOT / 'tools/build_windows_beta.py'), '--expected-python', '3.12.10']
    else:
        command = ['pwsh', '-NoProfile', '-File', str(ROOT / 'windows/build-preview.ps1'), '-Python', args.python]
    with test_desktop(NativeDesktop()):
        return subprocess.call(command, cwd=ROOT)


if __name__ == '__main__':
    raise SystemExit(main())
