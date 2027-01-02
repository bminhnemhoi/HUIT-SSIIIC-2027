import assert from "node:assert/strict";
import { test } from "node:test";
import { PIXEL_BUDGET, sharpRatio } from "../src/components/province3d/gpu.ts";

test("màn 1080p vẽ dày như trước", () => {
  assert.equal(sharpRatio(1920, 1080, 1), 1.5);
});

test("màn 2880x1800 không vượt số điểm ảnh tối đa", () => {
  const r = sharpRatio(2304, 1300, 1.25);
  assert.ok(2304 * 1300 * r * r <= PIXEL_BUDGET * 1.001);
  assert.ok(r > 1.2);
});

test("màn rất to không vẽ mờ hơn một điểm ảnh mỗi điểm CSS; điện thoại giữ mức cũ", () => {
  assert.equal(sharpRatio(3840, 2160, 1), 1);
  assert.equal(sharpRatio(390, 844, 3), 2.1);
});
