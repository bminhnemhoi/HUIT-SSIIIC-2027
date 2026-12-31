import assert from "node:assert/strict";
import { test } from "node:test";

test("đăng nhập dùng phiên máy chủ, không kèm danh tính demo khi đọc hoặc nghe", async () => {
  const saved = process.env.NEXT_PUBLIC_AUTH_MODE;
  const original = globalThis.fetch;
  try {
    process.env.NEXT_PUBLIC_AUTH_MODE = "login";
    const client = await import("../src/lib/api/client.ts?session-mode");
    const requests = [];
    globalThis.fetch = async (_, init) => {
      requests.push(init);
      return new Response("ok");
    };
    const identity = { actorId: "demo", role: "truc_xa" };
    await client.api("/api/outbox", { identity });
    await client.fetchAudioBlob("msg-1", identity);
    assert.equal(requests.length, 2);
    for (const req of requests) {
      assert.equal(req.credentials, "include");
      assert.equal(req.cache, "no-store");
      assert.equal(new Headers(req.headers).has("X-Actor-Id"), false);
      assert.equal(new Headers(req.headers).has("X-Actor-Role"), false);
    }
  } finally {
    globalThis.fetch = original;
    if (saved === undefined) delete process.env.NEXT_PUBLIC_AUTH_MODE;
    else process.env.NEXT_PUBLIC_AUTH_MODE = saved;
  }
});
