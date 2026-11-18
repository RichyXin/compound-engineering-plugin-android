# Gerrit 与 Jira 交付适配

本 reference 是 Android 工作流对上游发布流程的适配层：本地 commit -> Gerrit `refs/for/*` Patch Set -> Jira comment/status。它不做深度代码分析；代码质量和设备验证由调用方或 `ce-code-review`/`ce-test-android-device` 提供。

## AI 工具强制执行契约

本文件中的提交消息要求与 Jira comment 模板是交付门禁，不是示例或可选建议。所有执行本技能的 AI 工具（包括交互模式和 `mode:pipeline`）必须遵守；非 GitHub 的 Gerrit 流程不得跳过本文件。

- Git commit 与 Jira comment 分别校验：Git 消息必须满足下文“前置与提交校验”，Jira 正文必须满足对应 Bugfix/Task 模板。任何一项不合格，均不得宣称交付完成。
- Jira 模板中的字段名称、顺序、英文冒号和固定句式必须原样保留，仅替换尖括号中的内容。禁止改成近义标题、括号分节或自由叙述；例如不得用 `【原因分析】` 替换 `问题原因:`，不得省略 `影响范围:`。
- 项目规则要求的其他字段必须在模板之后补充，不能替换或打散模板必填字段。只有用户明确要求变更格式时才按其要求执行，并说明具体偏离项；不得把“提交”“push”或“同步 Jira”视为修改格式的授权。
- 日期必须按交付当天的用户时区日期加 2 个日历日，输出为 `M.DD`，并代入完整固定句式。不得遗漏日期或自行用“尚未合入”替换该字段。若预计验证日期缺少依据或与“只写已验证事实”冲突，必须在发布评论前指出具体冲突并取得用户决定，不得编造已合入事实或静默改写模板。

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

识别 Jira key 后读取当前 issue 和状态。以下模板为强制格式，“至少保留”表示可以在模板之后增加字段，不表示可以重命名、重排或省略。Bugfix comment 必须按以下顺序保留：

```text
问题原因: <简洁原因，结尾不加句号>
修改方案: <简洁方案，结尾不加句号>
影响范围: <基于 diff 和验证的影响范围，结尾不加句号>
合入时间和分支信息: 可以使用 <日期> 后的主线版本验证该问题
Gerrit: <Change URL>
```

日期按当前日期 + 2 天，格式 `M.DD`。

Task comment 必须按以下顺序保留：

```text
实现内容: <简洁描述，结尾不加句号>
验证情况: <构建/安装/真机/日志/测试结果，结尾不加句号>
验证情况: PASS<一律写 PASS 即可，不用修改>
测试建议: <简洁描述，结尾不加句号>
合入时间和分支信息: 可以使用 <日期> 后的主线版本验证该问题
```

日期按当前日期 + 2 天，格式 `M.DD`。

Task的 comment 严格按照模板，填写这 4 项内容，日志也严格按照 +2 天的原则填写即可。不需要再次向用户确认是否需要修改"可以使用 <日期> 后的主线版本验证该问题" 这句话的具体内容。

只写入已经验证的事实，不把“命令已运行”写成测试通过，不把 Jira 状态写成代码或设备证据。多行正文必须写入私有临时文件并通过 Jira CLI 的 template/file 参数提交，保留真实换行；写入后重新读取最新评论，确认字段分行且没有字面量 `\\n`。

评论成功后，只有显式 `jira:move:<status>` 或项目 context 明确规定的安全起始状态转换可以移动 Jira；执行前读取当前状态并报告实际 transition，失败时保留 comment 结果并报告状态未变。

### 发布前与回读后的强制校验

发布前逐项检查最终临时文件；发布后对 Jira 实际保存的正文再次执行相同检查，不得仅凭 CLI 成功或换行正常判定通过：

1. 根据 issue 类型选择 Bugfix 或 Task 模板，核对全部必填字段的名称、顺序、英文冒号和固定句式，确认无遗漏、替换或未填写的占位符。
2. 核对原因、方案、影响范围或实现内容与实际 diff 一致；验证结论必须有证据，未验证内容不得写为通过。
3. 核对日期为用户时区的当前日期加 2 天且格式为 `M.DD`；核对 Gerrit URL、目标分支、Change/Patch Set 与真实推送结果一致，区分已上传评审和已合入。
4. 核对模板与项目补充字段同时保留、真实换行正常、无字面量 `\n`；正文回读必须与发布前核验的内容一致（允许 Jira 的等价渲染转义）。
5. 任一项失败时停止后续状态流转，报告具体缺失字段或冲突；修正必须遵守已有授权边界。未经回读确认格式合格，不得将 Jira 同步或整体交付报告为完成。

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
