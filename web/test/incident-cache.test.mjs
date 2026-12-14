// Gộp sự kiện SSE vào bộ đệm hàng đợi khi khóa truy vấn đã tách theo người xem: SSE phát chung nên luôn che đề xuất
// của máy, không được đè bản mà người này vừa mở ra sau khi tự đánh giá. Chạy: pnpm test.
import assert from "node:assert/strict";
import { describe, test } from "node:test";
import { mergeIncident, viewerKey } from "@/lib/api/incident-cache";

function inc(id, over = {}) {
  return { incident_id: id, priority: "P1", state: "TRIAGED", ...over };
}

describe("viewerKey", () => {
  test("hai danh tính khác nhau cho hai khóa khác nhau", () => {
    const trucXa = viewerKey({ actorId: "truc-xa-demo", role: "truc_xa" });
    const chiHuy = viewerKey({ actorId: "chi-huy-demo", role: "chi_huy" });
    assert.deepEqual(trucXa, ["truc_xa", "truc-xa-demo"]);
    assert.deepEqual(chiHuy, ["chi_huy", "chi-huy-demo"]);
    assert.notDeepEqual(trucXa, chiHuy);
  });
});

describe("mergeIncident", () => {
  test("a. bộ đệm chưa có danh sách thì trả undefined", () => {
    assert.equal(mergeIncident(undefined, inc("a")), undefined);
  });

  test("b. sự vụ chưa có trong danh sách thì thêm vào cuối", () => {
    const old = [inc("a")];
    const next = mergeIncident(old, inc("b"));
    assert.deepEqual(next?.map((x) => x.incident_id), ["a", "b"]);
    assert.notEqual(next, old);
  });

  test("c. SSE còn che (blind_pending) không đè dòng người này đã được xem", () => {
    const old = [inc("a", { priority: "P1" }), inc("b")];
    const view = inc("a", { priority: null, blind_pending: true });
    const next = mergeIncident(old, view);
    assert.equal(next, old);
    assert.equal(next?.[0].priority, "P1");
  });

  test("d. còn lại thì thay đúng dòng đó, giữ nguyên các dòng khác", () => {
    const old = [inc("a", { blind_pending: true, priority: null }), inc("b")];
    const view = inc("a", { priority: "P1", blind_pending: false });
    const next = mergeIncident(old, view);
    assert.deepEqual(next?.map((x) => x.incident_id), ["a", "b"]);
    assert.equal(next?.[0].priority, "P1");
    assert.equal(next?.[0].blind_pending, false);
    assert.equal(next?.[1], old[1]);
  });

  test("chế độ tắt (không có blind_pending ở cả hai) thì thay như cũ", () => {
    const old = [inc("a", { priority: "P1" })];
    const view = inc("a", { priority: "P2" });
    const next = mergeIncident(old, view);
    assert.equal(next?.[0].priority, "P2");
  });

  test("sự vụ mới mà SSE có cờ che thì vẫn thêm, không bỏ", () => {
    const next = mergeIncident([inc("a")], inc("b", { blind_pending: true }));
    assert.deepEqual(next?.map((x) => x.incident_id), ["a", "b"]);
  });
});
