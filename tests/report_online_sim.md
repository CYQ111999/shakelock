# ShakeLock 线上环境模拟测试报告

- 时间：2026-12-24 10:13:44
- 屏幕：3200x2000 @ 200%（缩放 2.00）
- 锁球尺寸：72x144 px；ShakeLock PID：73580
- 结果：**111 通过 / 0 失败 / 13 信息**


## T00 环境与常驻存活

- ✅ PASS — 运行中的 ShakeLock 进程存在且球窗口已创建；`pid=73580`
- ✅ PASS — 球窗口消息循环可响应 (SendMessageTimeout)
- ✅ PASS — 桌面就绪且无遗留锁球；`park_hit=Progman`
- ✅ PASS — 无用户退出标记
- ✅ PASS — 托盘图标已注册 (Shell_NotifyIconGetRect)；`hr=0x00000000 rect=(2594, 1904, 2658, 2000)`

## T01 桌面/任务栏空白处不误弹

- ℹ️ INFO — park 点命中窗口；`class=Progman title='Program Manager' rect=(0, 0, 3200, 2000)`
- ✅ PASS — 桌面空白处悬停不出现锁球；`class=Progman`
- ✅ PASS — 桌面空白处点击后不出现锁球且进程正常
- ℹ️ INFO — 任务栏矩形；`(0, 1904, 3200, 2000)`
- ✅ PASS — 任务栏上悬停不出现锁球；`point=(320,1952) hit=Shell_TrayWnd`

## T02 普通播放器悬停唤出/离开淡出

- ℹ️ INFO — 播放器窗口矩形；`rect=(160, 220, 1286, 1011) class=SLSimWindowClass title='Sim Player - 4K Video'`
- ✅ PASS — 靠近右边缘内侧(120px 逻辑热区)锁球出现；`appear=15ms`
- ✅ PASS — 锁球位于窗口右侧并垂直居中；`ball=(1302, 543, 1374, 687) expected=(1302,543,1374,687)`
- ✅ PASS — 锁球尺寸符合 200%% DPI 缩放 (72x144)；`size=72x144`
- ✅ PASS — 鼠标移到锁球上时锁球不消失；`cursor=(1338, 615)`
- ✅ PASS — 悬停锁球显示普通箭头光标（不是转圈/等待）；`cursor_handle=0x10003 arrow=0x10003`
- ✅ PASS — 移出热区后锁球淡出并隐藏；`phase should be hidden`
- ✅ PASS — 播放器未被意外置顶

## T03 锁定后正常操作播放器

- ✅ PASS — 基线：未锁定时点击播放按钮生效；`count=1`
- ✅ PASS — 基线：播放器获得焦点；`fg=41746902`
- ✅ PASS — 再次靠近右边缘锁球出现；`16ms`
- ✅ PASS — 左键点击锁球后窗口被置顶；`topmost=15ms`
- ✅ PASS — 锁定后锁球保持可见且仍在球上
- ✅ PASS — 离开热区去操作按钮时锁球正常淡出
- ✅ PASS — 锁球淡出后窗口仍保持置顶
- ✅ PASS — 锁定状态下点击「音量+」按钮生效；`count 0->1`
- ✅ PASS — 点击「音量+」后窗口仍置顶且播放器仍是焦点；`topmost=True fg=player`
- ✅ PASS — 锁定状态下点击「静音」按钮生效；`count 0->1`
- ✅ PASS — 点击「静音」后窗口仍置顶且播放器仍是焦点；`topmost=True fg=player`
- ✅ PASS — 锁定状态下点击「下一个」按钮生效；`count 0->1`
- ✅ PASS — 点击「下一个」后窗口仍置顶且播放器仍是焦点；`topmost=True fg=player`
- ✅ PASS — 锁定状态下点击「上一个」按钮生效；`count 0->1`
- ✅ PASS — 点击「上一个」后窗口仍置顶且播放器仍是焦点；`topmost=True fg=player`
- ✅ PASS — 锁定状态下点击靠右的「画质」按钮生效；`count 0->1`
- ✅ PASS — 点击画质按钮后仍置顶；`topmost=True`
- ✅ PASS — 锁定状态下再次点击播放/暂停生效且按钮文案切换；`count=2 text='Paused ▶' paused=True`
- ✅ PASS — 锁定状态下在输入框打字正常（unicode 输入）；`entry='hi 123'`
- ✅ PASS — 打字后窗口仍置顶且焦点在播放器

## T04 锁定状态下切换到其他窗口与对话框

- ✅ PASS — 点击另一个窗口(笔记)按钮生效；`count=1`
- ✅ PASS — 笔记窗口获得焦点；`fg=37751116`
- ✅ PASS — 被锁定的播放器仍在笔记窗口之上 (WS_EX_TOPMOST 保留)
- ✅ PASS — 笔记窗口自身按钮继续可用
- ✅ PASS — 在笔记里点击不会解除播放器置顶
- ✅ PASS — 锁定状态下播放器弹出对话框正常显示；`visible=True`
- ✅ PASS — 对话框 OK 按钮可点击并关闭；`count=1`
- ✅ PASS — 对话框关闭后播放器仍置顶
- ✅ PASS — 对话框关闭后播放器按钮继续可用；`count=3`
- ✅ PASS — 锁定状态下再次靠近右边缘可唤出锁球
- ✅ PASS — 再次左键点击锁球解除置顶；`unlock=15ms`
- ✅ PASS — 解锁后笔记窗口可回到播放器之上（焦点切换正常）；`fg=37751116 topmost=False`
- ✅ PASS — 解锁后播放器仍可正常点击

## T05 右键暂时隐藏与重新武装

- ✅ PASS — 右键暂隐前锁球已出现
- ✅ PASS — 右键点击锁球后暂时隐藏(非退出)；`fade=77ms`
- ✅ PASS — 右键暂隐不改变窗口置顶状态
- ✅ PASS — 右键暂隐后进程存活且托盘可用
- ✅ PASS — 鼠标仍停在热区附近时不会立刻重新弹出
- ✅ PASS — 移出热区后重新靠近可再次唤出锁球
- ✅ PASS — 重新武装后的锁球可正常锁定窗口
- ✅ PASS — 再次点击可解除锁定

## T06 最大化/还原与标题栏关闭按钮

- ✅ PASS — 点击标题栏最大化按钮后窗口最大化；`zoomed=True`
- ✅ PASS — 最大化后仍非置顶
- ✅ PASS — 最大化窗口右边缘可唤出锁球；`rect=(-13, -13, 3213, 1917) hot=(3113,952) appear=16ms`
- ✅ PASS — 贴屏锁球自动翻到屏幕内侧，不越界；`ball=(3124, 880, 3196, 1024) screen=3200x2000`
- ✅ PASS — 锁球不遮挡标题栏/关闭按钮区；`ball.top=880 title_top=0`
- ✅ PASS — 点击还原按钮后窗口恢复；`zoomed=False`
- ✅ PASS — 还原后仍非置顶
- ✅ PASS — 还原后鼠标位于标题栏外，锁球自动淡出
- ✅ PASS — 最大化/还原后播放器按钮仍可用
- ✅ PASS — 待关闭窗口右边缘唤出锁球；`rect=(2380, 260, 3086, 811)`
- ✅ PASS — 锁球可见时点击窗口右上角 X 可正常关闭窗口
- ✅ PASS — 目标窗口关闭后锁球自动淡出
- ✅ PASS — 关闭窗口后 ShakeLock 进程仍存活
- ✅ PASS — 关闭其他窗口后播放器仍可正常操作

## T07 锁定窗口的最小化/还原/关闭

- ✅ PASS — 工作窗口右边缘唤出锁球
- ✅ PASS — 工作窗口锁定成功
- ℹ️ INFO — T07 最小化点击前；`rect=(2300, 980, 3086, 1571) vis=(2311, 980, 3075, 1560) point=(2845, 1012) hit=SLSimWindowClass`
- ℹ️ INFO — T07 最小化点击后；`iconic=True zoomed=False fg=41746902 cursor=(2845, 1012) hit=Progman`
- ✅ PASS — 点击最小化按钮后窗口最小化；`iconic=True`
- ✅ PASS — 目标窗口最小化后锁球淡出
- ✅ PASS — 最小化后 ShakeLock 仍响应
- ✅ PASS — 窗口已还原可见
- ℹ️ INFO — T07 还原后点击前；`rect=(2300, 980, 3086, 1571) vis=(2311, 980, 3075, 1560) iconic=False fg=68750392 (locked=True player=False notes=False) work_center=(2463, 1484) btn_rect=(2353, 1448, 2573, 1520) btn_visible=True raw_hit=Button raw_is_btn=True enabled=True`
- ℹ️ INFO — T07 还原后点击后；`work_count=1 fg=68750392`
- ✅ PASS — 还原后窗口内按钮可点击
- ✅ PASS — 还原后再次靠近右边缘可唤出锁球
- ✅ PASS — 还原后点击锁球可正确切换置顶状态；`topmost True -> False`
- ✅ PASS — 再次点击重新锁定以便测试关闭
- ✅ PASS — 被锁定的窗口可直接关闭（无需先解锁）
- ✅ PASS — 被锁窗口关闭后锁球淡出
- ✅ PASS — 关闭被锁窗口后 ShakeLock 进程存活可响应
- ✅ PASS — 关闭被锁窗口后其他窗口操作正常

## T08 全屏无边框视频（贴屏内侧锁球）

- ℹ️ INFO — 全屏窗口属性；`rect=(0, 0, 3200, 2000) visible_rect=(0, 0, 3200, 2000) class=SLSimWindowClass title='Sim Fullscreen Video' ex=0x40000 style=0x96000000`
- ✅ PASS — 全屏窗口覆盖整个屏幕；`rect=(0, 0, 3200, 2000)`
- ✅ PASS — 全屏窗口右边缘可唤出锁球；`appear=16ms`
- ✅ PASS — 全屏时锁球自动翻到屏幕右边缘内侧；`ball=(3112, 928, 3184, 1072) expected x=3112`
- ✅ PASS — 全屏窗口可被锁定置顶
- ✅ PASS — 全屏锁定状态下点击底部播放按钮生效；`count=1`
- ✅ PASS — 全屏点击播放后仍置顶且按钮文案更新；`text='▶ Playing'`
- ✅ PASS — 全屏下离开右边缘锁球淡出
- ✅ PASS — 全屏下再次靠近右边缘锁球出现
- ✅ PASS — 全屏下再次点击锁球解除置顶
- ✅ PASS — 解除置顶后全屏播放按钮继续可用；`count=2`
- ✅ PASS — 场景准备：模拟全屏游戏自身置顶
- ✅ PASS — 已置顶的全屏窗口上方仍能唤出锁球
- ✅ PASS — 对已置顶窗口点击锁球按实时状态解锁（不叠加置顶）；`topmost=False`
- ✅ PASS — 全屏退出按钮可点击并退出全屏
- ✅ PASS — 退出全屏后锁球淡出
- ✅ PASS — 退出全屏后进程存活

## T09 过滤场景（小弹窗/工具窗/无标题浮层/截图界面）

- ℹ️ INFO — 小弹窗矩形；`rect=(900, 1480, 1420, 1616) size=520x136`
- ✅ PASS — 小尺寸弹窗右边缘不出现锁球；`size=520x136`
- ℹ️ INFO — 工具窗属性；`rect=(1900, 1350, 2626, 1881) ex=0x180 toolwindow=True`
- ✅ PASS — WS_EX_TOOLWINDOW 工具窗不出现锁球；`ex=0x180`
- ℹ️ INFO — 无标题浮层属性；`rect=(200, 1200, 1100, 1800) title='' class=SLSimWindowClass`
- ✅ PASS — 无标题且非全屏的浮层不出现锁球
- ℹ️ INFO — 真实截图浮层；`class=XamlWindow title='截图工具覆盖' rect=(0, 0, 3200, 2000) fg_before=65826`
- ✅ PASS — 真实 Win+Shift+S 截图界面悬停右边缘不出现锁球；`class=XamlWindow`
- ✅ PASS — 在截图遮罩中部移动也不出现锁球
- ℹ️ INFO — 截图浮层关闭；`fg=65826 class=Shell_TrayWnd`

## T10 收尾综合检查

- ✅ PASS — 全部场景结束后播放器按钮仍正常
- ✅ PASS — ShakeLock 进程未崩溃/未重启（PID 一致）；`pid=73580`
- ✅ PASS — 主消息循环未卡死（隐藏球窗口仍可响应 WM_NULL）
- ✅ PASS — 全程未产生 ShakeLock.user-exit 标记
- ✅ PASS — 托盘图标全程保持注册；`hr=0x00000000`
- ✅ PASS — 收尾时锁球处于隐藏状态

## 备注

- 说明：真实 Windows 锁屏(Win+L)需要用户凭据解锁，自动化未触发以免打断当前会话；已通过锁定态窗口交互、已置顶全屏窗口、全屏/最大化、任务栏/桌面/截图遮罩等场景模拟线上使用。
