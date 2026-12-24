# -*- coding: utf-8 -*-
"""
Focused regression for two user-reported issues:
  A) Clicking the lock capsule makes it instantly vanish (expected: stay visible
     until right-click dismiss or cursor leaves the hot zone).
  B) A brief black rectangle flashes on screen when the capsule appears.

Reuses the real Win32 desktop harness from online_sim.py.
"""
import ctypes
import ctypes.wintypes as wt
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import online_sim as S

U = S.USER32
G = S.GDI32
RESULTS = []
ART = os.path.join(os.path.dirname(os.path.abspath(__file__)), "artifacts")


def check(name, cond, detail=""):
    status = "PASS" if cond else "FAIL"
    RESULTS.append((status, name, detail))
    print("[%s] %s%s" % (status, name, (" | " + detail) if detail else ""), flush=True)


def center_of(r):
    return (r[0] + r[2]) // 2, (r[1] + r[3]) // 2


def hit_ball():
    cx, cy = center_of(S.ball_rect())
    return S.root_window_at(cx, cy) == S.BALL


def sample_black_ratio(x, y, w, h):
    """Fraction of near-pure-black pixels in a screen rectangle."""
    hdc = U.GetDC(None)
    mdc = G.CreateCompatibleDC(hdc)
    bmp = G.CreateCompatibleBitmap(hdc, w, h)
    old = G.SelectObject(mdc, bmp)
    G.BitBlt(mdc, 0, 0, w, h, hdc, x, y, S.SRCCOPY | S.CAPTUREBLT)

    class BIH(ctypes.Structure):
        _fields_ = [("biSize", wt.DWORD), ("biWidth", wt.LONG), ("biHeight", wt.LONG),
                    ("biPlanes", wt.WORD), ("biBitCount", wt.WORD), ("biCompression", wt.DWORD),
                    ("biSizeImage", wt.DWORD), ("a", wt.LONG), ("b", wt.LONG),
                    ("c", wt.DWORD), ("d", wt.DWORD)]

    bi = BIH()
    bi.biSize = ctypes.sizeof(BIH)
    bi.biWidth = w
    bi.biHeight = -h
    bi.biPlanes = 1
    bi.biBitCount = 32
    buf = ctypes.create_string_buffer(w * h * 4)
    G.GetDIBits(mdc, bmp, 0, h, buf, ctypes.byref(bi), 0)
    G.SelectObject(mdc, old)
    G.DeleteObject(bmp)
    G.DeleteDC(mdc)
    U.ReleaseDC(None, hdc)

    raw = buf.raw
    black = 0
    for i in range(0, len(raw), 4):
        b, g, r = raw[i], raw[i + 1], raw[i + 2]
        if r < 14 and g < 14 and b < 14:
            black += 1
    return black / float(w * h)


def watch_black_during_appear(r, rounds=8):
    """Repeatedly dismiss and re-summon the capsule, sampling for black flashes."""
    worst = 0.0
    frames = 0
    black_frames = 0
    for _ in range(rounds):
        S.park(0.4)
        # Start sampling right before the hover triggers
        hx, hy = S.hot_point(r)
        S.neutral_move(hx, S.PARK[1])
        S.move_to(hx, hy, steps=3, dt=0.002)
        t0 = time.time()
        while time.time() - t0 < 0.45:
            if S.ball_visible():
                br = S.ball_rect()
                ratio = sample_black_ratio(br[0], br[1], br[2] - br[0], br[3] - br[1])
                frames += 1
                worst = max(worst, ratio)
                if ratio > 0.55:
                    black_frames += 1
            S.pump(0.005)
    return worst, frames, black_frames


def main():
    if not S.BALL:
        print("ShakeLock ball window not found; start ShakeLock.exe first")
        return 2
    S.CURSOR_HOME = S.cursor()
    S.build_windows()
    S.clear_host_windows()
    S.show("player")
    S.park(0.6)
    r = S.rect_of(S.H["player"])

    # --- A1: click to lock, capsule must remain visible and above target ---
    ok, dt = S.goto_hot_and_show(r)
    check("A0 靠近右边缘唤出锁球", ok, "dt=%.2fs" % dt)
    S.click_ball("left")
    S.pump(0.08)
    above = 0
    total = 0
    t0 = time.time()
    while time.time() - t0 < 1.0:
        above += 1 if hit_ball() else 0
        total += 1
        S.pump(0.03)
    check("A1 点击锁住后锁球持续在最上层（不瞬间消失）",
          above == total and S.ball_visible() and S.topmost(S.H["player"]),
          "hit=%d/%d visible=%s topmost=%s" % (above, total, S.ball_visible(), S.topmost(S.H["player"])))

    # --- A2: click to unlock, capsule must still remain visible and above target ---
    S.click_ball("left")
    S.pump(0.08)
    above = 0
    total = 0
    t0 = time.time()
    while time.time() - t0 < 1.0:
        above += 1 if hit_ball() else 0
        total += 1
        S.pump(0.03)
    check("A2 点击解锁后锁球持续在最上层",
          above == total and S.ball_visible() and not S.topmost(S.H["player"]),
          "hit=%d/%d visible=%s topmost=%s" % (above, total, S.ball_visible(), S.topmost(S.H["player"])))

    # --- A3: right click dismisses; mouse away re-arms ---
    S.click_ball("right")
    S.pump(0.32)
    check("A3 右键暂隐锁球", not S.ball_visible(), "")
    S.park(0.45)
    ok, _ = S.goto_hot_and_show(r)
    check("A4 鼠标远离后重新靠近可再唤出", ok, "")

    # --- A4: maximize (capsule flips inside window), click must not hide it ---
    mp = S.caption_point("player", "max")
    S.click_caption(mp[0], mp[1])
    S.pump(0.35)
    rmax = S.rect_of(S.H["player"])
    ok, _ = S.goto_hot_and_show(rmax)
    check("A5 最大化窗口右边缘唤出锁球（球翻到内侧）", ok, "")
    br = S.ball_rect()
    inside = br[0] >= rmax[0] and br[2] <= rmax[2]
    check("A6 最大化时锁球位于窗口内侧", inside, "ball=%s win=%s" % (br, rmax))
    if ok:
        S.click_ball("left")
        S.pump(0.08)
        above = 0
        total = 0
        t0 = time.time()
        while time.time() - t0 < 1.0:
            above += 1 if hit_ball() else 0
            total += 1
            S.pump(0.03)
        check("A7 内侧锁球点击锁住后不被最大化窗口盖住",
              above == total and S.ball_visible() and S.topmost(S.H["player"]),
              "hit=%d/%d visible=%s topmost=%s" % (above, total, S.ball_visible(), S.topmost(S.H["player"])))
        S.click_ball("left")
        S.pump(0.25)
        check("A8 内侧锁球点击解锁后仍可见", S.ball_visible() and not S.topmost(S.H["player"]), "")

    # restore
    rp = S.caption_point("player", "max")
    S.click_caption(rp[0], rp[1])
    S.pump(0.35)
    S.park(0.5)

    # --- B: black flash detection on repeated appearances over a light window ---
    light = S.make_window("lightbg", "Light Background Test", 1100, 700, 1500, 260,
                          bg=S.rgb(235, 235, 235))
    S.pump(0.2)
    rl = S.rect_of(light)
    worst, frames, black_frames = watch_black_during_appear(rl, rounds=8)
    check("B1 多次唤出锁球全过程无纯黑矩形闪烁",
          black_frames == 0 and worst < 0.55,
          "samples=%d worst_black=%.2f black_frames=%d" % (frames, worst, black_frames))

    # Also watch while clicking repeatedly on a light window (capsule inside window)
    S.goto_hot_and_show(rl)
    worst2, frames2, black2 = 0.0, 0, 0
    for _ in range(6):
        S.click_ball("left")
        t0 = time.time()
        while time.time() - t0 < 0.28:
            if S.ball_visible():
                br = S.ball_rect()
                ratio = sample_black_ratio(br[0], br[1], br[2] - br[0], br[3] - br[1])
                worst2 = max(worst2, ratio)
                frames2 += 1
                if ratio > 0.55:
                    black2 += 1
            S.pump(0.005)
    check("B2 连续点击锁球无纯黑矩形闪烁",
          black2 == 0 and worst2 < 0.55,
          "samples=%d worst_black=%.2f black_frames=%d" % (frames2, worst2, black2))

    S.park(0.4)
    check("C1 全程 ShakeLock 进程存活且 PID 不变", S.is_alive(S.BALL_PID.value),
          "pid=%d" % S.BALL_PID.value)
    check("C2 主消息循环可响应", S.responsive(S.BALL), "")
    check("C3 无用户退出标记",
          not os.path.exists(os.path.join(os.path.dirname(S.HERE), "ShakeLock.user-exit")), "")


if __name__ == "__main__":
    err = None
    try:
        main()
    except Exception:
        import traceback
        err = traceback.format_exc()
        print(err)
    finally:
        S.cleanup()
    failed = sum(1 for s, _, _ in RESULTS if s == "FAIL")
    print("\n=== REGRESSION: %d PASS / %d FAIL ===" % (len(RESULTS) - failed, failed), flush=True)
    sys.exit(0 if (err is None and failed == 0) else 1)
