// Mức chất lượng tự hạ (giữ từ 30 khung hình/giây trở lên trên laptop yếu) và luống cà phê của kiểu nông thôn Đắk Lắk.
import assert from "node:assert/strict";
import { describe, test } from "node:test";
import { Matrix4, Vector3 } from "three";
import { buildScene, MAX_DRAW_CALLS } from "@/components/map3d/build-scene";
import { generateScene } from "@/components/map3d/generate";
import { nextQuality, QUALITY_LEVELS } from "@/components/map3d/quality";

const count = (built, name) => built.group.getObjectByName(name)?.count ?? 0;

describe("nextQuality", () => {
  test("khung hình chậm hơn 30 khung/giây (75 % số khung trên 33 ms) thì hạ một mức", () => {
    assert.equal(nextQuality(0, Array(40).fill(40)), 1);
    assert.equal(nextQuality(1, Array(40).fill(40)), 2);
  });
  test("đã ở mức thấp nhất thì giữ nguyên", () => {
    assert.equal(nextQuality(2, Array(40).fill(80)), 2);
  });
  test("đủ nhanh thì giữ mức, không tự nâng lại (tránh nhấp nháy giữa các mức)", () => {
    assert.equal(nextQuality(1, Array(40).fill(8)), 1);
    assert.equal(nextQuality(0, [...Array(35).fill(10), ...Array(5).fill(60)]), 0);
  });
  test("máy rất chậm chỉ kịp vài khung trong hoạt cảnh 1,1 s: vẫn phải hạ mức", () => {
    // 7 khung/giây: hoạt cảnh chỉ có khoảng 7 khung.
    assert.equal(nextQuality(0, Array(7).fill(150)), 1);
  });
  test("quá ít mẫu (dưới 4 khung) thì chưa kết luận", () => {
    assert.equal(nextQuality(0, Array(3).fill(90)), 0);
  });
  test("ba mức, mỗi mức nhẹ hơn mức trước", () => {
    assert.equal(QUALITY_LEVELS.length, 3);
    for (let i = 1; i < 3; i++) assert.ok(QUALITY_LEVELS[i].treeKeep < QUALITY_LEVELS[i - 1].treeKeep);
  });
});

describe("buildScene theo mức chất lượng", () => {
  test("mức thấp tỉa bớt cây mô phỏng nhưng giữ đủ nhà", () => {
    const scene = generateScene({ kind: "dancu_thua", seed: 4, real: [{ x: 5, z: 5, w: 9, d: 9, h: 6 }] });
    const [hi, mid, lo] = [0, 1, 2].map((quality) => buildScene(scene, { quality }));
    assert.ok(count(mid, "tan_cay") < count(hi, "tan_cay") && count(lo, "tan_cay") < count(mid, "tan_cay"));
    assert.equal(count(lo, "nha_than"), count(hi, "nha_than"));
    for (const b of [hi, mid, lo]) b.dispose();
  });
  test("mức thấp nhất bỏ lớp bóng mềm", () => {
    const scene = generateScene({ kind: "dothi_dong", seed: 4 });
    const lo = buildScene(scene, { quality: 2 });
    assert.equal(lo.group.getObjectByName("bong"), undefined);
    lo.dispose();
  });
  test("cùng mức cho cùng cảnh (xác định)", () => {
    const scene = generateScene({ kind: "rungnui", seed: 4 });
    const a = buildScene(scene, { quality: 1 });
    const b = buildScene(scene, { quality: 1 });
    assert.equal(a.triangles, b.triangles);
    a.dispose();
    b.dispose();
  });
});

describe("luống cà phê (nông thôn Đắk Lắk)", () => {
  test("có lớp cây cà phê xếp theo luống, nằm trong thửa của nó, vẫn trong ngân sách lần vẽ", () => {
    const scene = generateScene({ kind: "nongthon", seed: 3 });
    const built = buildScene(scene);
    const bushes = built.group.getObjectByName("ca_phe");
    assert.ok(bushes && bushes.count > 100, `${bushes?.count} cây cà phê`);
    assert.ok(built.drawCalls <= MAX_DRAW_CALLS, `${built.drawCalls} lần vẽ`);
    const fields = scene.objects.filter((o) => o.type === "thua_ruong");
    const m = new Matrix4();
    const p = new Vector3();
    for (let i = 0; i < bushes.count; i += 37) {
      bushes.getMatrixAt(i, m);
      p.setFromMatrixPosition(m);
      assert.ok(fields.some((f) => Math.abs(p.x - f.x) <= f.w / 2 && Math.abs(p.z - f.z) <= f.d / 2), `cây ${i} ngoài thửa`);
    }
    built.dispose();
  });
  test("mức chất lượng thấp nhất bỏ luống cà phê, chỉ còn màu thửa", () => {
    const built = buildScene(generateScene({ kind: "nongthon", seed: 3 }), { quality: 2 });
    assert.equal(built.group.getObjectByName("ca_phe"), undefined);
    built.dispose();
  });
});
