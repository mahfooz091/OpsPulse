const { spawnSync } = require("node:child_process");
const { existsSync, readFileSync, writeFileSync } = require("node:fs");
const { createHash } = require("node:crypto");
const { join } = require("node:path");

const windows = process.platform === "win32";
const venvPython = windows ? join(".venv", "Scripts", "python.exe") : join(".venv", "bin", "python");
const npm = windows ? "npm.cmd" : "npm";

function run(command, args) {
  const result = spawnSync(command, args, { stdio: "inherit", shell: windows && command === npm });
  if (result.error || result.status !== 0) {
    console.error(`Failed to run ${command}: ${result.error?.message || `exit ${result.status}`}`);
    process.exit(result.status || 1);
  }
}

function hash(path) { return createHash("sha256").update(readFileSync(path)).digest("hex"); }
function ensureNpm(directory, lock, marker, binary) {
  const digest = hash(lock);
  if (existsSync(binary) && existsSync(marker) && readFileSync(marker, "utf8") === digest) return;
  run(npm, directory ? ["ci", "--prefix", directory] : ["ci"]);
  writeFileSync(marker, digest);
}

const [major, minor] = process.versions.node.split(".").map(Number);
if (!((major === 20 && minor >= 19) || (major === 22 && minor >= 13) || major >= 24)) {
  console.error("OpsPulse requires Node.js 20.19+, 22.13+, or 24+.");
  process.exit(1);
}
const candidates = windows ? [["py", ["-3"]], ["python", []], ["python3", []]] : [["python3", []], ["python", []]];
const selected = candidates.find(([command, args]) => spawnSync(command, [...args, "-c", "import sys; sys.exit(sys.version_info < (3, 10))"]).status === 0);
if (!selected) {
  console.error("OpsPulse requires Python 3.10 or newer on PATH.");
  process.exit(1);
}
ensureNpm("frontend", "frontend/package-lock.json", "frontend/node_modules/.opspulse-lock", "frontend/node_modules/.bin/vite" + (windows ? ".cmd" : ""));
if (!existsSync(venvPython)) run(selected[0], [...selected[1], "-m", "venv", ".venv"]);
const marker = ".venv/.opspulse-requirements";
const digest = hash("backend/requirements.txt");
const validPython = spawnSync(venvPython, ["-c", "import sys; sys.exit(sys.version_info < (3, 10))"]).status === 0;
if (!validPython) {
  console.error("The existing .venv does not contain a compatible Python interpreter. Recreate it with Python 3.10 or newer.");
  process.exit(1);
}
if (!existsSync(marker) || readFileSync(marker, "utf8") !== digest || spawnSync(venvPython, ["-c", "import fastapi, uvicorn, pytest"]).status !== 0) {
  run(venvPython, ["-m", "pip", "install", "-r", "backend/requirements.txt"]);
  writeFileSync(marker, digest);
}
console.log("OpsPulse dependencies are ready.");
