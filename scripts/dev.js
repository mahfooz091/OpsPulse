const { spawn } = require("node:child_process");
const { existsSync } = require("node:fs");
const { join } = require("node:path");

const windows = process.platform === "win32";
const python = windows ? join(".venv", "Scripts", "python.exe") : join(".venv", "bin", "python");
const vite = join("frontend", "node_modules", "vite", "bin", "vite.js");
if (!existsSync(python) || !existsSync(vite)) {
  console.error("Dependencies are missing. Run npm run setup first.");
  process.exit(1);
}

const options = { stdio: "inherit", detached: !windows };
const children = [
  spawn(python, ["-m", "uvicorn", "backend.main:app", "--host", "127.0.0.1", "--port", "8000"], options),
  spawn(process.execPath, ["node_modules/vite/bin/vite.js"], { ...options, cwd: "frontend" }),
];
let stopping = false;
let remaining = children.length;
let exitCode = 0;
function stop(code) {
  if (stopping) return;
  stopping = true;
  exitCode = code;
  for (const child of children) if (child.exitCode === null && child.signalCode === null) child.kill("SIGTERM");
}
for (const child of children) {
  child.on("error", (error) => { console.error(error.message); stop(1); });
  child.on("close", () => {
    remaining -= 1;
    if (!stopping) stop(1);
    if (remaining === 0) process.exitCode = exitCode;
  });
}
process.on("SIGINT", () => stop(0));
process.on("SIGTERM", () => stop(0));
