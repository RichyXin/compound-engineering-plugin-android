#!/usr/bin/env python3
"""Transactional upstream skill synchronizer.

A derived Git checkout integrates a stable release as a full merge. Standalone
skill directories can import from an explicitly supplied upstream tree.
"""

from __future__ import annotations

import argparse
import stable_release
import hashlib
import json
import re
import shutil
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path

START = re.compile(
    r"^<!-- ce-local:start skill=(?P<skill>[a-z0-9-]+) id=(?P<id>[a-z0-9-]+) "
    r"anchor=(?P<anchor>[a-z0-9-]+) lang=zh-CN -->$"
)
END = re.compile(r"^<!-- ce-local:end skill=(?P<skill>[a-z0-9-]+) id=(?P<id>[a-z0-9-]+) -->$")
FRONTMATTER = re.compile(r"\A---\n(?P<body>.*?)\n---(?:\n|\Z)", re.S)
PATH_TOKEN = re.compile(r"(?:references|scripts|assets)/[A-Za-z0-9_./-]+")
LOCAL_PRESERVE_PREFIXES = (Path("references/local"), Path("scripts/local"))


class SyncError(Exception):
    pass


@dataclass(frozen=True)
class Block:
    skill: str
    block_id: str
    anchor: str
    text: str


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    digest.update(path.read_bytes())
    return digest.hexdigest()


def parse_scalar(value: str):
    value = value.strip()
    if value in {"null", "~"}:
        return None
    if value.lower() in {"true", "false"}:
        return value.lower() == "true"
    if (value.startswith("'") and value.endswith("'")) or (value.startswith('"') and value.endswith('"')):
        return value[1:-1]
    try:
        return int(value)
    except ValueError:
        return value


def manifest_local_only(manifest: Path) -> list[str]:
    """Read the small YAML subset used by the checked-in manifest.

    Keeping this parser dependency-free lets the skill run on a clean Python
    installation. The manifest is also valid YAML and is parsed by JS tooling.
    """
    lines = manifest.read_text(encoding="utf-8").splitlines()
    result: list[str] = []
    in_list = False
    for raw in lines:
        line = raw.strip()
        if line.startswith("local_only_skills:"):
            in_list = True
            continue
        if in_list and line.startswith("-"):
            value = line[1:].strip()
            if re.fullmatch(r"[a-z0-9-]+", value):
                result.append(value)
            continue
        if in_list and line and not raw.startswith("    "):
            in_list = False
    if not result:
        raise SyncError(f"{manifest}: inventory.local_only_skills is empty or malformed")
    return result


def parse_blocks(skill: str, text: str) -> list[Block]:
    lines = text.splitlines(keepends=True)
    blocks: list[Block] = []
    index = 0
    seen: set[str] = set()
    while index < len(lines):
        match = START.match(lines[index].rstrip("\r\n"))
        if not match:
            index += 1
            continue
        if match.group("skill") != skill:
            raise SyncError(f"{skill}: marker skill does not match directory")
        block_id = match.group("id")
        if block_id in seen:
            raise SyncError(f"{skill}: duplicate local block id {block_id}")
        seen.add(block_id)
        end = index + 1
        while end < len(lines) and not END.match(lines[end].rstrip("\r\n")):
            end += 1
        if end == len(lines):
            raise SyncError(f"{skill}: local block {block_id} has no end marker")
        end_match = END.match(lines[end].rstrip("\r\n"))
        assert end_match
        if end_match.group("skill") != skill or end_match.group("id") != block_id:
            raise SyncError(f"{skill}: mismatched end marker for {block_id}")
        block_text = "".join(lines[index : end + 1])
        body = "".join(lines[index + 1 : end])
        if not re.search(r"[\u4e00-\u9fff]", body):
            raise SyncError(f"{skill}: local block {block_id} must contain Simplified Chinese")
        blocks.append(Block(skill, block_id, match.group("anchor"), block_text))
        index = end + 1
    return blocks


def frontmatter_name(text: str, skill: str) -> str:
    match = FRONTMATTER.match(text)
    if not match:
        raise SyncError(f"{skill}: SKILL.md has no YAML frontmatter")
    name_match = re.search(r"^name:\s*([A-Za-z0-9_-]+)\s*$", match.group("body"), re.M)
    if not name_match or name_match.group(1) != skill:
        raise SyncError(f"{skill}: frontmatter name must be {skill}")
    return skill


def insert_blocks(text: str, blocks: list[Block], skill: str) -> str:
    if not blocks:
        return text
    unsupported = [block.block_id for block in blocks if block.anchor != "frontmatter-end"]
    if unsupported:
        raise SyncError(
            f"{skill}: local blocks use unsupported or changed anchors: {', '.join(unsupported)}"
        )
    match = FRONTMATTER.match(text)
    if not match:
        raise SyncError(f"{skill}: cannot insert local blocks without frontmatter")
    insertion = "\n" + "\n".join(block.text.rstrip("\r\n") for block in blocks) + "\n"
    return text[: match.end()] + insertion + text[match.end() :]


def validate_skill(root: Path, skill: str) -> tuple[str, list[Block]]:
    path = root / skill / "SKILL.md"
    if not path.is_file():
        raise SyncError(f"missing skill file: {path}")
    text = path.read_text(encoding="utf-8")
    frontmatter_name(text, skill)
    blocks = parse_blocks(skill, text)
    for token in PATH_TOKEN.findall(text):
        candidate = root / skill / token
        if not candidate.exists():
            raise SyncError(f"{skill}: referenced bundled file does not exist: {token}")
    return sha256(path), blocks


def inventory(root: Path) -> list[str]:
    return sorted(p.parent.name for p in root.glob("*/SKILL.md"))


def copy_tree(source: Path, target: Path) -> None:
    target.mkdir(parents=True, exist_ok=True)
    for child in source.iterdir():
        destination = target / child.name
        if child.is_dir():
            shutil.copytree(child, destination, dirs_exist_ok=True)
        else:
            shutil.copy2(child, destination)


def run(args: argparse.Namespace) -> int:
    upstream = Path(args.upstream).resolve()
    target = Path(args.target).resolve()
    manifest = Path(args.manifest).resolve()
    if not (upstream / "skills").is_dir():
        raise SyncError(f"upstream has no skills directory: {upstream / 'skills'}")
    if not manifest.is_file():
        raise SyncError(f"manifest does not exist: {manifest}")
    local_only = set(manifest_local_only(manifest))
    upstream_skills = set(inventory(upstream / "skills"))
    current_skills = set(inventory(target)) if target.is_dir() else set()
    unknown_local = local_only - current_skills
    if unknown_local:
        raise SyncError(f"manifest local-only skills missing from target: {', '.join(sorted(unknown_local))}")

    report = {
        "status": "blocked",
        "upstream_skills": len(upstream_skills),
        "local_only_skills": sorted(local_only),
        "changed_skills": [],
        "added_skills": [],
        "blocked": [],
        "applied": False,
    }
    removed = sorted(current_skills - upstream_skills - local_only)
    overlap = sorted(upstream_skills & local_only)
    if removed:
        report["blocked"].append(
            "target skills missing from upstream (possible deletion or rename): " + ", ".join(removed)
        )
    if overlap:
        report["blocked"].append(
            "local-only skill now exists upstream; resolve ownership explicitly: " + ", ".join(overlap)
        )
    try:
        upstream_commit = subprocess.check_output(
            ["git", "-C", str(upstream), "rev-parse", "HEAD"], text=True, stderr=subprocess.DEVNULL
        ).strip()
    except (OSError, subprocess.CalledProcessError):
        upstream_commit = None
    report["upstream_commit"] = upstream_commit
    with tempfile.TemporaryDirectory(prefix="ce-sync-candidate-") as directory:
        candidate = Path(directory) / "skills"
        candidate.mkdir()
        for skill in sorted(upstream_skills):
            source = upstream / "skills" / skill
            destination = candidate / skill
            copy_tree(source, destination)
            old = target / skill / "SKILL.md"
            if old.is_file():
                blocks = parse_blocks(skill, old.read_text(encoding="utf-8"))
                new_text = (destination / "SKILL.md").read_text(encoding="utf-8")
                (destination / "SKILL.md").write_text(insert_blocks(new_text, blocks, skill), encoding="utf-8")
                if old.read_bytes() != (destination / "SKILL.md").read_bytes():
                    report["changed_skills"].append(skill)
                for local_file in old.parent.rglob("*"):
                    if not local_file.is_file():
                        continue
                    relative = local_file.relative_to(old.parent)
                    if not any(prefix in relative.parents for prefix in LOCAL_PRESERVE_PREFIXES):
                        continue
                    destination_file = destination / relative
                    if destination_file.exists():
                        report["blocked"].append(
                            f"{skill}: upstream owns local adaptation reference path: {relative.as_posix()}"
                        )
                        continue
                    destination_file.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(local_file, destination_file)
            else:
                report["added_skills"].append(skill)
        for skill in sorted(local_only):
            copy_tree(target / skill, candidate / skill)
        for skill in sorted(upstream_skills | local_only):
            try:
                validate_skill(candidate, skill)
            except SyncError as error:
                report["blocked"].append(str(error))
        if report["blocked"]:
            if args.report:
                Path(args.report).write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            print(json.dumps(report, ensure_ascii=False, indent=2))
            return 2
        report["status"] = "clean"
        if args.apply:
            target.mkdir(parents=True, exist_ok=True)
            for skill in sorted(upstream_skills):
                copy_tree(candidate / skill, target / skill)
            state_path = (
                Path(args.state).resolve()
                if args.state
                else manifest.parent / "SYNC_STATE.json"
            )
            if state_path.is_file():
                try:
                    state = json.loads(state_path.read_text(encoding="utf-8"))
                    state["last_upstream_commit"] = upstream_commit
                    state["last_sync_status"] = "clean"
                    state["inventory"] = {
                        "upstream_skills": len(upstream_skills),
                        "local_only_skills": len(local_only),
                        "total_skills": len(upstream_skills | local_only),
                    }
                    state["skills"] = {}
                    for skill in sorted(upstream_skills | local_only):
                        digest, blocks = validate_skill(target, skill)
                        state["skills"][skill] = {
                            "source": "local-only" if skill in local_only else "upstream",
                            "digest": digest,
                            "local_blocks": [block.block_id for block in blocks],
                        }
                    state_path.write_text(json.dumps(state, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
                except (OSError, json.JSONDecodeError) as error:
                    raise SyncError(f"could not update sync state: {error}") from error
            report["applied"] = True
        if args.report:
            Path(args.report).write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--upstream", help="checkout containing skills/")
    parser.add_argument("--target", default="skills", help="derived skills directory")
    parser.add_argument("--manifest", default=".compound-engineering/upstream-sync.yaml")
    parser.add_argument("--report")
    parser.add_argument("--state", help="sync state JSON; defaults beside the manifest")
    parser.add_argument("--apply", action="store_true", help="replace upstream skill directories after checks pass")
    parser.add_argument("--record", action="store_true", help="record a resolved full-repository stable merge")
    args = parser.parse_args()
    try:
        target = Path(args.target).resolve()
        manifest = Path(args.manifest).resolve()
        if (target.parent / ".git").exists():
            return stable_release.synchronize(args, target, manifest, manifest_local_only(manifest), parse_blocks)
        if not args.upstream or args.record:
            raise SyncError("Supply a stable repository checkout or an explicit standalone skill tree")
        return run(args)
    except (SyncError, ValueError, OSError, subprocess.CalledProcessError) as error:
        print(json.dumps({"status": "blocked", "blocked": [str(error)], "applied": False}, ensure_ascii=False, indent=2))
        return 2


if __name__ == "__main__":
    sys.exit(main())
