// Vị trí trung thực (hợp đồng C2): vòng sai số theo `location.uncertainty_m`, nhãn ngoài địa bàn theo
// `location.in_area`, và vẫn chạy đúng với backend cũ chưa gửi hai trường này. Chạy: pnpm test.
import assert from "node:assert/strict";
import { describe, test } from "node:test";
import { incidentFeatures, isOutOfArea, locationHintVi, locationRing, precisionVi } from "@/components/map/geo";
import { inAreaFlag, uncertaintyMetres } from "@/lib/api/guards";
import { fmtMetres } from "@/lib/format";
import { OUT_OF_AREA_VI } from "@/lib/vocab";

/** Tâm xã TỔNG HỢP trong Đắk Lắk (vùng Phú Yên cũ). */
const CENTROID = { lat: 13.05, lon: 109.18 };
const HA_NOI = { lat: 21.0285, lon: 105.8542 };

function loc(over = {}) {
  return {
    ...CENTROID,
    resolution: "xa",
    confidence: 0.5,
    commune: "Hòa Thịnh",
    commune_code: "22276",
    province: "Đắk Lắk",
    old_admin: null,
    ...over,
  };
}

let seq = 0;
function incident(location = {}, over = {}) {
  seq += 1;
  return {
    incident_id: `inc-${seq}`,
    ticket_code: `T${String(seq).padStart(5, "0")}`,
    state: "TRIAGED",
    priority: "P2",
    urgency: 0.5,
    credibility: 0.6,
    actionability: 0.5,
    abstained: false,
    decided_by: "system",
    rule_hits: [],
    rationale_vi: null,
    location: loc(location),
    people_count: 2,
    vulnerable: [],
    hazards: [],
    water_trend: "khong_ro",
    reports: 1,
    independent_sources: 1,
    result_sources: ["rules"],
    assigned_team_id: null,
    first_reported_at: "2025-11-19T08:00:00+07:00",
    last_update_at: "2025-11-19T08:00:00+07:00",
    ...over,
  };
}

/** Bán kính (km) theo vĩ độ của đa giác vòng: nửa chiều cao khung bao × 110,574 km/độ. */
function ringKm(polygon) {
  const lats = polygon.coordinates[0].map(([, lat]) => lat);
  return ((Math.max(...lats) - Math.min(...lats)) / 2) * 110.574;
}

describe("đọc an toàn hai trường mới của hợp đồng C2", () => {
  test("uncertainty_m: chỉ nhận số mét hữu hạn, không âm; backend cũ hoặc sai kiểu thì là null", () => {
    assert.equal(uncertaintyMetres(loc({ uncertainty_m: 4500 })), 4500);
    assert.equal(uncertaintyMetres(loc({ uncertainty_m: 0 })), 0);
    assert.equal(uncertaintyMetres(loc()), null, "backend cũ không gửi trường này");
    for (const bad of [null, "50", Number.NaN, -1, Number.POSITIVE_INFINITY, true, {}]) {
      assert.equal(uncertaintyMetres(loc({ uncertainty_m: bad })), null, `giá trị ${String(bad)}`);
    }
  });

  test("in_area: chỉ nhận đúng true/false; thiếu hoặc sai kiểu là null (chưa biết)", () => {
    assert.equal(inAreaFlag(loc({ in_area: true })), true);
    assert.equal(inAreaFlag(loc({ in_area: false })), false);
    for (const bad of [undefined, null, "false", 0, 1]) {
      assert.equal(inAreaFlag(loc({ in_area: bad })), null, `giá trị ${String(bad)}`);
    }
  });
});

describe("vòng sai số vị trí", () => {
  test("có uncertainty_m thì vẽ đúng bán kính đó, dù nhãn là số nhà hay thôn mà tọa độ vẫn là tâm xã", () => {
    assert.deepEqual(locationRing(loc({ resolution: "so_nha", uncertainty_m: 4500 })), { radiusM: 4500, fromBackend: true });
    assert.deepEqual(locationRing(loc({ resolution: "thon_to", uncertainty_m: 4500 })), { radiusM: 4500, fromBackend: true });
    assert.deepEqual(locationRing(loc({ resolution: "toa_do", uncertainty_m: 50 })), { radiusM: 50, fromBackend: true });
    assert.equal(locationRing(loc({ resolution: "toa_do", uncertainty_m: 0 })), null, "sai số 0 thì không có vòng");
  });

  test("backend cũ (không có uncertainty_m): giữ cách cũ, vòng 1 km cho cấp thôn, 3 km cho cấp xã, không vòng cho tọa độ", () => {
    assert.deepEqual(locationRing(loc({ resolution: "xa" })), { radiusM: 3000, fromBackend: false });
    assert.deepEqual(locationRing(loc({ resolution: "thon_to" })), { radiusM: 1000, fromBackend: false });
    assert.equal(locationRing(loc({ resolution: "toa_do" })), null);
    assert.equal(locationRing(loc({ resolution: "so_nha" })), null);
    assert.deepEqual(locationRing(loc({ resolution: "xa", uncertainty_m: null })), { radiusM: 3000, fromBackend: false });
  });

  test("bán kính quá lớn được chặn trên để đa giác vẫn hợp lệ (không vượt cực, không tràn kinh tuyến)", () => {
    const r = locationRing(loc({ uncertainty_m: 1e9 }));
    assert.equal(r.fromBackend, true);
    assert.ok(r.radiusM <= 100_000, `bán kính ${r.radiusM}`);
  });

  test("bản đồ vẽ vòng theo uncertainty_m; số nhà gắn tâm xã cũng có vòng cỡ xã thay vì không có vòng", () => {
    const { areas } = incidentFeatures([incident({ resolution: "so_nha", uncertainty_m: 4500 })]);
    assert.equal(areas.features.length, 1);
    assert.ok(Math.abs(ringKm(areas.features[0].geometry) - 4.5) < 0.01);
    const gps = incidentFeatures([incident({ resolution: "toa_do", uncertainty_m: 50 })]);
    assert.equal(gps.areas.features.length, 1);
    assert.ok(Math.abs(ringKm(gps.areas.features[0].geometry) - 0.05) < 0.001);
  });

  test("backend cũ: vòng trên bản đồ giữ nguyên bán kính cũ; sự vụ đã đóng không có vòng", () => {
    const { areas } = incidentFeatures([incident({ resolution: "xa" }), incident({ resolution: "toa_do" })]);
    assert.equal(areas.features.length, 1);
    assert.ok(Math.abs(ringKm(areas.features[0].geometry) - 3) < 0.01);
    const closed = incidentFeatures([incident({ uncertainty_m: 4500 }, { state: "RESOLVED" })]);
    assert.equal(closed.areas.features.length, 0);
    assert.equal(closed.points.features[0].properties.radius_m, 0, "chú thích không được nhắc vòng không vẽ");
  });

  test("điểm trên bản đồ mang bán kính, nguồn bán kính và cờ ngoài địa bàn cho chú thích khi rê chuột", () => {
    const [p] = incidentFeatures([incident({ uncertainty_m: 4500, in_area: true })]).points.features;
    assert.equal(p.properties.radius_m, 4500);
    assert.equal(p.properties.radius_known, true);
    assert.equal(p.properties.out_of_area, false);
    const [old] = incidentFeatures([incident({ resolution: "toa_do" })]).points.features;
    assert.equal(old.properties.radius_m, 0);
    assert.equal(old.properties.radius_known, false);
  });

  test("chú thích tiếng Việt: chỉ nêu con số khi backend gửi bán kính, không bịa độ chính xác cho backend cũ", () => {
    assert.deepEqual(locationHintVi({ radius_m: 4500, radius_known: true, out_of_area: false }), [
      "Đây là vị trí ước lượng theo tâm xã",
      "Sai số khoảng 4,5 km (vòng nét đứt)",
    ]);
    assert.deepEqual(locationHintVi({ radius_m: 50, radius_known: true, out_of_area: false }), ["Sai số vị trí khoảng 50 m"]);
    assert.deepEqual(locationHintVi({ radius_m: 3000, radius_known: false, out_of_area: false }), [
      "Vị trí ước lượng (vòng nét đứt)",
    ]);
    assert.deepEqual(locationHintVi({ radius_m: 0, radius_known: false, out_of_area: false }), []);
    assert.deepEqual(locationHintVi({ radius_m: 50, radius_known: true, out_of_area: true }), [
      OUT_OF_AREA_VI,
      "Sai số vị trí khoảng 50 m",
    ]);
  });

  test("nhãn thôn không che điểm tâm xã; điểm của thôn không bị gọi là tâm xã (F08 T050)", () => {
    const at = (over) => incident({ resolution: "thon_to", uncertainty_m: 7118, ...over }).location;
    assert.equal(precisionVi(at({ commune_centre: true, hamlet: "thôn 2" })), "tin nêu thôn 2, điểm mới là tâm xã");
    assert.equal(precisionVi(at({ resolution: "so_nha", commune_centre: true, hamlet: null })), "tin nêu số nhà, điểm mới là tâm xã");
    assert.equal(precisionVi(at({ commune_centre: true, hamlet: null })), "tin nêu tên thôn, điểm mới là tâm xã");
    assert.equal(precisionVi(at({ commune_centre: false, hamlet: "thôn Mỹ Điền", uncertainty_m: 2000 })), "cấp thôn/tổ (ước lượng)");
    assert.equal(precisionVi(at({ resolution: "xa", commune_centre: true })), "cấp xã (ước lượng)");
    const hint = (over) => locationHintVi(incidentFeatures([incident({ resolution: "thon_to", ...over })]).points.features[0].properties);
    assert.deepEqual(hint({ uncertainty_m: 2000, commune_centre: false }), [
      "Đây là điểm của thôn trên bản đồ",
      "Sai số khoảng 2 km (vòng nét đứt)",
    ]);
    assert.equal(hint({ uncertainty_m: 7118, commune_centre: true })[0], "Đây là vị trí ước lượng theo tâm xã");
  });

  test("định dạng khoảng cách kiểu Việt Nam", () => {
    assert.equal(fmtMetres(15), "15 m");
    assert.equal(fmtMetres(50), "50 m");
    assert.equal(fmtMetres(999.6), "1 km");
    assert.equal(fmtMetres(1000), "1 km");
    assert.equal(fmtMetres(4500), "4,5 km");
    assert.equal(fmtMetres(12345), "12,3 km");
  });
});

describe("ngoài địa bàn", () => {
  test("nhãn đúng chữ của hợp đồng C2", () => {
    assert.equal(OUT_OF_AREA_VI, "Ngoài địa bàn — cần xác minh");
  });

  test("backend nói in_area=false thì là ngoài địa bàn; in_area=true thì không", () => {
    assert.equal(isOutOfArea(loc({ in_area: false })), true);
    assert.equal(isOutOfArea(loc({ in_area: true })), false);
    assert.equal(isOutOfArea(loc({ ...HA_NOI, in_area: false })), true);
  });

  test("backend cũ: tọa độ ngoài khung bản đồ (tỉnh + lề) chắc chắn ngoài địa bàn; trong khung thì chưa kết luận", () => {
    assert.equal(isOutOfArea(loc(HA_NOI)), true);
    assert.equal(isOutOfArea(loc()), false);
    assert.equal(isOutOfArea(loc({ lat: null, lon: null, resolution: "khong_ro" })), false);
  });
});
