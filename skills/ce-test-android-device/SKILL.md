---
name: ce-test-android-device
description: "执行 Android 设备、模拟器和车机台架的自动化测试。用于在改动后通过 adb、Android CLI、布局导出、截图和日志校验应用行为；"
---

# Android 设备自动化测试

`ce-test-android-device` 负责 Android 真机、模拟器和车机台架的自动化验收，不是浏览器测试。目标是把“能启动、能操作、能定位问题、能留下证据”做成可重复的测试流程。

## 核心原则

- 先定位再操作。优先用 `android layout`、`android screen resolve` 和截图确认控件位置，再执行点击或滑动。
- 先用项目已有启动脚本，再考虑 `android run`。
- 先取布局树，再取截图。布局树通常比纯截图更快，适合找按钮、输入框、列表项和遮挡问题。
- 设备/模拟器/车机台架都按“可复现的交互步骤 + 可保存的证据”处理。
- 需要复现问题时，优先形成“输入 -> 状态变化 -> 布局/日志证据 -> 结论”的闭环，而不是只记录一次触摸动作。

## 输入

- 当前 diff、Jira、计划路径或需要验收的模块/页面。
- 可选：设备 serial、机型、包名、Activity、深链、测试场景、车机台架名称。

## 流程

1. 先确认当前仓库和模块的有效指令与约定，再开始测试。
2. 确认设备和运行环境：
   ```bash
   adb devices
   android emulator list
   ```
   需要模拟器时，按项目约定启动或停止对应实例。
   需要新建或重建虚拟设备时，先查 `android emulator create --list-profiles` 再选 profile。
3. 明确测试路径：
   - 入口页面、操作步骤、预期状态。
   - 需要安装/启动时，优先用项目已有脚本或 `android run`。
   - 需要定位构建产物时，先用 `android describe --project_dir=<path>` 找输出 APK 路径。
   - 需要按设备启动时，优先显式指定 `--device`，避免误打到默认设备。
   - 需要看层级时，优先用 `android layout`。
   - 需要查 Android CLI 用法时，优先用 `android docs search` / `android docs fetch`。
   - 需要确认某个按钮或控件位置时，先找 `text`、`content-desc`、`resource-id` 和 `bounds`，再决定点击坐标。
4. 执行测试：
   - 用 `adb shell am start -n <package>/<activity>` 或项目提供的入口打开目标页。
   - 用 `adb shell input` 完成点击、滑动、输入、返回等交互。
   - 常用输入方式：
     ```bash
     adb shell input tap <x> <y>
     adb shell input swipe <x1> <y1> <x2> <y2> <duration_ms>
     adb shell input text '<text>'
     adb shell input keyevent KEYCODE_BACK
     adb shell input keyevent KEYCODE_HOME
     adb shell input keyevent KEYCODE_APP_SWITCH
     ```
   - 点击按钮时，优先取布局树中的 `bounds`，把它换算成中心点坐标再点；如果按钮会移动、文本会变化或层级很深，优先改用 `android screen resolve` 或重新抓布局树确认位置。
   - 滑动列表、页面或车机大屏时，优先用短距离试探滑动，确认方向后再扩大距离；需要翻页时再用更长的 `swipe`。
   - 长按时，用同一点位的长时长 `swipe` 模拟：
     ```bash
     adb shell input swipe <x> <y> <x> <y> 800
     ```
   - 拖拽时，从起点拖到终点，用更长时长保证手势被识别。
   - 双击时，连续执行两次 `tap`，中间留极短间隔。
   - 录入文本后，回看布局或日志，确认焦点没有丢失、输入法没有遮挡目标控件。
   - 如项目已接入 Journeys，优先用其自然语言测试入口描述整条场景。
5. 采集证据：
   ```bash
   EVIDENCE_DIR="$(mktemp -d "${TMPDIR:-/tmp}/ce-android-device-XXXXXX")"
   adb exec-out screencap -p > "$EVIDENCE_DIR/check.png"
   adb logcat -d | tail -n 300
   android layout --pretty
   android screen capture -o "$EVIDENCE_DIR/screen.png"
   android screen capture -a -o "$EVIDENCE_DIR/annotated.png"
   ```
   记录 `EVIDENCE_DIR` 的绝对路径；同一测试中的后续截图、布局导出和对比文件都写到该目录，不复用固定 `/tmp` 文件名。
6. 检查结果：
   - 启动是否成功，是否有 Crash / ANR。
   - 文案、布局、截断、对齐、层级遮挡、状态变化是否正确。
   - 返回、旋钮、触控、滑动、焦点、权限弹窗、网络状态是否符合预期。
   - 车机台架场景下，检查是否存在输入延迟、焦点丢失、屏幕缩放异常、外设联动异常。
   - 需要确认“某个按钮是不是在正确位置”，对照 `android layout` 输出中的 `bounds`、层级父子关系和截图中的实际像素位置，确认它没有被遮挡、压缩或偏移。
   - 需要确认“点到了哪个控件”，优先检查点击前后的布局树变化、页面状态变化和日志，而不是只看手势执行是否返回成功。
   - 需要用截图反推点击点时，先跑 `android screen capture -a`，再用 `android screen resolve --screenshot=<annotated.png> --string="input tap #N"` 生成坐标命令。
   - 需要判断列表是否滚动到位时，比较前后两次 `android layout -d` 或截图差异。
   - 需要确认是否真的进入目标页面时，检查当前 activity、窗口状态和 logcat，而不是只看应用前台是否还在。
7. 需要人工参与时，给出明确操作步骤并等待反馈；不要把未完成的人工步骤写成通过。

## 常用场景

### 点击按钮

1. 先用 `android layout --pretty` 找目标控件。
2. 记录它的 `bounds`。
3. 计算中心点坐标，执行：
   ```bash
   adb shell input tap <center_x> <center_y>
   ```
4. 再次抓布局或截图，确认页面状态真的变化了。
5. 如果按钮文字或位置会变化，点击前重新抓一次布局树，避免点到旧坐标。

### 滑动屏幕

1. 先确认滑动方向和目标区域。
2. 使用短滑动验证方向，再放大为完整滑动：
   ```bash
   adb shell input swipe 900 1800 900 600 300
   ```
3. 如果是列表，确认滑动后出现了新内容；如果是车机界面，确认焦点没有跳丢。
4. 如果需要精确滑到某个元素附近，优先做多次短滑，而不是一次超长滑动。

### 确认按钮位置

1. 用 `android layout` 找到按钮节点。
2. 检查 `text` / `content-desc` / `resource-id` / `bounds`。
3. 和截图对照，确认按钮没有被别的控件盖住。
4. 必要时用 `android screen resolve` 做视觉定位，再回到 `adb shell input tap`。
5. 如果按钮位置依赖屏幕尺寸，分别在不同设备或分辨率上重跑一次。
6. 如果同一屏幕上有多个相同文案的按钮，优先用父节点层级、resource-id 或邻近标签消歧，再点坐标。

### 查找复杂页面控件

1. 用 `android screen capture` 保存当前画面。
2. 用 `android layout -p` 导出树。
3. 从最外层容器开始找父节点，再收敛到目标按钮或列表项。
4. 先确认静态位置，再执行交互。
5. 如果布局树与截图不一致，优先以“当前设备实际截图 + 当前 layout 输出”为准，必要时重新抓一次，不要用旧证据。

### 设备与模拟器

1. 查看可用设备：
   ```bash
   adb devices
   android emulator list
   ```
2. 启动或停止模拟器：
   ```bash
   android emulator start <device-name>
   android emulator stop <device-serial-number>
   ```
3. 需要验证分辨率或多窗口时，固定 serial，不要依赖默认设备。
4. 多设备同时在线时，所有 `adb` 和 `android run` 命令都显式带 `--device` 或等价 serial。

### 安装与启动

1. 先定位构建产物：
   ```bash
   android describe --project_dir=<path>
   ```
2. 再部署：
   ```bash
   android run --apks=<apk-or-apk-list> --device=<serial> --activity=<activity>
   ```
3. 如果是服务、广播或非 Activity 入口，按 `--type` 选择正确组件类型。
4. 启动后先检查 logcat，再做交互。

### 问题定位

1. 先看 `adb logcat -d`，定位 Crash、ANR、权限拒绝、资源缺失、视图异常。
2. 再看 `android layout`，确认页面结构是否符合预期。
3. 需要更广的系统信息时，用 `adb shell dumpsys` 补充窗口、activity、package、input 相关状态。
4. 如果怀疑输入焦点或窗口切换有问题，先确认当前前台窗口，再继续点按。

## 输出

```text
Android 设备验收结果

设备：
场景：
路径：
布局：
截图：
日志：
人工验证：
结果：
阻塞：
建议修复：
```

## 常用命令列表
1. 切换系统主题为夜间模式：`adb shell "cmd uimode night yes"`
2. 切换系统主题为白天模式：`adb shell "cmd uimode night no"`
