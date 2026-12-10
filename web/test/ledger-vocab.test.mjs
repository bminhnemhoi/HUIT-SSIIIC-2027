// Dòng nhật ký → câu tiếng Việt trên dòng thời gian sự vụ và trong báo cáo. Ba cảnh báo P1 backend ghi theo từng sự vụ
// đều phải có nhãn riêng, không hiện mã gốc kèm JSON cho người trực. Chạy: pnpm test.
import assert from "node:assert/strict";
import { describe, test } from "node:test";
import { CHANNEL_VI, VULNERABLE_VI, describeLedger } from "@/lib/vocab";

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

// Backend ghi mã vào payload: kênh ở MSG:RECEIVED ("zalo"), nhóm dễ tổn thương ở lý do gộp của MERGE
// (fusion/dedup.py: "cùng nhóm " + các mã nối bằng ", "). Dòng thời gian sự vụ và báo cáo phải hiện nhãn của vocab.ts.
describe("nhận tin và gộp tin trong nhật ký không lộ mã", () => {
  test("nhận tin: tên kênh bằng nhãn, mã kênh lạ giữ nguyên", () => {
    for (const [code, vi] of Object.entries(CHANNEL_VI)) {
      const d = describeLedger(entry("MSG:RECEIVED", { msg_id: "msg-7f3a", channel: code, source_ref: null, pii_masked: 0 }));
      assert.equal(d.title, "Nhận tin");
      assert.equal(d.detail, `kênh ${vi} · msg-7f3a`);
    }
    assert.equal(describeLedger(entry("MSG:RECEIVED", { msg_id: "msg-1", channel: "fax" })).detail, "kênh fax · msg-1");
  });

  test("gộp tin: nhóm dễ tổn thương ghi bằng nhãn, các lý do ngăn bằng dấu chấm phẩy", () => {
    const d = describeLedger(
      entry("MERGE", { msg_id: "msg-2", score: 0.71, reasons: ["cùng Xã Hòa Thịnh", "văn bản giống 0.42", "cùng nhóm benh_nen, nguoi_gia"] }),
    );
    assert.equal(d.title, "Gộp tin vào sự vụ");
    assert.equal(d.detail, "cùng Xã Hòa Thịnh; văn bản giống 0.42; cùng nhóm bệnh nền, người già");
  });

  test("gộp tin: mọi mã nhóm đều ra nhãn, mã lạ giữ nguyên", () => {
    for (const [code, vi] of Object.entries(VULNERABLE_VI)) {
      const d = describeLedger(entry("MERGE", { reasons: [`cùng nhóm ${code}`] }));
      assert.equal(d.detail, `cùng nhóm ${vi}`);
      assert.doesNotMatch(d.detail, /_/);
    }
    const odd = describeLedger(entry("MERGE", { reasons: ["cùng nhóm nguoi_gia, la_lung", "cùng số liên lạc (đã băm)"] }));
    assert.equal(odd.detail, "cùng nhóm người già, la_lung; cùng số liên lạc (đã băm)");
  });
});
