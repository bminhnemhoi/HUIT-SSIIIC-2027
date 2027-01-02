// Cờ quan trọng nhất trên một dòng hàng đợi: mỗi dòng một cờ, nên thứ tự quyết định người trực thấy gì. Chạy: pnpm test.
import assert from "node:assert/strict";
import { test } from "node:test";
import { queueFlag } from "@/lib/queue-flag";

const NONE = { pending: false, overdue: false, outOfArea: false, noLoc: false, duplicate: null };
const row = (over = {}) => ({ reports: 1, ...over });
const danger = row({ citizen_danger_at: "2026-12-31T21:00:00+07:00" });

test("dân báo còn nguy hiểm không bị cờ nào khác che", () => {
  assert.deepEqual(queueFlag(danger, NONE), { text: "Dân báo còn nguy hiểm", tone: "warn" });
  const busy = { pending: true, overdue: false, outOfArea: true, noLoc: true, duplicate: "Có thể trùng 1 sự vụ" };
  assert.equal(queueFlag({ ...danger, reports: 3, open_image_flags: 2 }, busy).text, "Dân báo còn nguy hiểm");
  // Quá hạn cũng phải thấy: hai điều ghi trong một cờ.
  assert.deepEqual(queueFlag(danger, { ...busy, overdue: true }), { text: "Quá hạn, dân còn nguy hiểm", tone: "danger" });
});

test("ảnh có cờ đang mở thì dòng nói ảnh cần xem; kết luận hết cờ thì thôi", () => {
  assert.deepEqual(queueFlag(row({ open_image_flags: 1 }), NONE), { text: "Ảnh cần xem", tone: "warn" });
  assert.equal(queueFlag(row({ open_image_flags: 1, reports: 4 }), { ...NONE, duplicate: "Có thể trùng" }).text, "Ảnh cần xem");
  assert.equal(queueFlag(row({ open_image_flags: 0, image_count: 2 }), NONE), null);
});

test("ca chưa phải P1: chỉ ảnh cho thấy nguy hiểm thì cờ ảnh đứng trước thiếu vị trí, chờ duyệt (AC-F21-07)", () => {
  const others = { ...NONE, pending: true, outOfArea: true, noLoc: true };
  for (const priority of ["P3", "P2", null]) {
    assert.equal(queueFlag(row({ priority, open_image_flags: 1 }), others).text, "Ảnh cần xem");
  }
  assert.equal(queueFlag(row({ priority: "P1", open_image_flags: 1 }), others).text, "Ngoài địa bàn");
  assert.equal(queueFlag(row({ priority: "P3", open_image_flags: 1 }), { ...others, overdue: true }).text, "Quá hạn");
});

test("thứ tự các cờ còn lại giữ như cũ", () => {
  const all = { pending: true, overdue: true, outOfArea: true, noLoc: true, duplicate: "Có thể trùng" };
  const seen = [];
  for (const off of ["overdue", "outOfArea", "noLoc", "pending", "duplicate", null]) {
    seen.push(queueFlag(row({ reports: 2 }), all)?.text);
    if (off) all[off] = off === "duplicate" ? null : false;
  }
  assert.deepEqual(seen, ["Quá hạn", "Ngoài địa bàn", "Thiếu vị trí", "Chờ duyệt", "Có thể trùng", "2 tin"]);
});
