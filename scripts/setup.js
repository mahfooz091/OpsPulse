const { spawnSync } = require("node:child_process");
const { existsSync } = require("node:fs");
const { join } = require("node:path");

const windows = process.platform === "win32";
const python = windows ? "python" : "python3";
const venvPython = windows ? join(".venv", "Scripts", "python.exe") : join(".venv", "bin", "python");

function run(command, args) {
  const result = spawnSync(command, args, { stdio: "inherit", shell: windows });
  if (result.status !== 0) process.exit(result.status || 1);
}

run("npm", ["install"]);
run("npm", ["install", "--prefix", "frontend"]);
if (!existsSync(venvPython)) run(python, ["-m", "venv", ".venv"]);
run(venvPython, ["-m", "pip", "install", "-r", "backend/requirements.txt"]);
console.log("\nOpsPulse setup complete. Run: npm run dev");
