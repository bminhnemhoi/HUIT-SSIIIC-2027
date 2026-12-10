import assert from "node:assert/strict";
import { describe, it } from "node:test";
import { capacityWarningVi, unassignedReasonVi } from "../src/lib/plans.ts";
import { UNASSIGNED_REASON_VI } from "../src/lib/vocab.ts";

const inside = { location: { in_area: true } };
const outside = { location: { in_area: false } };
const legacy = { location: {} };

describe("lý do chưa có đội (F14 T014)", () => {
  it("nhãn đúng bảng UnassignedReason của F14 data-model", () => {
    assert.deepEqual(UNASSIGNED_REASON_VI, {
      THIEU_DOI: "thiếu đội",
      NGOAI_DIA_BAN: "ngoài địa bàn, cần kiểm lại vị trí",
      NGOAI_TAM_VOI: "ngoài tầm với của đội xã",
      THIEU_KY_NANG: "thiếu đội đủ kỹ năng",
    });
  });

  it("đọc lý do backend gửi trong unassigned_reasons", () => {
    const plan = { unassigned_reasons: { a: "NGOAI_DIA_BAN", b: "THIEU_DOI", c: "NGOAI_TAM_VOI" } };
    assert.equal(unassignedReasonVi(plan, "a", inside), "ngoài địa bàn, cần kiểm lại vị trí");
    assert.equal(unassignedReasonVi(plan, "b", outside), "thiếu đội", "lý do của backend đi trước cờ in_area");
    assert.equal(unassignedReasonVi(plan, "c"), "ngoài tầm với của đội xã");
  });

  it("mã lạ thì hiện nguyên mã, không bỏ trống", () => {
    assert.equal(unassignedReasonVi({ unassigned_reasons: { a: "MA_MOI" } }, "a"), "MA_MOI");
  });

  it("backend cũ không gửi lý do: chỉ suy ra khi chắc chắn ngoài địa bàn", () => {
    assert.equal(unassignedReasonVi({}, "a", outside), "ngoài địa bàn, cần kiểm lại vị trí");
    assert.equal(unassignedReasonVi({}, "a", inside), null);
    assert.equal(unassignedReasonVi({}, "a", legacy), null);
    assert.equal(unassignedReasonVi({}, "a"), null);
    assert.equal(unassignedReasonVi({}, "a", { location: { in_area: "false" } }), null, "sai kiểu thì không đoán");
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
