import assert from "node:assert/strict";
import { describe, it } from "node:test";
import { floodAware, floodNotesVi, routeNoteVi } from "../src/lib/plans.ts";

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
        "3 cặp đội–sự vụ đường bộ phải ước lượng vì bộ định tuyến không trả lời kịp.",
        "Lớp chặn đường đã đổi sau khi lập phương án, nên đề xuất lại.",
      ],
    );
    assert.deepEqual(floodNotesVi({ closures_snapshot: "lop-chan@0123456789ab" }), []);
  });
});
