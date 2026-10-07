import { execFileSync } from "node:child_process";
import path from "node:path";

const root = path.resolve(import.meta.dirname, "..");

function run(command, args) {
  return execFileSync(command, args, {
    cwd: root,
    encoding: "utf8",
    stdio: ["ignore", "pipe", "pipe"],
  }).trim();
}

process.stdout.write(run(process.execPath, ["scripts/context-check.mjs"]) + "\n");

try {
  run("git", ["diff", "--check"]);
  console.log("- git diff --check passed");
} catch {
  console.error("- git diff --check failed");
  process.exit(1);
}

let status = "";
try {
  status = run("git", ["status", "--short"]);
} catch {
  status = "(not a git repository yet)";
}

console.log("\nContext checkpoint OK.");
console.log(status || "- working tree clean");
console.log("- verify rolling memory reflects the current project state");
