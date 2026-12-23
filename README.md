# ShakeLock

**Your fullscreen video should not lose to an AI agent's popup.**

[![Windows 10/11](https://img.shields.io/badge/Windows-10%2F11-0078D4?logo=windows&logoColor=white)](https://www.microsoft.com/windows)
[![Go 1.25+](https://img.shields.io/badge/Go-1.25%2B-00ADD8?logo=go&logoColor=white)](https://go.dev)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Release](https://img.shields.io/badge/Release-v1.0.0-brightgreen)](../../releases/latest)
[![Zero dependencies](https://img.shields.io/badge/dependencies-0-blueviolet)](#from-source)

[![ShakeLock fullscreen demo: an AI task window steals focus, the right-edge lock capsule fades in, one click pins the video back on top](docs/demo.gif)](docs/demo.mp4)

[▶ Watch HD video](docs/demo.mp4) · [⬇ Download portable exe](../../releases/latest) · [★ Star CYQ111999/shakelock](https://github.com/CYQ111999/shakelock)

---

## The problem

You are watching a fullscreen video, reading a doc, or reviewing code. Then your AI agent, automation script, build watcher, or chat app opens a window — and it takes the foreground. Your screen is interrupted, again, and you have to click back and forth to restore what you were looking at.

Most fixes make you do extra work: memorize a hotkey, dig through a tray menu, or keep a separate tool running just to manage window order. None of that fits a moment when you are already deep in focus.

## The one-gesture fix

**Move your cursor near the right edge of the window. Click the lock. That window stays on top.**

![Fullscreen video pinned above an AI automation window, with the amber closed lock on its right edge](docs/hero.png)

| Step | What happens |
|---|---|
| 1. An automation window pops up | It covers your fullscreen video — the interruption you want to stop |
| 2. Move near the window's right edge | A frosted 36×72 lock capsule fades in (220 ms fade + 8 px slide) at the edge, not across your content |
| 3. Left-click the lock | The window gets `HWND_TOPMOST`; the shackle closes and turns amber. Background windows can no longer cover it |
| 4. Right-click the lock | **Temporarily dismiss** it so it never blocks a click — move out and back in to summon it again |
| 5. Leave the hot zone | The capsule fades out (200 ms) |
| 6. Exit | Right-click the tray icon → **Exit ShakeLock** |

![Before pinning: the AI automation window covers the fullscreen video and the lock is open](docs/unlocked.png)

### Why this feels different

- **No hotkey to memorize, no tray ritual.** The control appears at the exact edge your cursor is already approaching, only when you need it.
- **Works on fullscreen, maximized, and multi-monitor windows.** When a window reaches the physical screen edge, the capsule automatically flips inside the edge so it stays reachable.
- **Never gets in your way.** Only real content windows get a capsule — transient flyouts, tool windows, screenshot overlays, and the desktop are ignored. Right-click hides it for the moment; it re-arms when you leave the hot zone. Only the tray menu can exit the program.
- **One tiny file you can audit.** ~2.5 MB portable exe, Go standard library + Win32 API, no installer, no background service, no network calls, MIT licensed.

![Side-by-side close-up of the unlocked white open lock and the locked amber closed lock](docs/lock-closeup.png)

## Install

1. Download [`ShakeLock-v1.0.0-win-x64.zip`](../../releases/latest) (1.55 MB) and extract `ShakeLock.exe`.
2. Double-click it. A custom lock icon appears in the system tray.
3. Watch a fullscreen video — or let your AI agent open a window.
4. Move your cursor to the **right edge (120 px inside / 90 px outside, DPI-scaled)** of the window you want to protect.
5. Left-click to pin/unpin. Right-click the capsule to hide it temporarily. Right-click the tray icon to exit.

No administrator privileges. The GUI-subsystem exe has no console window and keeps running after you close the terminal; it writes nothing outside its own folder except an optional `HKCU\...\Run` entry when auto-start is enabled.

### Run at logon / stay resident (optional)

Keep `ShakeLock.exe` and the `autostart\` folder together, then run:

```powershell
powershell -ExecutionPolicy Bypass -File .\autostart\install.ps1
```

This enables true background residency with no admin rights:

| Mechanism | Trigger | Purpose |
|---|---|---|
| `HKCU\...\Run` (`ShakeLock`) | At logon | Explorer starts the GUI-subsystem exe with no console, no terminal dependency |
| `ShakeLockWatchdog` task | Every 5 minutes | Restarts the process if it crashes or is killed |

A named mutex keeps a single instance per session. Exiting from the tray menu writes `ShakeLock.user-exit` beside the exe so the watchdog **will not** resurrect a deliberately closed instance. A fresh launch (manual or at next logon) clears that flag and resumes resident mode.

To remove auto-start: `powershell -ExecutionPolicy Bypass -File .\autostart\uninstall.ps1`.

## Design details

- **Layered window rendering**: `WS_EX_LAYERED` + `UpdateLayeredWindow` with a 32-bpp premultiplied BGRA DIB; capsule and lock icon drawn with 2×2 supersampled distance-field anti-aliasing.
- **Correct Win32 contracts**: `pblend` passed as `BLENDFUNCTION*` (not by value); `runtime.LockOSThread()` keeps the message loop on the OS thread that created the window; `MSG` padded to 48 bytes on x64 with compile-time size assertions.
- **Live state**: on click, ShakeLock reads the target's real `WS_EX_TOPMOST` bit so external tools can't desync the icon.
- **DPI & multi-monitor**: `SetProcessDPIAware()` + `GetDpiForSystem()` scale the hot zone and capsule by `dpi/96`; placement is clamped to the virtual desktop, and the capsule flips inside a fullscreen window's right edge.
- **Window filtering**: `filter.go` excludes the desktop shell, tool/non-activating/click-through overlays, screenshot UIs (`ScreenClippingHost`, Snipping Tool, Snipaste), untitled popups, tiny windows, and hung (Not Responding) windows, so the capsule only appears on windows that are actually worth pinning.
- **Never blocks on a hung window**: z-order changes run on a dedicated worker, and hung windows are skipped, so clicking a frozen app can't stall the capsule or the message loop.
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
# Windows x64 (-H windowsgui makes it a GUI-subsystem exe with no console;
# icon.syso embeds 16/32/48/256 px icons automatically)
go build -ldflags="-H windowsgui" -o ShakeLock.exe .

# Cross-compile from any OS
GOOS=windows GOARCH=amd64 go build -ldflags="-H windowsgui" -o ShakeLock.exe .
```

Requires Go 1.25+, Windows x64. No third-party packages, no cgo. Regenerate the icon with `python make_icon.py`; regenerate the fullscreen demo with `python make_hero_demo.py`.

## FAQ

**Can I pin only the video area inside a browser tab?**
No. Windows can only make an entire window topmost. Use your browser's Picture-in-Picture to float the video in its own window, then pin that window.

**Why doesn't the button disappear while my cursor is on it?**
It stays visible while you're inside the hot zone so you can click it. Move away and it fades out.

**I right-clicked the capsule and now it won't come back.**
By design: move the cursor out of the right-edge hot zone, then approach again to re-arm it. This prevents the button from popping straight back over the window you were trying to click.

**Does it work with high DPI or multiple monitors?**
Yes. Hot zone and capsule scale with system DPI, positioning is clamped to the virtual desktop, and fullscreen windows get an inside-edge capsule.

**Does it show up on the desktop, screenshot overlays, or popups?**
No. The desktop shell, screenshot interfaces (Win+Shift+S, Snipping Tool, Snipaste), tool windows, click-through overlays, and untitled flyouts are all excluded — the capsule only appears on real content windows you might want to pin.

**Does it phone home or collect data?**
No. It uses only Win32 APIs locally; there is no network code in the project.

## Contributing

Issues and PRs are welcome — especially bug reports with Windows version, DPI scaling, and monitor layout. Ideas on the roadmap: configurable hot zone, optional transparency, and localization.

## License

[MIT](LICENSE) — use, modify, and redistribute freely with the copyright notice.

---

If ShakeLock saved you one uninterrupted video, **[give it a ★ Star](https://github.com/CYQ111999/shakelock)** — it helps other people find it.
