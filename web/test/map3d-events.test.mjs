// Thiên tai thứ hai của sa bàn (lũ quét, sạt lở, cháy rừng, hạn hán, động đất): mô hình, màu, chữ; sạt lở và lớp phủ nền.
import assert from "node:assert/strict";
import { describe, test } from "node:test";
import { MAP_COLORS } from "@/components/map/geo";
import { clampEvent, EVENT_KINDS, EVENT_LABEL_VI, eventSummaryVi, isEventActive, NO_EVENT } from "@/components/map3d/events";
import { LANDSLIDE_3D, landslideRisk, landslideStats, LANDSLIDE_THRESHOLDS_DEG, slopeDeg } from "@/components/map3d/landslide";
import { deltaE, FLOOD_3D } from "@/components/map3d/palette";

const rampX = (rise) => (x) => rise * x; // dốc `rise` mét lên mỗi mét về phía đông

describe("mô hình sự kiện", () => {
  test("năm loại, mỗi loại có nhãn tiếng Việt; mặc định không có sự kiện", () => {
    assert.deepEqual([...EVENT_KINDS].sort(), ["chay_rung", "dong_dat", "han_han", "lu_quet", "sat_lo"]);
    for (const k of EVENT_KINDS) assert.ok(EVENT_LABEL_VI[k].length > 2);
    assert.equal(NO_EVENT.kind, null);
    assert.equal(isEventActive(NO_EVENT), false);
    assert.equal(isEventActive({ kind: "sat_lo", level: 2 }), true);
  });
  test("clampEvent đưa giá trị hỏng về miền hợp lệ", () => {
    assert.deepEqual(clampEvent({ kind: "sat_lo", level: 2 }), { kind: "sat_lo", level: 2 });
    assert.deepEqual(clampEvent({ kind: "sat_lo", level: 9 }), { kind: "sat_lo", level: 3 });
    assert.deepEqual(clampEvent({ kind: "sat_lo", level: 0 }), { kind: "sat_lo", level: 1 });
    assert.deepEqual(clampEvent({ kind: "sat_lo", level: Number.NaN }), { kind: "sat_lo", level: 2 });
    assert.deepEqual(clampEvent({ kind: "bao_tuyet", level: 3 }), { kind: null, level: 3 });
    assert.deepEqual(clampEvent(null), NO_EVENT);
    assert.deepEqual(clampEvent({ kind: "dong_dat", level: 2.6 }), { kind: "dong_dat", level: 3 });
  });
  test("chữ tóm tắt luôn kèm câu 'minh họa, không phải dự báo' và rỗng khi không có sự kiện", () => {
    assert.equal(eventSummaryVi(NO_EVENT, {}), "");
    for (const kind of EVENT_KINDS) {
      const t = eventSummaryVi({ kind, level: 2 }, { houses: 10, affected: 3, flat: false, maxSlopeDeg: 20 });
      assert.match(t, /minh họa/);
      assert.match(t, /không phải dự báo/);
    }
  });
  test("động đất nêu số nhà hư hại; cháy rừng nêu việc lan dần; hạn hán nêu đất nứt", () => {
    assert.match(eventSummaryVi({ kind: "dong_dat", level: 3 }, { houses: 40, affected: 9 }), /9 trong 40 nhà/);
    assert.match(eventSummaryVi({ kind: "chay_rung", level: 2 }, {}), /lan/);
    assert.match(eventSummaryVi({ kind: "chay_rung", level: 3 }, { houses: 30, affected: 11, trees: 200, treesAffected: 150 }), /11 trong 30 nhà và 150 trong 200 cây/);
    assert.match(eventSummaryVi({ kind: "han_han", level: 2 }, {}), /nứt/);
    assert.match(eventSummaryVi({ kind: "lu_quet", level: 2 }, {}), /thượng lưu/);
    const wet = eventSummaryVi({ kind: "lu_quet", level: 3 }, { houses: 40, affected: 9 });
    assert.match(wet, /9 trong 40 nhà bị nước tràn qua/);
    assert.match(eventSummaryVi({ kind: "lu_quet", level: 3 }, { houses: 40, affected: 0 }), /không nhà nào bị nước tràn qua/);
  });
});

describe("slopeDeg", () => {
  test("nền phẳng thì 0°", () => {
    assert.equal(slopeDeg(0, 10, 10), 0);
    assert.equal(slopeDeg(() => 5, 10, 10), 0);
  });
  test("dốc 1:1 là 45°, dốc 0,5 là 26,57° bất kể hướng", () => {
    assert.ok(Math.abs(slopeDeg(rampX(1), 0, 0) - 45) < 1e-6);
    assert.ok(Math.abs(slopeDeg(rampX(0.5), 40, -20) - Math.atan(0.5) * (180 / Math.PI)) < 1e-6);
    const onZ = (_x, z) => 0.5 * z;
    assert.ok(Math.abs(slopeDeg(onZ, 0, 0) - 26.565) < 0.01);
  });
});

describe("landslideRisk", () => {
  test("tăng theo độ dốc, nằm trong [0, 1], bằng 0 trên đất gần phẳng", () => {
    let prev = -1;
    for (let s = 0; s <= 60; s += 2) {
      const r = landslideRisk(s, 2);
      assert.ok(r >= 0 && r <= 1);
      assert.ok(r >= prev);
      prev = r;
    }
    assert.equal(landslideRisk(0, 3), 0);
    assert.equal(landslideRisk(5, 3), 0);
    assert.equal(landslideRisk(80, 1), 1);
  });
  test("mức mạnh (đất bão hòa nước) hạ ngưỡng: cùng một độ dốc, nguy cơ không thấp hơn", () => {
    for (let s = 5; s <= 50; s += 5) {
      assert.ok(landslideRisk(s, 3) >= landslideRisk(s, 2));
      assert.ok(landslideRisk(s, 2) >= landslideRisk(s, 1));
    }
    assert.ok(LANDSLIDE_THRESHOLDS_DEG[3][0] < LANDSLIDE_THRESHOLDS_DEG[1][0]);
  });
});

describe("landslideStats", () => {
  const houses = [
    { type: "nha_thap", x: 0, z: 0, w: 8, d: 8, h: 3, rotY: 0, simulated: true },
    { type: "nha_thap", x: 100, z: 0, w: 8, d: 8, h: 3, rotY: 0, simulated: true },
    { type: "cay", x: 50, z: 50, w: 3, d: 3, h: 8, rotY: 0, simulated: true },
  ];
  test("nền phẳng: không nhà nào ở sườn nguy cơ, độ dốc lớn nhất 0", () => {
    const s = landslideStats(houses, 0, 3);
    assert.deepEqual({ houses: s.houses, atRisk: s.atRisk, maxSlopeDeg: s.maxSlopeDeg, flat: s.flat }, { houses: 2, atRisk: 0, maxSlopeDeg: 0, flat: true });
  });
  test("nền dốc 40° ở nửa phía đông: chỉ nhà ở đó bị tính, cây không phải nhà", () => {
    const ground = (x) => (x > 50 ? (x - 50) * Math.tan((40 * Math.PI) / 180) : 0);
    const s = landslideStats(houses, ground, 2);
    assert.equal(s.houses, 2);
    assert.equal(s.atRisk, 1);
    assert.ok(s.maxSlopeDeg > 20);
    assert.equal(s.flat, false);
  });
});

describe("màu sạt lở", () => {
  test("xa màu mức ưu tiên và màu ngập, để không bị nhầm trên bản đồ", () => {
    for (const p of [MAP_COLORS.P1, MAP_COLORS.P2, MAP_COLORS.CHO_NGUOI_DUYET]) assert.ok(deltaE(LANDSLIDE_3D, p) >= 40, p);
    assert.ok(deltaE(LANDSLIDE_3D, MAP_COLORS.P3) >= 30);
    for (const c of Object.values(FLOOD_3D)) assert.ok(deltaE(LANDSLIDE_3D, c) >= 30, c);
  });
});
