// Dòng bằng chứng của sự vụ: backend ghi mã kênh và mã người báo vào câu (fusion/evidence.py,
// "Tin {report_id} qua {channel} ({sender_kind})", nguồn "kênh {channel}"). Người trực phải đọc được tiếng Việt cùng
// nhãn với vocab.ts, không thấy "qua web (khong_ro)". Câu lạ thì giữ nguyên, không đoán. Chạy: pnpm test.
import assert from "node:assert/strict";
import { describe, test } from "node:test";
import { CALLBACK_VI, CHANNEL_VI, SENDER_VI, evidenceDetailVi, evidenceSourceVi } from "@/lib/vocab";

const report = (detail) => ({ type: "bao_cao_doc_lap", detail, callback_result: null });

describe("dòng bằng chứng tin báo", () => {
  test("tin gửi từ cổng người dân, chưa chọn người báo", () => {
    assert.equal(evidenceDetailVi(report("Tin msg-7f3a qua web (khong_ro)")), "Tin msg-7f3a qua kênh Web (chưa rõ người báo)");
    assert.equal(evidenceSourceVi("kênh web"), "kênh Web");
  });

  test("mọi kênh và mọi loại người báo đều ra nhãn của vocab.ts, không lộ mã", () => {
    for (const channel of Object.keys(CHANNEL_VI)) {
      for (const sender of Object.keys(SENDER_VI)) {
        const out = evidenceDetailVi(report(`Tin S1-012 qua ${channel} (${sender})`));
        assert.equal(out, `Tin S1-012 qua kênh ${CHANNEL_VI[channel]} (${SENDER_VI[sender]})`);
        assert.doesNotMatch(out.replace("S1-012", ""), /_|\((nan_nhan|nguoi_than|tinh_nguyen|khong_ro)\)/);
      }
      assert.equal(evidenceSourceVi(`kênh ${channel}`), `kênh ${CHANNEL_VI[channel]}`);
    }
    assert.equal(evidenceDetailVi(report("Tin S1-001 qua replay (nguoi_than)")), "Tin S1-001 qua kênh Phát lại (người thân báo hộ)");
  });

  test("mã lạ hay câu khác dạng thì giữ nguyên", () => {
    assert.equal(evidenceDetailVi(report("Tin r-1 qua fax (khong_ro)")), "Tin r-1 qua fax (khong_ro)");
    assert.equal(evidenceDetailVi(report("Tin r-1 qua web (la_lung)")), "Tin r-1 qua web (la_lung)");
    assert.equal(evidenceSourceVi("kênh fax"), "kênh fax");
    assert.equal(evidenceSourceVi("công cụ vị trí (vietnamadminunits)"), "công cụ vị trí (vietnamadminunits)");
    const other = { type: "nhat_quan_noi_tai", detail: "Địa chỉ giải được: Hòa Thịnh", callback_result: null };
    assert.equal(evidenceDetailVi(other), "Địa chỉ giải được: Hòa Thịnh");
  });
});

describe("dòng bằng chứng gọi lại", () => {
  test("gọi lại không có ghi chú: không lặp lại nhãn kết quả đã hiện ở thẻ cạnh tiêu đề", () => {
    for (const code of Object.keys(CALLBACK_VI)) {
      const e = { type: "goi_lai", detail: code, callback_result: code };
      assert.equal(evidenceDetailVi(e), "Không có ghi chú");
      assert.notEqual(evidenceDetailVi(e), CALLBACK_VI[code]);
    }
  });

  test("mã kết quả ở dòng chi tiết mà thẻ không có (hay khác) thì vẫn đổi sang nhãn", () => {
    assert.equal(evidenceDetailVi({ type: "goi_lai", detail: "da_an_toan", callback_result: null }), CALLBACK_VI.da_an_toan);
    assert.equal(
      evidenceDetailVi({ type: "goi_lai", detail: "chua_lien_lac_duoc", callback_result: "xac_nhan" }),
      CALLBACK_VI.chua_lien_lac_duoc,
    );
  });

  test("ghi chú của người gọi giữ nguyên", () => {
    const e = { type: "goi_lai", detail: "Bà con xác nhận còn 3 người trên mái", callback_result: "xac_nhan" };
    assert.equal(evidenceDetailVi(e), "Bà con xác nhận còn 3 người trên mái");
  });
});
