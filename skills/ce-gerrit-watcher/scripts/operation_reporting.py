"""Private per-operation logs and history reports for Gerrit watcher scripts."""
from __future__ import annotations

import json
import os
import stat
import threading
import time
import traceback
import uuid
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo


EVENT_LABELS = {
    "operation_started": "操作开始",
    "arguments_parsed": "参数解析完成",
    "cache_ready": "缓存目录就绪",
    "scan_started": "扫描开始",
    "summaries_fetched": "Change 摘要拉取完成",
    "summaries_filtered": "结果过滤完成",
    "change_detail_started": "Change 详情查询开始",
    "change_detail_finished": "Change 详情查询完成",
    "state_persisted": "增量状态已写入",
    "snapshot_persisted": "完整快照已写入",
    "status_query_started": "状态核对开始",
    "status_ssh_query_started": "状态 SSH 查询开始",
    "status_ssh_query_finished": "状态 SSH 查询完成",
    "change_status_started": "Change 状态查询开始",
    "change_status_finished": "Change 状态查询完成",
    "ssh_attempt": "SSH 查询尝试",
    "ssh_success": "SSH 查询成功",
    "ssh_attempt_failed": "SSH 查询失败",
    "status_ssh_query_failed": "状态 SSH 查询失败",
    "change_status_failed": "Change 状态查询失败",
    "operation_failed": "操作失败",
    "operation_finished": "操作结束",
}
SUMMARY_LABELS = {
    "mode": "运行模式",
    "row_count": "当前条目数",
    "changed_count": "本轮变化数",
    "error_count": "错误数",
    "duration_ms": "耗时（毫秒）",
    "snapshot_path": "完整快照",
    "result_path": "结果文件",
    "report_path": "本报告",
    "log_path": "运行日志",
    "details_path": "详细数据",
    "error": "错误",
}
DETAIL_LABELS = {
    "operation": "操作",
    "table": "表格输出",
    "full": "强制全量对账",
    "all": "读取完整快照",
    "reconcile": "执行轻量对账",
    "query_mode": "摘要查询模式",
    "requested_full": "请求强制全量对账",
    "cache_dir": "缓存目录",
    "state_exists": "已有状态文件",
    "summary_count": "摘要数量",
    "blacklist_filtered_count": "黑名单过滤数量",
    "branch_excluded_count": "分支过滤数量",
    "attempt": "第几次尝试",
    "host": "Gerrit 主机",
    "query": "查询条件",
    "row_count": "返回条目数",
    "duration_ms": "耗时（毫秒）",
    "number": "Change 编号",
    "used_detail": "使用详情数据",
    "status": "状态",
    "path": "文件路径",
    "stderr": "SSH 错误输出",
    "field": "字段",
    "error": "错误",
    "error_type": "异常类型",
}
STATUS_LABELS = {"success": "成功", "failed": "失败", "running": "进行中"}
BEIJING_TIMEZONE = ZoneInfo("Asia/Shanghai")


def default_history_root() -> Path:
    configured = os.environ.get("CE_GERRIT_WATCHER_ROOT")
    root = Path(configured).expanduser() if configured else Path.home() / ".cache" / "compound-engineering" / "ce-gerrit-watcher"
    return root / "history"


def _private_dir(path: Path) -> Path:
    getuid = getattr(os, "geteuid", None)
    if getuid is None:
        raise SystemExit("Unable to determine effective UID for Gerrit report storage")
    uid = getuid()
    path = path.expanduser().absolute()
    try:
        path.mkdir(mode=0o700, parents=True, exist_ok=True)
        metadata = path.lstat()
    except OSError as error:
        raise SystemExit(f"Unable to prepare Gerrit report storage: {error}") from error
    if stat.S_ISLNK(metadata.st_mode) or metadata.st_uid != uid:
        raise SystemExit(f"Unsafe Gerrit report directory: {path}")
    os.chmod(path, 0o700)
    return path


def _timestamp() -> str:
    return datetime.now(BEIJING_TIMEZONE).isoformat()


def operation_now() -> datetime:
    """Return the wall-clock time used for user-visible operation records."""
    return datetime.now(BEIJING_TIMEZONE)


def _display_value(value) -> str:
    if isinstance(value, bool):
        return "是" if value else "否"
    if value is None:
        return "-"
    if isinstance(value, (dict, list)):
        return json.dumps(value, ensure_ascii=False, sort_keys=True)
    return str(value)


def _markdown_cell(value) -> str:
    return _display_value(value).replace("|", "\\|").replace("\n", " ")


def _render_report_data(report_data: dict) -> list[str]:
    rows = report_data.get("rows", [])
    results = report_data.get("results", [])
    if "rows" in report_data and not rows:
        current_count = report_data.get("current_row_count", 0)
        return ["## 结果明细", "", f"本轮无变化，当前快照共 {current_count} 个 Change。", ""]
    if rows:
        lines = [
            "## 结果明细",
            "",
            "| Change | 项目 | 分支 | Patch Set | 状态 | CR | V | 需要审核 | 主题 |",
            "|---|---|---|---:|---|---:|---:|---|---|",
        ]
        for row in rows:
            patch_set = row.get("currentPatchSet", {})
            labels = row.get("labels", {})
            lines.append(
                "| {number} | {project} | {branch} | {patch_set} | {status} | {cr} | {verified} | {needs} | {subject} |".format(
                    number=_markdown_cell(row.get("number", "")),
                    project=_markdown_cell(str(row.get("project", "")).split("/")[-1]),
                    branch=_markdown_cell(row.get("branch", "")),
                    patch_set=_markdown_cell(patch_set.get("number", "")),
                    status=_markdown_cell(row.get("status", "UNKNOWN")),
                    cr=_markdown_cell(labels.get("Code-Review", {}).get("value", 0)),
                    verified=_markdown_cell(labels.get("Verified", {}).get("value", 0)),
                    needs="是" if row.get("needs_review") else "否",
                    subject=_markdown_cell(row.get("subject", "")),
                )
            )
        return lines + [""]
    if results:
        lines = [
            "## 结果明细",
            "",
            "| Change | 状态 | Patch Set | 当前用户已评审 | 错误 |",
            "|---:|---|---:|---|---|",
        ]
        for result in results:
            lines.append(
                "| {number} | {status} | {patch_set} | {reviewed} | {error} |".format(
                    number=_markdown_cell(result.get("number", "")),
                    status=_markdown_cell(result.get("status", "UNKNOWN")),
                    patch_set=_markdown_cell(result.get("patchSet", "")),
                    reviewed="是" if result.get("reviewedByCurrentUser") else "否",
                    error=_markdown_cell(result.get("error", "")),
                )
            )
        return lines + [""]
    if report_data:
        return ["## 结果明细", "", "本次没有返回结果。", ""]
    return []


def render_markdown(payload: dict) -> str:
    """Render a concise Chinese report for human review while retaining all event details."""
    status = payload.get("status", "running")
    summary = payload.get("summary", {})
    lines = [
        "# Gerrit Watcher 操作报告",
        "",
        f"**操作：** `{payload.get('operation', '')}`  ",
        f"**状态：** {STATUS_LABELS.get(status, status)}  ",
        f"**运行 ID：** `{payload.get('runId', '')}`  ",
        "**时区：** `北京时间（Asia/Shanghai, UTC+08:00）`  ",
        f"**开始时间：** {payload.get('startedAt', '')}  ",
        f"**结束时间：** {payload.get('finishedAt', '')}  ",
        "",
        "## 结果摘要",
        "",
    ]
    for key, value in summary.items():
        label = SUMMARY_LABELS.get(key, key)
        lines.append(f"- **{label}：** `{_display_value(value)}`")
    lines.extend([""])
    lines.extend(_render_report_data(payload.get("reportData", {})))
    lines.extend(["## 操作记录", ""])
    for index, event in enumerate(payload.get("events", []), 1):
        event_name = event.get("event", "unknown")
        label = EVENT_LABELS.get(event_name, event_name)
        lines.extend([
            f"### {index}. {label}（{event.get('level', 'INFO')}）",
            "",
            f"- **时间：** {event.get('timestamp', '')}",
        ])
        details = event.get("details", {})
        for key, value in details.items():
            detail_label = DETAIL_LABELS.get(key, SUMMARY_LABELS.get(key, key))
            if key == "traceback":
                lines.extend(["", "**错误堆栈：**", "", "```text", str(value), "```"])
            elif "\n" in str(value):
                lines.extend([f"- **{detail_label}：**", "", "```text", str(value), "```"])
            else:
                lines.append(f"- **{detail_label}：** `{_display_value(value)}`")
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


class OperationReporter:
    """Write an append-only event log and one final JSON report per invocation."""

    def __init__(self, operation: str, history_root: Path):
        self.operation = operation
        self.started_at = _timestamp()
        self.started_monotonic = time.monotonic()
        self.run_id = f"{operation_now().strftime('%Y%m%dT%H%M%S.%f+0800')}-{os.getpid()}-{uuid.uuid4().hex[:8]}"
        self.history_root = _private_dir(history_root)
        self.details_root = _private_dir(self.history_root / "details")
        self.log_dir = _private_dir(self.history_root.parent / "logs")
        self.report_path = self.history_root / f"{self.run_id}.md"
        self.details_path = self.details_root / f"{self.run_id}.json"
        self.log_path = self.log_dir / f"{self.run_id}.jsonl"
        self.events: list[dict] = []
        self._lock = threading.Lock()
        self.status = "running"
        self.summary: dict = {}
        self._append("operation_started", {"operation": operation})

    def _append(self, event: str, details: dict | None = None, level: str = "INFO") -> None:
        item = {"timestamp": _timestamp(), "level": level, "event": event}
        if details:
            item["details"] = details
        with self._lock:
            self.events.append(item)
            try:
                with self.log_path.open("a", encoding="utf-8") as stream:
                    stream.write(json.dumps(item, ensure_ascii=False) + "\n")
                os.chmod(self.log_path, 0o600)
            except OSError:
                # The operation result is more important than a secondary logging error.
                pass

    def event(self, event: str, **details) -> None:
        self._append(event, details or None)

    def error(self, event: str, error: BaseException, **details) -> None:
        details = {
            **details,
            "error": str(error) or error.__class__.__name__,
            "error_type": error.__class__.__name__,
            "traceback": "".join(traceback.format_exception(type(error), error, error.__traceback__)).strip(),
        }
        self._append(event, details, level="ERROR")

    def finish(self, status: str, report_data: dict | None = None, **summary) -> None:
        if self.status != "running":
            return
        self.status = status
        summary = {
            **summary,
            "duration_ms": round((time.monotonic() - self.started_monotonic) * 1000, 2),
            "report_path": str(self.report_path),
            "log_path": str(self.log_path),
            "details_path": str(self.details_path),
        }
        self.summary = summary
        self._append("operation_finished", {"status": status, **summary})
        payload = {
            "schemaVersion": 1,
            "runId": self.run_id,
            "operation": self.operation,
            "status": status,
            "startedAt": self.started_at,
            "finishedAt": _timestamp(),
            "summary": summary,
            "logPath": str(self.log_path),
            "reportPath": str(self.report_path),
            "detailsPath": str(self.details_path),
            "reportData": report_data or {},
            "events": self.events,
        }
        temporary = self.details_path.with_name(f".{self.details_path.name}.{os.getpid()}.tmp")
        report_temporary = self.report_path.with_name(f".{self.report_path.name}.{os.getpid()}.tmp")
        try:
            temporary.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            os.chmod(temporary, 0o600)
            os.replace(temporary, self.details_path)
            report_temporary.write_text(render_markdown(payload), encoding="utf-8")
            os.chmod(report_temporary, 0o600)
            os.replace(report_temporary, self.report_path)
        except OSError:
            try:
                temporary.unlink(missing_ok=True)
            except OSError:
                pass
            try:
                report_temporary.unlink(missing_ok=True)
            except OSError:
                pass


def start_operation(operation: str, history_root: Path | None = None) -> OperationReporter:
    return OperationReporter(operation, history_root or default_history_root())
