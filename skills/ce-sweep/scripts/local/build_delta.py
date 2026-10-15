#!/usr/bin/env python3
"""Compare complete collector outputs with state.yml and write delta artifacts."""
from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

import yaml
from render_metrics import render_metrics, render_requirements

TERMINAL = {"Done", "Closed", "Resolved", "Cancelled"}


def markdown_cell(value):
    return str(value).replace("|", "\\|")


def normalize(issue, source_id):
    return {"id": issue["key"], "source_id": source_id, "summary": issue["summary"],
            "issue_type": issue["type"], "status": issue["status"],
            "is_terminal": issue["status"] in TERMINAL, "assignee": issue["assignee"],
            "updated_at": issue["updated"]}


def table(rows):
    lines = ["| 变化 | Key | 类型 | 状态 | 最近更新时间 | 摘要 |", "| --- | --- | --- | --- | --- | --- |"]
    lines.extend(f"| {kind} | {item['id']} | {item['issue_type']} | {item['status']} | {item['updated_at'][:10]} | {markdown_cell(item['summary'])} |" for kind, item in rows)
    return "\n".join(lines) if rows else "本次无差异。"


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--state", required=True, type=Path)
    p.add_argument("--bugs", required=True, type=Path)
    p.add_argument("--work-items", required=True, type=Path)
    p.add_argument("--output-root", required=True, type=Path)
    p.add_argument("--run-at", default=datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"))
    args = p.parse_args()
    state = yaml.safe_load(args.state.read_text())
    inputs = (("jira-bugs", json.loads(args.bugs.read_text())), ("jira-work-items", json.loads(args.work_items.read_text())))
    all_rows, histories = {}, {}
    for source_id, payload in inputs:
        if payload["project_errors"]:
            raise SystemExit(f"refuse incomplete delta for {source_id}")
        current = {i["key"]: normalize(i, source_id) for i in payload["issues"] if source_id != "jira-work-items" or i["type"] in ("Task", "Story")}
        previous = state["sources"][source_id]["snapshot"]
        rows = []
        for key in sorted(current):
            item = current[key]
            old = previous.get(key)
            if old is None:
                rows.append(("新增", item))
            elif old["is_terminal"] and not item["is_terminal"]:
                rows.append(("Reopen", item))
            elif old["status"] != item["status"]:
                rows.append((f"状态：{old['status']} → {item['status']}", item))
            elif any(old.get(k) != item[k] for k in ("summary", "issue_type", "assignee", "updated_at")):
                rows.append(("更新", item))
        for key in sorted(set(previous) - set(current)):
            rows.append(("离开范围", previous[key]))
        all_rows[source_id], histories[source_id] = rows, current
        state["sources"][source_id]["snapshot"] = current
        state["sources"][source_id]["last_seen_at"] = args.run_at
        state["sources"][source_id]["project_errors"] = payload["project_errors"]
    state["last_run_at"] = args.run_at
    counts = {source: {kind: sum(1 for actual, _ in rows if actual == kind or (kind == "状态变化" and actual.startswith("状态："))) for kind in ("新增", "Reopen", "状态变化", "更新", "离开范围")} for source, rows in all_rows.items()}
    for entry in state.get("run_history", []):
        if "totals" not in entry and entry["mode"] == "baseline":
            entry["totals"] = {source: state["sources"][source]["baseline_statistics"]["total"] for source in state["sources"]}
    totals = {source: len(current) for source, current in histories.items()}
    state.setdefault("run_history", []).append({"run_at": args.run_at, "mode": "delta", "counts": counts, "totals": totals})
    root, history = args.output_root, args.output_root / "history"
    history.mkdir(parents=True, exist_ok=True)
    stamp = args.run_at.replace("-", "").replace(":", "")
    record = history / f"delta-{stamp}.md"
    record.write_text(f"# Jira 差异更新\n\n- 运行时间：{args.run_at}\n- Bug：{counts['jira-bugs']}\n- 工作项：{counts['jira-work-items']}\n\n## Bug\n\n{table(all_rows['jira-bugs'])}\n\n## 工作项（Task / Story）\n\n{table(all_rows['jira-work-items'])}\n", encoding="utf-8")
    plan = f"---\ndate: {args.run_at[:10]}\nproduct_contract_source: ce-sweep\nartifact_readiness: requirements-only\ntopic: android-feedback-sweep\n---\n\n## Summary\n\n本次为差异更新：Bug {counts['jira-bugs']}；工作项 {counts['jira-work-items']}。\n\n## Run Mode\n\ndelta\n\n差异记录：[ {record.name}](history/{record.name})\n\n## Active Items\n\n<!-- sweep-items:start -->\n\n### Bug\n\n{table(all_rows['jira-bugs'])}\n\n### 工作项（Task / Story）\n\n{table(all_rows['jira-work-items'])}\n\n<!-- sweep-items:end -->\n\n## Outstanding Questions\n\n- 无。\n\n## Human Notes\n\n<!-- 人工补充；ce-sweep 不修改此区域。 -->\n"
    summary = (f"本次为差异更新：Bug 新增 {counts['jira-bugs']['新增']}、Reopen {counts['jira-bugs']['Reopen']}、"
               f"状态变化 {counts['jira-bugs']['状态变化']}、更新 {counts['jira-bugs']['更新']}、离开范围 {counts['jira-bugs']['离开范围']}；"
               f"工作项新增 {counts['jira-work-items']['新增']}、Reopen {counts['jira-work-items']['Reopen']}、"
               f"状态变化 {counts['jira-work-items']['状态变化']}、更新 {counts['jira-work-items']['更新']}、离开范围 {counts['jira-work-items']['离开范围']}。")
    plan = plan.replace(f"本次为差异更新：Bug {counts['jira-bugs']}；工作项 {counts['jira-work-items']}。", summary)
    plan = plan.replace("\n\n## Run Mode", f"\n\n{render_metrics(state)}{render_requirements()}## Run Mode", 1)
    args.state.write_text(yaml.safe_dump(state, allow_unicode=True, sort_keys=False), encoding="utf-8")
    (root / "android-feedback-sweep-plan.md").write_text(plan, encoding="utf-8")


if __name__ == "__main__":
    main()
