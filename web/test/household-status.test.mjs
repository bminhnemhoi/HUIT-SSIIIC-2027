// Ghi tình trạng hộ (F38 T049): đọc ô dán nhiều mã hộ, nhãn trạng thái ghi tay, câu báo mã vào sổ / không có trong
// sổ. Hàm thuần trong `lib/household-state.ts`. Chạy: pnpm test.
import assert from "node:assert/strict";
import { describe, test } from "node:test";
import {
  BULK_LIMIT,
  bulkResultText,
  MANUAL_SOURCE,
  MANUAL_STATE_OPTIONS,
  manualStateLabel,
  parseHouseholdIds,
} from "@/lib/household-state";

describe("parseHouseholdIds — ô dán nhiều mã hộ (F38 AC-F38-24)", () => {
  test("tách theo xuống dòng, dấu phẩy, chấm phẩy và khoảng trắng", () => {
    assert.deepEqual(parseHouseholdIds("H-0001\nH-0002, H-0003; H-0004"), [
      "H-0001",
      "H-0002",
      "H-0003",
      "H-0004",
    ]);
  });

  test("bỏ ô rỗng và mã lặp, giữ thứ tự lần đầu", () => {
    assert.deepEqual(parseHouseholdIds("  H-0002 ,, H-0001\nH-0002\n\n"), ["H-0002", "H-0001"]);
  });

  test("ô trống hoặc chỉ có dấu phân cách thì không có mã nào", () => {
    assert.deepEqual(parseHouseholdIds("   \n , ; "), []);
  });

  test("cắt ở trần của máy chủ", () => {
    const many = Array.from({ length: BULK_LIMIT + 20 }, (_, i) => `H-${i}`).join("\n");
    assert.equal(parseHouseholdIds(many).length, BULK_LIMIT);
  });
});

describe("nhãn trạng thái ghi tay (F38 T049)", () => {
  test("bốn lựa chọn ghi tay, đúng thứ tự hiển thị", () => {
    assert.deepEqual(
      MANUAL_STATE_OPTIONS.map((o) => o.value),
      ["da_so_tan", "o_lai_an_toan", "mat_lien_lac", "chua_ro"],
    );
    assert.equal(manualStateLabel("da_so_tan"), "Đã sơ tán");
    assert.equal(manualStateLabel("o_lai_an_toan"), "Ở lại, an toàn");
  });

  test("nguồn ghi tay là cán bộ", () => {
    assert.equal(MANUAL_SOURCE, "can_bo");
  });
});

describe("bulkResultText — báo rõ mã nào được, mã nào không", () => {
  test("mọi mã đều vào sổ", () => {
    assert.equal(bulkResultText(["H-0001", "H-0002"], []), '2 hộ đã ghi "đã sơ tán"');
  });

  test("kèm mã không có trong sổ, tối đa 5 mã rồi đếm phần còn lại", () => {
    assert.equal(
      bulkResultText(["H-0001"], ["H-9001", "H-9002"]),
      '1 hộ đã ghi "đã sơ tán". 2 mã không có trong sổ: H-9001, H-9002.',
    );
    const many = Array.from({ length: 8 }, (_, i) => `H-90${i}`);
    assert.match(bulkResultText([], many), /8 mã không có trong sổ: H-900, H-901, H-902, H-903, H-904 và 3 mã nữa\./);
  });
});
