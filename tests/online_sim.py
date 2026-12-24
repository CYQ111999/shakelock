# -*- coding: utf-8 -*-
"""
ShakeLock online-environment simulation (realistic daily-driving scenarios).

Drives the *running* ShakeLock.exe with real OS mouse/keyboard input (SendInput)
against real Win32 test windows (standard buttons, an edit box and an owned
dialog).  Unlike a stress test, it checks normal work: clicking video controls
while pinned, typing, switching apps, dialogs, maximize/restore/close, minimize,
borderless fullscreen, and that desktop/taskbar/overlays never get a lock ball.
No third-party Python packages needed (ctypes only).
"""
import ctypes
import ctypes.wintypes as wt
import json
import os
import sys
import time
import traceback
from collections import defaultdict

try:
    sys.stdout.reconfigure(line_buffering=True)
except Exception:
    pass

USER32 = ctypes.WinDLL("user32", use_last_error=True)
GDI32 = ctypes.WinDLL("gdi32", use_last_error=True)
KERNEL32 = ctypes.WinDLL("kernel32", use_last_error=True)
SHELL32 = ctypes.WinDLL("shell32", use_last_error=True)
DWMAPI = ctypes.WinDLL("dwmapi", use_last_error=True)

try:
    USER32.SetProcessDPIAware()
except Exception:
    pass

# ---------- Win32 constants ----------
GWL_EXSTYLE = -20
GWL_STYLE = -16
GWLP_USERDATA = -21
WS_EX_TOPMOST = 0x00000008
WS_EX_TOOLWINDOW = 0x00000080
WS_EX_APPWINDOW = 0x00040000
WS_CAPTION = 0x00C00000
WS_OVERLAPPEDWINDOW = 0x00CF0000
WS_POPUP = 0x80000000
WS_VISIBLE = 0x10000000
WS_CHILD = 0x40000000
WS_CLIPCHILDREN = 0x02000000
WS_TABSTOP = 0x00010000
WS_BORDER = 0x00800000
ES_LEFT = 0x0000
ES_AUTOHSCROLL = 0x0080
BS_PUSHBUTTON = 0x0000
SW_HIDE = 0
SW_SHOW = 5
SW_SHOWNORMAL = 1
SW_RESTORE = 9
GA_ROOT = 2
WM_NULL = 0x0000
WM_CLOSE = 0x0010
WM_PAINT = 0x000F
WM_ERASEBKGND = 0x0014
WM_SETFONT = 0x0030
WM_COMMAND = 0x0111
WM_NCDESTROY = 0x0082
WM_GETTEXT = 0x000D
WM_GETTEXTLENGTH = 0x000E
PM_REMOVE = 0x0001
HWND_TOPMOST = ctypes.c_void_p(-1).value
HWND_NOTOPMOST = ctypes.c_void_p(-2).value
SWP_NOSIZE = 0x0001
SWP_NOMOVE = 0x0002
SWP_NOACTIVATE = 0x0010
SMTO_ABORTIFHUNG = 0x0002
PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
STILL_ACTIVE = 259
IDC_ARROW = 32512
IDI_APPLICATION = 32512
MOUSEEVENTF_MOVE = 0x0001
MOUSEEVENTF_ABSOLUTE = 0x8000
MOUSEEVENTF_LEFTDOWN = 0x0002
MOUSEEVENTF_LEFTUP = 0x0004
MOUSEEVENTF_RIGHTDOWN = 0x0008
MOUSEEVENTF_RIGHTUP = 0x0010
KEYEVENTF_KEYUP = 0x0002
KEYEVENTF_UNICODE = 0x0004
SRCCOPY = 0x00CC0020
CAPTUREBLT = 0x40000000
BI_RGB = 0
DIB_RGB_COLORS = 0
VK_LWIN = 0x5B
VK_SHIFT = 0x10
VK_ESCAPE = 0x1B
VK_S = 0x53
DT_LEFT = 0x0
DT_CENTER = 0x1
DT_VCENTER = 0x4
DT_SINGLELINE = 0x20
WM_SYSCOMMAND = 0x0112
SC_CLOSE = 0xF060
SC_MAXIMIZE = 0xF030
SC_MINIMIZE = 0xF020
SC_RESTORE = 0xF120
CS_HREDRAW = 0x0002
CS_VREDRAW = 0x0001
FW_BOLD = 700
FW_NORMAL = 400
CLEARTYPE_QUALITY = 5
DEFAULT_CHARSET = 1
OUT_DEFAULT_PRECIS = 0
CLIP_DEFAULT_PRECIS = 0
DEFAULT_PITCH = 0
FF_DONTCARE = 0


def rgb(r, g, b):
    return r | (g << 8) | (b << 16)


class RECT(ctypes.Structure):
    _fields_ = [("left", wt.LONG), ("top", wt.LONG), ("right", wt.LONG), ("bottom", wt.LONG)]


class POINT(ctypes.Structure):
    _fields_ = [("x", wt.LONG), ("y", wt.LONG)]


class CURSORINFO(ctypes.Structure):
    _fields_ = [("cbSize", wt.DWORD), ("flags", wt.DWORD), ("hCursor", ctypes.c_void_p), ("pt", POINT)]


class MSG(ctypes.Structure):
    _fields_ = [("hwnd", wt.HWND), ("message", wt.UINT), ("wParam", wt.WPARAM), ("lParam", wt.LPARAM),
                ("time", wt.DWORD), ("pt", POINT), ("lPrivate", wt.DWORD)]


class PAINTSTRUCT(ctypes.Structure):
    _fields_ = [("hdc", wt.HDC), ("fErase", wt.BOOL), ("rcPaint", RECT),
                ("fRestore", wt.BOOL), ("fIncUpdate", wt.BOOL), ("rgbReserved", ctypes.c_ubyte * 32)]


class MOUSEINPUT(ctypes.Structure):
    _fields_ = [("dx", wt.LONG), ("dy", wt.LONG), ("mouseData", wt.DWORD), ("dwFlags", wt.DWORD),
                ("time", wt.DWORD), ("dwExtraInfo", ctypes.c_void_p)]


class KEYBDINPUT(ctypes.Structure):
    _fields_ = [("wVk", wt.WORD), ("wScan", wt.WORD), ("dwFlags", wt.DWORD),
                ("time", wt.DWORD), ("dwExtraInfo", ctypes.c_void_p)]


class INPUTUNION(ctypes.Union):
    _fields_ = [("mi", MOUSEINPUT), ("ki", KEYBDINPUT)]


class INPUT(ctypes.Structure):
    _anonymous_ = ("u",)
    _fields_ = [("type", wt.DWORD), ("u", INPUTUNION)]


class GUID(ctypes.Structure):
    _fields_ = [("Data1", wt.DWORD), ("Data2", wt.WORD), ("Data3", wt.WORD), ("Data4", ctypes.c_ubyte * 8)]


class NOTIFYICONIDENTIFIER(ctypes.Structure):
    _fields_ = [("cbSize", wt.DWORD), ("hWnd", wt.HWND), ("uID", wt.UINT), ("guidItem", GUID)]


class BITMAPINFOHEADER(ctypes.Structure):
    _fields_ = [("biSize", wt.DWORD), ("biWidth", wt.LONG), ("biHeight", wt.LONG),
                ("biPlanes", wt.WORD), ("biBitCount", wt.WORD), ("biCompression", wt.DWORD),
                ("biSizeImage", wt.DWORD), ("biXPelsPerMeter", wt.LONG), ("biYPelsPerMeter", wt.LONG),
                ("biClrUsed", wt.DWORD), ("biClrImportant", wt.DWORD)]


WNDPROC = ctypes.WINFUNCTYPE(ctypes.c_ssize_t, wt.HWND, wt.UINT, wt.WPARAM, wt.LPARAM)


class WNDCLASSEXW(ctypes.Structure):
    _fields_ = [("cbSize", wt.UINT), ("style", wt.UINT), ("lpfnWndProc", WNDPROC),
                ("cbClsExtra", ctypes.c_int), ("cbWndExtra", ctypes.c_int), ("hInstance", wt.HINSTANCE),
                ("hIcon", wt.HICON), ("hCursor", ctypes.c_void_p), ("hbrBackground", wt.HBRUSH),
                ("lpszMenuName", wt.LPCWSTR), ("lpszClassName", wt.LPCWSTR), ("hIconSm", wt.HICON)]


assert ctypes.sizeof(MSG) == 48, ctypes.sizeof(MSG)

# ---------- prototypes ----------
USER32.GetWindowLongPtrW.argtypes = [wt.HWND, ctypes.c_int]
USER32.GetWindowLongPtrW.restype = ctypes.c_ssize_t
USER32.SetWindowLongPtrW.argtypes = [wt.HWND, ctypes.c_int, ctypes.c_ssize_t]
USER32.SetWindowLongPtrW.restype = ctypes.c_ssize_t
USER32.GetWindowRect.argtypes = [wt.HWND, ctypes.POINTER(RECT)]
USER32.GetWindowRect.restype = wt.BOOL
USER32.GetClientRect.argtypes = [wt.HWND, ctypes.POINTER(RECT)]
USER32.GetClientRect.restype = wt.BOOL
USER32.ClientToScreen.argtypes = [wt.HWND, ctypes.POINTER(POINT)]
USER32.ClientToScreen.restype = wt.BOOL
USER32.GetAncestor.argtypes = [wt.HWND, wt.UINT]
USER32.GetAncestor.restype = wt.HWND
USER32.IsWindowVisible.argtypes = [wt.HWND]
USER32.IsWindow.argtypes = [wt.HWND]
USER32.IsIconic.argtypes = [wt.HWND]
USER32.IsZoomed.argtypes = [wt.HWND]
USER32.IsHungAppWindow.argtypes = [wt.HWND]
USER32.GetForegroundWindow.restype = wt.HWND
USER32.SetForegroundWindow.argtypes = [wt.HWND]
USER32.FindWindowW.argtypes = [wt.LPCWSTR, wt.LPCWSTR]
USER32.FindWindowW.restype = wt.HWND
USER32.GetClassNameW.argtypes = [wt.HWND, wt.LPWSTR, ctypes.c_int]
USER32.GetClassNameW.restype = ctypes.c_int
USER32.GetWindowTextLengthW.argtypes = [wt.HWND]
USER32.GetWindowTextW.argtypes = [wt.HWND, wt.LPWSTR, ctypes.c_int]
USER32.GetWindowTextW.restype = ctypes.c_int
USER32.SetWindowTextW.argtypes = [wt.HWND, wt.LPCWSTR]
USER32.WindowFromPoint.argtypes = [POINT]
USER32.WindowFromPoint.restype = wt.HWND
USER32.GetCursorPos.argtypes = [ctypes.POINTER(POINT)]
USER32.GetCursorInfo.argtypes = [ctypes.POINTER(CURSORINFO)]
USER32.LoadCursorW.argtypes = [wt.HINSTANCE, ctypes.c_void_p]
USER32.LoadCursorW.restype = ctypes.c_void_p
USER32.LoadIconW.argtypes = [wt.HINSTANCE, ctypes.c_void_p]
USER32.LoadIconW.restype = ctypes.c_void_p
USER32.SetWindowPos.argtypes = [wt.HWND, wt.HWND, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, wt.UINT]
USER32.ShowWindow.argtypes = [wt.HWND, ctypes.c_int]
USER32.UpdateWindow.argtypes = [wt.HWND]
USER32.DestroyWindow.argtypes = [wt.HWND]
USER32.PostMessageW.argtypes = [wt.HWND, wt.UINT, wt.WPARAM, wt.LPARAM]
USER32.SendMessageW.argtypes = [wt.HWND, wt.UINT, wt.WPARAM, wt.LPARAM]
USER32.SendMessageW.restype = ctypes.c_ssize_t
USER32.SendMessageTimeoutW.argtypes = [wt.HWND, wt.UINT, wt.WPARAM, wt.LPARAM, wt.UINT, wt.UINT, ctypes.POINTER(ctypes.c_size_t)]
USER32.SendMessageTimeoutW.restype = ctypes.c_ssize_t
USER32.SendInput.argtypes = [wt.UINT, ctypes.POINTER(INPUT), ctypes.c_int]
USER32.SendInput.restype = wt.UINT
USER32.GetWindowThreadProcessId.argtypes = [wt.HWND, ctypes.POINTER(wt.DWORD)]
USER32.GetWindowThreadProcessId.restype = wt.DWORD
USER32.GetSystemMetrics.argtypes = [ctypes.c_int]
USER32.GetSystemMetrics.restype = ctypes.c_int
USER32.GetDC.argtypes = [wt.HWND]
USER32.GetDC.restype = wt.HDC
USER32.ReleaseDC.argtypes = [wt.HWND, wt.HDC]
USER32.DefWindowProcW.argtypes = [wt.HWND, wt.UINT, wt.WPARAM, wt.LPARAM]
USER32.DefWindowProcW.restype = ctypes.c_ssize_t
USER32.RegisterClassExW.argtypes = [ctypes.POINTER(WNDCLASSEXW)]
USER32.RegisterClassExW.restype = wt.ATOM
USER32.CreateWindowExW.argtypes = [wt.DWORD, wt.LPCWSTR, wt.LPCWSTR, wt.DWORD, ctypes.c_int, ctypes.c_int,
                                   ctypes.c_int, ctypes.c_int, wt.HWND, wt.HMENU, wt.HINSTANCE, wt.LPVOID]
USER32.CreateWindowExW.restype = wt.HWND
USER32.AdjustWindowRectEx.argtypes = [ctypes.POINTER(RECT), wt.DWORD, wt.BOOL, wt.DWORD]
USER32.AdjustWindowRectEx.restype = wt.BOOL
USER32.BeginPaint.argtypes = [wt.HWND, ctypes.POINTER(PAINTSTRUCT)]
USER32.BeginPaint.restype = wt.HDC
USER32.EndPaint.argtypes = [wt.HWND, ctypes.POINTER(PAINTSTRUCT)]
USER32.FillRect.argtypes = [wt.HDC, ctypes.POINTER(RECT), wt.HBRUSH]
USER32.FillRect.restype = ctypes.c_int
USER32.DrawTextW.argtypes = [wt.HDC, wt.LPCWSTR, ctypes.c_int, ctypes.POINTER(RECT), wt.UINT]
USER32.DrawTextW.restype = ctypes.c_int
USER32.PeekMessageW.argtypes = [ctypes.POINTER(MSG), wt.HWND, wt.UINT, wt.UINT, wt.UINT]
USER32.PeekMessageW.restype = wt.BOOL
USER32.TranslateMessage.argtypes = [ctypes.POINTER(MSG)]
USER32.DispatchMessageW.argtypes = [ctypes.POINTER(MSG)]
USER32.DispatchMessageW.restype = ctypes.c_ssize_t
USER32.GetMessageW.argtypes = [ctypes.POINTER(MSG), wt.HWND, wt.UINT, wt.UINT]

KERNEL32.GetModuleHandleW.argtypes = [wt.LPCWSTR]
KERNEL32.GetModuleHandleW.restype = wt.HMODULE
KERNEL32.OpenProcess.argtypes = [wt.DWORD, wt.BOOL, wt.DWORD]
KERNEL32.OpenProcess.restype = wt.HANDLE
KERNEL32.GetExitCodeProcess.argtypes = [wt.HANDLE, ctypes.POINTER(wt.DWORD)]
KERNEL32.CloseHandle.argtypes = [wt.HANDLE]

GDI32.CreateCompatibleDC.argtypes = [wt.HDC]
GDI32.CreateCompatibleDC.restype = wt.HDC
GDI32.CreateCompatibleBitmap.argtypes = [wt.HDC, ctypes.c_int, ctypes.c_int]
GDI32.CreateCompatibleBitmap.restype = wt.HBITMAP
GDI32.CreateSolidBrush.argtypes = [wt.DWORD]
GDI32.CreateSolidBrush.restype = wt.HBRUSH
GDI32.CreateFontW.argtypes = [ctypes.c_int] * 5 + [wt.DWORD] * 8 + [wt.LPCWSTR]
GDI32.CreateFontW.restype = wt.HFONT
GDI32.SelectObject.argtypes = [wt.HDC, wt.HGDIOBJ]
GDI32.SelectObject.restype = wt.HGDIOBJ
GDI32.BitBlt.argtypes = [wt.HDC, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int,
                         wt.HDC, ctypes.c_int, ctypes.c_int, wt.DWORD]
GDI32.BitBlt.restype = wt.BOOL
GDI32.GetDIBits.argtypes = [wt.HDC, wt.HBITMAP, wt.UINT, wt.UINT, ctypes.c_void_p, ctypes.c_void_p, wt.UINT]
GDI32.GetDIBits.restype = ctypes.c_int
GDI32.DeleteObject.argtypes = [wt.HGDIOBJ]
GDI32.DeleteDC.argtypes = [wt.HDC]
GDI32.SetBkMode.argtypes = [wt.HDC, ctypes.c_int]
GDI32.SetTextColor.argtypes = [wt.HDC, wt.DWORD]

SHELL32.Shell_NotifyIconGetRect.argtypes = [ctypes.POINTER(NOTIFYICONIDENTIFIER), ctypes.POINTER(RECT)]
SHELL32.Shell_NotifyIconGetRect.restype = ctypes.c_long
DWMAPI.DwmGetWindowAttribute.argtypes = [wt.HWND, wt.DWORD, ctypes.c_void_p, wt.DWORD]
DWMAPI.DwmGetWindowAttribute.restype = ctypes.c_long

# ---------- env ----------
SW = USER32.GetSystemMetrics(0)
SH = USER32.GetSystemMetrics(1)
SCALE = USER32.GetDpiForSystem() / 96.0
BALL_W = round(36 * SCALE)
BALL_H = round(72 * SCALE)
GAP = round(8 * SCALE)
HOT_INNER = round(120 * SCALE)
CURSOR_HOME = None

HERE = os.path.dirname(os.path.abspath(__file__))
ART = os.path.join(HERE, "artifacts")
os.makedirs(ART, exist_ok=True)


def cursor():
    p = POINT()
    USER32.GetCursorPos(ctypes.byref(p))
    return p.x, p.y


def rect_of(hwnd):
    r = RECT()
    USER32.GetWindowRect(hwnd, ctypes.byref(r))
    return r.left, r.top, r.right, r.bottom


def visible_rect(hwnd):
    r = RECT()
    hr = DWMAPI.DwmGetWindowAttribute(hwnd, 9, ctypes.byref(r), ctypes.sizeof(r))
    if hr != 0 or r.right <= r.left or r.bottom <= r.top:
        return rect_of(hwnd)
    return r.left, r.top, r.right, r.bottom


def class_name(hwnd):
    buf = ctypes.create_unicode_buffer(256)
    USER32.GetClassNameW(hwnd, buf, 256)
    return buf.value


def window_text(hwnd):
    n = USER32.GetWindowTextLengthW(hwnd)
    buf = ctypes.create_unicode_buffer(n + 2)
    USER32.GetWindowTextW(hwnd, buf, n + 2)
    return buf.value


def topmost(hwnd):
    return bool(USER32.GetWindowLongPtrW(hwnd, GWL_EXSTYLE) & WS_EX_TOPMOST)


def fg():
    return USER32.GetForegroundWindow()


def root_window_at(x, y):
    hit = USER32.WindowFromPoint(POINT(x, y))
    if not hit:
        return 0
    return USER32.GetAncestor(hit, GA_ROOT)


def is_alive(pid):
    h = KERNEL32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
    if not h:
        return False
    code = wt.DWORD()
    ok = KERNEL32.GetExitCodeProcess(h, ctypes.byref(code))
    KERNEL32.CloseHandle(h)
    return bool(ok) and code.value == STILL_ACTIVE


def responsive(hwnd):
    res = ctypes.c_size_t(0)
    return USER32.SendMessageTimeoutW(hwnd, WM_NULL, 0, 0, SMTO_ABORTIFHUNG, 1500, ctypes.byref(res)) != 0


BALL = USER32.FindWindowW("ShakeLockBallClass", None)
BALL_PID = wt.DWORD(0)
if BALL:
    USER32.GetWindowThreadProcessId(BALL, ctypes.byref(BALL_PID))


def ball_visible():
    if not BALL or not USER32.IsWindowVisible(BALL):
        return False
    r = rect_of(BALL)
    vx, vy = USER32.GetSystemMetrics(76), USER32.GetSystemMetrics(77)
    vw, vh = USER32.GetSystemMetrics(78), USER32.GetSystemMetrics(79)
    return r[2] > vx and r[0] < vx + vw and r[3] > vy and r[1] < vy + vh


def mouse_input(flags, dx=0, dy=0, data=0):
    inp = INPUT()
    inp.type = 0
    inp.mi = MOUSEINPUT(dx, dy, data, flags, 0, None)
    return inp


def key_input(vk, up=False):
    inp = INPUT()
    inp.type = 1
    inp.ki = KEYBDINPUT(vk, 0, KEYEVENTF_KEYUP if up else 0, 0, None)
    return inp


def send_mouse(flags, dx=0, dy=0, data=0):
    inp = mouse_input(flags, dx, dy, data)
    if USER32.SendInput(1, ctypes.byref(inp), ctypes.sizeof(INPUT)) != 1:
        raise OSError("SendInput(mouse) failed err=%d" % ctypes.get_last_error())


def send_key_event(vk, up=False):
    inp = key_input(vk, up)
    USER32.SendInput(1, ctypes.byref(inp), ctypes.sizeof(INPUT))


def send_unicode(text):
    for ch in text:
        for up in (False, True):
            inp = INPUT()
            inp.type = 1
            inp.ki = KEYBDINPUT(0, ord(ch), KEYEVENTF_UNICODE | (KEYEVENTF_KEYUP if up else 0), 0, None)
            USER32.SendInput(1, ctypes.byref(inp), ctypes.sizeof(INPUT))
            time.sleep(0.012)


_MSG = MSG()
PENDING_CLOSE = []


def pump(seconds):
    end = time.time() + seconds
    while True:
        while USER32.PeekMessageW(ctypes.byref(_MSG), None, 0, 0, PM_REMOVE):
            USER32.TranslateMessage(ctypes.byref(_MSG))
            USER32.DispatchMessageW(ctypes.byref(_MSG))
            while PENDING_CLOSE:
                USER32.DestroyWindow(PENDING_CLOSE.pop())
        left = end - time.time()
        if left <= 0:
            break
        time.sleep(min(0.006, left))


def move_to(x, y, steps=12, dt=0.007):
    x, y = int(round(x)), int(round(y))
    cx, cy = cursor()
    for i in range(1, steps + 1):
        t = i / steps
        px = round(cx + (x - cx) * t)
        py = round(cy + (y - cy) * t)
        ax = round(px * 65535 / (SW - 1))
        ay = round(py * 65535 / (SH - 1))
        send_mouse(MOUSEEVENTF_MOVE | MOUSEEVENTF_ABSOLUTE, ax, ay)
        time.sleep(dt)


def click_at(x, y, button="left", steps=8):
    move_to(x, y, steps)
    pump(0.07)
    down, up = (MOUSEEVENTF_LEFTDOWN, MOUSEEVENTF_LEFTUP) if button == "left" else (MOUSEEVENTF_RIGHTDOWN, MOUSEEVENTF_RIGHTUP)
    send_mouse(down)
    pump(0.065)
    send_mouse(up)
    pump(0.09)


def click_caption(x, y):
    """Click a non-client caption button.  Do NOT pump between button down and
    up: DefWindowProc runs its own modal loop for caption buttons, and the
    mouse-up must already be queued before we dispatch the down message."""
    move_to(x, y, steps=10)
    time.sleep(0.1)
    send_mouse(MOUSEEVENTF_LEFTDOWN)
    time.sleep(0.07)
    send_mouse(MOUSEEVENTF_LEFTUP)
    pump(0.35)


def wait_until(pred, timeout):
    t0 = time.time()
    while time.time() - t0 < timeout:
        pump(0.015)
        if pred():
            return True, time.time() - t0
    return False, time.time() - t0


def arrow_cursor():
    ci = CURSORINFO()
    ci.cbSize = ctypes.sizeof(CURSORINFO)
    USER32.GetCursorInfo(ctypes.byref(ci))
    arrow = USER32.LoadCursorW(None, ctypes.c_void_p(IDC_ARROW))
    return ci.hCursor == arrow, (ci.hCursor, arrow)


# ---------- screenshots (BMP, no external deps) ----------
def screenshot(x, y, w, h, name):
    x = max(0, min(SW - 1, int(x)))
    y = max(0, min(SH - 1, int(y)))
    w = min(int(w), SW - x)
    h = min(int(h), SH - y)
    hdc = USER32.GetDC(None)
    mdc = GDI32.CreateCompatibleDC(hdc)
    bmp = GDI32.CreateCompatibleBitmap(hdc, w, h)
    old = GDI32.SelectObject(mdc, bmp)
    GDI32.BitBlt(mdc, 0, 0, w, h, hdc, x, y, SRCCOPY | CAPTUREBLT)
    bi = BITMAPINFOHEADER()
    bi.biSize = ctypes.sizeof(BITMAPINFOHEADER)
    bi.biWidth = w
    bi.biHeight = -h
    bi.biPlanes = 1
    bi.biBitCount = 32
    bi.biCompression = BI_RGB
    buf = ctypes.create_string_buffer(w * h * 4)
    GDI32.GetDIBits(mdc, bmp, 0, h, buf, ctypes.byref(bi), DIB_RGB_COLORS)
    GDI32.SelectObject(mdc, old)
    GDI32.DeleteObject(bmp)
    GDI32.DeleteDC(mdc)
    USER32.ReleaseDC(None, hdc)
    path = os.path.join(ART, name)
    with open(path, "wb") as f:
        f.write(b"BM" + (54 + len(buf.raw)).to_bytes(4, "little") + b"\0\0\0\0" + (54).to_bytes(4, "little"))
        f.write((40).to_bytes(4, "little") + w.to_bytes(4, "little", signed=True) + (-h).to_bytes(4, "little", signed=True)
                + (1).to_bytes(2, "little") + (32).to_bytes(2, "little") + (0).to_bytes(4, "little")
                + len(buf.raw).to_bytes(4, "little") + (2835).to_bytes(4, "little", signed=True) + (2835).to_bytes(4, "little", signed=True)
                + (0).to_bytes(4, "little") + (0).to_bytes(4, "little"))
        f.write(buf.raw)
    return path


# ---------- results ----------
RESULTS = []
CURRENT = {"group": "setup"}
NOTES = []


def group(name):
    CURRENT["group"] = name
    print("\n== " + name + " ==")


def check(name, cond, detail=""):
    status = "PASS" if cond else "FAIL"
    RESULTS.append({"group": CURRENT["group"], "check": name, "status": status, "detail": str(detail)})
    print("[%s] %s%s" % (status, name, (" | " + str(detail)) if detail else ""))
    return bool(cond)


def note(name, detail=""):
    RESULTS.append({"group": CURRENT["group"], "check": name, "status": "INFO", "detail": str(detail)})
    print("[INFO] %s%s" % (name, (" | " + str(detail)) if detail else ""))


# ---------- real Win32 test windows ----------
HINST = KERNEL32.GetModuleHandleW(None)
CLASS_NAME = "SLSimWindowClass"
state = {"counts": defaultdict(int), "paused": True, "dialog_open": False, "closed": {}, "log": []}
H = {}          # key -> hwnd
WIDGETS = {}    # key -> hwnd  (e.g. "player.play", "player.entry")
CENTERS = {}    # key -> (screen x, screen y)
HW_TO_KEY = {}
CONTROLS = {}   # control hwnd -> (winkey, act)
CFG = {}        # window hwnd -> config (bg, bars, lines, key)
BRUSHES = {}

FONTS = {
    16: GDI32.CreateFontW(-16, 0, 0, 0, FW_NORMAL, 0, 0, 0, DEFAULT_CHARSET, OUT_DEFAULT_PRECIS,
                          CLIP_DEFAULT_PRECIS, CLEARTYPE_QUALITY, DEFAULT_PITCH | FF_DONTCARE, "Segoe UI"),
    22: GDI32.CreateFontW(-24, 0, 0, 0, FW_NORMAL, 0, 0, 0, DEFAULT_CHARSET, OUT_DEFAULT_PRECIS,
                          CLIP_DEFAULT_PRECIS, CLEARTYPE_QUALITY, DEFAULT_PITCH | FF_DONTCARE, "Segoe UI"),
    28: GDI32.CreateFontW(-30, 0, 0, 0, FW_BOLD, 0, 0, 0, DEFAULT_CHARSET, OUT_DEFAULT_PRECIS,
                          CLIP_DEFAULT_PRECIS, CLEARTYPE_QUALITY, DEFAULT_PITCH | FF_DONTCARE, "Segoe UI"),
    36: GDI32.CreateFontW(-44, 0, 0, 0, FW_BOLD, 0, 0, 0, DEFAULT_CHARSET, OUT_DEFAULT_PRECIS,
                          CLIP_DEFAULT_PRECIS, CLEARTYPE_QUALITY, DEFAULT_PITCH | FF_DONTCARE, "Segoe UI"),
    72: GDI32.CreateFontW(-84, 0, 0, 0, FW_BOLD, 0, 0, 0, DEFAULT_CHARSET, OUT_DEFAULT_PRECIS,
                          CLIP_DEFAULT_PRECIS, CLEARTYPE_QUALITY, DEFAULT_PITCH | FF_DONTCARE, "Segoe UI"),
}
CTRL_FONT = FONTS[28]
EDIT_FONT = FONTS[36]


def brush(color):
    if color not in BRUSHES:
        BRUSHES[color] = GDI32.CreateSolidBrush(color)
    return BRUSHES[color]


def bump(win, act):
    state["counts"][f"{win}.{act}"] += 1
    state["log"].append((time.time(), win, act))


NEXT_CID = [100]


def add_ctrl(winkey, parent_hwnd, cls, text, x, y, w, h, style, font=None, act=None):
    NEXT_CID[0] += 1
    cid = NEXT_CID[0]
    ctrl = USER32.CreateWindowExW(0, cls, text, WS_CHILD | WS_VISIBLE | WS_TABSTOP | style,
                                  x, y, w, h, parent_hwnd, ctypes.c_void_p(cid), HINST, None)
    if not ctrl:
        raise ctypes.WinError(ctypes.get_last_error())
    USER32.SendMessageW(ctrl, WM_SETFONT, (font or CTRL_FONT), 1)
    pt = POINT(x + w // 2, y + h // 2)
    USER32.ClientToScreen(parent_hwnd, ctypes.byref(pt))
    if act is not None:
        WIDGETS[f"{winkey}.{act}"] = ctrl
        CENTERS[f"{winkey}.{act}"] = (pt.x, pt.y)
        CONTROLS[ctrl] = (winkey, act)
    return ctrl


def add_btn(winkey, parent_hwnd, act, text, x, y, w, h):
    return add_ctrl(winkey, parent_hwnd, "BUTTON", text, x, y, w, h, BS_PUSHBUTTON, CTRL_FONT, act)


def make_window(key, title, cw, ch, x, y, style=WS_OVERLAPPEDWINDOW, ex=0, owner=0,
                bg=rgb(17, 21, 34), lines=None, bars=None, show=True):
    rect = RECT(0, 0, cw, ch)
    USER32.AdjustWindowRectEx(ctypes.byref(rect), style, False, ex)
    ow, oh = rect.right - rect.left, rect.bottom - rect.top
    hwnd = USER32.CreateWindowExW(ex, CLASS_NAME, title, style | WS_CLIPCHILDREN | (WS_VISIBLE if show else 0),
                                  x, y, ow, oh, owner, 0, HINST, None)
    if not hwnd:
        raise ctypes.WinError(ctypes.get_last_error())
    H[key] = hwnd
    HW_TO_KEY[hwnd] = key
    CFG[hwnd] = {"key": key, "bg": bg, "lines": lines or [], "bars": bars or []}
    return hwnd


def wnd_proc(hwnd, msg, wparam, lparam):
    try:
        if msg == WM_PAINT:
            ps = PAINTSTRUCT()
            hdc = USER32.BeginPaint(hwnd, ctypes.byref(ps))
            cfg = CFG.get(hwnd)
            if cfg and hdc:
                rc = RECT()
                USER32.GetClientRect(hwnd, ctypes.byref(rc))
                USER32.FillRect(hdc, ctypes.byref(rc), brush(cfg["bg"]))
                for (l, t, r, b, col) in cfg["bars"]:
                    rr = RECT(l, t, r, b)
                    USER32.FillRect(hdc, ctypes.byref(rr), brush(col))
                GDI32.SetBkMode(hdc, 1)
                for (text, (l, t, r, b), fk, col, flags) in cfg["lines"]:
                    old = GDI32.SelectObject(hdc, FONTS[fk])
                    GDI32.SetTextColor(hdc, col)
                    rr = RECT(l, t, r, b)
                    USER32.DrawTextW(hdc, text, -1, ctypes.byref(rr), flags)
                    GDI32.SelectObject(hdc, old)
            USER32.EndPaint(hwnd, ctypes.byref(ps))
            return 0
        if msg == WM_ERASEBKGND:
            return 1
        if msg == WM_COMMAND:
            ctrl = wt.HWND(lparam).value if lparam else 0
            info = CONTROLS.get(ctrl)
            if info:
                wk, act = info
                bump(wk, act)
                if wk == "player" and act == "play":
                    state["paused"] = not state["paused"]
                    USER32.SetWindowTextW(ctrl, "Paused \u25b6" if state["paused"] else "\u25b6 Playing")
                elif wk == "player" and act == "opendialog":
                    state["dialog_open"] = True
                    USER32.ShowWindow(H["dialog"], SW_SHOW)
                    USER32.SetForegroundWindow(H["dialog"])
                elif wk == "fs" and act == "play":
                    USER32.SetWindowTextW(ctrl, "\u25b6 Playing" if state["counts"]["fs.play"] % 2 == 1 else "Paused \u25b6")
                elif wk == "dialog" and act in ("ok", "cancel"):
                    state["dialog_open"] = False
                    USER32.ShowWindow(H["dialog"], SW_HIDE)
                elif wk == "fs" and act == "exit":
                    state["closed"]["fs"] = True
                    USER32.ShowWindow(H["fs"], SW_HIDE)
            return 0
        key = HW_TO_KEY.get(hwnd)
        if msg == WM_CLOSE:
            if key == "dialog":
                state["dialog_open"] = False
                USER32.ShowWindow(hwnd, SW_HIDE)
            else:
                # Destroy outside the WndProc callback: calling DestroyWindow
                # re-enters a ctypes callback and deadlocks.
                PENDING_CLOSE.append(hwnd)
            return 0
        if msg == WM_NCDESTROY:
            HW_TO_KEY.pop(hwnd, None)
            CFG.pop(hwnd, None)
    except Exception:
        print("WNDPROC ERROR:", traceback.format_exc())
    return USER32.DefWindowProcW(hwnd, msg, wparam, lparam)


WNDPROC_CB = WNDPROC(wnd_proc)


def register_class():
    wc = WNDCLASSEXW()
    wc.cbSize = ctypes.sizeof(WNDCLASSEXW)
    wc.style = CS_HREDRAW | CS_VREDRAW
    wc.lpfnWndProc = WNDPROC_CB
    wc.hInstance = HINST
    wc.hIcon = USER32.LoadIconW(None, ctypes.c_void_p(IDI_APPLICATION))
    wc.hCursor = USER32.LoadCursorW(None, ctypes.c_void_p(IDC_ARROW))
    wc.hbrBackground = brush(rgb(17, 21, 34))
    wc.lpszClassName = CLASS_NAME
    if not USER32.RegisterClassExW(ctypes.byref(wc)):
        err = ctypes.get_last_error()
        if err != 1410:  # class already exists
            raise ctypes.WinError(err)


TXT = rgb(232, 236, 245)
DIM = rgb(159, 176, 204)
F_CENTER = DT_CENTER | DT_VCENTER | DT_SINGLELINE
F_LEFT = DT_LEFT | DT_VCENTER | DT_SINGLELINE


def build_windows():
    register_class()
    # ---- player ----
    make_window("player", "Sim Player - 4K Video", 1100, 720, 160, 220, bg=rgb(17, 21, 34),
                lines=[("Now Playing: Focus Demo", (60, 26, 700, 46), 22, DIM, F_LEFT),
                       ("Simulated Video  \u2022  00:42 / 02:00", (40, 190, 1060, 110), 36, TXT, F_CENTER),
                       ("Search / typing box (click, then type)", (300, 186, 760, 40), 16, DIM, F_LEFT)],
                bars=[(60, 300, 1040, 312, rgb(42, 51, 72)), (60, 300, 430, 312, rgb(79, 140, 255))])
    p = H["player"]
    add_btn("player", p, "play", "Paused \u25b6", 40, 600, 200, 76)
    add_btn("player", p, "prev", "Prev", 260, 600, 130, 76)
    add_btn("player", p, "next", "Next", 405, 600, 130, 76)
    add_btn("player", p, "vol", "Volume +", 550, 600, 170, 76)
    add_btn("player", p, "mute", "Mute", 735, 600, 130, 76)
    add_btn("player", p, "quality", "Quality 1080p", 880, 600, 180, 76)
    add_btn("player", p, "opendialog", "Open Dialog", 40, 110, 220, 68)
    edit = add_ctrl("player", p, "EDIT", "", 300, 110, 440, 68,
                    WS_BORDER | ES_LEFT | ES_AUTOHSCROLL, EDIT_FONT)
    WIDGETS["player.entry"] = edit
    pt = POINT(300 + 220, 110 + 34)
    USER32.ClientToScreen(p, ctypes.byref(pt))
    CENTERS["player.entry"] = (pt.x, pt.y)

    # ---- notes ----
    make_window("notes", "Sim Notes - Draft", 800, 620, 1420, 560, bg=rgb(14, 26, 23),
                lines=[("Meeting notes (typing & clicking must keep working)", (40, 30, 760, 50), 22, rgb(191, 232, 217), F_LEFT),
                       ("Draft v3  \u2022  auto-saved", (40, 240, 760, 70), 36, rgb(220, 245, 235), F_CENTER)])
    n = H["notes"]
    add_btn("notes", n, "noteA", "Insert Snippet A", 40, 500, 250, 76)
    add_btn("notes", n, "noteB", "Insert Snippet B", 320, 500, 250, 76)

    # ---- owned dialog ----
    make_window("dialog", "Sim Dialog - Confirm", 560, 340, 480, 430, owner=H["player"], bg=rgb(23, 18, 38),
                lines=[("Save changes before closing?", (20, 60, 540, 100), 28, rgb(239, 233, 255), F_CENTER)])
    d = H["dialog"]
    add_btn("dialog", d, "ok", "OK", 90, 220, 180, 68)
    add_btn("dialog", d, "cancel", "Cancel", 300, 220, 170, 68)

    # ---- close target ----
    make_window("close_test", "Sim Close Target", 680, 480, 2380, 260, bg=rgb(24, 28, 38),
                lines=[("Close me with the title-bar X", (20, 170, 660, 100), 28, rgb(207, 214, 230), F_CENTER)])

    # ---- close locked target ----
    make_window("close_locked", "Sim Locked Target", 760, 520, 2300, 980, bg=rgb(27, 23, 18),
                lines=[("Chat / Work window", (20, 150, 740, 90), 28, rgb(243, 227, 200), F_CENTER)])
    add_btn("close_locked", H["close_locked"], "work", "Send Reply", 40, 410, 220, 72)

    # ---- fullscreen borderless video ----
    make_window("fs", "Sim Fullscreen Video", SW, SH, 0, 0, style=WS_POPUP | WS_VISIBLE, ex=WS_EX_APPWINDOW,
                bg=rgb(5, 7, 15),
                lines=[("Fullscreen Video", (0, SH // 2 - 190, SW, 140), 72, TXT, F_CENTER),
                       ("Press the controls; the lock capsule must not block playback", (0, SH // 2 + 10, SW, 70), 36, rgb(143, 163, 196), F_CENTER)],
                bars=[(600, 1650, 2600, 1662, rgb(37, 51, 82)), (600, 1650, 1500, 1662, rgb(79, 140, 255))])
    f = H["fs"]
    add_btn("fs", f, "play", "Paused \u25b6", 200, 1700, 240, 92)
    add_btn("fs", f, "exit", "Exit Fullscreen", 470, 1700, 260, 92)

    # ---- filter targets ----
    make_window("small", "Sim Small Popup", 520, 136, 900, 1480, style=WS_POPUP | WS_VISIBLE, bg=rgb(32, 24, 32),
                lines=[("Small transient popup", (0, 0, 520, 136), 22, rgb(224, 208, 224), F_CENTER)])
    make_window("tool", "Sim Floating Toolbar", 700, 460, 1900, 1350, ex=WS_EX_TOOLWINDOW, bg=rgb(16, 28, 36),
                lines=[("Floating tool window", (0, 0, 700, 460), 28, rgb(191, 230, 255), F_CENTER)])
    make_window("untitled", "", 900, 600, 200, 1200, style=WS_POPUP | WS_VISIBLE, bg=rgb(31, 20, 20),
                lines=[("Untitled borderless overlay", (0, 0, 900, 600), 28, rgb(255, 208, 208), F_CENTER)])
    make_window("shot_sim", "\u622a\u56fe\u5de5\u5177", 640, 420, 1200, 500, bg=rgb(16, 24, 32),
                lines=[("Screenshot tool window (filtered by title)", (0, 0, 640, 420), 22, rgb(207, 230, 255), F_CENTER)])

    pump(0.35)
    # hide everything before tests
    for k in ("player", "notes", "dialog", "close_test", "close_locked", "fs", "small", "tool", "untitled", "shot_sim"):
        USER32.ShowWindow(H[k], SW_HIDE)
    pump(0.25)


def C(key):
    return CENTERS[key]


def get_text(hwnd):
    buf = ctypes.create_unicode_buffer(512)
    USER32.SendMessageW(hwnd, WM_GETTEXT, 512, ctypes.addressof(buf))
    return buf.value


def show(key):
    USER32.ShowWindow(H[key], SW_SHOW)
    USER32.SetForegroundWindow(H[key])
    pump(0.28)


def hide(key):
    USER32.ShowWindow(H[key], SW_HIDE)
    pump(0.12)


def neutral_move(x, y):
    """Route through a neutral corridor so passing windows do not summon balls."""
    cx, cy = cursor()
    corr = 1740
    if abs(cy - corr) > 10:
        move_to(cx, corr, steps=max(4, min(26, int(abs(corr - cy) / 40) + 2)))
    if abs(x - cx) > 10:
        move_to(x, corr, steps=max(4, min(30, int(abs(x - cx) / 45) + 2)))
    if abs(y - corr) > 6:
        move_to(x, y, steps=max(4, min(26, int(abs(y - corr) / 40) + 2)))
    pump(0.05)


def neutral_click(x, y):
    neutral_move(x, y)
    click_at(x, y, steps=4)
    pump(0.22)


PARK = (3060, 1760)


def park(extra=0.55):
    neutral_move(*PARK)
    pump(extra)


def hot_point(r):
    return (r[2] - 100, (r[1] + r[3]) // 2)


def goto_hot_and_show(r, wait=1.4):
    hx, hy = hot_point(r)
    neutral_move(hx, hy)
    ok, dt = wait_until(ball_visible, wait)
    if ok:
        pump(0.34)  # finish 220 ms animation
    return ok, dt


def ball_rect():
    return rect_of(BALL)


def click_ball(button="left"):
    r = ball_rect()
    cx, cy = (r[0] + r[2]) // 2, (r[1] + r[3]) // 2
    click_at(cx, cy, button, steps=10)


def caption_point(key, which):
    vis = visible_rect(H[key])
    # Windows 11 caption buttons are 46 DIP wide (half = 23 DIP), 32 DIP tall.
    # Measured on this 200% DPI session: buttons are 92 px wide, not SM_CXSIZE.
    unit = round(23 * SCALE)  # half caption button width in physical px
    off = {"close": unit, "max": unit * 3, "min": unit * 5}[which]
    return (vis[2] - int(off), vis[1] + int(round(16 * SCALE)))


HOST_WINDOWS = []


def is_desktop_hit(hwnd):
    return class_name(hwnd) in ("Progman", "WorkerW", "SHELLDLL_DefView", "SysListView32")


def clear_host_windows():
    """Minimize real apps (the chat host) covering the desktop so the desktop
    and taskbar scenarios behave like a normal, empty desktop."""
    for _ in range(4):
        hit = root_window_at(*PARK)
        if not hit or is_desktop_hit(hit) or hit in H.values():
            break
        if hit in HOST_WINDOWS:
            break
        HOST_WINDOWS.append(hit)
        USER32.ShowWindow(hit, 6)  # SW_MINIMIZE
        pump(0.5)


# =====================================================================
def run_tests():
    global CURSOR_HOME
    CURSOR_HOME = cursor()
    print("ShakeLock online simulation | screen=%dx%d scale=%.2f ball=%dx%d gap=%d hot_inner=%d" %
          (SW, SH, SCALE, BALL_W, BALL_H, GAP, HOT_INNER))
    print("ball hwnd=%s pid=%s" % (BALL, BALL_PID.value))

    group("T00 环境与常驻存活")
    check("运行中的 ShakeLock 进程存在且球窗口已创建", bool(BALL) and is_alive(BALL_PID.value), "pid=%d" % BALL_PID.value)
    check("球窗口消息循环可响应 (SendMessageTimeout)", bool(BALL) and responsive(BALL), "")
    clear_host_windows()
    park(0.9)
    check("桌面就绪且无遗留锁球", (not ball_visible()) and is_desktop_hit(root_window_at(*PARK)),
          "park_hit=%s" % class_name(root_window_at(*PARK)))
    check("无用户退出标记", not os.path.exists(os.path.join(HERE, "..", "ShakeLock.user-exit")), "")
    nid = NOTIFYICONIDENTIFIER()
    nid.cbSize = ctypes.sizeof(NOTIFYICONIDENTIFIER)
    nid.hWnd = BALL
    nid.uID = 1
    tr = RECT()
    hr = SHELL32.Shell_NotifyIconGetRect(ctypes.byref(nid), ctypes.byref(tr))
    check("托盘图标已注册 (Shell_NotifyIconGetRect)", hr == 0, "hr=0x%08x rect=%s" % (hr & 0xFFFFFFFF, (tr.left, tr.top, tr.right, tr.bottom)))

    # ----------------------------------------------------------------
    group("T01 桌面/任务栏空白处不误弹")
    park(0.7)
    hit = root_window_at(*PARK)
    note("park 点命中窗口", "class=%s title=%r rect=%s" % (class_name(hit), window_text(hit), rect_of(hit)))
    check("桌面空白处悬停不出现锁球", not ball_visible(), "class=%s" % class_name(hit))
    click_at(PARK[0] - 40, PARK[1] + 20, steps=4)
    pump(0.5)
    check("桌面空白处点击后不出现锁球且进程正常", (not ball_visible()) and responsive(BALL), "")
    tray = USER32.FindWindowW("Shell_TrayWnd", None)
    tray_rect = rect_of(tray) if tray else (0, SH - 96, SW, SH)
    note("任务栏矩形", str(tray_rect))
    tx = tray_rect[0] + 320
    ty = (tray_rect[1] + tray_rect[3]) // 2
    move_to(tx, ty, steps=14)
    pump(0.65)
    check("任务栏上悬停不出现锁球", not ball_visible(), "point=(%d,%d) hit=%s" % (tx, ty, class_name(root_window_at(tx, ty))))

    # ----------------------------------------------------------------
    group("T02 普通播放器悬停唤出/离开淡出")
    show("player")
    r = rect_of(H["player"])
    note("播放器窗口矩形", "rect=%s class=%s title=%r" % (r, class_name(H["player"]), window_text(H["player"])))
    hx, hy = hot_point(r)
    park(0.3)
    neutral_move(hx, hy)
    ok, dt = wait_until(ball_visible, 1.4)
    check("靠近右边缘内侧(120px 逻辑热区)锁球出现", ok, "appear=%.0fms" % (dt * 1000))
    pump(0.34)
    br = ball_rect()
    exp_x = r[2] + GAP
    exp_y = (r[1] + r[3]) // 2 - BALL_H // 2
    check("锁球位于窗口右侧并垂直居中", abs(br[0] - exp_x) <= 2 and abs(br[1] - exp_y) <= 2,
          "ball=%s expected=(%d,%d,%d,%d)" % (br, exp_x, exp_y, exp_x + BALL_W, exp_y + BALL_H))
    check("锁球尺寸符合 200%% DPI 缩放 (72x144)", (br[2] - br[0], br[3] - br[1]) == (BALL_W, BALL_H),
          "size=%dx%d" % (br[2] - br[0], br[3] - br[1]))
    mid = ((br[0] + br[2]) // 2, (br[1] + br[3]) // 2)
    move_to(mid[0], mid[1], steps=10)
    pump(0.28)
    check("鼠标移到锁球上时锁球不消失", ball_visible(), "cursor=%s" % (cursor(),))
    same, handles = arrow_cursor()
    check("悬停锁球显示普通箭头光标（不是转圈/等待）", same, "cursor_handle=0x%x arrow=0x%x" % (handles[0] or 0, handles[1] or 0))
    screenshot(br[0] - 70, br[1] - 60, (br[2] - br[0]) + 140, (br[3] - br[1]) + 120, "01_unlocked_ball.bmp")
    park(0.8)
    check("移出热区后锁球淡出并隐藏", not ball_visible(), "phase should be hidden")
    check("播放器未被意外置顶", not topmost(H["player"]), "")

    # ----------------------------------------------------------------
    group("T03 锁定后正常操作播放器")
    neutral_click(*C("player.play"))
    base_play = state["counts"]["player.play"]
    check("基线：未锁定时点击播放按钮生效", base_play == 1, "count=%d" % base_play)
    check("基线：播放器获得焦点", fg() == H["player"], "fg=%s" % fg())
    ok, info = goto_hot_and_show(rect_of(H["player"]))
    check("再次靠近右边缘锁球出现", ok, "%.0fms" % (info * 1000))
    click_ball("left")
    locked_ok, dt = wait_until(lambda: topmost(H["player"]), 0.8)
    check("左键点击锁球后窗口被置顶", locked_ok, "topmost=%.0fms" % (dt * 1000))
    check("锁定后锁球保持可见且仍在球上", ball_visible(), "")
    br = ball_rect()
    screenshot(br[0] - 70, br[1] - 60, (br[2] - br[0]) + 140, (br[3] - br[1]) + 120, "02_locked_ball.bmp")
    neutral_move(*C("player.vol"))
    pump(0.7)
    check("离开热区去操作按钮时锁球正常淡出", not ball_visible(), "")
    check("锁球淡出后窗口仍保持置顶", topmost(H["player"]), "")

    for act, label in (("vol", "音量+"), ("mute", "静音"), ("next", "下一个"), ("prev", "上一个")):
        before = state["counts"]["player." + act]
        neutral_click(*C("player." + act))
        after = state["counts"]["player." + act]
        check("锁定状态下点击「%s」按钮生效" % label, after == before + 1, "count %d->%d" % (before, after))
        check("点击「%s」后窗口仍置顶且播放器仍是焦点" % label, topmost(H["player"]) and fg() == H["player"],
              "topmost=%s fg=%s" % (topmost(H["player"]), "player" if fg() == H["player"] else fg()))
    before = state["counts"]["player.quality"]
    neutral_click(*C("player.quality"))
    after = state["counts"]["player.quality"]
    check("锁定状态下点击靠右的「画质」按钮生效", after == before + 1, "count %d->%d" % (before, after))
    check("点击画质按钮后仍置顶", topmost(H["player"]), "topmost=%s" % topmost(H["player"]))
    before = state["counts"]["player.play"]
    neutral_click(*C("player.play"))
    after = state["counts"]["player.play"]
    btn_text = window_text(WIDGETS["player.play"])
    check("锁定状态下再次点击播放/暂停生效且按钮文案切换", after == before + 1 and (("Playing" in btn_text) == (not state["paused"])),
          "count=%d text=%r paused=%s" % (after, btn_text, state["paused"]))
    neutral_click(*C("player.entry"))
    send_unicode("hi 123")
    pump(0.35)
    typed = get_text(WIDGETS["player.entry"])
    check("锁定状态下在输入框打字正常（unicode 输入）", typed == "hi 123", "entry=%r" % typed)
    check("打字后窗口仍置顶且焦点在播放器", topmost(H["player"]) and fg() == H["player"], "")

    # ----------------------------------------------------------------
    group("T04 锁定状态下切换到其他窗口与对话框")
    show("notes")
    neutral_click(*C("notes.noteA"))
    check("点击另一个窗口(笔记)按钮生效", state["counts"]["notes.noteA"] == 1, "count=%d" % state["counts"]["notes.noteA"])
    check("笔记窗口获得焦点", fg() == H["notes"], "fg=%s" % fg())
    check("被锁定的播放器仍在笔记窗口之上 (WS_EX_TOPMOST 保留)", topmost(H["player"]), "")
    neutral_click(*C("notes.noteB"))
    check("笔记窗口自身按钮继续可用", state["counts"]["notes.noteB"] == 1 and fg() == H["notes"], "")
    check("在笔记里点击不会解除播放器置顶", topmost(H["player"]) and not topmost(H["notes"]), "")
    neutral_click(*C("player.opendialog"))
    ok, _ = wait_until(lambda: state["dialog_open"] and USER32.IsWindowVisible(H["dialog"]), 0.8)
    check("锁定状态下播放器弹出对话框正常显示", ok, "visible=%s" % bool(USER32.IsWindowVisible(H["dialog"])))
    neutral_click(*C("dialog.ok"))
    ok, _ = wait_until(lambda: (not state["dialog_open"]) and not USER32.IsWindowVisible(H["dialog"]), 0.8)
    check("对话框 OK 按钮可点击并关闭", ok and state["counts"]["dialog.ok"] == 1, "count=%d" % state["counts"]["dialog.ok"])
    check("对话框关闭后播放器仍置顶", topmost(H["player"]), "")
    before = state["counts"]["player.play"]
    neutral_click(*C("player.play"))
    check("对话框关闭后播放器按钮继续可用", state["counts"]["player.play"] == before + 1 and fg() == H["player"],
          "count=%d" % state["counts"]["player.play"])

    ok, _ = goto_hot_and_show(rect_of(H["player"]))
    check("锁定状态下再次靠近右边缘可唤出锁球", ok, "")
    br = ball_rect()
    screenshot(br[0] - 70, br[1] - 60, (br[2] - br[0]) + 140, (br[3] - br[1]) + 120, "03_relock_ball.bmp")
    click_ball("left")
    unl, dt = wait_until(lambda: not topmost(H["player"]), 0.8)
    check("再次左键点击锁球解除置顶", unl, "unlock=%.0fms" % (dt * 1000))
    neutral_click(*C("notes.noteA"))
    check("解锁后笔记窗口可回到播放器之上（焦点切换正常）", fg() == H["notes"] and not topmost(H["player"]),
          "fg=%s topmost=%s" % (fg(), topmost(H["player"])))
    before = state["counts"]["player.play"]
    neutral_click(*C("player.play"))
    check("解锁后播放器仍可正常点击", state["counts"]["player.play"] == before + 1 and fg() == H["player"], "")
    park(0.5)

    # ----------------------------------------------------------------
    group("T05 右键暂时隐藏与重新武装")
    ok, _ = goto_hot_and_show(rect_of(H["player"]))
    check("右键暂隐前锁球已出现", ok, "")
    click_ball("right")
    hid, dt = wait_until(lambda: not ball_visible(), 0.9)
    check("右键点击锁球后暂时隐藏(非退出)", hid, "fade=%.0fms" % (dt * 1000))
    check("右键暂隐不改变窗口置顶状态", not topmost(H["player"]), "")
    check("右键暂隐后进程存活且托盘可用", is_alive(BALL_PID.value) and responsive(BALL), "")
    pump(0.7)
    check("鼠标仍停在热区附近时不会立刻重新弹出", not ball_visible(), "")
    park(0.45)
    ok, _ = goto_hot_and_show(rect_of(H["player"]))
    check("移出热区后重新靠近可再次唤出锁球", ok, "")
    click_ball("left")
    ok_lock, _ = wait_until(lambda: topmost(H["player"]), 0.8)
    check("重新武装后的锁球可正常锁定窗口", ok_lock, "")
    click_ball("left")
    ok_un, _ = wait_until(lambda: not topmost(H["player"]), 0.8)
    check("再次点击可解除锁定", ok_un, "")
    park(0.5)

    # ----------------------------------------------------------------
    group("T06 最大化/还原与标题栏关闭按钮")
    neutral_click(*C("player.play"))
    mp = caption_point("player", "max")
    click_caption(mp[0], mp[1])
    mx, _ = wait_until(lambda: bool(USER32.IsZoomed(H["player"])), 1.0)
    check("点击标题栏最大化按钮后窗口最大化", mx, "zoomed=%s" % bool(USER32.IsZoomed(H["player"])))
    check("最大化后仍非置顶", not topmost(H["player"]), "")
    rmax = rect_of(H["player"])
    mhx, mhy = hot_point(rmax)
    mhx = min(mhx, SW - 40)
    mhy = max(40, min(SH - 40, mhy))
    neutral_move(mhx, mhy)
    ok, dt = wait_until(ball_visible, 1.4)
    if ok:
        pump(0.34)
    check("最大化窗口右边缘可唤出锁球", ok, "rect=%s hot=(%d,%d) appear=%.0fms" % (rmax, mhx, mhy, dt * 1000))
    br = ball_rect()
    check("贴屏锁球自动翻到屏幕内侧，不越界", ok and br[0] >= 0 and br[2] <= SW and br[1] >= 0 and br[3] <= SH,
          "ball=%s screen=%dx%d" % (br, SW, SH))
    vr = visible_rect(H["player"])
    check("锁球不遮挡标题栏/关闭按钮区", br[1] > vr[1] + 120, "ball.top=%d title_top=%d" % (br[1], vr[1]))
    screenshot(SW - 300, 0, 300, 400, "04_maximized_topright.bmp")
    screenshot(br[0] - 60, br[1] - 60, (br[2] - br[0]) + 120, (br[3] - br[1]) + 120, "05_maximized_ball.bmp")
    rp = caption_point("player", "max")
    click_caption(rp[0], rp[1])
    rst, _ = wait_until(lambda: not USER32.IsZoomed(H["player"]), 1.0)
    check("点击还原按钮后窗口恢复", rst, "zoomed=%s" % bool(USER32.IsZoomed(H["player"])))
    check("还原后仍非置顶", not topmost(H["player"]), "")
    hid, _ = wait_until(lambda: not ball_visible(), 1.0)
    check("还原后鼠标位于标题栏外，锁球自动淡出", hid, "")
    before = state["counts"]["player.play"]
    neutral_click(*C("player.play"))
    check("最大化/还原后播放器按钮仍可用", state["counts"]["player.play"] == before + 1 and fg() == H["player"], "")

    park(0.3)
    show("close_test")
    rct = rect_of(H["close_test"])
    ok, _ = goto_hot_and_show(rct)
    check("待关闭窗口右边缘唤出锁球", ok, "rect=%s" % (rct,))
    screenshot(ball_rect()[0] - 60, ball_rect()[1] - 60, 190, 270, "06_close_target_ball.bmp")
    cp = caption_point("close_test", "close")
    click_caption(cp[0], cp[1])
    closed, _ = wait_until(lambda: not USER32.IsWindow(H["close_test"]), 1.2)
    check("锁球可见时点击窗口右上角 X 可正常关闭窗口", closed, "")
    hid, _ = wait_until(lambda: not ball_visible(), 1.0)
    check("目标窗口关闭后锁球自动淡出", hid, "")
    check("关闭窗口后 ShakeLock 进程仍存活", is_alive(BALL_PID.value) and responsive(BALL), "")
    before = state["counts"]["player.play"]
    neutral_click(*C("player.play"))
    check("关闭其他窗口后播放器仍可正常操作", state["counts"]["player.play"] == before + 1, "")

    # ----------------------------------------------------------------
    group("T07 锁定窗口的最小化/还原/关闭")
    park(0.3)
    show("close_locked")
    rcl = rect_of(H["close_locked"])
    ok, _ = goto_hot_and_show(rcl)
    check("工作窗口右边缘唤出锁球", ok, "")
    click_ball("left")
    ok, _ = wait_until(lambda: topmost(H["close_locked"]), 0.8)
    check("工作窗口锁定成功", ok, "")
    np_ = caption_point("close_locked", "min")
    note("T07 最小化点击前", "rect=%s vis=%s point=%s hit=%s" %
         (rect_of(H["close_locked"]), visible_rect(H["close_locked"]), np_, class_name(root_window_at(*np_))))
    click_caption(np_[0], np_[1])
    mn, _ = wait_until(lambda: bool(USER32.IsIconic(H["close_locked"])), 1.0)
    note("T07 最小化点击后", "iconic=%s zoomed=%s fg=%s cursor=%s hit=%s" %
         (bool(USER32.IsIconic(H["close_locked"])), bool(USER32.IsZoomed(H["close_locked"])), fg(), cursor(),
          class_name(root_window_at(*cursor()))))
    check("点击最小化按钮后窗口最小化", mn, "iconic=%s" % bool(USER32.IsIconic(H["close_locked"])))
    hid, _ = wait_until(lambda: not ball_visible(), 1.1)
    check("目标窗口最小化后锁球淡出", hid, "")
    check("最小化后 ShakeLock 仍响应", responsive(BALL), "")
    USER32.ShowWindow(H["close_locked"], SW_RESTORE)
    pump(0.5)
    check("窗口已还原可见", USER32.IsWindowVisible(H["close_locked"]) and not USER32.IsIconic(H["close_locked"]), "")
    wx, wy = C("close_locked.work")
    raw = USER32.WindowFromPoint(POINT(wx, wy))
    note("T07 还原后点击前", "rect=%s vis=%s iconic=%s fg=%s (locked=%s player=%s notes=%s) work_center=%s btn_rect=%s btn_visible=%s raw_hit=%s raw_is_btn=%s enabled=%s" %
         (rect_of(H["close_locked"]), visible_rect(H["close_locked"]), bool(USER32.IsIconic(H["close_locked"])),
          fg(), fg() == H["close_locked"], fg() == H["player"], fg() == H["notes"], C("close_locked.work"),
          rect_of(WIDGETS["close_locked.work"]), bool(USER32.IsWindowVisible(WIDGETS["close_locked.work"])),
          class_name(raw), raw == WIDGETS["close_locked.work"], bool(USER32.IsWindowEnabled(H["close_locked"]))))
    neutral_click(wx, wy)
    note("T07 还原后点击后", "work_count=%d fg=%s" % (state["counts"]["close_locked.work"], fg()))
    check("还原后窗口内按钮可点击", state["counts"]["close_locked.work"] == 1 and fg() == H["close_locked"], "")
    rcl = rect_of(H["close_locked"])
    ok, _ = goto_hot_and_show(rcl)
    check("还原后再次靠近右边缘可唤出锁球", ok, "")
    before_lock = topmost(H["close_locked"])
    click_ball("left")
    flip, _ = wait_until(lambda: topmost(H["close_locked"]) != before_lock, 0.8)
    after_lock = topmost(H["close_locked"])
    check("还原后点击锁球可正确切换置顶状态", flip, "topmost %s -> %s" % (before_lock, after_lock))
    if not after_lock:
        click_ball("left")
        again, _ = wait_until(lambda: topmost(H["close_locked"]), 0.8)
        check("再次点击重新锁定以便测试关闭", again, "")
    hp = H["close_locked"]
    USER32.PostMessageW(hp, WM_CLOSE, 0, 0)
    closed, _ = wait_until(lambda: not USER32.IsWindow(hp), 1.2)
    check("被锁定的窗口可直接关闭（无需先解锁）", closed, "")
    hid, _ = wait_until(lambda: not ball_visible(), 1.1)
    check("被锁窗口关闭后锁球淡出", hid, "")
    check("关闭被锁窗口后 ShakeLock 进程存活可响应", is_alive(BALL_PID.value) and responsive(BALL), "")
    before = state["counts"]["player.play"]
    neutral_click(*C("player.play"))
    check("关闭被锁窗口后其他窗口操作正常", state["counts"]["player.play"] == before + 1 and fg() == H["player"], "")

    # ----------------------------------------------------------------
    group("T08 全屏无边框视频（贴屏内侧锁球）")
    hide("player")
    hide("notes")
    pump(0.2)
    show("fs")
    fr = rect_of(H["fs"])
    note("全屏窗口属性", "rect=%s visible_rect=%s class=%s title=%r ex=0x%x style=0x%x" %
         (fr, visible_rect(H["fs"]), class_name(H["fs"]), window_text(H["fs"]),
          USER32.GetWindowLongPtrW(H["fs"], GWL_EXSTYLE) & 0xFFFFFFFF,
          USER32.GetWindowLongPtrW(H["fs"], GWL_STYLE) & 0xFFFFFFFF))
    check("全屏窗口覆盖整个屏幕", fr[0] <= 0 and fr[1] <= 0 and fr[2] >= SW and fr[3] >= SH, "rect=%s" % (fr,))
    park(0.2)
    move_to(SW - 100, SH // 2, steps=16)
    ok, dt = wait_until(ball_visible, 1.4)
    if ok:
        pump(0.34)
    check("全屏窗口右边缘可唤出锁球", ok, "appear=%.0fms" % (dt * 1000))
    br = ball_rect()
    exp_x = SW - BALL_W - GAP
    exp_y = SH // 2 - BALL_H // 2
    check("全屏时锁球自动翻到屏幕右边缘内侧", abs(br[0] - exp_x) <= 2 and abs(br[1] - exp_y) <= 2 and br[2] <= SW,
          "ball=%s expected x=%d" % (br, exp_x))
    screenshot(br[0] - 80, br[1] - 60, (br[2] - br[0]) + 140, (br[3] - br[1]) + 120, "07_fullscreen_ball.bmp")
    click_ball("left")
    ok, _ = wait_until(lambda: topmost(H["fs"]), 0.8)
    check("全屏窗口可被锁定置顶", ok, "")
    neutral_click(*C("fs.play"))
    check("全屏锁定状态下点击底部播放按钮生效", state["counts"]["fs.play"] == 1, "count=%d" % state["counts"]["fs.play"])
    check("全屏点击播放后仍置顶且按钮文案更新", topmost(H["fs"]) and "Playing" in window_text(WIDGETS["fs.play"]),
          "text=%r" % window_text(WIDGETS["fs.play"]))
    hid, _ = wait_until(lambda: not ball_visible(), 1.0)
    check("全屏下离开右边缘锁球淡出", hid, "")
    move_to(SW - 100, SH // 2, steps=14)
    ok, _ = wait_until(ball_visible, 1.4)
    if ok:
        pump(0.34)
    check("全屏下再次靠近右边缘锁球出现", ok, "")
    click_ball("left")
    ok, _ = wait_until(lambda: not topmost(H["fs"]), 0.8)
    check("全屏下再次点击锁球解除置顶", ok, "")
    neutral_click(*C("fs.play"))
    check("解除置顶后全屏播放按钮继续可用", state["counts"]["fs.play"] == 2, "count=%d" % state["counts"]["fs.play"])
    USER32.SetWindowPos(H["fs"], HWND_TOPMOST, 0, 0, 0, 0, SWP_NOMOVE | SWP_NOSIZE | SWP_NOACTIVATE)
    pump(0.3)
    check("场景准备：模拟全屏游戏自身置顶", topmost(H["fs"]), "")
    move_to(SW - 100, SH // 2, steps=12)
    ok, _ = wait_until(ball_visible, 1.4)
    if ok:
        pump(0.34)
    check("已置顶的全屏窗口上方仍能唤出锁球", ok, "")
    click_ball("left")
    ok, _ = wait_until(lambda: not topmost(H["fs"]), 0.8)
    check("对已置顶窗口点击锁球按实时状态解锁（不叠加置顶）", ok, "topmost=%s" % topmost(H["fs"]))
    neutral_click(*C("fs.exit"))
    ok, _ = wait_until(lambda: not USER32.IsWindowVisible(H["fs"]), 1.0)
    check("全屏退出按钮可点击并退出全屏", ok and state["counts"]["fs.exit"] == 1, "")
    hid, _ = wait_until(lambda: not ball_visible(), 1.0)
    check("退出全屏后锁球淡出", hid, "")
    check("退出全屏后进程存活", is_alive(BALL_PID.value) and responsive(BALL), "")

    # ----------------------------------------------------------------
    group("T09 过滤场景（小弹窗/工具窗/无标题浮层/截图界面）")
    park(0.4)
    show("small")
    rs = rect_of(H["small"])
    note("小弹窗矩形", "rect=%s size=%dx%d" % (rs, rs[2] - rs[0], rs[3] - rs[1]))
    neutral_move(*hot_point(rs))
    pump(0.65)
    check("小尺寸弹窗右边缘不出现锁球", not ball_visible(), "size=%dx%d" % (rs[2] - rs[0], rs[3] - rs[1]))
    hide("small")
    park(0.3)
    show("tool")
    rt = rect_of(H["tool"])
    ex_tool = USER32.GetWindowLongPtrW(H["tool"], GWL_EXSTYLE) & 0xFFFFFFFF
    note("工具窗属性", "rect=%s ex=0x%x toolwindow=%s" % (rt, ex_tool, bool(ex_tool & WS_EX_TOOLWINDOW)))
    neutral_move(*hot_point(rt))
    pump(0.65)
    check("WS_EX_TOOLWINDOW 工具窗不出现锁球", (not ball_visible()) and bool(ex_tool & WS_EX_TOOLWINDOW), "ex=0x%x" % ex_tool)
    hide("tool")
    park(0.3)
    show("untitled")
    ru = rect_of(H["untitled"])
    note("无标题浮层属性", "rect=%s title=%r class=%s" % (ru, window_text(H["untitled"]), class_name(H["untitled"])))
    neutral_move(*hot_point(ru))
    pump(0.65)
    check("无标题且非全屏的浮层不出现锁球", (not ball_visible()) and window_text(H["untitled"]) == "", "")
    hide("untitled")
    park(0.3)
    prev_fg = fg()
    for vk in (VK_LWIN, VK_SHIFT, VK_S):
        send_key_event(vk)
        time.sleep(0.02)
    for vk in (VK_S, VK_SHIFT, VK_LWIN):
        send_key_event(vk, True)
        time.sleep(0.02)
    overlay_hwnd = 0
    t0 = time.time()
    while time.time() - t0 < 2.5:
        pump(0.08)
        cand = fg()
        cnat = root_window_at(SW // 2, SH // 2)
        for hnd in (cand, cnat):
            if hnd and hnd != H["player"] and (class_name(hnd) == "ScreenClippingHost" or
                                                "screen clipping" in window_text(hnd).lower() or
                                                "snipping" in window_text(hnd).lower() or
                                                "\u622a\u56fe" in window_text(hnd)):
                overlay_hwnd = hnd
                break
        if overlay_hwnd:
            break
    if overlay_hwnd:
        note("真实截图浮层", "class=%s title=%r rect=%s fg_before=%s" %
             (class_name(overlay_hwnd), window_text(overlay_hwnd), rect_of(overlay_hwnd), prev_fg))
        screenshot(SW // 2 - 400, SH // 2 - 250, 800, 500, "08_screen_clipping_overlay.bmp")
        move_to(SW - 120, SH // 2, steps=12)
        pump(0.7)
        check("真实 Win+Shift+S 截图界面悬停右边缘不出现锁球", not ball_visible(), "class=%s" % class_name(overlay_hwnd))
        move_to(SW // 2, SH // 2, steps=8)
        pump(0.4)
        check("在截图遮罩中部移动也不出现锁球", not ball_visible(), "")
        send_key_event(VK_ESCAPE)
        pump(0.8)
        note("截图浮层关闭", "fg=%s class=%s" % (fg(), class_name(fg()) if fg() else ""))
    else:
        note("真实 Win+Shift+S 截图浮层", "未能唤出（可能被系统策略/远程会话禁用），改用标题模拟窗口验证")
        park(0.3)
        show("shot_sim")
        rs2 = rect_of(H["shot_sim"])
        neutral_move(*hot_point(rs2))
        pump(0.65)
        check("截图工具标题窗口不出现锁球", not ball_visible(), "title=%r class=%s" % (window_text(H["shot_sim"]), class_name(H["shot_sim"])))
        hide("shot_sim")
        park(0.3)

    # ----------------------------------------------------------------
    group("T10 收尾综合检查")
    show("player")
    before = state["counts"]["player.play"]
    neutral_click(*C("player.play"))
    check("全部场景结束后播放器按钮仍正常", state["counts"]["player.play"] == before + 1 and fg() == H["player"], "")
    check("ShakeLock 进程未崩溃/未重启（PID 一致）", is_alive(BALL_PID.value) and USER32.FindWindowW("ShakeLockBallClass", None) == BALL,
          "pid=%d" % BALL_PID.value)
    check("主消息循环未卡死（隐藏球窗口仍可响应 WM_NULL）", responsive(BALL), "")
    check("全程未产生 ShakeLock.user-exit 标记", not os.path.exists(os.path.join(HERE, "..", "ShakeLock.user-exit")), "")
    nid2 = NOTIFYICONIDENTIFIER()
    nid2.cbSize = ctypes.sizeof(NOTIFYICONIDENTIFIER)
    nid2.hWnd = BALL
    nid2.uID = 1
    tr2 = RECT()
    hr2 = SHELL32.Shell_NotifyIconGetRect(ctypes.byref(nid2), ctypes.byref(tr2))
    check("托盘图标全程保持注册", hr2 == 0, "hr=0x%08x" % (hr2 & 0xFFFFFFFF))
    park(0.3)
    check("收尾时锁球处于隐藏状态", not ball_visible(), "")
    NOTES.append("说明：真实 Windows 锁屏(Win+L)需要用户凭据解锁，自动化未触发以免打断当前会话；"
                 "已通过锁定态窗口交互、已置顶全屏窗口、全屏/最大化、任务栏/桌面/截图遮罩等场景模拟线上使用。")


# ---------- main ----------
def final_report():
    passed = sum(1 for r in RESULTS if r["status"] == "PASS")
    failed = sum(1 for r in RESULTS if r["status"] == "FAIL")
    infos = sum(1 for r in RESULTS if r["status"] == "INFO")
    summary = {"time": time.strftime("%Y-%m-%d %H:%M:%S"), "screen": [SW, SH], "dpi_scale": SCALE,
               "ball_size": [BALL_W, BALL_H], "pid": BALL_PID.value,
               "pass": passed, "fail": failed, "info": infos, "results": RESULTS, "notes": NOTES}
    with open(os.path.join(HERE, "results_online_sim.json"), "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)
    lines = ["# ShakeLock 线上环境模拟测试报告", "",
             "- 时间：%s" % summary["time"],
             "- 屏幕：%dx%d @ %.0f%%（缩放 %.2f）" % (SW, SH, SCALE * 100, SCALE),
             "- 锁球尺寸：%dx%d px；ShakeLock PID：%d" % (BALL_W, BALL_H, BALL_PID.value),
             "- 结果：**%d 通过 / %d 失败 / %d 信息**" % (passed, failed, infos), ""]
    last = None
    for r in RESULTS:
        if r["group"] != last:
            lines.append("")
            lines.append("## " + r["group"])
            lines.append("")
            last = r["group"]
        mark = {"PASS": "\u2705 PASS", "FAIL": "\u274c FAIL", "INFO": "\u2139\ufe0f INFO"}[r["status"]]
        lines.append("- %s — %s%s" % (mark, r["check"], ("；`" + r["detail"] + "`") if r["detail"] else ""))
    if NOTES:
        lines.append("")
        lines.append("## 备注")
        lines.append("")
        for n in NOTES:
            lines.append("- " + n)
    with open(os.path.join(HERE, "report_online_sim.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print("\n==== SUMMARY: %d PASS / %d FAIL / %d INFO ====" % (passed, failed, infos))
    for r in RESULTS:
        if r["status"] == "FAIL":
            print("  FAIL: [%s] %s | %s" % (r["group"], r["check"], r["detail"]))


def cleanup():
    for k, hwnd in list(H.items()):
        try:
            USER32.ShowWindow(hwnd, SW_HIDE)
        except Exception:
            pass
    try:
        if CURSOR_HOME:
            ax = round(CURSOR_HOME[0] * 65535 / (SW - 1))
            ay = round(CURSOR_HOME[1] * 65535 / (SH - 1))
            send_mouse(MOUSEEVENTF_MOVE | MOUSEEVENTF_ABSOLUTE, ax, ay)
    except Exception:
        pass
    for hwnd in reversed(HOST_WINDOWS):
        try:
            USER32.ShowWindow(hwnd, SW_RESTORE)
            USER32.SetForegroundWindow(hwnd)
        except Exception:
            pass


if __name__ == "__main__":
    err = None
    try:
        build_windows()
        run_tests()
    except Exception:
        err = traceback.format_exc()
        print(err)
        RESULTS.append({"group": CURRENT["group"], "check": "runner exception", "status": "FAIL", "detail": err})
    finally:
        cleanup()
        final_report()
    sys.exit(0 if all(r["status"] != "FAIL" for r in RESULTS) else 1)
