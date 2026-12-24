"""Non-destructive desktop drag & no-interference health check.

1) Temporarily minimizes top-level app windows to expose the desktop, performs
   a left-button gesture on an empty area chosen via cross-process
   LVM_GETITEMRECT, verifies Explorer accepts the input and no icon moves.
2) Verifies the lock capsule never summons/stays while a mouse drag is active,
   and still works normally after the button is released.
All windows are restored before exit.
"""
import atexit
import ctypes
import ctypes.wintypes as wt
import time

MINIMIZED = []


def restore_all():
    for h in MINIMIZED:
        if u.IsWindow(h):
            u.ShowWindow(h, SW_RESTORE)
    MINIMIZED.clear()


atexit.register(restore_all)

u = ctypes.WinDLL("user32", use_last_error=True)
k = ctypes.WinDLL("kernel32", use_last_error=True)
u.SetProcessDPIAware()

u.SendMessageTimeoutW.argtypes = [wt.HWND, wt.UINT, wt.WPARAM, wt.LPARAM,
                                  wt.UINT, wt.UINT, ctypes.POINTER(ctypes.c_size_t)]
u.SendMessageTimeoutW.restype = ctypes.c_size_t
u.GetWindowThreadProcessId.argtypes = [wt.HWND, ctypes.POINTER(wt.DWORD)]
u.GetWindowRect.argtypes = [wt.HWND, ctypes.POINTER(wt.RECT)]
u.CreateWindowExW.argtypes = [wt.DWORD, wt.LPCWSTR, wt.LPCWSTR, wt.DWORD,
                              ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int,
                              wt.HWND, wt.HMENU, wt.HINSTANCE, wt.LPVOID]
u.CreateWindowExW.restype = wt.HWND
u.DefWindowProcW.argtypes = [wt.HWND, wt.UINT, wt.WPARAM, wt.LPARAM]
u.DefWindowProcW.restype = ctypes.c_ssize_t
k.VirtualAllocEx.argtypes = [wt.HANDLE, wt.LPVOID, ctypes.c_size_t, wt.DWORD, wt.DWORD]
k.VirtualAllocEx.restype = wt.LPVOID
k.VirtualFreeEx.argtypes = [wt.HANDLE, wt.LPVOID, ctypes.c_size_t, wt.DWORD]
k.WriteProcessMemory.argtypes = [wt.HANDLE, wt.LPVOID, wt.LPVOID, ctypes.c_size_t,
                                 ctypes.POINTER(ctypes.c_size_t)]
k.ReadProcessMemory.argtypes = [wt.HANDLE, wt.LPVOID, wt.LPVOID, ctypes.c_size_t,
                                ctypes.POINTER(ctypes.c_size_t)]
k.OpenProcess.argtypes = [wt.DWORD, wt.BOOL, wt.DWORD]
k.OpenProcess.restype = wt.HANDLE

LVM_GETITEMCOUNT = 0x1004
LVM_GETITEMRECT = 0x100E
LVM_GETSELECTEDCOUNT = 0x1026
PROCESS_VM_OPERATION = 0x0008
PROCESS_VM_READ = 0x0010
PROCESS_VM_WRITE = 0x0020
MEM_COMMIT = 0x1000
MEM_RESERVE = 0x2000
PAGE_READWRITE = 0x04
MEM_RELEASE = 0x8000
SW_SHOWMINIMIZED = 6
SW_RESTORE = 9
SW_SHOW = 5
WS_OVERLAPPEDWINDOW = 0x00CF0000
WS_VISIBLE = 0x10000000

INPUT_MOUSE = 0
MOUSEEVENTF_MOVE = 0x0001
MOUSEEVENTF_LEFTDOWN = 0x0002
MOUSEEVENTF_LEFTUP = 0x0004
MOUSEEVENTF_ABSOLUTE = 0x8000


class MOUSEINPUT(ctypes.Structure):
    _fields_ = [("dx", wt.LONG), ("dy", wt.LONG), ("mouseData", wt.DWORD),
                ("dwFlags", wt.DWORD), ("time", wt.DWORD), ("dwExtraInfo", ctypes.c_size_t)]


class INPUT(ctypes.Structure):
    _fields_ = [("type", wt.DWORD), ("mi", MOUSEINPUT)]


def send_mouse(flags, x=0, y=0):
    inp = INPUT(type=INPUT_MOUSE, mi=MOUSEINPUT(dx=x, dy=y, dwFlags=flags))
    u.SendInput(1, ctypes.byref(inp), ctypes.sizeof(INPUT))


def move_to(x, y):
    SW = u.GetSystemMetrics(0) or 1
    SH = u.GetSystemMetrics(1) or 1
    send_mouse(MOUSEEVENTF_MOVE | MOUSEEVENTF_ABSOLUTE,
               round(x * 65535 / (SW - 1)), round(y * 65535 / (SH - 1)))


def cls(hwnd):
    b = ctypes.create_unicode_buffer(256)
    u.GetClassNameW(hwnd, b, 256)
    return b.value


def txt(hwnd):
    b = ctypes.create_unicode_buffer(256)
    u.GetWindowTextW(hwnd, b, 256)
    return b.value


def rect_of(hwnd):
    r = wt.RECT()
    u.GetWindowRect(hwnd, ctypes.byref(r))
    return (r.left, r.top, r.right, r.bottom)


def ball_in_screen():
    ball = u.FindWindowW("ShakeLockBallClass", None)
    if not ball or not u.IsWindowVisible(ball):
        return False
    l, t, r, b = rect_of(ball)
    return l >= 0 and t >= 0 and r <= u.GetSystemMetrics(0) and b <= u.GetSystemMetrics(1)


def find_desktop_listview():
    progman = u.FindWindowW("Progman", None)
    CB = ctypes.WINFUNCTYPE(wt.BOOL, wt.HWND, wt.LPARAM)
    found = []

    def child(h, l):
        if cls(h) == "SysListView32":
            found.append(h)
        return True

    u.EnumChildWindows(progman, CB(child), 0)
    if not found:
        u.EnumWindows(CB(child), 0)
    return found[0] if found else 0


def send_sync(hwnd, msg, wparam, lparam):
    res = ctypes.c_size_t()
    ok = u.SendMessageTimeoutW(hwnd, msg, wparam, lparam, 2, 1500, ctypes.byref(res))
    return ok, res.value


def icon_rects(lv, proc):
    ok, count = send_sync(lv, LVM_GETITEMCOUNT, 0, 0)
    if not ok or count == 0 or count > 200 or not proc:
        return []
    remote = k.VirtualAllocEx(proc, None, ctypes.sizeof(wt.RECT), MEM_COMMIT | MEM_RESERVE, PAGE_READWRITE)
    if not remote:
        return []
    out = []
    try:
        for i in range(count):
            idx = ctypes.c_long(i)
            k.WriteProcessMemory(proc, remote, ctypes.byref(idx), ctypes.sizeof(idx), None)
            ok, _ = send_sync(lv, LVM_GETITEMRECT, i, remote)
            r = wt.RECT()
            if ok and k.ReadProcessMemory(proc, remote, ctypes.byref(r), ctypes.sizeof(r), None):
                out.append((r.left, r.top, r.right, r.bottom))
    finally:
        k.VirtualFreeEx(proc, remote, 0, MEM_RELEASE)
    return out


def pick_blank(rects, progman):
    SW, SH = u.GetSystemMetrics(0), u.GetSystemMetrics(1)
    for y in range(160, SH - 180, 40):
        for x in range(SW // 3, SW - 220, 40):
            if any(r[0] - 24 <= x <= r[2] + 24 and r[1] - 24 <= y <= r[3] + 24 for r in rects):
                continue
            if u.GetAncestor(u.WindowFromPoint(wt.POINT(x, y)), 2) == progman:
                return x, y
    return None


def minimize_apps():
    CB = ctypes.WINFUNCTYPE(wt.BOOL, wt.HWND, wt.LPARAM)
    minimized = []

    def cb(h, l):
        if u.IsWindowVisible(h):
            c = cls(h)
            if c not in ("Progman", "WorkerW", "Shell_TrayWnd", "ShakeLockBallClass",
                         "SHELLDLL_DefView", "SysListView32") and txt(h) and not u.IsIconic(h):
                u.ShowWindow(h, SW_SHOWMINIMIZED)
                minimized.append(h)
                MINIMIZED.append(h)
        return True

    u.EnumWindows(CB(cb), 0)
    return minimized


def check(label, ok, detail=""):
    print("[%s] %s%s" % ("PASS" if ok else "FAIL", label, (" | " + detail) if detail else ""))
    return ok


def main():
    home = wt.POINT()
    u.GetCursorPos(ctypes.byref(home))
    minimized = minimize_apps()
    time.sleep(0.4)
    progman = u.FindWindowW("Progman", None)
    lv = find_desktop_listview()
    pid = wt.DWORD()
    u.GetWindowThreadProcessId(lv, ctypes.byref(pid))
    proc = k.OpenProcess(PROCESS_VM_OPERATION | PROCESS_VM_READ | PROCESS_VM_WRITE, False, pid.value)
    before = icon_rects(lv, proc)
    blank = pick_blank(before, progman)
    all_ok = True
    print("desktop_listview=%d icon_count=%d blank_point=%s" % (lv, len(before), blank))
    if blank:
        x, y = blank
        move_to(x, y)
        time.sleep(0.15)
        send_mouse(MOUSEEVENTF_LEFTDOWN)
        time.sleep(0.15)
        fg_down = u.GetForegroundWindow()
        send_mouse(MOUSEEVENTF_LEFTUP)
        time.sleep(0.15)
        after = icon_rects(lv, proc)
        all_ok &= check("D1 桌面接收真实鼠标输入并切到桌面", fg_down == progman,
                        "fg=%d(%s)" % (fg_down, cls(fg_down)))
        all_ok &= check("D2 拖拽手势未移动/改动任何桌面图标", before == after,
                        "icons=%d" % len(after))
        all_ok &= check("D3 桌面手势期间锁球未侵入", not ball_in_screen())
    else:
        all_ok &= check("D1-D3 找到桌面空白区", False)

    # Drag guard: hold left button and sweep across a normal window's hot zone.
    WNDPROC = ctypes.WINFUNCTYPE(ctypes.c_ssize_t, wt.HWND, wt.UINT, wt.WPARAM, wt.LPARAM)

    class WNDCLASS(ctypes.Structure):
        _fields_ = [("style", wt.UINT), ("lpfnWndProc", WNDPROC), ("cbClsExtra", ctypes.c_int),
                    ("cbWndExtra", ctypes.c_int), ("hInstance", ctypes.c_void_p),
                    ("hIcon", ctypes.c_void_p), ("hCursor", ctypes.c_void_p),
                    ("hbrBackground", ctypes.c_void_p), ("lpszMenuName", wt.LPCWSTR),
                    ("lpszClassName", wt.LPCWSTR)]

    cb = WNDPROC(lambda h, m, w, l: u.DefWindowProcW(h, m, w, l))
    SW, SH = u.GetSystemMetrics(0), u.GetSystemMetrics(1)
    wc = WNDCLASS()
    wc.lpfnWndProc = cb
    wc.hInstance = k.GetModuleHandleW(None)
    wc.lpszClassName = "DragGuardProbe"
    u.RegisterClassW(ctypes.byref(wc))
    win = u.CreateWindowExW(0, "DragGuardProbe", "drag-guard-probe",
                            WS_VISIBLE | WS_OVERLAPPEDWINDOW,
                            SW // 3, SH // 4, 700, 500, None, None, wc.hInstance, None)
    try:
        l, t, r, b = rect_of(win)
        move_to(r - 40, (t + b) // 2)
        time.sleep(0.45)
        all_ok &= check("D4 空闲靠近右边缘可正常唤出锁球", ball_in_screen(),
                        "ball_in_screen=%s" % ball_in_screen())
        send_mouse(MOUSEEVENTF_LEFTDOWN)
        time.sleep(0.06)
        move_to(l + 200, (t + b) // 2 + 40)
        time.sleep(0.45)
        all_ok &= check("D5 按住鼠标拖拽期间锁球不弹出/自动淡出", not ball_in_screen())
        send_mouse(MOUSEEVENTF_LEFTUP)
        time.sleep(0.15)
        move_to(r - 40, (t + b) // 2)
        time.sleep(0.45)
        all_ok &= check("D6 松开鼠标后锁球恢复正常唤出", ball_in_screen())
    finally:
        send_mouse(MOUSEEVENTF_LEFTUP)
        u.DestroyWindow(win)
        move_to(home.x, home.y)
        if proc:
            k.CloseHandle(proc)
        restore_all()
    time.sleep(0.2)
    print("RESULT=%s" % ("PASS" if all_ok else "FAIL"))


if __name__ == "__main__":
    main()
