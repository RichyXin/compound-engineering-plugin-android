"""Run the MegaOS diff checker against the Java bytes selected by the caller."""
import argparse
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory


ASSETS = Path(__file__).resolve().parent


def git(repo, *args, data=None, env=None):
    return subprocess.run(["git", "-C", repo, *args], input=data, env=env,
                          stdout=subprocess.PIPE, check=True).stdout


def commit_id(repo, ref):
    return git(repo, "rev-parse", "--verify", "--end-of-options", ref + "^{commit}").decode("ascii").strip()


def empty_tree(repo):
    return git(repo, "hash-object", "-t", "tree", "--stdin", data=b"").decode("ascii").strip()


def baseline_blob(repo, base, path):
    """An index removal does not remove the working file's HEAD baseline."""
    for entry in git(repo, "ls-tree", "-z", base, "--", path).split(b"\0"):
        if not entry:
            continue
        metadata, candidate = entry.split(b"\t", 1)
        if candidate.decode("utf-8", errors="surrogateescape") != path:
            continue
        mode, kind, oid = metadata.split()
        if mode.startswith(b"100") and kind == b"blob":
            return git(repo, "cat-file", "blob", oid)
    return None


def java_pairs(repo, base, tip, mode, paths):
    """Yield the old/new blobs under the destination path, including renames."""
    args = ["diff", "--no-ext-diff", "--no-abbrev", "--raw", "-z", "--find-renames",
            "--diff-filter=ACMRTU"]
    if mode == "index":
        args.append("--cached")
    args.append(base)
    if tip:
        args.append(tip)
    # Use literal repository-relative paths for commit groups. With no path list,
    # let Git find cross-extension renames before selecting Java destinations.
    pathspec = [":(top,literal)" + path for path in paths]
    if not tip:
        conflicts = git(repo, "ls-files", "--unmerged", "-z", "--", *pathspec)
        if any(entry.endswith(b".java") for entry in conflicts.split(b"\0")):
            raise ValueError("Resolve unmerged Java files before checking this scope")
    fields = iter(git(repo, *args, "--", *pathspec).split(b"\0"))
    for header in fields:
        if not header:
            break
        old_mode, new_mode, old_oid, new_oid, status = header[1:].split()
        old_path = next(fields).decode("utf-8", errors="surrogateescape")
        path = next(fields).decode("utf-8", errors="surrogateescape") if status[:1] in (b"R", b"C") else old_path
        if not path.endswith(".java"):
            continue
        if status == b"U":
            raise ValueError("Unmerged Java file: " + path)
        if not new_mode.startswith(b"100"):
            continue
        before = None
        if old_mode.startswith(b"100") and old_path.endswith(".java"):
            before = git(repo, "cat-file", "blob", old_oid)
        if mode == "worktree":
            after = (repo / path).read_bytes()
        else:
            after = git(repo, "cat-file", "blob", new_oid)
        yield path, before, after

    if mode == "worktree":
        for entry in git(repo, "ls-files", "--others", "--exclude-standard", "-z",
                         "--", *pathspec).split(b"\0"):
            if entry.endswith(b".java"):
                path = entry.decode("utf-8", errors="surrogateescape")
                if not (repo / path).is_symlink():
                    yield path, baseline_blob(repo, base, path), (repo / path).read_bytes()


def check(repo, pairs, config):
    # The JAR computes changed lines between commits and reads HEAD files from
    # disk. Build a private Java-only before/after repo for that exact contract.
    # No checkout, commit, hook or index write takes place in the user's repo.
    with TemporaryDirectory(prefix="ce-java-check-") as tmp:
        snapshot = Path(tmp).resolve()
        env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull,
                   GIT_AUTHOR_NAME="Checkstyle", GIT_COMMITTER_NAME="Checkstyle",
                   GIT_AUTHOR_EMAIL="checkstyle@localhost", GIT_COMMITTER_EMAIL="checkstyle@localhost")
        git(snapshot, "init", "-q", "--template=", env=env)
        for version in (1, 2):
            for pair in pairs:
                path = snapshot / pair[0]
                if pair[version] is not None:
                    path.parent.mkdir(parents=True, exist_ok=True)
                    path.write_bytes(pair[version])
            git(snapshot, "add", "-f", "--", ".", env=env)
            git(snapshot, "commit", "-q", "--allow-empty", "-m", "snapshot", env=env)
        run = subprocess.run(["java", "-jar", str(ASSETS / "diff-checkstyle-v0.0.3.jar"),
                              "-c", str(config), "--git-dir", str(snapshot),
                              "--base-rev", "HEAD~1"], cwd=config.parent, stdout=subprocess.PIPE,
                             stderr=subprocess.STDOUT, env=env)
        output = run.stdout.decode("utf-8", errors="replace").replace(str(snapshot) + "/", str(repo) + "/")
        print(output, end="")
        return run.returncode == 0 and "[ERROR]" not in output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("-d", required=True, type=Path, metavar="REPO")
    parser.add_argument("--config", type=Path, default=ASSETS / "megaos-java-checks.xml")
    modes = parser.add_mutually_exclusive_group(required=True)
    modes.add_argument("-m", action="store_true", help="working tree including untracked Java files")
    modes.add_argument("--staged", action="store_true", help="index contents only")
    modes.add_argument("--range", nargs=2, metavar=("BASE", "TIP"))
    modes.add_argument("-n", type=int, help="legacy shorthand for HEAD~N..HEAD")
    parser.add_argument("paths", nargs="*", help="optional literal repo-relative file paths")
    args = parser.parse_args()
    repo = Path(git(args.d, "rev-parse", "--show-toplevel").decode("utf-8", errors="surrogateescape").rstrip("\n"))
    tip = None
    if args.range or args.n is not None:
        if args.n is not None and args.n < 1:
            parser.error("-n must be positive")
        start, end = args.range or (f"HEAD~{args.n}", "HEAD")
        base = empty_tree(repo) if start == "EMPTY" else commit_id(repo, start)
        tip = commit_id(repo, end)
        mode = "range"
    else:
        # Compare the first pending commit against an empty tree.
        head = subprocess.run(["git", "-C", repo, "rev-parse", "--verify", "-q", "HEAD"],
                              stdout=subprocess.PIPE, check=False)
        if head.returncode not in (0, 1):
            head.check_returncode()
        base = head.stdout.decode("ascii").strip() if head.returncode == 0 else empty_tree(repo)
        mode = "worktree" if args.m else "index"
    pairs = list(java_pairs(repo, base, tip, mode, args.paths))
    scope = f"{mode} base={base}" + (f" tip={tip}" if tip else "")
    if not pairs:
        print(f"SKIP {scope}: no Java files added or modified")
        return 0
    print(f"Checking {scope}: {len(pairs)} Java file(s)", flush=True)
    passed = check(repo, pairs, args.config.resolve(strict=True))
    print(f"{'PASS' if passed else 'FAIL'} {scope}")
    return 0 if passed else 1


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ValueError, OSError, subprocess.CalledProcessError) as error:
        print(f"Checkstyle could not check the requested scope: {error}", file=sys.stderr)
        sys.exit(1)
