// Sửa theo rà mã: so sánh sập trong shader, màu ngập khi cháy, độ mờ nước nông trên nền phẳng, động đất khi tắt chuyển động.
import assert from "node:assert/strict";
import { describe, test } from "node:test";
import { buildScene } from "@/components/map3d/build-scene";
import { createHazardFx } from "@/components/map3d/hazard-fx";
import { COLLAPSE_FRACTION, isCollapsed, quakeRand } from "@/components/map3d/quake";

const house = (x, z) => ({ type: "nha_thap", x, z, w: 8, d: 8, h: 6, rotY: 0, simulated: true });
const tree = (x, z) => ({ type: "cay", x, z, w: 4, d: 4, h: 9, rotY: 0, simulated: true });
const scene = { kind: "dancu_thua", objects: [house(-60, 30), house(120, -40), house(30, 90), tree(10, 10), tree(-40, -40)], seed: 1, realShare: 0 };
const colors = (built, name) => Array.from(built.group.getObjectByName(name).instanceColor.array);
const shaderOf = (built) => {
  const m = built.group.getObjectByName("nha_than").material;
  const shader = { uniforms: {}, vertexShader: "#include <common>\n#include <project_vertex>", fragmentShader: "#include <common>\n#include <color_fragment>" };
  m.onBeforeCompile(shader, {});
  return shader;
};

describe("sập trong shader khớp quy tắc JS", () => {
  test("shader dùng aQuake < uCollapse (nhà có số ngẫu nhiên 0 không sập khi uCollapse = 0)", () => {
    const built = buildScene(scene);
    const { vertexShader } = shaderOf(built);
    assert.match(vertexShader, /float qC = 1\.0 - step\( uCollapse, aQuake \);/);
    built.dispose();
  });
  test("quy tắc JS: số ngẫu nhiên đúng bằng 0 không sập ở mức nhẹ, chỉ sập khi nhỏ hơn tỉ lệ", () => {
    assert.equal(COLLAPSE_FRACTION[1], 0);
    // Chỉ số có quakeRand = 0 (nếu có) cũng không sập ở mức 1.
    for (let i = 0; i < 20000; i++) if (quakeRand(i) === 0) assert.equal(isCollapsed(i, 1), false);
    for (let i = 0; i < 2000; i++) assert.equal(isCollapsed(i, 2), quakeRand(i) < COLLAPSE_FRACTION[2]);
  });
});

describe("cháy rừng giữ màu ngập", () => {
  test("đang ngập 3 m rồi bật cháy rừng: nhà chưa bị lửa tới vẫn mang màu ngập, không về màu khô", () => {
    const built = buildScene(scene, { groundY: 0 });
    const dry = colors(built, "nha_than");
    built.setHazard({ water: 3, storm: 0 });
    const flooded = colors(built, "nha_than");
    assert.notDeepEqual(flooded, dry);
    built.setEvent({ kind: "chay_rung", level: 1 });
    // Ở thời điểm 0 chưa cây nào cháy: màu nhà phải đúng màu ngập.
    assert.deepEqual(colors(built, "nha_than"), flooded);
    built.setEvent({ kind: "chay_rung", level: 3 });
    assert.deepEqual(colors(built, "nha_than"), flooded);
    built.dispose();
  });
});

describe("nước nông trên nền phẳng", () => {
  const rampFor = (groundY) => createHazardFx({ groundY, quality: 0, seed: 1 });
  const ramp = (fx) => {
    const water = fx.group.getObjectByName("nuoc") ?? fx.group.children.find((c) => c.material?.uniforms?.uWetRamp);
    return water.material.uniforms.uWetRamp.value;
  };
  test("nền phẳng: dải mờ rất hẹp để 0,1 m vẫn thấy rõ; nền dốc: dải 0,3 m", () => {
    const flat = rampFor(0);
    const sloped = rampFor((x) => 0.1 * x);
    assert.ok(ramp(flat) <= 0.03, `${ramp(flat)}`);
    assert.equal(ramp(sloped), 0.3);
    flat.dispose();
    sloped.dispose();
  });
});

describe("động đất khi tắt chuyển động", () => {
  test("không rung (uShake = 0) nhưng vẫn giữ nhà sập; bật lại chuyển động thì rung trở lại", () => {
    const built = buildScene(scene);
    const shader = shaderOf(built);
    built.setMotion(false);
    built.setEvent({ kind: "dong_dat", level: 3 });
    assert.equal(shader.uniforms.uShake.value, 0);
    assert.equal(shader.uniforms.uCollapse.value, COLLAPSE_FRACTION[3]);
    assert.equal(built.animating(), false);
    built.setMotion(true);
    assert.ok(shader.uniforms.uShake.value > 0);
    assert.equal(built.animating(), true);
    built.dispose();
  });
});
