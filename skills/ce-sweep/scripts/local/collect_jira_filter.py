#!/usr/bin/env python3
"""Collect a saved-filter JQL from every explicitly selected Jira project."""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

import yaml


def run(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(args, text=True, capture_output=True, check=False)


def project_keys(config: dict, override: str | None) -> list[str]:
    if override:
        return [key.strip() for key in override.split(",") if key.strip()]
    configured = config.get("jira_project_keys", "auto")
    if configured != "auto":
        return list(configured)
    result = run("jira", "project", "list")
    if result.returncode:
        raise RuntimeError(result.stderr.strip() or "jira project list failed")
    return [line.split("\t", 1)[0].strip() for line in result.stdout.splitlines()[1:] if line.strip()]


def parse_issue(raw_issue: dict, project: str) -> dict | None:
    fields = raw_issue.get("fields") or {}
    key = str(raw_issue.get("key") or "").strip()
    if not key:
        return None
    issue_type = str((fields.get("issueType") or {}).get("name") or "").strip()
    status = str((fields.get("status") or {}).get("name") or "").strip()
    assignee = str((fields.get("assignee") or {}).get("displayName") or "").strip()
    updated = str(fields.get("updated") or "").strip()
    summary = str(fields.get("summary") or "").strip()
    return {
        "key": key,
        "summary": summary,
        "type": issue_type,
        "status": status,
        "assignee": assignee,
        "updated": updated,
        "project": project,
    }


def is_empty_result(stderr: str) -> bool:
    plain = re.sub(r"\x1b\[[0-9;]*m", "", stderr)
    return "No result found for given query" in plain


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", required=True, type=Path)
    parser.add_argument("--source", required=True, choices=("bugs", "work-items"))
    parser.add_argument("--projects", help="comma-separated project keys; overrides config")
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()

    config = yaml.safe_load(args.config.read_text()) or {}
    jql_key = "jira_bug_jql" if args.source == "bugs" else "jira_work_jql"
    jql = config[jql_key]
    keys = project_keys(config, args.projects)
    issues: dict[str, dict] = {}
    errors: dict[str, str] = {}

    for key in keys:
        result = run(
            "jira", "issue", "list", "--project", key, "-q", jql,
            "--order-by", "updated", "--reverse", "--raw", "--paginate", "0:100",
        )
        if result.returncode:
            if is_empty_result(result.stderr):
                continue
            errors[key] = result.stderr.strip() or "jira issue list failed"
            continue
        try:
            raw_issues = json.loads(result.stdout)
        except json.JSONDecodeError:
            errors[key] = "invalid JSON from jira --raw"
            continue
        for raw_issue in raw_issues:
            issue = parse_issue(raw_issue, key)
            if issue is None:
                errors[key] = "unparseable jira output"
                continue
            issues[issue["key"]] = issue

    payload = {
        "source": args.source,
        "jql": jql,
        "projects_scanned": keys,
        "project_errors": errors,
        "issues": [issues[key] for key in sorted(issues)],
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n")
    return 0 if not errors else 2


if __name__ == "__main__":
    sys.exit(main())
