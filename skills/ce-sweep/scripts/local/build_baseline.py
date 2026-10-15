#!/usr/bin/env python3
"""Build ce-sweep's first-run artifacts from complete collector outputs."""
from __future__ import annotations

import argparse
import json
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

import yaml
from render_metrics import render_metrics, render_requirements


def markdown_cell(value):
    return str(value).replace("|", "\\|")


def stats(issues, include_types=False):
    result = {"total": len(issues), "by_status": dict(sorted(Counter(i["status"] for i in issues).items()))}
    if include_types:
        result["by_type"] = {kind: sum(i["type"] == kind for i in issues) for kind in ("Task", "Story")}
    return result


def table(issues):
    lines = ["| Key | 类型 | 状态 | 最近更新时间 | 摘要 |", "| --- | --- | --- | --- | --- |"]
    lines.extend(f"| {i['key']} | {i['type']} | {i['status']} | {i['updated'][:10]} | {markdown_cell(i['summary'])} |" for i in issues)
    return "\n".join(lines)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--bugs", required=True, type=Path)
    p.add_argument("--work-items", required=True, type=Path)
    p.add_argument("--output-root", required=True, type=Path)
    p.add_argument("--run-at", default=datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"))
    args = p.parse_args()
    bugs = json.loads(args.bugs.read_text())
    work = json.loads(args.work_items.read_text())
    if bugs["project_errors"] or work["project_errors"]:
        raise SystemExit("refuse incomplete baseline: project_errors is non-empty")
    work_issues = [i for i in work["issues"] if i["type"] in ("Task", "Story")]
    terminal = {"Done", "Closed", "Resolved", "Cancelled"}
    all_sources = (("jira-bugs", bugs["jql"], bugs["issues"]), ("jira-work-items", work["jql"], work_issues))
    sources, items = {}, {}
    for source_id, jql, issues in all_sources:
        snapshot = {i["key"]: {"id": i["key"], "source_id": source_id, "summary": i["summary"], "issue_type": i["type"], "status": i["status"], "is_terminal": i["status"] in terminal, "assignee": i["assignee"], "updated_at": i["updated"]} for i in issues}
        source_stats = stats(issues, source_id == "jira-work-items")
        sources[source_id] = {"type": "jira", "jql": jql, "last_seen_at": args.run_at, "baseline_at": args.run_at, "baseline_statistics": source_stats, "snapshot": snapshot}
        items.update({f"{source_id}/{key}": dict(value, evidence=f"Jira 全项目基线，{args.run_at}", next_step="基线记录；后续仅在出现差异时进入计划。") for key, value in snapshot.items()})
    totals = {source_id: len(source["snapshot"]) for source_id, source in sources.items()}
    zero_counts = {source_id: {"新增": 0, "Reopen": 0, "状态变化": 0, "更新": 0, "离开范围": 0} for source_id in sources}
    state = {"schema_version": 2, "last_run_at": args.run_at, "sources": sources, "items": items, "run_history": [{"run_at": args.run_at, "mode": "baseline", "sources": {k: v["baseline_statistics"] for k, v in sources.items()}, "totals": totals, "counts": zero_counts}]}
    root, history = args.output_root, args.output_root / "history"
    history.mkdir(parents=True, exist_ok=True)
    stamp = args.run_at.replace("-", "").replace(":", "").replace("Z", "Z").replace("T", "T")
    record = history / f"baseline-{stamp}.md"
    b, w = sources["jira-bugs"]["baseline_statistics"], sources["jira-work-items"]["baseline_statistics"]
    record.write_text(f"# Jira 首次全量基线\n\n- 运行时间：{args.run_at}\n- 扫描项目数：{len(bugs['projects_scanned'])}\n- Bug：{b['total']}；状态：{b['by_status']}\n- 工作项：{w['total']}；状态：{w['by_status']}；类型：{w['by_type']}\n\n## Bug\n\n{table(bugs['issues'])}\n\n## 工作项（Task / Story）\n\n{table(work_issues)}\n", encoding="utf-8")
    plan = f"---\ndate: {args.run_at[:10]}\nproduct_contract_source: ce-sweep\nartifact_readiness: requirements-only\ntopic: android-feedback-sweep\n---\n\n## Summary\n\n首次全量基线已建立：Bug {b['total']} 项，工作项 {w['total']} 项。后续运行仅报告差异。\n\n## Run Mode\n\nbaseline\n\n基线记录：[ {record.name}](history/{record.name})\n\n## Statistics\n\n- Bug：{b['total']}；状态：{b['by_status']}\n- 工作项：{w['total']}；状态：{w['by_status']}；类型：{w['by_type']}\n\n## Active Items\n\n<!-- sweep-items:start -->\n\n### Bug\n\n{table(bugs['issues'])}\n\n### 工作项（Task / Story）\n\n{table(work_issues)}\n\n<!-- sweep-items:end -->\n\n## Outstanding Questions\n\n- 无。\n\n## Human Notes\n\n<!-- 人工补充；ce-sweep 不修改此区域。 -->\n"
    plan = plan.replace("\n\n## Run Mode", f"\n\n{render_metrics(state)}{render_requirements()}## Run Mode", 1)
    (root / "state.yml").write_text(yaml.safe_dump(state, allow_unicode=True, sort_keys=False), encoding="utf-8")
    (root / "android-feedback-sweep-plan.md").write_text(plan, encoding="utf-8")


if __name__ == "__main__":
    main()
