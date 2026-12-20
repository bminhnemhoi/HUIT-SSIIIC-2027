import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";
import { countsAt, depthClassAt, parseHouses, pickHouse } from "../src/components/province3d/data.ts";

const dir = new URL("../public/geo3d/dong-hoa/", import.meta.url);
const meta = JSON.parse(readFileSync(new URL("meta.json", dir), "utf8"));
const raw = readFileSync(new URL("houses.bin", dir));
const houses = parseHouses(raw.buffer.slice(raw.byteOffset, raw.byteOffset + raw.byteLength), meta);

test("số nhà ngập trên bảng khớp đúng dữ liệu từng căn, cả ba ngày", () => {
  for (let d = 0; d < 3; d++) {
    const n = [0, 0, 0];
    for (let i = 0; i < houses.n; i++) {
      const c = houses.depth[d * houses.n + i];
      if (!houses.ward[i] || c === 0) continue;
      n[c < 3 ? 0 : c === 3 ? 1 : 2] += 1;
    }
    assert.deepEqual(n, meta.counts[d]);
  }
});

test("đúng mốc thì trả số đo, giữa hai mốc thì nội suy", () => {
  const c = [[10, 4, 0], [20, 0, 2], [0, 0, 0]];
  assert.deepEqual(countsAt(c, 0), [10, 4, 0]);
  assert.deepEqual(countsAt(c, 0.5), [15, 2, 1]);
  assert.deepEqual(countsAt(c, 2), [0, 0, 0]);
});

test("bấm vào tâm nhà chọn đúng căn đó, bấm ra biển thì không chọn gì", () => {
  const i = Math.floor(houses.n / 2);
  const hit = pickHouse(houses, houses.x[i], houses.y[i]);
  assert.ok(Math.hypot(houses.x[hit] - houses.x[i], houses.y[hit] - houses.y[i]) < 60);
  assert.equal(pickHouse(houses, 1e6, 1e6), -1);
  assert.ok(depthClassAt(houses, hit, 0) >= 0);
});

test("tệp nhà thiếu byte thì báo lỗi, không vẽ sai", () => {
  assert.throws(() => parseHouses(new ArrayBuffer(18), meta));
});
