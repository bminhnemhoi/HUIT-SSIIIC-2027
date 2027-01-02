// Gộp sự kiện SSE vào bộ đệm hàng đợi khi khóa truy vấn đã tách theo người xem: SSE phát chung nên luôn che đề xuất
// của máy, không được đè bản mà người này vừa mở ra sau khi tự đánh giá. Hàng đợi phải giữ đúng thứ tự của máy chủ
// (F12 T023, triage/scoring.py:sort_key và service/blind.py:order) ngay khi sự kiện tới, không chờ lần đọc lại.
// Chạy: pnpm test.
import assert from "node:assert/strict";
import { describe, test } from "node:test";
import { mergeIncident, noteLiveIncidents, readIncidents, viewerKey } from "@/lib/api/incident-cache";

function inc(id, over = {}) {
  return {
    incident_id: id,
    priority: "P1",
    state: "TRIAGED",
    urgency: 0.5,
    first_reported_at: "2026-12-15T00:00:00Z",
    ...over,
  };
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

  test("b. sự vụ P1 mới lên đầu hàng đợi", () => {
    const old = [inc("a", { priority: "P2" })];
    const next = mergeIncident(old, inc("b"));
    assert.deepEqual(next?.map((x) => x.incident_id), ["b", "a"]);
    assert.notEqual(next, old);
  });

  test("c. SSE còn che (blind_pending) không đè dòng người này đã được xem", () => {
    const old = [inc("a", { priority: "P1" }), inc("b")];
    const view = inc("a", { priority: null, blind_pending: true });
    const next = mergeIncident(old, view);
    assert.equal(next, old);
    assert.equal(next?.[0].priority, "P1");
  });

  test("dòng SSE không mang số ảnh và số cờ ảnh: giữ số của lần đọc hàng đợi, có số mới thì theo số mới", () => {
    const old = [inc("a", { image_count: 2, open_image_flags: 1 })];
    const kept = mergeIncident(old, inc("a", { urgency: 0.9 }));
    assert.deepEqual([kept[0].urgency, kept[0].image_count, kept[0].open_image_flags], [0.9, 2, 1]);
    const read = mergeIncident(old, inc("a", { image_count: 2, open_image_flags: 0 }));
    assert.equal(read[0].open_image_flags, 0);
  });

  test("d. thay dòng cũ thì mảng mới được sắp lại: P2 lên P1 nhảy lên đầu", () => {
    const old = [inc("a", { priority: "P2" }), inc("b", { priority: "P1", urgency: 0.4 })];
    const next = mergeIncident(old, inc("a", { priority: "P1", urgency: 0.6 }));
    assert.deepEqual(next?.map((x) => x.incident_id), ["a", "b"]);
    assert.equal(next?.[0].priority, "P1");
    assert.equal(next?.[1], old[1]);
    // Không sửa mảng cũ tại chỗ.
    assert.equal(old[0].priority, "P2");
    assert.notEqual(next, old);
  });

  test("e. CHO_NGUOI_DUYET nằm giữa P1 và P2", () => {
    const old = [inc("a", { priority: "P2" }), inc("b", { priority: "P1" })];
    const next = mergeIncident(old, inc("c", { priority: "CHO_NGUOI_DUYET" }));
    assert.deepEqual(next?.map((x) => x.incident_id), ["b", "c", "a"]);
  });

  test("f. cùng bậc thì urgency giảm dần", () => {
    const old = [inc("a", { urgency: 0.3 }), inc("b", { urgency: 0.9 })];
    const next = mergeIncident(old, inc("c", { urgency: 0.6 }));
    assert.deepEqual(next?.map((x) => x.incident_id), ["b", "c", "a"]);
  });

  test("g. priority null hoặc không rõ xuống cuối", () => {
    const old = [inc("a"), inc("b", { priority: "P2" })];
    const next = mergeIncident(old, inc("c", { priority: null, urgency: 1 }));
    assert.deepEqual(next?.map((x) => x.incident_id), ["a", "b", "c"]);
  });

  test("h. nhóm blind_pending đứng đầu và xếp theo giờ báo tăng dần", () => {
    const old = [
      inc("a", { priority: "P1", urgency: 0.9, first_reported_at: "2026-12-15T10:00:00Z" }),
      inc("late", { priority: null, blind_pending: true, first_reported_at: "2026-12-15T09:00:00Z" }),
    ];
    const next = mergeIncident(
      old,
      inc("early", { priority: null, blind_pending: true, first_reported_at: "2026-12-15T08:00:00Z" }),
    );
    assert.deepEqual(next?.map((x) => x.incident_id), ["early", "late", "a"]);
  });

  test("i. hai dòng bằng nhau giữ nguyên thứ tự cũ (sort ổn định)", () => {
    const old = [inc("a"), inc("b")];
    const next = mergeIncident(old, inc("c"));
    assert.deepEqual(next?.map((x) => x.incident_id), ["a", "b", "c"]);
  });

  test("chế độ tắt (không có blind_pending ở cả hai) thì thay như cũ", () => {
    const old = [inc("a", { priority: "P1" })];
    const view = inc("a", { priority: "P2" });
    const next = mergeIncident(old, view);
    assert.equal(next?.[0].priority, "P2");
  });

  test("sự vụ mới mà SSE có cờ che thì vẫn thêm, ở nhóm chờ đánh giá", () => {
    const next = mergeIncident([inc("a")], inc("b", { blind_pending: true }));
    assert.deepEqual(next?.map((x) => x.incident_id), ["b", "a"]);
  });
});

describe("readIncidents", () => {
  const ids = (rows) => rows.map((x) => x.incident_id).sort();

  test("giữ sự vụ tới trong lúc danh sách cũ còn trên đường về", async () => {
    let answer;
    const reading = readIncidents(() => new Promise((done) => (answer = done)));
    noteLiveIncidents([inc("b"), inc("a", { priority: "P1" })]);
    answer([inc("a", { priority: "P3" })]);
    const rows = await reading;
    assert.deepEqual(ids(rows), ["a", "b"]);
    assert.equal(rows.find((x) => x.incident_id === "a").priority, "P1");
  });

  test("lượt đọc sau không mang theo cập nhật của lượt trước, kể cả khi lượt trước lỗi", async () => {
    let fail;
    const broken = readIncidents(() => new Promise((_, no) => (fail = no)));
    noteLiveIncidents([inc("cu")]);
    fail(new Error("mất mạng"));
    await assert.rejects(broken, /mất mạng/);
    noteLiveIncidents([inc("cu")]);
    assert.deepEqual(ids(await readIncidents(async () => [inc("a")])), ["a"]);
  });
});
