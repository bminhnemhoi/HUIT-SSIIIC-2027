// Sinh cảnh 3D theo kiểu khu vực: xác định, trong ngân sách, ghi đúng phần mô phỏng. Chạy: pnpm test.
import assert from "node:assert/strict";
import { describe, test } from "node:test";
import { generateScene, hashSeed, MAX_OBJECTS, RADIUS_M } from "@/components/map3d/generate";

const KINDS = ["dothi_dong", "dancu_thua", "nongthon", "rungnui"];
const inRadius = (o) => Math.hypot(o.x, o.z) <= RADIUS_M + 1e-6;

describe("generateScene", () => {
  test("cùng hạt giống ra cùng cảnh, khác hạt giống ra cảnh khác", () => {
    for (const kind of KINDS) {
      const a = generateScene({ kind, seed: 7 });
      assert.deepEqual(a, generateScene({ kind, seed: 7 }));
      assert.notDeepEqual(a.objects, generateScene({ kind, seed: 8 }).objects);
    }
  });
  test("hashSeed ổn định và gom các điểm nhấn gần nhau vào cùng ô", () => {
    assert.equal(hashSeed(12.6801, 108.0302), hashSeed(12.6801, 108.0302));
    assert.equal(hashSeed(12.68011, 108.03021), hashSeed(12.68012, 108.03022));
    assert.notEqual(hashSeed(12.68, 108.03), hashSeed(13.1, 109.2));
  });
  test("mọi đối tượng nằm trong vùng dựng và không vượt ngân sách", () => {
    for (const kind of KINDS) {
      const s = generateScene({ kind, seed: 1 });
      assert.ok(s.objects.length > 0 && s.objects.length <= MAX_OBJECTS, `${kind}: ${s.objects.length}`);
      assert.ok(s.objects.every(inRadius), kind);
    }
  });
  test("đô thị đông có cao ốc, rừng núi nhiều cây, nông thôn có thửa ruộng", () => {
    const count = (s, t) => s.objects.filter((o) => o.type === t).length;
    assert.ok(count(generateScene({ kind: "dothi_dong", seed: 3 }), "cao_oc") >= 10);
    assert.ok(count(generateScene({ kind: "rungnui", seed: 3 }), "cay") >= 200);
    assert.ok(count(generateScene({ kind: "nongthon", seed: 3 }), "thua_ruong") >= 6);
  });
  test("nhà không đè nhau", () => {
    for (const kind of KINDS) {
      const b = generateScene({ kind, seed: 5 }).objects.filter((o) => o.type === "nha_thap" || o.type === "cao_oc");
      for (let i = 0; i < b.length; i++)
        for (let j = i + 1; j < b.length; j++) {
          const d = Math.hypot(b[i].x - b[j].x, b[i].z - b[j].z);
          assert.ok(d >= (Math.max(b[i].w, b[i].d) + Math.max(b[j].w, b[j].d)) / 2 - 1e-6, `${kind}: ${i}-${j}`);
        }
    }
  });
  test("cảnh toàn mô phỏng thì tỷ lệ mô phỏng là 1", () => {
    assert.equal(generateScene({ kind: "dothi_dong", seed: 2 }).simulatedShare, 1);
  });
  test("nhà thật giữ nguyên vị trí; thiếu chiều cao thì sinh và tính là mô phỏng", () => {
    const real = [
      { x: 10, z: 10, w: 8, d: 8, h: 7 },
      { x: -30, z: 5, w: 10, d: 12 },
    ];
    const s = generateScene({ kind: "dancu_thua", seed: 4, real });
    const kept = s.objects.filter((o) => !o.simulated);
    assert.equal(kept.length, 1);
    assert.deepEqual([kept[0].x, kept[0].z, kept[0].h], [10, 10, 7]);
    const noH = s.objects.find((o) => o.x === -30 && o.z === 5);
    assert.ok(noH.simulated && noH.h > 0);
    assert.ok(s.simulatedShare > 0 && s.simulatedShare < 1);
  });
  test("kiểu không rõ thì ném lỗi, không dựng bừa", () => {
    assert.throws(() => generateScene({ kind: null, seed: 1 }));
  });
});
