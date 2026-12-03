const { existsSync } = require("node:fs");
const { join } = require("node:path");
const { spawnSync } = require("node:child_process");

const python = process.platform === "win32" ? join(".venv", "Scripts", "python.exe") : join(".venv", "bin", "python");
if (!existsSync(python)) {
  console.error("Backend environment is missing. Run npm run setup first.");
  process.exit(1);
}
const result = spawnSync(python, ["-m", "pytest", "backend/tests", "-q"], { stdio: "inherit" });
if (result.error) console.error(result.error.message);
process.exit(result.status ?? 1);
