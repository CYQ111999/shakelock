"""Capture real ShakeLock interaction frames and encode hero visuals.

Creates a clean demo scene (a mock video window + a notification window) above the
desktop, then drives the real ShakeLock.exe via real mouse movement/clicks.
Outputs docs/demo.mp4, docs/demo.gif, docs/hero.png, docs/unlocked.png,
docs/lock-closeup.png. Requires Pillow and imageio-ffmpeg (D:\\workbuddy工作文档\\_pylibs).
"""
import ctypes
import os
import shutil
import subprocess
import sys
import time
from ctypes import wintypes

sys.path.insert(0, r"D:\workbuddy工作文档\_pylibs")
from PIL import Image, ImageDraw, ImageFont

u = ctypes.windll.user32
g = ctypes.windll.gdi32
k = ctypes.windll.kernel32
u.SetProcessDPIAware()

HERE = os.path.dirname(os.path.abspath(__file__))
DOCS = os.path.join(HERE, "docs")
FRAMES = os.path.join(DOCS, "_frames")
FFMPEG = r"D:\workbuddy工作文档\_pylibs\imageio_ffmpeg\binaries\ffmpeg-win-x86_64-v9.0.2.exe"

# --- ctypes setup ---
class RECT(ctypes.Structure):
    _fields_ = [("left", wintypes.LONG), ("top", wintypes.LONG),
                ("right", wintypes.LONG), ("bottom", wintypes.LONG)]
class POINT(ctypes.Structure):
    _fields_ = [("x", wintypes.LONG), ("y", wintypes.LONG)]
class MSG(ctypes.Structure):
    _fields_ = [("hwnd", wintypes.HWND), ("message", wintypes.UINT),
                ("wParam", ctypes.c_size_t), ("lParam", ctypes.c_ssize_t),
                ("time", wintypes.DWORD), ("pt", POINT), ("lPrivate", wintypes.DWORD)]
class WNDCLASSW(ctypes.Structure):
    _fields_ = [("style", wintypes.UINT), ("lpfnWndProc", ctypes.c_void_p),
                ("cbClsExtra", ctypes.c_int), ("cbWndExtra", ctypes.c_int),
                ("hInstance", wintypes.HANDLE), ("hIcon", wintypes.HANDLE),
                ("hCursor", wintypes.HANDLE), ("hbrBackground", wintypes.HANDLE),
                ("lpszMenuName", wintypes.LPCWSTR), ("lpszClassName", wintypes.LPCWSTR)]
class BITMAPINFOHEADER(ctypes.Structure):
    _fields_ = [("biSize", wintypes.DWORD), ("biWidth", wintypes.LONG),
                ("biHeight", wintypes.LONG), ("biPlanes", wintypes.WORD),
                ("biBitCount", wintypes.WORD), ("biCompression", wintypes.DWORD),
                ("biSizeImage", wintypes.DWORD), ("biXPelsPerMeter", wintypes.LONG),
                ("biYPelsPerMeter", wintypes.LONG), ("biClrUsed", wintypes.DWORD),
                ("biClrImportant", wintypes.DWORD)]
class BITMAPINFO(ctypes.Structure):
    _fields_ = [("bmiHeader", BITMAPINFOHEADER), ("bmiColors", wintypes.DWORD * 3)]
class PAINTSTRUCT(ctypes.Structure):
    _fields_ = [("hdc", wintypes.HDC), ("fErase", wintypes.BOOL),
                ("rcPaint", RECT), ("fRestore", wintypes.BOOL),
                ("fIncUpdate", wintypes.BOOL), ("rgbReserved", ctypes.c_ubyte * 32)]

WNDPROC = ctypes.WINFUNCTYPE(ctypes.c_ssize_t, wintypes.HWND, wintypes.UINT,
                             ctypes.c_size_t, ctypes.c_ssize_t)
u.DefWindowProcW.argtypes = [wintypes.HWND, wintypes.UINT, ctypes.c_size_t, ctypes.c_ssize_t]
u.DefWindowProcW.restype = ctypes.c_ssize_t
u.SetWindowPos.argtypes = [wintypes.HWND, wintypes.HWND, ctypes.c_int, ctypes.c_int,
                           ctypes.c_int, ctypes.c_int, wintypes.UINT]
u.GetWindowRect.argtypes = [wintypes.HWND, ctypes.POINTER(RECT)]
u.WindowFromPoint.argtypes = [POINT]
u.WindowFromPoint.restype = wintypes.HWND
u.GetAncestor.argtypes = [wintypes.HWND, wintypes.UINT]
u.GetAncestor.restype = wintypes.HWND
u.GetDC.argtypes = [wintypes.HWND]
u.GetDC.restype = wintypes.HDC
u.ReleaseDC.argtypes = [wintypes.HWND, wintypes.HDC]
g.CreateCompatibleDC.argtypes = [wintypes.HDC]
g.CreateCompatibleDC.restype = wintypes.HDC
g.DeleteDC.argtypes = [wintypes.HDC]
g.CreateDIBSection.argtypes = [wintypes.HDC, ctypes.POINTER(BITMAPINFO), wintypes.UINT,
                               ctypes.POINTER(ctypes.c_void_p), wintypes.HANDLE, wintypes.DWORD]
g.CreateDIBSection.restype = wintypes.HBITMAP
g.SelectObject.argtypes = [wintypes.HDC, wintypes.HGDIOBJ]
g.SelectObject.restype = wintypes.HGDIOBJ
g.DeleteObject.argtypes = [wintypes.HGDIOBJ]
g.BitBlt.argtypes = [wintypes.HDC, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int,
                     wintypes.HDC, ctypes.c_int, ctypes.c_int, wintypes.DWORD]
g.CreateSolidBrush.argtypes = [wintypes.COLORREF]
g.CreateSolidBrush.restype = wintypes.HBRUSH
g.Polygon.argtypes = [wintypes.HDC, ctypes.c_void_p, ctypes.c_int]
g.CreatePen.argtypes = [ctypes.c_int, ctypes.c_int, wintypes.COLORREF]
g.CreatePen.restype = wintypes.HPEN
u.CreateWindowExW.argtypes = [wintypes.DWORD, wintypes.LPCWSTR, wintypes.LPCWSTR, wintypes.DWORD,
                              ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int,
                              wintypes.HWND, wintypes.HMENU, wintypes.HINSTANCE, wintypes.LPVOID]
u.CreateWindowExW.restype = wintypes.HWND
u.RegisterClassW.argtypes = [ctypes.POINTER(WNDCLASSW)]
u.RegisterClassW.restype = wintypes.ATOM
u.SetForegroundWindow.argtypes = [wintypes.HWND]
u.GetForegroundWindow.restype = wintypes.HWND
u.ShowWindow.argtypes = [wintypes.HWND, ctypes.c_int]
u.DestroyWindow.argtypes = [wintypes.HWND]
u.FillRect.argtypes = [wintypes.HDC, ctypes.POINTER(RECT), wintypes.HBRUSH]
g.Rectangle.argtypes = [wintypes.HDC, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int]
g.Ellipse.argtypes = [wintypes.HDC, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int]
g.SetTextColor.argtypes = [wintypes.HDC, wintypes.COLORREF]
g.SetBkMode.argtypes = [wintypes.HDC, ctypes.c_int]
g.CreateFontW.argtypes = [ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int,
                          wintypes.DWORD, wintypes.DWORD, wintypes.DWORD, wintypes.DWORD,
                          wintypes.DWORD, wintypes.DWORD, wintypes.DWORD, wintypes.DWORD,
                          wintypes.LPCWSTR]
g.CreateFontW.restype = wintypes.HFONT
u.DrawTextW.argtypes = [wintypes.HDC, wintypes.LPCWSTR, ctypes.c_int,
                        ctypes.POINTER(RECT), wintypes.UINT]
u.BeginPaint.argtypes = [wintypes.HWND, ctypes.POINTER(PAINTSTRUCT)]
u.BeginPaint.restype = wintypes.HDC
u.EndPaint.argtypes = [wintypes.HWND, ctypes.POINTER(PAINTSTRUCT)]
u.PeekMessageW.argtypes = [ctypes.POINTER(MSG), wintypes.HWND, wintypes.UINT,
                           wintypes.UINT, wintypes.UINT]
u.TranslateMessage.argtypes = [ctypes.POINTER(MSG)]
u.DispatchMessageW.argtypes = [ctypes.POINTER(MSG)]

# --- geometry (physical pixels, 3200x2000 @200% DPI) ---
CROP = (368, 345, 2304, 1296)  # 16:9 region containing demo window + lock ball
VIDEO = (520, 430, 1760, 990)  # x, y, w, h  -> right=2280, center_y=925
POPUP = (1800, 980, 760, 420)  # notification: partly overlaps video, partly visible
BALL_X, BALL_Y, BALL_W, BALL_H = 2296, 853, 72, 144
BALL_CENTER = (BALL_X + BALL_W // 2, BALL_Y + BALL_H // 2)

HWND_TOPMOST = ctypes.c_void_p(-1).value
HWND_NOTOPMOST = ctypes.c_void_p(-2).value
SWP_NOSIZE, SWP_NOMOVE, SWP_SHOWWINDOW, SWP_NOACTIVATE = 1, 2, 0x40, 0x10
SRCCOPY = 0x00CC0020
WM_PAINT = 0x000F
WM_DESTROY = 0x0002
pm = 0

def rgb(r, g_, b):
    return r | (g_ << 8) | (b << 16)

def text(dc, s, x, y, w, h, size, color, bold=False, align=0):
    font = g.CreateFontW(-int(size), 0, 0, 0, 700 if bold else 400, 0, 0, 0,
                         1, 0, 0, 0, 0, "Segoe UI")
    old = g.SelectObject(dc, font)
    g.SetTextColor(dc, color)
    g.SetBkMode(dc, 1)
    rc = RECT(x, y, x + w, y + h)
    u.DrawTextW(dc, s, -1, ctypes.byref(rc), align)
    g.SelectObject(dc, old)
    g.DeleteObject(font)

def paint_backdrop(hwnd):
    ps = PAINTSTRUCT()
    dc = u.BeginPaint(hwnd, ctypes.byref(ps))
    br = g.CreateSolidBrush(rgb(13, 16, 28))
    u.FillRect(dc, ctypes.byref(ps.rcPaint), br)
    g.DeleteObject(br)
    # subtle accent glows
    for cx, cy, rad, clr in [(480, 380, 420, rgb(24, 34, 62)), (2860, 1580, 500, rgb(28, 26, 58))]:
        br = g.CreateSolidBrush(clr)
        old = g.SelectObject(dc, br)
        g.Ellipse(dc, cx - rad, cy - rad, cx + rad, cy + rad)
        g.SelectObject(dc, old)
        g.DeleteObject(br)
    u.EndPaint(hwnd, ctypes.byref(ps))

def paint_video(hwnd):
    ps = PAINTSTRUCT()
    dc = u.BeginPaint(hwnd, ctypes.byref(ps))
    x, y, w, h = VIDEO
    # Title bar
    br = g.CreateSolidBrush(rgb(24, 27, 38))
    rc = RECT(0, 0, w, 72)
    u.FillRect(dc, ctypes.byref(rc), br); g.DeleteObject(br)
    text(dc, "Video Player  —  Watching a lecture", 32, 16, 1200, 44, 26, rgb(230, 235, 248), True)
    # three window buttons (mock)
    for i, c in enumerate([rgb(235, 95, 87), rgb(245, 190, 70), rgb(90, 200, 110)]):
        br = g.CreateSolidBrush(c)
        g.Ellipse(dc, w - 200 + i * 58, 24, w - 176 + i * 58, 48)
        g.DeleteObject(br)
    # Video canvas
    br = g.CreateSolidBrush(rgb(18, 21, 34))
    rc = RECT(0, 72, w, h - 110)
    u.FillRect(dc, ctypes.byref(rc), br); g.DeleteObject(br)
    # abstract "video" blocks simulating a slide
    for i, (bx, by, bw, bh, col) in enumerate([
        (120, 150, 1760, 220, rgb(28, 36, 58)),
        (120, 420, 840, 460, rgb(32, 42, 68)),
        (1020, 420, 860, 460, rgb(30, 38, 62)),
    ]):
        br = g.CreateSolidBrush(col)
        rc = RECT(bx, by, bx + bw, by + bh)
        u.FillRect(dc, ctypes.byref(rc), br); g.DeleteObject(br)
    text(dc, "Keep this window above everything else", 170, 200, 1600, 100, 58, rgb(238, 242, 252), True)
    text(dc, "Hover near the right edge  ->  click the lock button", 170, 310, 1600, 60, 32, rgb(148, 168, 205))
    text(dc, "Chapter 03  /  Conditional Distributions", 170, 470, 800, 60, 34, rgb(200, 214, 240), True)
    text(dc, "A clean, distraction-free way to watch while AI agents\nand chat windows pop up in the background.",
         170, 550, 780, 220, 28, rgb(140, 158, 194))
    # play triangle
    br = g.CreateSolidBrush(rgb(240, 244, 255))
    old = g.SelectObject(dc, br)
    g.Ellipse(dc, 1300, 510, 1460, 670)
    g.SelectObject(dc, old)
    g.DeleteObject(br)
    br = g.CreateSolidBrush(rgb(28, 36, 58))
    old = g.SelectObject(dc, br)
    pts = (POINT * 3)(POINT(1355, 545), POINT(1355, 635), POINT(1425, 590))
    g.Polygon(dc, ctypes.byref(pts), 3)
    g.SelectObject(dc, old)
    g.DeleteObject(br)
    # Controls bar
    br = g.CreateSolidBrush(rgb(22, 25, 36))
    rc = RECT(0, h - 110, w, h)
    u.FillRect(dc, ctypes.byref(rc), br); g.DeleteObject(br)
    br = g.CreateSolidBrush(rgb(232, 158, 72))
    rc = RECT(60, h - 84, int(w * 0.56), h - 72)
    u.FillRect(dc, ctypes.byref(rc), br); g.DeleteObject(br)
    br = g.CreateSolidBrush(rgb(72, 80, 102))
    rc = RECT(int(w * 0.56), h - 84, w - 60, h - 72)
    u.FillRect(dc, ctypes.byref(rc), br); g.DeleteObject(br)
    text(dc, "12:34  /  45:00", 60, h - 62, 400, 44, 24, rgb(170, 184, 214))
    text(dc, "1080p   |   Playback   |   CC", w - 620, h - 62, 560, 44, 24, rgb(170, 184, 214), align=2)
    u.EndPaint(hwnd, ctypes.byref(ps))

def paint_popup(hwnd):
    ps = PAINTSTRUCT()
    dc = u.BeginPaint(hwnd, ctypes.byref(ps))
    w, h = POPUP[2], POPUP[3]
    br = g.CreateSolidBrush(rgb(36, 41, 58))
    u.FillRect(dc, ctypes.byref(ps.rcPaint), br); g.DeleteObject(br)
    text(dc, "New notification", 40, 36, w - 80, 60, 34, rgb(240, 244, 255), True, align=2)
    text(dc, "An AI agent opened another window", 40, 120, w - 80, 48, 26, rgb(176, 190, 220), align=2)
    text(dc, "Your video stays on top", 40, 172, w - 80, 48, 26, rgb(176, 190, 220), align=2)
    br = g.CreateSolidBrush(rgb(78, 140, 235))
    rc = RECT(w - 240, h - 100, w - 40, h - 44)
    u.FillRect(dc, ctypes.byref(rc), br); g.DeleteObject(br)
    text(dc, "Dismiss", w - 240, h - 92, 200, 48, 24, rgb(255, 255, 255), True, align=1)
    u.EndPaint(hwnd, ctypes.byref(ps))

def make_class(name, painter):
    cb = WNDPROC(lambda hwnd, msg, wp, lp: (
        (lambda: (painter(hwnd), 0)[1])() if msg == WM_PAINT else u.DefWindowProcW(hwnd, msg, wp, lp)))
    wc = WNDCLASSW(0, ctypes.cast(cb, ctypes.c_void_p), 0, 0, k.GetModuleHandleW(None),
                   0, 0, 0, None, name)
    u.RegisterClassW(ctypes.byref(wc))
    return wc.hInstance, cb  # keep cb alive

def pump():
    global pm
    msg = MSG()
    while u.PeekMessageW(ctypes.byref(msg), 0, 0, 0, 1):
        u.TranslateMessage(ctypes.byref(msg))
        u.DispatchMessageW(ctypes.byref(msg))
        pm += 1

def grab_crop():
    x, y, w, h = CROP
    screen = u.GetDC(0)
    mem = g.CreateCompatibleDC(screen)
    bmi = BITMAPINFO()
    bmi.bmiHeader.biSize = ctypes.sizeof(BITMAPINFOHEADER)
    bmi.bmiHeader.biWidth = w
    bmi.bmiHeader.biHeight = -h  # top-down
    bmi.bmiHeader.biPlanes = 1
    bmi.bmiHeader.biBitCount = 32
    ptr = ctypes.c_void_p()
    bmp = g.CreateDIBSection(mem, ctypes.byref(bmi), 0, ctypes.byref(ptr), 0, 0)
    old = g.SelectObject(mem, bmp)
    g.BitBlt(mem, 0, 0, w, h, screen, x, y, SRCCOPY)
    data = ctypes.string_at(ptr, w * h * 4)
    g.SelectObject(mem, old)
    g.DeleteObject(bmp)
    g.DeleteDC(mem)
    u.ReleaseDC(0, screen)
    return Image.frombuffer("RGB", (w, h), data, "raw", "BGRX", 0, 1).copy()

def click(down_flag, up_flag):
    u.mouse_event(down_flag, 0, 0, 0, 0)
    time.sleep(0.05)
    u.mouse_event(up_flag, 0, 0, 0, 0)

def main():
    os.makedirs(FRAMES, exist_ok=True)
    prev_fg = u.GetForegroundWindow()
    orig_pt = POINT()
    u.GetCursorPos(ctypes.byref(orig_pt))
    # Temporarily demote any fullscreen topmost window (e.g. a pinned video) so
    # our clean demo scene can sit in the normal Z-order band; restore at the end.
    covered = u.GetAncestor(u.WindowFromPoint(POINT(1500, 1000)), 2)
    covered_topmost = bool(u.GetWindowLongW(covered, -20) & 0x8) if covered else False

    keep = []
    keep.append(make_class("SLBackdrop", paint_backdrop))
    keep.append(make_class("SLVideo", paint_video))
    keep.append(make_class("SLPopup", paint_popup))
    inst = k.GetModuleHandleW(None)

    backdrop = u.CreateWindowExW(0, "SLBackdrop", "ShakeLock Demo Backdrop", 0x10000000,
                                 0, 0, 3200, 2000, 0, 0, inst, 0)  # WS_POPUP
    if covered_topmost:
        u.SetWindowPos(covered, HWND_NOTOPMOST, 0, 0, 0, 0, SWP_NOMOVE | SWP_NOSIZE)
    u.SetWindowPos(backdrop, 0, 0, 0, 3200, 2000, SWP_SHOWWINDOW)  # HWND_TOP of normal band
    vx, vy, vw, vh = VIDEO
    video = u.CreateWindowExW(0, "SLVideo", "Video Player", 0x10CF0000, vx, vy, vw, vh, 0, 0, inst, 0)
    u.SetWindowPos(video, 0, vx, vy, vw, vh, SWP_SHOWWINDOW)
    u.SetForegroundWindow(video)
    px, py, pw, ph = POPUP
    popup = u.CreateWindowExW(0, "SLPopup", "Notification", 0x10CF0000, px, py, pw, ph, 0, 0, inst, 0)
    u.ShowWindow(popup, 0)  # hidden initially
    pump()
    print("scene ready: covered=", covered, "covered_topmost=", covered_topmost,
          "video=", video, "topmost=", bool(u.GetWindowLongW(video, -20) & 0x8),
          "hit=", u.WindowFromPoint(POINT(1500, 1000)))

    fps = 20
    total = 5.0
    frames_n = int(fps * total)
    start = time.perf_counter()
    click_done = [False, False]
    popup_done = False
    saved = {}

    try:
        for i in range(frames_n):
            t = i / fps
            # Cursor choreography
            if t < 0.45:
                u.SetCursorPos(1400, 925)
            elif t < 1.35:
                p = (t - 0.45) / 0.9
                u.SetCursorPos(int(1400 + (2200 - 1400) * min(p, 1)), 925)
            elif t < 1.95:
                p = (t - 1.35) / 0.6
                u.SetCursorPos(int(2200 + (BALL_CENTER[0] - 2200) * min(p, 1)), 925)
            else:
                u.SetCursorPos(*BALL_CENTER)

            if not click_done[0] and t >= 1.95:
                click(0x0002, 0x0004)  # left down/up -> real ShakeLock toggles topmost
                click_done[0] = True
            if not popup_done and t >= 2.25:
                # A normal (non-topmost) window raised over the player: if the
                # player is pinned, it stays above this notification.
                u.SetWindowPos(popup, HWND_NOTOPMOST, px, py, pw, ph, SWP_SHOWWINDOW)
                u.SetForegroundWindow(popup)
                popup_done = True
            if not click_done[1] and t >= 3.35:
                click(0x0008, 0x0010)  # right down/up -> dismiss ball
                click_done[1] = True

            pump()
            # Let ShakeLock's 30ms hover poll + 220ms animation breathe
            target_time = start + (i + 1) / fps
            while time.perf_counter() < target_time:
                pump()
                time.sleep(0.004)

            img = grab_crop()
            img.save(os.path.join(FRAMES, "f_%03d.png" % i))
            if abs(t - 1.70) < 0.03:
                saved["unlocked"] = img.copy()
            if abs(t - 2.95) < 0.03:
                saved["locked"] = img.copy()

        print("captured", frames_n, "frames; saved keys:", list(saved.keys()))
    finally:
        u.SetWindowPos(popup, HWND_NOTOPMOST, 0, 0, 0, 0, SWP_NOMOVE | SWP_NOSIZE)
        u.ShowWindow(popup, 0)
        u.SetWindowPos(video, HWND_NOTOPMOST, 0, 0, 0, 0, SWP_NOMOVE | SWP_NOSIZE)
        u.DestroyWindow(video)
        u.DestroyWindow(backdrop)
        u.SetCursorPos(orig_pt.x, orig_pt.y)
        if covered_topmost and covered:
            u.SetWindowPos(covered, HWND_TOPMOST, 0, 0, 0, 0, SWP_NOMOVE | SWP_NOSIZE)
        if prev_fg:
            try:
                u.SetForegroundWindow(prev_fg)
            except Exception:
                pass

    # Encode MP4 (H.264) and GIF (palettegen) via ffmpeg
    mp4 = os.path.join(DOCS, "demo.mp4")
    gif = os.path.join(DOCS, "demo.gif")
    subprocess.run([FFMPEG, "-y", "-loglevel", "error", "-framerate", str(fps),
                    "-i", os.path.join(FRAMES, "f_%03d.png"),
                    "-vf", "scale=1280:720:flags=lanczos",
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-movflags", "+faststart",
                    "-crf", "20", mp4], check=True)
    subprocess.run([FFMPEG, "-y", "-loglevel", "error", "-framerate", str(fps),
                    "-i", os.path.join(FRAMES, "f_%03d.png"),
                    "-vf", "scale=960:540:flags=lanczos,split[s0][s1];[s0]palettegen=max_colors=128[p];[s1][p]paletteuse=dither=bayer",
                    "-loop", "0", gif], check=True)

    # Hero stills
    for name, im in [("hero.png", saved.get("locked")), ("unlocked.png", saved.get("unlocked"))]:
        if im:
            im.resize((1600, 900), Image.Resampling.LANCZOS).save(os.path.join(DOCS, name), optimize=True)

    # Side-by-side lock close-up (real ball pixels from both states)
    if "unlocked" in saved and "locked" in saved:
        bx = BALL_X - CROP[0]
        by = BALL_Y - CROP[1]
        pad = 28
        a = saved["unlocked"].crop((bx - pad, by - pad, bx + BALL_W + pad, by + BALL_H + pad))
        b = saved["locked"].crop((bx - pad, by - pad, bx + BALL_W + pad, by + BALL_H + pad))
        scale = 3
        a = a.resize((a.width * scale, a.height * scale), Image.Resampling.LANCZOS)
        b = b.resize((b.width * scale, b.height * scale), Image.Resampling.LANCZOS)
        canvas = Image.new("RGB", (a.width + b.width + 60, max(a.height, b.height) + 110), (16, 19, 30))
        canvas.paste(a, (20, 80))
        canvas.paste(b, (a.width + 40, 80))
        d = ImageDraw.Draw(canvas)
        f = ImageFont.truetype(r"C:\Windows\Fonts\segoeui.ttf", 28)
        fb = ImageFont.truetype(r"C:\Windows\Fonts\segoeuib.ttf", 30)
        d.text((20, 24), "UNLOCKED  -  not pinned", font=fb, fill=(210, 222, 245))
        d.text((a.width + 40, 24), "LOCKED  -  always on top", font=fb, fill=(240, 180, 95))
        canvas.save(os.path.join(DOCS, "lock-closeup.png"), optimize=True)

    print("DONE:", mp4, gif)

if __name__ == "__main__":
    main()
