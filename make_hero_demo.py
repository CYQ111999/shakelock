"""Capture real ShakeLock interaction frames on a FULLSCREEN video window.

The scene shows the core pain point: an AI automation task opens a window that
steals the foreground over a fullscreen video. Moving the cursor near the right
edge summons the real ShakeLock capsule; one left-click pins the fullscreen
video back above the intruder; right-click temporarily dismisses the capsule.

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

# --- geometry (physical pixels, 3200x2000 @200% DPI, fullscreen video) ---
CROP = (0, 200, 3200, 1800)        # exact 16:9 fullscreen view incl. playback controls
VIDEO = (0, 0, 3200, 2000)         # true fullscreen video window
POPUP = (960, 560, 1120, 660)      # AI automation task window: covers video, not the right hot zone
# For a fullscreen window ShakeLock clamps the capsule INSIDE the right edge:
# x = r.Right - ballW - gap = 3200 - 72 - 16 = 3112, y = (0+2000)/2 - 72 = 928
BALL_X, BALL_Y, BALL_W, BALL_H = 3112, 928, 72, 144
BALL_CENTER = (BALL_X + BALL_W // 2, BALL_Y + BALL_H // 2)
HOT_X = 3040                       # inside right-edge hot zone (>= 2960 at 200% DPI)

HWND_TOPMOST = ctypes.c_void_p(-1).value
HWND_NOTOPMOST = ctypes.c_void_p(-2).value
SWP_NOSIZE, SWP_NOMOVE, SWP_SHOWWINDOW, SWP_NOACTIVATE = 1, 2, 0x40, 0x10
SRCCOPY = 0x00CC0020
WM_PAINT = 0x000F
WM_DESTROY = 0x0002
pm = 0

def rgb(r, g_, b):
    return r | (g_ << 8) | (b << 16)

def rect(dc, x, y, w, h, color):
    br = g.CreateSolidBrush(color)
    rc = RECT(x, y, x + w, y + h)
    u.FillRect(dc, ctypes.byref(rc), br)
    g.DeleteObject(br)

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
    rect(dc, 0, 0, 3200, 2000, rgb(10, 12, 22))
    u.EndPaint(hwnd, ctypes.byref(ps))

def paint_video(hwnd):
    """Fullscreen video playback UI (borderless, edge-to-edge)."""
    ps = PAINTSTRUCT()
    dc = u.BeginPaint(hwnd, ctypes.byref(ps))
    w, h = VIDEO[2], VIDEO[3]
    # Deep cinematic background bands
    rect(dc, 0, 0, w, h, rgb(12, 15, 26))
    rect(dc, 0, 220, w, 1180, rgb(17, 22, 39))
    rect(dc, 180, 300, 2840, 1020, rgb(22, 29, 52))
    rect(dc, 180, 300, 2840, 18, rgb(46, 62, 104))
    # Subtle "video frame" accent geometry
    rect(dc, 220, 1180, 1200, 12, rgb(68, 92, 150))
    rect(dc, 220, 1220, 760, 12, rgb(48, 66, 110))
    # Top-left fullscreen badge
    rect(dc, 120, 240, 300, 64, rgb(34, 44, 72))
    text(dc, "FULLSCREEN", 120, 248, 300, 48, 28, rgb(176, 198, 240), True, align=1)
    # Main video title / lecture content
    text(dc, "Lecture 03  /  Probability & Distributions", 260, 390, 2600, 90,
         46, rgb(150, 174, 218), True)
    text(dc, "Deep work needs an uninterrupted screen", 260, 520, 2600, 150,
         82, rgb(238, 243, 255), True)
    text(dc, "Watch, read, and code while background automation keeps running.",
         260, 710, 2400, 80, 36, rgb(160, 180, 220))
    # Decorative play glyph
    br = g.CreateSolidBrush(rgb(240, 244, 255))
    old = g.SelectObject(dc, br)
    g.Ellipse(dc, 2560, 780, 2760, 980)
    g.SelectObject(dc, old)
    g.DeleteObject(br)
    br = g.CreateSolidBrush(rgb(22, 29, 52))
    old = g.SelectObject(dc, br)
    pts = (POINT * 3)(POINT(2625, 820), POINT(2625, 940), POINT(2715, 880))
    g.Polygon(dc, ctypes.byref(pts), 3)
    g.SelectObject(dc, old)
    g.DeleteObject(br)
    # Bottom playback controls (auto-hide style)
    rect(dc, 0, h - 140, w, 140, rgb(16, 19, 30))
    rect(dc, 90, h - 108, int(w * 0.42), 10, rgb(232, 158, 72))
    rect(dc, int(w * 0.42) + 90, h - 108, w - int(w * 0.42) - 180, 10, rgb(66, 76, 100))
    text(dc, "18:42  /  45:00", 90, h - 78, 460, 52, 28, rgb(178, 192, 222))
    text(dc, "4K   |   Playback   |   CC", w - 700, h - 78, 610, 52, 28,
         rgb(178, 192, 222), align=2)
    u.EndPaint(hwnd, ctypes.byref(ps))

def paint_popup(hwnd):
    """An AI automation / build window that stole focus from the fullscreen video."""
    ps = PAINTSTRUCT()
    dc = u.BeginPaint(hwnd, ctypes.byref(ps))
    w, h = POPUP[2], POPUP[3]
    rect(dc, 0, 0, w, h, rgb(34, 39, 56))
    rect(dc, 0, 0, w, 76, rgb(48, 55, 78))
    for i, c in enumerate([rgb(235, 95, 87), rgb(245, 190, 70), rgb(90, 200, 110)]):
        br = g.CreateSolidBrush(c)
        g.Ellipse(dc, w - 190 + i * 52, 26, w - 166 + i * 52, 50)
        g.DeleteObject(br)
    text(dc, "AI Automation Task", 40, 14, w - 260, 50, 30, rgb(235, 240, 252), True)
    text(dc, "Running: go test ./...  &&  build --watch", 48, 130, w - 96, 56,
         30, rgb(214, 224, 246), True)
    text(dc, "An agent opened this console window in the foreground.\n"
             "Your fullscreen video just got interrupted.",
         48, 220, w - 96, 160, 30, rgb(170, 186, 218))
    rect(dc, 48, 430, w - 96, 92, rgb(26, 30, 44))
    text(dc, "> task #14 started  ·  focus stolen at 18:42", 70, 452, w - 140, 52,
         26, rgb(140, 208, 170))
    rect(dc, w - 260, h - 104, 210, 62, rgb(78, 140, 235))
    text(dc, "Continue", w - 260, h - 96, 210, 48, 26, rgb(255, 255, 255), True, align=1)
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
    covered = u.GetAncestor(u.WindowFromPoint(POINT(1500, 1000)), 2)
    covered_topmost = bool(u.GetWindowLongW(covered, -20) & 0x8) if covered else False

    keep = []
    keep.append(make_class("SLBackdrop", paint_backdrop))
    keep.append(make_class("SLVideoFull", paint_video))
    keep.append(make_class("SLPopup", paint_popup))
    inst = k.GetModuleHandleW(None)

    backdrop = u.CreateWindowExW(0, "SLBackdrop", "ShakeLock Demo Backdrop", 0x10000000,
                                 0, 0, 3200, 2000, 0, 0, inst, 0)
    if covered_topmost:
        u.SetWindowPos(covered, HWND_NOTOPMOST, 0, 0, 0, 0, SWP_NOMOVE | SWP_NOSIZE)
    u.SetWindowPos(backdrop, 0, 0, 0, 3200, 2000, SWP_SHOWWINDOW)
    vx, vy, vw, vh = VIDEO
    video = u.CreateWindowExW(0, "SLVideoFull", "Fullscreen Video", 0x10000000,
                              vx, vy, vw, vh, 0, 0, inst, 0)  # WS_POPUP, borderless fullscreen
    u.SetWindowPos(video, 0, vx, vy, vw, vh, SWP_SHOWWINDOW)
    u.SetForegroundWindow(video)
    px, py, pw, ph = POPUP
    popup = u.CreateWindowExW(0, "SLPopup", "AI Automation Task", 0x10CF0000,
                              px, py, pw, ph, 0, 0, inst, 0)
    u.ShowWindow(popup, 0)  # hidden initially
    pump()
    hit0 = u.WindowFromPoint(POINT(1500, 1000))
    hit_root = u.GetAncestor(hit0, 2)
    cbuf = ctypes.create_unicode_buffer(256)
    u.GetClassNameW.argtypes = [wintypes.HWND, wintypes.LPCWSTR, ctypes.c_int]
    u.GetClassNameW(hit_root, cbuf, 256)
    print("scene ready: covered=", covered, "covered_topmost=", covered_topmost,
          "video=", video, "visible=", u.IsWindowVisible(video),
          "rect=", (lambda r: (r.left, r.top, r.right, r.bottom))(
              (lambda rr: (u.GetWindowRect(video, ctypes.byref(rr)), rr)[1])(RECT())),
          "ball_center=", BALL_CENTER,
          "hit=", hit0, "hit_root=", hit_root, "hit_class=", cbuf.value)

    fps = 20
    total = 5.4
    frames_n = int(fps * total)
    start = time.perf_counter()
    popup_done = False
    click_done = [False, False]
    saved = {}

    try:
        for i in range(frames_n):
            t = i / fps
            # Cursor choreography across the fullscreen video toward its right edge
            if t < 0.45:
                u.SetCursorPos(1500, 1000)
            elif t < 1.50:
                p = (t - 0.45) / 1.05
                u.SetCursorPos(int(1500 + (HOT_X - 1500) * min(p, 1)), 1000)
            elif t < 2.05:
                p = (t - 1.50) / 0.55
                u.SetCursorPos(int(HOT_X + (BALL_CENTER[0] - HOT_X) * min(p, 1)), 1000)
            else:
                u.SetCursorPos(*BALL_CENTER)

            if not popup_done and t >= 0.35:
                # Pain point: an automation/AI window steals focus over fullscreen video.
                u.SetWindowPos(popup, HWND_NOTOPMOST, px, py, pw, ph, SWP_SHOWWINDOW)
                u.SetForegroundWindow(popup)
                popup_done = True
            if not click_done[0] and t >= 2.05:
                click(0x0002, 0x0004)  # real ShakeLock pins the fullscreen video
                click_done[0] = True
            if not click_done[1] and t >= 3.35:
                click(0x0008, 0x0010)  # right-click temporarily dismisses the capsule
                click_done[1] = True

            pump()
            target_time = start + (i + 1) / fps
            while time.perf_counter() < target_time:
                pump()
                time.sleep(0.004)

            img = grab_crop()
            img.save(os.path.join(FRAMES, "f_%03d.png" % i))
            if abs(t - 1.85) < 0.03:
                saved["unlocked"] = img.copy()   # intruder visible + white open lock
            if abs(t - 3.05) < 0.03:
                saved["locked"] = img.copy()     # clean fullscreen video + amber closed lock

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

    for name, im in [("hero.png", saved.get("locked")), ("unlocked.png", saved.get("unlocked"))]:
        if im:
            im.resize((1600, 900), Image.Resampling.LANCZOS).save(os.path.join(DOCS, name), optimize=True)

    # Side-by-side lock close-up from real captured ball pixels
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
        fb = ImageFont.truetype(r"C:\Windows\Fonts\segoeuib.ttf", 30)
        d.text((20, 24), "UNLOCKED  -  not pinned", font=fb, fill=(210, 222, 245))
        d.text((a.width + 40, 24), "LOCKED  -  always on top", font=fb, fill=(240, 180, 95))
        canvas.save(os.path.join(DOCS, "lock-closeup.png"), optimize=True)

    if os.environ.get("SHAKELOCK_CLEAN_FRAMES") == "1":
        shutil.rmtree(FRAMES, ignore_errors=True)
    print("DONE:", mp4, gif)

if __name__ == "__main__":
    main()
