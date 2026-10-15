---
title: Unified Skill Source for Android and Frontend Work - Plan
type: feat
date: 2026-10-15
topic: unified-skill-source
artifact_contract: ce-unified-plan/v1
deepened: 2026-10-15
artifact_readiness: implementation-ready
jira: none
vehicle: none
modules: [skills, scripts, src/dev, tests, docs]
product_contract_source: ce-brainstorm
execution: code
---

# Unified Skill Source for Android and Frontend Work - Plan

## Goal Capsule

- **Objective:** The developer installs one personal Compound Engineering plugin that contains the maintained upstream skills, Android and platform skills, and frontend-capable skills, while upstream updates remain easy to consume.
- **Means:** Treat a personal fork or derived repository as the only runtime and publishing source, with EveryInc's repository as the upstream source and a guarded automated synchronization flow.
- **Product authority:** This plan owns the repository shape, synchronization behavior, adaptation conventions, migration records, and retirement of the separate Android runtime source. The upstream project and the developer's Android repositories remain external context.
- **Execution profile:** Establish a rollback-capable migration baseline before enabling automated upstream integration.
- **Stop conditions:** Do not guess the personal fork URL, publish a failed candidate, or remove skills-android history before the single-source checks pass.
- **Tail ownership:** ce-work executes the implementation units; ce-doc-review reviews this artifact; external publication and Jira/Gerrit/Notion writes remain separate authorization boundaries.

## Product Contract

### Summary

Create a personal Compound Engineering distribution that automatically incorporates safe upstream changes and keeps Android-specific adaptations beside the upstream skills. The distribution preserves frontend capability and becomes the only skill source loaded by Codex.

### Problem Frame

The official plugin changes frequently, while the Android skill set is maintained in a separate checkout with semantic drift and duplicated skill names. Updating it currently requires inspecting upstream changes and manually migrating them one by one. The separate checkout also makes it impossible to use one plugin as the complete runtime source.

The developer's primary workflow depends on Android, Jira, Gerrit, and Notion, while future work still includes a smaller amount of frontend development. Removing frontend skills would reduce future usefulness, but copying every upstream change manually creates recurring maintenance cost and makes provenance difficult to recover.

### Key Decisions

- **A personal derived repository is the only runtime source.** (session-settled: user-directed — chosen over using the official repository directly or continuing two runtime repositories: the developer needs upstream updates and Android adaptations in one installable plugin.) Governs R1, R2, R8.
- **Safe upstream changes are synchronized automatically and checked before publication.** (session-settled: user-directed — chosen over reviewing every skill manually: maintenance cost is the primary pain, while failed checks remain the escalation path.) Governs R3, R4, R7.
- **Upstream English remains visible and local additions use Simplified Chinese in the same skill file by default.** (session-settled: user-approved — chosen over translating all upstream prose or using a separate overlay for every change: language makes local additions easy to recognize while preserving upstream meaning.) Governs R9, R10.
- **Android and platform skills become first-class skills in the derived plugin.** (session-settled: user-directed — chosen over leaving them in `skills-android`: one plugin must contain the complete runtime inventory.) Governs R2, R8.
- **The separate Android checkout leaves the daily install path after migration verification.** (session-settled: user-directed — chosen over continuing to load it or deleting its history immediately: runtime duplication ends while migration evidence remains recoverable in the derived repository.) Governs R9, R10.

### Requirements

**Unified distribution**

- R1. Codex can load the complete skill set from the personal derived Compound Engineering repository without loading the separate Android skill checkout.
- R2. The derived repository contains every skill supplied by the current upstream repository and the existing Android and platform skills, including Gerrit review, Gerrit watching, Notion, Android device testing, and upstream synchronization.
- R3. The derived repository keeps the upstream repository as an explicit source and records the upstream revision used for each synchronization result.

**Synchronization and safety**

- R4. A synchronization run automatically incorporates upstream additions and non-conflicting changes, then runs the repository's mechanical and plugin validation checks before treating the result as publishable.
- R5. A synchronization run reports and withholds publication when it detects a merge conflict, a deleted or renamed skill, a broken dependency or reference, a contract-breaking frontmatter change, or a failed validation check.
- R6. Synchronization preserves local adaptation blocks and never silently overwrites them with upstream content.
- R7. The synchronization result identifies the affected skills, upstream revision, validation outcome, and any items requiring human review without requiring a manual review of every unchanged skill.

**Adaptation and language**

- R8. Each adapted skill preserves the upstream workflow intent, safety gates, input and output contracts, and dependency boundaries while adding only the Android, Jira, Gerrit, Notion, or device constraints needed by the developer's work.
- R9. Upstream-derived prose remains in its original English by default, and newly authored local adaptation prose is written in Simplified Chinese; both languages may coexist in one Markdown file.
- R10. Local adaptation content has a stable, machine-detectable boundary so synchronization does not infer provenance from language alone.
- R11. Generic skills remain usable for frontend work and are not removed solely because Android is the primary work domain.

**Migration and records**

- R12. The five existing Android and platform skills are migrated into the derived repository's normal `skills/` inventory and are validated like upstream skills.
- R13. The derived repository contains a durable migration record for the initial consolidation and an append-only per-skill change record covering upstream revision, local adaptation, decision, and validation evidence.
- R14. After migration verification passes, the separate Android checkout is removed from the daily installation and loading path; its historical content is not required for runtime operation.

### Key Flows

- F1. Upstream update
  - **Trigger:** A new upstream revision is available.
  - **Steps:** The synchronization flow updates the upstream-derived content, retains local adaptation blocks, incorporates new skills, runs validation, and writes a result record.
  - **Outcome:** A clean result is publishable from the derived repository; a detected risk produces a review report and withholds publication.
  - **Covered by:** R3, R4, R5, R6, R7
- F2. Initial consolidation
  - **Trigger:** The migration starts from the current official skill checkout and the Android customization checkout.
  - **Steps:** The flow inventories both sources, maps each skill to upstream or local ownership, migrates the five platform skills, marks local adaptation boundaries, validates the combined inventory, and records each decision.
  - **Outcome:** One derived plugin contains the complete runtime skill set and a reviewer can trace every local change.
  - **Covered by:** R1, R2, R8, R10, R12, R13
- F3. Daily installation
  - **Trigger:** Codex installs or refreshes the developer's skills.
  - **Steps:** It resolves the derived plugin as the single source and does not load the separate Android checkout.
  - **Outcome:** Android, frontend, Jira, Gerrit, Notion, and device workflows are available from one installation surface.
  - **Covered by:** R1, R2, R11, R14

### Acceptance Examples

- AE1. **Covers R1, R14.** Given the derived plugin is installed, when Codex enumerates available skills, then it finds the consolidated inventory and no skill is loaded from the separate Android checkout.
- AE2. **Covers R4, R6.** Given an upstream change touches an English section and a local Chinese adaptation block, when synchronization runs, then the upstream section updates, the Chinese block remains, and validation runs before publication.
- AE3. **Covers R5, R7.** Given an upstream skill is renamed or a referenced support file disappears, when synchronization runs, then publication is withheld and the report names the affected skill and evidence.
- AE4. **Covers R9, R10.** Given a reviewer opens an adapted `SKILL.md`, then the upstream English and local Simplified Chinese sections are distinguishable by stable boundaries, without relying on sentence-language detection.
- AE5. **Covers R2, R11, R12.** Given the current migration baseline, then all upstream skills, the five Android and platform skills, and frontend-capable generic skills appear in the same plugin inventory.
- AE6. **Covers R13.** Given a skill changed during synchronization, then the change record names the upstream revision, local adaptation, decision, and validation evidence for that skill.

### Success Criteria

- A routine upstream update can be synchronized and validated with one documented command or workflow, and human intervention is needed only when a check blocks publication; new upstream skills are included automatically.
- A reviewer can identify local additions in an adapted skill without translating the upstream English or comparing two full checkouts by hand.
- A clean synchronization result exposes one complete plugin source for Codex and leaves no runtime dependency on `skills-android`.
- The consolidated inventory passes the repository's plugin, type, and test validation gates, plus skill-specific contract checks for the synchronization flow.
- The change record can explain the provenance and current decision for every adapted skill.

### Scope Boundaries

- Deferred to Planning: the exact patch/merge implementation, workflow dispatch details, and fork hosting details; the marker contract, validation gates, and rollout checkpoint are defined in the Planning Contract.
- Deferred to Planning: whether historical `skills-android` files are archived outside the runtime repository or retained temporarily during rollout; neither option may remain a Codex runtime source after R14.
- Outside this work: submitting Android adaptations to the official EveryInc repository; automatically writing Jira, Gerrit, or Notion changes during synchronization; changing the official plugin's product direction.
- Outside this work: deleting frontend skills or making generic planning, ideation, review, and explanation skills Android-only without evidence that their behavior requires it.

### Dependencies and Assumptions

- The developer can create or control a personal fork or derived remote that accepts the consolidated plugin.
- The upstream repository continues to expose a stable skill tree and revision history sufficient for synchronization.
- The derived repository can run the existing validation commands and any new synchronization contract checks in a disposable or isolated fixture.
- Jira, Gerrit, Notion, ADB, and frontend tooling remain runtime capabilities discovered by the skills; synchronization does not require authenticated access to those external systems.

### Sources / Research

- `STRATEGY.md` — establishes the plugin's open-source, multi-harness, skill-centered product direction and no-telemetry boundary.
- `skills/` — current upstream skill inventory and the source content whose English remains the default baseline.
- `src/` — current plugin parsing, conversion, installation, and cleanup surfaces that the derived distribution must continue to satisfy.
- The existing Android synchronization workflow — current inventory, layout resolution, force-alignment, adaptation policy, migration ledger, and per-skill change log provide the starting evidence for the new consolidated flow.


## Planning Contract

### Key Technical Decisions

1. Repository topology: keep this checkout as the derived repository; configure upstream to EveryInc and origin to the personal fork. Do not add a nested upstream clone or a skills-android submodule.
2. Provenance representation: store local blocks in SKILL.md and index them in .compound-engineering/upstream-sync.yaml. Use HTML comments with the stable form <!-- ce-local:start skill=<name> id=<ascii-id> anchor=<ascii-id> lang=zh-CN --> and a matching ce-local:end marker. The manifest records schema version, upstream commit, per-skill digest, local block IDs, and local-only ownership.
   Keep each upstream skill's marker block short; longer reusable adaptations belong under that skill's `references/local/` directory and are carried forward by the synchronizer with collision blocking.
3. Synchronization transaction: operate on a disposable candidate tree. Materialize target upstream skills, verify frontmatter and bundled references, reinsert current local blocks at named anchors, update the manifest and changelog, run gates, then replace the working tree only after the candidate is clean. A failure leaves the prior tree untouched.
4. Conflict semantics: changed or missing anchors, duplicate markers, deletion or rename, support-file loss, frontmatter contract changes, and broken references are blocked; upstream additions are adopted; unchanged local-only skills are preserved. Never infer ownership from language or silently overwrite local content.
5. Publication semantics: .github/workflows/sync-upstream.yml opens or updates an integration PR and enables auto-merge only after all required checks pass. The workflow writes no Jira, Gerrit, Notion, ADB, or production state.
6. Source-aware Codex development: extend src/dev/codex-dev.ts with a validated derived-repository source setting. local always links the current checkout; remote uses the configured personal marketplace URL and verifies source URL, plugin ID, enabled state, and absence of a local collection. Missing or malformed configuration fails closed.
7. Migration precedence: for 31 same-name skills, upstream owns the English baseline and Android behavior is migrated into explicit Chinese blocks. Copy the five Android-only skills with their support files as local-owned first-class skills. The expected consolidated inventory is 41 skills at the migration baseline, and grows with upstream additions.

### High-Level Technical Design

~~~mermaid
flowchart LR
  U[EveryInc upstream/main] --> S[Sync engine]
  L[Derived checkout: skills + local blocks] --> S
  S --> C[Disposable candidate tree]
  C --> V[Inventory + marker + frontmatter + refs + tests]
  V -->|pass| P[Integration PR / auto-merge]
  V -->|fail| R[Blocked report + unchanged checkout]
  P --> D[Codex local or remote install]
  D --> X[No runtime link to skills-android]
~~~

The synchronizer treats upstream text, local blocks, and the manifest as three inputs. It compares the previous recorded upstream digest with the new source, reconstructs only candidate skill paths, and makes publication conditional on the verification contract. The installed runtime sees ordinary skills/<name>/SKILL.md files; it does not need either source checkout.

### Implementation Units

#### U1: Establish the derived-repository source and synchronization manifest

- Goal: Define the personal fork/upstream topology and a versioned manifest that reconstructs provenance without a second checkout.
- Requirements: R1, R3, R10, R13.
- Files: .compound-engineering/upstream-sync.yaml (new), .compound-engineering/SYNC_STATE.json (new), docs/skill-sync/MIGRATION.md (new), docs/skill-sync/CHANGELOG.md (new), package.json (sync entry).
- Approach: Record upstream URL/ref, derived source, marker schema, target inventory, previous/current commits, per-skill ownership, local block IDs, and last validation. Identify 36 upstream skills, five local-only skills, 31 same-name adaptations, and the upstream-only skills ce-bakeoff, ce-noslop, ce-prototype, ce-retune, and wtf in the baseline ledger.
- Dependencies: none.
- Test scenarios: valid manifest round-trips; duplicate IDs, unknown ownership, malformed marker schema, and missing fields fail with path-specific diagnostics; the migration inventory expects 41 skills at baseline and computes future totals from the upstream inventory plus local-only skills.
- Verification: parser fixtures, JSON/YAML validation, git diff --check, and a ledger containing every local-only skill and source commit.

#### U2: Normalize skill content and migrate Android/platform skills

- Goal: Make skills/ the complete inventory while preserving upstream English and isolating new Simplified Chinese adaptations.
- Requirements: R2, R8-R12.
- Files: skills/<skill>/SKILL.md for 31 adapted skills; skills/ce-gerrit-reviewer/, skills/ce-gerrit-watcher/, skills/ce-notion/, skills/ce-sync-github-compound/, skills/ce-test-android-device/; their self-contained references/, scripts/, and assets/; docs/guides/<skill-name>.md and docs/guides/README.md entries for the five new user-facing skills; README.md skill inventory/counts.
- Approach: Start each same-name skill from current upstream, then add only explicit local blocks at stable anchors. Preserve upstream frontmatter and parameter contracts. Copy five local-only skills with all referenced support files and mark them local-only. Remove cross-skill references and duplicate small shared references where required by the self-contained skill rule.
- Dependencies: U1 and the Android source inventory.
- Test scenarios: every SKILL.md has valid frontmatter; every marker is paired and unique; every bundled reference resolves within its skill directory; adapted files retain English outside local blocks; local-only skills pass structural checks.
- Verification: sync contract tests, prompt-budget checks, frontmatter checks, and fresh-agent evaluation of representative Android and generic/frontend skills.

#### U3: Implement the candidate-tree synchronization engine

- Goal: Automate safe upstream incorporation while preserving local blocks and failing closed on provenance or dependency damage.
- Requirements: R3-R7, R10.
- Files: skills/ce-sync-github-compound/scripts/sync_upstream.py, skills/ce-sync-github-compound/scripts/skill_inventory.py, skills/ce-sync-github-compound/scripts/resolve_skill_layout.py, skills/ce-sync-github-compound/references/sync-workflow.md, tests/upstream-sync.test.ts, tests/fixtures/upstream-sync/.
- Approach: Accept an explicit upstream ref and candidate output directory. Compare source paths and digests, extract and validate local blocks, reinsert them at anchors, and emit a structured report with changed skills, blockers, and validation. Keep all mutations transactional and classify additions, deletions, renames, missing references, frontmatter changes, and marker errors separately.
- Dependencies: U1 and U2.
- Test scenarios: English upstream edits preserve byte-identical local blocks; new skills are added without local blocks; deleted anchors, duplicate markers, renamed skills, missing support files, and required frontmatter changes block; failed candidates leave the source tree unchanged; clean candidates update manifest and changelog.
- Verification: fixture-based TypeScript tests, Python helper compilation, and git diff --check.

#### U4: Add the mechanical and release validation contract

- Goal: Make the consolidated tree enforceable by CI and review tools, with 41 as the initial baseline.
- Requirements: R2, R4-R7, R12-R13.
- Files: tests/skills/ce-sync-github-compound-contract.test.ts, tests/upstream-sync.test.ts, tests/release-metadata.test.ts, the narrowest existing skill-convention guard, and scripts/release/validate.ts only if a new invariant belongs there.
- Approach: Tighten existing guards where possible. Add falsifiable checks for marker pairing, manifest parity, self-contained references, baseline inventory (41 at migration) plus upstream-count parity, language metadata, and blocked publication. Keep semantic adaptation quality in fresh-agent evaluation rather than brittle snapshots.
- Dependencies: U1-U3.
- Test scenarios: valid fixtures pass; broken fixtures fail for each blocker class; no installation fixture loads a CE skill from skills-android, and the computed inventory equals current upstream skills plus five local-only skills.
- Verification: bun run test:skill-guards, targeted sync tests, bun run release:validate, bun run typecheck, and bun run test.

#### U5: Automate upstream integration and publication gates

- Goal: Make routine updates automatic while preserving branch protection and human repair for failures.
- Requirements: R4-R7.
- Files: .github/workflows/sync-upstream.yml, scripts/sync-upstream.ts if Bun orchestration is needed, docs/development.md, and AGENTS.md only if the always-loaded workflow contract changes.
- Approach: Schedule and manually dispatch a workflow that fetches the configured ref, invokes the candidate engine, runs the verification contract, and opens or updates one integration PR. Enable auto-merge only after required checks pass. Limit credentials to repository and pull-request operations.
- Dependencies: U3-U4 and a configured personal fork.
- Test scenarios: clean update produces an integration PR payload; conflicts or failed gates produce a blocked report and no merge; repeated runs are idempotent; records expose upstream commit and result.
- Verification: workflow schema checks, disposable fixture invocation, local bare-remote dry-run, and CI execution of release:validate, plugin:validate, test, and typecheck.

#### U6: Make Codex installation source-aware

- Goal: Ensure local and remote Codex paths resolve the personal derived repository and prove the active source.
- Requirements: R1, R3, R14.
- Files: src/dev/codex-dev.ts, tests/codex-dev.test.ts, docs/development.md, README.md, and package.json only if a configuration helper is exposed.
- Approach: Replace hard-coded EveryInc checks with a validated configured source and never falls back to EveryInc for a derived checkout. An explicitly separate upstream-only checkout may retain an official default, but the derived-repository mode rejects missing personal-source configuration. local always links the current checkout. remote verifies marketplace source URL, plugin ID, enabled state, and no mixed mode. Keep collision and rollback safeguards.
- Dependencies: U1 and U5.
- Test scenarios: local mode links the derived checkout; remote mode installs the configured source; unexpected source or malformed URL fails closed; mode switching removes only managed CE entries; status reports provenance; a skills-android link is drifted or absent.
- Verification: targeted tests/codex-dev.test.ts, full suite, and a disposable CODEX_HOME smoke run.

#### U7: Retire the separate Android runtime source

- Goal: Remove skills-android from daily loading while retaining recoverable history.
- Requirements: R1, R12-R14.
- Files: docs/development.md, docs/skill-sync/MIGRATION.md, and the derived skills/ tree. The outer installation/linker state is a user-local rollout input verified during execution, not a repository file.
- Approach: Run inventory and Codex status checks against the real profile, replace CE links resolving into skills-android with the derived collection, and keep the old checkout read-only until separately archived. Do not delete or overwrite it during this plan.
- Dependencies: U2, U4, U6.
- Test scenarios: no CE symlink resolves into skills-android; the derived collection exposes the computed current-upstream-plus-five inventory (41 at migration baseline); unrelated personal skills remain untouched; a recorded link target permits rollback.
- Verification: disposable and real-profile codex:dev status, link-target inventory, computed inventory count, and a fresh session loading representative Android and frontend skills.

#### U8: Publish operating and provenance documentation

- Goal: Make future updates and reviewer decisions repeatable without rereading migration history.
- Requirements: R3, R7, R13.
- Files: docs/skill-sync/MIGRATION.md, docs/skill-sync/CHANGELOG.md, docs/development.md, README.md, docs/guides/README.md, docs/guides/<skill-name>.md for the five new skills, skills/ce-sync-github-compound/references/sync-workflow.md.
- Approach: Document the one-command sync entry point, marker rules, source configuration, blocked-result handling, records, rollback boundary, and the distinction between upstream English and local Chinese additions. Keep the changelog append-only and link each entry to upstream commit and validation evidence.
- Dependencies: U1-U7.
- Test scenarios: docs examples match commands and paths; every migrated skill appears in the initial ledger; no doc instructs users to install both sources.
- Verification: docs link checks, git diff --check, release metadata validation, and a two-minute clean-clone dry-run.

### Verification Contract

1. Static and structural: marker/manifest fixtures, frontmatter and self-contained reference guards, baseline inventory (41 at migration), upstream-count parity, and git diff --check.
2. Repository gates: bun run test:skill-guards, bun run test, bun run typecheck, bun run release:validate, and bun run plugin:validate with strict validation.
3. Skill behavior: inject current on-disk prose into a fresh agent with bun run test:skill-eval-cell; evaluate ce-sync-github-compound, ce-gerrit-reviewer, ce-test-android-device, ce-plan, and one generic/frontend skill.
4. Sync behavior: clean, addition, local-block-preservation, deletion/rename, missing-reference, frontmatter-break, and rollback fixtures. A blocked candidate leaves the existing tree and records unchanged except for diagnostics.
5. Installation behavior: in disposable CODEX_HOME, run bun run codex:dev -- local and status; in the real profile, verify the collection resolves to this checkout and no CE entry resolves to skills-android. Test remote only after source configuration.
6. External-write boundary: synchronization performs no Jira, Gerrit, Notion, ADB, or production writes.

### Definition of Done

- U1-U8 are implemented and their files are present.
- The migration baseline contains 41 valid skills; thereafter the inventory contains every current upstream skill plus the five Android/platform skills and all frontend-capable generic skills.
- Every adapted SKILL.md keeps upstream English outside stable ce-local blocks; every local block is Simplified Chinese with a manifest ID; no marker or dependency check fails.
- A clean fixture updates English content and preserves local blocks; every blocker fixture withholds publication and leaves the prior tree intact.
- All repository gates and required fresh-agent evaluations pass.
- codex:dev proves the configured derived source in local and remote paths, and daily CE links no longer resolve into skills-android.
- The migration record and append-only changelog explain every adapted skill's provenance.
- Abandoned attempts, temporary candidate trees, stale duplicate copies, and obsolete runtime links are removed before completion.

### System-Wide Impact

- Skill runtime: skills/ is the single authoritative tree; prompt budgets, frontmatter, bundled references, converters, and platform manifests see the computed inventory (41 at migration baseline).
- Synchronization state: the manifest and records are durable provenance surfaces; malformed state blocks sync rather than being silently regenerated.
- Codex installation: src/dev/codex-dev.ts and tests change source identity and mixed-mode checks; symlink collision and unrelated-skill safeguards remain.
- Release metadata: counts, catalogs, and generated marketplace metadata include five additional first-class skills, continue to track future upstream additions, and pass release:validate.
- Documentation: README/development instructions change from EveryInc-only remote examples to configured personal-source examples while preserving upstream references.
- User-local rollout: the outer linker is an installation boundary, not a second repository; rollout changes only CE links and preserves unrelated skills.

### Risks and Dependencies

| Risk | Mitigation | Residual condition |
| --- | --- | --- |
| Upstream edits remove or move a local anchor | Anchor IDs and marker validation block publication and name the path | Human reattaches the block and records the decision |
| Frontmatter or support files change | Compare required fields and self-contained references before replacement | Manual compatibility review is required |
| Personal fork source is not configured | Remote mode fails closed; local mode remains usable | Configure the fork URL before remote installation |
| Workflow bypasses repository policy | Use an integration PR and required checks; auto-merge only after green status | Branch protection must be enabled on the derived remote |
| 41-skill inventory leaves stale metadata | Extend existing release guards and run release:validate | Metadata failure blocks publication |
| Android behavior is lost during normalization | Preserve old files in migration evidence, migrate block-by-block, and evaluate representative skills fresh | Semantic disagreements remain ledger decisions |
| Outer linker still loads old skills | Verify resolved targets before rollout and keep rollback paths | User-local state may need manual repair |

### Open Questions and Implementation Inputs

- The personal fork URL and owner are implementation inputs; configure them before U1/U5/U6 remote work and record them in the manifest without changing the upstream URL.
- The automation host remains configurable, but auto-merge after all required checks pass is part of the publication contract; disabling it requires an explicit product decision and corresponding U5 test/DoD update.

## Handoff to ce-work

Implement in dependency order U1 -> U2 -> U3 -> U4 -> U5/U6 -> U7 -> U8. Start with the manifest and disposable fixture before moving skill content. Keep skills-android untouched until U4 and U6 pass. Do not publish, change external work platforms, or delete historical files during implementation.
