# Changelog

本项目变更记录遵循 [Keep a Changelog](https://keepachangelog.com/zh-CN/1.0.0/)
风格，版本号尽量遵循 [Semantic Versioning](https://semver.org/lang/zh-CN/)。

## [Unreleased]

## 1.5.0

> Mini 新增四种样式，主窗、设置中心和时间选择、更新弹窗采用无框设计。

### 新增

- Mini 可预览并切换环形进度、灵动胶囊、时间仪表盘、极简增强，支持透明、半透明和实色背景。
- 设置中心可直接选择 Mini 窗口大小或输入精确宽高。
- Mini 增加暂停标识、临近结束的颜色提醒和悬停操作，双击倒计时可返回主窗。

### 变更

- 设置中心按常规、外观、班次、声音、Mini 窗口和关于分成六页。
- 时间选择增加跨日提示和输入校验；更新弹窗区分网络故障、缺少校验值和校验失败。

### 修复

- 更新包通过校验后才替换目标文件，避免取消下载或校验失败时误删已有文件。

## 1.4.6

> 原生窗口边框、视觉焕新，设置窗偏侧半透明与 toast 默认隐藏。

### 变更

- **原生窗口边框**：完整主窗与提示/确认/日志/更新/选择时间等对话框改为系统原生标题栏；Mini 仍保持无边框。内容区工具条保留版本号、NEW 角标、Mini、设置入口
- **视觉焕新**：按设计规范升级五主题色板（石板青蓝默认）、圆角/边距 Token、主窗工具条 ghost、倒计时主卡层次、设置 Tab 指示条；新增 `chip_active` / `toast_bg` 等语义别名
- **设置窗体验**：相对主窗/Mini 默认偏一侧并轻度透明；底部 toast 默认隐藏，有提示时再显示，避免空条遮挡

## 1.4.5

> Mini 左侧改为系统时钟与目标时间双行显示。

### 变更

- **Mini 左侧信息**：系统时钟与目标时间均显示 `HH:MM:SS`，双行布局；默认高度略增以容纳双行

## 1.4.4

> 启动时自动按班次倒计时。

### 功能

- **启动自动班次**：设置 → 班次新增「启动时自动按班次倒计时」；需同时启用班次顺延
- **早于班次开始**：启动自动场景静默跳过，不弹窗

### 测试

- 配置读写、quiet 启动失败、`schedule_startup_shift` 调度相关单测

## 1.4.3

> 班次顺延倒计时、UI 样式体系重构（Token / Themed / 就地换肤 / 自定义色）、默认到期时间策略调整。

### 功能

- **班次顺延**：设置中配置计划开始/结束；`目标 = 结束 + (现在 − 开始)`；主界面「今日班次」、托盘/mac「按班次」
- **未启用班次**：主界面 chip 与托盘菜单项置灰（不再隐藏）
- **自定义主题色**：设置 → 外观可按语义键改色、预览、单键/全部重置并保存 `theme_custom`
- **到期时间默认**：启动与重置固定为 `18:00:00`（不再记忆上次输入）

### 重构 / 体验

- **设计 Token**：间距 / 圆角 / 字号贯通主窗、设置与对话框
- **小组件**：`section_title` / `divider` / `selectable_row` / `make_chip` 等去重设置页样板
- **Themed + 就地换肤**：主窗与设置窗主题切换优先 `recolor`，失败再回退重建
- **按钮语义**：ttk 主按钮与 `make_pill` / `make_chip` padding·色键对齐

### 测试

- 班次核心与控制器、Themed / 自定义色编辑、主题就地换肤等相关单测

## 1.4.2

> 暂停后继续：按原目标时刻相对当前时间重算剩余。

### 变更

- **继续倒计时**：不再用暂停瞬间冻结的剩余重建目标；保留原 `target_time`，按 `目标 − now` 重算；暂停期间墙钟仍前进，已过目标则继续即结束
- **暂停显示**：暂停时界面仍冻结展示暂停瞬间的剩余（仅 UI，不改变目标时刻）
- **文档 / 测试**：README 与相关单测对齐新语义

## 1.4.1

> 自动更新完整性与下载/解压加固、托盘快捷开始、last HMS 记忆、Mini 与字色弹窗体验。

### 安全

- **自动更新**：无 Release `.sha256` / 校验资产时**禁止**应用内静默下载与覆盖安装，提示并打开浏览器发布页；有哈希时仍强制校验后安装
- **解压回滚**：白名单预检；解压或布局校验失败时删除整包临时目录，不残留半成品

### 功能

- **托盘 / mac 菜单**：快捷开始（5 / 10 / 30 分、1 时、+8 时）、重置倒计时、检查更新；运行中快捷开始可强制重启
- **完整窗**：新增 **+8 时** 预设 chip
- **上次时间**：配置持久化 `last_hour` / `last_minute` / `last_second`；启动与重置沿用上次输入，开始/预设时写盘

### 修复 / 体验

- **设置中心轻提示**：复制版本、重置 Mini、清除忽略版本、导入/清空音效等成功反馈改为底部 toast，不再弹窗；错误与危险确认仍用对话框
- **弹窗内容区**：info / error / confirm / 日志查看与设置中心共用卡片样式（`make_settings_card`）
- **Mini 字体颜色弹窗**：主题化卡片 + 原生标题栏；选中色块粗描边与 ✓，角色旁显示当前色名；挂到可见窗并强制置前（避免 Mini/设置场景不显示）
- **Mini**：倒计时区单击切换开始/暂停；置顶定时器纳入统一取消，销毁时不泄漏
- **下载**：弱网瞬时断连自动重试、超时加长

### 工程

- **配置读写**：进程内缓存 + 递归锁，避免并发/嵌套写入覆盖；`load`/`save` 与缓存合并策略收敛
- **应用绑定**：`host_bindings` / `timers` / `ui_actions` 收敛托盘、更新与 UI 调用入口
- **倒计时**：统一取消 after 封装；Mini 时钟/倒计时文案按需刷新
- **CI**：修复 ruff import 排序（I001）导致 Lint 全平台失败；Release 与 zip **同步生成** `.sha256` 侧车
- **测试**：CountdownController / 托盘 action、解压回滚、last HMS 配置等单测

## 1.4.0

> 自 **1.3.0** 之后至本版的能力与修复统一发布为 **1.4.0**（原 1.3.1–1.3.35 条目已合并整理；含后续安全更新与工程拆分）。

### 功能

- **设置中心**：外观 / 声音 / 系统 / 关于 Tab；主题、默认启动模式（`startup_mode`：记住上次 / 总是完整 / 总是 Mini）、Mini
  字体颜色入口
- **系统页**：开机自启（Windows）、启动时检查更新、打开配置目录、重置 Mini 位置/大小、清除已忽略更新版本
- **关于页**：手动检查更新（状态内联）、上次检查时间、应用内弹窗查看运行日志（刷新/复制/打开目录）、复制版本信息、GitHub 发布页
- **结束音效**：内置预设 + 自定义文件；**.ncm 自动解密**（流式写盘、缓存治理）；历史记录、试听/停止、静音
- **运行日志**：用户目录 `app.log`（约 2MB 轮转、最多 3 备份）；`COUNT_DOWN_TOOL_LOG_LEVEL` 可调
- **倒计时体验**：进度条；主按钮状态色；暂停冻结剩余时间；**仅 running 锁定**改时间，暂停后可选新目标再继续
- **Mini**：可缩放并记忆尺寸；内容随窗缩放；字色按角色自定义；透明模式（Win 色键 / mac 系统透明）；快捷键 `T`
- **更新**：检查 GitHub Release；启动检查 / 手动检查；忽略版本；Win 整目录安装；mac 下载安装包；标题 `NEW` 角标与托盘提示；**下载可取消**
- **菜单与入口**：完整窗右键；托盘（Windows）/ mac 菜单栏「设置」；时间选择器支持直接键入

### 安全

- **自动更新解压**：Windows 安装包防 Zip Slip（路径规范化 + 白名单）；解压后校验布局
- **完整性**：有 Release 校验资产时强制 **SHA256**（无校验资产时阻断应用内安装，见 1.4.1）
- **下载取消**：进度窗关窗/取消按钮中止下载，清理半成品并释放更新占用

### 修复

- **Windows 分发**：PyInstaller **onedir**（修复 onefile 下 `python311.dll` / 临时目录加载失败）；完整解压使用；MOTW 提示
- **自动更新**：下载/zip 校验；替换脚本加固（静默 PowerShell、重试、日志）；兼容旧 zip
- **macOS**：Mini 尺寸与置顶/去边框；透明；**不再用 pystray**（避免与 Tk 双循环崩溃），改用菜单栏；Intel runner
  `macos-15-intel`
- **音效**：Windows 非 WAV 播放链（MCI / MediaPlayer）；路径探测超时防卡死；`winsound` 导入捕获 `ImportError`（mac CI）
- **设置中心**：原生标题栏；切换主题后重开并尽量回到原 Tab；空滚锁定
- **单实例 / 配置**：二次启动 show 请求唤起；配置原子写；非法 theme 回退

### 优化与工程

- 结构拆分：`core/`、`app/`、`ui/`、`services/`；异常捕获收窄并补 debug 日志
- **模块再拆分**（公开 import 兼容）：`services/ncm/`、`services/sound/`、`core/update_impl/`、`ui/settings/`；门面路径保持不变
- **状态收敛**：`app/state.py`（`PersistedState` / `CountdownRuntime`）+ `app/protocols.py`；`app._xxx` property 映射，配置 schema 不变
- **自绘标题栏组件化**：`ui/chrome_titlebar.py`，完整窗与对话框共用
- **依赖**：`requirements.txt`（运行时）/ `requirements-dev.txt`（pytest、pyinstaller、ruff）
- **静态检查**：`pyproject.toml` + `ruff check .`；CI 测试前跑 ruff
- **打包**：`scripts/pyinstaller_common.py` 统一 hiddenimports 与构建参数；产物 zip 带版本号；mac `.app` 写入真实版本与 ad-hoc 签名；arm64 / x86_64 分架构发布
- 文档：README（开发依赖、Ruff、PyInstaller、项目结构）、Windows 包内 `readme.txt`、`scripts/clear_local_data.bat`
- 单测与 CI 跨平台加固（startfile / killpg mock 等）

### 升级说明

- 自 **1.3.31 及更早（onefile）** 升级 Windows 包：建议下载 **1.4.0** zip **完整解压**到固定目录，勿只拖单个 exe
- 配置目录与 `config.json` 字段向后兼容；新增可选键如 `startup_mode`、`sound_history`、`mini_text` 等

## 1.3.0

### 工程

- **中度结构拆分**：主程序瘦身为协调层；UI / 托盘 / Windows 原生能力拆入子包
    - `ui/widgets.py`、`ui/full_window.py`、`ui/mini_window.py`、`ui/time_picker.py`
    - `services/tray.py`、`services/windows_native.py`
- 版本号统一为 `1.3.0`
- 打包脚本补充 `ui` / `services` 及子模块 hidden-import

## 1.2.0

### 功能

- **开机自启**（Windows）：托盘菜单「开机自启」，通过 Startup 快捷方式实现，零新依赖
- **预设主题切换**：托盘「主题」子菜单，内置 5 套（石板青蓝 / 暗夜紫 / 暖琥珀 / 翠绿 / 浅色）
- 配置扩展：`autostart`、`theme_id`、`theme_custom`（自定义色预留，本版无 UI）

### 工程

- 新增 `themes.py`、`autostart.py`
- 版本号统一为 `1.2.0`
- 单元测试覆盖主题解析、配置 merge、启动命令拼接
- 打包脚本补充 `themes` / `autostart` hidden-import

## 1.1.0

### 功能与体验

- **状态机**：显式 `idle / running / paused / finished`，按钮文案由状态映射
- **结束提醒**：保留视觉闪烁；托盘 `notify`（若可用）；系统响铃 2~3 次
- **Mini 右键菜单**：展开完整模式、切换透明、隐藏到托盘/关闭、退出
- **配置增强**：持久化 `mini_position`、`transparent_mode`、`last_mode`
- **单实例**：弱锁写入 PID，死进程残留锁可自动清理；Windows 已有实例尝试置前

### 工程

- 版本号统一为 `1.1.0`
- 单元测试覆盖状态转换、弱锁/PID、配置 merge 边界
- CI：`v*` tag 推送不再被 paths 过滤，可正常构建并创建 Release
- 新增 `config.example.json` 示例字段

## 1.0.0

- 初版：完整模式 / Mini 模式、托盘、快捷预设、深色 UI、跨平台打包
