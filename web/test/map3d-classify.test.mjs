// Nhận diện kiểu khu vực và độ cao nền cho sa bàn 3D (hàm thuần, không cần trình duyệt). Chạy: pnpm test.
import assert from "node:assert/strict";
import { describe, test } from "node:test";
import { classifyArea, KIND_LABEL_VI } from "@/components/map3d/classify";
import { baseElevation, CANOPY_OFFSET_M } from "@/components/map3d/ground";

const base = { coverage: 0, count: 0, tallShare: 0, heightKnown: 0, farmShare: 0, forestShare: 0, slopeDeg: 0, reliefM: 0 };

describe("classifyArea", () => {
  test("đô thị đông: phủ nhà cao, nhiều nhà, có nhà cao tầng", () => {
    const r = classifyArea({ ...base, coverage: 0.34, count: 180, tallShare: 0.12, heightKnown: 0.6 });
    assert.equal(r.kind, "dothi_dong");
    assert.ok(r.confidence >= 0.3);
  });
  test("dân cư thưa: có nhà nhưng phủ thấp", () => {
    assert.equal(classifyArea({ ...base, coverage: 0.03, count: 14 }).kind, "dancu_thua");
  });
  test("nông thôn: ruộng chiếm phần lớn, ít nhà", () => {
    assert.equal(classifyArea({ ...base, coverage: 0.01, count: 4, farmShare: 0.7 }).kind, "nongthon");
  });
  test("rừng núi: rừng dày và dốc", () => {
    assert.equal(classifyArea({ ...base, forestShare: 0.8, slopeDeg: 16, reliefM: 120 }).kind, "rungnui");
  });
  test("không có dữ liệu thì không báo kiểu chắc chắn", () => {
    const r = classifyArea(base);
    assert.equal(r.kind, null);
    assert.equal(r.uncertain, true);
  });
  test("vùng giáp ranh hai kiểu thì độ tin cậy thấp", () => {
    // Giữa LCZ 9 (tới 20 %) và LCZ "open" (20–40 %).
    const r = classifyArea({ ...base, coverage: 0.27, count: 80, tallShare: 0.05 });
    assert.ok(r.uncertain, `độ tin cậy ${r.confidence} lẽ ra thấp`);
  });
  test("điểm số nằm trong [0, 1] và cùng đầu vào cho cùng kết quả", () => {
    const f = { ...base, coverage: 0.2, count: 90, tallShare: 0.05 };
    const a = classifyArea(f);
    assert.deepEqual(a, classifyArea(f));
    for (const s of Object.values(a.scores)) assert.ok(s >= 0 && s <= 1);
  });
  // Ngưỡng theo Local Climate Zones (Stewart & Oke 2012, BAMS 93(12), doi:10.1175/BAMS-D-11-00019.1):
  // LCZ 9 "sparsely built" có tỷ lệ mặt phủ nhà 10–20 %, nhà cao 3–10 m; LCZ 1 "compact high-rise" 40–60 %, trên 25 m.
  test("LCZ 9 (nhà thưa, phủ 10–20 %, thấp tầng) là dân cư thưa trên cả khoảng", () => {
    for (const coverage of [0.1, 0.15, 0.19]) {
      const r = classifyArea({ ...base, coverage, count: 25, tallShare: 0, heightKnown: 0.5 });
      assert.equal(r.kind, "dancu_thua", `phủ ${coverage}`);
    }
  });
  test("LCZ 1 (cao tầng dày, phủ 40–60 %) là đô thị đông với độ tin cậy cao", () => {
    for (const coverage of [0.4, 0.5, 0.6]) {
      const r = classifyArea({ ...base, coverage, count: 150, tallShare: 0.3, heightKnown: 0.7 });
      assert.equal(r.kind, "dothi_dong", `phủ ${coverage}`);
      assert.ok(!r.uncertain, `phủ ${coverage}: độ tin cậy ${r.confidence}`);
    }
  });
  test("LCZ 6 trở lên (phủ trên 20 %, nhà dày) không còn là dân cư thưa", () => {
    const r = classifyArea({ ...base, coverage: 0.3, count: 120, tallShare: 0.02, heightKnown: 0.5 });
    assert.equal(r.kind, "dothi_dong");
  });
  test("mỗi kiểu có nhãn tiếng Việt có dấu", () => {
    for (const k of ["dothi_dong", "dancu_thua", "nongthon", "rungnui"]) assert.match(KIND_LABEL_VI[k], /[\p{L}]/u);
  });
});

describe("baseElevation (DSM gồm cả tán cây và nhà)", () => {
  test("rừng: trừ độ cao tán để cây không bị cộng chồng lên mặt DSM", () => {
    assert.equal(baseElevation(520, "rungnui"), 520 - CANOPY_OFFSET_M.rungnui);
  });
  test("kiểu không có tán dày giữ nguyên độ cao", () => {
    assert.equal(baseElevation(30, "nongthon"), 30 - CANOPY_OFFSET_M.nongthon);
    assert.ok(CANOPY_OFFSET_M.nongthon <= 2);
  });
  test("không bao giờ thấp hơn mực biển ở vùng thấp", () => {
    assert.ok(baseElevation(3, "rungnui") >= 0);
    assert.ok(baseElevation(-2, null) >= 0);
  });
  test("không đoán khi chưa biết kiểu: giữ nguyên", () => {
    assert.equal(baseElevation(100, null), 100);
  });
});
