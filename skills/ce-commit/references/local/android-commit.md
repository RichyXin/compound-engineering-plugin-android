# Android/Jira/Gerrit 本地提交适配

本 reference 补充 `ce-commit` 的 Android 交付提交约束。上游 skill 负责 Git 工作区、分支、拆分提交和提交动作；本文件补充 Jira 证据、Task/Bugfix 格式和设备门禁，不负责 Gerrit push 或 Jira comment。

## 前置检查

读取当前工作区状态、staged/unstaged diff、分支、最近提交和用户提供的 Jira/计划。工作区没有可提交改动时停止；优先使用已经 staged 的文件，没有 staged 但有相关 unstaged 文件时精确 stage，不使用 `git add .` 或 `git add -A`。未跟踪日志、构建产物和临时文件默认不纳入提交。

识别 Jira key 后，按 Jira skill 的当前规则读取 issue 详情。不能确认 issue 类型、标题或修改范围时，保守生成或停止询问，不编造原因。若任务涉及 Android 运行时、UI、资源、交互或部署脚本，`mode:pipeline` 也必须消费调用方已经记录的构建和设备验证门禁；没有证据就返回缺失项。

## 提交消息契约

项目若启用 Task/Bugfix 规范，使用简体中文描述实际 diff：

```text
Task[项目名称]: 简短描述

Jira-Id: <JIRA_ID>
Jira-Url: <项目上下文提供的 URL>

Signed-off-by: <项目上下文提供的身份>
```

Bugfix 需要额外补充：

```text
问题原因: <有证据支持的原因>
修改方案: <实际采用的方案>
```

提交前校验：首行类型、Jira-Id、必要的项目名称、Bugfix 两个字段、Jira URL（如团队要求）和 Signed-off-by。多 Jira 使用团队约定的连接方式并为每个 key 保留可回查信息。精确项目映射、Jira 主机、Signed-off-by 和默认 reviewer 读取已声明的项目 context；没有 context 时不要猜测。

## 确认与提交后检查

交互模式先展示 staged 文件和完整 commit message，等待用户确认；`mode:pipeline` 只在调用方已经授权本地提交且门禁满足时跳过重复确认。提交后重新读取 status、最新 hash、subject 和完整 message，并报告剩余未提交文件。

## 通用项目 Context
1. jira 缩写和项目关系对照表：参考文件：~/.agents/skills-repo/ford-monterey/jira-bug-analysis/references/jira缩写对照.md
