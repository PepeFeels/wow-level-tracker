"""Capture only the synthetic Tk preview window using Windows GDI, without dependencies."""
import ctypes
from ctypes import wintypes
import struct
import sys


def capture(root, path):
    if sys.platform != 'win32':
        raise RuntimeError('Screenshots require a Windows desktop')
    user, gdi = ctypes.windll.user32, ctypes.windll.gdi32
    # Declare pointer-sized handles, including on 64-bit Python.
    user.PrintWindow.argtypes = [wintypes.HWND, wintypes.HDC, wintypes.UINT]
    user.GetDC.argtypes = [wintypes.HWND]
    user.GetDC.restype = wintypes.HDC
    user.ReleaseDC.argtypes = [wintypes.HWND, wintypes.HDC]
    user.GetParent.argtypes = [wintypes.HWND]
    user.GetParent.restype = wintypes.HWND
    user.GetWindowRect.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
    gdi.CreateCompatibleDC.argtypes = [wintypes.HDC]
    gdi.CreateCompatibleDC.restype = wintypes.HDC
    gdi.CreateCompatibleBitmap.argtypes = [wintypes.HDC, ctypes.c_int, ctypes.c_int]
    gdi.CreateCompatibleBitmap.restype = wintypes.HBITMAP
    gdi.SelectObject.argtypes = [wintypes.HDC, wintypes.HANDLE]
    gdi.SelectObject.restype = wintypes.HANDLE
    gdi.BitBlt.argtypes = [wintypes.HDC, ctypes.c_int, ctypes.c_int, ctypes.c_int,
                         ctypes.c_int, wintypes.HDC, ctypes.c_int, ctypes.c_int, wintypes.DWORD]
    gdi.GetDIBits.argtypes = [wintypes.HDC, wintypes.HBITMAP, wintypes.UINT, wintypes.UINT,
                            ctypes.c_void_p, ctypes.c_void_p, wintypes.UINT]
    gdi.DeleteObject.argtypes = [wintypes.HANDLE]
    gdi.DeleteDC.argtypes = [wintypes.HDC]
    root.lift()
    root.update()
    hwnd = user.GetParent(root.winfo_id()) or root.winfo_id()
    rect = wintypes.RECT()
    if not user.GetWindowRect(hwnd, ctypes.byref(rect)):
        raise OSError('Cannot read preview window bounds')
    width, height = rect.right - rect.left, rect.bottom - rect.top
    source = user.GetDC(None)
    target = gdi.CreateCompatibleDC(source)
    bitmap = gdi.CreateCompatibleBitmap(source, width, height)
    previous = gdi.SelectObject(target, bitmap)
    try:
        if not user.PrintWindow(hwnd, target, 2):
            raise OSError('Cannot capture preview window')
        gdi.SelectObject(target, previous)
        header = struct.pack('<IiiHHIIiiII', 40, width, height, 1, 32, 0, width*height*4, 0, 0, 0, 0)
        info = ctypes.create_string_buffer(header)
        pixels = ctypes.create_string_buffer(width*height*4)
        if gdi.GetDIBits(target, bitmap, 0, height, pixels, info, 0) != height:
            raise OSError('Cannot read preview pixels')
        path.write_bytes(struct.pack('<2sIHHI', b'BM', 54+len(pixels), 0, 0, 54) + header + pixels.raw)
    finally:
        gdi.SelectObject(target, previous)
        gdi.DeleteObject(bitmap)
        gdi.DeleteDC(target)
        user.ReleaseDC(None, source)
