// Báo cáo sau diễn tập (F35) và phần lọc hàng "Cần người xem" (F03 T023): hàm thuần của hai màn. Chạy: pnpm test.
import assert from "node:assert/strict";
import { describe, test } from "node:test";
import { ApiError } from "@/lib/api/client";
import { describeDrillReportError, durationVi, levelVi } from "@/lib/api/drill-report";
import { REASON_SHORT_VI, filterByReason, reasonOptions } from "@/lib/needs-review";

describe("báo cáo sau diễn tập", () => {
  test("giây thành chữ như bản in của máy chủ", () => {
    assert.deepEqual([null, 0, 4.25, 95, 3600, 3725].map(durationVi), [
      "không có",
      "0 giây",
      "4,3 giây",
      "1 phút 35 giây",
      "1 giờ",
      "1 giờ 2 phút 5 giây",
    ]);
  });
  test("mức chưa xếp và mức chờ duyệt không hiện mã", () => {
    assert.deepEqual([levelVi(null), levelVi("CHO_NGUOI_DUYET"), levelVi("P1")], ["Chưa xếp", "Chờ người duyệt", "P1"]);
  });
  test("409 giữ lời máy chủ", () => {
    assert.deepEqual(describeDrillReportError(new ApiError(409, "Đang phát")).lines, ["Đang phát"]);
  });
});

describe('lọc "Cần người xem" theo lý do', () => {
  const items = ["sai_nghia", "sai_cau_truc", "sai_cau_truc", "het_thoi_gian"].map((reason, i) => ({ item_id: `nr-${i}`, reason }));
  test("chỉ hiện lý do đang có tin, kèm số tin, nhiều tin đứng trước", () => {
    assert.deepEqual(
      reasonOptions(items).map((o) => [o.reason, o.count]),
      [["sai_cau_truc", 2], ["het_thoi_gian", 1], ["sai_nghia", 1]],
    );
  });
  test("lọc đúng lý do; lý do hết tin thì hiện lại tất cả thay vì danh sách rỗng", () => {
    assert.deepEqual(filterByReason(items, "sai_cau_truc").map((i) => i.item_id), ["nr-1", "nr-2"]);
    assert.equal(filterByReason(items, "").length, 4);
    assert.equal(filterByReason(items, "khong_nghe_ra").length, 4);
  });
  test("chín lý do của máy chủ đều có nhãn; lý do lạ không lộ mã", () => {
    assert.equal(Object.keys(REASON_SHORT_VI).length, 9);
    assert.equal(reasonOptions([{ item_id: "x", reason: "ly_do_moi" }])[0].label, "Lý do khác");
  });
});
