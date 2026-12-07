<!-- ce-local:start skill=ce-commit-push-pr id=android-workflow anchor=frontmatter-end lang=zh-CN -->
Android Gerrit 推送或 Jira 交付进入 Step 1 前必须读取 `references/local/gerrit-jira-delivery.md`，含 Java 的补丁先执行“Android Java 推送前检查”，并执行其中“AI 工具强制执行契约”及“发布前与回读后的强制校验”。提交消息和 Jira comment 的必填字段、顺序、固定句式及日期格式是强制交付门禁，不得自行改写或省略；未通过不得发布对应内容或报告交付完成。该文件还约束 Gerrit `refs/for/*`、Change/Patch Set、Jira comment/status、reviewer 和 Android 验证证据边界。不要把 GitHub PR、GitHub Actions 或 merge 操作当作 Gerrit 流程。
<!-- ce-local:end skill=ce-commit-push-pr id=android-workflow -->
