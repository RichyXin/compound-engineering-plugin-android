# Gerrit 与 Jira 交付适配

本 reference 是 Android 工作流对上游发布流程的适配层：本地 commit -> Gerrit `refs/for/*` Patch Set -> Jira comment/status。它不做深度代码分析；代码质量和设备验证由调用方或 `ce-code-review`/`ce-test-android-device` 提供。

## 模式与授权

- 交互模式先展示目标 remote、目标分支、Change、reviewer、Jira comment 和状态变更，再分别取得对应确认。
- `mode:pipeline` 只继承调用方明确授予的交付授权；每个外部写入仍以当前 diff、验证证据和远端重查结果为准。缺少 Jira key、Change、内容证据或 CLI 能力时只报告 residual，不猜测。
- `reviewer:<id>` 指定 reviewer；`reviewer:skip` 禁止添加。未指定时读取当前仓库规则和通用项目 Context，寻找默认的 reviewer。
- `jira:comment` 明确要求回填；`jira:skip` 跳过。`jira:move:<status>` 只在 comment 成功后允许状态流转。

## 前置与提交校验

读取 `git status --short`、当前分支、最近提交、remote 和 `.gitreview`。至少存在待推送本地 commit；仍有未提交改动时停止并报告。当前 commit 必须符合 `ce-commit` 和项目中的消息契约：Task/Bugfix 类型、Jira-Id、必要的 Bugfix 字段、Signed-off-by 和 Change-Id（若 Gerrit 要求）。不符合时转交 `ce-commit` 或 amend，不在推送流程里猜改。

发布前解析 `.gitreview` 或真实 Gerrit remote，确认目标分支；命令形态是：

```bash
git push <remote> HEAD:refs/for/<target_branch>
```

禁止自动强推、偷偷改目标分支、rebase 用户未授权的改动或把 GitHub PR/merge 当成 Gerrit 合入。推送前和推送后分别重新查询 branch、remote、Change 和 Patch Set；输出中的 Change URL、Change-Id 和 Patch Set 必须来自当前推送结果。

## Gerrit 结果与 reviewer

推送成功后，报告 remote、目标分支、Change URL/Change-Id 和 Patch Set。只有用户指定或项目明确授权的 reviewer 才能添加；添加失败不伪称成功。推送失败时报告真实 stderr 和失败阶段，不自动强推、不自动切分支、不自动改 commit message。

## Jira comment

识别 Jira key 后读取当前 issue 和状态。Bugfix comment 至少保留：

```text
问题原因: <简洁原因，结尾不加句号>
修改方案: <简洁方案，结尾不加句号>
影响范围: <基于 diff 和验证的影响范围，结尾不加句号>
合入时间和分支信息: 可以使用 <日期> 后的主线版本验证该问题
Gerrit: <Change URL>
```

日期按当前日期 + 2 天，格式 `M.DD`。

Task comment 至少保留：

```text
实现内容: <简洁描述，结尾不加句号>
验证情况: <构建/安装/真机/日志/测试结果，结尾不加句号>
测试建议: <简洁描述，结尾不加句号>
合入时间和分支信息: 可以使用 <日期> 后的主线版本验证该问题
```

日期按当前日期 + 2 天，格式 `M.DD`。

只写入已经验证的事实，不把“命令已运行”写成测试通过，不把 Jira 状态写成代码或设备证据。多行正文必须写入私有临时文件并通过 Jira CLI 的 template/file 参数提交，保留真实换行；写入后重新读取最新评论，确认字段分行且没有字面量 `\\n`。校验失败时停止后续状态流转。

评论成功后，只有显式 `jira:move:<status>` 或项目 context 明确规定的安全起始状态转换可以移动 Jira；执行前读取当前状态并报告实际 transition，失败时保留 comment 结果并报告状态未变。

## 结果报告

```text
Gerrit/Jira 交付结果

Commit: <hash / subject>
Commit 校验: <passed / blocked + reason>
Gerrit: <remote / target / change / patch set>
Jira: <issue / comment / status>
未完成: <none 或逐项说明>
```

项目 host、账号、Jira URL、项目 key 映射、默认 reviewer、Signed-off-by 和状态名称只从 `CE_PROJECT_CONTEXT_DIR` 的最小 reference 读取，不写入通用 skill。

## 通用项目 Context
1. jira 缩写和项目关系对照表：参考文件：~/.agents/skills-repo/ford-monterey/jira-bug-analysis/references/jira缩写对照.md
2. 默认 reviewer 清单：`xiang.gao02@megatronix.co`, `qi.wang02@megatronix.co`
