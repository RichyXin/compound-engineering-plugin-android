# Jira Sweep Collector 回归案例

这些案例验证通用 Jira collector 行为；具体 host、filter、项目键和账号从 `CE_PROJECT_CONTEXT_DIR` 读取，不写入本文件。

| 场景 | 预期 |
| --- | --- |
| 不传 `--project` | 禁止作为跨项目 sweep 查询；必须先枚举项目并显式指定。 |
| 跨项目收集 | 结果含多个项目的 issue key，并按 key 去重。 |
| 空项目 | `No result found for given query` 视为合法空结果。 |
| 原始格式 | 只解析 `jira issue list --raw` JSON。 |
| 工作项范围 | 只计 `Task` 与 `Story`，其他类型记录范围异常。 |
| 基线门禁 | 任一 `project_errors` 非空时拒绝覆盖现有基线。 |
| 输出契约 | Bug 与工作项分为两张表，列含 Key、类型、状态、最近更新时间和摘要。 |

修改 `scripts/local/collect_jira_filter.py`、`build_baseline.py` 或 `build_delta.py` 后，用隔离的临时目录和模拟 `jira` 命令验证这些案例；不要把真实 Jira 内容、认证信息或项目路径写入 fixture。
