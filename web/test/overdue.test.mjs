// Cờ "P1 quá hạn chưa có đội": backend chỉ gửi cảnh báo một lần cho mỗi sự vụ, nên web phải tự gỡ cờ khi sự vụ
// đã có đội hoặc đã đóng, và hiện lại nếu đội báo không tiếp cận được. Chạy: pnpm test.
import assert from "node:assert/strict";
import { describe, test } from "node:test";
import { activeOverdueIds, stillOverdue } from "@/lib/overdue";

function inc(id, over = {}) {
  return { incident_id: id, priority: "P1", state: "TRIAGED", assigned_team_id: null, ...over };
}

describe("sự vụ còn là P1 quá hạn chưa có đội", () => {
  // ESCALATED nằm trong danh sách có chủ đích: khớp p1_overdue và sitrep của backend (bản sửa 3689313).
  test("P1 chưa có đội ở các trạng thái còn chờ thì vẫn quá hạn, kể cả khi đã đề nghị cấp trên (ESCALATED)", () => {
    for (const state of ["TRIAGED", "CONFIRMED", "REVIEW", "PROPOSED", "BLOCKED", "ESCALATED", "NEED_INFO"]) {
      assert.equal(stillOverdue(inc("a", { state })), true, state);
    }
  });

  test("đã có đội, đang đi hoặc đã đóng thì không còn quá hạn", () => {
    for (const state of ["ASSIGNED", "EN_ROUTE", "RESOLVED", "REJECTED"]) {
      assert.equal(stillOverdue(inc("a", { state })), false, state);
    }
    assert.equal(stillOverdue(inc("a", { assigned_team_id: "doi-01" })), false);
  });

  test("người đã đổi mức khỏi P1 thì không còn cờ P1", () => {
    assert.equal(stillOverdue(inc("a", { priority: "P2" })), false);
    assert.equal(stillOverdue(inc("a", { priority: null })), false);
  });
});

describe("tập cờ quá hạn đang hiện", () => {
  const alerts = [{ incidentId: "a" }, { incidentId: "b" }, { incidentId: "c" }, { incidentId: "gone" }];

  test("chỉ giữ cảnh báo của sự vụ đang có trong hàng đợi và vẫn chưa có đội", () => {
    const list = [
      inc("a"),
      inc("b", { state: "ASSIGNED", assigned_team_id: "doi-01" }),
      inc("c", { state: "RESOLVED", assigned_team_id: "doi-02" }),
      inc("d"),
    ];
    assert.deepEqual([...activeOverdueIds(alerts, list)], ["a"]);
  });

  test("đội báo không tiếp cận được (sự vụ trả về TRIAGED, bỏ đội) thì cờ hiện lại", () => {
    const assigned = [inc("b", { state: "EN_ROUTE", assigned_team_id: "doi-01" })];
    assert.equal(activeOverdueIds(alerts, assigned).has("b"), false);
    const blocked = [inc("b", { state: "TRIAGED", assigned_team_id: null })];
    assert.equal(activeOverdueIds(alerts, blocked).has("b"), true);
  });

  test("chưa có cảnh báo hoặc chưa có hàng đợi thì tập rỗng", () => {
    assert.equal(activeOverdueIds([], [inc("a")]).size, 0);
    assert.equal(activeOverdueIds(alerts, []).size, 0);
  });
});
