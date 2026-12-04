import { afterEach, describe, expect, test } from "bun:test"
import { mkdtemp, mkdir, readFile, writeFile } from "node:fs/promises"
import os from "node:os"
import path from "node:path"

const roots: string[] = []

async function fixture() {
  const root = await mkdtemp(path.join(os.tmpdir(), "ce-upstream-sync-"))
  roots.push(root)
  const upstream = path.join(root, "upstream")
  const target = path.join(root, "skills")
  await mkdir(path.join(upstream, "skills", "ce-alpha"), { recursive: true })
  await mkdir(path.join(upstream, "skills", "ce-new"), { recursive: true })
  await mkdir(path.join(target, "ce-alpha"), { recursive: true })
  await mkdir(path.join(target, "ce-alpha", "references", "local"), { recursive: true })
  await mkdir(path.join(target, "ce-alpha", "scripts", "local"), { recursive: true })
  await mkdir(path.join(target, "ce-local"), { recursive: true })
  await writeFile(
    path.join(upstream, "skills", "ce-alpha", "SKILL.md"),
    "---\nname: ce-alpha\ndescription: Alpha\n---\n\nEnglish revision\n",
  )
  await writeFile(path.join(target, "ce-alpha", "references", "local", "android.md"), "较长 Android 适配\n")
  await writeFile(path.join(target, "ce-alpha", "scripts", "local", "check.py"), "print('local')\n")
  await writeFile(
    path.join(upstream, "skills", "ce-new", "SKILL.md"),
    "---\nname: ce-new\ndescription: New\n---\n\nNew English skill\n",
  )
  await writeFile(
    path.join(target, "ce-alpha", "SKILL.md"),
    "---\nname: ce-alpha\ndescription: Alpha\n---\n\n<!-- ce-local:start skill=ce-alpha id=android anchor=frontmatter-end lang=zh-CN -->\nAndroid 适配\n<!-- ce-local:end skill=ce-alpha id=android -->\n\nOld English\n",
  )
  await writeFile(path.join(target, "ce-local", "SKILL.md"), "---\nname: ce-local\ndescription: Local\n---\n\n本地 skill\n")
  const manifest = path.join(root, "upstream-sync.yaml")
  await writeFile(
    manifest,
    "inventory:\n  local_only_skills:\n    - ce-local\n",
  )
  return { root, upstream, target, manifest }
}

async function runSync(args: string[]) {
  const proc = Bun.spawn(["python3", path.join(process.cwd(), "skills/ce-sync-github-compound/scripts/sync_upstream.py"), ...args], {
    cwd: process.cwd(), stdout: "pipe", stderr: "pipe",
  })
  return { code: await proc.exited, stdout: await new Response(proc.stdout).text() }
}

afterEach(async () => {
  for (const root of roots.splice(0)) await Bun.$`rm -rf ${root}`.quiet()
})

describe("derived skill upstream synchronizer", () => {
  test("adopts upstream additions and preserves local Chinese blocks", async () => {
    const f = await fixture()
    const result = await runSync(["--upstream", f.upstream, "--target", f.target, "--manifest", f.manifest, "--apply"])
    expect(result.code).toBe(0)
    const alpha = await readFile(path.join(f.target, "ce-alpha", "SKILL.md"), "utf8")
    expect(alpha).toContain("English revision")
    expect(alpha).toContain("Android 适配")
    expect(await readFile(path.join(f.target, "ce-alpha", "references", "local", "android.md"), "utf8")).toContain("较长 Android 适配")
    expect(await readFile(path.join(f.target, "ce-alpha", "scripts", "local", "check.py"), "utf8")).toContain("local")
    expect(await readFile(path.join(f.target, "ce-new", "SKILL.md"), "utf8")).toContain("New English skill")
    expect(await readFile(path.join(f.target, "ce-local", "SKILL.md"), "utf8")).toContain("本地 skill")
  })

  test("blocks malformed local markers without changing the target", async () => {
    const f = await fixture()
    const before = await readFile(path.join(f.target, "ce-alpha", "SKILL.md"), "utf8")
    await writeFile(path.join(f.target, "ce-alpha", "SKILL.md"), before.replace("<!-- ce-local:end", "<!-- broken-end"))
    const result = await runSync(["--upstream", f.upstream, "--target", f.target, "--manifest", f.manifest, "--apply"])
    expect(result.code).toBe(2)
    expect(await readFile(path.join(f.target, "ce-alpha", "SKILL.md"), "utf8")).toContain("<!-- broken-end")
  })
})

test("integrates the complete tagged release and preserves the derived history and local files", async () => {
  const f = await fixture()
  const git = (cwd: string, ...args: string[]) => {
    const run = Bun.spawnSync(["git", "-c", "user.name=Fixture", "-c", "user.email=fixture@example.org",
      "-c", "commit.gpgsign=false", ...args], { cwd })
    if (run.exitCode) throw new Error(run.stderr.toString())
    return run.stdout.toString().trim()
  }
  await writeFile(path.join(f.upstream, "package.json"), '{"version":"1.0.0"}')
  git(f.upstream, "init", "-q")
  git(f.upstream, "add", ".")
  git(f.upstream, "commit", "-qm", "baseline")
  const baseline = git(f.upstream, "rev-parse", "HEAD")
  const repo = path.join(f.root, "derived")
  git(f.root, "clone", "-q", f.upstream, repo)
  await mkdir(path.join(repo, ".compound-engineering"))
  const manifest = path.join(repo, ".compound-engineering/upstream-sync.yaml")
  const state = path.join(repo, ".compound-engineering/SYNC_STATE.json")
  await writeFile(manifest, "inventory:\n  local_only_skills:\n    - ce-local\n")
  await writeFile(state, JSON.stringify({last_upstream_commit: baseline}))
  await mkdir(path.join(repo, "skills/ce-local"))
  await writeFile(path.join(repo, "skills/ce-local/SKILL.md"), "---\nname: ce-local\n---\n本地工作\n")
  git(repo, "add", ".")
  git(repo, "commit", "-qm", "local adaptation")
  await writeFile(path.join(f.upstream, "cli.ts"), "export const stable = true\n")
  git(f.upstream, "add", ".")
  git(f.upstream, "commit", "-qm", "release")
  git(f.upstream, "tag", "compound-engineering-v1.0.0")
  const args = ["--upstream", f.upstream, "--target", path.join(repo, "skills"), "--manifest", manifest]
  expect(JSON.parse((await runSync(args)).stdout).status).toBe("available")
  expect(git(repo, "status", "--porcelain")).toBe("")
  git(repo, "config", "user.name", "Fixture")
  git(repo, "config", "user.email", "fixture@example.org")
  expect((await runSync([...args, "--apply"])).code).toBe(0)
  expect(await readFile(path.join(repo, "cli.ts"), "utf8")).toContain("stable")
  expect(JSON.parse(await readFile(state, "utf8")).inventory.total_skills).toBe(3)
  git(repo, "add", "-u")
  git(repo, "commit", "-qm", "integrate stable")
  expect(git(repo, "rev-parse", "HEAD^2")).toBe(git(f.upstream, "rev-parse", "HEAD"))
  expect(JSON.parse((await runSync([...args, "--apply"])).stdout).status).toBe("current")
  expect(git(repo, "status", "--porcelain")).toBe("")
})
