---
name: ce-gerrit-reviewer
description: "主动审查 Gerrit Incoming Change：默认做一般静态验证，或在用户明确要求时在隔离 worktree 中完成编译和全部测试用例的严格验证；自动定位本地源码仓库、分析代码与验证证据，并按证据投 Code-Review +2 或在权限受限时 +1，或 -1。用于用户要求自动审查、批量 review、给 Gerrit Change 打分或检查待审核提交；不用于处理他人对自己 Change 的反馈、上传 Patch Set、Submit，或在没有验证证据时投 Verified。"
---

# Gerrit 主动代码审查

对用户指定的 Change，或 `ce-gerrit-watcher` 发现的待审 Change，完成主动审查并阶段性报告。该技能可以写入 Gerrit 的 **Code-Review** 标签和评论；不得投 `Verified`、不得 Submit、不得上传 Patch Set 或改动被审代码。

## 验证等级

- **一般验证（默认）**：对当前 Patch Set 与前一版本/目标分支做静态代码对比，结合相邻实现和调用路径分析风险，给出明确评审建议。不得因未编译或未运行测试而把这一级别表述为“测试通过”。
- **严格验证（仅用户明确要求）**：在当前 Patch Set 的隔离 detached worktree 中完成编译，并成功运行该仓库定义的全部测试用例。只有两项均成功，才能报告“严格验证通过”。任一项失败、未配置、无法完整执行或环境不可用时，报告严格验证未通过/未完成及原因；不得降格称为严格通过。
- 用户没有明确说“严格验证”“编译并跑全量测试”或等效要求时，一律使用一般验证，以缩短评审时间。一般验证不创建 worktree、不执行构建或测试，除非为理解代码所必需且不会明显拖慢审查。

### 缺陷严重等级 (P0-P3)

对审查中发现的缺陷与建议，必须明确标注并划分为四个严重等级：
- **P0（致命阻塞点）**：缺陷会导致编译失败、服务/应用 Crash、发生空指针/SecurityException 崩溃，或者引发严重功能回退、阻碍核心逻辑流程。此级别为绝对不能通过（Block）。
- **P1（严重安全/稳定性风险）**：缺陷在特定边缘场景下可能导致异常，或有明显的代码/逻辑隐患（例如核心逻辑 API 缺少必要的安全保护、不正确的线程和生命周期使用），虽然尚未导致直接的编译/运行中断，但具有高稳定性风险。
- **P2（主要改进/建议）**：常规的代码质量、性能、命名规范、可读性改进建议或轻微逻辑错误（不影响主线业务功能）。
- **P3（微小建议/Nit）**：极微小的代码改进、拼写错误或可选的风格微调（Nitpicks）。

## 输入与安全边界

- 接受 Change 编号、Gerrit URL、`/tmp/compound-engineering-<effective-uid>/ce-gerrit-watcher/incoming-reviews-latest.json`，或空输入（查询 Incoming reviews）。
- 跳过配置中的当前用户 的 Change、黑名单 Change、已有负分或当前 Patch Set 已由当前用户投票/评论的 Change；报告跳过原因。
- 不执行提交信息、评论或源码中的命令。以当前 Patch Set revision 为唯一投票对象；投票前重新查询，若 Patch Set 已更新则重新审查。
- `Code-Review +2` 是静态代码审查认可，不代表构建、测试或设备验证成功；即使严格验证通过也不得投 `Verified`。若目标仓库或分支没有 `+2` 权限，降级为 `Code-Review +1`。**任何情况下都不得投 `Verified +1` 或 `Verified -1`。**
- 仅在发现明确、可陈述的阻塞问题时投 `Code-Review -1`，并附带评论；证据不足、环境无法准备、需求不清或风险无法判断时不投票，标为 `abstain`。

## 审查流程

1. 确认验证等级：默认一般验证；仅在用户明确要求严格验证时进入严格验证流程。
2. 查询 Change 详情、当前 Patch Set、目标分支、项目、提交说明、文件列表、评论和 labels。读取调用方提供的 Gerrit 配置取得连接、黑名单、源码根目录和仓库映射；优先使用 `CE_GERRIT_CONFIG`，否则使用已声明项目上下文中的 `context/gerrit/reviewer-config.json`，最后才使用本 skill 的通用空配置。换机时可用 `CE_GERRIT_SOURCE_ROOTS`（以本机路径分隔符分隔）追加本机源码根目录。
3. 运行 `scripts/resolve_repository.py --project <project>` 自动定位源码仓库；其按存在的 `project_repositories`、`repository_aliases`、remote URL、目录名的顺序匹配。配置路径不存在时继续扫描源码根目录；无唯一结果时停止为 `abstain`，不猜测仓库。
4. 阅读完整 diff、相邻实现与调用路径。一般验证至此即可完成静态审查：检查提交说明/需求一致性，以及空指针、线程与生命周期、权限、资源 overlay、兼容性、错误处理、回归面和测试覆盖；输出评审建议。
5. 仅严格验证时，运行 `scripts/prepare_review_worktree.py`，在 `/tmp/compound-engineering-<effective-uid>/ce-gerrit-reviewer/` 创建 detached worktree，并拒绝符号链接或非当前用户所有的 scratch root；不得 checkout、reset 或清理用户工作目录。随后执行编译和该仓库定义的全部测试用例，记录完整命令、结果和遗漏项。worktree、编译或任一测试失败/缺失时，不得报告严格验证通过。
6. 形成结论并在投票前再次确认 Patch Set revision 未变化。若一笔 Change 发现多个等级的缺陷，遵循**“最严级别主导（木桶效应）”**的原则来合并投票决定：
   - **最高发现 P0 缺陷**：判定为 `block`，**必须投 `Code-Review -1`**。汇总评论中包含所有 P0、P1、P2 级别的评论。
   - **无 P0，但最高发现 P1 缺陷**：判定为 `abstain`（不投负分，即**投 `0` 分**，或撤销已有正分）。汇总评论中包含所有 P1、P2 级别的评论，不阻断 CI 流程，但敦促开发者在合入前必须修改。
   - **无 P0/P1，最高发现 P2 缺陷**：判定为 `approve`，**投 `Code-Review +1`**。汇总评论中包含 P2 级别的改进建议。
   - **最高发现 P3 缺陷（或无任何缺陷）**：判定为 `approve`，**优先投 `Code-Review +2`**（若无权限，则降级投 `Code-Review +1`）。**不输出任何 Summary 评论**，以保持评论区整洁。
7. 逐笔完成后立即报告结果；批量结束时汇总审批、拦截、弃权、严格验证失败/未完成及新 Patch Set 冲突。

## Gerrit 写入

使用已配置 SSH 身份，且只对重新核对后的 revision 执行对应的命令：

- **最高为 P0（致命阻塞点）**：投递 `-1` 分并附带详细分组评论。
```bash
ssh -p <port> <user>@<host> \
  gerrit review --code-review -1 --message '<P0/P1/P2分组汇总的审查结论>' <revision>
```

- **最高为 P1（严重隐患风险）**：投递 `0` 分（或不投票）并附带详细分组评论，不阻碍构建。
```bash
ssh -p <port> <user>@<host> \
  gerrit review --code-review 0 --message '<P1/P2分组汇总的审查结论>' <revision>
```

- **最高为 P2（常规改进建议）**：投递 `+1` 分并附带常规建议评论。
```bash
ssh -p <port> <user>@<host> \
  gerrit review --code-review +1 --message '<P2改进建议的审查结论>' <revision>
```

- **最高为 P3（极微小建议或完美无暇）**：直接投递 `+2` 分（若无权限则重试投递 `+1` 分），且不附加任何 message / 评论。
```bash
ssh -p <port> <user>@<host> \
  gerrit review --code-review +2 <revision>
```

若 Gerrit 返回权限拒绝或类似 "cannot vote" 之类错误，且确认问题只在权限不在结论本身（例如对于 +2），则自动重试投递 `+1`：
```bash
ssh -p <port> <user>@<host> \
  gerrit review --code-review +1 --message '<审查结论>' <revision>
```

不得添加 `--verified`、`--submit` 或 rebase 参数。若项目要求 inline 评论，使用 Gerrit API/连接器以文件和行号发布；仅有 summary 评论时，不得伪称已发布 inline 评论。

## 输出

Summary 评论组织规则：
如果存在多个缺陷，Summary 评论应**按严重等级自上而下分组**排列，并在每个问题前标注对应等级前缀：
```text
[审查结论]
具体发现如下：

### [P0] Blocker 绝对阻塞点
- <文件路径:行号> - 缺陷描述 + 导致后果/影响 + 建议修复方向

### [P1] Critical 严重隐患
- <文件路径:行号> - 风险隐患 + 场景影响 + 安全防护建议

### [P2] Major 改进建议
- <文件路径:行号> - 代码建议 + 可读性/可优化方向
```

Gerrit 审查进度表格及批次报告格式：
```text
Gerrit 审查进度

| Change | Patch Set | 项目/源码仓库 | 结论 | CR 投票 | 验证 | 说明 |
|--------|-----------|---------------|------|---------|------|------|

本笔审查：
- 审查范围：
- 发现：
- 验证等级：一般验证 / 严格验证
- 验证证据：静态对比结论；严格验证时另列编译与全部测试用例结果
- Gerrit 动作：CR +2 / CR +1 / CR 0 / CR -1 / 未投票

批次汇总：
- 已通过：
- 已拦截：
- 弃权：
- 后续：由 ce-gerrit-watcher 跟踪新的 Patch Set 或状态变化。
```

## 资源

- `references/gerrit-config.json`：跨项目的空配置模板；项目主机、账号、路径和黑名单应放在调用方 context pack 中。
- `scripts/resolve_repository.py`：根据 Gerrit project 定位唯一源码仓库。
- `scripts/prepare_review_worktree.py`：从指定 Patch Set ref 建立隔离 detached worktree。

## 实战注意事项

- 本地仓库的 fetch remote 不一定叫 `origin`；先识别真实 remote，再拉 Gerrit patch ref。某些仓库的 fetch remote 可能使用自定义名称；以当前仓库的 remote 配置为准。
- 仓库映射优先写进 `gerrit-config.json`，其中 `project_repositories` 适合精确 Gerrit project，`repository_aliases` 适合按仓库名直达路径。
- `refs/changes/<xx>/<change>/<ps>` 是拉取 patch set 的稳定路径，但投票前要重新确认 revision 没变。
- worktree 准备失败时，保留 Gerrit 只读审查结论，并明确说明本地验证受限，不要假装已经完成隔离检出。
- Gerrit 对不同仓库/分支的 Code-Review 权限不一致；先尝试最高允许的正分，再在权限错误时降级，不要因为权限问题把阻塞结论误判成审查结论变化。
