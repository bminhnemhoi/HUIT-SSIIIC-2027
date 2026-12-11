// Dựng cảnh three.js từ cảnh sinh: số lần vẽ, ngân sách tam giác, hình bao, giải phóng. Chạy trong Node, không cần WebGL.
import assert from "node:assert/strict";
import { describe, test } from "node:test";
import { Matrix4, Vector3 } from "three";
import { buildScene, MAX_DRAW_CALLS, MAX_TRIANGLES, treeParts } from "@/components/map3d/build-scene";
import { generateScene, RADIUS_M } from "@/components/map3d/generate";

const KINDS = ["dothi_dong", "dancu_thua", "nongthon", "rungnui"];

describe("buildScene", () => {
  for (const kind of KINDS) {
    test(`${kind}: trong ngân sách số lần vẽ và tam giác`, () => {
      const built = buildScene(generateScene({ kind, seed: 11 }));
      assert.ok(built.meshes.length > 0 && built.drawCalls <= MAX_DRAW_CALLS, `${built.drawCalls} lần vẽ`);
      assert.ok(built.triangles > 0 && built.triangles <= MAX_TRIANGLES, `${built.triangles} tam giác`);
      built.dispose();
    });
  }
  test("mỗi đối tượng thành đúng một thể hiện; không có lưới rỗng", () => {
    const scene = generateScene({ kind: "dothi_dong", seed: 2 });
    const built = buildScene(scene);
    const placed = built.meshes.reduce((n, m) => n + m.count, 0);
    // Nhà thấp (thân và mái) và cây (thân và tán) đều dựng bằng hai lưới nên đếm hai lần.
    const twoPart = scene.objects.filter((o) => o.type === "nha_thap" || o.type === "cay").length;
    assert.equal(placed, scene.objects.length + twoPart);
    assert.ok(built.meshes.every((m) => m.count > 0));
    built.dispose();
  });
  test("hình bao tính sau khi đặt thể hiện, để cắt theo khung nhìn không loại nhầm", () => {
    const built = buildScene(generateScene({ kind: "rungnui", seed: 4 }));
    for (const m of built.meshes) {
      assert.ok(m.boundingSphere, "thiếu hình bao");
      assert.ok(m.boundingSphere.radius > RADIUS_M * 0.3, `bán kính ${m.boundingSphere.radius}`);
    }
    built.dispose();
  });
  test("đặt đối tượng lên độ cao nền được truyền vào", () => {
    const scene = generateScene({ kind: "dancu_thua", seed: 6 });
    const low = buildScene(scene, { groundY: 0 });
    const high = buildScene(scene, { groundY: 500 });
    assert.ok(high.meshes[0].boundingSphere.center.y - low.meshes[0].boundingSphere.center.y > 400);
    low.dispose();
    high.dispose();
  });
  test("độ cao theo vị trí: sườn dốc không làm cây lơ lửng hay chìm", () => {
    const scene = generateScene({ kind: "rungnui", seed: 12 });
    const slope = (x) => x * 0.3; // dốc 0,3 theo hướng đông
    const built = buildScene(scene, { groundY: (x) => slope(x) });
    // Gốc thân cây phải chạm đúng mặt dốc.
    const crown = built.meshes.find((m) => m.name === "than_cay");
    const trees = scene.objects.filter((o) => o.type === "cay");
    const m = new Matrix4();
    const pos = new Vector3();
    for (let i = 0; i < crown.count; i += 97) {
      crown.getMatrixAt(i, m);
      pos.setFromMatrixPosition(m);
      assert.ok(Math.abs(pos.y - slope(trees[i].x)) < 1e-4, `cây ${i}`);
    }
    built.dispose();
  });
  test("ruộng được nâng nhẹ lên trên mặt đất thấy được để không chìm hay chớp", () => {
    const scene = generateScene({ kind: "nongthon", seed: 3 });
    const built = buildScene(scene, { groundY: 10, surfaceY: 12 });
    const field = built.meshes.find((m) => m.name === "ruong");
    const m = new Matrix4();
    const pos = new Vector3();
    field.getMatrixAt(0, m);
    pos.setFromMatrixPosition(m);
    assert.ok(pos.y > 12 && pos.y < 12.5, `y = ${pos.y}`);
    built.dispose();
  });
  test("giải phóng hai lần không lỗi và không ném", () => {
    const built = buildScene(generateScene({ kind: "nongthon", seed: 3 }));
    built.dispose();
    assert.doesNotThrow(() => built.dispose());
  });
  test("tán cây tròn theo bề rộng, đặt trên thân, không kéo dài thành cây bách", () => {
    const parts = treeParts({ w: 11, d: 11, h: 24 });
    assert.ok(parts.crown >= 24 * 0.45 - 1e-9 && parts.crown <= 24 * 0.8 + 1e-9, `tán ${parts.crown}`);
    assert.ok(parts.trunk + parts.crown * 0.9 <= 24 + 1e-9);
    const small = treeParts({ w: 6, d: 6, h: 5 });
    assert.ok(small.crown <= 5 * 0.8 + 1e-9 && small.trunk >= 5 * 0.3 - 1e-9);
  });
  test("rìa sa bàn pha màu sang nền: shader được chèn đúng chỗ và có khóa bộ nhớ đệm riêng", () => {
    const built = buildScene(generateScene({ kind: "dancu_thua", seed: 3 }));
    const material = built.meshes[0].material;
    const shader = {
      uniforms: {},
      vertexShader: "#include <common>\nvoid main() {\n#include <project_vertex>\n}",
      fragmentShader: "#include <common>\nvoid main() {\n#include <color_fragment>\n}",
    };
    material.onBeforeCompile(shader);
    assert.ok(shader.uniforms.uRimColor && shader.uniforms.uRimRadius.value === RADIUS_M);
    assert.match(shader.vertexShader, /vRimR = length\( rimPos\.xz \)/);
    assert.match(shader.fragmentShader, /mix\( diffuseColor\.rgb, uRimColor/);
    // Nhà còn rung khi động đất nên khóa chương trình có thêm "+shake"; phần pha màu rìa vẫn là phần đầu của khóa.
    assert.equal(material.customProgramCacheKey(), "sa-ban-rim-fade+shake");
    built.dispose();
  });
  test("có đĩa nền mờ rìa và bóng mềm dưới khối, tính vào số lần vẽ", () => {
    const built = buildScene(generateScene({ kind: "dothi_dong", seed: 3 }));
    // Mặt nước và mưa (nhóm "thien_tai") đếm riêng trong `hazardDrawCalls`.
    const scene = built.group.children.filter((c) => c.name !== "thien_tai");
    const names = scene.map((c) => c.name);
    assert.ok(names.includes("nen") && names.includes("bong"), names.join(", "));
    assert.equal(built.drawCalls, scene.length);
    built.dispose();
  });
  test("nông thôn: bóng mềm nằm trên mặt ruộng, không bị ruộng che mất", () => {
    const built = buildScene(generateScene({ kind: "nongthon", seed: 3 }), { groundY: 10, surfaceY: 11 });
    const y = (name) => {
      const m = new Matrix4();
      built.group.getObjectByName(name).getMatrixAt(0, m);
      return new Vector3().setFromMatrixPosition(m).y;
    };
    assert.ok(y("bong") > y("ruong"), `bóng ${y("bong")} ≤ ruộng ${y("ruong")}`);
    built.dispose();
  });
  test("đĩa nền bám địa hình dốc thay vì phẳng ở độ cao tâm", () => {
    const slope = (x) => x * 0.3;
    const built = buildScene(generateScene({ kind: "dancu_thua", seed: 2 }), { groundY: (x) => slope(x) });
    const ground = built.group.getObjectByName("nen");
    const pos = ground.geometry.attributes.position;
    let worst = 0;
    for (let i = 0; i < pos.count; i++) worst = Math.max(worst, Math.abs(pos.getY(i) + ground.position.y - slope(pos.getX(i)) - 0.02));
    assert.ok(worst < 1e-3, `lệch ${worst} m`);
    built.dispose();
  });
  test("cùng cảnh ra cùng số tam giác (xác định)", () => {
    const s = generateScene({ kind: "dothi_dong", seed: 9 });
    const a = buildScene(s);
    const b = buildScene(s);
    assert.equal(a.triangles, b.triangles);
    a.dispose();
    b.dispose();
  });
});
