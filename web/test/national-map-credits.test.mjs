// Ghi công của trang Toàn quốc (F28 T055): hình tỉnh đúng là bộ COD-AB đang được ghi công, ảnh nào cũng đủ dữ kiện để ghi.
// Chạy: pnpm test.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";
import { project } from "@/components/vnmap/projection";

const read = (path) => JSON.parse(readFileSync(new URL(path, import.meta.url), "utf8"));

/** Đỉnh của một đường `d` chỉ có M, L, l, z (đủ cho vn-map-data.json). */
function vertices(d) {
  const out = [];
  let [x, y, sx, sy] = [0, 0, 0, 0];
  for (const [, cmd, args] of d.matchAll(/([MLlZz])([^MLlZz]*)/g)) {
    const n = (args.match(/-?\d*\.?\d+/g) ?? []).map(Number);
    if (cmd === "z" || cmd === "Z") [x, y] = [sx, sy];
    for (let i = 0; i < n.length; i += 2) {
      [x, y] = cmd === "l" ? [x + n[i], y + n[i + 1]] : [n[i], n[i + 1]];
      if (cmd === "M" && i === 0) [sx, sy] = [x, y];
      out.push([x, y]);
    }
  }
  return out;
}

function toSegment([px, py], [ax, ay], [bx, by]) {
  const [dx, dy] = [bx - ax, by - ay];
  const len = dx * dx + dy * dy;
  const t = len ? Math.max(0, Math.min(1, ((px - ax) * dx + (py - ay) * dy) / len)) : 0;
  return Math.hypot(px - ax - t * dx, py - ay - t * dy);
}

test("hình 34 tỉnh là bộ ranh giới COD-AB của OCHA đã bớt đỉnh: mọi đỉnh cách ranh giới gốc không quá 0,1 đơn vị (160 m)", () => {
  const drawn = read("../src/components/vnmap/vn-map-data.json").provinces;
  const source = read("../public/geo/vn-provinces.geojson").features.filter((f) => !f.properties.isArchipelago);
  assert.equal(drawn.length, 34);
  for (const p of drawn) {
    const g = source.find((f) => f.properties.code === p.code).geometry;
    const rings = (g.type === "Polygon" ? g.coordinates : g.coordinates.flat()).map((r) => r.map(([lon, lat]) => project(lon, lat)));
    const points = vertices(p.d);
    assert.ok(points.length > 20, p.code);
    for (const v of points) {
      let best = Infinity;
      for (const r of rings) for (let i = 1; i < r.length && best > 0.1; i += 1) best = Math.min(best, toSegment(v, r[i - 1], r[i]));
      assert.ok(best <= 0.1, `tỉnh ${p.code}: đỉnh ${v} cách ranh giới gốc ${best}`);
    }
  }
});

test("mọi ảnh luân phiên đều có cảnh, tác giả, giấy phép, trang gốc và phần đã sửa", () => {
  const shots = Object.entries(read("../src/components/vnmap/photos.json")).flatMap(([code, p]) => [p, ...(p.more ?? [])].map((s) => [code, s]));
  assert.ok(shots.length > 34, "phải tính cả ảnh của tỉnh cũ đã gộp");
  for (const [code, s] of shots) {
    for (const key of ["scene", "author", "license", "page", "edit"]) assert.ok(s[key], `tỉnh ${code}: ảnh ${s.file} thiếu ${key}`);
    assert.match(s.edit, /cắt.*thu về/);
  }
});
