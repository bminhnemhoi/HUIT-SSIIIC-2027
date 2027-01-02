import { readFileSync } from "node:fs";
import assert from "node:assert/strict";
import { test } from "node:test";
import { isPatch, patchedUrl } from "../src/components/nation3d/cloud-patch.ts";
import { communeAt, levelOf, provincesOf, search } from "../src/components/nation3d/communes.ts";
import { canopy, lookOf, markBelt, netOf, palmShare, surfaceAt, roadRank, treeShape, softEdge } from "../src/components/nation3d/near-tiles.ts";
import { PATCH_LENGTH, paintsWater, patchCorner, patchTone, toneSpot } from "../src/components/nation3d/fresh-water.ts";
import { withSea } from "../src/components/nation3d/sea-tiles.ts";
import { shareTiles } from "../src/components/nation3d/shared-tiles.ts";
import { houseOnRay } from "../src/components/nation3d/pick.ts";
import { readPoint, shownFrom } from "../src/components/nation3d/points.ts";
import { calmRoof } from "../src/components/nation3d/roof-tone.ts";
import { blend, clipTo, isFine, shapeAt, shapesOf, softRing, softened } from "../src/components/nation3d/scope.ts";
import { depthRangeOf } from "../src/components/nation3d/no-stall.ts";
import { parseRocks, rockSpots } from "../src/components/nation3d/rocks.ts";
import { enlarge, withSharpDem } from "../src/components/nation3d/sharp-dem.ts";
import { createToneMap, landOf, seaOf, toneOf } from "../src/components/nation3d/tone-map.ts";
import { steady } from "../src/components/nation3d/steady-source.ts";
import { drawnSign, overlaps, skipIdlePairs } from "../src/components/nation3d/terrain-pairs.ts";
import { drawnHeight, footingOf, meshHeight, sheetHeight } from "../src/components/nation3d/footing.ts";
import { sheetPlace, standOn } from "../src/components/nation3d/ground-map.ts";
import { treesToDraw } from "../src/components/nation3d/far-trees.ts";
import { demAt, parseHouseTile, tilesAround } from "../src/components/nation3d/tiles.ts";
import { baysOf, farTowers, isTower, towerShape } from "../src/components/nation3d/towers.ts";
import { imageryTileSize } from "../src/components/province3d/map-style.ts";

/** Ghi một ô nhà đúng định dạng ở đầu data/tools/vn3d/houses.py. */
function tile(list) {
  const n = list.length;
  const tail = list.flatMap((h, i) => (h.height > 25.4 ? [[i, h.height]] : []));
  const fixed = 4 + n * 13;
  const start = Math.ceil(fixed / 4) * 4;
  const v = new DataView(new ArrayBuffer(start + 4 + tail.length * 6));
  v.setUint32(0, n, true);
  let o = 4;
  for (const [key, k] of [["x", 65536], ["y", 65536], ["length", 50], ["width", 50], ["angle", 65536 / Math.PI]])
    for (const h of list) {
      v.setUint16(o, Math.round(h[key] * k), true);
      o += 2;
    }
  for (const h of list) v.setUint8(o++, Math.min(Math.round(h.height * 10), 255));
  for (const h of list) v.setUint8(o++, h.measured);
  for (const h of list) v.setUint8(o++, h.seed);
  v.setUint32(start, tail.length, true);
  tail.forEach(([i], j) => v.setUint32(start + 4 + j * 4, i, true));
  tail.forEach(([, h], j) => v.setUint16(start + 4 + tail.length * 4 + j * 2, h * 10, true));
  return v.buffer;
}

test("ô ảnh có mây đổi sang ô đã vá ở mọi mức, ô khác giữ nguyên", () => {
  const at = patchedUrl((z, x, y) => `esri/${z}/${x}/${y}`, () => new Set(["100/200"]));
  assert.equal(at(16, 100, 200), "/vn3d/anh-va/16/100/200");
  assert.equal(at(18, 403, 801), "/vn3d/anh-va/18/403/801");
  assert.equal(at(18, 404, 801), "esri/18/404/801");
  assert.equal(at(16, 101, 200), "esri/16/101/200");
  // Bộ vá chỉ có từ mức 16: tấm màu xin mức 14, đổi địa chỉ thì nhận về ô rỗng và vách đá biến mất.
  assert.equal(at(14, 25, 50), "esri/14/25/50");
  // Màu mái chỉ đọc từ ảnh gốc.
  assert.deepEqual([at(16, 100, 200), at(16, 101, 200)].map(isPatch), [true, false]);
});

test("mái: đỏ tươi thành đỏ gạch, ngói và tôn xanh giữ nguyên, sắc gần nhau ra màu gần nhau", () => {
  for (const hot of [[230, 30, 40], [235, 60, 95]]) {
    const [r, g, b] = calmRoof(hot);
    assert.ok(r > g && g > b, "ra sắc gạch, không ra hồng");
    assert.ok(1 - b / r < 0.55 && r < hot[0] * 0.8);
  }
  for (const same of [[190, 100, 70], [150, 88, 66], [20, 90, 220], [90, 160, 190], [0, 0, 0]]) assert.deepEqual(calmRoof(same), same);
  // Đi quanh vòng sắc, từ tím qua đỏ, ngói tới vàng rồi sang xanh: mỗi bước nhỏ chỉ đổi màu một ít.
  const ring = (t) => [0, 8, 4].map((n) => { const k = (n + t * 12) % 12; return 220 * (0.5 - 0.45 * Math.max(-1, Math.min(k - 3, 9 - k, 1))); });
  for (let i = 0; i < 1000; i++) {
    const [a, b] = [calmRoof(ring(i / 1000)), calmRoof(ring((i + 1) / 1000))];
    assert.ok(Math.max(...a.map((v, j) => Math.abs(v - b[j]))) < 6, `nhảy màu ở ${i}`);
  }
});

test("mức nhìn theo độ phóng, và xã dưới tâm nhìn", () => {
  assert.deepEqual([5, 12, 17].map(levelOf), ["nation", "commune", "house"]);
  const xa = (code, name, bbox) => ({ code, name, bbox, province: "Tỉnh A", province_code: "1", houses: 1 });
  const list = [xa("1", "Xã Lớn", [108, 12, 109, 13]), xa("2", "Phường Nhỏ", [108.6, 12.6, 108.8, 12.8]), xa("3", "Đặc khu Trường Sa", [111, 7, 117, 12])];
  assert.equal(communeAt(list, [108.7, 12.7]).code, "2");
  assert.equal(communeAt(list, [108.1, 12.1]).code, "1");
  assert.equal(communeAt(list, [109.5, 15]), null);
  assert.equal(communeAt(list, [112, 9]), null, "không hạ xuống giữa biển Trường Sa");
});

test("ô nhà: đúng vị trí, kích thước mét thật, và nhà cao hơn 25,5 m lấy ở phần đuôi", () => {
  const t = parseHouseTile(tile([
    { x: 0.25, y: 0.5, length: 12, width: 6, angle: Math.PI / 2, height: 4.2, measured: 0, seed: 9 },
    { x: 0.75, y: 0.125, length: 40, width: 30, angle: 0, height: 81, measured: 1, seed: 200 },
    { x: 0.5, y: 0.5, length: 5, width: 5, angle: 1, height: 3.5, measured: 0, seed: 0 },
  ]));
  assert.equal(t.n, 3);
  assert.deepEqual([t.x[0], t.y[1]], [0.25, 0.125]);
  assert.ok(Math.abs(t.length[0] - 12) < 0.02 && Math.abs(t.angle[0] - Math.PI / 2) < 1e-3);
  assert.ok(Math.abs(t.height[1] - 81) < 1e-3 && Math.abs(t.height[0] - 4.2) < 1e-3);
  assert.deepEqual([...t.measured], [0, 1, 0]);
});

test("độ cao: đúng điểm lưới thì trả đúng số, giữa hai điểm thì nội suy", () => {
  const px = new Uint8ClampedArray(256 * 256 * 4);
  const put = (i, j, m) => px.set([(m + 32768) >> 8, (m + 32768) & 255, 0, 255], (j * 256 + i) * 4);
  for (let j = 0; j < 256; j++) for (let i = 0; i < 256; i++) put(i, j, i * 2);
  assert.equal(demAt(px, 10.5 / 256, 3.5 / 256), 20);
  assert.equal(demAt(px, 11 / 256, 3.5 / 256), 21);
});

test("ô quanh chỗ nhìn: gần tâm trước, không quá số cho phép, không ra ngoài khung", () => {
  const N = 2 ** 14;
  const c = { x: 13170.5 / N, y: 7590.5 / N };
  const all = tilesAround({ x0: 0, y0: 0, x1: 1, y1: 1 }, c, 20);
  assert.equal(all.length, 20);
  assert.deepEqual([all[0].x, all[0].y], [13170, 7590]);
  assert.equal(tilesAround({ x0: 13170.1 / N, y0: 7590.1 / N, x1: 13171.2 / N, y1: 7590.9 / N }, c, 20).length, 2);
});

test("tìm nơi: bỏ dấu, tên đúng đứng trước, gõ kèm tỉnh được; quần đảo không kéo khung tỉnh ra biển", () => {
  const list = [
    { code: "1", name: "Phường Đông Hòa", province: "Tỉnh Đắk Lắk", province_code: "66", bbox: [109.2, 12.9, 109.4, 13], houses: 5 },
    { code: "2", name: "Phường Đông Hòa", province: "Thành phố Hồ Chí Minh", province_code: "79", bbox: [106.7, 10.8, 106.8, 10.9], houses: 9 },
    { code: "3", name: "Đặc khu Trường Sa", province: "Tỉnh Khánh Hòa", province_code: "56", bbox: [111, 7, 115, 11], houses: 1 },
    { code: "4", name: "Phường Nha Trang", province: "Tỉnh Khánh Hòa", province_code: "56", bbox: [109.1, 12.2, 109.3, 12.3], houses: 7 },
  ];
  const provinces = provincesOf(list);
  assert.equal(provinces.find((p) => p.code === "56").bbox[2], 109.3);
  assert.equal(provinces.find((p) => p.code === "56").houses, 8);
  assert.equal(search(list, provinces, "dong hoa dak lak")[0].item.code, "1");
  assert.equal(search(list, provinces, "khánh hòa")[0].kind, "province");
  assert.equal(search(list, provinces, "truong sa")[0].item.code, "3");
  assert.deepEqual(search(list, provinces, "a"), []);
});

test("số ngập chỉ tính phần trong ranh giới, và bản gần thay bản xa đúng trong khung", () => {
  const sq = (x, y, d) => [[x, y], [x + d, y], [x + d, y + d], [x, y + d], [x, y]];
  const [home] = shapesOf({ type: "FeatureCollection", features: [{ type: "Feature", properties: { code: "66", name: "Đắk Lắk" }, geometry: { type: "Polygon", coordinates: [sq(108, 12, 2)] } }] });
  const make = (...polys) => ({ layers: [{ kind: "flood", data: { features: [{ geometry: { type: "MultiPolygon", coordinates: polys }, properties: { area_ha: 999 } }] } }, { kind: "river", data: { features: [{ geometry: { coordinates: [109, 13] } }, { geometry: { coordinates: [105, 13] } }] } }] });
  const got = clipTo(make([sq(108.5, 12.5, 0.01)], [sq(105, 12.5, 0.5)]), [home]);
  assert.equal(got.layers[0].data.features[0].geometry.coordinates.length, 1);
  assert.ok(Math.abs(got.layers[0].data.features[0].properties.area_ha - 120.2) < 1);
  assert.equal(got.layers[1].data.features.length, 1);
  assert.equal(shapeAt([105, 13], [home]), undefined);
  const mix = blend(make([sq(108.5, 12.5, 0.01)], [sq(109.5, 13.5, 0.01)]), make([sq(108.52, 12.52, 0.001)]), [108.4, 12.4, 108.9, 12.9]);
  assert.deepEqual(mix.layers[0].data.features.map((f) => f.geometry.coordinates[0][0][0][0]), [109.5, 108.52]);
});

test("mạng đường của một ô: nối hai đoạn chung đầu, nhớ đầu bị cắt ở mép ô", () => {
  const net = netOf([
    { rank: 1, bridge: false, pts: [[0, 0], [50, 0]], cutStart: true, cutEnd: false },
    { rank: 1, bridge: true, pts: [[50.05, 0.02], [90, 0]], cutStart: false, cutEnd: false },
    { rank: 1, bridge: false, pts: [[5, 5], [5.1, 5]], cutStart: false, cutEnd: false },
  ]);
  assert.equal(net.edges.length, 2);
  assert.equal(net.edges[0].b, net.edges[1].a);
  assert.deepEqual([...net.open], [net.edges[0].a]);
  assert.equal(roadRank("footway"), -1);
  assert.equal(roadRank("trunk"), 0);
});

test("kiểu nhà: nhà cao thành khối nhiều tầng đúng chiều cao, nhà thấp dùng mẫu nhà ở", () => {
  const tall = lookOf({ length: 30, width: 20, height: 66, measured: true }, null, 5, 0.3);
  assert.deepEqual([tall.tall, tall.eave, tall.floors], [true, 66, 20]);
  assert.equal(lookOf({ length: 10, width: 8, height: 4, measured: false }, null, 30, 0.3).tall, false);
});

test("cây: theo tỉ lệ phủ tán, không có tán thì không có cây; miền Bắc và trên núi ít dừa", () => {
  assert.equal(canopy(0.01, 8, 80).count, 0);
  assert.equal(canopy(0.6, 0.5, 80).count, 0);
  assert.ok(canopy(0.9, 8, 80).count > canopy(0.3, 8, 80).count);
  assert.ok(palmShare(10, 2, 1) > palmShare(21, 2, 1));
  assert.equal(palmShare(10, 900, 1), 0);
});

test("cây: rừng bị thủng số đo thì trồng minh họa, lỗ nhỏ theo cây quanh đó, ruộng thì không", () => {
  const tile = (land) => { const px = new Uint8Array(256 * 256 * 4); for (let i = 0; i < px.length; i += 4) px[i] = land; return px; };
  const forest = tile(1);
  assert.deepEqual([surfaceAt(forest, 0, 0).guessed, surfaceAt(forest, 255, 255).guessed], [true, true]);
  forest.set([1, 50, 200], (100 * 256 + 102) * 4);
  const hole = surfaceAt(forest, 100, 100);
  assert.deepEqual([hole.height, hole.guessed, hole.cover > 0.5], [10, true, true]);
  assert.deepEqual([surfaceAt(forest, 102, 100).height, surfaceAt(forest, 102, 100).guessed], [10, false]);
  assert.equal(surfaceAt(forest, 110, 100).guessed, true);
  assert.equal(surfaceAt(tile(4), 100, 100).cover, 0);
});

test("cây ven bãi: chỉ ở dải 14–75 m sau bãi cát, không trên khu nhà; chỗ đã có rừng giữ số đo", () => {
  const px = new Uint8ClampedArray(256 * 256 * 4).fill(255);
  const sea = new Uint8Array(258 * 516 * 4);
  const code = (m) => Math.round(128 + (127 * Math.asinh(m / 60)) / Math.asinh(1600 / 60));
  for (let r = 0; r < 256; r++)
    for (let c = 0; c < 256; c++) {
      px.set([c === 40 ? 5 : 3, c === 41 ? 60 : 0, c === 41 ? 200 : 0], (r * 256 + c) * 4);
      const q = ((r + 1) * 258 + c + 1) * 4;
      sea[q] = code(c < 20 ? -40 : c < 30 ? -5 : c < 50 ? -40 : c < 60 ? -200 : 30);
      sea[q + 258 * 258 * 4] = c < 20 ? 0 : 255;
    }
  markBelt(px, sea, [0, 0, 1]);
  const at = [10, 25, 35, 40, 41, 55, 80].map((c) => surfaceAt(px, c, 100));
  assert.deepEqual(at.map((s) => s.belt), [false, false, true, false, true, false, false]);
  assert.deepEqual([at[2].cover, at[2].height, at[2].guessed], [0.18, 8, true]);
  assert.deepEqual([at[4].height, at[4].guessed], [12, false]);
  assert.deepEqual([palmShare(12, 3, 3, true), palmShare(17, 3, 3, true), palmShare(20, 3, 3, true)], [0.8, 0.35, 0.05]);
  const [, wide, high] = treeShape({ fx: 0, fy: 0, s: 0.4, size: 0.5 }, 8, 2.4, 0, true);
  assert.deepEqual([high, Math.round((wide / high) * 100)], [11.5, 18]);
});

test("màu sông: tô sông và hồ lớn, để yên hồ nhỏ và ao nuôi; tấm màu khớp khung", () => {
  assert.deepEqual([["river", 0.1], ["lake", 1], ["lake", 9], ["pond", 5], ["pond", 80], ["salt_pond", 90], ["fishpond", 90], [undefined, 90]].map(([c, ha]) => paintsWater(c, ha)), [true, false, true, false, true, false, false, false]);
  const [u, v] = toneSpot((106 + 180) / 360, 0.5 - Math.asinh(Math.tan((8 * Math.PI) / 180)) / Math.PI / 2, 0);
  assert.ok(Math.abs(u - 0.5) < 1e-9 && Math.abs(v - 1) < 1e-9);
  const g = { width: 480, height: 976, data: Uint8Array.from({ length: 960 * 976 * 4 }, (_, k) => (k % 4 === 1 ? ((k >> 2) % 960 < 480 ? 0 : 255) : k % 4 ? 0 : ((k >> 2) % 480) % 256)) };
  const c = { x: (106 + 180) / 360, y: 0.47 };
  const corner = patchCorner(g, c);
  const x = toneSpot(c.x, c.y, 0)[0] * 480 - 0.5 - corner[0];
  assert.ok(x >= 1.5 && x <= 3.5, "chỗ nhìn nằm giữa mảng 6 điểm");
  const to = new Float32Array(PATCH_LENGTH);
  patchTone(g, corner, to);
  assert.equal(Math.round(to[3 * 2] * 255), (corner[0] + 2) % 256);
  assert.deepEqual([to[1], to[PATCH_LENGTH / 2 + 1], to[PATCH_LENGTH / 2]], [0, 1, to[0]], "nửa đầu là sông, nửa sau là hồ");
});

test("ô dùng chung: xin một lần, mỗi nơi một bản chép, hủy khi không còn ai cần", async () => {
  const asked = [];
  let finish = () => {};
  const p = shareTiles({ getZxy: (z, x, y, signal) => new Promise((ok, no) => {
    asked.push(x);
    signal.addEventListener("abort", () => no(new Error("hủy")));
    finish = () => ok({ data: new Uint8Array([x]).buffer });
  }) }, 2);
  const get = (x, signal) => { const t = p.getZxy(1, x, 0, signal); finish(); return t; };
  const both = [p.getZxy(1, 7, 0), p.getZxy(1, 7, 0)];
  finish();
  const [a, b] = await Promise.all(both);
  assert.deepEqual([asked, new Uint8Array(a.data)[0], a.data === b.data], [[7], 7, false]);

  const [one, two] = [new AbortController(), new AbortController()];
  const [x, y] = [p.getZxy(1, 8, 0, one.signal), p.getZxy(1, 8, 0, two.signal)];
  one.abort();
  finish();
  assert.equal(new Uint8Array((await y).data)[0], 8, "một nơi bỏ thì nơi kia vẫn nhận được");
  await x;

  const stop = new AbortController();
  const gone = p.getZxy(1, 9, 0, stop.signal);
  stop.abort();
  await assert.rejects(gone);
  await get(9);
  assert.deepEqual(asked, [7, 8, 9, 9], "đã hủy thì lần sau xin lại");
  await get(7);
  assert.equal(asked.length, 5, "ô cũ nhất đã nhường chỗ");
});

test("mặt nước: ô nền tải trước ảnh vệ tinh, ô mịn tải sau; cả hai vẽ ngay trên ảnh, ô nền nằm dưới", () => {
  const style = withSea({ version: 8, sources: { anh: {} }, layers: [{ id: "anh" }, { id: "bong-nui" }, { id: "ten" }] });
  assert.deepEqual(Object.keys(style.sources), ["bien-nen", "anh", "bien"]);
  assert.deepEqual(style.layers.map((l) => l.id), ["anh", "bien-nen", "bien", "bong-nui", "ten"]);
});

test("điểm cứu hộ: loại lạ thì bỏ, không tên thì lấy tên loại, loại gấp hiện từ xa", () => {
  assert.equal(readPoint({ loai: "la", ten: "X" }, [106, 10]), null);
  assert.deepEqual(readPoint({ loai: "ben_thuyen", nguon: "OSM" }, [106, 10]), { name: "Bến thuyền", kind: "Bến thuyền", source: "OpenStreetMap", at: [106, 10] });
  assert.equal(readPoint({ loai: "benh_vien", ten: " Bệnh viện A ", nguon: "OSM+Overture" }, [106, 10]).name, "Bệnh viện A");
  assert.match(readPoint({ loai: "cho", ten: "Chợ B", nguon: "Overture" }, [106, 10]).source, /chưa đối chiếu vị trí/);
  assert.ok(shownFrom("benh_vien") < shownFrom("truong_hoc"));
});

test("danh thắng: đủ 34 tỉnh, mẫu đọc được, nhà trùng nền bị bỏ, nhà bên cạnh còn", async () => {
  const { parseLandmark, withoutLandmarks, searchLandmarks } = await import("../src/components/nation3d/landmarks.ts");
  const { readFile } = await import("node:fs/promises");
  const dir = new URL("../public/geo3d/danh-thang/", import.meta.url);
  const list = JSON.parse(await readFile(new URL("bang.json", dir), "utf8"));
  assert.equal(new Set(list.map((l) => l.tinh)).size, 34);
  for (const l of list) {
    const raw = await readFile(new URL(`${l.id}.bin`, dir));
    const solids = parseLandmark(raw.buffer.slice(raw.byteOffset, raw.byteOffset + raw.byteLength), l.goc);
    assert.equal(solids.length, 2, l.id);
    for (const s of solids) assert.ok(s.index.every((i) => i * 3 < s.position.length), l.id);
  }
  const n = 2 ** 14;
  const [x, y] = [13000, 7400];
  const lon = (u) => ((x + u) / n) * 360 - 180;
  const lat = (v) => (Math.atan(Math.sinh(Math.PI * (1 - (2 * (y + v)) / n))) * 180) / Math.PI;
  const one = (a, b) => Float32Array.of(a, b);
  const tile = { n: 2, x: one(0.5, 0.8), y: one(0.5, 0.8), length: one(9, 10), width: one(5, 6), height: one(4, 7), angle: one(0, 1), measured: Uint8Array.of(0, 1), seed: Uint8Array.of(3, 4) };
  const left = withoutLandmarks(tile, { x, y, n }, [[[lon(0.4), lat(0.4)], [lon(0.6), lat(0.4)], [lon(0.6), lat(0.6)], [lon(0.4), lat(0.6)]]]);
  assert.deepEqual([left.n, left.height[0], left.measured[0], left.seed[0]], [1, 7, 1, 4]);
  assert.equal(searchLandmarks(list, "ngo mon")[0]?.id, "ngo-mon");
});

test("khối khổng lồ vắt trên sườn núi bị bỏ; xưởng to trên đất bằng, nhà nhỏ trên dốc và nhà có số đo thì giữ", async () => {
  const { withoutSlopeSlabs } = await import("../src/components/nation3d/tiles.ts");
  const f = (...a) => Float32Array.of(...a);
  const h = { n: 3, x: f(0.5, 0.5, 0.5), y: f(0.5, 0.5, 0.5), length: f(270, 20, 270), width: f(215, 10, 215), height: f(5, 4, 5), angle: f(0.4, 0, 0.4), measured: Uint8Array.of(0, 0, 1), seed: Uint8Array.of(1, 2, 3) };
  assert.deepEqual([...withoutSlopeSlabs(h, 2300, (x) => x * 2300 * 0.3).seed], [2, 3]);
  assert.equal(withoutSlopeSlabs(h, 2300, () => 12).n, 3);
});

test("ảnh danh thắng: tệp có thật, đủ tác giả, giấy phép mở và trang gốc", async () => {
  const { access, readFile } = await import("node:fs/promises");
  const dir = new URL("../public/geo3d/danh-thang/", import.meta.url);
  const photos = JSON.parse(await readFile(new URL("anh.json", dir), "utf8"));
  const ids = new Set(JSON.parse(await readFile(new URL("bang.json", dir), "utf8")).map((l) => l.id));
  assert.ok(Object.keys(photos).length >= 20);
  for (const [id, p] of Object.entries(photos)) {
    assert.ok(ids.has(id), id);
    await access(new URL(`anh/${id}.webp`, dir));
    assert.ok(p.tac_gia && p.rong > 0 && p.cao > 0, id);
    assert.match(p.giay_phep, /^(CC0|CC BY(-SA)? \d\.\d|Public domain)$/, id);
    assert.match(p.trang_goc, /^https:\/\/commons\.wikimedia\.org\/wiki\//, id);
  }
});

test("ảnh vệ tinh: màn hình càng dày điểm ảnh thì ô càng nhỏ, có chặn hai đầu", () => {
  assert.deepEqual([0.5, 1, 1.5, 2, 3].map(imageryTileSize), [256, 256, 171, 128, 128]);
});

test("cặp ô ảnh và địa hình: chỉ giữ ô chồng nhau, xong thì trả danh sách về như cũ; thiếu hàm thì thôi", () => {
  assert.ok(overlaps({ x: 3, y: 5, z: 4 }, { x: 13, y: 22, z: 6 }) && overlaps({ x: 13, y: 22, z: 6 }, { x: 3, y: 5, z: 4 }) && overlaps({ x: 1, y: 1, z: 2 }, { x: 1, y: 1, z: 2 }));
  assert.ok(!overlaps({ x: 3, y: 5, z: 4 }, { x: 16, y: 22, z: 6 }));
  const at = (x, y, z) => ({ tileID: { canonical: { x, y, z } } });
  const tm = { _renderableTilesKeys: ["a", "b"], _tiles: { a: at(3, 5, 4), b: at(4, 5, 4) }, _getTerrainCoordsForRegularTile() { return [...this._renderableTilesKeys]; } };
  assert.ok(skipIdlePairs({ tileManager: tm }));
  assert.deepEqual(tm._getTerrainCoordsForRegularTile({ canonical: { x: 13, y: 22, z: 6 } }), ["a"]);
  assert.deepEqual(tm._renderableTilesKeys, ["a", "b"]);
  assert.ok(!skipIdlePairs(null) && !skipIdlePairs({ tileManager: {} }));
});

test("cây xa: càng xa càng ít, gần thì đủ, quá tầm thì không vẽ", () => {
  const g = { n: 1000, share: 0.5 };
  const n = [100, 2000, 4000, 9000, 14000].map((d) => treesToDraw(g, d));
  assert.equal(n[0], 1000);
  assert.ok(n[1] > n[2] && n[2] > n[3] && n[3] > 0);
  assert.equal(n[4], 0);
});

test("mép ngập: ô 160 m được làm mềm trong giới hạn sai số, bản 20 m và nơi ngoài khung giữ nguyên", () => {
  const [w, h] = [1 / (111320 * Math.cos((11 * Math.PI) / 180)), 1 / 110600];
  const box = (m) => [[106, 11], [106 + m * w, 11], [106 + m * w, 11 + m * h], [106, 11 + m * h], [106, 11]];
  const area = (r) => Math.abs(r.slice(1).reduce((a, [x, y], i) => a + (r[i][0] - 106) * (y - 11) - (x - 106) * (r[i][1] - 11), 0) / 2) / (w * h);
  const soft = softRing(box(800));
  assert.deepEqual(soft[0], soft.at(-1));
  assert.ok(soft.every(([x, y]) => x > 106 - 35 * w && x < 106 + 835 * w && y > 11 - 35 * h && y < 11 + 835 * h));
  assert.ok(Math.abs(area(soft) / area(box(800)) - 1) < 0.08);
  assert.ok(area(softRing(box(160))) / area(box(160)) > 0.65);
  const f = (m) => ({ type: "Feature", properties: { resolution_m: m, area_ha: 1 }, geometry: { type: "MultiPolygon", coordinates: [[box(160)]] } });
  const run = (at) => softened({ layers: [{ kind: "flood", data: { features: [f(160), f(20)] } }] }, at).layers[0].data.features.map((x) => x.geometry.coordinates[0][0].length);
  assert.ok(run([105, 10, 107, 12])[0] > 9);
  assert.equal(run([105, 10, 107, 12])[1], 5);
  assert.deepEqual(run([100, 10, 101, 12]), [5, 5]);
});

test("bản ngập mịn: bản cả nước máy chủ trả tạm thì không coi là mịn, kể cả khi không có ngập", () => {
  const h = (m, status = "cached") => ({ layers: [{ kind: "flood", status, data: { features: [] }, coverage: { features: [{ properties: { resolution_m: m } }] } }] });
  assert.ok(isFine(h(200)));
  assert.ok(!isFine(h(1600)) && !isFine(undefined) && !isFine({ layers: [{ kind: "flood", status: "unavailable", data: null, coverage: null }] }));
});

test("nhà cao tầng: đế, các tầng và tum cộng đúng chiều cao dữ liệu, tầng cao hợp lý, có đủ bốn kiểu", () => {
  const seen = new Set();
  for (const height of [15, 18.3, 27, 44, 90, 204.6])
    for (let id = 0; id < 256; id++) {
      const s = towerShape(40, 18, height, id);
      assert.ok(Math.abs(s.base + s.floors * s.storey + s.crown - height) < 1e-6);
      assert.ok(s.storey > 2.6 && s.storey < 7.5, `cao ${height}: tầng ${s.storey}`);
      seen.add(s.style);
    }
  assert.equal(seen.size, 4);
  assert.equal(baysOf(40, 0), 10);
  assert.equal(isTower(20, 4.2, 30), false);
  assert.equal(isTower(20, 12, 14.9), false);
});

test("nhà cao tầng ở xa: chỉ lấy các tòa cao, giữ đúng vị trí và chép lại màu mái", () => {
  const tint = new Uint8Array([1, 1, 1, 9, 2, 2, 2, 200]);
  const t = farTowers(new Float32Array([0, 0, 0, 5, 6, 7]), new Float32Array([10, 10, 8, 0, 30, 20, 60, 1]), tint);
  assert.equal(t.geometry.instanceCount, 1);
  assert.deepEqual([...t.geometry.getAttribute("aPos").array], [5, 6, 7]);
  tint[4] = 77;
  t.paint();
  assert.deepEqual([...t.geometry.getAttribute("aTint").array], [77, 2, 2, 200]);
  assert.equal(farTowers(new Float32Array(3), new Float32Array([10, 10, 8, 0]), tint), null);
});

test("bấm lên tường tòa cao thì chọn tòa đó, không chọn nhà thấp phía sau; nhà ở sau điểm đất thì bỏ qua", () => {
  const pos = [0, 100, 5, 0, 160, 5, 60, 100, 5];
  const size = [30, 20, 80, 0.3, 10, 10, 6, 0, 10, 10, 6, 0];
  const eye = [0, -100, 100];
  const down = [0, 260 / Math.hypot(260, 95), -95 / Math.hypot(260, 95)];
  const hit = houseOnRay(pos, size, 3, eye, down, 280);
  assert.equal(hit.index, 0);
  assert.ok(hit.t > 190 && hit.t < 205);
  assert.equal(houseOnRay(pos, size, 3, eye, down, 150), null);
  assert.equal(houseOnRay(pos, size, 3, eye, [0, 0, 1], 1000), null);
});

test("số đo độ cao nằm ở tâm điểm ảnh, đúng chỗ MapLibre vẽ", () => {
  // Dốc đều 10 m mỗi điểm ảnh theo hướng đông: tâm điểm thứ i cao 10·i.
  const px = new Uint8ClampedArray(256 * 256 * 4);
  for (let r = 0; r < 256; r++)
    for (let c = 0; c < 256; c++) {
      const v = 32768 + c * 10;
      px.set([v >> 8, v & 255, 0, 255], (r * 256 + c) * 4);
    }
  assert.equal(demAt(px, 100.5 / 256, 0.5), 1000);
  assert.equal(demAt(px, 101 / 256, 0.5), 1005);
  assert.equal(demAt(px, 0, 0), 0);
  assert.ok(Math.abs(demAt(px, 1, 1) - 2550) < 0.02);
});

test("lưới đang vẽ: đúng đỉnh, đúng đường chéo, và phép đếm chân vật", () => {
  // Một đỉnh ô vuông (1, 0) của lưới 128 cao 8 m, quanh đó bằng 0.
  const at = (x, y) => (Math.abs(x - 64) < 1 && y < 1 ? 8 : 0);
  assert.equal(meshHeight(at, 1 / 128, 0), 8);
  assert.equal(meshHeight(at, 0.75 / 128, 0.25 / 128), 4);
  assert.equal(meshHeight(at, 0.25 / 128, 0.75 / 128), 0);
  const cover = { zooms: [14, 13], samplerPerTile: new Map([["0/14/3/5", () => 7], ["0/13/2/2", () => 9], ["0/13/3/3", null]]) };
  assert.equal(drawnHeight(cover, 3.5 / 2 ** 14, 5.5 / 2 ** 14), 7);
  assert.equal(drawnHeight(cover, 2.5 / 2 ** 13, 2.5 / 2 ** 13), 9);
  assert.equal(drawnHeight(cover, 3.5 / 2 ** 13, 3.5 / 2 ** 13), null);
  const f = footingOf([[0, 0, 5, 10], [1, 0, 13, 10], [2, 0, 10, 10], [3, 0, 10, 10]], (x) => (x === 3 ? null : 10), (_x, _y, z) => z);
  assert.deepEqual([f.n, f.sunk, f.floating, f.unknown, f.max], [3, 1, 1, 1, 5]);
});

test("tấm độ cao: từ mét ra điểm ảnh, hàng đầu là phía nam, và lùi về số đo khi ngoài tấm", () => {
  const unit = 1e-8;
  const s = { x: 0.5, y: 0.4, half: 1024 * unit };
  const place = sheetPlace(s, { x: 0.5, y: 0.4, unit });
  const at = (x, y) => [place[0] + x * place[2], place[1] + y * place[2]].map((v) => Math.round(v * 1000) / 1000);
  assert.deepEqual(at(0, 0), [1023.5, 1023.5]);
  assert.deepEqual(at(100, 200), [1123.5, 1223.5]);
  const sheet = { size: 2, data: [10, 20, 30, 40] };
  assert.equal(sheetHeight(sheet, [0, 0, 1], 0.5, 0.5), 25);
  assert.equal(sheetHeight(sheet, [0, 0, 1], 3, 0), null);
  assert.equal(sheetHeight({ size: 2, data: [0, 20, 30, 40] }, [0, 0, 1], 0.5, 0.5), null);
});

test("shader đứng trên mặt đang vẽ: gốc của vật đổi hết sang độ cao mới, khai báo giữ nguyên", () => {
  const out = standOn("attribute vec3 aPos; // gốc\nfloat f() { return aPos.z; }\nvoid main() {\n  g = aPos;\n}", "aPos", "vec3");
  assert.match(out, /attribute vec3 aPos; \/\/ gốc\nvec3 aPosOn;/);
  assert.match(out, /float f\(\) \{ return aPosOn\.z; \}/);
  assert.match(out, /aPosOn = vec3\(aPos\.xy, groundAt\(aPos\.xy, aPos\.z\)\);\n {2}g = aPosOn;/);
  assert.throws(() => standOn("void main() {}", "aAt", "vec4"), /không còn aAt/);
});

test("chữ ký mặt đất đổi khi có ô mới hoặc số đo mới, rỗng khi MapLibre đổi cấu trúc", () => {
  const tile = { tileID: { canonical: { z: 13, x: 5, y: 6 } } };
  const t = (rev, keys) => ({ tileManager: { _renderableTilesKeys: keys, _tiles: { a: tile }, _store: { getState: () => ({ terrain: { demRevision: rev } }) } } });
  const sign = (rev, keys) => drawnSign(t(rev, keys)).sign;
  assert.equal(sign(1, ["a", "b"]), sign(1, ["a", "b"]));
  assert.notEqual(sign(1, ["a"]), sign(2, ["a"]));
  assert.notEqual(sign(1, ["a"]), sign(1, ["a", "b"]));
  assert.deepEqual(drawnSign(t(1, ["a", "b"])).tiles, [[13, 5, 6]]);
  assert.deepEqual(drawnSign({ tileManager: {} }), { sign: "", tiles: [] });
});

test("tấm màu: điểm đen và mây không kéo lệch màu, điểm trống nhận màu chung", () => {
  const px = new Uint8ClampedArray(256 * 256 * 4);
  for (let i = 0; i < 65536; i++) px.set(i % 2 ? [60, 90, 50, 255] : [0, 0, 0, 255], i * 4);
  for (let y = 0; y < 4; y++) for (let x = 0; x < 4; x++) px.set([240, 240, 245, 255], (y * 256 + x) * 4);
  const t = toneOf(px);
  assert.deepEqual([...t.slice(4, 8)], [60, 90, 50, 127]);
  assert.deepEqual([...t.slice(0, 4)], [60, 90, 50, 0]);
  const land = landOf(new Uint8ClampedArray(256 * 256 * 4).fill(4));
  assert.deepEqual([...land.slice(0, 4)], [255, 0, 0, 0]);
});

test("độ cao nội suy: mặt phẳng nghiêng giữ nguyên, hai ô cạnh nhau liền mép", () => {
  // Điểm z12 thứ i nằm ở (i + 0,5); điểm z14 thứ j nằm ở (j + 0,5) / 4.
  const plane = (c, r) => 3 * (c + 0.5) - 2 * (r + 0.5) + 100;
  const [x, y] = [4 * 5 + 3, 4 * 7];
  const a = enlarge(plane, 14, x, y);
  const want = (i, j) => (3 * (x * 256 + i + 0.5)) / 4 - (2 * (y * 256 + j + 0.5)) / 4 + 100;
  for (const [i, j] of [[0, 0], [255, 0], [0, 255], [255, 255], [97, 140]]) assert.ok(Math.abs(a[j * 256 + i] - want(i, j)) < 0.01);
  const rough = (c, r) => ((c * 37 + r * 91) % 50) * 4;
  const [l, r] = [enlarge(rough, 14, x, y), enlarge(rough, 14, x + 1, y)];
  // Hai điểm sát mép cách nhau một phần tư ô gốc: không được nhảy quá một phần tư chênh cao lớn nhất.
  for (let j = 0; j < 256; j++) assert.ok(Math.abs(l[j * 256 + 255] - r[j * 256]) <= 200 / 4 + 0.01);
});

test("mặt đất và bóng núi đọc cùng một nguồn độ cao, phủ cả phần ngoài biên giới", () => {
  const old = { type: "raster-dem", url: "pmtiles:///vn3d/terrain.pmtiles" };
  const { sources } = withSharpDem({ version: 8, layers: [], sources: { dem: old, "dem-bong": old, nuoc: { type: "vector" } } });
  assert.deepEqual(sources["dem-bong"].tiles, sources.dem.tiles);
  // Chỉ đọc terrain.pmtiles thì bóng núi cụt thành vạch sáng ở kinh độ 102,1 phía tây Lai Châu, Điện Biên.
  assert.ok(sources["dem-bong"].bounds[0] < 101 && sources["dem-bong"].bounds[3] > 24);
  assert.deepEqual([sources.dem.maxzoom, sources["dem-bong"].maxzoom], [14, 12]);
  assert.deepEqual(sources.nuoc, { type: "vector" });
});

test("đá: đọc đúng ba mẫu, chỉ đặt nơi sườn dốc và ngay dưới vách, tránh nhà và đường", () => {
  const f = readFileSync(new URL("../public/geo3d/vat-lieu/tang-da.bin", import.meta.url));
  const kinds = parseRocks(f.buffer.slice(f.byteOffset, f.byteOffset + f.byteLength));
  assert.equal(kinds.length, 3);
  for (const k of kinds) {
    assert.ok(Math.max(...k.position.array.map(Math.abs)) <= 1);
    assert.ok(Math.max(...k.index.array) < k.position.count);
  }
  const free = () => true;
  assert.equal(rockSpots(1, 1, 0, 0, 150, (x) => x * 0.2, free).length, 0);
  // Vách ở x < 60 dốc 63 độ, từ đó ra là đất bằng: tảng lăn không đi quá chân vách 40 m.
  const at = rockSpots(1, 1, 0, 0, 150, (x) => Math.max(60 - x, 0) * 2, free);
  assert.ok(at.length > 0);
  for (let i = 0; i < at.length; i += 4) assert.ok(at[i] < 100);
  assert.equal(rockSpots(1, 1, 0, 0, 150, (x) => x * 2, () => false).length, 0);
});

test("dải độ sâu: chỉ hỏi card một lần, sau đó theo kịp mọi lần đặt lại", () => {
  let [asked, real] = [0, [0, 0.99]];
  const gl = { DEPTH_RANGE: 1, getParameter: () => (asked++, Float32Array.from(real)), depthRange: (a, b) => void (real = [a, b]) };
  assert.ok(Math.abs(depthRangeOf(gl)[1] - 0.99) < 1e-6);
  gl.depthRange(0, 1);
  gl.depthRange(0, 0.98);
  assert.deepEqual([[...depthRangeOf(gl)], real, asked], [[0, 0.98], [0, 0.98], 1]);
});

test("ô thiếu số liệu mặt đất: phần lớn là biển thì tính là nước, núi thì để trống", () => {
  const tile = (part, a, b) => Uint8Array.from({ length: 64 * 64 * 4 }, (_, i) => [...(i < 64 * 64 * 4 * part ? a : b), 255][i % 4]);
  const [sea, forest] = [[25, 90, 80], [62, 86, 56]];
  assert.deepEqual([...seaOf(tile(0.9, sea, forest)).subarray(0, 4)], [0, 0, 0, 255]);
  assert.equal(seaOf(tile(0.2, sea, forest)), null);
});

test("tấm màu: không tải được ảnh vệ tinh thì sườn núi vẫn hiện bằng màu rừng, tải lại không làm nó tắt", async (t) => {
  let now = 1000;
  t.mock.method(performance, "now", () => now);
  const asked = t.mock.method(globalThis, "fetch", () => Promise.reject(new Error("mất mạng")));
  const tone = createToneMap(() => "http://anh.test/o", { getZxy: async () => undefined }, async () => new Uint8ClampedArray(256 * 256 * 4), () => {});
  const c = { x: 13011.5 / 2 ** 14, y: 7250.5 / 2 ** 14 };
  const shown = () => tone.uniforms.uToneOn.value.image.data[((7250 % 16) * 16 + (13011 % 16)) * 4];
  const run = async (n) => { for (let i = 0; i < n; i++) { now += 100; tone.update({ copyTextureToTexture() {} }, c); await new Promise((r) => setImmediate(r)); } };
  await run(150);
  assert.equal(shown(), 255);
  const before = asked.mock.callCount();
  now += 16000;
  for (let i = 0; i < 10; i++) { await run(1); assert.equal(shown(), 255); }
  assert.ok(asked.mock.callCount() > before, "có xin lại ảnh");
  tone.dispose();
});

test("nguồn dữ liệu: rớt một lần thì đọc lại, đã hủy thì thôi, hỏng hẳn thì báo lỗi", async () => {
  const source = (bad) => { const s = { n: 0, getKey: () => "tep", getBytes: async () => { if (s.n++ < bad) throw new Error("rớt"); return { data: new ArrayBuffer(4) }; } }; return s; };
  const once = source(1);
  assert.equal((await steady(once, 0).getBytes(0, 4)).data.byteLength, 4);
  assert.equal(once.n, 2);
  assert.equal(steady(once, 0).getKey(), "tep");
  const dead = source(99);
  await assert.rejects(steady(dead, 0).getBytes(0, 4), /rớt/);
  assert.equal(dead.n, 3);
  const dropped = source(99);
  await assert.rejects(steady(dropped, 0).getBytes(0, 4, AbortSignal.abort()));
  assert.equal(dropped.n, 1);
});

test("ao 10 m: mép mềm đi nhưng bờ không dời và lòng ao vẫn đặc", () => {
  const n = 16;
  const a = new Uint8Array(n * n);
  for (let y = 0; y < n; y++) for (let x = 8; x < n; x++) a[y * n + x] = 255;
  const b = softEdge(a, n);
  const row = [...b.slice(8 * n, 9 * n)];
  assert.equal(row[0], 0);
  assert.equal(row[15], 255);
  assert.ok(row[7] < 128 && row[8] > 128, `bờ dời chỗ: ${row}`);
  assert.ok(row.every((v, i) => i === 0 || v >= row[i - 1]), "mép phải chuyển dần");
});
