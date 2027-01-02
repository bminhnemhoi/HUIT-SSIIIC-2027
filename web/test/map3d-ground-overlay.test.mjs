// Lớp phủ nền: một lưới bám địa hình, vẽ vùng nguy cơ sạt lở, vết nứt hạn hán và vết nứt động đất bằng shader (một lần vẽ).
import assert from "node:assert/strict";
import { describe, test } from "node:test";
import { createGroundOverlay, OVERLAY_GRID } from "@/components/map3d/ground-overlay";

const steepEast = (x) => (x > 60 ? (x - 60) * Math.tan((42 * Math.PI) / 180) : 0);
const risks = (ov) => Array.from(ov.mesh.geometry.getAttribute("aRisk").array);

describe("createGroundOverlay", () => {
  test("lúc đầu ẩn và không tốn lần vẽ nào cho tới khi có sự kiện cần tới nó", () => {
    const ov = createGroundOverlay({ groundY: steepEast });
    assert.equal(ov.mesh.visible, false);
    assert.equal(ov.drawCalls, 1);
    assert.equal(ov.mesh.name, "nen_phu");
    ov.set({ kind: "lu_quet", level: 2 });
    assert.equal(ov.mesh.visible, false, "lũ quét không dùng lớp phủ nền");
    ov.set({ kind: "chay_rung", level: 2 });
    assert.equal(ov.mesh.visible, true, "cháy rừng dùng lớp phủ nền để vẽ đất cháy sém");
    ov.set({ kind: null, level: 2 });
    assert.equal(ov.mesh.visible, false);
  });

  test("lưới (OVERLAY_GRID+1)² đỉnh, mỗi đỉnh bám độ cao nền cộng một khoảng nhấc nhỏ", () => {
    const ov = createGroundOverlay({ groundY: steepEast });
    const pos = ov.mesh.geometry.getAttribute("position");
    assert.equal(pos.count, (OVERLAY_GRID + 1) ** 2);
    for (let i = 0; i < pos.count; i += 37) {
      const y = pos.getY(i) - steepEast(pos.getX(i));
      assert.ok(y > 0 && y < 0.2, `đỉnh ${i}: ${y}`);
    }
  });

  test("sạt lở trên nền dốc: nguy cơ cao ở sườn dốc, bằng 0 ở chỗ bằng; mức mạnh phủ rộng hơn mức nhẹ", () => {
    const ov = createGroundOverlay({ groundY: steepEast });
    ov.set({ kind: "sat_lo", level: 3 });
    assert.equal(ov.mesh.visible, true);
    assert.equal(ov.mesh.material.uniforms.uMode.value, 1);
    const pos = ov.mesh.geometry.getAttribute("position");
    const r3 = risks(ov);
    let steepHi = 0;
    for (let i = 0; i < pos.count; i++) {
      if (pos.getX(i) > 120) steepHi = Math.max(steepHi, r3[i]);
      if (pos.getX(i) < 0) assert.equal(r3[i], 0);
    }
    assert.ok(steepHi > 0.95);
    ov.set({ kind: "sat_lo", level: 1 });
    const r1 = risks(ov);
    assert.ok(r1.reduce((a, b) => a + b, 0) <= r3.reduce((a, b) => a + b, 0));
  });

  test("sạt lở trên nền phẳng: không có gì để tô nên lớp phủ ẩn", () => {
    const ov = createGroundOverlay({ groundY: 0 });
    ov.set({ kind: "sat_lo", level: 3 });
    assert.equal(ov.mesh.visible, false);
    assert.ok(risks(ov).every((r) => r === 0));
  });

  test("hạn hán và động đất dùng được cả trên nền phẳng; chế độ và mức đi vào uniform", () => {
    const ov = createGroundOverlay({ groundY: 0 });
    ov.set({ kind: "han_han", level: 3 });
    assert.equal(ov.mesh.visible, true);
    assert.equal(ov.mesh.material.uniforms.uMode.value, 2);
    assert.equal(ov.mesh.material.uniforms.uLevel.value, 1);
    ov.set({ kind: "dong_dat", level: 1 });
    assert.equal(ov.mesh.material.uniforms.uMode.value, 3);
    assert.ok(Math.abs(ov.mesh.material.uniforms.uLevel.value - 1 / 3) < 1e-9);
    ov.set({ kind: null, level: 2 });
    assert.equal(ov.mesh.visible, false);
  });

  test("shader có mẫu gạch chéo cho vùng nguy cơ (tín hiệu không chỉ dựa vào màu) và cắt rìa tròn", () => {
    const ov = createGroundOverlay({ groundY: steepEast });
    const f = ov.mesh.material.fragmentShader;
    assert.match(f, /hatch/i);
    assert.match(f, /discard/);
    assert.match(f, /uMode/);
    assert.ok(ov.mesh.material.transparent && !ov.mesh.material.depthWrite);
  });

  test("update gán thời gian cho shader; dispose giải phóng và gọi lại không lỗi", () => {
    const ov = createGroundOverlay({ groundY: 0 });
    ov.update(3.5);
    assert.equal(ov.mesh.material.uniforms.uTime.value, 3.5);
    ov.dispose();
    ov.dispose();
  });
});

describe("buildScene.setEvent", () => {
  const scene = { kind: "dancu_thua", objects: [{ type: "nha_thap", x: 120, z: 0, w: 8, d: 8, h: 3, rotY: 0, simulated: true }], seed: 1, realShare: 0 };
  test("sạt lở trên nền dốc hiện lớp phủ trong nhóm thien_tai và không đổi số lần vẽ của cảnh nền", async () => {
    const { buildScene } = await import("@/components/map3d/build-scene");
    const built = buildScene(scene, { groundY: steepEast });
    const base = built.drawCalls;
    // Lớp phủ nền, nước lũ quét, lửa và khói: bốn lần vẽ nhưng mỗi sự kiện chỉ bật những lớp của nó.
    assert.equal(built.eventDrawCalls, 4);
    built.setEvent({ kind: "sat_lo", level: 3 });
    const overlay = built.group.getObjectByName("thien_tai").getObjectByName("nen_phu");
    assert.equal(overlay.visible, true);
    assert.equal(built.drawCalls, base);
    built.setEvent({ kind: null, level: 2 });
    assert.equal(overlay.visible, false);
    built.dispose();
  });
  test("sự kiện hỏng được đưa về miền hợp lệ, không ném lỗi", async () => {
    const { buildScene } = await import("@/components/map3d/build-scene");
    const built = buildScene(scene, { groundY: 0 });
    built.setEvent({ kind: "khong_co", level: 99 });
    built.setEvent(null);
    built.dispose();
  });
});
