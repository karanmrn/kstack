const { spawnSync } = require("node:child_process");

const result = spawnSync("depcruise", ["--output-type", "json", ...process.argv.slice(2)], {
  encoding: "utf8",
  shell: process.platform === "win32",
});
if (result.error || result.status !== 0) {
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
if (summary.violations.some((violation) => violation.rule.severity === "error")) process.exit(1);
