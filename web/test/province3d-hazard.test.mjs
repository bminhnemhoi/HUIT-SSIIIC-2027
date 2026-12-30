import assert from "node:assert/strict";
import { test } from "node:test";
import { hazardRows, rivers, unseen } from "../src/components/province3d/hazard-data.ts";

const at = [109.345, 12.985];
const got = "2026-12-22T14:07:00Z";
const base = { source: "x", licence: "x", observed_at: null, fetched_at: got, note_vi: "x", status: "cached", coverage: null };
const fc = (features) => ({ type: "FeatureCollection", features });
const point = (coordinates, properties) => ({ type: "Feature", geometry: { type: "Point", coordinates }, properties });
const area = (coordinates, properties) => ({ type: "Feature", geometry: { type: "MultiPolygon", coordinates }, properties });
const sq = (x, y, r) => [[x - r, y - r], [x + r, y - r], [x + r, y + r], [x - r, y + r], [x - r, y - r]];
const rainAt = (p, mm) => point(p, { valid_from: "2026-12-22T14:00:00Z", past_24h_mm: 1, next_24h_mm: mm, next_24h_max_hour_mm: 1 });
const days = (...q) => q.map((discharge_m3s, i) => ({ date: `2026-12-${22 + i}`, discharge_m3s }));
const full = {
  layers: [
    { ...base, kind: "flood", coverage: fc([area([[sq(109, 13, 1), sq(109, 13, 0.5)], [sq(109, 13, 0.2)]], { observed_at: "2026-12-16T22:35:47Z", resolution_m: 20 })]), data: fc([area([[sq(109, 13, 0.1)]], { observed_at: "2026-12-16T22:35:47Z", resolution_m: 20, area_ha: 486.5 })]) },
    { ...base, kind: "rain", data: fc([rainAt([108, 12], 99), rainAt([109.39, 12.97], 6.4)]) },
    { ...base, kind: "storm", data: fc([]) },
    { ...base, kind: "river", data: fc([point([109.2, 13], { name: null, peak_m3s: 90, days: days(87.7, 58, 48.9) }), point([109.3, 13.1], { name: "Sông Đà Rằng", peak_m3s: 148, days: days(138.6, 144.2, 147.9) })]) },
  ],
};
const rowsAt = (h, iso) => Object.fromEntries(hazardRows(h, at, Date.parse(iso)).map((r) => [r.kind, r]));

test("bản mới lấy: nói theo hôm nay, mưa lấy điểm gần nhất, sông lấy đoạn lớn nhất", () => {
  const r = rowsAt(full, "2026-12-22T15:00:00Z");
  assert.equal(r.flood.value, "4,9 km² có nước ngập");
  assert.equal(r.flood.from, "Vệ tinh Copernicus, chụp 17/12"); // 22:35 UTC đã sang ngày 17 ở Việt Nam
  assert.equal(r.rain.value, "6 mm trong 24 giờ tới");
  assert.equal(r.river.value, "139 m³/s, sắp tăng");
  assert.equal(r.storm.value, "Không có bão gần Việt Nam");
  assert.equal(r.storm.drawable, false);
});

test("bản lưu cũ không được nói là hôm nay hay 24 giờ tới", () => {
  const r = rowsAt(full, "2027-01-08T02:00:00Z");
  assert.equal(r.rain.value, "6 mm trong 24 giờ từ 21:00 ngày 22/12");
  assert.equal(r.river.value, "139 m³/s ngày 22/12, sắp tăng");
  assert.equal(r.storm.value, "Không có bão lúc 21:07 ngày 22/12");
});

test("nguồn hỏng hoặc chưa tải: ghi chưa có dữ liệu, không để trống như thể an toàn", () => {
  const gone = { layers: full.layers.map((l) => ({ ...l, status: "unavailable", data: null, coverage: null, fetched_at: null })) };
  for (const h of [gone, undefined]) for (const r of hazardRows(h, at, Date.now())) assert.deepEqual([r.value, r.drawable], ["Chưa có dữ liệu", false]);
  const blind = { layers: [{ ...full.layers[0], coverage: fc([]), data: fc([]) }] };
  assert.equal(rowsAt(blind, got).flood.value, "Vệ tinh chưa chụp vùng này");
});

test("vùng chưa thấy: khung trừ vùng đã chụp, lỗ bên trong vẫn là chưa thấy trừ phần lượt khác đã phủ", () => {
  const [frame, hole, ...rest] = unseen(full.layers[0], [100, 4, 120, 25]).features.map((f) => f.geometry.coordinates);
  assert.equal(frame.length, 2);
  assert.deepEqual(hole, [sq(109, 13, 0.5), sq(109, 13, 0.2)]);
  assert.equal(rest.length, 0);
  assert.equal(unseen(undefined, [100, 4, 120, 25]).features[0].geometry.coordinates.length, 1);
});

test("năm ghi công Copernicus là năm của ảnh vệ tinh hoặc của lưu lượng sông, không phải năm đang xem", () => {
  const r = rowsAt(full, "2027-01-08T02:00:00Z");
  assert.deepEqual([r.flood.year, r.river.year, r.rain.year, r.storm.year], ["2026", "2026", undefined, undefined]);
  const blind = { layers: [{ ...full.layers[0], coverage: fc([]), data: fc([]) }] };
  assert.equal(rowsAt(blind, "2027-01-08T02:00:00Z").flood.year, "2026", "chưa chụp vùng này thì lấy năm tải số liệu");
});

test("sông: ngày trống không thành số 0", () => {
  const l = { ...full.layers[3], data: fc([point([109, 13], { name: null, peak_m3s: 5, days: days(null, 5) })]) };
  assert.equal(rivers(l, Date.parse("2026-12-22T15:00:00Z")).points.length, 0);
});
