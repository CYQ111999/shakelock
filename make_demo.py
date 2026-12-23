"""Capture a real screen demo of ShakeLock and encode docs/demo.gif + docs/demo.png.

Uses only Python stdlib (ctypes for Win32 GDI capture, zlib for PNG, LZW for GIF).
Run while ShakeLock.exe is active. Restores cursor and topmost state afterwards.
"""
import ctypes
import os
import struct
import subprocess
import time
import zlib
from ctypes import wintypes

u = ctypes.windll.user32
g = ctypes.windll.gdi32
u.SetProcessDPIAware()

HERE = os.path.dirname(os.path.abspath(__file__))
DOCS = os.path.join(HERE, "docs")
os.makedirs(DOCS, exist_ok=True)


class POINT(ctypes.Structure):
    _fields_ = [("x", wintypes.LONG), ("y", wintypes.LONG)]


class RECT(ctypes.Structure):
    _fields_ = [("left", wintypes.LONG), ("top", wintypes.LONG),
                ("right", wintypes.LONG), ("bottom", wintypes.LONG)]


class BITMAPINFOHEADER(ctypes.Structure):
    _fields_ = [("biSize", wintypes.DWORD), ("biWidth", wintypes.LONG),
                ("biHeight", wintypes.LONG), ("biPlanes", wintypes.WORD),
                ("biBitCount", wintypes.WORD), ("biCompression", wintypes.DWORD),
                ("biSizeImage", wintypes.DWORD), ("biXPelsPerMeter", wintypes.LONG),
                ("biYPelsPerMeter", wintypes.LONG), ("biClrUsed", wintypes.DWORD),
                ("biClrImportant", wintypes.DWORD)]


class BITMAPINFO(ctypes.Structure):
    _fields_ = [("bmiHeader", BITMAPINFOHEADER), ("bmiColors", wintypes.DWORD * 3)]


def find_ball():
    tl = subprocess.check_output(
        ["tasklist", "/FI", "IMAGENAME eq ShakeLock.exe", "/NH"]
    ).decode(errors="ignore")
    pids = [int(x) for x in tl.split() if x.isdigit()]
    if not pids:
        raise RuntimeError("ShakeLock.exe is not running")
    pid = pids[0]
    found = []

    def cb(h, l):
        p = wintypes.DWORD()
        u.GetWindowThreadProcessId(h, ctypes.byref(p))
        if p.value == pid:
            buf = ctypes.create_unicode_buffer(128)
            u.GetClassNameW(h, buf, 128)
            if buf.value == "ShakeLockBallClass":
                found.append(h)
        return True

    u.EnumWindows(ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)(cb), 0)
    return found[0]


def grab(x0, y0, w, h):
    dc = u.GetDC(0)
    mem = g.CreateCompatibleDC(dc)
    bmi = BITMAPINFO()
    bmi.bmiHeader.biSize = ctypes.sizeof(BITMAPINFOHEADER)
    bmi.bmiHeader.biWidth = w
    bmi.bmiHeader.biHeight = -h
    bmi.bmiHeader.biPlanes = 1
    bmi.bmiHeader.biBitCount = 32
    bmi.bmiHeader.biCompression = 0
    bits = ctypes.c_void_p()
    bmp = g.CreateDIBSection(dc, ctypes.byref(bmi), 0, ctypes.byref(bits), 0, 0)
    old = g.SelectObject(mem, bmp)
    g.BitBlt(mem, 0, 0, w, h, dc, x0, y0, 0x00CC0020)
    raw = ctypes.string_at(bits.value, w * h * 4)
    g.SelectObject(mem, old)
    g.DeleteObject(bmp)
    g.DeleteDC(mem)
    u.ReleaseDC(0, dc)
    return raw  # BGRA top-down


def to_rgb(raw):
    out = bytearray(len(raw) // 4 * 3)
    j = 0
    for i in range(0, len(raw), 4):
        out[j] = raw[i + 2]
        out[j + 1] = raw[i + 1]
        out[j + 2] = raw[i]
        j += 3
    return bytes(out)


def png_chunk(tag, data):
    return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)


def save_png(rgb, w, h, path):
    rows = [b"\x00" + rgb[y * w * 3:(y + 1) * w * 3] for y in range(h)]
    data = (b"\x89PNG\r\n\x1a\n"
            + png_chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
            + png_chunk(b"IDAT", zlib.compress(b"".join(rows), 9))
            + png_chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(data)


def lzw_encode(indices, min_code_size):
    clear = 1 << min_code_size
    eoi = clear + 1
    code_size = min_code_size + 1
    next_code = eoi + 1
    table = {}
    out = bytearray()
    bitbuf = 0
    bitcnt = 0

    def emit(code):
        nonlocal bitbuf, bitcnt
        bitbuf |= code << bitcnt
        bitcnt += code_size
        while bitcnt >= 8:
            out.append(bitbuf & 0xFF)
            bitbuf >>= 8
            bitcnt -= 8

    emit(clear)
    prefix = indices[0]
    for idx in indices[1:]:
        key = (prefix, idx)
        if key in table:
            prefix = table[key]
        else:
            emit(prefix)
            table[key] = next_code
            next_code += 1
            if next_code > (1 << code_size) and code_size < 12:
                code_size += 1
            if next_code >= 4096:
                emit(clear)
                table = {}
                code_size = min_code_size + 1
                next_code = eoi + 1
            prefix = idx
    emit(prefix)
    emit(eoi)
    if bitcnt:
        out.append(bitbuf & 0xFF)
    return bytes(out)


def build_palette(frames, max_colors=256):
    counts = {}
    for rgb in frames:
        for i in range(0, len(rgb), 3):
            key = (rgb[i] & 0xF8, rgb[i + 1] & 0xF8, rgb[i + 2] & 0xF8)
            counts[key] = counts.get(key, 0) + 1
    top = [k for k, _ in sorted(counts.items(), key=lambda kv: -kv[1])[:max_colors]]
    while len(top) < max_colors:
        top.append((0, 0, 0))
    return top


def quantize(rgb, palette):
    cache = {}
    out = bytearray(len(rgb) // 3)
    j = 0
    for i in range(0, len(rgb), 3):
        c = (rgb[i] & 0xF8, rgb[i + 1] & 0xF8, rgb[i + 2] & 0xF8)
        if c in cache:
            out[j] = cache[c]
            j += 1
            continue
        best, bd = 0, 1 << 30
        for k, p in enumerate(palette):
            d = (c[0] - p[0]) ** 2 + (c[1] - p[1]) ** 2 + (c[2] - p[2]) ** 2
            if d < bd:
                bd, best = d, k
        cache[c] = best
        out[j] = best
        j += 1
    return bytes(out)


def save_gif(frames_rgb, w, h, path, delay=8):
    palette = build_palette(frames_rgb)
    indices = [quantize(r, palette) for r in frames_rgb]
    out = bytearray(b"GIF89a")
    out.extend(struct.pack("<HHBBB", w, h, 0xF7, 0, 0))  # 256-color global table
    for r, gr, b in palette:
        out.extend((r, gr, b))
    out.extend(b"\x21\xFF\x0BNETSCAPE2.0\x03\x01\x00\x00\x00")  # loop forever
    for idx in indices:
        out.extend(b"\x21\xF9\x04\x00" + struct.pack("<H", delay) + b"\x00\x00")
        out.extend(struct.pack("<BHHHHB", 0x2C, 0, 0, w, h, 0))
        packed = 8
        out.append(packed)
        lzw = lzw_encode(idx, 8)
        out.append(8)
        pos = 0
        while pos < len(lzw):
            block = lzw[pos:pos + 255]
            out.append(len(block))
            out.extend(block)
            pos += 255
        out.append(0)
    out.append(0x3B)
    with open(path, "wb") as f:
        f.write(out)


def main():
    ball = find_ball()
    orig = POINT()
    u.GetCursorPos(ctypes.byref(orig))
    fg = u.GetForegroundWindow()
    fr = RECT()
    u.GetWindowRect(fg, ctypes.byref(fr))
    mid_y = (fr.top + fr.bottom) // 2
    x0, y0, w, h = fr.right - 140, mid_y - 110, 250, 220

    frames = []
    demo_png = None

    def snap():
        frames.append(to_rgb(grab(x0, y0, w, h)))

    # idle
    u.SetCursorPos(400, 400)
    time.sleep(0.25)
    for _ in range(3):
        snap()
        time.sleep(0.08)

    # approach + fade in
    u.SetCursorPos(fr.right - 200, mid_y)
    for _ in range(12):
        time.sleep(0.05)
        snap()
        r = RECT()
        u.GetWindowRect(ball, ctypes.byref(r))
        if u.IsWindowVisible(ball) and (r.right - r.left) == 72:
            demo_png = frames[-1]

    # click -> locked (orange border)
    r = RECT()
    u.GetWindowRect(ball, ctypes.byref(r))
    cx, cy = (r.left + r.right) // 2, (r.top + r.bottom) // 2
    u.SetCursorPos(cx, cy)
    time.sleep(0.08)
    u.mouse_event(0x0002, 0, 0, 0, 0)
    u.mouse_event(0x0004, 0, 0, 0, 0)
    for _ in range(7):
        time.sleep(0.06)
        snap()
    # click again to restore original topmost state
    u.mouse_event(0x0002, 0, 0, 0, 0)
    u.mouse_event(0x0004, 0, 0, 0, 0)
    time.sleep(0.08)

    # leave -> fade out
    u.SetCursorPos(400, 400)
    for _ in range(6):
        time.sleep(0.06)
        snap()

    save_gif(frames, w, h, os.path.join(DOCS, "demo.gif"))
    save_png(demo_png or frames[6], w, h, os.path.join(DOCS, "demo.png"))
    u.SetCursorPos(orig.x, orig.y)
    print("frames", len(frames), "size", w, "x", h,
          "gif", os.path.getsize(os.path.join(DOCS, "demo.gif")),
          "png", os.path.getsize(os.path.join(DOCS, "demo.png")))


if __name__ == "__main__":
    main()
