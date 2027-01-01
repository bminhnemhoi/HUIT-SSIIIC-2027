// F41 T074: tỉnh vắng trong tệp cấp rủi ro thì nói "chưa có dữ liệu", không gọi là cấp 0 hay "chưa có cảnh báo" vì người xem
// dễ hiểu là an toàn. Chạy: pnpm test.
import assert from "node:assert/strict";
import { test } from "node:test";
import { t } from "@/components/vnmap/dict";
import { levelName } from "@/components/vnmap/regions-view";

test("không có dữ liệu thì không có số cấp và không có câu trấn an", () => {
  assert.equal(levelName(0), "chưa có dữ liệu");
  for (const said of [levelName(0), t.row(0, null), t.row(0, 3), t.mark(0), t.noLevel, t.calmList])
    assert.doesNotMatch(said, /0|cảnh báo|an toàn|bình thường/i, said);
});

test("tỉnh có dữ liệu giữ nguyên số và tên cấp", () => {
  assert.equal(t.mark(4), "4");
  assert.equal(levelName(4), "rủi ro rất lớn");
  assert.equal(t.row(4, 2), "cấp 4, 2 nơi cần cứu");
});
