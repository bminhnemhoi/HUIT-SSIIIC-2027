// CI chạy bộ trình duyệt với máy chủ giả và coi ca bị bỏ qua là lỗi. Ca nào tự bỏ qua ở chế độ đó thì cả tệp phải nằm trong
// testIgnore của playwright.config.ts; ở đây bắt ngay lúc `pnpm test`, không đợi hết lượt trình duyệt.
import assert from "node:assert/strict";
import { readdirSync, readFileSync } from "node:fs";
import { test } from "node:test";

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

test("tệp viết cho máy chủ giả không nằm trong testIgnore, nếu không CI xanh mà ca không chạy", () => {
  const forMock = [...ignored].filter((name) => /\bmockReset\(|\/__mock\//.test(readFileSync(new URL(`e2e/${name}`, WEB), "utf8")));
  assert.deepEqual(forMock, []);
});
