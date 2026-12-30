// Luồng sự kiện trực tiếp nối với bộ đệm truy vấn (hợp đồng C1), chạy với EventSource giả và đồng hồ giả: khởi
// động lại backend, làm mới dữ liệu demo, mất luồng, backend cũ chưa gửi stream.hello. Chạy: pnpm test.
import assert from "node:assert/strict";
import { afterEach, beforeEach, describe, mock, test } from "node:test";
import { qk } from "@/lib/api/keys";
import { startEventStream } from "@/lib/live-stream";

class FakeSource {
  constructor(since) {
    this.since = since;
    this.closed = false;
    this.onopen = null;
    this.onerror = null;
    this.lastId = "";
    this.listeners = new Map();
  }
  addEventListener(type, fn) {
    if (!this.listeners.has(type)) this.listeners.set(type, []);
    this.listeners.get(type).push(fn);
  }
  close() {
    this.closed = true;
  }
  open() {
    this.onopen?.({ type: "open" });
  }
  /** Như trình duyệt: sự kiện không có id giữ nguyên lastEventId của sự kiện trước. */
  emit(type, data, id) {
    if (this.closed) return;
    if (id !== undefined) this.lastId = String(id);
    const e = { type, data: typeof data === "string" ? data : JSON.stringify(data), lastEventId: this.lastId };
    for (const fn of this.listeners.get(type) ?? []) fn(e);
  }
  fail() {
    this.onerror?.({ type: "error" });
  }
}

const ALL = "*";

function harness() {
  const h = {
    sources: [],
    invalidated: [],
    warnings: [],
    statuses: [],
    overdue: [],
    incidents: new Map(),
    /** Mỗi lần xả bộ đệm theo khung hình: mảng view đã gộp (bản mới nhất của mỗi sự vụ). */
    batches: [],
  };
  h.stop = startEventStream({
    open: (since) => {
      const s = new FakeSource(since);
      h.sources.push(s);
      return s;
    },
    invalidate: (key) => h.invalidated.push(key === undefined ? ALL : JSON.stringify(key)),
    upsertIncidents: (views) => {
      h.batches.push(views);
      for (const v of views) h.incidents.set(v.incident_id, v);
    },
    findIncident: (id) => h.incidents.get(id),
    setStatus: (s) => h.statuses.push(s),
    updateOverdue: (fn) => {
      h.overdue = fn(h.overdue);
    },
    warn: (title, description) => h.warnings.push({ title, description }),
  });
  Object.defineProperty(h, "src", { get: () => h.sources.at(-1) });
  return h;
}

const hello = (boot_id, last_seq) => ({ boot_id, last_seq });
const p1 = (incident_id, over = {}) => ({
  incident_id,
  ticket_code: incident_id.toUpperCase(),
  priority: "P1",
  state: "TRIAGED",
  assigned_team_id: null,
  ...over,
});
const alert = (incident_id) => ({ kind: "P1_QUA_HAN", incident_id });

beforeEach(() => mock.timers.enable({ apis: ["setTimeout", "Date"], now: 1_000_000 }));
afterEach(() => mock.timers.reset());

test("thẻ thay đổi chỉ làm mới đúng đội và nhớ vị trí khi nối lại", () => {
  const h = harness();
  h.src.open();
  h.src.emit("stream.hello", hello("boot", 41));
  h.invalidated.length = 0;
  h.src.emit("card.upserted", { team_id: "doi-1" }, 42);
  mock.timers.tick(1000);
  assert.deepEqual(h.invalidated, [JSON.stringify(["field", "cards", "doi-1"])]);
  h.src.fail();
  mock.timers.tick(3000);
  assert.equal(h.src.since, 42);
  h.stop();
});

test("việc vào hay ra hàng chờ người có thẩm quyền thì làm mới hàng đó và nhật ký", () => {
  for (const name of ["policy.pending", "policy.decided"]) {
    const h = harness();
    h.src.open();
    h.src.emit("stream.hello", hello("boot", 41));
    h.invalidated.length = 0;
    h.src.emit(name, { action_id: "pa-1" }, 42);
    mock.timers.tick(1000);
    assert.deepEqual(h.invalidated.toSorted(), [JSON.stringify(["ledger"]), JSON.stringify(["policy", "pending"])], name);
    h.stop();
  }
});

describe("lần nối đầu", () => {
  test("first connection opens without since and refreshes after hello", () => {
    const h = harness();
    assert.equal(h.src.since, null);
    h.src.open();
    assert.deepEqual(h.invalidated, []);
    h.src.emit("stream.hello", hello("b1", 4));
    assert.deepEqual(h.invalidated, [ALL], "hello cho biết vị trí thì mới đọc lại mọi truy vấn");
    h.stop();
  });

  test("reconnect after a drop keeps since", () => {
    const h = harness();
    h.src.open();
    h.src.emit("stream.hello", hello("b1", 10));
    h.src.emit("outbox", {}, 12);
    h.src.fail();
    mock.timers.tick(3000);
    assert.equal(h.src.since, 12);
    h.stop();
  });

  test("mở không có since; cảnh báo cũ (tới last_seq của stream.hello) được ghi nhận nhưng không báo động lại", () => {
    const h = harness();
    assert.equal(h.src.since, null);
    h.src.open();
    h.src.emit("stream.hello", hello("b1", 2));
    h.src.emit("alert", alert("a"), 2);
    assert.deepEqual(h.overdue.map((a) => a.incidentId), ["a"]);
    assert.equal(h.warnings.length, 0);
    h.src.emit("alert", alert("b"), 3);
    assert.deepEqual(h.overdue.map((a) => a.incidentId), ["a", "b"]);
    assert.equal(h.warnings.length, 1);
    assert.match(h.warnings[0].description, /Sự vụ b:/);
    h.stop();
  });

  test("không báo động cho sự vụ đã kịp có đội", () => {
    const h = harness();
    h.src.open();
    h.src.emit("stream.hello", hello("b1", 0));
    h.src.emit("incident.upserted", p1("a", { state: "ASSIGNED", assigned_team_id: "doi-01" }), 1);
    h.src.emit("alert", alert("a"), 2);
    assert.equal(h.warnings.length, 0);
    h.stop();
  });

  test("cảnh báo khác kèm message_vi (P1 chưa có đội, P1 chờ xem lại) được báo nguyên lời backend, không gắn cờ quá hạn", () => {
    const h = harness();
    h.src.open();
    h.src.emit("stream.hello", hello("b1", 1));
    h.src.emit("incident.upserted", p1("a"), 1);
    const noTeam = { kind: "P1_KHONG_DU_DOI", incident_id: "a", plan_id: "pa-1", message_vi: "P1 chưa có đội phù hợp." };
    h.src.emit("alert", noTeam, 2);
    h.src.emit("alert", { kind: "P1_CHO_DUYET", incident_id: "a", message_vi: "P1 đang chờ người trực xem lại." }, 3);
    h.src.emit("alert", { kind: "LA", incident_id: "a" }, 4);
    assert.equal(h.overdue.length, 0);
    assert.deepEqual(
      h.warnings.map((w) => w.title),
      ["P1 chưa có đội phù hợp", "P1 chờ người trực xem lại"],
    );
    assert.equal(h.warnings[0].description, "Sự vụ A: P1 chưa có đội phù hợp.");
    h.stop();
  });

  test("cảnh báo kèm message_vi trong lịch sử thì không báo lại", () => {
    const h = harness();
    h.src.open();
    h.src.emit("stream.hello", hello("b1", 5));
    h.src.emit("alert", { kind: "P1_KHONG_DU_DOI", incident_id: "a", message_vi: "x" }, 5);
    assert.equal(h.warnings.length, 0);
    h.stop();
  });

  test("gộp các lần làm mới trong 400 ms, mỗi khóa một lần", () => {
    const h = harness();
    h.src.open();
    h.src.emit("stream.hello", hello("b1", 0));
    // `hello` trên kết nối chưa có vị trí đã đọc lại mọi truy vấn; ở đây chỉ xét các sự kiện sau đó.
    h.invalidated.length = 0;
    h.src.emit("incident.upserted", p1("a"), 1);
    h.src.emit("incident.upserted", p1("b"), 2);
    assert.equal(h.invalidated.length, 0);
    mock.timers.tick(400);
    const keys = new Set(h.invalidated);
    assert.equal(keys.size, h.invalidated.length);
    // `qk.incidents` không có: sự kiện đã mang dòng, bộ đệm cập nhật ngay (F12 T066).
    for (const k of [qk.reviews, qk.health, qk.ledger, qk.sitrep, qk.incident("a"), qk.incident("b")]) {
      assert.ok(keys.has(JSON.stringify(k)), JSON.stringify(k));
    }
    h.stop();
  });
});

describe("backend khởi động lại", () => {
  test("since cũ lớn hơn kho mới: nối lại ngay từ 0, xóa cờ cũ, đọc lại mọi truy vấn", () => {
    const h = harness();
    h.src.open();
    h.src.emit("stream.hello", hello("b1", 300));
    h.src.emit("alert", alert("a"), 300);
    assert.equal(h.overdue.length, 1);
    assert.equal(h.warnings.length, 0);

    h.src.fail();
    assert.equal(h.statuses.at(-1), "closed");
    mock.timers.tick(3000);
    assert.equal(h.sources.length, 2);
    assert.equal(h.src.since, 300);
    h.src.open();
    assert.ok(h.invalidated.includes(ALL), "nối lại sau khi mất luồng thì đọc lại mọi truy vấn");

    const stale = h.src;
    h.invalidated.length = 0;
    stale.emit("stream.hello", hello("b2", 5));
    assert.equal(stale.closed, true);
    assert.deepEqual(h.overdue, []);
    assert.deepEqual(h.invalidated, [ALL]);
    mock.timers.tick(0);
    assert.equal(h.sources.length, 3);
    assert.equal(h.src.since, null);

    h.src.open();
    h.src.emit("stream.hello", hello("b2", 5));
    assert.equal(h.sources.length, 3, "cùng phiên mới thì không nối lại nữa");
    h.src.emit("alert", alert("c"), 5);
    assert.equal(h.warnings.length, 0, "sự kiện đã có trước khi nối lại là lịch sử");
    h.src.emit("alert", alert("d"), 6);
    assert.equal(h.warnings.length, 1);
    h.stop();
  });

  test("phiên đổi liên tục (backend lỗi): không nối lại dồn dập, lần thứ hai chờ 3 giây", () => {
    const h = harness();
    h.src.open();
    h.src.emit("stream.hello", hello("b1", 0));
    h.src.emit("stream.hello", hello("b2", 0));
    mock.timers.tick(0);
    assert.equal(h.sources.length, 2);
    h.src.emit("stream.hello", hello("b3", 0));
    mock.timers.tick(2999);
    assert.equal(h.sources.length, 2);
    mock.timers.tick(1);
    assert.equal(h.sources.length, 3);
    h.stop();
  });
});

describe("làm mới dữ liệu demo trên luồng đang mở", () => {
  test("stream.reset: xóa cờ, đọc lại mọi truy vấn, đọc tiếp từ 0 trên cùng kết nối", () => {
    const h = harness();
    h.src.open();
    h.src.emit("stream.hello", hello("b1", 0));
    h.src.emit("alert", alert("a"), 120);
    h.src.emit("stream.reset", hello("b1-r1", 0));
    assert.deepEqual(h.overdue, []);
    assert.ok(h.invalidated.includes(ALL));
    assert.equal(h.src.closed, false);
    assert.equal(h.sources.length, 1);

    h.src.emit("alert", alert("b"), 1);
    assert.equal(h.warnings.length, 2, "sự kiện mới sau khi làm mới vẫn được báo");
    h.src.fail();
    mock.timers.tick(3000);
    assert.equal(h.src.since, 1);
    h.stop();
  });
});

describe("backend cũ chưa gửi stream.hello", () => {
  test("lần nối đầu: 1,5 giây đầu là lịch sử; sau đó báo động bình thường", () => {
    const h = harness();
    h.src.open();
    h.src.emit("alert", alert("a"), 1);
    assert.equal(h.warnings.length, 0);
    mock.timers.tick(1500);
    h.src.emit("alert", alert("b"), 2);
    assert.equal(h.warnings.length, 1);
    h.stop();
  });

  test("mất luồng rồi nối lại: since giữ nguyên và mọi truy vấn được đọc lại", () => {
    const h = harness();
    h.src.open();
    h.src.emit("outbox", {}, 7);
    h.src.fail();
    mock.timers.tick(3000);
    assert.equal(h.src.since, 7);
    h.invalidated.length = 0;
    h.src.open();
    assert.deepEqual(h.invalidated, [ALL]);
    h.stop();
  });
});

describe("gộp cập nhật sự vụ theo khung hình (F12 T066)", () => {
  /** Đưa một sự vụ vào bộ đệm trước (sự vụ mới xả ngay), rồi xóa dấu các lần xả. */
  function seeded() {
    const h = harness();
    h.src.open();
    h.src.emit("stream.hello", hello("b1", 0));
    h.src.emit("incident.upserted", p1("a"), 1);
    h.batches.length = 0;
    h.invalidated.length = 0;
    return h;
  }

  test("nhiều cập nhật trong một khung: một lần upsertIncidents, bản mới nhất thắng", () => {
    const h = seeded();
    for (let i = 0; i < 20; i += 1) h.src.emit("incident.upserted", p1("a", { urgency: i / 20 }), i + 2);
    assert.equal(h.batches.length, 0, "trong cùng khung thì chưa xả");
    mock.timers.tick(50); // không có requestAnimationFrame trong node: xả bằng setTimeout 50
    assert.equal(h.batches.length, 1, "một khung một lần ghi bộ đệm");
    assert.equal(h.batches[0].length, 1, "bản sau thay bản trước trong bộ đệm");
    assert.equal(h.batches[0][0].urgency, 19 / 20);
    h.stop();
  });

  test("sự vụ MỚI xả ngay trong cùng sự kiện, không chờ khung", () => {
    const h = harness();
    h.src.open();
    h.src.emit("stream.hello", hello("b1", 0));
    h.src.emit("incident.upserted", p1("moi"), 1);
    assert.equal(h.batches.length, 1);
    assert.deepEqual(h.batches[0].map((v) => v.incident_id), ["moi"]);
    assert.equal(h.incidents.get("moi").incident_id, "moi", "findIncident thấy ngay");
    h.stop();
  });

  test("nâng lên P1 xả ngay; cập nhật P2 bình thường vẫn chờ khung", () => {
    const h = harness();
    h.src.open();
    h.src.emit("stream.hello", hello("b1", 0));
    h.src.emit("incident.upserted", p1("a", { priority: "P2" }), 1); // sự vụ mới: xả ngay
    h.batches.length = 0;
    h.invalidated.length = 0;
    h.src.emit("incident.upserted", p1("a", { priority: "P2", urgency: 0.3 }), 2);
    assert.equal(h.batches.length, 0, "P2 không phải đường nhanh");
    h.src.emit("incident.upserted", p1("a", { priority: "P1" }), 3);
    assert.equal(h.batches.length, 1, "P1 mới phải hiện ngay");
    assert.equal(h.batches[0][0].priority, "P1");
    h.stop();
  });

  test("sự kiện có view: không đọc lại danh sách, vẫn đọc lại các truy vấn khác", () => {
    const h = seeded();
    h.src.emit("incident.upserted", p1("a"), 2);
    mock.timers.tick(400);
    assert.ok(!h.invalidated.includes(JSON.stringify(qk.incidents)), "bộ đệm đã có dòng, không đọc lại danh sách");
    for (const k of [qk.incident("a"), qk.reviews, qk.health, qk.ledger, qk.sitrep]) {
      assert.ok(h.invalidated.includes(JSON.stringify(k)), JSON.stringify(k));
    }
    h.stop();
  });

  test("sự kiện KHÔNG parse được: vẫn đọc lại danh sách", () => {
    const h = seeded();
    h.src.emit("incident.upserted", "{broken", 2);
    mock.timers.tick(400);
    assert.ok(h.invalidated.includes(JSON.stringify(qk.incidents)));
    h.stop();
  });

  test("stream.reset xóa bộ đệm đang chờ", () => {
    const h = seeded();
    h.src.emit("incident.upserted", p1("a", { urgency: 0.1 }), 2);
    h.src.emit("stream.reset", hello("b1-r1", 0));
    mock.timers.tick(50);
    assert.equal(h.batches.length, 0, "cập nhật của kho cũ không được ghi sau khi làm mới");
    h.stop();
  });
});

test("điểm danh: phản hồi mới cập nhật danh sách đợt và nhật ký", () => {
  const h = harness();
  h.src.open();
  h.src.emit("stream.hello", hello("boot", 11));
  h.invalidated.length = 0;
  h.src.emit("checkin", { round_id: "DD01" }, 12);
  mock.timers.tick(1000);
  assert.ok(h.invalidated.includes(JSON.stringify(["checkins"])));
  assert.ok(h.invalidated.includes(JSON.stringify(qk.ledger)));
  h.stop();
});

test("dừng: đóng kết nối và không nối lại", () => {
  const h = harness();
  const s = h.src;
  h.stop();
  assert.equal(s.closed, true);
  s.fail();
  mock.timers.tick(10_000);
  assert.equal(h.sources.length, 1);
});
