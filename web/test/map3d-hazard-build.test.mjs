// Ngập, mưa, bão trong cảnh dựng: mặt nước, hạt mưa, nhà đổi màu theo độ ngập, cây nghiêng theo gió. Chạy: pnpm test.
import assert from "node:assert/strict";
import { describe, test } from "node:test";
import { Color, InstancedBufferAttribute } from "three";
import { buildScene, MAX_DRAW_CALLS } from "@/components/map3d/build-scene";
import { generateScene } from "@/components/map3d/generate";
import { createHazardFx, RAIN_HEIGHT_M, RAIN_MAX_STREAKS, WATER_VISUAL_LIFT_M } from "@/components/map3d/hazard-fx";
import { FLOOD_MIX, STORMS } from "@/components/map3d/hazard";
import { FLOOD_3D } from "@/components/map3d/palette";
import { QUALITY_LEVELS } from "@/components/map3d/quality";

const RADIUS = 200;
const real = [
  { x: 0, z: 0, w: 9, d: 9, h: 3 }, // thấp: ngập mái ở 4 m
  { x: 60, z: 0, w: 9, d: 9, h: 9 }, // cao: chỉ ngập thân
];
const sceneWith = (kind = "dancu_thua") => generateScene({ kind, seed: 4, real });
const wallIndex = (scene, h) => scene.objects.filter((o) => o.type === "nha_thap").findIndex((o) => !o.simulated && o.h === h);
const rgb = (mesh, i) => {
  const c = new Color();
  mesh.getColorAt(i, c);
  return c;
};
const fakeShader = () => ({
  uniforms: {},
  vertexShader: "#include <common>\n#include <begin_vertex>\n#include <project_vertex>",
  fragmentShader: "#include <common>\n#include <color_fragment>",
});
const compiled = (mesh) => {
  const shader = fakeShader();
  mesh.material.onBeforeCompile(shader);
  return shader;
};

describe("createHazardFx", () => {
  test("hai lần vẽ (mặt nước và mưa), ẩn khi không có thiên tai", () => {
    const fx = createHazardFx({});
    assert.equal(fx.drawCalls, 2);
    assert.equal(fx.water.visible, false);
    assert.equal(fx.rain.visible, false);
    assert.equal(fx.animating(), false);
    assert.equal(fx.lightScale(), 1);
    fx.dispose();
  });
  test("mặt nước nằm trên nền ở tâm theo mực nước, nhấc nhẹ để không chìm vào ruộng", () => {
    const fx = createHazardFx({ groundY: 10 });
    fx.set({ water: 2, storm: 0 });
    assert.equal(fx.water.visible, true);
    assert.ok(Math.abs(fx.water.position.y - (10 + 2 + WATER_VISUAL_LIFT_M)) < 1e-9);
    fx.set({ water: 0, storm: 0 });
    assert.equal(fx.water.visible, false);
    fx.dispose();
  });
  test("nền dốc: mực nước tính từ nền ở tâm", () => {
    const fx = createHazardFx({ groundY: (x) => 5 + x * 0.1 });
    fx.set({ water: 1, storm: 0 });
    assert.ok(Math.abs(fx.water.position.y - (5 + 1 + WATER_VISUAL_LIFT_M)) < 1e-9);
    fx.dispose();
  });
  test("số vệt mưa theo mức bão và mức chất lượng", () => {
    for (const q of [0, 1, 2]) {
      const fx = createHazardFx({ quality: q });
      const max = Math.round(RAIN_MAX_STREAKS * QUALITY_LEVELS[q].rainKeep);
      for (const s of [1, 2, 3]) {
        fx.set({ water: 0, storm: s });
        assert.equal(fx.rain.visible, true);
        assert.equal(fx.rain.geometry.drawRange.count, 2 * Math.round(max * STORMS[s].rain), `q${q} s${s}`);
      }
      fx.set({ water: 0, storm: 0 });
      assert.equal(fx.rain.visible, false);
      fx.dispose();
    }
  });
  test("mức chất lượng thấp mưa thưa hơn, mức đầy đủ giữ trần", () => {
    assert.deepEqual(QUALITY_LEVELS.map((l) => l.rainKeep), [1, 0.6, 0.3]);
  });
  test("vệt mưa nằm trong đĩa sa bàn và dưới độ cao mưa, cùng hạt giống thì cùng kết quả", () => {
    const a = createHazardFx({ seed: 7 });
    const b = createHazardFx({ seed: 7 });
    const c = createHazardFx({ seed: 8 });
    const pa = a.rain.geometry.attributes.position.array;
    assert.deepEqual(Array.from(pa.slice(0, 600)), Array.from(b.rain.geometry.attributes.position.array.slice(0, 600)));
    assert.notDeepEqual(Array.from(pa.slice(0, 600)), Array.from(c.rain.geometry.attributes.position.array.slice(0, 600)));
    for (let i = 0; i < pa.length; i += 3) {
      assert.ok(Math.hypot(pa[i], pa[i + 2]) <= RADIUS + 1e-6);
      assert.ok(pa[i + 1] >= 0 && pa[i + 1] <= RAIN_HEIGHT_M);
    }
    for (const f of [a, b, c]) f.dispose();
  });
  test("mỗi vệt có hai đỉnh: đầu (aEnd 0) và đuôi (aEnd 1) trùng gốc", () => {
    const fx = createHazardFx({});
    const pos = fx.rain.geometry.attributes.position.array;
    const end = fx.rain.geometry.attributes.aEnd.array;
    for (const i of [0, 5, 100, 999]) {
      assert.equal(end[2 * i], 0);
      assert.equal(end[2 * i + 1], 1);
      for (let k = 0; k < 3; k++) assert.equal(pos[(2 * i) * 3 + k], pos[(2 * i + 1) * 3 + k]);
    }
    fx.dispose();
  });
  test("gió và thời gian truyền vào shader; ánh sáng giảm theo mức bão", () => {
    const fx = createHazardFx({});
    fx.set({ water: 0, storm: 3 });
    assert.equal(fx.rain.material.uniforms.uWind.value, STORMS[3].wind);
    assert.ok(Math.abs(fx.lightScale() - (1 - STORMS[3].dim)) < 1e-12);
    assert.equal(fx.animating(), true);
    fx.update(12.5);
    assert.equal(fx.rain.material.uniforms.uTime.value, 12.5);
    assert.equal(fx.water.material.uniforms.uTime.value, 12.5);
    fx.dispose();
  });
  test("ngập không mưa vẫn chuyển động (sóng lăn tăn), hết thiên tai thì nghỉ", () => {
    const fx = createHazardFx({});
    fx.set({ water: 1, storm: 0 });
    assert.equal(fx.animating(), true);
    fx.set({ water: 0, storm: 0 });
    assert.equal(fx.animating(), false);
    fx.dispose();
  });
  test("trong suốt, không ghi độ sâu, vẽ sau khối (nước trước, mưa sau cùng)", () => {
    const fx = createHazardFx({});
    for (const o of [fx.water, fx.rain]) {
      assert.equal(o.material.transparent, true);
      assert.equal(o.material.depthWrite, false);
    }
    assert.ok(fx.water.renderOrder >= 3);
    assert.ok(fx.rain.renderOrder > fx.water.renderOrder);
    fx.dispose();
  });
  test("giải phóng hình và vật liệu, gọi nhiều lần vẫn an toàn", () => {
    const fx = createHazardFx({});
    let disposed = 0;
    for (const o of [fx.water, fx.rain]) {
      o.geometry.addEventListener("dispose", () => disposed++);
      o.material.addEventListener("dispose", () => disposed++);
    }
    fx.dispose();
    fx.dispose();
    assert.equal(disposed, 4);
  });
});

describe("BuiltScene.setHazard: nhà đổi màu theo độ ngập", () => {
  test("nhà ngập mái nổi bật: tường và mái cùng chuyển sang màu ngập mái; nhà cao chỉ tường đổi", () => {
    const scene = sceneWith();
    const built = buildScene(scene);
    const walls = built.group.getObjectByName("nha_than");
    const roofs = built.group.getObjectByName("nha_mai");
    const low = wallIndex(scene, 3);
    const high = wallIndex(scene, 9);
    assert.ok(low >= 0 && high >= 0, "nhà thật không còn trong cảnh");
    const baseWallHigh = rgb(walls, high).clone();
    const baseRoofHigh = rgb(roofs, high).clone();
    const baseWallLow = rgb(walls, low).clone();
    const baseRoofLow = rgb(roofs, low).clone();
    built.setHazard({ water: 4, storm: 0 });
    const tint = new Color(FLOOD_3D.ngap_mai);
    // nhà 3 m dưới nước 4 m: tường và mái đều chìm, cùng sang màu ngập mái
    for (const [mesh, base] of [
      [walls, baseWallLow],
      [roofs, baseRoofLow],
    ]) {
      const want = base.clone().lerp(tint, FLOOD_MIX.ngap_mai);
      const got = rgb(mesh, low);
      assert.ok(Math.abs(got.r - want.r) < 1e-5 && Math.abs(got.g - want.g) < 1e-5 && Math.abs(got.b - want.b) < 1e-5);
    }
    // nhà 9 m: nước 4 m là "rất sâu", mái vẫn khô nên giữ màu cũ
    assert.notDeepEqual(rgb(walls, high).toArray(), baseWallHigh.toArray());
    assert.deepEqual(rgb(roofs, high).toArray(), baseRoofHigh.toArray());
    const wantHigh = baseWallHigh.clone().lerp(new Color(FLOOD_3D.rat_sau), FLOOD_MIX.rat_sau);
    assert.ok(Math.abs(rgb(walls, high).g - wantHigh.g) < 1e-5);
    built.dispose();
  });
  test("không nước thì mọi màu về đúng như lúc dựng (từng bit)", () => {
    const scene = sceneWith();
    const built = buildScene(scene);
    const before = ["nha_than", "nha_mai"].map((n) => Array.from(built.group.getObjectByName(n).instanceColor.array));
    built.setHazard({ water: 3, storm: 0 });
    built.setHazard({ water: 0, storm: 0 });
    const after = ["nha_than", "nha_mai"].map((n) => Array.from(built.group.getObjectByName(n).instanceColor.array));
    assert.deepEqual(after, before);
    built.dispose();
  });
  test("nước dâng thấp: nhà thấp nhưng cao hơn nước chỉ đổi ở tường (nông)", () => {
    const scene = sceneWith();
    const built = buildScene(scene);
    const walls = built.group.getObjectByName("nha_than");
    const roofs = built.group.getObjectByName("nha_mai");
    const high = wallIndex(scene, 9);
    const roofBefore = rgb(roofs, high).toArray();
    const wallBefore = rgb(walls, high).toArray();
    built.setHazard({ water: 0.3, storm: 0 });
    assert.notDeepEqual(rgb(walls, high).toArray(), wallBefore);
    assert.deepEqual(rgb(roofs, high).toArray(), roofBefore);
    built.dispose();
  });
  test("nền dốc: nhà trên cao ráo hơn nhà dưới thấp", () => {
    const scene = sceneWith();
    const built = buildScene(scene, { groundY: (x) => (x >= 30 ? 8 : 0) });
    const walls = built.group.getObjectByName("nha_than");
    const low = wallIndex(scene, 3);
    const high = wallIndex(scene, 9);
    const highBefore = rgb(walls, high).toArray();
    built.setHazard({ water: 4, storm: 0 });
    assert.deepEqual(rgb(walls, high).toArray(), highBefore, "nhà trên nền cao 8 m không được ngập");
    assert.notDeepEqual(rgb(walls, low).toArray(), highBefore);
    built.dispose();
  });
  test("không đổi bố cục: ma trận các thể hiện giữ nguyên", () => {
    const built = buildScene(sceneWith());
    const before = built.meshes.map((m) => Array.from(m.instanceMatrix.array));
    built.setHazard({ water: 4, storm: 3 });
    built.tick(5);
    assert.deepEqual(built.meshes.map((m) => Array.from(m.instanceMatrix.array)), before);
    built.dispose();
  });
  test("mặt nước và mưa nằm trong nhóm, tên rõ ràng; lần vẽ cơ bản không đổi, thêm đúng 2 cho thiên tai", () => {
    for (const kind of ["dothi_dong", "dancu_thua", "nongthon", "rungnui"]) {
      const built = buildScene(generateScene({ kind, seed: 42 }));
      assert.ok(built.group.getObjectByName("nuoc"));
      assert.ok(built.group.getObjectByName("mua"));
      assert.ok(built.drawCalls <= MAX_DRAW_CALLS, `${kind}: ${built.drawCalls}`);
      assert.equal(built.hazardDrawCalls, 2);
      built.dispose();
    }
  });
  test("ánh sáng và chuyển động theo thiên tai", () => {
    const built = buildScene(sceneWith());
    assert.equal(built.lightScale(), 1);
    assert.equal(built.animating(), false);
    built.setHazard({ water: 0, storm: 2 });
    assert.ok(Math.abs(built.lightScale() - (1 - STORMS[2].dim)) < 1e-12);
    assert.equal(built.animating(), true);
    built.setHazard({ water: 0, storm: 0 });
    assert.equal(built.animating(), false);
    built.dispose();
  });
  test("dispose giải phóng cả mặt nước và mưa", () => {
    const built = buildScene(sceneWith());
    const water = built.group.getObjectByName("nuoc");
    let n = 0;
    water.geometry.addEventListener("dispose", () => n++);
    built.dispose();
    assert.equal(n, 1);
  });
});

describe("gió làm cây nghiêng", () => {
  test("chỉ thân và tán cây có shader gió; nhà thì không; khóa chương trình khác nhau để không dùng nhầm shader", () => {
    const built = buildScene(sceneWith("rungnui"));
    const trunk = built.group.getObjectByName("than_cay");
    const crown = built.group.getObjectByName("tan_cay");
    for (const mesh of [trunk, crown]) {
      const sh = compiled(mesh);
      assert.match(sh.vertexShader, /uniform float uWind/);
      assert.match(sh.vertexShader, /attribute float aBase/);
      assert.match(sh.vertexShader, /vRimR/, "vẫn giữ pha màu rìa");
    }
    const house = buildScene(sceneWith()).group.getObjectByName("nha_than");
    const hs = compiled(house);
    assert.doesNotMatch(hs.vertexShader, /uWind/);
    assert.notEqual(crown.material.customProgramCacheKey(), house.material.customProgramCacheKey());
    built.dispose();
  });
  test("aBase là độ cao chân của phần đó so với gốc cây: thân 0, tán bằng chiều cao thân", () => {
    const scene = sceneWith("rungnui");
    const built = buildScene(scene);
    const trunk = built.group.getObjectByName("than_cay");
    const crown = built.group.getObjectByName("tan_cay");
    const tb = trunk.geometry.getAttribute("aBase");
    const cb = crown.geometry.getAttribute("aBase");
    assert.ok(tb instanceof InstancedBufferAttribute && cb instanceof InstancedBufferAttribute);
    assert.equal(tb.count, trunk.count);
    assert.ok(Array.from(tb.array).every((v) => v === 0));
    assert.ok(Array.from(cb.array).every((v) => v > 0));
    built.dispose();
  });
  test("gió và thời gian chia sẻ giữa thân và tán (cùng một đối tượng uniform)", () => {
    const built = buildScene(sceneWith("rungnui"));
    const a = compiled(built.group.getObjectByName("than_cay"));
    const b = compiled(built.group.getObjectByName("tan_cay"));
    assert.equal(a.uniforms.uWind, b.uniforms.uWind);
    assert.equal(a.uniforms.uTime, b.uniforms.uTime);
    built.setHazard({ water: 0, storm: 3 });
    built.tick(7.25);
    assert.equal(a.uniforms.uWind.value, STORMS[3].wind);
    assert.equal(a.uniforms.uTime.value, 7.25);
    built.setHazard({ water: 0, storm: 0 });
    assert.equal(a.uniforms.uWind.value, 0);
    built.dispose();
  });
  test("GLSL khớp công thức JS: cùng các hệ số", () => {
    const built = buildScene(sceneWith("rungnui"));
    const sh = compiled(built.group.getObjectByName("tan_cay"));
    for (const frag of ["uWind * 3.0", "/ 20.0", "min( swH, 30.0 )", "1.6 + 2.0 * uWind", "0.6 *", "0.4 *", "3.1", "1.7", "0.5 + 0.5 * swO"])
      assert.ok(sh.vertexShader.includes(frag), `thiếu ${frag}`);
    built.dispose();
  });
});
