// Dòng nhật ký → câu tiếng Việt trên dòng thời gian sự vụ và trong báo cáo. Ba cảnh báo P1 backend ghi theo từng sự vụ
// đều phải có nhãn riêng, không hiện mã gốc kèm JSON cho người trực. Chạy: pnpm test.
import assert from "node:assert/strict";
import { describe, test } from "node:test";
import { describeLedger } from "@/lib/vocab";

function entry(action, payload) {
  return { seq: 1, at: "2026-12-10T08:00:00Z", actor_kind: "system", actor_id: "dieu-dong", action, incident_id: "inc-1", payload };
}

describe("cảnh báo P1 trong nhật ký có nhãn tiếng Việt", () => {
  test("P1 chưa có đội phù hợp: nêu phương án, không lộ mã hay JSON", () => {
    const d = describeLedger(entry("ALERT:P1_KHONG_DU_DOI", { plan_id: "plan-7", state: "TRIAGED" }));
    assert.equal(d.title, "Cảnh báo P1 chưa có đội phù hợp");
    assert.equal(d.detail, "phương án plan-7");
  });

  test("P1 chờ người trực xem lại: nêu đội đang được giữ và phương án", () => {
    const d = describeLedger(entry("ALERT:P1_CHO_DUYET", { plan_id: "plan-7", reserved_team_id: "doi-ca-no-1" }));
    assert.equal(d.title, "Cảnh báo P1 chờ người trực xem lại");
    assert.equal(d.detail, "giữ đội doi-ca-no-1 · phương án plan-7");
  });

  test("ba cảnh báo P1 đều không rơi về nhánh mặc định", () => {
    for (const action of ["ALERT:P1_QUA_HAN", "ALERT:P1_KHONG_DU_DOI", "ALERT:P1_CHO_DUYET"]) {
      const d = describeLedger(entry(action, { plan_id: "plan-7", minutes: 30, reserved_team_id: "doi-ca-no-1" }));
      assert.notEqual(d.title, action, action);
      assert.doesNotMatch(d.detail, /[{}]/, action);
    }
  });
});
