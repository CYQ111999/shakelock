package main

import (
	"math"
	"sync"
	"syscall"
	"time"
	"unsafe"
)

const (
	baseBallW    = 36 // logical size at 96 DPI
	baseBallH    = 72
	animTimerID  = 2
	animInMs     = 220
	animOutMs    = 200
	dismissMs    = 400 // brief cooldown after dismiss; re-armed when cursor leaves hot zone
)

var (
	ballW     int32 = baseBallW
	ballH     int32 = baseBallH
	slidePx   int32 = 8
	dpiScale  float64 = 1
	cleanupOnce sync.Once
)

type animPhase int

const (
	phaseHidden animPhase = iota
	phaseIn
	phaseVisible
	phaseOut
)

var (
	ballHwnd     syscall.Handle
	ballMemDC    syscall.Handle
	ballBitmap   syscall.Handle
	ballOldObj   syscall.Handle
	ballBits     unsafe.Pointer
	ballLocked   bool
	targetHwnd   syscall.Handle
	phase        = phaseHidden
	phaseStart   int64
	ballX, ballY int32
	dismissUntil int64
	dismissed    bool
)

type rgba struct {
	r, g, b, a float64
}

func clamp(v, lo, hi float64) float64 {
	if v < lo {
		return lo
	}
	if v > hi {
		return hi
	}
	return v
}

func easeOutCubic(p float64) float64 {
	q := 1 - p
	return 1 - q*q*q
}

func easeInCubic(p float64) float64 {
	return p * p * p
}

func sdRoundRect(px, py, bx, by, radius float64) float64 {
	qx := math.Abs(px) - bx + radius
	qy := math.Abs(py) - by + radius
	return math.Min(math.Max(qx, qy), 0) + math.Hypot(math.Max(qx, 0), math.Max(qy, 0)) - radius
}

func distToSegment(px, py, x1, y1, x2, y2 float64) float64 {
	vx, vy := x2-x1, y2-y1
	wx, wy := px-x1, py-y1
	t := clamp((wx*vx+wy*vy)/(vx*vx+vy*vy), 0, 1)
	return math.Hypot(px-(x1+t*vx), py-(y1+t*vy))
}

func over(base, top rgba) rgba {
	outA := top.a + base.a*(1-top.a)
	if outA <= 0 {
		return rgba{}
	}
	w := base.a * (1 - top.a)
	return rgba{
		r: (top.r*top.a + base.r*w) / outA,
		g: (top.g*top.a + base.g*w) / outA,
		b: (top.b*top.a + base.b*w) / outA,
		a: outA,
	}
}

func strokeCoverage(d, halfWidth float64) float64 {
	return clamp(halfWidth+0.5-d, 0, 1)
}

// sampleBall renders one sub-pixel of the frosted-glass lock capsule.
func sampleBall(px, py float64, locked bool) rgba {
	dCap := sdRoundRect(px, py, 17.0, 34.0, 13.0)
	capA := clamp(0.5-dCap, 0, 1)
	if capA <= 0 {
		return rgba{}
	}

	bg := rgba{0.10, 0.12, 0.16, 0.34}
	border := rgba{1, 1, 1, 0.55}
	if locked {
		bg = rgba{0.22, 0.16, 0.08, 0.40}
		border = rgba{1, 0.78, 0.45, 0.78}
	}
	col := rgba{bg.r, bg.g, bg.b, bg.a * capA}
	if dCap > -1.1 {
		col = over(col, rgba{border.r, border.g, border.b, border.a * capA})
	}

	line := rgba{1, 1, 1, 0.96}
	lineA := 0.0

	// Lock body: rounded rectangle outline.
	bodyD := math.Abs(sdRoundRect(px, py-6.0, 8.5, 6.2, 2.6))
	lineA = math.Max(lineA, strokeCoverage(bodyD, 0.95))

	// Keyhole: short horizontal dash (matches reference).
	lineA = math.Max(lineA, strokeCoverage(distToSegment(px, py, -2.4, 6.0, 2.4, 6.0), 0.9))

	// Shackle
	if locked {
		cx, cy, r := 0.0, -1.2, 5.8
		archD := math.Abs(math.Hypot(px-cx, py-cy) - r)
		if py <= cy+0.5 {
			lineA = math.Max(lineA, strokeCoverage(archD, 0.95))
		}
		lineA = math.Max(lineA, strokeCoverage(distToSegment(px, py, cx-r, cy, cx-r, 0.0), 0.95))
		lineA = math.Max(lineA, strokeCoverage(distToSegment(px, py, cx+r, cy, cx+r, 0.0), 0.95))
	} else {
		// Open shackle: left leg attached, arch curves up and opens to the upper right.
		cx, cy, r := 2.2, -3.2, 5.8
		ang := math.Atan2(py-cy, px-cx)
		if ang > 0 {
			ang -= 2 * math.Pi
		}
		archD := math.Abs(math.Hypot(px-cx, py-cy) - r)
		if ang >= -math.Pi && ang <= -0.35 {
			lineA = math.Max(lineA, strokeCoverage(archD, 0.95))
		}
		lineA = math.Max(lineA, strokeCoverage(distToSegment(px, py, cx-r, cy, cx-r, 0.0), 0.95))
	}

	if lineA > 0 {
		col = over(col, rgba{line.r, line.g, line.b, line.a * lineA * capA})
	}
	return col
}

func initDpi() {
	setProcessDPIAware()
	dpi := getDpiForSystem()
	if dpi < 96 {
		dpi = 96
	}
	dpiScale = float64(dpi) / 96.0
	ballW = int32(math.Round(baseBallW * dpiScale))
	ballH = int32(math.Round(baseBallH * dpiScale))
	slidePx = int32(math.Round(8 * dpiScale))
}

func renderPixels(locked bool) {
	if ballBits == nil {
		return
	}
	halfW, halfH := float64(ballW)/2.0, float64(ballH)/2.0
	pixels := unsafe.Slice((*byte)(ballBits), int(ballW)*int(ballH)*4)
	for y := 0; y < int(ballH); y++ {
		for x := 0; x < int(ballW); x++ {
			var sr, sg, sb, sa float64
			for sy := 0; sy < 2; sy++ {
				for sx := 0; sx < 2; sx++ {
					px := (float64(x) + (float64(sx)+0.5)/2.0 - halfW) / dpiScale
					py := (float64(y) + (float64(sy)+0.5)/2.0 - halfH) / dpiScale
					c := sampleBall(px, py, locked)
					sr += c.r * c.a
					sg += c.g * c.a
					sb += c.b * c.a
					sa += c.a
				}
			}
			a := sa / 4.0
			i := (y*int(ballW) + x) * 4
			if a <= 0 {
				pixels[i], pixels[i+1], pixels[i+2], pixels[i+3] = 0, 0, 0, 0
				continue
			}
			pixels[i] = byte(clamp(sb/4.0*255, 0, 255))
			pixels[i+1] = byte(clamp(sg/4.0*255, 0, 255))
			pixels[i+2] = byte(clamp(sr/4.0*255, 0, 255))
			pixels[i+3] = byte(clamp(a*255, 0, 255))
		}
	}
}

func paintBallAt(alpha float64, x, y int32) {
	// Move and update layered content in one atomic UpdateLayeredWindow call.
	// Mixing UpdateLayeredWindow (hdcDst=NULL, pptDst=NULL) with SetWindowPos
	// lets DWM briefly composite an uninitialized black rect at the new position.
	ptDst := Point{x, y}
	ptZero := Point{0, 0}
	sz := Size{ballW, ballH}
	ok := updateLayeredWindow(ballHwnd, 0, &ptDst, &sz, ballMemDC, &ptZero, byte(clamp(alpha*255, 0, 255)))
	dbg("paint alpha=%.2f x=%d y=%d ok=%v err=%d", alpha, x, y, ok, getLastError())
}

func paintBall(alpha float64, x int32) {
	paintBallAt(alpha, x, ballY)
}

// parkBall keeps the layered window alive but completely off-screen and
// transparent. Never calling ShowWindow(SW_HIDE)/SW_SHOWNA avoids the DWM
// black-surface flash that can occur on some shows of a layered window.
func parkBall() {
	vx := getSystemMetrics(SM_XVIRTUALSCREEN)
	vy := getSystemMetrics(SM_YVIRTUALSCREEN)
	paintBallAt(0, vx-ballW-200, vy-ballH-200)
}

// raiseBall restores the capsule above the target after a z-order change and
// keeps the lock icon in sync with the real topmost state.
func raiseBall() {
	if phase == phaseHidden {
		return
	}
	if targetHwnd != 0 && isWindow(targetHwnd) {
		live := isTopmost(targetHwnd)
		if live != ballLocked {
			ballLocked = live
			renderPixels(ballLocked)
			paintBall(currentAlpha(time.Now().UnixMilli()), ballX)
			return
		}
	}
	setWindowPos(ballHwnd, HWND_TOPMOST, 0, 0, SWP_NOMOVE|SWP_NOSIZE|SWP_NOACTIVATE)
}

func currentAlpha(now int64) float64 {
	switch phase {
	case phaseVisible:
		return 1
	case phaseIn:
		return easeOutCubic(clamp(float64(now-phaseStart)/float64(animInMs), 0, 1))
	case phaseOut:
		return 1 - easeInCubic(clamp(float64(now-phaseStart)/float64(animOutMs), 0, 1))
	}
	return 0
}

func isTopmost(hwnd syscall.Handle) bool {
	return (getWindowLongPtr(hwnd, GWL_EXSTYLE) & WS_EX_TOPMOST) != 0
}

func showBallForTarget(hwnd syscall.Handle) {
	if !isWindow(hwnd) || hwnd == ballHwnd {
		dbg("show skip invalid hwnd=%v", hwnd)
		return
	}
	now := time.Now().UnixMilli()
	if dismissed || now < dismissUntil {
		return
	}
	if !isLockableWindow(hwnd) {
		return
	}
	if isHungAppWindow(hwnd) {
		dbg("show skip hung hwnd=%v", hwnd)
		return
	}
	var r Rect
	if !getWindowRect(hwnd, &r) {
		return
	}
	if r.Right-r.Left < 120 || r.Bottom-r.Top < 80 {
		return
	}
	if phase != phaseHidden && phase != phaseOut && targetHwnd == hwnd {
		return
	}

	targetHwnd = hwnd
	ballLocked = isTopmost(hwnd)

	gap := int32(math.Round(8 * dpiScale))
	x := r.Right + gap
	vx := getSystemMetrics(SM_XVIRTUALSCREEN)
	vy := getSystemMetrics(SM_YVIRTUALSCREEN)
	vw := getSystemMetrics(SM_CXVIRTUALSCREEN)
	vh := getSystemMetrics(SM_CYVIRTUALSCREEN)
	if vw <= 0 || vh <= 0 {
		vx, vy, vw, vh = 0, 0, getSystemMetrics(SM_CXSCREEN), getSystemMetrics(SM_CYSCREEN)
	}
	if x+ballW > vx+vw-4 {
		x = r.Right - ballW - gap
	}
	ballX = int32(clamp(float64(x), float64(vx+4), float64(vx+vw-ballW-4)))
	ballY = int32(clamp(float64((r.Top+r.Bottom)/2-ballH/2), float64(vy+4), float64(vy+vh-ballH-4)))

	dbg("show target=%v locked=%v x=%d y=%d", hwnd, ballLocked, ballX, ballY)
	renderPixels(ballLocked)
	// Move the already-visible layered window back on-screen with a fully
	// transparent first frame; no ShowWindow call, so no black surface flash.
	paintBall(0, ballX+slidePx)
	phase = phaseIn
	phaseStart = now
	setTimer(ballHwnd, animTimerID, 30)
}

func hideBall() {
	dbg("hideBall phase=%v", phase)
	if phase == phaseHidden || phase == phaseOut {
		return
	}
	phase = phaseOut
	phaseStart = time.Now().UnixMilli()
	setTimer(ballHwnd, animTimerID, 30)
}

// dismissBall temporarily hides the capsule until the cursor leaves the hot zone.
func dismissBall() {
	dbg("dismissBall")
	dismissed = true
	dismissUntil = time.Now().UnixMilli() + dismissMs
	hideBall()
}

// onHoverLeave re-arms the capsule so the next approach shows it again.
func onHoverLeave() {
	if dismissed {
		dbg("onHoverLeave re-arm")
		dismissed = false
	}
	hideBall()
}

func tickAnim() {
	now := time.Now().UnixMilli()
	switch phase {
	case phaseIn:
		p := clamp(float64(now-phaseStart)/float64(animInMs), 0, 1)
		e := easeOutCubic(p)
		paintBall(e, ballX+int32((1-e)*float64(slidePx)))
		if p >= 1 {
			phase = phaseVisible
			killTimer(ballHwnd, animTimerID)
		}
	case phaseOut:
		p := clamp(float64(now-phaseStart)/float64(animOutMs), 0, 1)
		e := easeInCubic(p)
		paintBall(1-e, ballX+int32(e*float64(slidePx)))
		if p >= 1 {
			parkBall()
			phase = phaseHidden
			killTimer(ballHwnd, animTimerID)
		}
	}
}

type topmostRequest struct {
	hwnd syscall.Handle
	on   bool
}

var (
	topmostCh   = make(chan topmostRequest, 1)
	topmostOnce sync.Once
)

// queueTopmost applies the z-order change on a dedicated worker so a target
// window that stops pumping messages (cross-thread SetWindowPos blocks until
// it processes the request) can never freeze the capsule or the message loop.
// Only the latest pending request is kept.
func queueTopmost(hwnd syscall.Handle, on bool) {
	topmostOnce.Do(func() {
		go func() {
			for req := range topmostCh {
				insert := HWND_NOTOPMOST
				if req.on {
					insert = HWND_TOPMOST
					// Windows silently ignores HWND_TOPMOST from a background
					// process when the target is not foreground. The user just
					// clicked the capsule for this window, so activating it is
					// expected and makes the pin actually stick.
					if !isTopmost(req.hwnd) {
						setForegroundWindow(req.hwnd)
						if !isTopmost(req.hwnd) {
							fg := getForegroundWindow()
							if fg != 0 && fg != req.hwnd {
								fgTid := getWindowThreadProcessId(fg)
								myTid := getCurrentThreadId()
								if fgTid != 0 && myTid != fgTid && attachThreadInput(myTid, fgTid, true) {
									setForegroundWindow(req.hwnd)
									attachThreadInput(myTid, fgTid, false)
								}
							}
						}
					}
				}
				ok := setWindowPos(req.hwnd, insert, 0, 0, SWP_NOMOVE|SWP_NOSIZE|SWP_NOACTIVATE)
				dbg("topmost worker hwnd=%v on=%v ok=%v err=%d topmost=%v",
					req.hwnd, req.on, ok, getLastError(), isTopmost(req.hwnd))
				// Promoting the target to TOPMOST can place it above the capsule;
				// raise the capsule back on the UI thread once the z-order settles.
				postMessage(ballHwnd, WM_APP_RETOPMOST, 0, 0)
			}
		}()
	})
	req := topmostRequest{hwnd: hwnd, on: on}
	select {
	case topmostCh <- req:
	default:
		select {
		case <-topmostCh:
		default:
		}
		select {
		case topmostCh <- req:
		default:
		}
	}
}

func toggleLock() {
	if !isWindow(targetHwnd) || isHungAppWindow(targetHwnd) {
		hideBall()
		return
	}
	// Read the live topmost state: external tools may have changed it since the ball appeared.
	locked := isTopmost(targetHwnd)
	dbg("toggleLock target=%v liveLocked=%v", targetHwnd, locked)
	ballLocked = !locked
	renderPixels(ballLocked)
	paintBall(currentAlpha(time.Now().UnixMilli()), ballX)
	queueTopmost(targetHwnd, ballLocked)
}

func initBall(instance syscall.Handle, wndProc uintptr) bool {
	className, err := syscall.UTF16PtrFromString("ShakeLockBallClass")
	if err != nil {
		return false
	}
	wc := WNDCLASSEXW{
		CbSize:        uint32(unsafe.Sizeof(WNDCLASSEXW{})),
		LpfnWndProc:   wndProc,
		HInstance:     instance,
		HIcon:         loadApplicationIcon(),
		HCursor:       loadArrowCursor(),
		HIconSm:       loadApplicationIcon(),
		LpszClassName: className,
	}
	if registerClassEx(&wc) == 0 {
		return false
	}

	screenDC := getDC(0)
	ballMemDC = createCompatibleDC(screenDC)
	releaseDC(0, screenDC)
	if ballMemDC == 0 {
		return false
	}

	bmi := BITMAPINFO{}
	bmi.BmiHeader.BiSize = uint32(unsafe.Sizeof(BITMAPINFOHEADER{}))
	bmi.BmiHeader.BiWidth = ballW
	bmi.BmiHeader.BiHeight = -ballH
	bmi.BmiHeader.BiPlanes = 1
	bmi.BmiHeader.BiBitCount = 32
	bmi.BmiHeader.BiCompression = BI_RGB

	ballBitmap, ballBits = createDIBSection(ballMemDC, &bmi, DIB_RGB_COLORS)
	if ballBitmap == 0 || ballBits == nil {
		return false
	}
	ballOldObj = selectObject(ballMemDC, ballBitmap)

	empty, _ := syscall.UTF16PtrFromString("")
	ballHwnd = createWindowEx(
		WS_EX_LAYERED|WS_EX_TOPMOST|WS_EX_TOOLWINDOW|WS_EX_NOACTIVATE,
		className, empty, WS_POPUP,
		0, 0, ballW, ballH,
		0, 0, instance, 0,
	)
	if ballHwnd == 0 {
		return false
	}
	renderPixels(false)
	// Show once at an off-screen, fully transparent position and keep the
	// window visible for its whole lifetime; alpha and position are the only
	// things that ever change. This eliminates ShowWindow-driven black flashes.
	parkBall()
	showWindow(ballHwnd, SW_SHOWNA)
	return true
}

func cleanupBall() {
	cleanupOnce.Do(func() {
		killTimer(ballHwnd, animTimerID)
		if ballHwnd != 0 {
			showWindow(ballHwnd, SW_HIDE)
		}
		if ballMemDC != 0 && ballOldObj != 0 {
			selectObject(ballMemDC, ballOldObj)
		}
		if ballBitmap != 0 {
			deleteObject(ballBitmap)
		}
		if ballMemDC != 0 {
			deleteDC(ballMemDC)
		}
		destroyIcon(appIcon)
		appIcon = 0
	})
}
