// Nối mực nước của sa bàn với vùng ngập trong dữ liệu tham chiếu (F40): điểm nhấn nằm trong đa giác nào thì lấy lớp độ sâu của đa giác đó.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { describe, test } from "node:test";
import { DEPTH_CLASS_WATER_M, floodLinkTextVi, linkFlood } from "@/components/map3d/flood-link";
import { MAX_WATER_M } from "@/components/map3d/hazard";

const square = (x0, y0, x1, y1) => [[[x0, y0], [x1, y0], [x1, y1], [x0, y1], [x0, y0]]];
const zone = (id, depth_class, coordinates, type = "Polygon", source = "minh_hoa_tong_hop") => ({
  type: "Feature",
  properties: { zone_id: id, source, depth_class },
  geometry: { type, coordinates },
});

describe("DEPTH_CLASS_WATER_M", () => {
  test("bốn lớp của dữ liệu tham chiếu, tăng dần và nằm trong thang thanh trượt", () => {
    assert.deepEqual(DEPTH_CLASS_WATER_M, { duoi_0_5m: 0.3, "0_5_1m": 0.8, "1_2m": 1.5, tren_2m: 2.5 });
    const v = Object.values(DEPTH_CLASS_WATER_M);
    assert.deepEqual([...v].sort((a, b) => a - b), v);
    assert.ok(v.every((m) => m > 0 && m <= MAX_WATER_M));
  });
});

describe("linkFlood", () => {
  const zones = { features: [zone("A", "1_2m", square(109, 13, 109.1, 13.1)), zone("B", "tren_2m", square(109.2, 13, 109.3, 13.1))] };

  test("không có dữ liệu vùng ngập thì không kết luận gì (null), để thanh trượt nguyên như cũ", () => {
    assert.equal(linkFlood([109.05, 13.05], null), null);
    assert.equal(linkFlood([109.05, 13.05], undefined), null);
    assert.equal(linkFlood([109.05, 13.05], { features: [] }), null);
  });

  test("điểm nằm trong đa giác: lấy mã vùng, lớp và mực nước quy đổi", () => {
    const r = linkFlood([109.05, 13.05], zones);
    assert.equal(r.status, "trong_vung");
    assert.equal(r.zoneId, "A");
    assert.equal(r.depthClass, "1_2m");
    assert.equal(r.waterM, 1.5);
    assert.equal(r.synthetic, true);
    assert.equal(linkFlood([109.25, 13.05], zones).waterM, 2.5);
  });

  test("điểm ngoài mọi đa giác: ngoài vùng", () => {
    assert.deepEqual(linkFlood([109.15, 13.05], zones), { status: "ngoai_vung" });
    assert.deepEqual(linkFlood([108, 12], zones), { status: "ngoai_vung" });
  });

  test("lỗ trong đa giác không tính là ngập; MultiPolygon xét từng mảnh", () => {
    const hole = [...square(109, 13, 109.3, 13.3), [[109.1, 13.1], [109.2, 13.1], [109.2, 13.2], [109.1, 13.2], [109.1, 13.1]]];
    const z = { features: [zone("H", "0_5_1m", hole)] };
    assert.equal(linkFlood([109.15, 13.15], z).status, "ngoai_vung");
    assert.equal(linkFlood([109.05, 13.05], z).waterM, 0.8);
    const multi = { features: [zone("M", "duoi_0_5m", [square(109, 13, 109.1, 13.1), square(110, 13, 110.1, 13.1)], "MultiPolygon")] };
    assert.equal(linkFlood([110.05, 13.05], multi).waterM, 0.3);
    assert.equal(linkFlood([109.5, 13.05], multi).status, "ngoai_vung");
  });

  test("hai vùng chồng nhau thì lấy vùng sâu hơn (an toàn hơn khi cảnh báo)", () => {
    const z = { features: [zone("nong", "duoi_0_5m", square(109, 13, 109.2, 13.2)), zone("sau", "tren_2m", square(109.05, 13.05, 109.15, 13.15))] };
    const r = linkFlood([109.1, 13.1], z);
    assert.equal(r.zoneId, "sau");
    assert.equal(r.waterM, 2.5);
  });

  test("lớp độ sâu lạ (dữ liệu thật đổi tên lớp) vẫn nhận ra vùng nhưng không tự đặt mực nước", () => {
    const r = linkFlood([109.05, 13.05], { features: [zone("X", "lop_moi", square(109, 13, 109.1, 13.1))] });
    assert.equal(r.status, "trong_vung");
    assert.equal(r.waterM, null);
  });

  test("nguồn không phải tổng hợp thì không gắn nhãn tổng hợp", () => {
    const r = linkFlood([109.05, 13.05], { features: [zone("E", "1_2m", square(109, 13, 109.1, 13.1), "Polygon", "copernicus_ems")] });
    assert.equal(r.synthetic, false);
    assert.equal(r.source, "copernicus_ems");
  });

  test("tọa độ hỏng (NaN, thiếu hình) không làm sập", () => {
    assert.deepEqual(linkFlood([Number.NaN, 13], zones), { status: "ngoai_vung" });
    const bad = { features: [{ properties: { zone_id: "?", source: "s", depth_class: "1_2m" }, geometry: null }, zone("A", "1_2m", square(109, 13, 109.1, 13.1))] };
    assert.equal(linkFlood([109.05, 13.05], bad).zoneId, "A");
  });
});

describe("floodLinkTextVi", () => {
  const zones = { features: [zone("S1-FZ-03", "1_2m", square(109, 13, 109.1, 13.1))] };
  const inside = linkFlood([109.05, 13.05], zones);

  test("không có dữ liệu thì không nói gì", () => {
    assert.equal(floodLinkTextVi(null, 0), "");
  });

  test("trong vùng tổng hợp: nêu mã vùng, lớp, mực nước và nhãn minh họa", () => {
    const t = floodLinkTextVi(inside, 1.5);
    assert.match(t, /tổng hợp/);
    assert.match(t, /S1-FZ-03/);
    assert.match(t, /1 đến 2 m/);
    assert.match(t, /1,5 m/);
    assert.match(t, /không phải số đo thật/);
    assert.doesNotMatch(t, /chỉnh tay/);
  });

  test("người dùng kéo thanh trượt khác gợi ý thì nói rõ đã chỉnh tay", () => {
    assert.match(floodLinkTextVi(inside, 3), /chỉnh tay.*3,0 m/);
  });

  test("ngoài vùng: nói mực nước để 0 và có thể kéo tay", () => {
    const t = floodLinkTextVi({ status: "ngoai_vung" }, 0);
    assert.match(t, /ngoài/);
    assert.match(t, /0 m/);
  });

  test("lớp lạ: nói chưa biết độ sâu, không bịa số", () => {
    const t = floodLinkTextVi({ status: "trong_vung", zoneId: "X", depthClass: "lop_moi", waterM: null, source: "s", synthetic: false }, 0);
    assert.match(t, /chưa biết độ sâu/);
  });
});

describe("dữ liệu thật trong data/reference/flood_zones.geojson", () => {
  const raw = JSON.parse(readFileSync(new URL("../../data/reference/flood_zones.geojson", import.meta.url), "utf8"));

  test("mọi lớp độ sâu trong tệp đều có mực nước quy đổi (không lớp nào bị bỏ sót)", () => {
    for (const f of raw.features) assert.ok(f.properties.depth_class in DEPTH_CLASS_WATER_M, f.properties.depth_class);
  });

  test("tâm mỗi đa giác nằm trong vùng ngập và mực nước không nông hơn lớp của chính nó", () => {
    for (const f of raw.features) {
      const ring = f.geometry.coordinates[0];
      const n = ring.length - 1;
      const c = [ring.slice(0, n).reduce((s, p) => s + p[0], 0) / n, ring.slice(0, n).reduce((s, p) => s + p[1], 0) / n];
      const r = linkFlood(c, raw);
      assert.equal(r.status, "trong_vung", f.properties.zone_id);
      assert.ok(r.waterM >= DEPTH_CLASS_WATER_M[f.properties.depth_class], f.properties.zone_id);
    }
  });

  test("một điểm giữa biển ngoài khơi không nằm trong vùng ngập nào", () => {
    assert.equal(linkFlood([110.5, 13], raw).status, "ngoai_vung");
  });
});
