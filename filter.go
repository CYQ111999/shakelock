package main

import (
	"strings"
	"syscall"
)

const (
	GWL_STYLE         = -16
	WS_CAPTION        = 0x00C00000
	WS_EX_TRANSPARENT = 0x00000020
	WS_EX_APPWINDOW   = 0x00040000

	minLockableW = 260
	minLockableH = 160
)

// Transient shell overlays, screenshot masks, menus and tooltips never need a
// lock capsule. Matching the exact Win32 class avoids excluding real media apps.
var excludedClasses = map[string]bool{
	"ScreenClippingHost": true, // Win+Shift+S screen clipping overlay
	"SnipasteFrameWindow": true, // Snipaste capture overlay
	"Windows.UI.Core.CoreWindow": true, // Start menu, shell flyouts, IME candidate window
	"XamlExplorerHostIslandWindow": true, // Taskbar flyouts
	"Windows.UI.Composition.DesktopWindowContentBridge": true,
	"Microsoft.UI.Content.DesktopChildSiteBridge": true,
	"Shell_TrayWnd":          true,
	"Shell_SecondaryTrayWnd": true,
	"#32768":                 true, // system menus
	"tooltips_class32":       true,
}

// Specific capture/shell app window titles. Deliberately narrow so a video
// whose title happens to contain "screenshot" is never filtered out.
var excludedTitles = []string{
	"snipping tool",
	"screen sketch",
	"snipaste",
	"screen clipping",
	"截图工具",
	"屏幕截图",
	"windows 输入体验",
	"windows input experience",
}

func isScreenshotAppTitle(title string) bool {
	t := strings.ToLower(strings.TrimSpace(title))
	for _, s := range excludedTitles {
		if t == s || strings.HasPrefix(t, s) {
			return true
		}
	}
	return false
}

// isLockableWindow decides whether a window is a real content window worth
// pinning. Popups, tool windows, click-through overlays, untitled flyouts and
// capture UIs are ignored so the lock capsule never clutters them.
func isLockableWindow(hwnd syscall.Handle) bool {
	if !isWindow(hwnd) || hwnd == ballHwnd || !isWindowVisible(hwnd) || isDesktopWindow(hwnd) {
		return false
	}
	if excludedClasses[getClassName(hwnd)] {
		return false
	}
	ex := getWindowLongPtr(hwnd, GWL_EXSTYLE)
	if ex&(WS_EX_TOOLWINDOW|WS_EX_NOACTIVATE|WS_EX_TRANSPARENT) != 0 {
		return false
	}
	title := getWindowText(hwnd)
	if isScreenshotAppTitle(title) {
		return false
	}
	var r Rect
	if !getWindowRect(hwnd, &r) || r.Right-r.Left < minLockableW || r.Bottom-r.Top < minLockableH {
		return false
	}
	if title == "" {
		// Untitled windows are almost always transient popups. Only accept a
		// genuine full-screen application window (no caption, app-window flag,
		// covering most of the primary display).
		style := getWindowLongPtr(hwnd, GWL_STYLE)
		sw, sh := getSystemMetrics(SM_CXSCREEN), getSystemMetrics(SM_CYSCREEN)
		if ex&WS_EX_APPWINDOW == 0 || style&WS_CAPTION != 0 || sw <= 0 || sh <= 0 {
			return false
		}
		if float64(r.Right-r.Left) < float64(sw)*0.9 || float64(r.Bottom-r.Top) < float64(sh)*0.9 {
			return false
		}
	}
	return true
}
