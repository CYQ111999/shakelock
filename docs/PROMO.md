# ShakeLock — Global Launch & Promotion Kit

## Live assets

- **Repository**: https://github.com/CYQ111999/shakelock (public, MIT, 15 topics)
- **Release v1.0.0**: https://github.com/CYQ111999/shakelock/releases/tag/v1.0.0
  - `ShakeLock-v1.0.0-win-x64.zip` (1.55 MB)
  - `demo.gif` (109 KB), `demo.mp4` (54 KB), `hero.png`, `lock-closeup.png`, `ShakeLock.ico`
  - Source demo assets: `docs/hero.png`, `docs/unlocked.png`, `docs/lock-closeup.png`, `docs/demo.gif`, `docs/demo.mp4`
- **Live demo (README hero)**: rendered from a real ShakeLock.exe session; video window, notification, and lock button are genuine Win32 windows.

## Positioning

> A 2.5 MB, zero-dependency Windows utility: hover near any window's right edge and a frosted lock button fades in — click once to pin it always-on-top.

Audience: global Windows users (video watchers, streamers, developers, multitaskers) and open-source enthusiasts who value tiny, auditable, single-file tools.

Differentiators vs. popular alternatives (stars checked 2026-12-23):

| Project | Stars | Gap ShakeLock fills |
|---|---|---|
| `microsoft/PowerToys` | 142.8k | Full suite installer; Always-on-Top needs `Win+Ctrl+T` |
| `LorenzCK/OnTopReplica` | 3.4k | Different job (clones a window), no visual edge control, legacy .NET |
| `WindowTop/WindowTop-App` | 1.6k | Feature-rich suite, larger install, NOASSERTION license |
| `thewhitegrizzli/DeskPins` | 441 | Tray pin → click window; original codebase unmaintained |

**Promotion pattern borrowed from high-star repos**: WindowTop's visual-first README (GIF/PNG grid near the top, download CTA immediately below hero) and PowerToys' feature-led structure. OnTopReplica and DeskPins show the opposite: plain text READMEs with no visual proof.

## Ready-to-post copy

### Show HN (Hacker News)

**Title**: `Show HN: ShakeLock – hover a window's right edge to pin it on top (2.5 MB, Go stdlib)`

**Body**:
```
I got tired of AI agents and chat windows stealing focus while I was watching a video,
so I wrote ShakeLock.

Move your cursor near any window's right edge and a small frosted lock capsule fades
in. Left-click to pin the window always-on-top (the shackle closes and turns amber);
right-click to temporarily dismiss it so it never blocks a click. Move out and back
in to summon it again. Tray right-click is the only way to exit.

- 2.5 MB single portable exe, no installer, no registry, no admin rights
- Go standard library + Win32 API only, no third-party deps, no cgo
- DPI-aware, multi-monitor virtual-desktop coordinates, custom multi-size .ico
- MIT

Demo: https://github.com/CYQ111999/shakelock/blob/main/docs/demo.gif
Repo:  https://github.com/CYQ111999/shakelock

Happy to hear what breaks on unusual DPI / multi-monitor setups.
```

### Reddit (r/windows, r/productivity, r/opensource)

**Title**: `I built a 2.5 MB Windows tool that puts a lock button on the right edge of any window when your mouse gets close`

**Body**:
```
DeskPins worked, but grabbing a pin from the tray and clicking a window felt clunky,
and I didn't want a hotkey to memorize.

ShakeLock:
- Hover near a window's right edge -> a translucent lock button fades in
- Left-click -> pin/unpin always-on-top (closed amber lock = pinned)
- Right-click -> temporarily hide it (re-arms when you leave and come back)
- Tray right-click -> exit

Portable single exe (~2.5 MB), Go stdlib + Win32 only, no dependencies, MIT.
Works with DPI scaling and multiple monitors.

[GIF demo](https://github.com/CYQ111999/shakelock/blob/main/docs/demo.gif) |
[Download](https://github.com/CYQ111999/shakelock/releases/latest) |
[Source](https://github.com/CYQ111999/shakelock)

Bug reports and feature ideas welcome.
```

### X / Twitter

```
Built ShakeLock: hover near any window's right edge and a frosted lock button fades in.
Click to pin it always-on-top, right-click to temporarily dismiss.
2.5 MB single portable exe · Go stdlib + Win32 · zero dependencies · MIT
https://github.com/CYQ111999/shakelock

Demo GIF ↓
```

### Product Hunt

- **Tagline**: `Pin any Windows window on top with a single hover`
- **Description**: `ShakeLock is a tiny, zero-dependency Windows utility that replaces hotkeys and tray pins with a natural gesture: move your mouse near a window's right edge, and a frosted lock button fades in. Click once to keep that window above everything else.`
- **First comment**: author story + comparison with DeskPins / PowerToys + direct GitHub download link + GIF.

### Chinese channels (optional, secondary)

> 做了个 Windows 小工具 ShakeLock：鼠标靠近窗口右边缘，右侧中间淡出一个半透明锁球，点一下置顶窗口，右键暂时隐藏，托盘右键退出。Go 纯标准库 + Win32，单文件 2.5 MB 免安装，DPI/多屏适配，MIT 开源。看视频防弹窗挺好用，欢迎提 issue / Star。
> https://github.com/CYQ111999/shakelock

**CSDN (account 利威尔xu)**: long-form article drafted at
`D:\workbuddy工作文档\CSDN每日文章\Go Win32置顶锁球：4个卡死与白屏坑的排查实录.md`
(no external URLs per CSDN rules; 2026-12-23 daily quota exhausted, scheduled next day 20:00).

## Suggested launch sequence

| Order | Channel | Goal |
|---|---|---|
| 1 | Show HN | High-signal early adopters, technical feedback, first stars |
| 2 | Reddit r/windows + r/productivity | Real user feedback and issue reports |
| 3 | X + Product Hunt | Broader visibility, screenshot/GIF sharing |
| 4 | CSDN / V2EX / Juejin | Chinese developer audience |
| 5 | GitHub Release v1.0.0 + topics | Permanent download and discovery entry point |
