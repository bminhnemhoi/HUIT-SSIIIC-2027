// Hoạt cảnh hiện sa bàn (nhà mọc lên từ tâm ra rìa) và chuyến bay camera tới điểm nhấn. Hàm thuần, chạy trong Node.
import assert from "node:assert/strict";
import { describe, test } from "node:test";
import { Matrix4, Quaternion, Vector3 } from "three";
import { buildScene } from "@/components/map3d/build-scene";
import { flightOptions, metersPerPixel, zoomForSpan } from "@/components/map3d/camera";
import { generateScene, RADIUS_M } from "@/components/map3d/generate";
import { REVEAL_GROW_S, REVEAL_TOTAL_S, revealDelay, revealProgress } from "@/components/map3d/reveal";

const posOf = (mesh, i) => {
  const m = new Matrix4();
  mesh.getMatrixAt(i, m);
  return new Vector3().setFromMatrixPosition(m);
};
const scaleOf = (mesh, i) => {
  const m = new Matrix4();
  mesh.getMatrixAt(i, m);
  const s = new Vector3();
  m.decompose(new Vector3(), new Quaternion(), s);
  return s;
};

describe("nhịp hiện cảnh", () => {
  test("tiến độ đi từ 0 tới 1, không lùi và không vượt", () => {
    let last = -1;
    for (let t = -0.2; t <= REVEAL_GROW_S + 0.3; t += 0.01) {
      const p = revealProgress(t, 0);
      assert.ok(p >= 0 && p <= 1 && p >= last - 1e-12, `t = ${t}: ${p}`);
      last = p;
    }
    assert.equal(revealProgress(0, 0), 0);
    assert.equal(revealProgress(REVEAL_GROW_S, 0), 1);
  });
  test("lan từ tâm ra rìa: cùng loại thì ở giữa hiện trước", () => {
    const center = revealDelay({ x: 0, z: 0, type: "nha_thap" }, 0);
    const edge = revealDelay({ x: RADIUS_M, z: 0, type: "nha_thap" }, 0);
    assert.ok(center < edge, `${center} ≥ ${edge}`);
  });
  test("ruộng trải ra trước, cây mọc sau, nhà dựng cuối ở cùng chỗ", () => {
    const at = (type) => revealDelay({ x: 50, z: 20, type }, 3);
    assert.ok(at("thua_ruong") < at("cay") && at("cay") < at("nha_thap") && at("nha_thap") <= at("cao_oc"));
  });
  test("cả cảnh hiện xong trong khoảng 1,2 giây để không làm người trực phải chờ", () => {
    assert.ok(REVEAL_TOTAL_S > 0.5 && REVEAL_TOTAL_S <= 1.2, `${REVEAL_TOTAL_S}`);
    for (const o of generateScene({ kind: "dothi_dong", seed: 4 }).objects.slice(0, 200))
      assert.ok(revealDelay(o, 7) + REVEAL_GROW_S <= REVEAL_TOTAL_S + 1e-9);
  });
});

describe("buildScene: hoạt cảnh mọc nhà", () => {
  test("lúc bắt đầu nhà phẳng sát đất; lúc xong trùng khít cảnh tĩnh", () => {
    const scene = generateScene({ kind: "dothi_dong", seed: 5 });
    const still = buildScene(scene);
    const anim = buildScene(scene);
    assert.equal(anim.reveal(0), false);
    const walls = anim.meshes.find((m) => m.name === "cao_oc");
    // Không về đúng 0 (tránh ma trận suy biến) nhưng thấp dưới 2 cm, mắt thấy là phẳng.
    for (let i = 0; i < walls.count; i += 7) assert.ok(scaleOf(walls, i).y < 0.02, `cao ốc ${i}: ${scaleOf(walls, i).y}`);
    assert.equal(anim.reveal(REVEAL_TOTAL_S + 0.01), true);
    const a = new Matrix4();
    const b = new Matrix4();
    still.meshes.forEach((m, k) => {
      for (let i = 0; i < m.count; i++) {
        m.getMatrixAt(i, a);
        anim.meshes[k].getMatrixAt(i, b);
        assert.ok(a.equals(b), `${m.name} ${i}`);
      }
    });
    still.dispose();
    anim.dispose();
  });
  test("mái nhà luôn nằm trên đỉnh tường đang mọc", () => {
    const scene = generateScene({ kind: "dancu_thua", seed: 8 });
    const built = buildScene(scene, { groundY: 3 });
    built.reveal(REVEAL_TOTAL_S * 0.45);
    const walls = built.meshes.find((m) => m.name === "nha_than");
    const roofs = built.meshes.find((m) => m.name === "nha_mai");
    for (let i = 0; i < walls.count; i++) {
      const top = posOf(walls, i).y + scaleOf(walls, i).y;
      // Ma trận thể hiện lưu Float32 nên so trong sai số 1e-4 m.
      assert.ok(Math.abs(posOf(roofs, i).y - top) < 1e-4, `nhà ${i}`);
    }
    built.dispose();
  });
  test("bỏ qua hoạt cảnh (người dùng giảm chuyển động) thì về ngay trạng thái cuối", () => {
    const built = buildScene(generateScene({ kind: "rungnui", seed: 2 }));
    built.reveal(0);
    built.finishReveal();
    assert.equal(built.reveal(0.01), true);
    built.dispose();
  });
});

describe("chuyến bay camera", () => {
  test("mức thu phóng cho vừa 400 m trong khung nhìn", () => {
    const lat = 12.68;
    const z = zoomForSpan(400, 800, lat, 22);
    assert.ok(Math.abs(metersPerPixel(z, lat) * 800 - 400) < 1e-6);
  });
  test("không vượt mức thu phóng tối đa của bản đồ", () => {
    assert.equal(zoomForSpan(400, 4000, 12.68, 17), 17);
  });
  test("nghiêng 55°, bay 0,6 giây; người dùng giảm chuyển động thì nhảy thẳng", () => {
    const f = flightOptions({ center: [108.03, 12.68], viewportPx: 900, maxZoom: 19, reducedMotion: false });
    assert.equal(f.pitch, 55);
    assert.equal(f.duration, 600);
    assert.deepEqual(f.center, [108.03, 12.68]);
    assert.equal(flightOptions({ center: [108.03, 12.68], viewportPx: 900, maxZoom: 19, reducedMotion: true }).duration, 0);
  });
});
