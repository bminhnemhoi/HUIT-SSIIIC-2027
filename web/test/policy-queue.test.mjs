// Hàng "Chờ người có thẩm quyền" (F18 T045, T063): người chỉ huy chỉ duyệt được khi đã đọc đủ thứ sẽ gửi. Chạy: pnpm test.
import assert from "node:assert/strict";
import { describe, test } from "node:test";
import { approveBlockedVi } from "@/lib/policy-queue";

describe("phải đọc đủ nội dung mới duyệt được", () => {
  const card = (over = {}) => ({
    kind: "GUI_DOI_TAC",
    partner_name_vi: "Bàn 113 (mô phỏng)",
    simulated: true,
    card_version: 1,
    fields: [],
    hidden_fields: [],
    data_drift: [],
    ...over,
  });
  const blocked = (action, preview) => approveBlockedVi({ action, preview });

  test("tin dân hay thẻ đối tác thiếu bản xem trước thì không duyệt được", () => {
    for (const action of ["GUI_TIN_DAN", "GUI_DOI_TAC"]) {
      for (const none of [null, undefined]) assert.match(blocked(action, none), /Chưa đọc được nội dung/);
    }
    assert.equal(blocked("XUAT_BAO_CAO", null), null);
  });
  test("thẻ có mức đang che hoặc dữ liệu đã đổi thì không duyệt được; đủ thì được", () => {
    assert.match(blocked("GUI_DOI_TAC", card({ hidden_fields: ["priority"] })), /đánh giá trước khi duyệt/);
    assert.match(blocked("GUI_DOI_TAC", card({ data_drift: ["people_count"] })), /đề xuất lại/);
    assert.equal(blocked("GUI_DOI_TAC", card()), null);
    assert.equal(blocked("GUI_TIN_DAN", { kind: "GUI_TIN_DAN" }), null);
  });
});
