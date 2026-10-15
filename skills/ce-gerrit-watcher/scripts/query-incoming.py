#!/usr/bin/env python3
"""Incrementally observe Gerrit incoming reviews without re-fetching unchanged details."""
import argparse
import hashlib
import json
import os
import stat
from datetime import datetime, timezone
from pathlib import Path

from gerrit_common import load_json, reviewed_current_patch_set, rows_only, ssh_query
from operation_reporting import operation_now, start_operation


def user_cache_root() -> Path:
    configured = os.environ.get("CE_GERRIT_WATCHER_ROOT")
    if configured:
        return Path(configured).expanduser()
    return Path.home() / ".cache" / "compound-engineering"


def default_config_path() -> Path:
    explicit = os.environ.get("CE_GERRIT_CONFIG")
    if explicit:
        return Path(explicit).expanduser()
    context = os.environ.get("CE_PROJECT_CONTEXT_DIR")
    if context:
        candidate = Path(context).expanduser() / "context/gerrit/watcher-config.json"
        if candidate.is_file():
            return candidate
    return Path(__file__).resolve().parent.parent / "references/gerrit-config.json"


def ensure_user_cache_root() -> Path:
    root = user_cache_root()
    uid = getattr(os, "geteuid", None)
    try:
        root.mkdir(mode=0o700, parents=True, exist_ok=True)
        metadata = root.lstat()
    except OSError as error:
        raise SystemExit(f"Unable to prepare Gerrit cache storage: {error}") from error
    if uid is None or stat.S_ISLNK(metadata.st_mode) or metadata.st_uid != uid():
        raise SystemExit(f"Unsafe Gerrit cache directory: {root}")
    os.chmod(root, 0o700)
    return root


def require_private_subpath(path: Path) -> Path:
    allowed = Path(os.path.abspath(ensure_user_cache_root()))
    candidate = Path(os.path.abspath(path.expanduser()))
    if os.path.commonpath((str(allowed), str(candidate))) != str(allowed):
        raise SystemExit(f"Gerrit cache directory must be inside {allowed}: {candidate}")
    return candidate


def validate_private_cache_dir(cache_dir: Path) -> Path:
    """Create and validate a private, effective-user-owned cache directory."""
    getuid = getattr(os, "geteuid", None)
    if getuid is None:
        raise SystemExit("Unable to determine effective UID for Gerrit cache storage")
    uid = getuid()
    for path in (cache_dir.parent, cache_dir):
        try:
            path.mkdir(mode=0o700, parents=True, exist_ok=True)
            metadata = path.lstat()
        except OSError as error:
            raise SystemExit(f"Unable to prepare Gerrit cache storage: {error}") from error
        if stat.S_ISLNK(metadata.st_mode) or metadata.st_uid != uid:
            raise SystemExit(f"Unsafe Gerrit cache directory: {path}")
        os.chmod(path, 0o700)
    return cache_dir


def private_cache_dir() -> Path:
    """Return the default private cache directory."""
    getuid = getattr(os, "geteuid", None)
    if getuid is None:
        raise SystemExit("Unable to determine effective UID for Gerrit cache storage")
    return validate_private_cache_dir(user_cache_root() / "ce-gerrit-watcher")


DEFAULT_CACHE_DIR = private_cache_dir()


def fetch_incoming_summaries(config: dict, reporter=None) -> tuple[list[dict], str]:
    """Fetch the complete lightweight Incoming list for a consistent watermark.

    Gerrit's legacy ``after:`` predicate is creation-oriented and does not
    reliably include later reviewer, approval, or comment updates on an
    existing Change. The full summary query is small; fingerprints still
    ensure that expensive comments/patch-set detail queries remain incremental.
    """
    query = config.get("query_templates", {}).get("incoming_reviews")
    if not query:
        raise RuntimeError("Missing query_templates.incoming_reviews")
    return rows_only(ssh_query(config, query, reporter=reporter)), query


def reuse_cached_row(summary: dict, previous_rows: dict[str, dict], current_user: str) -> dict:
    """Keep full cached detail when a lightweight summary fingerprint is unchanged."""
    return previous_rows.get(str(summary.get("number"))) or enrich(summary, current_user)


def stats_of(payload: list[dict]) -> dict:
    return next((row for row in payload if row.get("type") == "stats"), {})


def labels(row: dict) -> dict:
    result = {}
    for approval in row.get("currentPatchSet", {}).get("approvals", []):
        label = approval.get("type")
        if not label:
            continue
        entry = result.setdefault(label, {"value": 0, "approvals": []})
        value = int(approval.get("value", 0))
        entry["value"] = max(entry["value"], value)
        by = approval.get("by", {})
        entry["approvals"].append({"value": value, "by": by.get("username") or by.get("name") or "unknown"})
    return result


def enrich(row: dict, current_user: str) -> dict:
    row = dict(row)
    row["labels"] = labels(row)
    voted, commented = reviewed_current_patch_set(row, current_user)
    row["my_review"] = {"reviewed": voted or commented, "voted": voted, "commented": commented}
    cr = row["labels"].get("Code-Review", {}).get("value", 0)
    verified = row["labels"].get("Verified", {}).get("value", 0)
    row["needs_review"] = not (cr >= 2 and verified >= 1) and not row["my_review"]["reviewed"]
    return row


def fingerprint(row: dict) -> str:
    ps = row.get("currentPatchSet", {})
    stable = {
        "number": row.get("number"), "status": row.get("status"), "lastUpdated": row.get("lastUpdated"),
        "patchSet": ps.get("number"), "revision": ps.get("revision"), "approvals": ps.get("approvals", []),
    }
    return hashlib.sha256(json.dumps(stable, sort_keys=True).encode()).hexdigest()


def detail_query(config: dict, number: str, reporter=None) -> dict:
    query = config["query_templates"]["change_detail"].replace("<number>", str(number))
    return next((row for row in ssh_query(config, query, reporter=reporter) if row.get("type") != "stats"), {})


def since_query(config: dict, watermark: datetime) -> str:
    template = config["query_templates"].get("incoming_reviews_since")
    if not template:
        raise RuntimeError("Missing query_templates.incoming_reviews_since")
    # Gerrit accepts an ISO-like timestamp; quote it so the remote shell keeps it as one predicate.
    value = watermark.astimezone(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
    return template.replace("<since>", f'"{value}"')


def sort_rows(rows: list[dict]) -> list[dict]:
    return sorted(rows, key=lambda row: (not row.get("needs_review", False), row.get("lastUpdated", 0)))


def normalized_branch_exclusions(values: list[str]) -> set[str]:
    return {value.strip() for value in values if value.strip()}


def is_excluded_branch(row: dict, excluded_branches: set[str]) -> bool:
    return str(row.get("branch", "")).strip() in excluded_branches


def render_table(rows: list[dict], title: str) -> str:
    lines = [title, "", "| # | 项目 | 分支 | 主题 | 作者 | review情况 | 需要审核 | 链接 |", "|---|---|---|---|---|---|---|---|"]
    for row in rows:
        values = row.get("labels", {})
        cr = values.get("Code-Review", {}).get("value", 0)
        verified = values.get("Verified", {}).get("value", 0)
        owner = row.get("owner", {}) if isinstance(row.get("owner"), dict) else {}
        url = row.get("url", "")
        link = f"[链接]({url})" if url else ""
        lines.append("| {number} | {project} | {branch} | {subject} | {owner} | CR+{cr} / V+{verified} | {needs} | {link} |".format(
            number=row.get("number", ""), project=row.get("project", "").split("/")[-1], branch=row.get("branch", ""),
            subject=row.get("subject", ""), owner=owner.get("name", ""), cr=cr, verified=verified,
            needs="是" if row.get("needs_review") else "否", link=link))
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("config", nargs="?", type=Path)
    parser.add_argument("--table", "-t", action="store_true")
    parser.add_argument("--all", action="store_true", help="Output cached full snapshot; do not re-fetch details.")
    parser.add_argument("--full", action="store_true", help="Force lightweight full-list reconciliation.")
    parser.add_argument("--cache-dir", type=Path, default=DEFAULT_CACHE_DIR)
    parser.add_argument("--report-dir", type=Path, help="Write this operation's JSON history report here.")
    parser.add_argument(
        "--exclude-branch",
        action="append",
        default=[],
        help="Exclude an exact target branch before updating the incremental cache; repeat for multiple branches.",
    )
    args = parser.parse_args()
    reporter = None
    try:
        reporter = start_operation("query-incoming", args.report_dir or DEFAULT_CACHE_DIR / "history")
        reporter.event("arguments_parsed", table=args.table, full=args.full, all=args.all)
    except SystemExit:
        raise
    except Exception as error:
        # Report setup failure must not hide the original command behavior.
        reporter = None
    config_path = args.config or default_config_path()
    try:
        config = load_json(config_path, None)
        if not config:
            raise SystemExit(f"Invalid config: {config_path}")
        requested_cache = require_private_subpath(args.cache_dir)
        cache_dir = validate_private_cache_dir(requested_cache.expanduser().absolute())
        state_path, snapshot_path = cache_dir / "incoming-reviews-state.json", cache_dir / "incoming-reviews-latest.json"
        state = load_json(state_path, {})
        if reporter:
            reporter.event("cache_ready", cache_dir=str(cache_dir), state_exists=state_path.exists())
        if args.all:
            snapshot = load_json(snapshot_path, {"incoming_reviews": []})
            output = snapshot.get("incoming_reviews", [])
            if reporter:
                reporter.finish(
                    "success",
                    report_data={"rows": output, "current_row_count": len(output)},
                    mode="cached_snapshot",
                    row_count=len(output),
                    changed_count=0,
                    snapshot_path=str(snapshot_path),
                )
            if args.table:
                print(render_table(output, "Gerrit 当前完整快照"))
                if reporter:
                    print(f"\n本次历史报告: {reporter.report_path}\n本次运行日志: {reporter.log_path}")
            else:
                result = dict(snapshot)
                if reporter:
                    result["report"] = str(reporter.report_path)
                    result["log"] = str(reporter.log_path)
                print(json.dumps(result, ensure_ascii=False))
            return 0

        settings = config.get("incremental", {})
        summary_mode = settings.get("summary_mode", "full")
        if summary_mode != "full":
            raise RuntimeError(
                "Unsupported incremental.summary_mode={!r}; use 'full' because Gerrit after: can miss updates".format(
                    summary_mode
                )
            )
        baseline = state.get("schema") != 1 or state.get("user") != config.get("user")
        previous_rows = {str(row.get("number")): row for row in state.get("rows", [])}
        # Always refresh the lightweight summary list. Detail fetching and
        # user-visible output remain incremental through fingerprints.
        do_reconcile = True
        if reporter:
            reporter.event(
                "scan_started",
                mode="baseline" if baseline else "incremental",
                reconcile=do_reconcile,
                query_mode=summary_mode,
                requested_full=args.full,
            )
        summaries, summary_query = fetch_incoming_summaries(config, reporter=reporter)
        if reporter:
            reporter.event(
                "summaries_fetched",
                summary_count=len(summaries),
                reconcile=do_reconcile,
                query_mode=summary_mode,
                query=summary_query,
            )

        blacklist = {str(item) for item in config.get("blacklist", {}).get("changes", [])}
        excluded_branches = normalized_branch_exclusions(args.exclude_branch)
        blacklist_filtered_count = sum(1 for row in summaries if str(row.get("number")) in blacklist)
        branch_excluded_count = sum(1 for row in summaries if is_excluded_branch(row, excluded_branches))
        summaries = [row for row in summaries if str(row.get("number")) not in blacklist]
        summaries = [row for row in summaries if not is_excluded_branch(row, excluded_branches)]
        if reporter:
            reporter.event(
                "summaries_filtered",
                summary_count=len(summaries),
                blacklist_filtered_count=blacklist_filtered_count,
                branch_excluded_count=branch_excluded_count,
            )
        changed = []
        merged = {}
        for summary in summaries:
            key = str(summary.get("number"))
            if fingerprint(summary) != state.get("fingerprints", {}).get(key):
                if reporter:
                    reporter.event("change_detail_started", number=key)
                detail = detail_query(config, key, reporter=reporter)
                merged[key] = enrich(detail or summary, config.get("user", ""))
                changed.append(merged[key])
                if reporter:
                    reporter.event("change_detail_finished", number=key, used_detail=bool(detail))
            elif key not in merged:
                # The summary query omits comments and full patch-set data.
                # Keep cached detail for unchanged Changes instead of
                # silently downgrading the snapshot on every scan.
                merged[key] = reuse_cached_row(summary, previous_rows, config.get("user", ""))
        merged = {
            key: row for key, row in merged.items()
            if key not in blacklist and not is_excluded_branch(row, excluded_branches)
        }
        all_rows = sort_rows(list(merged.values()))
        highest_updated = max([int(row.get("lastUpdated", 0)) for row in summaries] + [int(state.get("watermark_epoch", 0))])
        timestamp = operation_now()
        next_state = {
            "schema": 1, "user": config.get("user"), "watermark": timestamp.isoformat(), "watermark_epoch": highest_updated,
            "last_reconcile_at": timestamp.isoformat(), "summary_mode": summary_mode,
            "fingerprints": {str(row.get("number")): fingerprint(row) for row in all_rows}, "rows": all_rows,
        }
        cache_dir.mkdir(parents=True, exist_ok=True)
        state_path.write_text(json.dumps(next_state, ensure_ascii=False, indent=2), encoding="utf-8")
        if reporter:
            reporter.event("state_persisted", path=str(state_path), row_count=len(all_rows))
        snapshot = {"query": "status:open reviewer:self", "generated_at": timestamp.isoformat(), "incremental": not baseline,
                    "scan_strategy": "full_summary_fingerprint",
                    "changed_count": len(changed), "incoming_reviews": all_rows,
                    "stats": {"rowCount": len(all_rows), "blacklistFiltered": True, "blacklistFilteredCount": blacklist_filtered_count,
                              "branchExcluded": bool(excluded_branches), "branchExcludedCount": branch_excluded_count}}
        snapshot_path.write_text(json.dumps(snapshot, ensure_ascii=False, indent=2), encoding="utf-8")
        if reporter:
            reporter.event("snapshot_persisted", path=str(snapshot_path), row_count=len(all_rows), changed_count=len(changed))
        title = "Gerrit 基线" if baseline else f"Gerrit 增量更新：{len(changed)} 项"
        output = all_rows if baseline else sort_rows(changed)
        if reporter:
            reporter.finish(
                "success",
                report_data={"rows": output, "current_row_count": len(all_rows)},
                mode="baseline" if baseline else "incremental",
                row_count=len(all_rows),
                changed_count=len(changed),
                snapshot_path=str(snapshot_path),
            )
        if args.table:
            print(render_table(output, title))
            if reporter:
                print(f"\n本次历史报告: {reporter.report_path}\n本次运行日志: {reporter.log_path}")
        else:
            result = {"mode": "baseline" if baseline else "incremental", "changed": output, "snapshot": str(snapshot_path)}
            if reporter:
                result["report"] = str(reporter.report_path)
                result["log"] = str(reporter.log_path)
            print(json.dumps(result, ensure_ascii=False))
        return 0
    except BaseException as error:
        if reporter:
            reporter.error("operation_failed", error)
            reporter.finish("failed", error=str(error) or error.__class__.__name__)
        raise


if __name__ == "__main__":
    raise SystemExit(main())
