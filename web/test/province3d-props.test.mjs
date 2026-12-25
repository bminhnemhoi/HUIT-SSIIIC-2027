import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";
import { parseHouses } from "../src/components/province3d/data.ts";
import { STRIP_M, bundStrips, lot, paddyGlsl } from "../src/components/province3d/ground-paddy.ts";
import { buildPaths } from "../src/components/province3d/ground-path.ts";
import { PROPS, depthsAt, housesAround, parseProps, placeDebris, roadsAround, tuftMaker, yardMaker } from "../src/components/province3d/ground-props.ts";
import { parseNet } from "../src/components/province3d/network.ts";
import { HALF_WIDTH, resample } from "../src/components/province3d/roads.ts";

const read = (f) => readFileSync(new URL(`../public/geo3d/${f}`, import.meta.url));
const buffer = (b) => b.buffer.slice(b.byteOffset, b.byteOffset + b.byteLength);

/** Bãi dốc 1 m trên 100 m: ngày đầu mép nước ở x = 0, ngày cuối nước rút về x = -200. */
function slope() {
  const side = 128;
  const cell = 8;
  const extent = [-512, -512, 512, 512];
  const data = new Uint8ClampedArray(side * side * 4);
  for (let r = 0; r < side; r++)
    for (let c = 0; c < side; c++) {
      const x = -512 + (c + 0.5) * cell;
      [0, -100, -200].forEach((edge, d) => (data[(r * side + c) * 4 + d] = Math.max((edge - x) / 100, 0) * 50));
    }
  const none = new Float32Array(side * side).fill(-50);
  return { meta: { extent, sea: { box: [-512, 512, 1024] } }, water: { width: side, height: side, data }, ground: { w: side, h: side, z: new Float32Array(side * side) }, free: [none, none, none], sea: { size: 2, rg: new Uint8Array(8) } };
}
const house = { n: 1, x: [2], y: [0], length: [20], width: [10], angle: [0] };

test("rác nằm dọc mép nước của đúng ngày đang xem và không nằm trong nhà", () => {
  const site = slope();
  const near = housesAround(house);
  for (const [time, edge] of [[0, 0], [1, -100], [2, -200]]) {
    const rows = placeDebris(site, near, edge, 0, 300, time, 0);
    const atEdge = rows.filter((r) => Math.abs(r.x - (edge - 14)) < 26);
    assert.ok(rows.length > 60, `ngày ${time}: chỉ có ${rows.length} món`);
    assert.ok(atEdge.length / rows.length > (time ? 0.6 : 0.8), `ngày ${time}: ${atEdge.length}/${rows.length} món ở mép nước`);
    for (const r of rows) assert.ok(!near.inside(r.x, r.y, 0.4) && (r.kind < 13 || PROPS[r.kind].name === "litter"));
    assert.ok(rows.some((r) => PROPS[r.kind].name === "litter"), "không có thảm rác");
  }
});

test("đất chưa từng ngập thì không có rác; độ sâu đọc đúng từng ngày", () => {
  const site = slope();
  const near = housesAround(house);
  assert.equal(placeDebris(site, near, 400, 0, 150, 0, 0).length, 0);
  assert.deepEqual(depthsAt(site, -100, 0).map((d) => Math.round(d * 10) / 10), [1, 0, 0]);
});

test("nhớ lại cụm rác thì kết quả không đổi khi mắt đã đi nơi khác", () => {
  const site = slope();
  const near = housesAround(house);
  const known = new Map();
  placeDebris(site, near, 0, 0, 300, 0, 0, new Map(), known);
  assert.ok(known.size > 100);
  assert.deepEqual(placeDebris(site, near, 30, 40, 300, 0, 0, new Map(), known), placeDebris(site, near, 30, 40, 300, 0, 0));
});

test("tệp mẫu có đủ đồ vật, đúng cỡ và nhẹ", () => {
  const props = parseProps(buffer(read("vat-lieu/do-vat.bin")));
  assert.equal(props.length, PROPS.length);
  props.forEach((g, k) => {
    g.computeBoundingBox();
    const { min, max } = g.boundingBox;
    const tris = g.getIndex().count / 3;
    assert.ok(tris <= (PROPS[k].name === "banana" ? 900 : 420), `${PROPS[k].name}: ${tris} tam giác`);
    assert.ok(max.z > 0.03 && max.z < 6 && min.z > -0.25, PROPS[k].name);
  });
});

test("chuối và hàng rào không đè lên nhà, không chắn đường", () => {
  const meta = JSON.parse(read("dong-hoa/meta.json"));
  const houses = parseHouses(buffer(read("dong-hoa/houses.bin")), meta);
  const net = parseNet(JSON.parse(read("dong-hoa/net.json")), meta);
  const paths = buildPaths(houses, net, meta.extent);
  const near = housesAround(houses);
  const make = yardMaker(houses, paths, near, meta.extent);
  const road = new Map();
  const key = (x, y) => `${Math.floor(x / 10)}:${Math.floor(y / 10)}`;
  for (const e of net.edges) if (!e.bridge) for (const [x, y] of resample(e.pts, 2)) road.set(key(x, y), [...(road.get(key(x, y)) ?? []), [x, y, HALF_WIDTH[e.rank]]]);
  let [rows, onRoad] = [0, 0];
  const kinds = new Set();
  for (let i = 0; i < paths.n; i += 7)
    for (const r of make(i)) {
      rows++;
      kinds.add(PROPS[r.kind].name);
      // Hàng rào dài 3 m từ gốc: xét cả hai đầu và giữa.
      for (const t of ["fence", "wall", "rail"].includes(PROPS[r.kind].name) ? [0, 1.5, 3] : [0]) {
        const [x, y] = [r.x + Math.cos(r.angle) * t, r.y + Math.sin(r.angle) * t];
        assert.ok(!near.inside(x, y, 0.2));
        let hit = false;
        for (const a of [-10, 0, 10]) for (const b of [-10, 0, 10]) for (const [rx, ry, half] of road.get(key(x + a, y + b)) ?? []) hit ||= Math.hypot(rx - x, ry - y) < half * 0.9;
        if (hit) onRoad++;
      }
    }
  assert.ok(rows > 1500, `${rows}`);
  assert.equal(onRoad, 0);
  assert.deepEqual([...kinds].sort(), ["banana", "fence", "hay", "jar", "rail", "wall"]);
});

test("khóm lúa dọc bờ: CPU và shader dùng chung một phép băm và một cách chia thửa", () => {
  const glsl = paddyGlsl("4.0");
  for (const part of ["73856093u", "19349663u", "1274126177u", "65536", "h >> 13", "h >> 16", "0xffffffu", "* 24.0", "/ 58.0"]) assert.ok(glsl.includes(part), part);
  const seen = new Set();
  for (let a = -300; a < 300; a++) {
    const v = lot(a, 3);
    assert.ok(v >= 0 && v < 1);
    seen.add(v);
  }
  assert.ok(seen.size > 595);

  const strips = bundStrips(900, -700, 135);
  assert.ok(strips.length > 2500 && strips.length < 5200, `${strips.length}`);
  // Tính lại như shader: mỗi dải phải cách tim bờ gần nhất đúng 1,02 m (bờ cong nên cho lệch vài phân).
  const line = (row) => row * 24 + (lot(row, 3) - 0.5) * 7;
  for (const s of strips) {
    assert.ok(Math.hypot(s.x - 900, s.y + 700) <= 135 && s.ripe >= 0.3 && s.ripe <= 1);
    const px = 0.906 * s.x - 0.423 * s.y + Math.sin(s.y / 31 + Math.sin(s.x / 53) * 1.4) * 1.3;
    const py = 0.423 * s.x + 0.906 * s.y + Math.sin(s.x / 37 + Math.sin(s.y / 47) * 1.7) * 1.3;
    let row = Math.floor(py / 24);
    if (py < line(row)) row--;
    else if (py > line(row + 1)) row++;
    const x = px / 58 + lot(row, 7);
    const side = Math.min(x - Math.floor(x), 1 - (x - Math.floor(x))) * 58;
    const edge = Math.min(side, py - line(row), line(row + 1) - py);
    assert.ok(Math.abs(edge - 1.02) < 0.08, `cách bờ ${edge}`);
  }
  assert.equal(STRIP_M, 1.5);
});

test("bụi cỏ chỉ mọc ở bãi cỏ và chân tường, không lên đường, không vào nhà, không vào ruộng", () => {
  const meta = JSON.parse(read("dong-hoa/meta.json"));
  const houses = parseHouses(buffer(read("dong-hoa/houses.bin")), meta);
  const net = parseNet(JSON.parse(read("dong-hoa/net.json")), meta);
  const near = housesAround(houses);
  const road = roadsAround(net);
  const paths = buildPaths(houses, net, meta.extent);
  // Ruộng ở nửa đông, cỏ ở nửa tây quanh căn nhà đầu tiên.
  const [hx, hy] = [houses.x[0], houses.y[0]];
  const make = tuftMaker(houses, paths, near, road, (x) => (x < hx ? 1 : 2), meta.extent);
  const [tx, ty] = [Math.floor(hx / 24), Math.floor(hy / 24)];
  const rows = [];
  for (let a = -3; a <= 3; a++) for (let b = -3; b <= 3; b++) rows.push(...make(tx + a, ty + b));
  assert.ok(rows.length > 200, `${rows.length}`);
  assert.ok(rows.some((r) => PROPS[r.kind].name === "rocks"), "không có đá");
  for (const r of rows) {
    assert.ok(["tuft", "rocks"].includes(PROPS[r.kind].name), PROPS[r.kind].name);
    assert.ok(!near.inside(r.x, r.y, 0.1) && !road(r.x, r.y, 0.3));
  }
  // Ở phía ruộng chỉ còn cỏ chân tường.
  for (const r of rows.filter((r) => r.x > hx + 30)) assert.ok(near.inside(r.x, r.y, 0.6), `cỏ mọc giữa ruộng tại ${r.x}, ${r.y}`);
});
