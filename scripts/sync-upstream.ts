import { spawn } from "node:child_process"
import path from "node:path"

const script = path.join(
  process.cwd(),
  "skills",
  "ce-sync-github-compound",
  "scripts",
  "sync_upstream.py",
)

const child = spawn("python3", [script, ...process.argv.slice(2)], {
  cwd: process.cwd(),
  stdio: "inherit",
})

child.on("error", (error) => {
  console.error(`无法启动同步脚本：${error.message}`)
  process.exitCode = 1
})
child.on("exit", (code, signal) => {
  if (signal) {
    console.error(`同步脚本被信号 ${signal} 终止`)
    process.exitCode = 1
  } else {
    process.exitCode = code ?? 1
  }
})
