// Rút mạng khi bàn trực đang mở: máy chủ ở ngay trên máy nên đọc và ghi phải chạy tiếp, không đứng chờ có Internet.
// Chạy: pnpm test.
import assert from "node:assert/strict";
import { after, afterEach, describe, test } from "node:test";
import { MutationObserver, onlineManager, QueryObserver } from "@tanstack/react-query";
import { fetchFile } from "@/lib/api/file";
import { setSessionGate } from "@/lib/api/client";
import { makeQueryClient } from "@/components/query-client";

const realFetch = globalThis.fetch;
// Hook đặt trong describe: cả bộ chạy chung một tiến trình nên hook ở gốc tệp sẽ chạy cho ca của mọi tệp khác.
describe("bàn trực khi mất Internet", () => {
  after(() => onlineManager.setOnline(true));
  afterEach(() => {
    globalThis.fetch = realFetch;
    setSessionGate(null);
  });

  test("trình duyệt báo mất mạng: truy vấn và lệnh ghi vẫn chạy ngay", async () => {
    const client = makeQueryClient();
    onlineManager.setOnline(false);
    let reads = 0;
    const query = new QueryObserver(client, { queryKey: ["incidents"], queryFn: async () => ++reads });
    const stop = query.subscribe(() => {});
    const approve = new MutationObserver(client, { mutationFn: async () => "đã duyệt" });
    const result = await Promise.race([approve.mutate(), new Promise((r) => setTimeout(() => r("treo"), 500))]);
    assert.equal(result, "đã duyệt");
    assert.equal(reads, 1);
    assert.equal(query.getCurrentResult().fetchStatus, "idle");
    stop();
    client.clear();
  });

  test("chế độ đăng nhập: tải tệp cũng gửi phiên như mọi lời gọi khác", async () => {
    const seen = [];
    globalThis.fetch = async (_url, init) => {
      seen.push(init.credentials);
      return new Response("x");
    };
    setSessionGate({ credentials: async () => "include", unauthorized: async () => false, signedMode: () => true });
    await fetchFile("/api/ledger/export", { actorId: "a", role: "chi_huy" });
    assert.deepEqual(seen, ["include"]);
  });
});
