const net = require("node:net");
const { spawn, spawnSync } = require("node:child_process");

function available(port, host) {
  return new Promise((resolve) => {
    const server = net.createServer();
    server.once("error", (error) => resolve(["EAFNOSUPPORT", "EADDRNOTAVAIL"].includes(error.code)));
    server.listen(port, host, () => server.close(() => resolve(true)));
  });
}

async function main() {
  for (const port of [5173, 8000]) {
    if (!(await available(port, "127.0.0.1")) || !(await available(port, "::1"))) {
      console.error(`Port ${port} is already in use. Stop the application using it, then run npm start again.`);
      process.exitCode = 1;
      return;
    }
  }
  const setup = spawnSync(process.execPath, ["scripts/setup.js"], { stdio: "inherit" });
  if (setup.error || setup.status !== 0) {
    console.error(`Setup failed: ${setup.error?.message || `exit ${setup.status}`}`);
    process.exitCode = setup.status || 1;
    return;
  }
  console.log("Starting dashboard: http://localhost:5173/  |  API: http://127.0.0.1:8000/docs");
  const npm = process.platform === "win32" ? "npm.cmd" : "npm";
  const child = spawn(npm, ["run", "dev"], { stdio: "inherit", shell: process.platform === "win32" });
  // Ctrl+C already reaches the foreground process group; do not forward it twice.
  process.on("SIGINT", () => {});
  process.on("SIGTERM", () => child.kill("SIGTERM"));
  child.on("error", (error) => { console.error(error.message); process.exitCode = 1; });
  child.on("exit", (code, signal) => { process.exitCode = signal ? 0 : code ?? 1; });
}
main().catch((error) => { console.error(error.message); process.exitCode = 1; });
