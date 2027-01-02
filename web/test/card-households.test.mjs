// Màn Đội (F15 T029): dòng hộ do máy chủ trả là dict tự do nên kiểm tra kiểu trước khi hiện. Chạy: pnpm test.
import assert from "node:assert/strict";
import { describe, test } from "node:test";

const { parseCardHousehold } = await import("@/lib/api/queries-field");

describe("dòng hộ trên thẻ nhiệm vụ (F15 T029)", () => {
  test("nhận dòng đủ mã hộ và thôn, giữ số người và Plus Code", () => {
    assert.deepEqual(
      parseCardHousehold({
        household_id: "H-001",
        thon: "Thôn 2",
        members: 4,
        cannot_self_move: true,
        plus_code: "7P3Q5X2M+3F",
        state: "can_ho_tro",
        checked: false,
      }),
      {
        household_id: "H-001",
        thon: "Thôn 2",
        members: 4,
        cannot_self_move: true,
        plus_code: "7P3Q5X2M+3F",
        state: "can_ho_tro",
        checked: false,
      },
    );
  });

  test("thiếu mã hộ hoặc thôn thì bỏ dòng, không đoán", () => {
    assert.equal(parseCardHousehold(null), null);
    assert.equal(parseCardHousehold("H-001"), null);
    assert.equal(parseCardHousehold({ thon: "Thôn 2" }), null);
    assert.equal(parseCardHousehold({ household_id: "H-001" }), null);
    assert.equal(parseCardHousehold({ household_id: "", thon: "Thôn 2" }), null);
  });

  test("trường phụ sai kiểu thì về mặc định an toàn", () => {
    const row = parseCardHousehold({ household_id: "H-001", thon: "Thôn 2", members: "4", checked: "yes" });
    assert.equal(row.members, null);
    assert.equal(row.checked, false);
    assert.equal(row.state, "chua_ro");
    assert.equal(row.cannot_self_move, false);
    assert.equal(row.plus_code, null);
  });
});
