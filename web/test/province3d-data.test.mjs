import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";
import { countArea, cutOff, houseNodes, inside } from "../src/components/province3d/analysis.ts";
import { countsAt, depthClassAt, onWater, parseHouses, parseSea, pickHouse, toLocal } from "../src/components/province3d/data.ts";
import { FAR, headroom, raisedDepth } from "../src/components/province3d/flood.ts";
import { accessTo, bodyLine, depthRange } from "../src/components/province3d/gauge.ts";
import { KIT, MODEL, modelFor, parseModels } from "../src/components/province3d/kit.ts";
import { parseSolids } from "../src/components/province3d/mover.ts";
import { edgeDepth, fillSpare, parseNet, routeTo, routeToDry } from "../src/components/province3d/network.ts";
import { HALF_WIDTH, buildRoads, edgesOf, roomBeside } from "../src/components/province3d/roads.ts";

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

test("mức ngập của nhà: giữ nguyên khoảng dữ liệu, không bịa số lẻ, và nói đúng tới đâu trên người", () => {
  assert.deepEqual(depthRange(3, -50, 0), { lo: 1, hi: 2 });
  assert.equal(bodyLine(depthRange(0, -1, 0)), "Nước chưa tới nhà");
  assert.equal(bodyLine(depthRange(1, 0, 0)), "Tới đầu gối người lớn");
  assert.equal(bodyLine(depthRange(3, 0, 0)), "Từ thắt lưng tới quá đầu người lớn");
  assert.equal(bodyLine(depthRange(4, 0, 0)), "Quá đầu người lớn");
  assert.deepEqual(depthRange(3, 0, 1), { lo: 2, hi: 3 });
  assert.deepEqual(depthRange(0, -1, 0.5), { lo: 0, hi: 0 });
});

test("lối vào nhà lấy mức xấu hơn giữa nhà và đường", () => {
  const net = demo();
  const dry = { lo: 0, hi: 0 };
  assert.equal(accessTo(net, [100, 0], dry, 0, 0), "boat");
  assert.equal(accessTo(net, [100, 0], dry, 1, 0), "road");
  assert.equal(accessTo(net, [100, 0], { lo: 0, hi: 0.5 }, 1, 0), "wade");
  assert.equal(accessTo(net, [100, 0], { lo: 0.5, hi: 1 }, 1, 0), "boat");
});

test("tệp mẫu nhà đọc được, mọi chỉ số nằm trong số đỉnh", () => {
  const b = readFileSync(new URL("../public/geo3d/vat-lieu/nha.bin", import.meta.url));
  const models = parseModels(b.buffer.slice(b.byteOffset, b.byteOffset + b.byteLength));
  assert.equal(models.length, 8);
  for (const m of models) assert.ok(m.index.array.every((i) => i < m.part.count));
});

test("khoanh vùng: khoanh trọn phường thì số nhà ngập khớp bảng, vùng rỗng thì bằng 0", () => {
  const ward = { ...houses, ward: undefined };
  const idx = [...Array(houses.n).keys()].filter((i) => houses.ward[i]);
  const only = { n: idx.length, x: Float32Array.from(idx, (i) => houses.x[i]), y: Float32Array.from(idx, (i) => houses.y[i]), depth: Uint8Array.from([0, 1, 2].flatMap((d) => idx.map((i) => houses.depth[d * houses.n + i]))), free: new Float32Array(idx.length * 3).fill(-50) };
  const all = [[-2e4, -2e4], [2e4, -2e4], [2e4, 2e4], [-2e4, 2e4]];
  const c = countArea(only, all, 0, 0);
  assert.equal(c.houses, meta.wardHouses);
  assert.deepEqual(c.levels, meta.counts[0]);
  assert.equal(countArea(ward, [[0, 0], [1, 1]], 0, 0).houses, 0);
  assert.ok(inside([[0, 0], [4, 0], [0, 4]], 1, 1));
  assert.ok(!inside([[0, 0], [4, 0], [0, 4]], 3, 3));
});

test("cô lập: chỉ tính nhà mà mọi lối ra đều ngập từ 0,5 m, và nước rút thì hết", () => {
  // Rìa trái x=0; nút 1 và 2 ở giữa, nối với rìa bằng đúng một đoạn ngập 1,5 m ngày đầu, 0,3 m ngày hai.
  const net = parseNet({ nodes: [[0, 50000], [50000, 50000], [52000, 50000]], edges: [[0, 1, 0, 0, 150, 30, 0], [1, 2, 0, 0, 0, 0, 0]] });
  const h = { n: 3, x: Float32Array.of(5000, 5190, 20), y: Float32Array.of(5010, 5010, 5010), depth: new Uint8Array(9), free: new Float32Array(9).fill(-50) };
  const box = [0, 0, 10000, 10000];
  const near = houseNodes(net, h);
  assert.deepEqual([...near], [1, 2, 0]);
  const wet = cutOff(net, h, near, box, 0, 0, undefined, 1);
  assert.equal(wet.houses, 2);
  assert.deepEqual(wet.groups.map((g) => g.houses), [2]);
  assert.deepEqual(wet.blocked, [0]);
  assert.equal(cutOff(net, h, near, box, 1, 0, undefined, 1).houses, 0);
  assert.equal(cutOff(net, h, near, box, 0, 0, Uint8Array.of(1, 0, 1), 1).houses, 1);
});

const file = (name) => {
  const b = readFileSync(new URL(`../public/geo3d/vat-lieu/${name}.bin`, import.meta.url));
  return b.buffer.slice(b.byteOffset, b.byteOffset + b.byteLength);
};

test("mỗi mẫu nhà có bản xa nhẹ hơn hẳn, cùng thứ tự", () => {
  const full = parseModels(file("nha"));
  const far = parseModels(file("nha-xa"));
  assert.equal(far.length, full.length);
  far.forEach((t, i) => assert.ok(t.triangles < 350 && t.triangles * 10 < full[i].triangles));
});

test("kiểu nhà mới chỉ dùng mẫu khi nền đủ rộng", () => {
  assert.equal(modelFor(KIT.school, 36, 8, null), MODEL.school);
  assert.equal(modelFor(KIT.barn, 30, 15, null), MODEL.barn);
  assert.equal(modelFor(KIT.flat, 11, 8, null), MODEL.flat);
  assert.equal(modelFor(KIT.shop, 10, 8, null), MODEL.shop);
  assert.equal(modelFor(KIT.barn, 8, 5, null), -1);
});

test("xe và xuồng quay đầu theo hướng chạy, đúng cỡ mét", () => {
  const [boat, pickup, truck] = parseSolids(file("cuu-ho"), [0.25]).map((g) => {
    g.computeBoundingBox();
    return g.boundingBox;
  });
  for (const b of [boat, pickup, truck]) assert.ok(b.max.x - b.min.x > 2 * (b.max.y - b.min.y));
  assert.ok(Math.abs(boat.min.z + 0.25) < 0.02);
  assert.ok(Math.abs(pickup.min.z) < 0.02);
});

test("tuyến cứu nằm trên mạng đường ở mọi nơi, kể cả rìa phường (đúng 1:1)", () => {
  const net = parseNet(JSON.parse(readFileSync(new URL("net.json", dir), "utf8")), meta);
  const seg = net.edges.flatMap((e) => e.pts.slice(1).map((p, i) => [...e.pts[i], ...p]));
  const off = ([x, y]) =>
    Math.min(
      ...seg.map(([a, b, c, d]) => {
        const [u, v] = [c - a, d - b];
        const t = Math.max(0, Math.min(1, ((x - a) * u + (y - b) * v) / (u * u + v * v || 1)));
        return Math.hypot(a + u * t - x, b + v * t - y);
      }),
    );
  for (const k of ["short", "safe"]) for (const c of meta.routes[k].line) assert.ok(off(toLocal(meta.origin, c)) < 2.5, `${k} ${c}`);
});

test("lan can và trụ chỉ dựng trên cầu, nằm trong bề rộng mặt cầu", () => {
  const net = parseNet(JSON.parse(readFileSync(new URL("net.json", dir), "utf8")), meta);
  const { rails, piers } = buildRoads(net, () => 0);
  const pts = net.edges.filter((e) => e.bridge).flatMap((e) => e.pts.slice(1).map((p, i) => [...e.pts[i], ...p]));
  const off = (x, y) =>
    Math.min(
      ...pts.map(([a, b, c, d]) => {
        const [u, v] = [c - a, d - b];
        const t = Math.max(0, Math.min(1, ((x - a) * u + (y - b) * v) / (u * u + v * v || 1)));
        return Math.hypot(a + u * t - x, b + v * t - y);
      }),
    );
  assert.ok(rails.length > 0 && piers.length > 0);
  for (let i = 0; i < rails.length; i += 8) {
    assert.ok(rails.slice(i, i + 8).every(Number.isFinite));
    assert.ok(off(rails[i], rails[i + 1]) < 6.8);
    assert.ok(Math.abs(rails[i + 7]) < 0.12, `dốc ${rails[i + 7]}`);
  }
  for (let i = 0; i < piers.length; i += 8) assert.ok(off(piers[i], piers[i + 1]) < 0.01);
  assert.equal(parseSolids(file("cau"), []).length, 5);
});

test("biển, sông hồ là mặt nước, đất liền và ngoài khung thì không", () => {
  // Ảnh 2 × 2: biển, sông / đất, đất. Khung vuông 200 m, góc tây bắc ở (-100, 100).
  const sea = parseSea({ width: 2, data: [255, 0, 0, 255, 0, 255, 0, 255, 0, 0, 0, 255, 60, 60, 0, 255] });
  const box = [-100, 100, 200];
  assert.equal(onWater(sea, box, -50, 50), true);
  assert.equal(onWater(sea, box, 50, 50), true);
  assert.equal(onWater(sea, box, -50, -50), false);
  assert.equal(onWater(sea, box, 50, -50), false);
  assert.equal(onWater(sea, box, 500, 0), false);
  assert.equal(onWater(sea, box, 0, -500), false);
});

test("khung biển phủ trọn vùng dữ liệu của phường", () => {
  const [left, top, side] = meta.sea.box;
  const [x0, y0, x1, y1] = meta.extent;
  assert.ok(left <= x0 + 0.01 && top >= y1 && left + side >= x1 && top - side <= y0);
});

test("nước lên thêm không loang qua biển để vòng vào đất bên kia", () => {
  // Một hàng: ngập, đất, biển, biển, đất.
  const [ground, depth] = [new Float32Array([1, 1, 0, 0, 1]), new Float32Array([1, 0, 0, 0, 0])];
  const open = headroom({ w: 5, h: 1 }, ground, depth);
  const shut = headroom({ w: 5, h: 1 }, ground, depth, new Uint8Array([0, 0, 1, 1, 0]));
  assert.ok(open[4] > FAR);
  assert.equal(shut[1], open[1]);
  assert.equal(shut[3], FAR);
  assert.equal(shut[4], FAR);
});

test("mép đường dừng trước tường nhà, hẹp một bên thì nhích sang bên trống", () => {
  // Đường chạy theo trục x; nhà 10 × 6 m bên trái, tường gần nhất cách tim 3 m.
  const room = roomBeside([0, 6, 1, 0, 5, 3]);
  const [right, left] = room(0, 0, 1, 0);
  assert.equal(right, Infinity);
  assert.ok(Math.abs(left - 3) < 1e-6);
  const [r, l] = edgesOf(4.6, [right, left]);
  assert.ok(l <= 2.5 && r > 4.6 && r <= 6.6);
  // Đi ngược chiều thì hai bên đổi chỗ; ra xa căn nhà thì đường rộng lại như cũ.
  assert.ok(Math.abs(room(0, 0, -1, 0)[0] - 3) < 1e-6);
  assert.deepEqual(edgesOf(4.6, room(60, 0, 1, 0)), [4.6, 4.6]);
  const edge = { a: 0, b: 1, m: 40, rank: 1, bridge: false, pts: [[-20, 0], [20, 0]] };
  const net = { edges: [edge], at: [[0], [0]] };
  const ys = (g) => [...g.getAttribute("position").array].filter((_, i) => i % 3 === 1);
  assert.ok(Math.max(...ys(buildRoads(net, () => 0).flat)) > 3);
  assert.ok(Math.max(...ys(buildRoads(net, () => 0, room).flat)) <= HALF_WIDTH[1]);
});
