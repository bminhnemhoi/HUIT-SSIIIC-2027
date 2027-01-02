// Động đất (nhà rung, một phần sập, đất nứt) và hạn hán (cây úa, đất nứt ô).
import assert from "node:assert/strict";
import { describe, test } from "node:test";
import { MAP_COLORS } from "@/components/map/geo";
import { buildScene } from "@/components/map3d/build-scene";
import { DROUGHT_3D, droughtMix } from "@/components/map3d/drought";
import { COLLAPSE_FRACTION, isCollapsed, quakeRand, quakeStats, SHAKE_AMPLITUDE, shakeOffset } from "@/components/map3d/quake";
import { deltaE } from "@/components/map3d/palette";

const house = (x, z, h = 6) => ({ type: "nha_thap", x, z, w: 8, d: 8, h, rotY: 0, simulated: true });
const tree = (x, z) => ({ type: "cay", x, z, w: 4, d: 4, h: 9, rotY: 0, simulated: true });
const grid = (n) => Array.from({ length: n }, (_, i) => house(((i % 10) - 5) * 18, (Math.floor(i / 10) - 5) * 18));

describe("quake: phân bố và thống kê", () => {
  test("quakeRand nằm trong [0, 1), ổn định, phân bố gần đều", () => {
    const v = Array.from({ length: 2000 }, (_, i) => quakeRand(i));
    assert.ok(v.every((x) => x >= 0 && x < 1));
    assert.equal(quakeRand(7), quakeRand(7));
    const mean = v.reduce((a, b) => a + b, 0) / v.length;
    assert.ok(Math.abs(mean - 0.5) < 0.03, `${mean}`);
  });
  test("mức nhẹ chỉ rung, không sập; tỉ lệ sập tăng theo mức và khớp ngưỡng", () => {
    assert.equal(COLLAPSE_FRACTION[1], 0);
    assert.ok(COLLAPSE_FRACTION[2] > 0 && COLLAPSE_FRACTION[3] > COLLAPSE_FRACTION[2]);
    assert.ok(SHAKE_AMPLITUDE[3] > SHAKE_AMPLITUDE[2] && SHAKE_AMPLITUDE[2] > SHAKE_AMPLITUDE[1]);
    const n = 3000;
    for (const lv of [1, 2, 3]) {
      const c = Array.from({ length: n }, (_, i) => isCollapsed(i, lv)).filter(Boolean).length;
      assert.ok(Math.abs(c / n - COLLAPSE_FRACTION[lv]) < 0.03, `mức ${lv}: ${c / n}`);
    }
  });
  test("quakeStats đếm nhà (không đếm cây) theo chỉ số trong danh sách đối tượng", () => {
    const objs = [house(0, 0), tree(5, 5), house(20, 0), house(40, 0), tree(1, 1)];
    const s = quakeStats(objs, 3);
    assert.equal(s.houses, 3);
    const expected = [0, 2, 3].filter((i) => isCollapsed(i, 3)).length;
    assert.equal(s.collapsed, expected);
    assert.equal(quakeStats(objs, 1).collapsed, 0);
  });
});

describe("shakeOffset", () => {
  test("gốc nhà đứng yên, càng cao càng lắc, biên độ tăng theo mức, chặn ở độ cao 30 m", () => {
    assert.deepEqual(shakeOffset(0, 1.2, 0.37, 1), [0, 0]);
    const at = (h, amp) => Math.hypot(...shakeOffset(h, 0.4, 0.2, amp));
    assert.ok(at(20, 1) > at(5, 1));
    assert.ok(at(20, 1) > at(20, 0.4));
    assert.equal(at(30, 1), at(90, 1));
  });
  test("dao động quanh 0: trung bình theo thời gian gần 0", () => {
    let sx = 0;
    const N = 600;
    for (let i = 0; i < N; i++) sx += shakeOffset(20, 0.9, i * 0.05, 1)[0];
    assert.ok(Math.abs(sx / N) < 0.15, `${sx / N}`);
  });
});

describe("buildScene: động đất", () => {
  const scene = { kind: "dancu_thua", objects: [...grid(60), tree(3, 3)], seed: 1, realShare: 0 };
  test("nhà và mái dùng cùng shader rung, có thuộc tính aQuake; cây thì không", () => {
    const built = buildScene(scene);
    for (const name of ["nha_than", "nha_mai"]) {
      const m = built.group.getObjectByName(name);
      assert.ok(m.geometry.getAttribute("aQuake"), name);
      assert.ok(m.geometry.getAttribute("aBase"), name);
    }
    assert.equal(built.group.getObjectByName("than_cay").geometry.getAttribute("aQuake"), undefined);
    built.dispose();
  });
  test("tường và mái của cùng một nhà mang cùng giá trị aQuake (sập cùng nhau)", () => {
    const built = buildScene(scene);
    const w = built.group.getObjectByName("nha_than").geometry.getAttribute("aQuake").array;
    const r = built.group.getObjectByName("nha_mai").geometry.getAttribute("aQuake").array;
    assert.deepEqual(Array.from(w), Array.from(r));
    built.dispose();
  });
  test("shader chứa công thức rung, độ cao chặn 30 m, và khóa chương trình riêng", () => {
    const built = buildScene(scene);
    const m = built.group.getObjectByName("nha_than").material;
    const shader = { uniforms: {}, vertexShader: "#include <common>\n#include <project_vertex>", fragmentShader: "#include <common>\n#include <color_fragment>" };
    m.onBeforeCompile(shader, {});
    assert.match(shader.vertexShader, /uShake/);
    assert.match(shader.vertexShader, /uCollapse/);
    assert.match(shader.vertexShader, /min\( *qH, *30\.0 *\)/);
    assert.ok(shader.uniforms.uShake && shader.uniforms.uCollapse && shader.uniforms.uTime);
    assert.match(m.customProgramCacheKey(), /shake/);
    built.dispose();
  });
  test("setEvent dong_dat đặt uniform theo mức, bật vòng vẽ lại; bỏ sự kiện thì về 0 và dừng", () => {
    const built = buildScene(scene);
    const shader = { uniforms: {}, vertexShader: "#include <common>\n#include <project_vertex>", fragmentShader: "#include <common>\n#include <color_fragment>" };
    built.group.getObjectByName("nha_than").material.onBeforeCompile(shader, {});
    built.setEvent({ kind: "dong_dat", level: 3 });
    assert.equal(shader.uniforms.uShake.value, SHAKE_AMPLITUDE[3]);
    assert.equal(shader.uniforms.uCollapse.value, COLLAPSE_FRACTION[3]);
    assert.equal(built.animating(), true);
    built.setEvent({ kind: null, level: 2 });
    assert.equal(shader.uniforms.uShake.value, 0);
    assert.equal(shader.uniforms.uCollapse.value, 0);
    assert.equal(built.animating(), false);
    built.dispose();
  });
});

describe("hạn hán", () => {
  test("droughtMix tăng theo mức, trong (0, 1)", () => {
    assert.ok(droughtMix(1) > 0 && droughtMix(3) < 1);
    assert.ok(droughtMix(2) > droughtMix(1) && droughtMix(3) > droughtMix(2));
  });
  test("màu cây úa xa màu mức ưu tiên (đỏ, cam, vàng)", () => {
    for (const p of [MAP_COLORS.P1, MAP_COLORS.P2, MAP_COLORS.CHO_NGUOI_DUYET]) assert.ok(deltaE(DROUGHT_3D.la, p) >= 30, p);
  });
  test("setEvent han_han nhuộm tán cây về màu úa theo mức và trả đúng màu gốc khi bỏ", () => {
    const scene = { kind: "rungnui", objects: [tree(0, 0), tree(10, 10), tree(-10, 5)], seed: 1, realShare: 0 };
    const built = buildScene(scene);
    const crown = built.group.getObjectByName("tan_cay");
    const before = Array.from(crown.instanceColor.array);
    built.setEvent({ kind: "han_han", level: 3 });
    const dry = Array.from(crown.instanceColor.array);
    assert.notDeepEqual(dry, before);
    built.setEvent({ kind: "han_han", level: 1 });
    const mild = Array.from(crown.instanceColor.array);
    const dist = (a) => a.reduce((s, v, i) => s + Math.abs(v - before[i]), 0);
    assert.ok(dist(dry) > dist(mild) && dist(mild) > 0);
    built.setEvent({ kind: null, level: 2 });
    assert.deepEqual(Array.from(crown.instanceColor.array), before);
    built.dispose();
  });
});
