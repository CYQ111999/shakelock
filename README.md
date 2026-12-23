# ShakeLock

**把鼠标移到窗口右边缘，锁住它。仅此而已。**

[![Windows](https://img.shields.io/badge/Windows-10%2F11-0078D4?logo=windows&logoColor=white)](https://www.microsoft.com/windows)
[![Go](https://img.shields.io/badge/Go-1.25%2B-00ADD8?logo=go&logoColor=white)](https://go.dev)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Release](https://img.shields.io/badge/Release-v1.0.0-brightgreen)](../../releases)

![ShakeLock 实时演示：鼠标靠近右边缘唤出锁球，点击锁定/解锁](docs/demo.gif)

看视频、直播、文档时，总被弹出的窗口盖住？DeskPins 要记快捷键、WindowTop 收费且臃肿。
ShakeLock 把交互收成一次自然动作：**鼠标靠近窗口右边缘 → 透明锁球淡入 → 点一下置顶**。右键随时暂时隐藏，不挡点击，下次靠近照常出现。

---

## 特性

| | |
|---|---|
| **零学习成本** | 不记快捷键，鼠标靠近即唤出，远离即淡出 |
| **手机式锁按钮** | 白线细锁图标，闭合 = 已置顶（橙金描边），打开 = 未置顶；参考手机视频锁交互 |
| **不碍事** | 右键悬浮球 = 暂时隐藏，直到鼠标离开热区后重新武装；托盘右键菜单才退出 |
| **丝滑动画** | 220 ms 淡入 + 8 px 滑入，200 ms 淡出，cubic 缓动 |
| **单文件便携** | 约 2.5 MB，免安装、不写注册表、不写 C 盘、无后台服务 |
| **零第三方依赖** | Go 纯标准库 + Win32 API，无 cgo，可完整审计 |
| **DPI / 多屏正确** | 系统 DPI 感知，按缩放比渲染胶囊与热区，覆盖虚拟桌面多显示器 |

## 快速开始

1. 下载 [ShakeLock-v1.0.0-win-x64.zip](../../releases/latest) 或直接取 `ShakeLock.exe`
2. 双击运行（托盘出现自定义锁图标）
3. 把鼠标移到**任意窗口右边缘内侧 120 px** → 锁球出现
4. 左键锁 / 解锁；右键暂时隐藏；托盘图标右键 → 「退出 ShakeLock」

无需管理员权限，无需安装，关闭即走。

## 交互一览

| 操作 | 效果 |
|---|---|
| 鼠标靠近窗口右边缘（内侧 120 px / 外侧 90 px） | 锁球淡入，显示在窗口右侧垂直居中 |
| 鼠标离开热区 | 锁球淡出 |
| 左键点击锁球 | 切换当前窗口置顶（锁定/解锁） |
| 右键点击锁球 | **暂时隐藏**，不退出；移开再靠近即可重新唤出 |
| 托盘图标右键 →「退出 ShakeLock」 | 完全退出并清理托盘图标 |

## 从源码构建

```bash
# Windows x64（icon.syso 会自动把多尺寸图标嵌入 exe）
go build -o ShakeLock.exe .
```

要求 Go 1.25+，仅支持 Windows x64。跨平台交叉编译：

```bash
GOOS=windows GOARCH=amd64 go build -o ShakeLock.exe .
```

图标由 `make_icon.py`（纯 Python 标准库）生成 16 / 32 / 48 / 256 px 多尺寸 `ShakeLock.ico` 与 `icon.syso`；如需修改图标，运行 `python make_icon.py` 后重新构建。

## 可调参数

| 文件 | 参数 | 默认 | 说明 |
|---|---|---|---|
| `main.go` | `hotZoneInner` / `hotZoneOuter` | 120 / 90 px | 右边缘热区宽度（按 DPI 等比缩放） |
| `main.go` | `pollIntervalMs` | 30 ms | 鼠标位置轮询间隔 |
| `ball.go` | `baseBallW` / `baseBallH` | 36 / 72 px | 96 DPI 下的胶囊逻辑尺寸 |
| `ball.go` | `animInMs` / `animOutMs` | 220 / 200 ms | 淡入 / 淡出时长 |
| `ball.go` | `dismissMs` | 400 ms | 右键暂隐后的最小冷却 |

## 实现要点

- **分层透明窗口**：`WS_EX_LAYERED` + `UpdateLayeredWindow`，32 bpp 预乘 BGRA DIB，SDF 2×2 子像素抗锯齿绘制胶囊与锁图标
- **正确的 Win32 调用**：`UpdateLayeredWindow` 的 `pblend` 传 `BLENDFUNCTION*`；`runtime.LockOSThread()` 将主线程锁在创建窗口的 OS 线程上，避免 Go 调度迁移导致消息队列失联
- **实时状态**：点击时读取目标窗口真实 `WS_EX_TOPMOST`，外部工具改变置顶状态也不会错乱
- **可审计**：`debug.go` 默认关闭，仅设置 `SHAKELOCK_DEBUG=1` 时在运行目录写 `_debug.log`

## 常见问题

**Q：能只锁住网页里的视频区域吗？**
不能。Windows 只能置顶整个窗口，无法单独置顶网页元素。可配合浏览器画中画把视频浮成独立小窗再锁。

**Q：为什么悬停在球上不消失？**
鼠标在热区内时会保持可见，方便点击；移出热区自动淡出。

**Q：右键点球后怎么让它再出来？**
先把鼠标移出窗口右边缘热区，再靠近即可（这是刻意设计，避免右键后立刻弹回妨碍点击下层窗口）。

**Q：支持多显示器 / 高 DPI 吗？**
支持。热区与胶囊按系统 DPI 等比缩放，定位钳制在虚拟桌面范围内。

## License

[MIT](LICENSE) — 自由使用、修改、分发，保留版权声明即可。

---

如果它帮你少抢了一次焦点，给个 ★ 吧。
