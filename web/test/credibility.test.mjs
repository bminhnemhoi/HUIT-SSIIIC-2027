// Ba bậc độ tin cậy C của sự vụ (F13 T031, AC-F13-20): ngưỡng [Mục tiêu] chốt bởi người điều phối
// (Thấp < 0,25; Vừa 0,25–0,65; Cao ≥ 0,65), làm tròn 2 chữ số trước khi so. Chạy: pnpm test.
import assert from "node:assert/strict";
import { describe, test } from "node:test";
import { CREDIBILITY_BAND_VI, credibilityBand } from "@/lib/credibility";

describe("credibilityBand — màu độ tin cậy ba bậc (F13 AC-F13-20)", () => {
  test("ngưỡng Thấp / Vừa / Cao", () => {
    assert.equal(credibilityBand(0.24), "thap");
    assert.equal(credibilityBand(0.25), "vua");
    assert.equal(credibilityBand(0.55), "vua");
    assert.equal(credibilityBand(0.65), "cao");
  });

  test("làm tròn 2 chữ số trước khi so: 0,2 + 0,15 + 0,3 là Cao, không rớt xuống 0,6499", () => {
    assert.equal(0.2 + 0.15 + 0.3 < 0.65, true, "tổng số thực nhỏ hơn 0,65 trước khi làm tròn");
    assert.equal(credibilityBand(0.2 + 0.15 + 0.3), "cao");
  });

  test("giá trị thiếu hoặc không phải số thì trả null", () => {
    assert.equal(credibilityBand(undefined), null);
    assert.equal(credibilityBand(null), null);
    assert.equal(credibilityBand(Number.NaN), null);
    assert.equal(credibilityBand(Number.POSITIVE_INFINITY), null);
    assert.equal(credibilityBand("0.8"), null);
  });

  test("nhãn tiếng Việt của ba bậc", () => {
    assert.deepEqual(CREDIBILITY_BAND_VI, { cao: "Cao", vua: "Vừa", thap: "Thấp" });
  });
});
