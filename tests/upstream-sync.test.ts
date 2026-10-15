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
