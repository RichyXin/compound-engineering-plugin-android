"""Render Markdown metrics and Mermaid charts from ce-sweep run history."""
from __future__ import annotations

import argparse
from pathlib import Path

import yaml


def _pie(title, counts):
    values = [(key, value) for key, value in counts.items() if value] or [("无变化", 1)]
    body = "\n".join(f'    "{key}" : {value}' for key, value in values)
    return f"```mermaid\npie showData\n    title {title}\n{body}\n```"


def render_metrics(state):
    history = state["run_history"][-7:]
    latest = history[-1]
    counts, totals = latest["counts"], latest["totals"]
    labels = [entry["run_at"][5:10] for entry in history]
    bugs = [entry["totals"]["jira-bugs"] for entry in history]
    work = [entry["totals"]["jira-work-items"] for entry in history]
    ceiling = max(bugs + work + [1]) + 1
    return "\n".join([
        "## 量化概览", "", "| 来源 | 当前总量 | 新增 | Reopen | 状态变化 | 更新 | 离开范围 |", "| --- | ---: | ---: | ---: | ---: | ---: | ---: |",
        f"| Bug | {totals['jira-bugs']} | {counts['jira-bugs']['新增']} | {counts['jira-bugs']['Reopen']} | {counts['jira-bugs']['状态变化']} | {counts['jira-bugs']['更新']} | {counts['jira-bugs']['离开范围']} |",
        f"| 工作项 | {totals['jira-work-items']} | {counts['jira-work-items']['新增']} | {counts['jira-work-items']['Reopen']} | {counts['jira-work-items']['状态变化']} | {counts['jira-work-items']['更新']} | {counts['jira-work-items']['离开范围']} |",
        "", "## 变更图表", "", _pie("Bug 变更构成", counts["jira-bugs"]), "", _pie("工作项变更构成", counts["jira-work-items"]), "",
        "```mermaid", "xychart-beta", "    title \"问题总量趋势（最近 7 次）\"", "    x-axis [" + ", ".join(f'\"{x}\"' for x in labels) + "]", f"    y-axis \"问题数\" 0 --> {ceiling}", "    line [" + ", ".join(map(str, bugs)) + "]", "    line [" + ", ".join(map(str, work)) + "]", "```", "",
        "图例：第一条线为 Bug，第二条线为工作项。若 Mermaid 不可渲染，以量化概览表为准。", "",
    ])


def render_requirements():
    return """## 当前执行要求

- 分两条独立路径扫描：Bug 使用 filter `29805`；工作项使用 filter `29220`，且仅纳入 `Task` 与 `Story`。
- 枚举全部可访问 Jira 项目并显式指定项目查询；仅解析 `--raw` JSON，空项目不是错误。
- 首次运行建立全量基线；后续运行仅输出相对上次完整快照的新增、Reopen、状态变化、更新与离开范围。
- 条目固定分为 Bug 与工作项两张表，展示 Key、类型、状态、最近更新时间（`YYYY-MM-DD`）和摘要；不展示负责人。
- 量化概览表为权威数据；Mermaid 饼图与趋势图用于增强可视化。所有产物默认位于 `~/Documents/ce-sweep/<repo-id>/`。

"""


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--state", required=True, type=Path)
    parser.add_argument("--plan", required=True, type=Path)
    args = parser.parse_args()
    state = yaml.safe_load(args.state.read_text())
    for entry in state.get("run_history", []):
        if "totals" not in entry and entry["mode"] == "baseline":
            entry["totals"] = {source: state["sources"][source]["baseline_statistics"]["total"] for source in state["sources"]}
    if "totals" not in state["run_history"][-1]:
        state["run_history"][-1]["totals"] = {source: len(state["sources"][source]["snapshot"]) for source in state["sources"]}
    plan = args.plan.read_text()
    marker = "## Run Mode"
    before, separator, after = plan.partition(marker)
    if not separator:
        raise SystemExit("plan has no Run Mode section")
    for heading in ("## 量化概览", "## 变更图表"):
        if heading in before:
            before = before[:before.index(heading)]
    args.plan.write_text(before.rstrip() + "\n\n" + render_metrics(state) + render_requirements() + marker + after, encoding="utf-8")
    args.state.write_text(yaml.safe_dump(state, allow_unicode=True, sort_keys=False), encoding="utf-8")


if __name__ == "__main__":
    main()
