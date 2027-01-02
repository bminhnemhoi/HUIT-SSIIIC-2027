import assert from "node:assert/strict";
import { test } from "node:test";
import { countAt, grow, rankOf, sortByRank, thin } from "../src/components/province3d/far-wood.ts";

test("cây thưa dần theo khoảng cách, không đứt đoạn, và to lên có giới hạn", () => {
  assert.equal(thin(300), 1);
  for (let d = 100; d < 20000; d += 50) {
    assert.ok(thin(d + 50) <= thin(d));
    assert.ok(thin(d) - thin(d + 50) < 0.05);
  }
  assert.equal(grow(1), 1);
  assert.ok(grow(thin(20000)) <= 2.2);
});

test("xếp cây theo thứ tự bớt mà không mất hay lẫn cây nào", () => {
  const tree = (i) => [i, i * 2, i * 3, (i % 4) + ((i * 0.6180339) % 0.98), i + 0.5, i + 1, i + 2, i + 3];
  const parts = [Array.from({ length: 700 }, (_, i) => tree(i)), Array.from({ length: 300 }, (_, i) => tree(i + 700))].map((p) => new Float32Array(p.flat()));
  const { n, at, shape, upTo } = sortByRank(parts);
  assert.equal(n, 1000);
  assert.equal(new Set(Array.from({ length: n }, (_, j) => at[j * 4])).size, 1000);
  for (let j = 0; j < n; j++) assert.equal(shape[j * 4], at[j * 4] + 0.5);
  // Vẽ từ đầu danh sách thì không sót cây nào mà shader còn giữ ở khoảng cách đó.
  for (const d of [500, 1500, 4000, 8000, 12000]) {
    const drawn = countAt(upTo, d);
    for (let j = drawn; j < n; j++) assert.ok(rankOf(at[j * 4 + 3]) >= thin(d));
  }
  assert.equal(countAt(upTo, 15000), 0);
});
