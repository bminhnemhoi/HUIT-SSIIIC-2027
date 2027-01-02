// Hạn của phản ánh về dữ liệu cá nhân (F28 T073): không bao giờ nói nhiều hơn thời gian thật còn lại, và bảng loại yêu cầu
// khớp hợp đồng `contracts/kenh-phan-anh.md` mục 4. Chạy: pnpm test.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { describe, test } from "node:test";
import { kindOf, OUTCOME_VI, REQUEST_KINDS, timeLeft } from "@/lib/data-requests";

const now = "2026-12-30T08:00:00+07:00";
const read = (path) => readFileSync(new URL(`../../${path}`, import.meta.url), "utf8");

describe("phản ánh về dữ liệu cá nhân", () => {
  test("còn bao lâu tới hạn", () => {
    assert.deepEqual(timeLeft("2027-01-02T07:59:00+07:00", now), { late: false, text: "Còn 2 ngày" }, "2 ngày 23 giờ không thành 3 ngày");
    assert.deepEqual(timeLeft("2026-12-31T07:59:00+07:00", now), { late: false, text: "Còn 23 giờ" });
    assert.deepEqual(timeLeft("2026-12-30T08:30:00+07:00", now), { late: false, text: "Còn dưới 1 giờ" });
    assert.deepEqual(timeLeft("2026-12-30T07:30:00+07:00", now), { late: true, text: "Quá hạn dưới 1 giờ" });
    assert.deepEqual(timeLeft("2026-12-29T07:00:00+07:00", now), { late: true, text: "Quá hạn 1 ngày" });
    // Máy chủ trả giờ theo múi khác thì vẫn đúng.
    assert.deepEqual(timeLeft("2026-12-30T06:00:00Z", now), { late: false, text: "Còn 5 giờ" });
  });

  test("số ngày của từng loại khớp máy chủ", () => {
    const service = read("backend/src/cuunan/comms/data_requests.py");
    const server = Object.fromEntries([...service.matchAll(/DataRequestKind\.(\w+): (\d+)/g)].map(([, k, d]) => [k.toLowerCase(), Number(d)]));
    assert.deepEqual(Object.fromEntries(REQUEST_KINDS.map((k) => [k.value, k.days])), server);
  });

  test("chỉ hạn chế, phản đối và xóa được trả lời bằng Điều 19", () => {
    assert.deepEqual(REQUEST_KINDS.filter((k) => k.limited).map((k) => k.value).sort(), ["han_che", "phan_doi", "xoa"]);
    assert.equal(kindOf(null), undefined);
    assert.deepEqual(Object.keys(OUTCOME_VI).sort(), ["da_thuc_hien", "khong_ap_dung_dieu_19", "khong_thuc_hien"]);
  });
});
