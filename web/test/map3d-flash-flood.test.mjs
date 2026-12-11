// Lũ quét minh họa: mô hình ống ảo trên lưới (bảo toàn khối lượng, không âm, chảy xuống dốc) và lớp vẽ.
import assert from "node:assert/strict";
import { describe, test } from "node:test";
import { MAP_COLORS } from "@/components/map/geo";
import { buildScene } from "@/components/map3d/build-scene";
import { deltaE } from "@/components/map3d/palette";
import {
  createFlowSim,
  FLASH_INFLOW_M3S,
  findSource,
  FLOW_DT_S,
  FLOW_GRID,
  flashFloodStats,
  sampleTerrain,
  STATIC_FLOW_S,
} from "@/components/map3d/flash-flood";
import { FLASH_3D } from "@/components/map3d/flash-flood-fx";

const HALF = 224;
const N = FLOW_GRID;
const CELL = (2 * HALF) / N;
const ramp = (slope) => (x) => -slope * x; // thấp dần về phía đông
const run = (sim, seconds) => {
  for (let t = 0; t < seconds; t += FLOW_DT_S) sim.step(FLOW_DT_S);
};
const house = (x, z) => ({ type: "nha_thap", x, z, w: 8, d: 8, h: 6, rotY: 0, simulated: true });

describe("createFlowSim", () => {
  test("bảo toàn khối lượng: thể tích bằng lưu lượng nhân thời gian khi nước chưa tới mép", () => {
    const terrain = sampleTerrain(0, N, HALF);
    const sim = createFlowSim({ n: N, cell: CELL, terrain, source: { i: 48, j: 48, half: 1, q: 50 } });
    run(sim, 10);
    const expected = 50 * 10;
    assert.ok(Math.abs(sim.volume() - expected) / expected < 0.01, `${sim.volume()} so với ${expected}`);
  });
  test("độ sâu không âm, không NaN, không vô hạn sau thời gian dài trên dốc", () => {
    const terrain = sampleTerrain(ramp(0.2), N, HALF);
    const src = findSource(terrain, N);
    const sim = createFlowSim({ n: N, cell: CELL, terrain, source: { ...src, half: 1, q: FLASH_INFLOW_M3S[3] } });
    run(sim, 120);
    for (const d of sim.depth) assert.ok(Number.isFinite(d) && d >= 0, `${d}`);
    assert.ok(sim.maxDepth() < 10, `${sim.maxDepth()}`);
  });
  test("nước chảy xuống dốc: trọng tâm dịch về phía thấp, không ngược lên", () => {
    const terrain = sampleTerrain(ramp(0.1), N, HALF);
    const sim = createFlowSim({ n: N, cell: CELL, terrain, source: { i: 20, j: 48, half: 1, q: 70 } });
    run(sim, 30);
    let m = 0;
    let mx = 0;
    sim.depth.forEach((d, k) => {
      m += d;
      mx += d * (k % N);
    });
    assert.ok(mx / m > 20.5, `trọng tâm cột ${mx / m}`);
    // Phía tây của nguồn (cao hơn) gần như khô.
    let upslope = 0;
    for (let j = 0; j < N; j++) for (let i = 0; i < 14; i++) upslope += sim.depth[j * N + i];
    assert.ok(upslope < 1e-3 * m, `${upslope}`);
  });
  test("dốc càng lớn đầu lũ càng nhanh", () => {
    const reach = (slope) => {
      const terrain = sampleTerrain(ramp(slope), N, HALF);
      const sim = createFlowSim({ n: N, cell: CELL, terrain, source: { i: 10, j: 48, half: 1, q: 70 } });
      for (let s = 0; s < 600; s++) {
        sim.step(FLOW_DT_S);
        if (sim.depth[48 * N + 10 + Math.round(100 / CELL)] > 0.05) return s;
      }
      return Infinity;
    };
    assert.ok(reach(0.25) < reach(0.1) && reach(0.1) < reach(0.03));
  });
  test("lưu lượng lớn hơn thì nước sâu hơn", () => {
    const depthAt = (level) => {
      const terrain = sampleTerrain(ramp(0.1), N, HALF);
      const sim = createFlowSim({ n: N, cell: CELL, terrain, source: { i: 10, j: 48, half: 1, q: FLASH_INFLOW_M3S[level] } });
      run(sim, 20);
      return sim.maxDepth();
    };
    assert.ok(depthAt(3) > depthAt(2) && depthAt(2) > depthAt(1));
  });
  test("tốc độ ô khô bằng 0 và hữu hạn khắp nơi", () => {
    const terrain = sampleTerrain(ramp(0.1), N, HALF);
    const sim = createFlowSim({ n: N, cell: CELL, terrain, source: { i: 10, j: 48, half: 1, q: 70 } });
    run(sim, 10);
    const sp = sim.speed();
    for (let k = 0; k < sp.length; k++) {
      assert.ok(Number.isFinite(sp[k]) && sp[k] >= 0);
      if (sim.depth[k] < 1e-4) assert.equal(sp[k], 0);
    }
  });
});

describe("findSource", () => {
  test("chọn điểm cao nhất trên vòng; nền phẳng thì lấy phía tây", () => {
    const sloped = sampleTerrain(ramp(0.1), N, HALF);
    const s = findSource(sloped, N);
    assert.ok(s.i < N / 4 && Math.abs(s.j - N / 2) < N / 4, JSON.stringify(s));
    const flat = findSource(sampleTerrain(0, N, HALF), N);
    assert.ok(flat.i < N / 4 && Math.abs(flat.j - N / 2) <= 1, JSON.stringify(flat));
  });
});

describe("flashFloodStats", () => {
  test("nhà dưới nguồn trên dốc bị nước tràn qua, nhà trên cao thì không; mức mạnh không ít hơn mức nhẹ", () => {
    const objs = [house(-150, 0), house(100, 0), house(150, 10), house(0, 200), house(-200, 150)];
    const s1 = flashFloodStats(objs, ramp(0.1), 1);
    const s3 = flashFloodStats(objs, ramp(0.1), 3);
    assert.equal(s3.houses, 5);
    assert.ok(s3.wet >= s1.wet);
    assert.ok(s3.wet >= 1, "ít nhất nhà nằm dưới nguồn bị tràn");
    assert.ok(s3.wet < 5, "nhà cạnh nguồn trên cao không bị");
  });
  test("không đếm cây; danh sách rỗng thì 0", () => {
    assert.deepEqual(flashFloodStats([], 0, 2), { houses: 0, wet: 0, maxDepth: 0 });
    assert.equal(flashFloodStats([{ type: "cay", x: 0, z: 0, w: 4, d: 4, h: 9, rotY: 0, simulated: true }], 0, 2).houses, 0);
  });
  test("tính xong trong thời gian ngắn", () => {
    const t0 = performance.now();
    flashFloodStats([house(0, 0)], ramp(0.1), 3);
    assert.ok(performance.now() - t0 < 1500, `${performance.now() - t0} ms`);
    assert.ok(STATIC_FLOW_S >= 30 && STATIC_FLOW_S <= 90);
  });
});

describe("màu lũ quét", () => {
  test("xa màu mức ưu tiên (đỏ, cam, vàng) và xa màu nước dâng", () => {
    for (const p of [MAP_COLORS.P1, MAP_COLORS.P2, MAP_COLORS.CHO_NGUOI_DUYET]) assert.ok(deltaE(FLASH_3D.nuoc, p) >= 30, p);
  });
});

describe("buildScene: lũ quét", () => {
  const scene = { kind: "dancu_thua", objects: [house(0, 0), house(60, 40)], seed: 1, realShare: 0 };
  test("một lớp vẽ trong nhóm thien_tai, ẩn khi không có sự kiện, hiện khi lũ quét, ẩn lại khi bỏ", () => {
    const built = buildScene(scene, { groundY: ramp(0.1) });
    const mesh = built.group.getObjectByName("thien_tai").getObjectByName("lu_quet");
    assert.ok(mesh);
    assert.equal(mesh.visible, false);
    assert.equal(built.eventDrawCalls, 2);
    built.setEvent({ kind: "lu_quet", level: 2 });
    assert.equal(mesh.visible, true);
    assert.equal(built.animating(), true);
    built.setEvent({ kind: null, level: 2 });
    assert.equal(mesh.visible, false);
    assert.equal(built.animating(), false);
    built.dispose();
  });
  test("tick làm nước tiến dần: sau vài giây có ô ướt, độ sâu tăng", () => {
    const built = buildScene(scene, { groundY: ramp(0.1) });
    built.setEvent({ kind: "lu_quet", level: 3 });
    const attr = built.group.getObjectByName("lu_quet").geometry.getAttribute("aDepth");
    const total = () => Array.from(attr.array).reduce((a, b) => a + b, 0);
    assert.equal(total(), 0);
    for (let t = 0.1; t <= 3; t += 0.1) built.tick(t);
    const a = total();
    for (let t = 3.1; t <= 8; t += 0.1) built.tick(t);
    assert.ok(a > 0 && total() > a);
    built.dispose();
  });
  test("tắt chuyển động thì hiện sẵn trạng thái ổn định ngay, không chờ", () => {
    const built = buildScene(scene, { groundY: ramp(0.1) });
    built.setMotion(false);
    built.setEvent({ kind: "lu_quet", level: 2 });
    const attr = built.group.getObjectByName("lu_quet").geometry.getAttribute("aDepth");
    assert.ok(Array.from(attr.array).some((d) => d > 0.3));
    assert.equal(built.animating(), false);
    built.dispose();
  });
  test("đổi mức hoặc bật lại thì bắt đầu lại từ khô", () => {
    const built = buildScene(scene, { groundY: ramp(0.1) });
    built.setEvent({ kind: "lu_quet", level: 3 });
    for (let t = 0.1; t <= 5; t += 0.1) built.tick(t);
    built.setEvent({ kind: "lu_quet", level: 1 });
    const attr = built.group.getObjectByName("lu_quet").geometry.getAttribute("aDepth");
    assert.equal(Array.from(attr.array).reduce((a, b) => a + b, 0), 0);
    built.dispose();
  });
  test("dispose nhiều lần không lỗi", () => {
    const built = buildScene(scene);
    built.dispose();
    built.dispose();
  });
});
