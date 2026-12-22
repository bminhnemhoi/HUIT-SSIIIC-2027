import assert from "node:assert/strict";
import { test } from "node:test";
import { provincesOf, search } from "../src/components/nation3d/communes.ts";
import { blend, clipTo, shapeAt, shapesOf } from "../src/components/nation3d/scope.ts";
import { demAt, parseHouseTile, tilesAround } from "../src/components/nation3d/tiles.ts";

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
  assert.equal(demAt(px, 10 / 256, 3 / 256), 20);
  assert.equal(demAt(px, 10.5 / 256, 3 / 256), 21);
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
