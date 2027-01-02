import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { describe, it } from "node:test";
import { capacityWarningVi, splitSummaryVi, supportOf, unassignedReasonVi } from "../src/lib/plans.ts";
import { UNASSIGNED_REASON_VI } from "../src/lib/vocab.ts";

const SOLVER = readFileSync(new URL("../../backend/src/cuunan/dispatch/solver.py", import.meta.url), "utf8");

describe("lý do chưa có đội (F14 T014)", () => {
  it("nhãn đúng bảng UNASSIGNED_REASON_VI của máy chủ, không thiếu lý do nào", () => {
    const table = SOLVER.split("UNASSIGNED_REASON_VI")[1].split("\n}")[0];
    const server = Object.fromEntries([...table.matchAll(/UnassignedReason\.(\w+): "([^"]+)"/g)].map((m) => [m[1], m[2]]));
    assert.ok(Object.keys(server).length >= 5, "không đọc được bảng ở solver.py");
    assert.deepEqual(UNASSIGNED_REASON_VI, server);
  });

  it("đọc lý do backend gửi trong unassigned_reasons", () => {
    const plan = { unassigned_reasons: { a: "NGOAI_DIA_BAN", b: "THIEU_DOI", c: "NGOAI_TAM_VOI" } };
    assert.equal(unassignedReasonVi(plan, "a"), "ngoài địa bàn, cần kiểm lại vị trí");
    assert.equal(unassignedReasonVi(plan, "b"), "thiếu đội");
    assert.equal(unassignedReasonVi(plan, "c"), "ngoài tầm với của đội xã");
  });

  it("mã lạ thì hiện nguyên mã, không bỏ trống", () => {
    assert.equal(unassignedReasonVi({ unassigned_reasons: { a: "MA_MOI" } }, "a"), "MA_MOI");
  });

  it("backend không gửi lý do thì không đoán từ trạng thái hiện tại của sự vụ", () => {
    assert.equal(unassignedReasonVi({}, "a"), null);
    assert.equal(unassignedReasonVi({ unassigned_reasons: { b: "THIEU_DOI" } }, "a"), null);
    assert.equal(unassignedReasonVi({ unassigned_reasons: { a: "" } }, "a"), null);
    assert.equal(unassignedReasonVi({ unassigned_reasons: { a: 5 } }, "a"), null, "sai kiểu thì không hiện");
  });
});

describe("cảnh báo vượt sức chứa (F14 T014)", () => {
  it("hiện câu backend gửi", () => {
    assert.equal(
      capacityWarningVi({ capacity_warning: " cần nhiều chuyến hoặc nhiều đội: 60 người, đội chở 20 " }),
      "cần nhiều chuyến hoặc nhiều đội: 60 người, đội chở 20",
    );
  });

  it("không có, rỗng hoặc sai kiểu thì không hiện", () => {
    for (const v of [undefined, null, "", "   ", 20]) {
      assert.equal(capacityWarningVi({ capacity_warning: v }), null, String(v));
    }
  });
});

describe("đội hỗ trợ của sự vụ tách (F14 T027)", () => {
  const plan = {
    support_assignments: [
      { incident_id: "inc-a", team_id: "doi-12", people_carried: 12 },
      { incident_id: "inc-a", team_id: "doi-8", people_carried: 8 },
      { incident_id: "inc-b", team_id: "doi-5", people_carried: 5 },
    ],
  };

  it("chỉ lấy đội hỗ trợ của đúng sự vụ, giữ thứ tự backend gửi", () => {
    assert.deepEqual(supportOf(plan, "inc-a"), [
      { teamId: "doi-12", carried: 12 },
      { teamId: "doi-8", carried: 8 },
    ]);
    assert.deepEqual(supportOf(plan, "inc-c"), []);
  });

  it("backend cũ không gửi danh sách thì không có đội hỗ trợ", () => {
    assert.deepEqual(supportOf({}, "inc-a"), []);
    assert.deepEqual(supportOf({ support_assignments: null }, "inc-a"), []);
  });

  it("câu tóm tắt nêu số đội, số người đội chính và đội hỗ trợ chở", () => {
    assert.equal(
      splitSummaryVi({ people_carried: 20, people_total: 60 }, supportOf(plan, "inc-a")),
      "Tách cho 3 đội: đội này chở 20, đội hỗ trợ chở 20 (60 người)",
    );
  });

  it("không tách thì không có câu tóm tắt", () => {
    assert.equal(splitSummaryVi({ people_carried: null, people_total: 15 }, []), null);
  });
});
