# ShakeLock

**Move your mouse near a window's right edge. Click the lock. That window stays on top.**

[![Windows 10/11](https://img.shields.io/badge/Windows-10%2F11-0078D4?logo=windows&logoColor=white)](https://www.microsoft.com/windows)
[![Go 1.25+](https://img.shields.io/badge/Go-1.25%2B-00ADD8?logo=go&logoColor=white)](https://go.dev)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Release](https://img.shields.io/badge/Release-v1.0.0-brightgreen)](../../releases/latest)
[![Zero dependencies](https://img.shields.io/badge/dependencies-0-blueviolet)](#from-source)

![ShakeLock live demo: hover the right edge, a frosted lock button fades in, click to pin the window](docs/demo.gif)

[Watch HD video (MP4)](docs/demo.mp4) · [Download portable exe](../../releases/latest)

---

Watching a video while an AI agent, chat app, or notification keeps stealing the foreground? Most pinning tools ask you to memorize a hotkey or drag a pin from the tray. **ShakeLock removes that step**: the control appears where your cursor already is, only when you need it, and disappears when you don't.

No installer. No account. No background service. One 2.5 MB Windows executable built from the Go standard library and Win32 API alone.

## See it in action

![A pinned video player stays above a new notification, with the amber lock button on its right edge](docs/hero.png)

| Step | What happens |
|---|---|
| 1. Hover near a window's right edge | A 36×72 frosted capsule fades in (220 ms fade + 8 px slide) |
| 2. Left-click the lock | The target window gets `HWND_TOPMOST`; the icon closes and turns amber |
| 3. Right-click the lock | **Temporarily dismiss** it so it never blocks a click — move out and back in to summon it again |
| 4. Leave the hot zone | The capsule fades out (200 ms) |
| 5. Exit | Right-click the tray icon → **Exit ShakeLock** |

![Unlocked state: white open-shackle lock before pinning](docs/unlocked.png)

## Why ShakeLock

| | **ShakeLock** | DeskPins | WindowTop | PowerToys (Always on Top) |
|---|---|---|---|---|
| Trigger | Hover right edge → click lock | Tray pin → click window | Hotkey / toolbar | `Win+Ctrl+T` |
| Visual feedback | Lock icon on the window edge | Pin overlay | Toolbar / overlay | Toast |
| Portable single exe | ✅ ~2.5 MB | ✅ ~1 MB | Installer | Full suite installer |
| Runtime dependencies | None (Go stdlib + Win32) | VC++ runtime / .NET | .NET | .NET + installer |
| Source license | MIT, fully auditable | Original unmaintained | NOASSERTION | MIT |
| DPI & multi-monitor | ✅ DPI-aware, virtual-desktop clamped | Partial | ✅ | ✅ |

DeskPins is a classic, but its original codebase has been unmaintained for years. WindowTop and PowerToys are capable suites — if you already use them, great. ShakeLock is for people who want **one gesture, zero configuration, and a tiny binary they can read from top to bottom**.

### Lock states at a glance

![Side-by-side close-up of the unlocked white open lock and the locked amber closed lock](docs/lock-closeup.png)

## Install

1. Download [`ShakeLock-v1.0.0-win-x64.zip`](../../releases/latest) (1.55 MB) and extract `ShakeLock.exe`.
2. Double-click it. A custom lock icon appears in the system tray.
3. Move your cursor to the **right edge (120 px inside / 90 px outside)** of any window.
4. Left-click to pin/unpin. Right-click the capsule to hide it temporarily. Right-click the tray icon to exit.

Runs without administrator privileges, writes nothing to the registry or `C:\`, and leaves no background service.

## Design details

- **Layered window rendering**: `WS_EX_LAYERED` + `UpdateLayeredWindow` with a 32-bpp premultiplied BGRA DIB; capsule and lock icon drawn with 2×2 supersigned-distance anti-aliasing.
- **Correct Win32 contracts**: `pblend` passed as `BLENDFUNCTION*` (not by value); `runtime.LockOSThread()` keeps the message loop on the OS thread that created the window; `MSG` padded to 48 bytes on x64 with compile-time size assertions.
- **Live state**: on click, ShakeLock reads the target's real `WS_EX_TOPMOST` bit so external tools can't desync the icon.
- **DPI & multi-monitor**: `SetProcessDPIAware()` + `GetDpiForSystem()` scale the hot zone and capsule by `dpi/96`; placement is clamped to the virtual desktop.
- **Auditable by default**: `debug.go` is off unless `SHAKELOCK_DEBUG=1` is set; optional `_debug.log` is written beside the exe.

## Tunable parameters

| File | Parameter | Default | Meaning |
|---|---|---|---|
| `main.go` | `hotZoneInner` / `hotZoneOuter` | 120 / 90 px | Right-edge hot zone (scaled by DPI) |
| `main.go` | `pollIntervalMs` | 30 ms | Cursor poll interval |
| `ball.go` | `baseBallW` / `baseBallH` | 36 / 72 px | Capsule size at 96 DPI |
| `ball.go` | `animInMs` / `animOutMs` | 220 / 200 ms | Fade-in / fade-out duration |
| `ball.go` | `dismissMs` | 400 ms | Cooldown after right-click dismiss |

## From source

```bash
# Windows x64 (icon.syso embeds 16/32/48/256 px icons automatically)
go build -o ShakeLock.exe .

# Cross-compile from any OS
GOOS=windows GOARCH=amd64 go build -o ShakeLock.exe .
```

Requires Go 1.25+, Windows x64. No third-party packages, no cgo. Regenerate the icon with `python make_icon.py`; regenerate the demo with `python make_hero_demo.py`.

## FAQ

**Can I pin only the video area inside a browser tab?**
No. Windows can only make an entire window topmost. Use your browser's Picture-in-Picture to float the video in its own window, then pin that window.

**Why doesn't the button disappear while my cursor is on it?**
It stays visible while you're inside the hot zone so you can click it. Move away and it fades out.

**I right-clicked the capsule and now it won't come back.**
By design: move the cursor out of the right-edge hot zone, then approach again to re-arm it. This prevents the button from popping straight back over the window you were trying to click.

**Does it work with high DPI or multiple monitors?**
Yes. Hot zone and capsule scale with system DPI, and positioning is clamped to the virtual desktop across monitors.

**Does it phone home or collect data?**
No. It uses only Win32 APIs locally; there is no network code in the project.

## Contributing

Issues and PRs are welcome — especially bug reports with Windows version, DPI scaling, and monitor layout. Ideas on the roadmap: configurable hot zone, optional transparency, and localization.

## License

[MIT](LICENSE) — use, modify, and redistribute freely with the copyright notice.

---

If ShakeLock saved you one stolen focus, give it a ★.
