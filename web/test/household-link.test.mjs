// Gắn hộ vào sự vụ (F38 T044): nhãn khoảng cách và tên thôn của hộ ứng viên. Hàm thuần trong
// `lib/household-state.ts`. Chạy: pnpm test.
import assert from "node:assert/strict";
import { describe, test } from "node:test";
import { formatHouseholdDistance, householdThonLabel } from "@/lib/household-state";

describe("formatHouseholdDistance — khoảng cách hộ ứng viên (F38 AC-F38-21)", () => {
  test("dưới một ki-lô-mét thì ghi mét, làm tròn", () => {
    assert.equal(formatHouseholdDistance(50), "50 m");
    assert.equal(formatHouseholdDistance(50.4), "50 m");
    assert.equal(formatHouseholdDistance(999.6), "1000 m");
  });

  test("từ một ki-lô-mét thì ghi km, dấu phẩy thập phân tiếng Việt", () => {
    assert.equal(formatHouseholdDistance(1000), "1,0 km");
    assert.equal(formatHouseholdDistance(1430), "1,4 km");
  });

  test("thiếu khoảng cách thì nói rõ chưa rõ, không bịa số", () => {
    assert.equal(formatHouseholdDistance(null), "chưa rõ khoảng cách");
  });
});

describe("householdThonLabel — tên thôn cạnh mã hộ", () => {
  test("giữ tên đã có chữ Thôn, kể cả khác hoa thường", () => {
    assert.equal(householdThonLabel("Thôn 2"), "Thôn 2");
    assert.equal(householdThonLabel("thôn Đông"), "thôn Đông");
  });

  test("dữ liệu chỉ ghi số hoặc tên trơn thì thêm chữ Thôn", () => {
    assert.equal(householdThonLabel("2"), "Thôn 2");
    assert.equal(householdThonLabel("  Đông  "), "Thôn Đông");
  });
});
