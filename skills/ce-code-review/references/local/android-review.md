# Android 评审适配

本 reference 补充 `ce-code-review` 的 Android、SystemUI、车机和平台代码评审约束。它只补充领域判断，不替换上游 skill 的参数解析、reviewer 编排、finding schema、合并或输出流程。

## 评审边界

评审默认只读：不切换或 checkout 分支，不修改被审源码，不 commit、push、`git review`、投 Gerrit 分数或写 Jira。`mode:agent` 仍由上游流程决定返回 JSON；本 reference 只要求 JSON 结果保留 Android 证据和验证缺口。

如果当前上下文声明了 `CE_PROJECT_CONTEXT_DIR`，只读取与当前 diff 相关的最小 `CONTEXT.md` reference。项目上下文提供历史约定和候选路径，不能替代当前代码、项目 instructions、Jira/计划或现场验证证据。

## Java style gate

Stage 1 确定范围后，在评审分流或派发 reviewer 前检查本次新增、修改的 Java。该步骤也可由提交和推送技能独立调用。脚本位于本 skill 的 `scripts/local/java_check_style/diff-checkstyle.sh`，使用自带的 MegaOS 配置；若项目指定了不同的规则文件，用 `--config` 指向该文件。按实际审查对象选择输入：

| 审查对象 | 脚本参数 |
| --- | --- |
| 工作区当前内容（含未跟踪 Java） | `-d "$REPO" -m` |
| 本次暂存的提交组 | `-d "$REPO" --staged -- "${commit_paths[@]}"` |
| 已提交的 diff 或 Gerrit 补丁 | `-d "$REPO" --range "$BASE_SHA" "$TIP_SHA"` |

记录模式、范围和退出码。`SKIP` 表示该范围没有可检查的 Java 文件；若预期有 Java，重新核对范围。非零时报告脚本错误或违规文件、行号和规则，停止后续评审。纯 Kotlin／资源变更无需执行 Java 检查。

## Android 风险覆盖

根据实际 diff 选择适用检查项，不能因为路径名称命中就机械添加 reviewer：

- 正确性：逻辑链路、状态机、异步回调、空值、边界值和进程/服务重启路径。
- Java/Kotlin：AOSP/项目风格、Kotlin-Java interop、nullability、异常处理、协程和线程切换。
- C/C++/JNI：引用比较、local/global reference 生命周期、符号可见性、native crash 符号化链路和 API 边界。
- Gradle/Soong：模块名、属性类型和值、configuration/build cache、配置期昂贵计算和依赖边界。
- Android 资源：XML、dimen/color/string、drawable、资源 overlay、公共资源误改和多配置覆盖。
- 应用边界：Manifest component、permission、feature、`exported`、`hasCode`、native packaging 和系统权限暴露面。
- 稳定性：内存泄漏、Window/Receiver/Callback 释放、ANR、阻塞调用、后台任务、重试和超时。
- 车机交互：多屏、旋钮/触控、生命周期重建、用户可见状态、设备差异和版本兼容。
- 日志与诊断：logcat 是否泄露敏感数据，是否保留可定位信息，截图/录屏/ADB 证据是否能支持结论。
- VTS 与埋点：`contentDescription` 动态状态、assistName 冲突、事件触发、字段完整性和日志验证。
- 需求符合度：Jira、requirements 或 implementation-ready plan 的目标是否实现，是否越界改动。

## reviewer 路由补充

上游固定 reviewer 保持不变。只有风险真实存在时才追加：

- `security-reviewer`：权限、输入、敏感数据或外部暴露面。
- `performance-reviewer`：查询、缓存、循环、并发、I/O、内存或启动/渲染路径。
- `api-contract-reviewer`：Binder/API、序列化、事件 schema、版本兼容或跨模块接口。
- `reliability-reviewer`：错误处理、重试、超时、后台任务、健康检查、进程重启。
- `adversarial-reviewer`：高风险变化或大 diff；按上游 cross-model 规则执行。

Android diff 不启用 iOS 或纯前端 race reviewer。UI、Manifest、resource、Gradle、JNI 和设备验证应交给能读取当前 Android 上下文的 reviewer。

## 项目画像缓存

项目画像是问题无关的 stack、依赖、拓扑和项目级约定摘要，只是优化，不能替代当前 diff 和现场读取。按需要读取 `references/local/repo-profile-cache.md` 与 `references/local/agents/repo-profiler.md`，使用同目录的 `scripts/local/repo-profile-cache.py`；缓存失效、不可写或脚本失败时直接 fresh 读取。

## 输出要求

每个 finding 必须说明会破坏什么、代码证据、严重程度、修复责任和是否需要构建/单测/ADB/真机复验。没有可辩护 finding 时明确输出 `Actionable findings: none.`，同时保留残余风险、testing gaps 和覆盖范围。

验证证据应区分：命令已启动、命令成功、构建/测试结果、设备实际行为和 Jira/Gerrit 状态。外部平台状态不能代替代码或设备证据。

## 本地参考资产

- `references/local/repo-profile-cache.md`：共享 repo profile cache 契约。
- `references/local/agents/repo-profiler.md`：cache miss 时的只读画像 persona。
- `references/local/validator-template.md`：finding 独立复核模板。
- `scripts/local/repo-profile-cache.py`：确定性 cache get/put helper。
- `scripts/local/java_check_style/`：Java diff style gate 及其配置和 checker。
