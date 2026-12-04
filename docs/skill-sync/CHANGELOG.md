# Skill synchronization changelog

此文件只记录派生仓库对上游和本地适配的变更，按时间追加。

## 2026-10-15 - migration-baseline

- upstream: `7a68002fc24139fe4876c759c9e5a3ebff976ad4`
- adopted: 36 个上游 skill
- migrated: `ce-gerrit-reviewer`、`ce-gerrit-watcher`、`ce-notion`、`ce-sync-github-compound`、`ce-test-android-device`
- validation: manifest、41-skill inventory、frontmatter、bundled reference、marker pairing 和 `git diff --check` 通过；Bun gates 待依赖恢复后运行

## 2026-10-15 - derived-context-boundary-and-obsolete-mode-removal

- scope: all adapted upstream skills, `ce-sync-github-compound`, `ce-gerrit-reviewer`, `ce-gerrit-watcher`
- decision: keep upstream English and short Simplified Chinese `ce-local` entries; place project-specific details in the external `ford-monterey` context pack
- changes: replaced obsolete `skills-android` synchronization assumptions with derived-repository/context-pack semantics; refreshed `SYNC_STATE.json`; removed the obsolete reviewer/watcher mode, schema, scripts, and tests
- validation: Python syntax, JSON parsing, obsolete-mode keyword scan, and `git diff --check` passed; Bun gates remain pending environment verification

## 2026-10-15 - ce-code-review-android-reference-recovery

- scope: `ce-code-review`
- source: `/Users/richy/.agents/skills-repo/skills-android/ce-code-review`
- restored: Android review contract, Java style gate, Android/车机 risk checklist, reviewer routing constraints, repo-profile cache references and validator template
- preserved assets: `references/local/` and `scripts/local/` are now synchronization-preserved prefixes; Java checker and cache helper are self-contained in the skill
- validation: source/path scan and Python compilation passed; Bun gates remain pending because `bun` is unavailable in PATH

## 2026-10-15 - ce-commit-delivery-reference-recovery

- scope: `ce-commit`, `ce-commit-push-pr`
- source: `/Users/richy/.agents/skills-repo/skills-android/ce-commit` and `ce-commit-push-pr`
- restored: Android/Jira Task-Bugfix commit validation, AI attribution hook guidance, Gerrit `refs/for/*` delivery, Change/Patch Set verification, reviewer authorization, Jira comment/status templates and multiline comment verification
- boundary: project prefixes, Gerrit account, default reviewer, Jira URL and Signed-off-by moved to the external `ford-monterey` context pack
- validation: local reference/path scan, Python compilation, shell syntax and `git diff --check` passed; Bun gates remain pending because `bun` is unavailable in PATH

## 2026-10-15 - ce-commit-remove-aittributor

- scope: `ce-commit`
- decision: remove the migrated `aittributor` / `Co-authored-by` hook requirement; commits no longer install, inspect, amend, or validate an AI attribution hook
- retained: Jira, Task/Bugfix, Android device evidence, and local-only commit boundaries
- validation: current skill and local reference contain no `aittributor` or AI-attribution requirement; Bun gates remain pending because `bun` is unavailable in PATH

## 2026-10-15 - ce-feedback-sweep-reference-recovery

- scope: `ce-resolve-pr-feedback`, `ce-sweep`
- source: `/Users/richy/.agents/skills-repo/skills-android/ce-resolve-pr-feedback` and `ce-sweep`
- restored: Gerrit Patch Set/thread handling, Jira feedback boundaries, Android verification evidence, Jira Bug/Task dual-source sweep, cross-project raw JSON collection, baseline/delta generation, metrics rendering and collector regression cases
- boundary: Jira host, saved filters, terminal statuses and issue cap moved to `ford-monterey/context/jira/sweep-config.yaml`; generic skills contain no project-specific values
- validation: Python compilation, shell syntax, path/JSON checks, project-value scan and isolated collector/baseline/delta smoke test passed; Bun skill guards remain blocked because repository dependencies are not installed

## 2026-10-15 - ce-debug-android-reference-recovery

- scope: `ce-debug`
- source: `/Users/richy/.agents/skills-repo/skills-android/ce-debug`
- restored: Android non-Jira evidence rules, test ownership, repo-profile cache, device/log tracing and smart escalation boundaries
- delegated: Android Jira Bug, Crash, ANR, Reopen, customer and autotest diagnosis now calls the declared `jira-bug-analysis` context skill instead of duplicating its archive, timestamp, attachment, log/PID, module and report workflow
- boundary: Ford/Jira workflow and domain references remain in the declared `ford-monterey` context pack; generic plugin prose contains no project paths or accounts
- validation: pending Python/cache checks and Bun skill guards

## 2026-12-04 – stable 3.40.0

Integrated the complete official release at `fee989473c030702c76a8e3e9df69f06cf49fb85`. The derived tree contains 38 upstream skills and five local skills. The restored synchronization entry now selects stable releases and preserves their Git ancestry. `ce-help` routes Gerrit reviews, monitoring and device tests to the derived skills. `ce-retro` separates reusable Android lessons from product-specific context. Local guidance that would exceed a host prompt limit lives in the skill's own `references/local/android.md`; the entry point names when to read it.
