import { statSync } from "node:fs";
import { join } from "node:path";

const checks = [
  { file: "../custom_components/issue_reporter/static/dashboard/issue-reporter.js.gz", maxKb: 40, label: "dashboard" },
  { file: "../custom_components/issue_reporter/static/panel/issue-reporter-panel.js.gz", maxKb: 80, label: "panel" }
];

for (const { file, maxKb, label } of checks) {
  const bytes = statSync(join(process.cwd(), file)).size;
  const kb = bytes / 1024;
  console.log(`${label}: ${kb.toFixed(2)} KB gz (budget ${maxKb} KB)`);
  if (kb > maxKb) {
    console.error(`Budget exceeded for ${label}: ${kb.toFixed(2)} KB > ${maxKb} KB`);
    process.exit(1);
  }
}
