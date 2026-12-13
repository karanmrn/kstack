const { spawnSync } = require("node:child_process");

let version;
try {
  version = require(require.resolve("typescript/package.json", { paths: [process.cwd()] })).version;
} catch {
  console.error("Cannot find the project's TypeScript installation");
  process.exit(1);
}
const match = /^(\d+)\.(\d+)\.\d+$/.exec(version);
if (!match || !(Number(match[1]) >= 2 && Number(match[1]) < 7 || Number(match[1]) === 7 && Number(match[2]) >= 1)) {
  console.error(`Unsupported TypeScript version: ${version}`);
  process.exit(1);
}

const result = spawnSync("depcruise", ["--output-type", "json", ...process.argv.slice(2)], {
  encoding: "utf8",
  maxBuffer: Infinity,
  shell: process.platform === "win32",
});
if (result.error || !result.stdout) {
  process.stderr.write(result.stderr || String(result.error || "dependency-cruiser failed") + "\n");
  process.exit(result.status || 1);
}
let report;
try {
  report = JSON.parse(result.stdout);
} catch {
  console.error("dependency-cruiser returned invalid JSON");
  process.exit(1);
}
const summary = report.summary;
if (!summary || !Number.isInteger(summary.totalCruised) || summary.totalCruised < 1 || !Array.isArray(summary.violations)) {
  console.error("dependency-cruiser reported no modules or an invalid summary");
  process.exit(1);
}
for (const violation of summary.violations) {
  console.error(`${violation.rule.severity}: ${violation.rule.name}: ${violation.from} -> ${violation.to}`);
}
console.log(`${summary.totalCruised} modules cruised`);
if (result.stderr) process.stderr.write(result.stderr);
if (result.status !== 0 || summary.violations.some((violation) => violation.rule.severity === "error")) process.exit(result.status || 1);
