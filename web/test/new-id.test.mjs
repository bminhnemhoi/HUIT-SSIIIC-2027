import assert from "node:assert/strict";
import { readdirSync, readFileSync } from "node:fs";
import { join } from "node:path";
import { test } from "node:test";
import { fileURLToPath } from "node:url";

import { newId } from "../src/lib/new-id.ts";

const UUID_V4 = /^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/;

test("điện thoại vào bằng http:// qua Wi-Fi không có randomUUID: vẫn tạo được mã, không trùng", () => {
  const insecure = { getRandomValues: (a) => crypto.getRandomValues(a) };
  const ids = Array.from({ length: 1000 }, () => newId(insecure));
  for (const id of ids) assert.match(id, UUID_V4);
  assert.equal(new Set(ids).size, ids.length);
});

test("trình duyệt có randomUUID thì dùng luôn", () => {
  assert.equal(newId({ randomUUID: () => "co-san", getRandomValues: () => assert.fail() }), "co-san");
  assert.match(newId(), UUID_V4);
});

test("không màn hình nào gọi thẳng crypto.randomUUID", () => {
  const src = fileURLToPath(new URL("../src", import.meta.url));
  const direct = readdirSync(src, { recursive: true, encoding: "utf8" })
    .filter((f) => /\.tsx?$/.test(f) && !f.endsWith("new-id.ts"))
    .filter((f) => readFileSync(join(src, f), "utf8").includes("randomUUID"));
  assert.deepEqual(direct, []);
});
