const { existsSync } = require("node:fs");
const { join } = require("node:path");
const { spawn } = require("node:child_process");

const windows = process.platform === "win32";
const python = windows ? join(".venv", "Scripts", "python.exe") : join(".venv", "bin", "python");
if (!existsSync(python)) {
  console.error("Backend environment is missing. Run npm run setup first.");
  process.exit(1);
}
spawn(python, ["-m", "uvicorn", "backend.main:app", "--host", "127.0.0.1", "--port", "8000", "--reload"], { stdio: "inherit" })
  .on("exit", (code) => process.exit(code || 0));
