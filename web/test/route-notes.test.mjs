import assert from "node:assert/strict";
import { describe, it } from "node:test";
import { floodAware, floodNotesVi, noDetourVi, routeNoteVi, swapNoteVi } from "../src/lib/plans.ts";

const road = (extra = {}) => ({ mode: "duong_bo", route_source: "uoc_luong", ...extra });

describe("nguồn tuyến trên màn điều động (F23 T031)", () => {
  it("phương án GĐ0: lệnh ước lượng không thêm câu, trừ khi đường thẳng cắt vùng chặn", () => {
    assert.equal(routeNoteVi(road(), false), null);
    const cross = routeNoteVi(road({ crosses_closure: true }), false);
    assert.equal(cross.warn, true);
    assert.equal(cross.text, "Ước lượng, chưa tránh vùng ngập: đường thẳng cắt vùng ngập, kiểm với đội");
  });

  it("phương án có xét lớp chặn: lệnh ước lượng ghi rõ chưa tránh vùng ngập", () => {
    assert.deepEqual(routeNoteVi(road(), true), { text: "Ước lượng, chưa tránh vùng ngập", warn: false });
  });

  it("tuyến tránh ngập, điểm tiếp cận ở mép và ca nô theo mặt nước", () => {
    assert.deepEqual(routeNoteVi(road({ route_source: "tranh_ngap" }), true), { text: "Tuyến tránh ngập", warn: false });
    const edge = routeNoteVi(road({ route_source: "tranh_ngap", access_point_only: true }), true);
    assert.equal(edge.warn, true);
    assert.match(edge.text, /dừng ở mép vùng ngập; chặng cuối phải đi đường thủy/);
    assert.match(routeNoteVi({ mode: "ca_no", route_source: "mat_nuoc" }, true).text, /^Ca nô theo mặt nước/);
  });

  it("phương án theo bảng đường: dòng lệnh nói rõ số nào là đường thật, số nào là chim bay", () => {
    assert.match(routeNoteVi(road({ route_source: "bang_luu_san" }), false, true).text, /^Thời gian theo bảng đường lưu sẵn/);
    assert.match(routeNoteVi(road(), false, true).text, /^Ước lượng đường chim bay × 1,4/);
    assert.equal(routeNoteVi({ mode: "ca_no", route_source: "uoc_luong" }, false, true), null);
  });

  it("vùng chặn người trực vẽ: nói trước mọi câu khác, và không hứa máy đã tránh", () => {
    const drawn = routeNoteVi(road({ route_source: "bang_luu_san", crosses_closure: true, crosses_drawn: true }), false, true);
    assert.equal(drawn.warn, true);
    assert.match(drawn.text, /^Đường thẳng cắt vùng chặn người trực vẽ, máy chưa tìm đường tránh/);
  });

  it("nơi cần tới xa đường: nói xe không vào tới nơi, từ nửa cây số", () => {
    const far = routeNoteVi(road({ route_source: "bang_luu_san", off_road_m: 3437 }), false, true);
    assert.equal(far.warn, true);
    assert.match(far.text, /^Thời gian theo bảng đường lưu sẵn.*; xe không vào tới nơi: đường gần nhất còn cách 3,4 km/);
    assert.equal(routeNoteVi(road({ route_source: "bang_luu_san", off_road_m: 499 }), false, true).warn, false);
  });

  it("đổi đội: chỉ đội đi đường bộ mới cần hỏi đường", () => {
    assert.equal(swapNoteVi("duong_bo").warn, true);
    assert.equal(swapNoteVi("ca_no"), null);
  });

  it("câu dưới phương án nói máy chưa tìm đường tránh khi có lệnh đường bộ mà chưa lệnh nào có tuyến", () => {
    assert.match(noDetourVi({ assignments: [road()] }), /^Máy chưa tìm đường tránh/);
    assert.equal(noDetourVi({ assignments: [road(), road({ route_source: "tranh_ngap" })] }), null);
    assert.equal(noDetourVi({ assignments: [{ mode: "ca_no", route_source: "mat_nuoc" }] }), null);
  });

  it("nhận ra phương án có xét lớp chặn", () => {
    const base = { assignments: [], fallback_pairs: 0 };
    assert.equal(floodAware({ ...base, closures_snapshot: "uoc-luong-duong-chim-bay-x1.4 (chua co OSRM/vung ngap)" }), false);
    assert.equal(floodAware({ ...base, closures_snapshot: "lop-chan@0123456789ab" }), true);
    assert.equal(floodAware({ ...base, closures_snapshot: "chưa áp dụng vùng ngập: bộ định tuyến không trả lời" }), true);
    assert.equal(floodAware({ ...base, closures_snapshot: "x", fallback_pairs: 2 }), true);
    assert.equal(floodAware({ assignments: [road({ route_source: "tranh_ngap" })], closures_snapshot: "x" }), true);
  });

  it("câu chung: lý do chưa áp dụng, số cặp ước lượng, lớp chặn đã đổi", () => {
    assert.deepEqual(
      floodNotesVi({
        closures_snapshot: "chưa áp dụng vùng ngập: bộ định tuyến không trả lời",
        fallback_pairs: 3,
        closures_changed: true,
      }),
      [
        "Chưa áp dụng vùng ngập: bộ định tuyến không trả lời.",
        "3 cặp đội–sự vụ đường bộ phải ước lượng.",
        "Lớp chặn đường đã đổi sau khi lập phương án, nên đề xuất lại.",
      ],
    );
    assert.deepEqual(floodNotesVi({ closures_snapshot: "lop-chan@0123456789ab" }), []);
  });
});
