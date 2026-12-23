# ShakeLock 宣传物料与发布配置

## 已发布状态（2026-12-23）

- **GitHub 仓库**：https://github.com/CYQ111999/shakelock （public，15 个 topics，MIT）
- **Release v1.0.0**：https://github.com/CYQ111999/shakelock/releases/tag/v1.0.0
  - 资产：`ShakeLock-v1.0.0-win-x64.zip`、`demo.gif`、`demo.png`、`ShakeLock.ico`
- **CSDN 长文**：成稿已备 `D:\workbuddy工作文档\CSDN每日文章\Go Win32置顶锁球：4个卡死与白屏坑的排查实录.md`（无站外链接、5 标签、摘要与专栏《项目实战》已定）。2026-12-23 当日发文额度已用尽，顺延次日 20:00 发布。
- **V2EX / 掘金 / Reddit / X**：下方短文案可直接复制发布，需对应平台登录态。

## GitHub 仓库配置

- **Name**: `shakelock`
- **Description**: `Move your mouse near a window's right edge to pin it on top. A tiny, zero-dependency Windows utility in Go.`
- **Topics** (GitHub 上限 15): `windows`, `go`, `golang`, `win32`, `always-on-top`, `window-manager`, `productivity`, `utility`, `portable`, `no-install`, `open-source`, `mit-license`, `desktop-tool`, `screen-sharing`, `video`

## Release v1.0.0 说明

```markdown
## ShakeLock v1.0.0

首个正式版：靠近窗口右边缘唤出锁球，一键置顶。

- 鼠标靠近右边缘内侧 120 px（按 DPI 缩放）淡入 36×72 半透明胶囊
- 左键锁/解锁，右键暂时隐藏（移出热区后重新武装），托盘右键菜单退出
- 淡入淡出 + 滑入动画，标准箭头光标
- 系统 DPI 感知，多显示器虚拟桌面坐标正确
- 单文件 exe ≈ 2.5 MB，免安装、不写注册表、零第三方依赖
- 自定义 16/32/48/256 px 锁图标嵌入 exe 与系统托盘

下载 `ShakeLock-v1.0.0-win-x64.zip` 解压双击即可。
源码构建：`go build -o ShakeLock.exe .`（Go 1.25+，Windows x64）
```

## CSDN 博文（账号：利威尔xu）

**标题备选**
1. 用 Go + Win32 写了个「鼠标靠近即锁窗」小工具：2.5MB 单文件，零依赖
2. 看视频总被弹窗盖住？我给自己写了个手机式锁屏按钮（Go 纯标准库）

**正文**

> 看视频、开直播、写文档时，AI 助手或消息窗口突然弹出来盖住画面，是件很烦的事。DeskPins 要记 `Ctrl+F11`，WindowTop 免费版功能受限且闭源。于是用 Go 纯标准库 + Win32 API 写了 ShakeLock：**把鼠标移到窗口右边缘，一个半透明小锁球淡入，点一下就把窗口置顶**。

### 效果

![演示](docs/demo.gif)

### 交互设计

- 靠近窗口右边缘内侧 120 px 唤出，远离淡出；220 ms 淡入 + 8 px 滑入，200 ms 淡出
- 左键切换置顶：闭合橙金锁 = 已锁，打开白线锁 = 未锁
- 右键锁球 = **暂时隐藏**（不退出），避免挡住下层点击；移出热区后重新武装，下次靠近照常出现
- 托盘图标右键菜单才真正退出

### 几个踩过的 Win32 坑

1. **`UpdateLayeredWindow` 的 `pblend` 是指针**，不是按值打包的 4 字节。按值传会让 API 恒返回 `false`，窗口 `visible=1` 却一个像素都不画。
2. **`time.NewTicker(30)` 里的 30 是无类型常量，单位是纳秒**不是毫秒。错误写法每 ~5 ms 触发一次，消息投递会反复塞爆主线程队列，表现为「程序在运行但点了没反应」。应写 `time.Duration(30) * time.Millisecond`。
3. **Go goroutine 会跨 OS 线程迁移，而 Win32 窗口消息队列绑定创建它的线程**。偶发卡死的根因就是 `main` 被调度到别的线程，`GetMessageW` 永远取不到该窗口消息。开头加 `runtime.LockOSThread()` 根治。
4. **DPI 感知**：未声明 DPI aware 时，200% 缩放下坐标被系统虚拟化，多屏会错位。声明后在 96 DPI 基准尺寸上乘 `dpi/96` 渲染，视觉大小不变、坐标精确。

### 构建

```bash
go build -o ShakeLock.exe .
```

图标用纯 Python 标准库脚本 `make_icon.py` 生成 16/32/48/256 px 多尺寸 ICO，并输出 Win64 COFF `.rsrc` 对象 `icon.syso`，Go 链接时自动嵌入 exe。

MIT 开源，仓库名 `CYQ111999/shakelock`（CSDN 禁止站外链接，正文/评论不放 URL）。如果觉得顺手欢迎搜一下点个 Star。

## 短文案（V2EX / 掘金 / X / Reddit）

**中文（V2EX / 掘金）**
> 做了个 Windows 小工具 ShakeLock：鼠标靠近窗口右边缘，右侧中间淡出一个半透明锁球，点一下置顶窗口，右键暂时隐藏，托盘右键退出。Go 纯标准库 + Win32，单文件 2.5 MB 免安装，DPI/多屏适配，MIT 开源。看视频防弹窗挺好用，欢迎提 issue / Star。

**English (Reddit r/windows / X)**
> Built ShakeLock: move your cursor near any window's right edge and a small frosted lock button fades in — click to pin the window always-on-top, right-click to temporarily dismiss it. 2.5 MB single portable exe, Go stdlib + Win32 only, no dependencies, DPI/multi-monitor aware, MIT. Feedback welcome!

## 发布节奏建议

| 渠道 | 动作 | 目的 |
|---|---|---|
| GitHub Release | v1.0.0 + zip 资产 + GIF | 首屏说服力、可下载证据 |
| CSDN（利威尔xu） | 技术复盘长文，突出 4 个 Win32 坑 | 社区信任 + Go 技术受众 |
| V2EX / 掘金 | 短帖 + GIF | 真实用户反馈与 issue |
| Reddit r/windows / X | 英文短帖 + GIF | 海外 star 增长 |
