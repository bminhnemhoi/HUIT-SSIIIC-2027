// Phép tính của sa bàn ở trình duyệt phải ra đúng con số của máy chủ (F40 T020, T021). Tệp số do máy chủ sinh:
// backend/tests/test_sandbox_web_fixture.py.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { describe, test } from "node:test";
import { medianFps } from "@/components/sandbox/fps-probe";
import { DEPTH_STEPS, communeNames, waterRamp } from "@/components/sandbox/map-style";
import {
  bandText,
  baselineText,
  countUpTo,
  depthClass,
  indexHomes,
  numbersAt,
  signedCm,
  stageSpeech,
  zeroName,
} from "@/lib/sandbox";

const data = JSON.parse(readFileSync(new URL("../e2e/fixtures/sandbox.json", import.meta.url), "utf8"));
const homes = indexHomes(data.households.features.map((f) => f.properties));

describe("sa bàn: con số ở trình duyệt", () => {
  test("bằng đúng câu trả lời của máy chủ ở mọi mực", () => {
    const stages = Object.entries(data.stages);
    assert.ok(stages.length >= 9);
    for (const [delta, want] of stages) {
      const got = numbersAt(data.meta, data.curves, homes, Number(delta));
      for (const key of Object.keys(got)) assert.deepEqual(got[key], want[key], `${key} ở ${delta} cm`);
    }
  });

  test("nước cao hơn thì không số nào giảm", () => {
    let before = null;
    for (let delta = -100; delta <= 300; delta += 10) {
      const now = numbersAt(data.meta, data.curves, homes, delta);
      if (before) {
        for (const key of ["area_km2", "roofs_est", "households", "vulnerable_households", "roof_risk_houses"]) {
          for (const part of ["low", "mid", "high"]) assert.ok(now[key][part] >= before[key][part], `${key}.${part} ở ${delta} cm`);
        }
      }
      before = now;
    }
  });

  test("chưa có sổ hộ thì không ghi 0 hộ", () => {
    const got = numbersAt(data.meta, data.curves, indexHomes([]), 50);
    assert.equal(got.households, null);
    assert.equal(got.unknown_households, null);
    assert.ok(got.area_km2.mid > 0);
  });
});

test("tìm nhị phân đếm cả phần tử bằng mực", () => {
  assert.deepEqual([0, 10, 15, 30, 99].map((s) => countUpTo([10, 10, 20, 30], s)), [0, 2, 2, 4, 4]);
});

test("lớp độ sâu cùng ranh giới với máy chủ", () => {
  assert.deepEqual([0, 49, 50, 99, 100, 199, 200].map(depthClass), [
    "duoi_0_5m", "duoi_0_5m", "0_5_1m", "0_5_1m", "1_2m", "1_2m", "tren_2m",
  ]);
});

test("câu chữ: dấu của mực, khoảng sai số, lời đọc", () => {
  assert.deepEqual([50, 0, -20].map(signedCm), ["+50 cm", "0 cm", "−20 cm"]);
  assert.equal(bandText({ low: 32, mid: 41, high: 55 }), "khoảng 41 (32–55)");
  assert.equal(bandText({ low: 5, mid: 5, high: 5 }), "5");
  assert.equal(stageSpeech(50, { low: 32, mid: 41, high: 55 }), "cộng 50 xăng-ti-mét, khoảng 41 hộ bị ảnh hưởng");
  assert.equal(stageSpeech(-10, null), "trừ 10 xăng-ti-mét, chưa có sổ hộ");
});

describe("mực nền nói rõ độ tin cậy", () => {
  const base = { stage_abs_cm: 120, source: "lop_ngap", flood_layer_version: "V", fit_iou: 0.76, trusted: true, computed_at: "" };
  test("khớp tốt", () => {
    assert.deepEqual(baselineText(base), { text: "Mực nền theo lớp ngập V, khớp 76%.", warn: null });
    assert.equal(zeroName(base), "mực hiện tại");
  });
  test("dưới ngưỡng", () => {
    assert.equal(baselineText({ ...base, fit_iou: 0.41, trusted: false }).warn, "Mực nền chưa tin cậy.");
  });
  test("chưa hiệu chỉnh thì 0 cm không được gọi là mực hiện tại", () => {
    const none = { ...base, source: "chua_hieu_chinh", stage_abs_cm: 0, fit_iou: 0.206, trusted: false };
    assert.equal(zeroName(none), "mực lòng sông");
    assert.equal(baselineText(none).warn, "Lớp ngập V không theo địa hình (khớp 21%).");
    assert.equal(baselineText({ ...none, flood_layer_version: null, fit_iou: null }).warn, "Chưa có lớp vùng ngập để so.");
  });
});

describe("bản đồ", () => {
  test("màu nước: các mốc tăng dần, trong suốt ngay trên mực nước", () => {
    const [, , , ...stops] = waterRamp(150);
    const heights = stops.filter((_, i) => i % 2 === 0);
    const colors = stops.filter((_, i) => i % 2 === 1);
    assert.deepEqual(heights, [...heights].sort((a, b) => a - b));
    assert.ok(heights.at(-1) > 1.5 && heights.at(-1) < 1.6, "mép nước sát mực 1,5 m");
    assert.match(colors.at(-1), /^#[0-9a-f]{6}00$/);
    assert.equal(colors.length, DEPTH_STEPS.length + 1);
  });

  test("tên xã nằm ở trọng tâm mảnh lớn nhất, bỏ chữ Xã, Phường", () => {
    const box = (x, y, s) => [[[x, y], [x + s, y], [x + s, y + s], [x, y + s], [x, y]]];
    const out = communeNames({
      type: "FeatureCollection",
      features: [
        { type: "Feature", properties: { name: "Phường Đông Hòa" }, geometry: { type: "MultiPolygon", coordinates: [box(5, 5, 0.1), box(0, 0, 2)] } },
        { type: "Feature", properties: { name: "Trống" }, geometry: { type: "Point", coordinates: [0, 0] } },
      ],
    });
    assert.deepEqual(out.features.map((f) => [f.properties.name, f.geometry.coordinates]), [["Đông Hòa", [1, 1]]]);
  });
});

test("nhịp khung hình lấy trung vị, một khung khựng không kéo cả lượt đo", () => {
  assert.equal(medianFps([0]), null);
  assert.equal(medianFps([0, 20, 40, 60, 500, 520]), 50);
});
