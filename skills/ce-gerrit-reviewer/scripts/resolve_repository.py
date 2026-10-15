#!/usr/bin/env python3
"""Resolve a Gerrit project name to one unique local Git repository."""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path


def git(repo: Path, *args: str) -> str:
    return subprocess.run(
        ["git", "-C", str(repo), *args], text=True, capture_output=True, check=False
    ).stdout.strip()


def repos_under(root: Path):
    if not root.is_dir():
        return
    for dotgit in root.rglob(".git"):
        if dotgit.is_dir() or dotgit.is_file():
            yield dotgit.parent


def resolve_configured_repo(project: str, config: dict) -> dict | None:
    project_repos = config.get("project_repositories", {})
    explicit = project_repos.get(project)
    if explicit:
        return {"path": os.path.expandvars(explicit), "match": "explicit", "kind": "project"}

    aliases = config.get("repository_aliases", {})
    leaf = project.rsplit("/", 1)[-1]
    for key in (project, leaf, leaf.lower()):
        if key in aliases:
            return {"path": os.path.expandvars(aliases[key]), "match": key, "kind": "alias"}
    return None


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--project", required=True, help="Gerrit project, e.g. platform/packages/apps/Foo")
    context = os.environ.get("CE_PROJECT_CONTEXT_DIR")
    context_default = Path(context).expanduser() / "context/gerrit/reviewer-config.json" if context else None
    default_config = Path(os.environ["CE_GERRIT_CONFIG"]).expanduser() if os.environ.get("CE_GERRIT_CONFIG") else context_default or Path(__file__).parents[1] / "references/gerrit-config.json"
    parser.add_argument("--config", type=Path, default=default_config)
    args = parser.parse_args()
    config = json.loads(args.config.read_text())
    configured = resolve_configured_repo(args.project, config)
    if configured:
        repo = Path(configured["path"]).expanduser().resolve()
        if (repo / ".git").exists():
            print(
                json.dumps(
                    {"project": args.project, "repository": str(repo), "match": configured["match"], "kind": configured["kind"]},
                    ensure_ascii=False,
                )
            )
            return 0
        # A user can carry a config between machines. An unavailable alias must
        # not suppress the root/remote discovery that follows.
        print(f"Configured repository unavailable, falling back to discovery: {repo}", file=sys.stderr)

    candidates = []
    leaf = args.project.rsplit("/", 1)[-1].lower()
    configured_roots = config.get("source_roots", [])
    environment_roots = os.environ.get("CE_GERRIT_SOURCE_ROOTS", "").split(os.pathsep)
    for root_value in [*environment_roots, *configured_roots]:
        if not root_value:
            continue
        for repo in repos_under(Path(root_value).expanduser()):
            remotes = git(repo, "remote", "-v")
            remote_match = args.project in remotes
            name_match = repo.name.lower() == leaf
            if remote_match or name_match:
                candidates.append({"repository": str(repo.resolve()), "match": "remote" if remote_match else "directory"})
    unique = {item["repository"]: item for item in candidates}
    if len(unique) != 1:
        print(json.dumps({"project": args.project, "candidates": list(unique.values())}, ensure_ascii=False), file=sys.stderr)
        return 3
    result = next(iter(unique.values()))
    result["project"] = args.project
    print(json.dumps(result, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
