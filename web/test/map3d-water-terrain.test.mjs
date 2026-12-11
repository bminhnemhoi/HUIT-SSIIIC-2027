// Mặt nước trên nền dốc: mỗi đỉnh mang độ cao nền để shader làm nước mờ dần ra khỏi chỗ đất cao hơn mực nước.
import assert from "node:assert/strict";
import { describe, test } from "node:test";
import { createHazardFx } from "@/components/map3d/hazard-fx";
import { RADIUS_M } from "@/components/map3d/generate";

const slope = (x) => 0.02 * x; // dốc 2 %: 4 m trên 200 m
const slopeFn = (x) => slope(x) + 1;

describe("mặt nước có độ cao nền theo từng đỉnh", () => {
  test("nền phẳng: mọi đỉnh có độ cao nền 0, nước phủ đều như trước", () => {
    const fx = createHazardFx({ groundY: 0 });
    const a = fx.water.geometry.getAttribute("aGround");
    assert.ok(a, "phải có thuộc tính aGround");
    assert.equal(a.count, fx.water.geometry.getAttribute("position").count);
    for (let i = 0; i < a.count; i++) assert.equal(a.getX(i), 0);
  });

  test("nền dốc: độ cao nền mỗi đỉnh = độ cao nền tại đỉnh trừ độ cao tại tâm (cùng gốc với mực nước)", () => {
    const fx = createHazardFx({ groundY: slopeFn });
    const pos = fx.water.geometry.getAttribute("position");
    const a = fx.water.geometry.getAttribute("aGround");
    assert.equal(a.count, pos.count);
    let max = -Infinity;
    let min = Infinity;
    for (let i = 0; i < pos.count; i++) {
      const expected = slopeFn(pos.getX(i), pos.getZ(i)) - slopeFn(0, 0);
      assert.ok(Math.abs(a.getX(i) - expected) < 1e-4, `đỉnh ${i}`);
      max = Math.max(max, a.getX(i));
      min = Math.min(min, a.getX(i));
    }
    assert.ok(max > 3 && min < -3, "nền phải có chênh cao thật");
  });

  test("lưới đủ mịn để bờ nước không răng cưa (ít nhất 48 ô mỗi chiều) và phủ trọn đĩa nền", () => {
    const fx = createHazardFx({ groundY: slopeFn });
    const pos = fx.water.geometry.getAttribute("position");
    assert.ok(pos.count >= 49 * 49);
    let reach = 0;
    for (let i = 0; i < pos.count; i++) reach = Math.max(reach, Math.abs(pos.getX(i)), Math.abs(pos.getZ(i)));
    assert.ok(reach >= RADIUS_M * 1.12 - 1e-6);
  });

  test("set() đưa mực nước vào uniform uWater (độ sâu = uWater - aGround) và giữ mặt nước phẳng ở mực đó", () => {
    const fx = createHazardFx({ groundY: slopeFn });
    fx.set({ water: 1.5, storm: 0 });
    assert.equal(fx.water.material.uniforms.uWater.value, 1.5);
    assert.equal(fx.water.visible, true);
    assert.ok(Math.abs(fx.water.position.y - (slopeFn(0, 0) + 1.5 + 0.22)) < 1e-9);
    fx.set({ water: 0, storm: 0 });
    assert.equal(fx.water.visible, false);
  });

  test("shader đọc aGround, tính độ sâu theo đỉnh và bỏ điểm ảnh ở chỗ không có nước", () => {
    const fx = createHazardFx({ groundY: slopeFn });
    const { vertexShader, fragmentShader } = fx.water.material;
    assert.match(vertexShader, /attribute float aGround;/);
    assert.match(vertexShader, /vDepth\s*=\s*uWater\s*-\s*aGround/);
    assert.match(fragmentShader, /varying float vDepth;/);
    assert.match(fragmentShader, /smoothstep\(\s*0\.0,[^)]*vDepth\s*\)/);
    assert.match(fragmentShader, /discard;/);
  });

  test("dispose giải phóng lưới mới như trước và gọi lại không lỗi", () => {
    const fx = createHazardFx({ groundY: slopeFn });
    fx.dispose();
    fx.dispose();
  });
});
