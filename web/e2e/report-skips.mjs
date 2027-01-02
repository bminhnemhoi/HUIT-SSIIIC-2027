/**
 * Đọc báo cáo JSON của Playwright (`playwright-report/results.json`), in số ca và thất bại nếu có ca bị bỏ qua
 * (F12 T055: với máy chủ giả, mục tiêu là 0 ca bỏ qua). Ghi thêm vào $GITHUB_STEP_SUMMARY khi chạy trong CI.
 * Chạy: `node e2e/report-skips.mjs [đường-dẫn-báo-cáo]`.
 */
import { appendFileSync, readFileSync } from "node:fs";

const file = process.argv[2] ?? "playwright-report/results.json";
const report = JSON.parse(readFileSync(file, "utf8"));
const counts = { passed: 0, failed: 0, skipped: 0, flaky: 0 };

function walk(suite) {
  for (const spec of suite.specs ?? []) {
    for (const t of spec.tests ?? []) {
      if (t.status === "expected") counts.passed++;
      else if (t.status === "skipped") counts.skipped++;
      else if (t.status === "flaky") counts.flaky++;
      else counts.failed++;
    }
  }
  for (const child of suite.suites ?? []) walk(child);
}
for (const suite of report.suites ?? []) walk(suite);

const line = `Kiểm thử trình duyệt (máy chủ giả): ${counts.passed} đạt, ${counts.failed} lỗi, ${counts.skipped} bỏ qua, ${counts.flaky} không ổn định`;
console.log(line);
if (process.env.GITHUB_STEP_SUMMARY) appendFileSync(process.env.GITHUB_STEP_SUMMARY, `### e2e\n\n${line}\n`);
if (counts.skipped > 0 || counts.passed === 0) {
  console.error(`LỖI: ${counts.skipped} ca bị bỏ qua, ${counts.passed} ca đạt; với máy chủ giả không ca nào được bỏ qua.`);
  process.exit(1);
}
