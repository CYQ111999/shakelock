package main

import (
	"syscall"
	"unsafe"
)

const (
	WS_POPUP         = 0x80000000
	WS_VISIBLE       = 0x10000000
	WS_EX_LAYERED    = 0x00080000
	WS_EX_TOPMOST    = 0x00000008
	WS_EX_TOOLWINDOW = 0x00000080
	WS_EX_NOACTIVATE = 0x08000000

	HWND_TOPMOST   = ^syscall.Handle(0) // -1
	HWND_NOTOPMOST = ^syscall.Handle(1) // -2
	SWP_NOSIZE     = 0x0001
	SWP_NOMOVE     = 0x0002
	SWP_NOZORDER   = 0x0004
	SWP_NOACTIVATE = 0x0010

	SW_HIDE   = 0
	SW_SHOWNA = 8

	WM_DESTROY     = 0x0002
	WM_NULL        = 0x0000
	WM_QUIT        = 0x0012
	WM_PAINT       = 0x000F
	WM_SETCURSOR   = 0x0020
	WM_COMMAND     = 0x0111
	WM_TIMER       = 0x0113
	WM_MOUSEMOVE   = 0x0200
	WM_LBUTTONDOWN = 0x0201
	WM_LBUTTONUP   = 0x0202
	WM_RBUTTONDOWN = 0x0204
	WM_RBUTTONUP   = 0x0205
	WM_MOUSELEAVE  = 0x02A3
	WM_APP         = 0x8000
	WM_APP_SHAKE   = WM_APP + 1
	WM_APP_EXIT    = WM_APP + 2
	WM_APP_TRAY    = WM_APP + 3

	GWL_EXSTYLE    = -20
	GA_ROOT        = 2
	PM_REMOVE      = 0x0001
	ULW_ALPHA      = 0x00000002
	AC_SRC_OVER    = 0x00
	AC_SRC_ALPHA   = 0x01
	DIB_RGB_COLORS = 0
	BI_RGB         = 0

	SM_CXSCREEN         = 0
	SM_CYSCREEN         = 1
	SM_XVIRTUALSCREEN   = 76
	SM_YVIRTUALSCREEN   = 77
	SM_CXVIRTUALSCREEN  = 78
	SM_CYVIRTUALSCREEN  = 79
	IDI_APPLICATION     = 32512
	IDC_ARROW       = 32512
	IMAGE_ICON      = 1
	LR_DEFAULTSIZE  = 0x00000040

	NIM_ADD        = 0x00000000
	NIM_DELETE     = 0x00000002
	NIF_MESSAGE    = 0x00000001
	NIF_ICON       = 0x00000002
	NIF_TIP        = 0x00000004
	MF_STRING      = 0x0000
	TPM_NONOTIFY   = 0x0080
	TPM_RETURNCMD  = 0x0100
	ID_TRAY_EXIT   = 1001
)

type Point struct {
	X int32
	Y int32
}

type Size struct {
	CX int32
	CY int32
}

type Rect struct {
	Left   int32
	Top    int32
	Right  int32
	Bottom int32
}

// MSG on x64 is 48 bytes including lPrivate; keep struct size aligned with Win32.
type Msg struct {
	Hwnd     syscall.Handle
	Message  uint32
	WParam   uintptr
	LParam   uintptr
	Time     uint32
	Pt       Point
	LPrivate uint32
}

type WNDCLASSEXW struct {
	CbSize        uint32
	Style         uint32
	LpfnWndProc   uintptr
	CbClsExtra    int32
	CbWndExtra    int32
	HInstance     syscall.Handle
	HIcon         syscall.Handle
	HCursor       syscall.Handle
	HbrBackground syscall.Handle
	LpszMenuName  *uint16
	LpszClassName *uint16
	HIconSm       syscall.Handle
}

type BITMAPINFOHEADER struct {
	BiSize          uint32
	BiWidth         int32
	BiHeight        int32
	BiPlanes        uint16
	BiBitCount      uint16
	BiCompression   uint32
	BiSizeImage     uint32
	BiXPelsPerMeter int32
	BiYPelsPerMeter int32
	BiClrUsed       uint32
	BiClrImportant  uint32
}

type BITMAPINFO struct {
	BmiHeader BITMAPINFOHEADER
	BmiColors [1]uint32
}

type BLENDFUNCTION struct {
	BlendOp             byte
	BlendFlags          byte
	SourceConstantAlpha byte
	AlphaFormat         byte
}

type NOTIFYICONDATAW struct {
	CbSize           uint32
	HWnd             syscall.Handle
	UID              uint32
	UFlags           uint32
	UCallbackMessage uint32
	HIcon            syscall.Handle
	SzTip            [128]uint16
	DwState          uint32
	DwStateMask      uint32
	SzInfo           [256]uint16
	UTimeout         uint32
	SzInfoTitle      [64]uint16
	DwInfoFlags      uint32
	GuidItem         syscall.GUID
	HBalloonIcon     syscall.Handle
}

var (
	user32  = syscall.NewLazyDLL("user32.dll")
	gdi32   = syscall.NewLazyDLL("gdi32.dll")
	shell32 = syscall.NewLazyDLL("shell32.dll")
	k32     = syscall.NewLazyDLL("kernel32.dll")

	procGetModuleHandleW       = k32.NewProc("GetModuleHandleW")
	procGetLastError           = k32.NewProc("GetLastError")
	procRegisterClassExW       = user32.NewProc("RegisterClassExW")
	procCreateWindowExW        = user32.NewProc("CreateWindowExW")
	procDefWindowProcW         = user32.NewProc("DefWindowProcW")
	procGetMessageW            = user32.NewProc("GetMessageW")
	procPeekMessageW           = user32.NewProc("PeekMessageW")
	procTranslateMessage       = user32.NewProc("TranslateMessage")
	procDispatchMessageW       = user32.NewProc("DispatchMessageW")
	procPostMessageW           = user32.NewProc("PostMessageW")
	procPostQuitMessage        = user32.NewProc("PostQuitMessage")
	procShowWindow             = user32.NewProc("ShowWindow")
	procGetCursorPos           = user32.NewProc("GetCursorPos")
	procWindowFromPoint        = user32.NewProc("WindowFromPoint")
	procGetAncestor            = user32.NewProc("GetAncestor")
	procGetForegroundWindow    = user32.NewProc("GetForegroundWindow")
	procGetWindowRect          = user32.NewProc("GetWindowRect")
	procIsWindow               = user32.NewProc("IsWindow")
	procIsWindowVisible        = user32.NewProc("IsWindowVisible")
	procIsHungAppWindow        = user32.NewProc("IsHungAppWindow")
	procGetClassNameW          = user32.NewProc("GetClassNameW")
	procGetWindowTextW         = user32.NewProc("GetWindowTextW")
	procGetDesktopWindow       = user32.NewProc("GetDesktopWindow")
	procGetWindowLongPtrW      = user32.NewProc("GetWindowLongPtrW")
	procSetWindowPos           = user32.NewProc("SetWindowPos")
	procGetSystemMetrics       = user32.NewProc("GetSystemMetrics")
	procSetTimer               = user32.NewProc("SetTimer")
	procKillTimer              = user32.NewProc("KillTimer")
	procLoadIconW              = user32.NewProc("LoadIconW")
	procLoadCursorW            = user32.NewProc("LoadCursorW")
	procLoadImageW             = user32.NewProc("LoadImageW")
	procSetCursor              = user32.NewProc("SetCursor")
	procSetForegroundWindow    = user32.NewProc("SetForegroundWindow")
	procCreatePopupMenu        = user32.NewProc("CreatePopupMenu")
	procAppendMenuW            = user32.NewProc("AppendMenuW")
	procTrackPopupMenu         = user32.NewProc("TrackPopupMenu")
	procDestroyMenu            = user32.NewProc("DestroyMenu")
	procGetDC                  = user32.NewProc("GetDC")
	procReleaseDC              = user32.NewProc("ReleaseDC")
	procUpdateLayeredWindow    = user32.NewProc("UpdateLayeredWindow")
	procCreateCompatibleDC     = gdi32.NewProc("CreateCompatibleDC")
	procCreateDIBSection       = gdi32.NewProc("CreateDIBSection")
	procSelectObject           = gdi32.NewProc("SelectObject")
	procDeleteObject           = gdi32.NewProc("DeleteObject")
	procDeleteDC               = gdi32.NewProc("DeleteDC")
	procDestroyIcon            = user32.NewProc("DestroyIcon")
	procSetProcessDPIAware     = user32.NewProc("SetProcessDPIAware")
	procGetDpiForSystem        = user32.NewProc("GetDpiForSystem")
	procShellNotifyIconW       = shell32.NewProc("Shell_NotifyIconW")
	procCreateMutexW           = k32.NewProc("CreateMutexW")
	procCloseHandle            = k32.NewProc("CloseHandle")
	procGetCurrentThreadId     = k32.NewProc("GetCurrentThreadId")
	procGetWindowThreadProcessId = user32.NewProc("GetWindowThreadProcessId")
	procAttachThreadInput      = user32.NewProc("AttachThreadInput")
	procGetAsyncKeyState       = user32.NewProc("GetAsyncKeyState")
)

func getLastError() uint32 {
	r, _, _ := procGetLastError.Call()
	return uint32(r)
}

func getModuleHandle() syscall.Handle {
	h, _, _ := procGetModuleHandleW.Call(0)
	return syscall.Handle(h)
}

func registerClassEx(wc *WNDCLASSEXW) uint16 {
	r, _, _ := procRegisterClassExW.Call(uintptr(unsafe.Pointer(wc)))
	return uint16(r)
}

func createWindowEx(exStyle uint32, className, windowName *uint16, style uint32, x, y, w, h int32, parent, menu, instance syscall.Handle, param uintptr) syscall.Handle {
	r, _, _ := procCreateWindowExW.Call(
		uintptr(exStyle), uintptr(unsafe.Pointer(className)), uintptr(unsafe.Pointer(windowName)),
		uintptr(style), uintptr(x), uintptr(y), uintptr(w), uintptr(h),
		uintptr(parent), uintptr(menu), uintptr(instance), param,
	)
	return syscall.Handle(r)
}

func defWindowProc(hwnd syscall.Handle, msg uint32, wParam, lParam uintptr) uintptr {
	r, _, _ := procDefWindowProcW.Call(uintptr(hwnd), uintptr(msg), wParam, lParam)
	return r
}

func getMessage(msg *Msg) int32 {
	r, _, _ := procGetMessageW.Call(uintptr(unsafe.Pointer(msg)), 0, 0, 0)
	return int32(r)
}

func peekMessage(msg *Msg) int32 {
	r, _, _ := procPeekMessageW.Call(uintptr(unsafe.Pointer(msg)), 0, 0, 0, uintptr(PM_REMOVE))
	return int32(r)
}

func translateMessage(msg *Msg) {
	procTranslateMessage.Call(uintptr(unsafe.Pointer(msg)))
}

func dispatchMessage(msg *Msg) {
	procDispatchMessageW.Call(uintptr(unsafe.Pointer(msg)))
}

func postMessage(hwnd syscall.Handle, msg uint32, wParam, lParam uintptr) bool {
	r, _, _ := procPostMessageW.Call(uintptr(hwnd), uintptr(msg), wParam, lParam)
	return r != 0
}

func postQuitMessage(code int32) {
	procPostQuitMessage.Call(uintptr(code))
}

func showWindow(hwnd syscall.Handle, cmd int32) {
	procShowWindow.Call(uintptr(hwnd), uintptr(cmd))
}

func getCursorPos(pt *Point) bool {
	r, _, _ := procGetCursorPos.Call(uintptr(unsafe.Pointer(pt)))
	return r != 0
}

// On x64, POINT is passed by value as a single 64-bit argument.
func windowFromPoint(pt Point) syscall.Handle {
	packed := uint64(uint32(pt.X)) | (uint64(uint32(pt.Y)) << 32)
	r, _, _ := procWindowFromPoint.Call(uintptr(packed))
	return syscall.Handle(r)
}

func getAncestor(hwnd syscall.Handle, flags uint32) syscall.Handle {
	r, _, _ := procGetAncestor.Call(uintptr(hwnd), uintptr(flags))
	return syscall.Handle(r)
}

func getForegroundWindow() syscall.Handle {
	r, _, _ := procGetForegroundWindow.Call()
	return syscall.Handle(r)
}

func getWindowRect(hwnd syscall.Handle, rect *Rect) bool {
	r, _, _ := procGetWindowRect.Call(uintptr(hwnd), uintptr(unsafe.Pointer(rect)))
	return r != 0
}

func getWindowLongPtr(hwnd syscall.Handle, index int32) uintptr {
	r, _, _ := procGetWindowLongPtrW.Call(uintptr(hwnd), uintptr(index))
	return r
}

func isWindow(hwnd syscall.Handle) bool {
	if hwnd == 0 {
		return false
	}
	r, _, _ := procIsWindow.Call(uintptr(hwnd))
	return r != 0
}

func isWindowVisible(hwnd syscall.Handle) bool {
	if hwnd == 0 {
		return false
	}
	r, _, _ := procIsWindowVisible.Call(uintptr(hwnd))
	return r != 0
}

// isHungAppWindow reports whether the window's thread has stopped pumping
// messages (Windows marks it "Not Responding" after ~5 s). Cross-thread
// SetWindowPos blocks until that thread processes the message, so we never
// summon a capsule for, or try to pin, a hung window.
func isHungAppWindow(hwnd syscall.Handle) bool {
	if hwnd == 0 {
		return false
	}
	r, _, _ := procIsHungAppWindow.Call(uintptr(hwnd))
	return r != 0
}

func getClassName(hwnd syscall.Handle) string {
	if hwnd == 0 {
		return ""
	}
	var buf [256]uint16
	n, _, _ := procGetClassNameW.Call(uintptr(hwnd), uintptr(unsafe.Pointer(&buf[0])), uintptr(len(buf)))
	return syscall.UTF16ToString(buf[:int(n)])
}

func getWindowText(hwnd syscall.Handle) string {
	if hwnd == 0 {
		return ""
	}
	var buf [512]uint16
	n, _, _ := procGetWindowTextW.Call(uintptr(hwnd), uintptr(unsafe.Pointer(&buf[0])), uintptr(len(buf)))
	return syscall.UTF16ToString(buf[:int(n)])
}

// isDesktopWindow covers the desktop shell windows whose rect spans the whole
// screen; pinning them is meaningless and would make the lock appear on the desktop.
func isDesktopWindow(hwnd syscall.Handle) bool {
	if hwnd == 0 {
		return false
	}
	r, _, _ := procGetDesktopWindow.Call()
	if syscall.Handle(r) == hwnd {
		return true
	}
	switch getClassName(hwnd) {
	case "Progman", "WorkerW", "SHELLDLL_DefView":
		return true
	}
	return false
}

func setWindowPos(hwnd, insertAfter syscall.Handle, x, y int32, flags uint32) bool {
	r, _, _ := procSetWindowPos.Call(uintptr(hwnd), uintptr(insertAfter), uintptr(x), uintptr(y), 0, 0, uintptr(flags))
	return r != 0
}

func getSystemMetrics(index int32) int32 {
	r, _, _ := procGetSystemMetrics.Call(uintptr(index))
	return int32(r)
}

func setProcessDPIAware() {
	procSetProcessDPIAware.Call()
}

func getDpiForSystem() int32 {
	r, _, _ := procGetDpiForSystem.Call()
	return int32(r)
}

func destroyIcon(icon syscall.Handle) {
	if icon != 0 {
		procDestroyIcon.Call(uintptr(icon))
	}
}

func setTimer(hwnd syscall.Handle, id uintptr, elapsed uint32) uintptr {
	r, _, _ := procSetTimer.Call(uintptr(hwnd), id, uintptr(elapsed), 0)
	return r
}

func killTimer(hwnd syscall.Handle, id uintptr) {
	procKillTimer.Call(uintptr(hwnd), id)
}

var appIcon syscall.Handle

func loadApplicationIcon() syscall.Handle {
	if appIcon != 0 {
		return appIcon
	}
	instance := getModuleHandle()
	// Resource ID 1 comes from icon.syso (RT_GROUP_ICON / RT_ICON).
	r, _, _ := procLoadImageW.Call(uintptr(instance), uintptr(1), uintptr(IMAGE_ICON), 0, 0, uintptr(LR_DEFAULTSIZE))
	if r == 0 {
		r, _, _ = procLoadIconW.Call(0, uintptr(IDI_APPLICATION))
	}
	appIcon = syscall.Handle(r)
	return appIcon
}

var arrowCursor syscall.Handle

func loadArrowCursor() syscall.Handle {
	if arrowCursor == 0 {
		r, _, _ := procLoadCursorW.Call(0, uintptr(IDC_ARROW))
		arrowCursor = syscall.Handle(r)
	}
	return arrowCursor
}

func setCursor(cursor syscall.Handle) syscall.Handle {
	r, _, _ := procSetCursor.Call(uintptr(cursor))
	return syscall.Handle(r)
}

func setForegroundWindow(hwnd syscall.Handle) bool {
	r, _, _ := procSetForegroundWindow.Call(uintptr(hwnd))
	return r != 0
}

func getCurrentThreadId() uint32 {
	r, _, _ := procGetCurrentThreadId.Call()
	return uint32(r)
}

func getWindowThreadProcessId(hwnd syscall.Handle) uint32 {
	r, _, _ := procGetWindowThreadProcessId.Call(uintptr(hwnd), 0)
	return uint32(r)
}

func attachThreadInput(from, to uint32, attach bool) bool {
	v := uintptr(0)
	if attach {
		v = 1
	}
	r, _, _ := procAttachThreadInput.Call(uintptr(from), uintptr(to), v)
	return r != 0
}

func mouseButtonDown(vk uintptr) bool {
	r, _, _ := procGetAsyncKeyState.Call(vk)
	return uint16(r)&0x8000 != 0
}

func shellNotifyIcon(op uint32, data *NOTIFYICONDATAW) bool {
	r, _, _ := procShellNotifyIconW.Call(uintptr(op), uintptr(unsafe.Pointer(data)))
	return r != 0
}

func createPopupMenu() syscall.Handle {
	r, _, _ := procCreatePopupMenu.Call()
	return syscall.Handle(r)
}

func appendMenu(menu syscall.Handle, flags, id uintptr, text *uint16) bool {
	r, _, _ := procAppendMenuW.Call(uintptr(menu), flags, id, uintptr(unsafe.Pointer(text)))
	return r != 0
}

func trackPopupMenu(menu syscall.Handle, x, y int32) uintptr {
	r, _, _ := procTrackPopupMenu.Call(uintptr(menu), uintptr(TPM_NONOTIFY|TPM_RETURNCMD), uintptr(x), uintptr(y), 0, uintptr(ballHwnd), 0)
	return r
}

func destroyMenu(menu syscall.Handle) {
	procDestroyMenu.Call(uintptr(menu))
}

func getDC(hwnd syscall.Handle) syscall.Handle {
	r, _, _ := procGetDC.Call(uintptr(hwnd))
	return syscall.Handle(r)
}

func releaseDC(hwnd, dc syscall.Handle) {
	procReleaseDC.Call(uintptr(hwnd), uintptr(dc))
}

func createCompatibleDC(dc syscall.Handle) syscall.Handle {
	r, _, _ := procCreateCompatibleDC.Call(uintptr(dc))
	return syscall.Handle(r)
}

func createDIBSection(dc syscall.Handle, bmi *BITMAPINFO, usage uint32) (syscall.Handle, unsafe.Pointer) {
	var bits unsafe.Pointer
	r, _, _ := procCreateDIBSection.Call(uintptr(dc), uintptr(unsafe.Pointer(bmi)), uintptr(usage), uintptr(unsafe.Pointer(&bits)), 0, 0)
	return syscall.Handle(r), bits
}

func selectObject(dc, obj syscall.Handle) syscall.Handle {
	r, _, _ := procSelectObject.Call(uintptr(dc), uintptr(obj))
	return syscall.Handle(r)
}

func deleteObject(obj syscall.Handle) {
	procDeleteObject.Call(uintptr(obj))
}

func deleteDC(dc syscall.Handle) {
	procDeleteDC.Call(uintptr(dc))
}

// acquireSingleInstance returns true only for the first ShakeLock process in this
// desktop session. The OS releases the named mutex automatically on process exit.
func acquireSingleInstance() bool {
	name, err := syscall.UTF16PtrFromString(`Local\ShakeLock_SingleInstance`)
	if err != nil {
		return false
	}
	h, _, callErr := procCreateMutexW.Call(0, 1, uintptr(unsafe.Pointer(name)))
	if h == 0 {
		return false
	}
	if callErr == syscall.Errno(183) { // ERROR_ALREADY_EXISTS
		procCloseHandle.Call(h)
		return false
	}
	return true
}

// UpdateLayeredWindow takes a BLENDFUNCTION* (unlike AlphaBlend, which packs it by value).
func updateLayeredWindow(hwnd, dcDst syscall.Handle, dst *Point, size *Size, dcSrc syscall.Handle, src *Point, alpha byte) bool {
	blend := BLENDFUNCTION{
		BlendOp:             AC_SRC_OVER,
		SourceConstantAlpha: alpha,
		AlphaFormat:         AC_SRC_ALPHA,
	}
	r, _, _ := procUpdateLayeredWindow.Call(
		uintptr(hwnd), uintptr(dcDst), uintptr(unsafe.Pointer(dst)), uintptr(unsafe.Pointer(size)),
		uintptr(dcSrc), uintptr(unsafe.Pointer(src)), 0, uintptr(unsafe.Pointer(&blend)), uintptr(ULW_ALPHA),
	)
	return r != 0
}
