"""Merge an official stable release into the derived Git checkout."""
import datetime
import hashlib
import json
import re
import subprocess
from pathlib import Path

STABLE = re.compile(r"compound-engineering-v([0-9]+\.[0-9]+\.[0-9]+)")
UPSTREAM = "EveryInc/compound-engineering-plugin"


def git(repo, *args):
    return subprocess.check_output(["git", "-C", str(repo), *args], text=True).strip()


def tagged_release(source):
    if source:
        # An explicit, already checked-out stable tag supports offline work.
        tags = git(source, "tag", "--points-at", "HEAD").splitlines()
    else:
        raw = subprocess.check_output([
            "gh", "release", "list", "--repo", UPSTREAM, "--limit", "100",
            "--exclude-drafts", "--exclude-pre-releases", "--json", "tagName",
        ], text=True)
        tags = [row["tagName"] for row in json.loads(raw)]
    matches = [tag for tag in tags if STABLE.fullmatch(tag)]
    if not matches:
        raise ValueError("No stable compound-engineering release found")
    return max(matches, key=lambda tag: tuple(map(int, STABLE.fullmatch(tag)[1].split("."))))


def contains(repo, commit, head):
    result = subprocess.run(["git", "-C", str(repo), "merge-base", "--is-ancestor", commit, head])
    if result.returncode not in (0, 1):
        result.check_returncode()
    return result.returncode == 0


def record(repo, state_path, tag, commit, local_names, parse_blocks):
    members = git(repo, "ls-tree", "-r", "--name-only", commit, "--", "skills").splitlines()
    official = {Path(p).parts[1] for p in members if re.fullmatch(r"skills/[^/]+/SKILL\.md", p)}
    skills = {p.parent.name: p for p in (repo / "skills").glob("*/SKILL.md")}
    if official & local_names or skills.keys() != official | local_names:
        raise ValueError("Reconcile the official and local skill inventories before recording")
    index = {}
    for name, path in sorted(skills.items()):
        text = path.read_text(encoding="utf-8")
        blocks = parse_blocks(name, text)
        local_doc = "references/local/android.md"
        if local_doc in text:
            blocks += parse_blocks(name, (path.parent / local_doc).read_text(encoding="utf-8"))
        ids = [block.block_id for block in blocks]
        if len(ids) != len(set(ids)):
            raise ValueError(f"{name}: duplicate local block")
        index[name] = {"source": "upstream" if name in official else "local-only",
                       "digest": hashlib.sha256(path.read_bytes()).hexdigest(), "local_blocks": ids}
    raw = state_path.read_text(encoding="utf-8")
    state = json.loads(raw)
    old = state.get("last_upstream_commit")
    state.update(upstream_ref=tag, last_upstream_commit=commit, last_sync_status="integrated",
                 inventory={"upstream_skills": len(official), "local_only_skills": len(local_names),
                            "total_skills": len(skills)}, skills=index)
    if old != commit:
        state["last_sync_at"] = datetime.date.today().isoformat()
    new = json.dumps(state, ensure_ascii=False, indent=2) + "\n"
    if new != raw:
        state_path.write_text(new, encoding="utf-8")


def synchronize(args, target, manifest, local_names, parse_blocks):
    repo = target.parent
    if Path(git(repo, "rev-parse", "--show-toplevel")).resolve() != repo:
        raise ValueError("Run from the derived checkout root")
    tag = tagged_release(args.upstream)
    ref = f"refs/tags/{tag}"
    source = str(Path(args.upstream).resolve()) if args.upstream else f"https://github.com/{UPSTREAM}.git"
    git(repo, "fetch", "--no-tags", source, f"{ref}:{ref}")
    commit = git(repo, "rev-parse", f"{ref}^{{commit}}")
    state_path = Path(args.state) if args.state else manifest.parent / "SYNC_STATE.json"
    baseline = json.loads(state_path.read_text(encoding="utf-8")).get("last_upstream_commit")
    if baseline and not contains(repo, baseline, commit):
        raise ValueError("The selected release predates or diverges from the recorded baseline")
    integrated = contains(repo, commit, "HEAD")
    result = {"release": tag, "upstream_commit": commit, "status": "current" if integrated else "available"}
    if args.apply and not integrated:
        if git(repo, "status", "--porcelain"):
            raise ValueError("Integrate from a clean working tree, or resolve the pending merge and use --record")
        subprocess.run(["git", "-C", str(repo), "merge", "--no-commit", "--no-ff", commit], check=True)
        result["status"] = "merged-pending-validation"
    if args.record or (args.apply and not integrated):
        if not integrated and git(repo, "rev-parse", "--verify", "MERGE_HEAD") != commit:
            raise ValueError("The exact stable release must be integrated before recording it")
        if git(repo, "ls-files", "-u"):
            raise ValueError("Resolve and stage all merge conflicts before recording")
        if json.loads((repo / "package.json").read_text())["version"] != STABLE.fullmatch(tag)[1]:
            raise ValueError("Package version does not match the selected stable release")
        result["status"] = "current" if integrated else "merged-pending-validation"
        record(repo, state_path,
               tag, commit, set(local_names), parse_blocks)
    output = json.dumps(result, indent=2) + "\n"
    if args.report:
        Path(args.report).write_text(output, encoding="utf-8")
    print(output, end="")
    return 0
