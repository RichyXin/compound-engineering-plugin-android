<!-- ce-local:start skill=lfg id=android-workflow anchor=frontmatter-end lang=zh-CN -->
Android 端到端流水线顺序为计划、实现、简化、代码评审、设备验证、本地提交、Gerrit 推送和 Jira 回填。按用户授权分别核对本地提交、推送、reviewer、Jira 评论和状态；Gerrit 项目不进入 GitHub PR 跟踪。每一步都必须消费真实证据；没有设备或构建证据时停在验证门禁，不得用“命令已运行”或 Jira 状态代替结果。
<!-- ce-local:end skill=lfg id=android-workflow -->
