// Rải điểm Poisson-disk (Bridson 2007, "Fast Poisson Disk Sampling in Arbitrary Dimensions") cho cây trong sa bàn 3D.
// Ba tính chất phải giữ: không hai điểm nào gần hơn khoảng cách tối thiểu, mọi điểm trong vùng tròn, và vùng được phủ
// kín (mọi chỗ trong đĩa cách một điểm nào đó không quá 2 lần khoảng cách tối thiểu). Chạy: pnpm test.
import assert from "node:assert/strict";
import { describe, test } from "node:test";
import { poissonDisk } from "@/components/map3d/poisson";
import { mulberry32 } from "@/components/map3d/random";

const R = 200;

describe("poissonDisk", () => {
  test("không hai điểm nào gần hơn khoảng cách tối thiểu", () => {
    const pts = poissonDisk({ radius: R, minDist: 9, rand: mulberry32(3) });
    for (let i = 0; i < pts.length; i++)
      for (let j = i + 1; j < pts.length; j++) {
        const d = Math.hypot(pts[i].x - pts[j].x, pts[i].z - pts[j].z);
        assert.ok(d >= 9 - 1e-9, `điểm ${i} và ${j} cách ${d}`);
      }
  });
  test("mọi điểm nằm trong đĩa bán kính đã cho", () => {
    const pts = poissonDisk({ radius: R, minDist: 7, rand: mulberry32(5) });
    assert.ok(pts.every((p) => Math.hypot(p.x, p.z) <= R + 1e-9));
  });
  test("phủ kín: mọi chỗ trong đĩa có điểm cách không quá 2 lần khoảng cách tối thiểu", () => {
    const r = 10;
    const pts = poissonDisk({ radius: R, minDist: r, rand: mulberry32(8) });
    for (let x = -R + 5; x < R; x += 17)
      for (let z = -R + 5; z < R; z += 17) {
        if (Math.hypot(x, z) > R - r) continue;
        const near = Math.min(...pts.map((p) => Math.hypot(p.x - x, p.z - z)));
        assert.ok(near <= 2 * r, `lỗ trống tại (${x}, ${z}): gần nhất ${near}`);
      }
  });
  test("cùng dòng ngẫu nhiên ra cùng tập điểm, khác dòng ra tập khác", () => {
    const a = poissonDisk({ radius: R, minDist: 9, rand: mulberry32(11) });
    assert.deepEqual(a, poissonDisk({ radius: R, minDist: 9, rand: mulberry32(11) }));
    assert.notDeepEqual(a, poissonDisk({ radius: R, minDist: 9, rand: mulberry32(12) }));
  });
  test("mật độ gần với đóng gói Poisson-disk (khoảng 0,5–0,7 điểm trên r² diện tích)", () => {
    const r = 8;
    const pts = poissonDisk({ radius: R, minDist: r, rand: mulberry32(2) });
    const perR2 = pts.length / ((Math.PI * R * R) / (r * r));
    assert.ok(perR2 > 0.5 && perR2 < 0.75, `mật độ ${perR2.toFixed(3)}`);
  });
  test("trần số điểm được tôn trọng", () => {
    assert.ok(poissonDisk({ radius: R, minDist: 3, rand: mulberry32(1), max: 500 }).length <= 500);
  });
});
