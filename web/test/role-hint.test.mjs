// Câu chỉ đường cho người không đủ vai: demo thì đổi vai ngay trên màn, có đăng nhập thì ô đổi vai không còn, phải nhờ
// người khác. Chạy: pnpm test.
import assert from "node:assert/strict";
import { readdirSync, readFileSync } from "node:fs";
import { test } from "node:test";
import { signIn, signOut } from "@/lib/auth";
import { roleHint } from "@/lib/identity";

const SRC = new URL("../src/", import.meta.url);

test("có phiên đăng nhập thì không bảo đổi vai demo", async () => {
  const realFetch = globalThis.fetch;
  const me = { user_id: "truc-xa-a", display_name: "", role: "truc_xa", communes: [], expires_at: new Date(Date.now() + 3600_000).toISOString() };
  globalThis.fetch = async (url) => (String(url).endsWith("/logout") ? new Response(null, { status: 204 }) : Response.json(me));
  try {
    assert.equal(roleHint(), "Đổi vai trò demo ở thanh trên.");
    await signIn("truc-xa-a", "chuoi-thu-nghiem");
    assert.equal(roleHint(), "Nhờ người có vai đó thao tác.");
  } finally {
    await signOut(); // ca hỏng giữa chừng cũng phải tắt hẹn giờ hết phiên, không thì cả bộ treo
    globalThis.fetch = realFetch;
  }
  assert.equal(roleHint(), "Đổi vai trò demo ở thanh trên.");
});

test("màn nào cũng lấy câu đó từ roleHint, không viết cứng", () => {
  const files = readdirSync(SRC, { recursive: true, encoding: "utf8" }).filter((f) => /\.tsx?$/.test(f));
  assert.ok(files.length > 100, "không đọc được cây mã");
  const wrote = files.filter((f) => /đổi vai trò demo/i.test(readFileSync(new URL(f.replaceAll("\\", "/"), SRC), "utf8")));
  assert.deepEqual(wrote.map((f) => f.replaceAll("\\", "/")), ["lib/identity.ts"]);
});
