import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";
import { countsAt, depthClassAt, parseHouses, pickHouse, toLocal } from "../src/components/province3d/data.ts";
import { raisedDepth } from "../src/components/province3d/flood.ts";
import { edgeDepth, fillSpare, parseNet, routeTo, routeToDry } from "../src/components/province3d/network.ts";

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

test("đường khô bị nước giả định phủ lên thì không còn được coi là khô", () => {
  const e = { a: 0, b: 1, rank: 0, bridge: false, depth: [0, 0, 0], spare: [-0.4, -0.4, -50], pts: [], m: 10 };
  assert.equal(edgeDepth(e, 0, 0), 0);
  assert.ok(Math.abs(edgeDepth(e, 0, 1) - 0.6) < 1e-9);
  assert.equal(edgeDepth(e, 2, 2), 0);
  assert.equal(edgeDepth({ ...e, bridge: true }, 0, 2), 0);
});

// Hai lối từ nút 0 tới nút 2: lối ngắn qua nút 1 ngập 1,5 m ngày đầu, lối vòng qua nút 3 khô.
const demo = () =>
  parseNet({
    nodes: [[0, 0], [1000, 0], [2000, 0], [1000, 1500]],
    edges: [[0, 1, 0, 0, 150, 0, 0], [1, 2, 0, 0, 150, 0, 0], [0, 3, 0, 0, 0, 0, 0], [3, 2, 0, 0, 0, 0, 0]],
  });

test("tuyến tránh đoạn ngập sâu, hết ngập thì đi lối ngắn", () => {
  const net = demo();
  const wet = routeTo(net, [0, 0], [200, 0], 0);
  assert.equal(wet.floodedKm, 0);
  assert.ok(wet.km > 0.3);
  assert.ok(Math.abs(routeTo(net, [0, 0], [200, 0], 1).km - 0.2) < 1e-6);
});

test("chỗ khô phải cao hơn mặt nước, không có chỗ nào thì trả null", () => {
  const net = demo();
  fillSpare(net, (_d, x, y) => (y > 100 ? -5 : -0.1));
  const p = routeToDry(net, [0, 0], (_x, y) => (y > 100 ? -5 : -0.1), 1);
  assert.deepEqual(p.pts.at(-1), [100, 150]);
  assert.equal(routeToDry(net, [0, 0], () => 1, 1), null);
});

test("nước lên thêm: nhà trong vùng ngập không bao giờ giảm, và tọa độ khớp gốc", () => {
  assert.equal(raisedDepth(0, -0.5, 0.4), 0);
  assert.equal(raisedDepth(0, -0.5, 1.5), 1);
  assert.equal(raisedDepth(1.5, -0.05, 1), 2.5);
  assert.deepEqual(toLocal(meta.origin, meta.origin), [0, 0]);
});
