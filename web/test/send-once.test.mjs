// Bấm đúp một nút ghi chỉ gửi một lệnh: `api()` gộp hai lệnh ghi giống hệt nhau khi lệnh đầu chưa có trả lời.
// Chạy: pnpm test.
import assert from "node:assert/strict";
import { afterEach, beforeEach, describe, test } from "node:test";
import { api, ApiError } from "@/lib/api/client";

const CHI_HUY = { actorId: "chi-huy-demo", role: "chi_huy" };
const realFetch = globalThis.fetch;
let calls = [];
let answers = [];
// Hook đặt trong describe: cả bộ chạy chung một tiến trình nên hook ở gốc tệp sẽ chạy cho ca của mọi tệp khác.
describe("gộp lệnh ghi giống nhau đang chờ trả lời", () => {
  beforeEach(() => {
    calls = [];
    answers = [];
    globalThis.fetch = (url, init) =>
      new Promise((resolve) => {
        calls.push(`${init.method} ${new URL(url).pathname}`);
        answers.push((status, body) => resolve(new Response(JSON.stringify(body), { status, headers: { "content-type": "application/json" } })));
      });
  });
  afterEach(() => {
    globalThis.fetch = realFetch;
  });
  const tick = () => new Promise((resolve) => setImmediate(resolve));
  const pause = (who = CHI_HUY, body) => api("/api/replay/pause", { method: "POST", identity: who, body });

  test("bấm đúp: một yêu cầu, cả hai chỗ gọi nhận cùng kết quả; xong rồi thì bấm lại được", async () => {
    const both = Promise.all([pause(), pause()]);
    await tick();
    assert.deepEqual(calls, ["POST /api/replay/pause"]);
    for (const answer of answers) answer(200, { paused: true });
    assert.deepEqual(await both, [{ paused: true }, { paused: true }]);

    const again = pause();
    await tick();
    assert.equal(calls.length, 2);
    answers.at(-1)(200, {});
    await again;
  });

  test("lệnh hỏng thì cả hai chỗ gọi đều biết, và lần bấm sau được gửi", async () => {
    const both = Promise.allSettled([pause(), pause()]);
    await tick();
    assert.equal(calls.length, 1);
    answers[0](409, { detail: "không cho phép" });
    for (const r of await both) assert.ok(r.reason instanceof ApiError && r.reason.status === 409);
    void pause();
    await tick();
    assert.equal(calls.length, 2);
  });

  test("khác nội dung, khác người hay chỉ đọc thì không gộp", async () => {
    void pause(CHI_HUY, { at: 1 });
    void pause(CHI_HUY, { at: 2 });
    void pause({ actorId: "truc-xa-demo", role: "truc_xa" }, { at: 1 });
    void api("/api/replay");
    void api("/api/replay");
    await tick();
    assert.equal(calls.length, 5);
  });
});
