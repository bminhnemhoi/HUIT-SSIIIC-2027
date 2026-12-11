// Dựng cảnh three.js từ cảnh sinh: số lần vẽ, ngân sách tam giác, hình bao, giải phóng. Chạy trong Node, không cần WebGL.
import assert from "node:assert/strict";
import { describe, test } from "node:test";
import { buildScene, MAX_DRAW_CALLS, MAX_TRIANGLES } from "@/components/map3d/build-scene";
import { generateScene, RADIUS_M } from "@/components/map3d/generate";

const KINDS = ["dothi_dong", "dancu_thua", "nongthon", "rungnui"];

describe("buildScene", () => {
  for (const kind of KINDS) {
    test(`${kind}: trong ngân sách số lần vẽ và tam giác`, () => {
      const built = buildScene(generateScene({ kind, seed: 11 }));
      assert.ok(built.meshes.length > 0 && built.meshes.length <= MAX_DRAW_CALLS, `${built.meshes.length} lần vẽ`);
      assert.ok(built.triangles > 0 && built.triangles <= MAX_TRIANGLES, `${built.triangles} tam giác`);
      built.dispose();
    });
  }
  test("mỗi đối tượng thành đúng một thể hiện; không có lưới rỗng", () => {
    const scene = generateScene({ kind: "dothi_dong", seed: 2 });
    const built = buildScene(scene);
    const placed = built.meshes.reduce((n, m) => n + m.count, 0);
    // Nhà thấp dựng bằng hai lưới (thân và mái) nên mỗi nhà đếm hai lần.
    const houses = scene.objects.filter((o) => o.type === "nha_thap").length;
    assert.equal(placed, scene.objects.length + houses);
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
  test("giải phóng hai lần không lỗi và không ném", () => {
    const built = buildScene(generateScene({ kind: "nongthon", seed: 3 }));
    built.dispose();
    assert.doesNotThrow(() => built.dispose());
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
