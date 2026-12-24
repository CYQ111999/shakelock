package main

import (
	"math"
	"os"
	"runtime"
	"sync"
	"syscall"
	"time"
	"unsafe"
)

// ===== Tunable parameters =====
const (
	hotZoneInner   = 120 // distance inside the window's right edge (px)
	hotZoneOuter   = 90  // distance outside the window's right edge (px)
	pollIntervalMs = 30 // mouse polling interval (ms)
)

const (
	WM_APP_HOVER     = WM_APP + 4
	WM_APP_LEAVE     = WM_APP + 5
	WM_APP_RETOPMOST = WM_APP + 6
	trayUID          = 1
)

var (
	trayData  NOTIFYICONDATAW
	wndProcCB uintptr
	exitOnce  sync.Once
	menuOpen  bool
)

func hoverLoop(stop <-chan struct{}) {
	ticker := time.NewTicker(time.Duration(pollIntervalMs) * time.Millisecond)
	defer ticker.Stop()
	lastHot := false
	var lastHwnd syscall.Handle
	var lastTarget syscall.Handle
	ticks := 0
	const heartbeat = 10 // ~300ms; keeps dismiss cooldown recovering without flooding the queue
	for {
		select {
		case <-stop:
			return
		case <-ticker.C:
			ticks++
			var pt Point
			if !getCursorPos(&pt) {
				continue
			}
			// Never summon or raise the capsule while a drag is in progress
			// (desktop icons, files, window move/resize). A topmost capsule
			// appearing mid-drag could become the drop target or interrupt the
			// drag loop of Explorer or another app. Clicks on the capsule itself
			// are exempt via its rectangle, so toggling the lock still works.
			drag := mouseButtonDown(0x01) || mouseButtonDown(0x04) // VK_LBUTTON, VK_MBUTTON
			if drag {
				overBall := false
				var br Rect
				if getWindowRect(ballHwnd, &br) &&
					pt.X >= br.Left && pt.X <= br.Right && pt.Y >= br.Top && pt.Y <= br.Bottom {
					overBall = true
				}
				if !overBall {
					if phase != phaseHidden {
						lastHot, lastHwnd, lastTarget = false, 0, 0
						postMessage(ballHwnd, WM_APP_LEAVE, 0, 0)
					}
					continue
				}
			}
			hit := windowFromPoint(pt)
			// If the capsule is visible but another window (e.g. the target just
			// promoted to topmost) covers it, raise it back above them instead of
			// letting the cursor fall through and make the capsule look vanished.
			if hit != ballHwnd && phase != phaseHidden {
				var br Rect
				if getWindowRect(ballHwnd, &br) &&
					pt.X >= br.Left && pt.X <= br.Right && pt.Y >= br.Top && pt.Y <= br.Bottom {
					postMessage(ballHwnd, WM_APP_RETOPMOST, 0, 0)
					continue
				}
			}
			if hit == ballHwnd {
				// Cursor is over the ball: keep it visible and clickable, unless
				// the target window disappeared (closed / hidden / minimized)
				// underneath it. Then dismiss so no orphan capsule lingers.
				if !isLockableWindow(lastTarget) {
					if lastHot {
						lastHot, lastHwnd = false, 0
						lastTarget = 0
						postMessage(ballHwnd, WM_APP_LEAVE, 0, 0)
					}
					continue
				}
				lastHot, lastHwnd = true, lastTarget
				continue
			}
			hwnd := getAncestor(hit, GA_ROOT)
			if isDesktopWindow(hit) || isDesktopWindow(hwnd) {
				// Never summon the lock on the desktop shell itself.
				hwnd = 0
			} else if !isWindow(hwnd) || hwnd == ballHwnd {
				hwnd = getForegroundWindow()
			}
			// Ignore transient popups, tool windows, screenshot overlays and
			// untitled flyouts; do not fall back to the foreground window when
			// the cursor is over such an overlay.
			if !isLockableWindow(hwnd) {
				hwnd = 0
			}
			hot := false
			if hwnd != 0 {
				var r Rect
				if getWindowRect(hwnd, &r) {
					inner := int32(math.Round(hotZoneInner * dpiScale))
					outer := int32(math.Round(hotZoneOuter * dpiScale))
					hot = pt.X >= r.Right-inner && pt.X <= r.Right+outer &&
						pt.Y >= r.Top && pt.Y <= r.Bottom
				}
			}
			// The capsule sits just outside the target's right edge. Crossing the
			// small gap toward it can hit another window; keep the ball alive so it
			// never fades out under the cursor before it can be clicked.
			if !hot && isLockableWindow(lastTarget) && phase != phaseHidden {
				var br Rect
				if getWindowRect(ballHwnd, &br) {
					pad := int32(math.Round(24 * dpiScale))
					if pt.X >= br.Left-pad && pt.X <= br.Right+pad &&
						pt.Y >= br.Top-pad && pt.Y <= br.Bottom+pad {
						hot = true
						hwnd = lastTarget
					}
				}
			}
			if hot == lastHot && hwnd == lastHwnd && ticks%heartbeat != 0 {
				continue
			}
			lastHot, lastHwnd = hot, hwnd
			dbg("hover hot=%v hwnd=%v", hot, hwnd)
			if hot {
				lastTarget = hwnd
				postMessage(ballHwnd, WM_APP_HOVER, uintptr(hwnd), 0)
			} else {
				postMessage(ballHwnd, WM_APP_LEAVE, 0, 0)
			}
		}
	}
}

func exitApp() {
	exitOnce.Do(func() {
		dbg("exitApp")
		shellNotifyIcon(NIM_DELETE, &trayData)
		cleanupBall()
		postQuitMessage(0)
	})
}

// exitAppByUser is the tray-menu exit path: it records the user's intent so a
// watchdog will not immediately restart the process.
func exitAppByUser() {
	dbg("exitAppByUser")
	markUserExit()
	exitApp()
}

func wndProc(hwnd syscall.Handle, msg uint32, wParam, lParam uintptr) uintptr {
	msgSeq.Add(1)
	switch msg {
	case WM_APP_HOVER:
		dbg("msg HOVER wParam=%v", wParam)
		showBallForTarget(syscall.Handle(wParam))
		return 0
	case WM_APP_LEAVE:
		dbg("msg LEAVE")
		onHoverLeave()
		return 0
	case WM_APP_RETOPMOST:
		raiseBall()
		return 0
	case WM_APP_EXIT:
		dbg("msg EXIT")
		exitAppByUser()
		return 0
	case WM_APP_TRAY:
		dbg("msg TRAY lParam=%v", lParam)
		if lParam == WM_RBUTTONUP && !menuOpen {
			showTrayMenu()
		}
		return 0
	case WM_COMMAND:
		if uint32(wParam&0xFFFF) == ID_TRAY_EXIT {
			postMessage(ballHwnd, WM_APP_EXIT, 0, 0)
		}
		return 0
	case WM_SETCURSOR:
		// Forced arrow cursor: layered tool windows without a class cursor show the busy spinner.
		setCursor(loadArrowCursor())
		return 1
	case WM_LBUTTONDOWN:
		dbg("msg LBUTTONDOWN")
		toggleLock()
		return 0
	case WM_RBUTTONDOWN:
		dbg("msg RBUTTONDOWN")
		dismissBall()
		return 0
	case WM_TIMER:
		if uint32(wParam) == animTimerID {
			tickAnim()
		}
		return 0
	case WM_DESTROY:
		exitApp()
		return 0
	}
	return defWindowProc(hwnd, msg, wParam, lParam)
}

// showTrayMenu runs on the UI thread; TrackPopupMenu pumps messages while open.
func showTrayMenu() {
	menuOpen = true
	defer func() { menuOpen = false }()
	var pt Point
	if !getCursorPos(&pt) {
		return
	}
	menu := createPopupMenu()
	if menu == 0 {
		return
	}
	defer destroyMenu(menu)
	text, _ := syscall.UTF16PtrFromString("退出 ShakeLock")
	appendMenu(menu, MF_STRING, ID_TRAY_EXIT, text)
	setForegroundWindow(ballHwnd)
	selection := trackPopupMenu(menu, pt.X, pt.Y)
	postMessage(ballHwnd, WM_NULL, 0, 0)
	if selection == ID_TRAY_EXIT {
		dbg("tray menu EXIT")
		postMessage(ballHwnd, WM_APP_EXIT, 0, 0)
	}
}

func initTray() {
	dbg("initTray begin")
	trayData = NOTIFYICONDATAW{}
	trayData.CbSize = uint32(unsafe.Sizeof(NOTIFYICONDATAW{}))
	trayData.HWnd = ballHwnd
	trayData.UID = trayUID
	trayData.UFlags = NIF_MESSAGE | NIF_ICON | NIF_TIP
	trayData.UCallbackMessage = WM_APP_TRAY
	trayData.HIcon = loadApplicationIcon()
	tip, _ := syscall.UTF16FromString("ShakeLock - 靠近窗口右边缘唤出锁球，右键托盘可退出")
	copy(trayData.SzTip[:], tip)
	shellNotifyIcon(NIM_ADD, &trayData)
	dbg("initTray end")
}

func main() {
	// Win32 windows and their message queue are bound to the creating OS thread.
	// Without LockOSThread, Go may migrate main's goroutine to another thread and
	// GetMessageW/PeekMessageW will never see the window's messages.
	runtime.LockOSThread()
	// The scheduled watchdog launches "--watchdog" so it can honor the
	// tray-exit flag without breaking manual launches (which clear the flag).
	watchdogMode := false
	for _, a := range os.Args[1:] {
		if a == "--watchdog" {
			watchdogMode = true
		}
	}
	if watchdogMode && userExitFlagExists() {
		dbg("watchdog: user exit flag present, skip")
		return
	}
	if !acquireSingleInstance() {
		dbg("another instance already running, exit")
		return
	}
	dbg("main start")
	clearUserExitFlag()
	initDpi()
	instance := getModuleHandle()
	wndProcCB = syscall.NewCallback(wndProc)
	if !initBall(instance, wndProcCB) {
		dbg("initBall FAILED")
		return
	}
	dbg("initBall ok hwnd=%v dpiScale=%.2f ball=%dx%d", ballHwnd, dpiScale, ballW, ballH)
	initTray()

	stop := make(chan struct{})
	go hoverLoop(stop)
	go watchdog(stop)
	defer close(stop)

	dbg("enter message loop")
	var msg Msg
	for {
		loopSeq.Add(1)
		ret := getMessage(&msg)
		if ret <= 0 {
			break
		}
		translateMessage(&msg)
		dispatchMessage(&msg)
	}
	dbg("message loop end")
	cleanupBall()
}
