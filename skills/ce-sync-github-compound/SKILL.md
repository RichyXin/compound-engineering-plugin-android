---
name: ce-sync-github-compound
description: "Synchronize EveryInc Compound Engineering skills into this derived plugin while preserving local Android, Jira, Gerrit, Notion, and device adaptations."
argument-hint: "[sync|validate] [upstream checkout]"
---

# Derived Compound Engineering synchronization

`ce-sync-github-compound` owns the single-source workflow for this derived plugin. EveryInc's repository is the upstream English baseline. The current checkout's `skills/` directory is the only runtime source; the historical `skills-android` checkout is never loaded or modified by this skill.

## Stable releases

In the derived checkout, `bun run sync:upstream` reports the latest official stable tag and whether the current branch contains it. To select an offline source, pass `--upstream /path/to/official-checkout` at its tagged release. For an integration request, start from a clean branch and pass `--apply`. Review the full-repository Git merge, including CLI, manifests and tests. If it conflicts, reconcile both parents and stage the resolutions, then run `bun run sync:upstream -- --record`. The inventory records the tag, commit and local ownership.

Keep the stable English workflows and the derived Android routing. Check new skills against Jira triage, Gerrit delivery and device verification where those jobs apply. Read the short Simplified Chinese entry at the point of use. Keep longer local instructions in the skill's own references, and product-specific facts in the declared project context. Run the repository validation gates before committing the merge. Publishing the fork follows the caller's delivery scope.

<!-- ce-local:start skill=ce-sync-github-compound id=android-platform anchor=frontmatter-end lang=zh-CN -->
此技能维护派生仓库与官方正式版的同步。保留本地技能、适配块和独立的用户修改；项目业务知识留在项目上下文。
<!-- ce-local:end skill=ce-sync-github-compound id=android-platform -->
