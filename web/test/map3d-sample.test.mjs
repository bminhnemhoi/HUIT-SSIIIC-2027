// Lấy mẫu dữ liệu nền quanh điểm nhấn thành đặc trưng để nhận diện kiểu và danh sách nhà thật. Hàm thuần, chạy trong Node.
import assert from "node:assert/strict";
import { describe, test } from "node:test";
import { RADIUS_M } from "@/components/map3d/generate";
import { localProjector, sampleArea } from "@/components/map3d/sample";

const CENTER = [108.03, 12.68];
const toLngLat = (x, z) => {
  const mPerDegLat = 111_320;
  const mPerDegLng = 111_320 * Math.cos((CENTER[1] * Math.PI) / 180);
  return [CENTER[0] + x / mPerDegLng, CENTER[1] - z / mPerDegLat];
};
const rect = (x0, z0, x1, z1, props = {}) => ({
  geometry: {
    type: "Polygon",
    coordinates: [[toLngLat(x0, z0), toLngLat(x1, z0), toLngLat(x1, z1), toLngLat(x0, z1), toLngLat(x0, z0)]],
  },
  properties: props,
});
const square = (cx, cz, w, props = {}) => rect(cx - w / 2, cz - w / 2, cx + w / 2, cz + w / 2, props);

describe("localProjector", () => {
  test("đông là x dương, nam là z dương, đơn vị mét", () => {
    const p = localProjector(CENTER);
    const [x, z] = p(toLngLat(30, -40));
    assert.ok(Math.abs(x - 30) < 0.05 && Math.abs(z + 40) < 0.05, `${x}, ${z}`);
  });
});

describe("sampleArea", () => {
  test("đếm nhà trong bán kính và tính tỷ lệ phủ theo diện tích chân nhà", () => {
    const buildings = [square(0, 0, 20, { height: 30 }), square(50, 50, 10, { height: 6 }), square(500, 0, 30)];
    const { features, real } = sampleArea({ center: CENTER, buildings, landuse: [] });
    assert.equal(features.count, 2);
    const expected = (400 + 100) / (Math.PI * RADIUS_M ** 2);
    assert.ok(Math.abs(features.coverage - expected) / expected < 0.01, `${features.coverage} ≠ ${expected}`);
    assert.equal(features.tallShare, 0.5);
    assert.equal(features.heightKnown, 1);
    assert.equal(real.length, 2);
    const big = real.find((b) => b.h === 30);
    assert.ok(Math.abs(big.x) < 0.1 && Math.abs(big.w - 20) < 0.1 && Math.abs(big.d - 20) < 0.1);
  });
  test("nhà thiếu chiều cao vẫn là nhà thật, chỉ chiều cao để trống", () => {
    const { features, real } = sampleArea({ center: CENTER, buildings: [square(10, 10, 12)], landuse: [] });
    assert.equal(features.heightKnown, 0);
    assert.equal(real[0].h, undefined);
  });
  test("nhà trùng lặp ở mép ô dữ liệu chỉ đếm một lần", () => {
    const b = square(20, -30, 14, { height: 9 });
    const { features } = sampleArea({ center: CENTER, buildings: [b, structuredClone(b)], landuse: [] });
    assert.equal(features.count, 1);
  });
  test("một nhà bị cắt làm hai mảnh ở mép ô dữ liệu (cùng id) chỉ tính một nhà, diện tích không cộng chồng", () => {
    // Nhà 20 × 20 m nằm vắt qua mép ô: hai mảnh 20 × 12 m chồng nhau 4 m do vùng đệm của ô.
    const left = { ...rect(-10, -10, 2, 10, { height: 9 }), id: 77 };
    const right = { ...rect(-2, -10, 10, 10, { height: 9 }), id: 77 };
    const { features, real } = sampleArea({ center: CENTER, buildings: [left, right], landuse: [] });
    assert.equal(features.count, 1);
    assert.equal(real.length, 1);
    const area = features.coverage * Math.PI * RADIUS_M ** 2;
    assert.ok(Math.abs(area - 400) < 5, `diện tích ${area}`);
    assert.ok(Math.abs(real[0].w - 20) < 0.1 && Math.abs(real[0].d - 20) < 0.1);
  });
  test("vùng đất ở xa ngoài đĩa không làm chậm việc lấy mẫu", () => {
    // 100 đa giác, mỗi cái 2 000 đỉnh, nằm cách xa 5 km: không lọc theo hộp bao thì tốn hàng trăm triệu phép thử cạnh.
    const blob = (cx, cz) => ({
      geometry: { type: "Polygon", coordinates: [Array.from({ length: 2001 }, (_, k) => toLngLat(cx + 50 * Math.cos((k / 2000) * 2 * Math.PI), cz + 50 * Math.sin((k / 2000) * 2 * Math.PI)))] },
      properties: { kind: "farmland" },
    });
    const far = Array.from({ length: 100 }, (_, i) => blob(5000 + i * 120, 5000));
    const t0 = performance.now();
    const { features } = sampleArea({ center: CENTER, buildings: [], landuse: far });
    assert.equal(features.farmShare, 0);
    assert.ok(performance.now() - t0 < 150, `${performance.now() - t0} ms`);
  });
  test("tỷ lệ ruộng và rừng theo diện tích phủ trong vùng tròn", () => {
    // Hai nửa đĩa: tây là ruộng, đông là rừng.
    const farm = rect(-210, -210, 0, 210, { kind: "farmland" });
    const forest = rect(0, -210, 210, 210, { kind: "forest" });
    const { features } = sampleArea({ center: CENTER, buildings: [], landuse: [farm, forest] });
    assert.ok(Math.abs(features.farmShare - 0.5) < 0.06, `ruộng ${features.farmShare}`);
    assert.ok(Math.abs(features.forestShare - 0.5) < 0.06, `rừng ${features.forestShare}`);
  });
  test("nhà xoay theo hướng phố giữ đúng kích thước và góc xoay", () => {
    const a = (Math.PI / 180) * 30;
    const corner = (u, v) => toLngLat(u * Math.cos(a) - v * Math.sin(a), u * Math.sin(a) + v * Math.cos(a));
    const tilted = { geometry: { type: "Polygon", coordinates: [[corner(-10, -4), corner(10, -4), corner(10, 4), corner(-10, 4), corner(-10, -4)]] }, properties: { height: 9 } };
    const [b] = sampleArea({ center: CENTER, buildings: [tilted], landuse: [] }).real;
    const [long, short] = [Math.max(b.w, b.d), Math.min(b.w, b.d)];
    assert.ok(Math.abs(long - 20) < 0.2 && Math.abs(short - 8) < 0.2, `${b.w} × ${b.d}`);
    // Xoay khối hộp đơn vị theo rotY phải đưa cạnh dài trùng hướng 30° (x đông, z nam).
    const along = b.w >= b.d ? 0 : Math.PI / 2;
    const dir = [Math.cos(-b.rotY + along), Math.sin(-b.rotY + along)];
    assert.ok(Math.abs(Math.abs(dir[0] * Math.cos(a) + dir[1] * Math.sin(a)) - 1) < 1e-3, `rotY ${b.rotY}`);
  });
  test("chưa có DEM thì độ dốc và chênh cao bằng 0, không đoán", () => {
    const { features } = sampleArea({ center: CENTER, buildings: [], landuse: [] });
    assert.equal(features.slopeDeg, 0);
    assert.equal(features.reliefM, 0);
    assert.equal(features.count, 0);
    assert.equal(features.coverage, 0);
  });
});
