# Unified skill source migration

本仓库是个人派生的 Compound Engineering skill 来源。EveryInc 仓库保持为 `upstream`，`skills/` 是唯一运行目录。

## 迁移基线

- 上游仓库：`https://github.com/EveryInc/compound-engineering-plugin.git`
- 基线提交：`7a68002fc24139fe4876c759c9e5a3ebff976ad4`
- 上游 skill：36 个
- Android/Jira/Gerrit/Notion 专用 skill：5 个
- 基线总数：41 个
- 旧 `/Users/richy/.agents/skills-repo/skills-android` 仅作为只读历史，不再是 Codex 运行来源。
- 2026-10-15 已将 `/Users/richy/.agents/skills` 下 41 个 CE 链接切换到本仓库；旧链接保存在 `/Users/richy/.agents/skill-link-history/2026-10-15-unified-source`。

新增本地适配使用 `ce-local` HTML 标记，并使用简体中文。上游英文正文保留在标记之外；同步程序按标记和 manifest 识别来源，不按语言猜测。

## 2026-10-15 适配边界修订

- 每个上游 skill 的 `SKILL.md` 只保留短的 `ce-local` 入口；较长的 Android、Jira、Gerrit、Notion 或设备说明应放在该 skill 自己的 `references/` 目录中。
- Ford、车型、具体仓库路径、业务模块、账号、Change 黑名单和团队流程统一位于 `$HOME/.agents/skills-repo/ford-monterey`，由 `CE_PROJECT_CONTEXT_DIR` 按需加载。
- `ce-gerrit-reviewer` 与 `ce-gerrit-watcher` 不再包含 已废弃的专用模式、schema、脚本或测试；该模式以后不属于运行契约。
- `skills/ce-sync-github-compound/SYNC_STATE.json` 不再把 `skills-android` 作为 preserve 路径；派生仓库的 `skills/` 是唯一运行树，旧目录只在历史迁移记录中出现。

## 回滚边界

同步程序先写入候选目录。检查失败时保留当前 `skills/` 不变；修复冲突后重新运行同步。不要删除旧 checkout。
