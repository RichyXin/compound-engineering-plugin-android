import { afterEach, beforeEach, expect, setDefaultTimeout, test } from "bun:test";
import { spawnSync } from "node:child_process";
import { mkdtempSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join, resolve } from "node:path";

const checker = resolve(import.meta.dir, "../../skills/ce-code-review/scripts/local/java_check_style/diff-checkstyle.sh");
const badLine = "    // " + "x".repeat(110);
setDefaultTimeout(30_000);
const env = {
  PATH: process.env.PATH,
  JAVA_HOME: process.env.JAVA_HOME,
  TMPDIR: process.env.TMPDIR,
  TMP: process.env.TMP,
  TEMP: process.env.TEMP,
  SystemRoot: process.env.SystemRoot,
  WINDIR: process.env.WINDIR,
  GIT_CONFIG_NOSYSTEM: "1",
  GIT_CONFIG_GLOBAL: process.platform === "win32" ? "NUL" : "/dev/null",
};
let repo: string;
function git(...args: string[]) {
  const result = spawnSync("git", ["-C", repo, ...args], { encoding: "utf8", env });
  if (result.status !== 0) throw new Error(result.stderr);
  return result.stdout.trim();
}
function check(args: string[], status: number, message: string) {
  const result = spawnSync("bash", [checker, "-d", repo, ...args], { encoding: "utf8", env });
  const output = result.stdout + result.stderr;
  expect(output).toContain(message);
  expect(result.status).toBe(status);
}
function sample(...lines: string[]) {
  writeFileSync(join(repo, "Sample.java"), ["class Sample {", ...lines, "}", ""].join("\n"));
}
beforeEach(() => {
  repo = mkdtempSync(join(tmpdir(), "java check-"));
  git("init", "--quiet", "--template=", "--initial-branch=main");
  git("config", "user.name", "Fixture");
  git("config", "user.email", "fixture@example.com");
  git("config", "commit.gpgSign", "false");
});
afterEach(() => rmSync(repo, { recursive: true, force: true }));

test("partial staging checks indexed Java, including on the first commit", () => {
  sample(badLine);
  git("add", "--", "Sample.java");
  sample();
  check(["--staged", "--", "Sample.java"], 1, "[LineLength]");
  check(["-m"], 0, "PASS worktree");
  git("add", "--", "Sample.java");
  sample(badLine);
  check(["--staged"], 0, "PASS index");
  check(["-m"], 1, "[LineLength]");
});

test("published range checks the selected commit even after the violation was fixed", () => {
  sample();
  git("add", ".");
  git("commit", "-qm", "baseline");
  const base = git("rev-parse", "HEAD");
  sample(badLine);
  git("commit", "-qam", "violation");
  const tip = git("rev-parse", "HEAD");
  sample();
  git("commit", "-qam", "later fix");
  check(["-m"], 0, "SKIP worktree");
  check(["--range", base, tip], 1, "[LineLength]");
  check(["-n", "1"], 0, "PASS range");
  check(["--range", "no-such-ref", tip], 1, "check the requested scope");
});

test("working-tree scope retains HEAD as baseline when a tracked file leaves the index", () => {
  sample(badLine);
  git("add", "--", "Sample.java");
  git("commit", "-qm", "historical issue");
  sample(badLine, "    int value;");
  check(["-m"], 0, "PASS worktree");
  git("rm", "--cached", "--", "Sample.java");
  check(["-m"], 0, "PASS worktree");
  check(["--staged"], 0, "SKIP index");
});

test("changed lines, named groups, untracked Java, and project rules", () => {
  sample(badLine);
  git("add", ".");
  git("commit", "-qm", "historical issue");
  sample(badLine, "    int value;");
  git("add", "--", "Sample.java");
  writeFileSync(join(repo, "Other name.java"), "class Other {\n" + badLine + "\n}\n");
  check(["-m"], 1, "Other name.java:2:");
  check(["--staged", "--", "Sample.java"], 0, "PASS index");
  writeFileSync(join(repo, "rules.xml"), [
    '<?xml version="1.0"?>',
    '<!DOCTYPE module PUBLIC "-//Checkstyle//DTD Checkstyle Configuration 1.3//EN" "https://checkstyle.org/dtds/configuration_1_3.dtd">',
    '<module name="Checker"><module name="TreeWalker"><module name="LineLength"><property name="max" value="8"/></module></module></module>',
  ].join("\n"));
  check(["--staged", "--config", join(repo, "rules.xml")], 1, "Sample.java:3:");
  writeFileSync(join(repo, "Only.kt"), "class Only\n");
  git("add", "--", "Only.kt");
  check(["--staged", "--", "Only.kt"], 0, "SKIP index");
});
