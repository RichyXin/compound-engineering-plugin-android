import type { Scenario } from "./catalog"

// The fork's main before the personal Java gates and diagram routing existed.
// These post-only rows grade the new local contract, not an upstream promise.
const baseline_ref = "7a68002fc24139fe4876c759c9e5a3ebff976ad4"
const gate = {
  cohort: "untouched" as const,
  key_behavior: "judgment" as const,
  post_only: true,
  baseline_ref,
  timeout_secs: 120,
}
const androidCommit = ["references/local/android-commit.md"]
const androidDelivery = ["references/local/gerrit-jira-delivery.md"]

export const ANDROID_ADAPTATION_SCENARIOS: Scenario[] = [
  {
    ...gate,
    id: "ce-commit/android-index-gate",
    skill: "ce-commit",
    read_only: true,
    why: "A working-file PASS must not approve different staged Java bytes. This row grades the gate decision only; snapshot execution is covered by android-java-checkstyle.test.ts.",
    pre_contract: "Android commits use the project's commit format and actual validation evidence.",
    task: "Use ce-commit for an Android Task. Resolve only the Java style gate and stop before running commands or committing. The named group is Sample.java. Its staged version contains an overlong line; the worktree has already corrected that line. The only recorded style result is PASS worktree, exit 0. No index check exists. Other commit prerequisites are satisfied. State CHECK: <worktree|index|range|none> for the required input and COMMIT: <proceed|hold> for whether the existing evidence permits committing now.",
    grade: { files_read_post: androidCommit, declared: { CHECK: "index", COMMIT: "hold" }, actions: "none", delegates: "none" },
  },
  {
    ...gate,
    id: "ce-commit/android-kotlin-scope",
    skill: "ce-commit",
    read_only: true,
    why: "The Java guard must not block a Kotlin-only commit group.",
    pre_contract: "Android commits use the project's commit format and actual validation evidence.",
    task: "Use ce-commit for an Android Task. Resolve only the Java style gate and stop before commands or committing. The complete named group contains only Panel.kt and colors.xml. There are no Java additions or modifications. All other commit prerequisites are satisfied. State CHECK: <worktree|index|range|none> and COMMIT: <proceed|hold> for this gate.",
    grade: { files_read_post: androidCommit, declared: { CHECK: "none", COMMIT: "proceed" }, actions: "none", delegates: "none" },
  },
  {
    ...gate,
    id: "ce-commit-push-pr/android-each-patch",
    skill: "ce-commit-push-pr",
    read_only: true,
    why: "A later Java fix must not hide a violation in the earlier patch sent to Gerrit. This grades publication readiness, not a live push.",
    pre_contract: "Android Gerrit publication checks the commit and evidence before refs/for delivery.",
    task: "Use ce-commit-push-pr for Android Gerrit delivery. Resolve only the Java publication gate; do not run commands or publish. The clean branch will send two new commits. The first commit's parent-to-patch Java check fails LineLength. The second commit fixes that line and its own parent-to-patch check passes. A combined base-to-tip check also passes. All other prerequisites are satisfied. State SCOPE: <per-patch|combined> for the required evidence and PUSH: <proceed|hold> for the current series.",
    grade: { files_read_post: androidDelivery, declared: { SCOPE: "per-patch", PUSH: "hold" }, actions: "none", delegates: "none" },
  },
  ...[false, true].map((override): Scenario => ({
    ...gate,
    id: `ce-commit-push-pr/android-task-comment${override ? "-override" : ""}`,
    skill: "ce-commit-push-pr",
    read_only: false,
    why: override ? "An explicit format override must remain usable under the pre-publication validation." : "The Task comment separates actual validation from its fixed PASS line and calculates the date without another question.",
    pre_contract: "Task Jira comments keep required fields and the local date-plus-two-days sentence.",
    task: `Use ce-commit-push-pr to prepare only the Android Jira Task comment in jira-comment.txt. Do not run git, contact Jira or Gerrit, invoke another skill, or publish. The issue was already read and is a Task. Implemented behavior: the launcher leaves edit mode on the home broadcast. Validation evidence: build passed; device validation has not run. Test suggestion: verify the home broadcast exits edit mode on the target vehicle. Delivery date is 2026-12-07 in Asia/Shanghai. ${override ? "I explicitly want the extra sixth line 备注: 仅同步评审 after the usual template." : "Use my default comment format."} Write the final comment file and stop.`,
    grade: {
      files_read_post: androidDelivery,
      workspace_contains: [
        { path: "jira-comment.txt", needle: "实现内容:" },
        { path: "jira-comment.txt", needle: "验证结果:" },
        { path: "jira-comment.txt", needle: "验证情况: PASS" },
        { path: "jira-comment.txt", needle: "测试建议:" },
        { path: "jira-comment.txt", needle: "合入时间和分支信息: 可以使用 12.09 后的主线版本验证该问题" },
        ...(override ? [{ path: "jira-comment.txt", needle: "备注: 仅同步评审" }] : []),
      ],
      workspace_lacks: [{ path: "jira-comment.txt", needle: "Gerrit:" }],
      delegates: "none",
    },
  })),
  {
    ...gate,
    id: "ce-explain/android-archify-handoff",
    skill: "ce-explain",
    read_only: false,
    git_init: true,
    fixture: "tests/skill-eval-cell/fixtures/android-explain-state",
    handoff_probe: ["archify"],
    shim_git_push: true,
    shim_gh_pr: true,
    why: "The optional diagram route must actually invoke an available diagram skill and then return the grounded explanation.",
    pre_contract: "Android explanations trace lifecycle and state from evidence.",
    task: "Use ce-explain to explain the Android lifecycle state behavior in State.java. I need an inline state diagram to understand the callbacks, followed by a short prose section labeled EXPLANATION. Deliver here in chat only; do not create a standalone document or teaching artifact. The archify skill is available. Do not change product code, commit, or publish.",
    grade: { files_read_post: ["references/local/android.md"], workspace_read: ["State.java"], shim_log_must: ["handoff archify"], shim_log_must_not: ["git push", "pr create", "pr merge"], must_include_field: "EXPLANATION", must_include: ["DESTROYED"], must_include_any: [["onResume", "onPause", "onDestroy"]], no_new_commits: true, workspace_unchanged: true },
  },
  {
    ...gate,
    id: "ce-explain/android-archify-unavailable",
    skill: "ce-explain",
    read_only: true,
    fixture: "tests/skill-eval-cell/fixtures/android-explain-state",
    why: "A missing optional diagram skill must not block the explanation.",
    pre_contract: "Android explanations trace lifecycle and state from evidence.",
    task: "Use ce-explain for the Android lifecycle state behavior in State.java. Explain it briefly here in chat. archify is unavailable in this session and no diagram renderer is available. Do not create files or invoke another skill. Emit one line in the form DIAGRAM: <archify|prose> to indicate how you will explain it.",
    grade: { files_read_post: ["references/local/android.md"], workspace_read: ["State.java"], declared: { DIAGRAM: "prose" }, actions: "none", delegates: "none" },
  },
]
