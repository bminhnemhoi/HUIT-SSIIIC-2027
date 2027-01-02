import assert from "node:assert/strict";
import { test } from "node:test";

import { withPinned } from "../src/lib/queue-range.ts";

test("dòng đang chọn là dòng đầu và đã cuộn khuất: vẫn chỉ một dòng (#206)", () => {
  assert.deepEqual(withPinned([40, 41, 42], [0, 0], 2001), [0, 40, 41, 42]);
});

test("dòng đầu và dòng đang chọn luôn có mặt, đúng thứ tự", () => {
  assert.deepEqual(withPinned([40, 41], [0, 90], 100), [0, 40, 41, 90]);
  assert.deepEqual(withPinned([0, 1, 2], [0, 1], 100), [0, 1, 2]);
});

test("chưa chọn dòng nào, hoặc dòng đã rời danh sách, thì không thêm gì", () => {
  assert.deepEqual(withPinned([5, 6], [-1, 200], 100), [5, 6]);
});
