# Android 诊断适配层

本 reference 只补充 Android 的通用证据和委派边界。上游 `ce-debug` 负责 Debug 生命周期、假设验证、修复授权和交付；项目专用 Jira 流程由当前项目上下文中的 `jira-bug-analysis` 负责。普通前端、非 Android 问题不读取本文件。

## Jira Android 故障委派

当输入同时满足“可识别的 Jira 单据”和“Android 故障或测试告警”时，直接调用 `jira-bug-analysis`技能。这包括 Jira Bug、Crash、ANR、Reopen、客户问题、自动化测试 hprof/Crash/ANR、性能告警以及 VTS、可见即可说或其他 Android 专项故障。不要在 `ce-debug` 中重新实现 Jira 的 Issue Type 分流、归档目录、时间精度、附件下载、日志窗口、PID 提取、模块/仓库定位或 Jira 诊断报告。

调用前只确认当前上下文是否提供该技能及其项目范围；不要把某个机器上的绝对路径写入通用 skill。调用后按以下边界继续：

- `jira-bug-analysis` 返回非故障交付（例如 Task/Story）时，停止 `ce-debug`，将交付工作交给 `ce-plan` 或 `ce-work`。
- 它返回诊断报告或证据缺口时，保留其事实、置信度、归档位置和修复授权状态；`ce-debug` 继续通用的因果链复核、修复选择和收口，不重复采集同一 Jira 证据。
- 它已获得 **Fix it now** 并返回可执行修复范围时，`ce-debug` 仍按自己的修复、测试和交付边界执行；代码修改、commit、Gerrit push、Jira comment、Jira 状态转换和设备验证分别报告。
- 它不可调用、项目范围不匹配或返回不完整时，停止 Jira 分析并指出缺少的能力或字段。不要静默退回旧的 Jira 流程，也不要猜测 Issue Type、时间、PID、模块或根因。

## 非 Jira Android 诊断

没有 Jira 单据，或任务明确是本地 Android 构建、测试、设备或运行时问题时，按上游 Phase 1 进入诊断，并保留这些 Android 证据要求：

1. 从用户症状、复现条件和构建/设备信息建立事件边界；使用 logcat、bugreport、Perfetto、测试输出或 ADB 取得实际值，不能只凭异常消息或变量名下结论。
2. 从第一次 invalid state 向下游追踪，再从边界两侧源码和调用方确认输入、状态变化、线程、进程和 `file:line`；性能问题必须有数值基线和修复后的重新测量。
3. 先检查当前仓库已有测试和项目约定，确定测试归属与真实断言；不要添加无法还原真实触发链的浅测试。设备、模拟器或测试台架验证失败时记录真实输出和缺失条件。
4. 项目画像 cache 只能加速读取，不能作为正确性依据；cache miss、失效、不可写或 helper 失败时直接 fresh 读取。项目名称、仓库路径、包名、业务模块和命令只从当前项目上下文与现场证据确定。

诊断输出区分事实、推断、预测和排除项；证据不足时明确写出缺口。只有用户明确选择 **Fix it now**，或调用方模式已授权且修复收敛，才能修改源码、测试、资源或配置。最终仍输出上游 `Debug Summary`，并区分实际运行的验证、未完成的验证、实际修改的文件和下一步 owner。
