// Dòng báo chế độ vận hành (F19 T021, T022, AC-F19-15): khi nào hiện, nói gì, và nhãn "mô phỏng". Chạy: pnpm test.
import assert from "node:assert/strict";
import { describe, test } from "node:test";
import { modeChangeVi, modeNotice, outageDrillVi } from "@/lib/api/mode";

const state = (extra = {}) => ({
  mode: "ONLINE",
  mode_note: "",
  changed_at: "2026-12-30T08:05:00+07:00",
  changed_by: "human:chi-huy-1:chi_huy",
  kind: "tay",
  reason: "Tập huấn buổi sáng",
  upgrade_suggested: false,
  simulated_outage: false,
  allowed: { ha: ["truc_xa", "chi_huy", "quan_tri"], nang: ["chi_huy", "quan_tri"] },
  ...extra,
});

describe("dòng báo dưới dải trạng thái", () => {
  test("người tự đổi hay lúc khởi động thì không báo", () => {
    assert.equal(modeNotice(state()), null);
    assert.equal(modeNotice(state({ kind: "khoi_dong", reason: "" })), null);
  });
  test("máy tự hạ: có chế độ, giờ đổi và lý do", () => {
    const n = modeNotice(state({ mode: "OFFLINE", kind: "tu_dong", changed_by: "system:theo-doi-mang", reason: "Mất kết nối Internet" }));
    assert.match(n.title, /^Máy tự hạ xuống Offline lúc .*08:05/);
    assert.equal(n.detail, "Lý do: Mất kết nối Internet.");
    assert.deepEqual([n.simulated, n.raiseTo], [false, null]);
  });
  test("mạng ổn định lại: đề nghị nâng, nói rõ máy không tự nâng", () => {
    const n = modeNotice(state({ mode: "OFFLINE", kind: "tu_dong", reason: "Mất kết nối Internet", upgrade_suggested: true }));
    assert.equal(n.raiseTo, "ONLINE");
    assert.match(n.detail, /Máy không tự nâng/);
  });
  test("đang mô phỏng: luôn mang nhãn, kể cả sau khi máy đã tự hạ", () => {
    assert.equal(modeNotice(state({ simulated_outage: true })).simulated, true);
    assert.match(modeNotice(state({ simulated_outage: true })).detail, /Mạng thật không bị ngắt/);
    const lowered = state({ mode: "OFFLINE", kind: "tu_dong", reason: "Mất kết nối Internet (mô phỏng)" });
    assert.equal(modeNotice({ ...lowered, simulated_outage: true }).simulated, true);
    assert.equal(modeNotice(lowered).simulated, true); // đã tắt công tắc nhưng lần hạ này vẫn do mô phỏng
  });
  test("đã ở Offline từ trước thì không hứa máy tự hạ, cũng không hứa đề nghị nâng", () => {
    for (const kind of ["tay", "khoi_dong"]) {
      const before = state({ mode: "OFFLINE", kind, simulated_outage: true });
      assert.equal(modeNotice(before).simulated, true);
      assert.match(modeNotice(before).detail, /chế độ không đổi/);
      assert.doesNotMatch(modeNotice(before).detail, /tự hạ/);
      assert.match(outageDrillVi(before), /chế độ không đổi, và máy sẽ không đề nghị nâng/);
    }
    // Máy tự hạ trong lúc mô phỏng thì mới có lời đề nghị nâng về sau.
    assert.match(outageDrillVi(state({ mode: "OFFLINE", kind: "tu_dong", simulated_outage: true })), /máy đề nghị nâng lại/);
    assert.match(outageDrillVi(state({ simulated_outage: true })), /tự hạ từ Trực tuyến/);
    assert.match(outageDrillVi(state({ mode: "OFFLINE" })), /nâng chế độ trước/);
  });
  test("máy chủ cũ không gửi cờ mô phỏng thì không báo nhầm", () => {
    assert.equal(modeNotice(state({ simulated_outage: undefined })), null);
  });
});

test("câu ai đổi, lúc nào, vì sao: nói vai, không lộ mã người", () => {
  const vi = modeChangeVi(state());
  assert.match(vi, /^Người chỉ huy đổi lúc .*08:05.* Lý do: Tập huấn buổi sáng\.$/);
  assert.doesNotMatch(vi, /chi-huy-1|human:/);
  assert.match(modeChangeVi(state({ kind: "tu_dong", changed_by: "system:theo-doi-mang" })), /^Máy tự hạ lúc/);
  assert.match(modeChangeVi(state({ kind: "khoi_dong", reason: "" })), /^Theo cấu hình khi khởi động/);
});
