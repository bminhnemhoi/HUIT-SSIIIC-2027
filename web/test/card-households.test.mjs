// Màn Đội (F15 T020, T029): dòng hộ do máy chủ trả là dict tự do nên kiểm tra kiểu trước khi hiện, và mã thẻ
// đang hiệu lực được đọc từ nhật ký của sự vụ (`CARD:TAO` / `CARD:THU_HOI`). Chạy: pnpm test.
import assert from "node:assert/strict";
import { describe, test } from "node:test";

const { parseCardHousehold, findCardId } = await import("@/lib/api/queries-field");

const entry = (seq, action, payload, incident_id = "inc-1") => ({
  seq,
  at: "2026-12-19T08:00:00+07:00",
  actor_kind: "system",
  actor_id: "the-nhiem-vu",
  action,
  incident_id,
  payload,
  ruleset_version: "1",
  model_version: null,
  prev_hash: "",
  hash: "",
});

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

describe("mã thẻ đang hiệu lực (F15 T020)", () => {
  test("lấy mã thẻ mới nhất của đúng đội", () => {
    const rows = [
      entry(0, "CARD:TAO", { card_id: "card-a", team_id: "doi-1" }),
      entry(1, "CARD:TAO", { card_id: "card-b", team_id: "doi-2" }),
    ];
    assert.equal(findCardId(rows, "inc-1", "doi-1"), "card-a");
    assert.equal(findCardId(rows, "inc-1", "doi-2"), "card-b");
  });

  test("thẻ đã thu hồi thì không trả mã", () => {
    const rows = [
      entry(0, "CARD:TAO", { card_id: "card-a", team_id: "doi-1" }),
      entry(1, "CARD:THU_HOI", { card_id: "card-a", reason: "đã xong" }),
    ];
    assert.equal(findCardId(rows, "inc-1", "doi-1"), null);
  });

  test("kế hoạch mới tạo thẻ mới thì lấy thẻ mới", () => {
    const rows = [
      entry(0, "CARD:TAO", { card_id: "card-a", team_id: "doi-1" }),
      entry(1, "CARD:THU_HOI", { card_id: "card-a", reason: "chuyển đội" }),
      entry(2, "CARD:TAO", { card_id: "card-c", team_id: "doi-1" }),
    ];
    assert.equal(findCardId(rows, "inc-1", "doi-1"), "card-c");
  });

  test("bỏ qua bản ghi của sự vụ khác và dòng không có card_id", () => {
    const rows = [
      entry(0, "CARD:TAO", { card_id: "card-x", team_id: "doi-1" }, "inc-2"),
      entry(1, "PRIORITY:DOI", { to: "P1" }),
      entry(2, "CARD:TAO", { card_id: "card-a", team_id: "doi-1" }),
    ];
    assert.equal(findCardId(rows, "inc-1", "doi-1"), "card-a");
  });
});
