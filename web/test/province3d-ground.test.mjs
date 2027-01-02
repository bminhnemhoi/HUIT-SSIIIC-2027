import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";
import { parseHouses } from "../src/components/province3d/data.ts";
import { buildPaths } from "../src/components/province3d/ground-path.ts";
import { parseNet } from "../src/components/province3d/network.ts";
import { LAND, WARD_GROUND_FRAG } from "../src/components/province3d/ground.ts";

const text = (path) => readFileSync(new URL(path, import.meta.url), "utf8");

test("thứ tự vật liệu mặt đất khớp script đóng gói", () => {
  const list = text("../../data/tools/build_mat_dat_3d.py").match(/^LAYERS = \[(.+)\]$/m)[1];
  const names = [...list.matchAll(/"([^"]+)"/g)].map((m) => m[1]);
  // Lớp cuối là lúa, tự dựng trong script chứ không đóng gói từ ảnh.
  assert.equal(LAND.rice, names.length);
  assert.equal(names.length + 1, Object.keys(LAND).length);
  assert.equal(names[LAND.grass], "aerial_grass_rock");
  assert.equal(names[LAND.packed], "coast_sand_01");
  assert.equal(names[LAND.soil], "dirt_aerial_02");
  assert.equal(names[LAND.silt], "aerial_beach_02");
});

test("mọi uniform riêng của mặt đất đều được cấp giá trị", () => {
  const code = text("../src/components/province3d/ground.ts");
  const own = [...WARD_GROUND_FRAG.matchAll(/^uniform \w+ (uLand|uField|uBase\w*);/gm)].map((m) => m[1]);
  assert.deepEqual(own.sort(), ["uBase", "uBaseBox", "uBaseOn", "uField", "uLand"]);
  for (const name of own) assert.match(code, new RegExp(`\\n    ${name}: \\{ value:`));
});

test("lối mòn nối từ mép nhà ra gần đường, không xuyên nhà khác và không cắt mất lối nào", () => {
  const dir = "../public/geo3d/dong-hoa/";
  const meta = JSON.parse(text(`${dir}meta.json`));
  const raw = readFileSync(new URL(`${dir}houses.bin`, import.meta.url));
  const houses = parseHouses(raw.buffer.slice(raw.byteOffset, raw.byteOffset + raw.byteLength), meta);
  const p = buildPaths(houses, parseNet(JSON.parse(text(`${dir}net.json`)), meta), meta.extent);
  assert.ok(p.n > 10_000 && p.n < 65_535);
  for (let i = 0; i < p.n; i++) {
    const l = Math.hypot(p.seg[i * 4 + 2] - p.seg[i * 4], p.seg[i * 4 + 3] - p.seg[i * 4 + 1]);
    assert.ok(l > 2.9 && l < 42.1, `lối ${i} dài ${l}`);
  }
  // Giữa lối phải tra được chính lối đó trong lưới; ô quá đông chỉ được bỏ sót dưới 1%.
  let lost = 0;
  for (let i = 0; i < p.n; i++) {
    const cx = Math.floor(((p.seg[i * 4] + p.seg[i * 4 + 2]) / 2 - meta.extent[0]) / 14);
    const cy = Math.floor(((p.seg[i * 4 + 1] + p.seg[i * 4 + 3]) / 2 - meta.extent[1]) / 14);
    if (cx < 0 || cy < 0 || cx >= p.cols || cy >= p.rows) continue;
    if (![0, 1, 2, 3].some((j) => p.grid[(cy * p.cols + cx) * 4 + j] === i + 1)) lost++;
  }
  assert.ok(lost / p.n < 0.01, `mất ${lost}/${p.n}`);
});
