#!/usr/bin/env python3
"""Fetch one Gerrit patch ref and add an isolated detached worktree."""
from __future__ import annotations

import argparse
import json
import os
import stat
import shutil
import secrets
import re
import subprocess
import sys
from pathlib import Path


def user_tmp_root() -> Path:
    getuid = getattr(os, "geteuid", None)
    if getuid is None:
        raise SystemExit("Unable to determine effective UID for review worktree storage")
    return Path(f"/tmp/compound-engineering-{getuid()}")


def ensure_user_tmp_root() -> Path:
    root = user_tmp_root()
    uid = getattr(os, "geteuid", lambda: None)()
    try:
        root.mkdir(mode=0o700, parents=True, exist_ok=True)
        metadata = root.lstat()
    except OSError as error:
        raise SystemExit(f"Unable to prepare private review worktree storage: {error}") from error
    if uid is None or stat.S_ISLNK(metadata.st_mode) or metadata.st_uid != uid:
        raise SystemExit(f"Unsafe review worktree root: {root}")
    os.chmod(root, 0o700)
    return root


def require_private_subpath(path: Path) -> Path:
    allowed = Path(os.path.abspath(ensure_user_tmp_root()))
    candidate = Path(os.path.abspath(path.expanduser()))
    if os.path.commonpath((str(allowed), str(candidate))) != str(allowed):
        raise SystemExit(f"Review worktree root must be inside {allowed}: {candidate}")
    return candidate


def private_worktree_root() -> Path:
    """Return the private, effective-user-owned default worktree root."""
    uid = getattr(os, "geteuid", lambda: None)()
    if uid is None:
        raise SystemExit("Unable to determine effective UID for review worktree storage")
    root = ensure_user_tmp_root()

    skill_root = root / "ce-gerrit-reviewer"
    try:
        skill_root.mkdir(mode=0o700, exist_ok=True)
        metadata = skill_root.lstat()
    except OSError as error:
        raise SystemExit(f"Unable to prepare review worktree storage: {error}") from error
    if stat.S_ISLNK(metadata.st_mode) or metadata.st_uid != uid:
        raise SystemExit(f"Unsafe review worktree root: {skill_root}")
    os.chmod(skill_root, 0o700)
    return skill_root


def validate_worktree_root(root: Path) -> Path:
    """Create and validate an explicit root with the same private-root rules."""
    getuid = getattr(os, "geteuid", None)
    if getuid is None:
        raise SystemExit("Unable to determine effective UID for review worktree storage")
    uid = getuid()
    try:
        root.mkdir(mode=0o700, parents=True, exist_ok=True)
        metadata = root.lstat()
    except OSError as error:
        raise SystemExit(f"Unable to prepare review worktree storage: {error}") from error
    if stat.S_ISLNK(metadata.st_mode) or metadata.st_uid != uid:
        raise SystemExit(f"Unsafe review worktree root: {root}")
    os.chmod(root, 0o700)
    return root


def new_worktree_path(root: Path, change: int, patch_set: int) -> Path:
    return root / f"{change}-{patch_set}-{os.getpid()}-{secrets.token_hex(4)}"


def requested_worktree_path(root: Path, name: str, change: int, patch_set: int) -> Path:
    if not re.fullmatch(rf"{change}-{patch_set}-[0-9]+-[0-9a-f]{{8}}", name):
        raise SystemExit("Invalid review worktree attempt name")
    return root / name


def run(*args: str) -> None:
    subprocess.run(args, check=True)


def git_output(repo: Path, *args: str) -> str:
    return subprocess.run(
        ["git", "-C", str(repo), *args], text=True, capture_output=True, check=True
    ).stdout.strip()


def detect_remote(repo: Path, preferred: str | None) -> str:
    remotes = [line.strip() for line in git_output(repo, "remote").splitlines() if line.strip()]
    if preferred:
        if preferred in remotes:
            return preferred
        raise SystemExit(f"Configured remote not found: {preferred}; available: {', '.join(remotes) or 'none'}")
    if "mega" in remotes:
        return "mega"
    if "origin" in remotes:
        return "origin"
    if len(remotes) == 1:
        return remotes[0]
    if not remotes:
        raise SystemExit(f"No Git remotes configured for: {repo}")
    fetch_lines = [line for line in git_output(repo, "remote", "-v").splitlines() if "(fetch)" in line]
    if len(fetch_lines) == 1:
        return fetch_lines[0].split()[0]
    raise SystemExit(f"Unable to determine fetch remote for {repo}; available remotes: {', '.join(remotes)}")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", type=Path, required=True)
    parser.add_argument("--change", type=int, required=True)
    parser.add_argument("--patch-set", type=int, required=True)
    parser.add_argument("--remote")
    parser.add_argument("--root", type=Path, help="Private worktree root; defaults to the effective-user scratch root")
    parser.add_argument("--worktree-name", help="Validated attempt directory name prepared by the caller")
    args = parser.parse_args()
    repo = args.repo.resolve()
    if not (repo / ".git").exists():
        raise SystemExit(f"Not a Git repository: {repo}")
    remote = detect_remote(repo, args.remote)
    suffix = f"{args.change:02d}"[-2:]
    patch_ref = f"refs/changes/{suffix}/{args.change}/{args.patch_set}"
    root = private_worktree_root() if args.root is None else validate_worktree_root(require_private_subpath(args.root))
    worktree = requested_worktree_path(root, args.worktree_name, args.change, args.patch_set) \
        if args.worktree_name else new_worktree_path(root, args.change, args.patch_set)
    try:
        run("git", "-C", str(repo), "fetch", remote, patch_ref)
        revision = git_output(repo, "rev-parse", "FETCH_HEAD")
        run("git", "-C", str(repo), "worktree", "add", "--detach", str(worktree), revision)
    except subprocess.CalledProcessError as error:
        if worktree.exists():
            shutil.rmtree(worktree)
        print(f"Unable to prepare review worktree: {error}", file=sys.stderr)
        return error.returncode or 1
    print(json.dumps({"repository": str(repo), "remote": remote, "patch_ref": patch_ref, "revision": revision, "worktree": str(worktree)}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
