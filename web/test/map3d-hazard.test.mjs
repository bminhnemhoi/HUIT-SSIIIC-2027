// Mô phỏng ngập, mưa và bão trên sa bàn: logic thuần (không cần WebGL). Chạy: pnpm test.
import assert from "node:assert/strict";
import { describe, test } from "node:test";
import { MAP_COLORS } from "@/components/map/geo";
import {
  clampHazard,
  floodClass,
  floodStats,
  hazardSummaryVi,
  MAX_SWAY_M,
  MAX_WATER_M,
  NO_HAZARD,
  STORMS,
  waterLabelVi,
  windSway,
} from "@/components/map3d/hazard";
import { deltaE, FLOOD_3D, PALETTE_3D } from "@/components/map3d/palette";

describe("clampHazard", () => {
  test("kẹp mực nước vào [0, 4] và làm tròn tới 0,1 m", () => {
    assert.equal(clampHazard({ water: -2 }).water, 0);
    assert.equal(clampHazard({ water: 99 }).water, MAX_WATER_M);
    assert.equal(clampHazard({ water: 1.26 }).water, 1.3);
  });
  test("giá trị hỏng (NaN, vô cực) về 0, mức bão làm tròn và kẹp vào 0 đến 3", () => {
    assert.deepEqual(clampHazard({ water: Number.NaN, storm: Number.NaN }), NO_HAZARD);
    assert.equal(clampHazard({ water: Number.POSITIVE_INFINITY }).water, MAX_WATER_M);
    assert.equal(clampHazard({ storm: 7 }).storm, 3);
    assert.equal(clampHazard({ storm: -1 }).storm, 0);
    assert.equal(clampHazard({ storm: 1.6 }).storm, 2);
  });
  test("thiếu trường thì lấy giá trị mặc định (không thiên tai)", () => {
    assert.deepEqual(clampHazard({}), NO_HAZARD);
  });
});

describe("STORMS", () => {
  test("bốn mức, mưa, gió và độ tối đều tăng ngặt; mức 0 là không có gì", () => {
    assert.equal(STORMS.length, 4);
    assert.deepEqual([STORMS[0].rain, STORMS[0].wind, STORMS[0].dim], [0, 0, 0]);
    for (let i = 1; i < 4; i++)
      for (const k of ["rain", "wind", "dim"]) assert.ok(STORMS[i][k] > STORMS[i - 1][k], `${k} mức ${i}`);
  });
  test("ánh sáng không tối quá nửa (vẫn nhìn rõ cảnh) và mưa, gió không vượt 1", () => {
    for (const s of STORMS) {
      assert.ok(s.dim <= 0.5);
      assert.ok(s.rain <= 1 && s.wind <= 1);
    }
  });
});

describe("floodClass", () => {
  test("không ngập khi mực nước ngang hoặc thấp hơn nền", () => {
    assert.equal(floodClass(0, 5), "kho");
    assert.equal(floodClass(-1, 5), "kho");
  });
  test("phân cấp theo độ sâu trên nền: nông dưới 0,5 m, sâu dưới 1,5 m, rất sâu từ 1,5 m", () => {
    assert.equal(floodClass(0.3, 8), "nong");
    assert.equal(floodClass(0.5, 8), "sau");
    assert.equal(floodClass(1.4, 8), "sau");
    assert.equal(floodClass(1.5, 8), "rat_sau");
    assert.equal(floodClass(3, 8), "rat_sau");
  });
  test("ngập mái khi nước cao tới đỉnh tường, kể cả nhà thấp bị ngập nông", () => {
    assert.equal(floodClass(4, 4), "ngap_mai");
    assert.equal(floodClass(4, 3.5), "ngap_mai");
    assert.equal(floodClass(0.3, 0.3), "ngap_mai");
  });
  test("tường cao 0 hay hỏng không làm hàm lỗi", () => {
    assert.equal(floodClass(1, 0), "ngap_mai");
    assert.equal(floodClass(Number.NaN, 5), "kho");
  });
});

const house = (x, z, h) => ({ type: "nha_thap", x, z, w: 8, d: 8, h, rotY: 0, simulated: true });
const tower = (x, z, h) => ({ type: "cao_oc", x, z, w: 24, d: 24, h, rotY: 0, simulated: true });
const tree = (x, z) => ({ type: "cay", x, z, w: 6, d: 6, h: 12, rotY: 0, simulated: true });

describe("floodStats", () => {
  const objects = [house(0, 0, 3.5), house(30, 0, 6), tower(60, 0, 80), tree(10, 10)];
  test("chỉ đếm nhà và cao ốc, không đếm cây", () => {
    assert.equal(floodStats(objects, 0, () => 0).houses, 3);
  });
  test("không nước thì không ai ngập", () => {
    assert.deepEqual(floodStats(objects, 0, () => 0), { houses: 3, wet: 0, roofUnder: 0, maxDepth: 0 });
  });
  test("nước 4 m: cả ba nhà ướt, hai nhà thấp ngập mái, cao ốc thì không", () => {
    assert.deepEqual(floodStats(objects, 4, () => 0), { houses: 3, wet: 3, roofUnder: 1, maxDepth: 4 });
    // nhà 6 m cao hơn mực nước 4 m nên chỉ nhà 3,5 m ngập mái
  });
  test("nền cao hơn thì nước nông hơn: nhà trên đồi khô ráo", () => {
    const ground = (x) => (x >= 30 ? 5 : 0);
    const s = floodStats(objects, 4, ground);
    assert.equal(s.wet, 1);
    assert.equal(s.roofUnder, 1);
  });
  test("cảnh rỗng", () => {
    assert.deepEqual(floodStats([], 3, () => 0), { houses: 0, wet: 0, roofUnder: 0, maxDepth: 0 });
  });
});

describe("windSway (độ nghiêng của cây theo gió, mét)", () => {
  test("không gió thì đứng yên", () => {
    for (const t of [0, 1.7, 9]) assert.equal(windSway(15, 0.4, t, 0), 0);
  });
  test("càng cao càng nghiêng nhiều, gốc cây không nghiêng", () => {
    assert.equal(windSway(0, 1, 3, 1), 0);
    assert.ok(windSway(20, 1, 3, 1) > windSway(10, 1, 3, 1));
    assert.ok(windSway(10, 1, 3, 1) > windSway(4, 1, 3, 1));
  });
  test("gió mạnh nghiêng nhiều hơn gió nhẹ (trung bình theo thời gian, vì từng thời điểm còn phụ thuộc pha dao động)", () => {
    const mean = (wind) => {
      let sum = 0;
      let n = 0;
      for (let t = 0; t < 60; t += 0.1, n++) sum += windSway(20, 1, t, wind);
      return sum / n;
    };
    assert.ok(mean(1) > 3 * mean(0.2));
  });
  test("luôn nghiêng về cuối gió (không âm) và không vượt biên độ tối đa", () => {
    for (let t = 0; t < 30; t += 0.37)
      for (const h of [3, 12, 20, 40, 200]) {
        const v = windSway(h, 2.2, t, 1);
        assert.ok(v >= 0 && v <= MAX_SWAY_M * 2.25 + 1e-9, `h=${h} t=${t} v=${v}`);
      }
  });
  test("các cây lệch pha nhau nên không đung đưa cùng lúc", () => {
    assert.notEqual(windSway(15, 0.2, 4, 1), windSway(15, 2.9, 4, 1));
  });
});

describe("chữ tiếng Việt", () => {
  test("nhãn mực nước dùng dấu phẩy", () => {
    assert.equal(waterLabelVi(1.5), "1,5 m");
    assert.equal(waterLabelVi(0), "0,0 m");
  });
  test("không thiên tai thì không có câu nào", () => {
    assert.equal(hazardSummaryVi(NO_HAZARD, { houses: 5, wet: 0, roofUnder: 0, maxDepth: 0 }), "");
  });
  test("ngập: nêu mực nước, số nhà ngập, số nhà ngập mái và ghi rõ là minh họa", () => {
    const s = hazardSummaryVi({ water: 1.5, storm: 0 }, { houses: 40, wet: 33, roofUnder: 4, maxDepth: 1.5 });
    assert.match(s, /1,5 m/);
    assert.match(s, /33 trong 40 nhà/);
    assert.match(s, /4 nhà ngập tới mái/);
    assert.match(s, /minh họa/);
    assert.match(s, /không phải dự báo/);
  });
  test("ngập nhưng không có nhà nào thì nói rõ thay vì ghi 0 trong 0", () => {
    const s = hazardSummaryVi({ water: 2, storm: 0 }, { houses: 0, wet: 0, roofUnder: 0, maxDepth: 2 });
    assert.match(s, /không có nhà/);
    assert.doesNotMatch(s, /0 trong 0/);
  });
  test("bão: nêu mức; mưa và ngập cùng lúc thì có cả hai", () => {
    assert.match(hazardSummaryVi({ water: 0, storm: 3 }, { houses: 0, wet: 0, roofUnder: 0, maxDepth: 0 }), /Bão/);
    const both = hazardSummaryVi({ water: 1, storm: 2 }, { houses: 10, wet: 10, roofUnder: 0, maxDepth: 1 });
    assert.match(both, /Mưa to/);
    assert.match(both, /Mực nước/);
  });
});

describe("FLOOD_3D (màu nhà theo độ ngập)", () => {
  test("sẫm dần theo độ sâu: nông, sâu, rất sâu", () => {
    const lum = (hex) => {
      const n = Number.parseInt(hex.slice(1), 16);
      return 0.2126 * ((n >> 16) & 255) + 0.7152 * ((n >> 8) & 255) + 0.0722 * (n & 255);
    };
    assert.ok(lum(FLOOD_3D.nong) > lum(FLOOD_3D.sau));
    assert.ok(lum(FLOOD_3D.sau) > lum(FLOOD_3D.rat_sau));
  });
  test("nhà ngập mái nổi bật: cách mọi cấp ngập khác và cách mặt nước từ 25 trở lên", () => {
    for (const k of ["nong", "sau", "rat_sau"]) assert.ok(deltaE(FLOOD_3D.ngap_mai, FLOOD_3D[k]) >= 25, k);
    assert.ok(deltaE(FLOOD_3D.ngap_mai, PALETTE_3D.nuoc_mo_phong) >= 25);
  });
  test("không giống màu mức ưu tiên: cách P1, P2, chờ người duyệt từ 40, cách P3 từ 20", () => {
    for (const [name, hex] of Object.entries(FLOOD_3D)) {
      for (const key of ["P1", "P2", "CHO_NGUOI_DUYET"]) assert.ok(deltaE(hex, MAP_COLORS[key]) >= 40, `${name} vs ${key}`);
      assert.ok(deltaE(hex, MAP_COLORS.P3) >= 20, `${name} vs P3`);
    }
  });
  test("mọi màu là mã #rrggbb", () => {
    for (const hex of Object.values(FLOOD_3D)) assert.match(hex, /^#[0-9a-f]{6}$/);
  });
});
