import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";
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
