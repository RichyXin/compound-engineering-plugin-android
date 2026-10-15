# Android Jira 清扫适配

本 reference 将上游 `ce-sweep` 的可配置反馈源扩展为 Android 团队常用的 Jira 双来源模式。它只定义 Jira 适配和产物字段；租约、状态写入、媒体处理、计划重写和非交互边界仍由上游 `references/run.md`、`references/state-schema.md` 与 `references/plan-template.md` 决定。

## 何时启用

当当前项目上下文声明 Jira 为工作平台，或用户要求清扫 Jira Bug、Task/Story 时，读取 `CE_PROJECT_CONTEXT_DIR` 下与 Jira sweep 匹配的最小配置。项目 host、保存的 filter/JQL、项目键、终态和输出路径属于外部 context；没有匹配 context 时要求用户提供范围，不猜测项目值。

Jira 适配是只读来源：不执行上游通用来源的 ack、close-out、回复或状态写入。Jira 的本地 state、基线、差异和计划仍按上游的租约与 artifact-root 边界保存；项目字段和快照转换由本 reference 指定的兼容脚本完成。

## 两条独立来源

始终分别维护：

- `jira-bugs`：Bug 来源，记录新建、Reopen、待验证、阻塞和证据缺口。
- `jira-work-items`：只统计 `Task` 与 `Story`，记录新增、Reopen、状态变化和待交付内容。

两条来源分别保存完整快照、统计、游标和运行历史。不同来源不能互相比较或混合计数；首次运行的当前项目是基线，不能标为新增。只有上次为终态、本次为非终态才算 Reopen；查询中消失只能记为离开范围，不能推断关闭或删除。

## Jira 查询契约

先枚举全部可访问项目，再对每个项目显式传入 `--project <KEY>` 执行同一条 JQL，最后按 issue key 去重。不要在未指定项目时直接运行 `jira issue list`，因为 CLI 可能套用本机默认项目。只解析 `jira issue list --raw` 的 JSON；不要解析 `--plain` 表格。项目没有匹配项时出现 `No result found for given query` 属于合法空结果，不写入 `project_errors`；认证、网络、无效 JQL 或 JSON 解析失败才进入项目错误并阻止完整基线覆盖。

兼容实现位于本 skill 的 `scripts/local/`：

- `collect_jira_filter.py`：逐项目拉取 Bug 或工作项并输出归一化 JSON。
- `build_baseline.py`：在两份 collector 都没有 `project_errors` 时建立完整状态和计划。
- `build_delta.py`：对比完整快照，只输出新增、Reopen、状态变化、更新和离开范围。
- `render_metrics.py`：生成 Bug/工作项分开的量化表、Mermaid 图和最近 7 次趋势。

运行这些兼容脚本时，把它们的绝对路径作为 `SKILL_DIR` 解析结果传入；不要从旧的 `skills-android` 路径读取。脚本生成的 state、history 和 plan 必须位于当前上游 `ce-sweep` 已解析的 `<root>` 或用户明确指定的外部输出根下。

## 归一化字段

每条 Jira 项至少保留 `issue key`、摘要、Issue Type、状态、负责人、更新时间、所属项目和最近有效评论/附件的证据路径。Android/车机问题可以增加模块、设备、复现时间和验证状态，但只能记录已经从 Jira、附件、日志或设备验证得到的事实。附件只保留路径和短结论，不把完整日志写进计划。

需要深入根因分析的条目进入计划，交给 `ce-debug`、`ce-code-review` 或 `ce-test-android-device`；`ce-sweep` 不在清扫阶段修改源码、构建、安装、操作设备、提交 Gerrit、回帖或切换 Jira 状态。

## 计划和状态

计划必须把 Bug 与工作项放在两张独立表格中，固定展示 `Key | 类型 | 状态 | 最近更新时间 | 摘要`，日期只显示 `YYYY-MM-DD`。基线运行报告全量统计；后续运行只报告差异，没有差异时明确写“本次无差异”。状态文件只保存事实，计划中的每个条目都能回到状态文件中的 source-scoped item。

如果单次待处理项超过项目 context 给出的阈值，交互模式提醒用户，非交互模式将问题放进 `Outstanding Questions`，不自行扩大范围或补答案。

## 回归门禁

修改 Jira collector、配置解析或基线生成器后，至少验证以下事实：跨项目结果同时包含各项目 key 并按 key 去重；空项目不被误报为错误；输入只来自 `--raw` JSON；工作项只计 Task/Story；任一 `project_errors` 阻止覆盖完整基线；生成物保留两张来源表和固定日期格式。详细回归案例见 `references/local/regression-cases.md`。
