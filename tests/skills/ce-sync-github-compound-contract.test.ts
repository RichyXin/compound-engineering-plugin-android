import { describe, expect, test } from "bun:test"
import { readFileSync, readdirSync, statSync } from "node:fs"
import path from "node:path"
import { load } from "js-yaml"

const root = path.join(import.meta.dir, "..", "..")

describe("derived skill source contract", () => {
  test("manifest declares five local-only skills and the inventory matches the recorded stable release", () => {
    const manifest = load(readFileSync(path.join(root, ".compound-engineering/upstream-sync.yaml"), "utf8")) as any
    const local = manifest.inventory.local_only_skills as string[]
    const skills = readdirSync(path.join(root, "skills")).filter((name) => {
      try { return statSync(path.join(root, "skills", name, "SKILL.md")).isFile() } catch { return false }
    })
    expect(local).toHaveLength(5)
    expect(new Set(local).size).toBe(5)
    const state = JSON.parse(readFileSync(path.join(root, ".compound-engineering/SYNC_STATE.json"), "utf8"))
    expect(skills.sort()).toEqual(Object.keys(state.skills).sort())
    expect(skills).toHaveLength(state.inventory.upstream_skills + local.length)
    expect(skills.filter((name) => local.includes(name))).toHaveLength(5)
  })

  test("local blocks have paired machine-readable markers and Chinese content", () => {
    const start = /^<!-- ce-local:start skill=([a-z0-9-]+) id=([a-z0-9-]+) anchor=([a-z0-9-]+) lang=zh-CN -->$/
    const end = /^<!-- ce-local:end skill=([a-z0-9-]+) id=([a-z0-9-]+) -->$/
    for (const name of readdirSync(path.join(root, "skills"))) {
      const file = path.join(root, "skills", name, "SKILL.md")
      try { statSync(file) } catch { continue }
      const lines = readFileSync(file, "utf8").split(/\r?\n/)
      const starts = lines.flatMap((line) => { const m = line.match(start); return m ? [m] : [] })
      const ends = lines.flatMap((line) => { const m = line.match(end); return m ? [m] : [] })
      expect(starts.length).toBe(ends.length)
      for (const marker of starts) {
        const index = lines.indexOf(marker[0])
        const close = lines.findIndex((line, i) => i > index && end.test(line))
        expect(close).toBeGreaterThan(index)
        expect(lines.slice(index + 1, close).join("\n")).toMatch(/[\u4e00-\u9fff]/)
      }
    }
  })
})
