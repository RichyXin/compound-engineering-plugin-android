#!/usr/bin/env python3
"""Shared deterministic Gerrit JSON and SSH helpers."""
from __future__ import annotations

import json
import os
import subprocess
import time
from pathlib import Path
from urllib.parse import urlparse


def load_json(path: Path, default=None):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return default


def atomic_write_json(path: Path, payload: dict) -> None:
    path = path.expanduser().absolute()
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    temporary.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.replace(temporary, path)


def ssh_query(config: dict, query: str, reporter=None) -> list[dict]:
    command = [
        "ssh",
        "-o", "ConnectTimeout=10",
        "-o", "ConnectionAttempts=1",
        "-o", "ServerAliveInterval=10",
        "-o", "ServerAliveCountMax=3",
        "-p", str(config["port"]),
        f'{config["user"]}@{config["host"]}',
        query,
    ]
    last_error = None
    for attempt in range(1, 3):
        attempt_started = time.monotonic()
        if reporter:
            reporter.event("ssh_attempt", attempt=attempt, host=config["host"], query=query)
        try:
            result = subprocess.run(command, capture_output=True, text=True, check=True)
            rows = [json.loads(line) for line in result.stdout.splitlines() if line.strip()]
            if reporter:
                reporter.event("ssh_success", attempt=attempt, row_count=len(rows), duration_ms=round((time.monotonic() - attempt_started) * 1000, 2))
            return rows
        except subprocess.CalledProcessError as error:
            last_error = error
            if reporter:
                reporter.error(
                    "ssh_attempt_failed",
                    error,
                    attempt=attempt,
                    duration_ms=round((time.monotonic() - attempt_started) * 1000, 2),
                    stderr=(error.stderr or "").strip(),
                )
    message = (last_error.stderr or "").strip()
    raise RuntimeError(f"Gerrit SSH query failed after 2 attempts: {message}") from last_error


def canonical_host(value: str) -> str:
    raw = value.strip()
    parsed = urlparse(raw if "://" in raw else f"ssh://{raw}")
    return (parsed.hostname or "").rstrip(".").lower()


def rows_only(payload: list[dict]) -> list[dict]:
    return [row for row in payload if row.get("type") != "stats"]


def actor_name(actor: dict) -> str:
    return actor.get("username") or actor.get("name") or actor.get("email") or ""


def reviewed_current_patch_set(row: dict, username: str) -> tuple[bool, bool]:
    patch_set = row.get("currentPatchSet", {})
    voted = any(
        actor_name(approval.get("by", {})) == username
        for approval in patch_set.get("approvals", [])
    )
    current_number = str(patch_set.get("number", ""))
    commented = any(
        actor_name(comment.get("reviewer") or comment.get("author") or {}) == username
        and str(comment.get("patchSet", comment.get("patchSetNumber", ""))) == current_number
        for comment in row.get("comments", [])
    )
    return voted, commented
