// CI chạy bộ trình duyệt với máy chủ giả và coi ca bị bỏ qua là lỗi. Ca nào tự bỏ qua ở chế độ đó thì cả tệp phải nằm trong
// testIgnore của playwright.config.ts; ở đây bắt ngay lúc `pnpm test`, không đợi hết lượt trình duyệt.
import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { mkdtempSync, readdirSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { test } from "node:test";
import { fileURLToPath } from "node:url";

const WEB = new URL("..", import.meta.url);
const config = readFileSync(new URL("playwright.config.ts", WEB), "utf8");
const ignored = new Set([...config.split("testIgnore: MOCK")[1].split("]")[0].matchAll(/"\*\*\/([^"]+)"/g)].map((m) => m[1]));

test("tệp có ca bỏ qua ở chế độ máy chủ giả đều nằm trong testIgnore", () => {
  assert.ok(ignored.size >= 10, "không đọc được testIgnore");
  const specs = readdirSync(new URL("e2e/", WEB)).filter((name) => name.endsWith(".spec.ts"));
  const skipping = specs.filter((name) =>
    /test\.skip\(\s*(Boolean\()?\s*process\.env\.E2E_MOCK/.test(readFileSync(new URL(`e2e/${name}`, WEB), "utf8")),
  );
  assert.deepEqual(skipping.filter((name) => !ignored.has(name)), []);
  assert.deepEqual([...ignored].filter((name) => !specs.includes(name)), [], "testIgnore ghi tệp không còn");
});

test("bước đếm ca bỏ qua của CI đỏ khi có ca bỏ qua hoặc không ca nào chạy (F27 T054)", () => {
  const dir = mkdtempSync(join(tmpdir(), "bo-qua-"));
  const file = join(dir, "results.json");
  const env = { ...process.env, GITHUB_STEP_SUMMARY: "" };
  const exit = (...statuses) => {
    writeFileSync(file, JSON.stringify({ suites: [{ suites: [{ specs: statuses.map((status) => ({ tests: [{ status }] })) }] }] }));
    return spawnSync(process.execPath, [fileURLToPath(new URL("e2e/report-skips.mjs", WEB)), file], { env }).status;
  };
  try {
    assert.deepEqual([exit("expected", "expected"), exit("expected", "skipped"), exit("skipped", "skipped"), exit()], [0, 1, 1, 1]);
  } finally {
    rmSync(dir, { recursive: true });
  }
});
