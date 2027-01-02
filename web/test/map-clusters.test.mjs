// Gom cụm sự vụ trên bản đồ và nhận biết P1 không cần màu. Chạy: pnpm test (node --test, không cần máy chủ web).
// Biểu thức kiểu vẽ được chạy bằng chính bộ đánh giá của MapLibre (gói style-spec đi kèm maplibre-gl),
// nên kiểm thử thấy đúng cách bản đồ gom nhóm, tô màu và đặt nhãn, không cần trình duyệt.
import assert from "node:assert/strict";
import { readFileSync, realpathSync } from "node:fs";
import { createRequire } from "node:module";
import { describe, test } from "node:test";
import { fileURLToPath } from "node:url";
import { MAP_COLORS, MARKER_RANK, clusterDiameter, incidentFeatures, rankColor, selectedFeature } from "@/components/map/geo";
import {
  CLICKABLE_LAYERS,
  INCIDENT_CLUSTER,
  INCIDENT_SOURCE,
  P1_TAG_IMAGE,
  SELECTED_SOURCE,
  SELECT_MIN_ZOOM,
  SELECT_RING_RADIUS,
  clusterClickAction,
  clusterSummaryVi,
  incidentLayers,
  orderSpot,
  parseClusterImage,
  sameSpot,
} from "@/components/map/incident-layers";
import { MAP_MAX_ZOOM } from "@/lib/config";

const fromMaplibre = createRequire(
  realpathSync(fileURLToPath(new URL("../node_modules/maplibre-gl/package.json", import.meta.url))),
);
const spec = fromMaplibre("@maplibre/maplibre-gl-style-spec");

const CENTROID = [109.18, 13.05];
let seq = 0;
/** Sự vụ TỔNG HỢP tối thiểu theo `incident_view` của backend. */
function incident(over = {}) {
  seq += 1;
  const { location, ...rest } = over;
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
    location: {
      lat: CENTROID[1],
      lon: CENTROID[0],
      resolution: "xa",
      confidence: 0.5,
      commune: "Hòa Thịnh",
      commune_code: "22276",
      province: "Đắk Lắk",
      old_admin: null,
      ...location,
    },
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
    ...rest,
  };
}

function expression(value, rootKey, propertySpec) {
  const r = propertySpec
    ? spec.createPropertyExpression(value, rootKey, propertySpec)
    : spec.createExpression(value, rootKey);
  assert.equal(r.result, "success", `${rootKey}: ${JSON.stringify(r.value)}`);
  return r.value;
}

/** Gom một nhóm đúng như worker của MapLibre làm với `clusterProperties` (map từng điểm rồi reduce). */
function cluster(points) {
  const props = INCIDENT_CLUSTER.clusterProperties;
  const keys = Object.keys(props);
  const map = {};
  const reduce = {};
  for (const k of keys) {
    const [op, m] = props[k];
    map[k] = expression(m, `clusterProperties.${k}[1]`);
    reduce[k] = expression(typeof op === "string" ? [op, ["accumulated"], ["get", k]] : op, `clusterProperties.${k}[0]`);
  }
  let acc = null;
  for (const p of points) {
    const mapped = Object.fromEntries(keys.map((k) => [k, map[k].evaluate({ zoom: 0 }, { properties: p.properties })]));
    if (!acc) {
      acc = mapped;
      continue;
    }
    for (const k of keys) acc[k] = reduce[k].evaluate({ zoom: 0, accumulated: acc[k] }, { properties: mapped });
  }
  return { type: "Point", properties: { ...acc, cluster: true, cluster_id: 1, point_count: points.length } };
}

const layer = (id) => {
  const l = incidentLayers().find((x) => x.id === id);
  assert.ok(l, `thiếu lớp ${id}`);
  return l;
};
function layout(id, name, feature) {
  const l = layer(id);
  const prop = spec.latest[`layout_${l.type}`][name];
  const value = l.layout[name];
  const e = expression(value, `layers.${id}.layout.${name}`, prop);
  return e.evaluate({ zoom: 12 }, feature);
}
function passes(id, feature) {
  const f = spec.featureFilter(layer(id).filter, `layers.${id}.filter`);
  return f.filter({ zoom: 12 }, { type: 1, ...feature });
}
const points = (incidents) => incidentFeatures(incidents).points.features;
const TAG_LAYER = "inc-p1-tag";
const CLUSTER_LAYER = "inc-clusters";
const POINT_LAYER = "inc-points";

describe("gom cụm sự vụ trên bản đồ", () => {
  test("mỗi sự vụ là một điểm riêng, kể cả 9 sự vụ trùng tâm xã (không mất sự vụ nào trước khi gom)", () => {
    const stack = Array.from({ length: 9 }, () => incident());
    const features = points(stack);
    assert.equal(features.length, 9);
    assert.equal(new Set(features.map((f) => f.properties.id)).size, 9);
  });

  test("vòng bất định trùng nhau chỉ vẽ một lần (không đậm dần theo số sự vụ), màu theo mức cao nhất còn mở", () => {
    const stack = [
      incident({ priority: "P3" }),
      incident({ priority: "P1" }),
      incident({ priority: "P2" }),
      incident({ priority: "CHO_NGUOI_DUYET" }),
    ];
    const { areas } = incidentFeatures(stack);
    assert.equal(areas.features.length, 1);
    assert.equal(areas.features[0].properties.color, MAP_COLORS.P1);
    const mixed = incidentFeatures([incident(), incident({ location: { resolution: "thon_to" } })]);
    assert.equal(mixed.areas.features.length, 2, "khác bán kính thì vẫn là hai vòng");
  });

  test("ở mức phóng to tối đa, sự vụ trùng tọa độ vẫn là một nhóm (bấm ra danh sách), không chồng lên nhau", () => {
    assert.equal(INCIDENT_CLUSTER.cluster, true);
    assert.equal(INCIDENT_CLUSTER.clusterMaxZoom, MAP_MAX_ZOOM);
    // Nguồn GeoJSON mặc định cắt ô tới z18: clusterMaxZoom phải nhỏ hơn để còn gom ở mức tối đa của bản đồ.
    assert.ok(INCIDENT_CLUSTER.clusterMaxZoom < 18);
    assert.ok(INCIDENT_CLUSTER.clusterRadius >= clusterDiameter(999), "bán kính gom phải lớn hơn dấu nhóm để các dấu không đè nhau");
  });

  test("hạng vẽ theo thứ tự hàng đợi P1 → chờ người duyệt → P2 → P3 → chưa xếp; sự vụ đã đóng luôn thấp nhất", () => {
    const order = ["P1", "CHO_NGUOI_DUYET", "P2", "P3", null].map((priority) => incident({ priority }));
    const ranks = points(order).map((f) => f.properties.rank);
    assert.deepEqual([...ranks].sort((a, b) => b - a), ranks);
    assert.equal(new Set(ranks).size, ranks.length);
    const [closed] = points([incident({ priority: "P1", state: "RESOLVED" })]);
    assert.equal(closed.properties.key, "closed");
    assert.ok(closed.properties.rank < Math.min(...ranks));
  });

  test("nhóm lấy màu của mức cao nhất còn mở và đếm đúng từng mức; P1 đã đóng không làm đỏ cả nhóm", () => {
    const c = cluster(
      points([
        incident({ priority: "P2" }),
        incident({ priority: "P1", state: "RESOLVED" }),
        incident({ priority: "P3" }),
        incident({ priority: "CHO_NGUOI_DUYET" }),
        incident({ priority: null }),
        incident({ priority: "P2" }),
      ]),
    );
    assert.equal(c.properties.top, MARKER_RANK.CHO_NGUOI_DUYET);
    assert.equal(rankColor(c.properties.top), MAP_COLORS.CHO_NGUOI_DUYET);
    assert.deepEqual(
      [c.properties.n_P1, c.properties.n_CHO_NGUOI_DUYET, c.properties.n_P2, c.properties.n_P3, c.properties.n_none, c.properties.n_closed],
      [0, 1, 2, 1, 1, 1],
    );
    const image = layout(CLUSTER_LAYER, "icon-image", c);
    assert.deepEqual(parseClusterImage(image.name), { count: 6, top: MARKER_RANK.CHO_NGUOI_DUYET });
    assert.equal(rankColor(cluster(points([incident({ priority: "P1" }), incident({ priority: "P3" })])).properties.top), MAP_COLORS.P1);
  });

  test("ảnh nhóm: chỉ nhận đúng mã do lớp nhóm sinh ra", () => {
    assert.deepEqual(parseClusterImage("cluster:9:5"), { count: 9, top: 5 });
    assert.equal(parseClusterImage("team-ready"), null);
    assert.equal(parseClusterImage("cluster:abc:5"), null);
    assert.equal(parseClusterImage("cluster:9:9"), null);
    assert.equal(parseClusterImage("cluster:0:5"), null);
  });

  test("P1 nhận biết được không cần màu: nhãn chữ P1 trên chấm đơn và trên nhóm có P1 còn mở", () => {
    const [p1, closedP1, p2] = points([
      incident({ priority: "P1" }),
      incident({ priority: "P1", state: "RESOLVED" }),
      incident({ priority: "P2" }),
    ]);
    assert.equal(layer(TAG_LAYER).layout["icon-image"], P1_TAG_IMAGE);
    assert.equal(passes(TAG_LAYER, p1), true);
    assert.equal(passes(TAG_LAYER, closedP1), false);
    assert.equal(passes(TAG_LAYER, p2), false);
    assert.equal(passes(TAG_LAYER, cluster([p2, p1])), true);
    assert.equal(passes(TAG_LAYER, cluster([p2, closedP1])), false);
    // Nhãn nằm chéo lên góc phải của dấu, lớn dần theo cỡ dấu, nên không che tâm dấu.
    for (const people of [1, 4, 30, 100]) {
      const [x, y] = layout(TAG_LAYER, "icon-offset", { properties: { ...p1.properties, people } });
      assert.ok(x > 0 && y < 0, `offset ${x},${y}`);
    }
    const [sx] = layout(TAG_LAYER, "icon-offset", cluster([p1, p2]));
    const [lx] = layout(TAG_LAYER, "icon-offset", cluster(Array.from({ length: 120 }, () => p1)));
    assert.ok(lx > sx);
    // Nhãn nằm ngay góc dấu nhóm, nơi vòng chọn đi qua: phải vẽ trên cùng để vòng chọn không cắt mất chữ "P1".
    assert.equal(incidentLayers().at(-1).id, TAG_LAYER);
  });

  test("chấm đơn và nhóm tách lớp; bấm được cả chấm, nhóm và nhãn P1", () => {
    const [p] = points([incident()]);
    const c = cluster(points([incident(), incident()]));
    assert.equal(passes(POINT_LAYER, p), true);
    assert.equal(passes(POINT_LAYER, c), false);
    assert.equal(passes(CLUSTER_LAYER, c), true);
    assert.equal(passes(CLUSTER_LAYER, p), false);
    assert.deepEqual([...CLICKABLE_LAYERS].sort(), [CLUSTER_LAYER, TAG_LAYER, POINT_LAYER].sort());
  });

  test("kiểu lớp sự vụ hợp lệ theo đặc tả MapLibre và không cần phông chữ (chạy cả khi chưa có basemaps-assets)", () => {
    const empty = { type: "FeatureCollection", features: [] };
    const style = {
      version: 8,
      sources: {
        [INCIDENT_SOURCE]: { type: "geojson", data: empty, ...INCIDENT_CLUSTER },
        [SELECTED_SOURCE]: { type: "geojson", data: empty },
      },
      layers: incidentLayers(),
    };
    assert.deepEqual(spec.validateStyleMin(style).map((e) => e.message), []);
    for (const l of style.layers) assert.equal(l.layout?.["text-field"], undefined, `${l.id} không được cần glyph`);
  });

  test("vòng chọn bao trọn cả dấu nhóm lớn nhất", () => {
    assert.ok(SELECT_RING_RADIUS > clusterDiameter(999) / 2);
    assert.ok(clusterDiameter(1) <= clusterDiameter(10) && clusterDiameter(10) <= clusterDiameter(100));
  });
});

describe("bấm vào nhóm", () => {
  const A = [109.18, 13.05];
  const near = [109.181, 13.05]; // cách khoảng 108 m

  test("các sự vụ ở chỗ khác nhau: phóng tới mức tách nhóm", () => {
    assert.deepEqual(clusterClickAction({ leaves: [A, near], expansionZoom: 13, zoom: 10, maxZoom: MAP_MAX_ZOOM }), {
      kind: "zoom",
      zoom: 13,
    });
  });

  test("trùng tọa độ: mở danh sách ngay, không phóng to vô ích", () => {
    assert.deepEqual(clusterClickAction({ leaves: [A, A, [...A]], expansionZoom: 18, zoom: 9, maxZoom: MAP_MAX_ZOOM }), {
      kind: "list",
      samePlace: true,
    });
  });

  test("đã ở mức tối đa hoặc chỉ tách được quá mức tối đa: mở danh sách", () => {
    assert.deepEqual(clusterClickAction({ leaves: [A, near], expansionZoom: 18, zoom: 12, maxZoom: MAP_MAX_ZOOM }), {
      kind: "list",
      samePlace: false,
    });
    assert.deepEqual(clusterClickAction({ leaves: [A, near], expansionZoom: 18, zoom: MAP_MAX_ZOOM, maxZoom: MAP_MAX_ZOOM }), {
      kind: "list",
      samePlace: false,
    });
  });

  test("sameSpot: lệch dưới khoảng 1 m coi là cùng một điểm", () => {
    assert.equal(sameSpot([A, [A[0] + 0.000004, A[1] - 0.000004]]), true);
    assert.equal(sameSpot([A, near]), false);
    assert.equal(sameSpot([A]), true);
  });
});

describe("danh sách sự vụ tại một điểm", () => {
  test("P1 trước, rồi chờ người duyệt, P2, P3, chưa xếp, đã đóng cuối; cùng mức thì khẩn hơn lên trước; bỏ mã không còn", () => {
    const list = [
      incident({ priority: "P3", urgency: 0.2 }),
      incident({ priority: "P1", state: "RESOLVED" }),
      incident({ priority: "P2", urgency: 0.4 }),
      incident({ priority: null, urgency: null }),
      incident({ priority: "P2", urgency: 0.7 }),
      incident({ priority: "CHO_NGUOI_DUYET" }),
      incident({ priority: "P1", urgency: 0.9 }),
    ];
    const ids = [...list.map((i) => i.incident_id), "da-bi-xoa"];
    const ordered = orderSpot(ids, list).map((i) => [i.priority, i.state === "RESOLVED" ? "dong" : "mo", i.urgency]);
    assert.deepEqual(ordered, [
      ["P1", "mo", 0.9],
      ["CHO_NGUOI_DUYET", "mo", 0.5],
      ["P2", "mo", 0.7],
      ["P2", "mo", 0.4],
      ["P3", "mo", 0.2],
      [null, "mo", null],
      ["P1", "dong", 0.5],
    ]);
  });

  test("tóm tắt nhóm bằng tiếng Việt có dấu, bỏ mức không có", () => {
    assert.equal(
      clusterSummaryVi({ point_count: 9, n_P1: 2, n_CHO_NGUOI_DUYET: 1, n_P2: 3, n_P3: 2, n_none: 0, n_closed: 1 }),
      "9 sự vụ · 2 P1 · 1 chờ người duyệt · 3 P2 · 2 P3 · 1 đã đóng",
    );
    assert.equal(clusterSummaryVi({ point_count: 2, n_P1: 0, n_CHO_NGUOI_DUYET: 0, n_P2: 0, n_P3: 0, n_none: 2, n_closed: 0 }), "2 sự vụ · 2 chưa xếp mức");
  });

  test("vòng chọn đặt đúng sự vụ đang chọn, kể cả khi nó đang nằm trong nhóm", () => {
    const a = incident();
    const b = incident({ location: { lat: 13.1, lon: 109.2 } });
    const noLoc = incident({ location: { lat: null, lon: null, resolution: "khong_ro" } });
    const all = [a, b, noLoc];
    assert.deepEqual(selectedFeature(all, b.incident_id).features.map((f) => f.geometry.coordinates), [[109.2, 13.1]]);
    assert.equal(selectedFeature(all, null).features.length, 0);
    assert.equal(selectedFeature(all, noLoc.incident_id).features.length, 0);
    assert.equal(selectedFeature(all, "khong-co").features.length, 0);
  });
});

describe("vòng chọn và nhóm", () => {
  // Vòng chọn đánh dấu tọa độ thật của sự vụ, không phải vị trí dấu nhóm (dấu nhóm nằm ở trọng tâm các thành viên).
  // Chọn một sự vụ thì bản đồ phóng tới ít nhất SELECT_MIN_ZOOM; ở mức đó bán kính gom cụm trên mặt đất phải nhỏ hơn
  // khoảng cách giữa hai tâm xã gần nhau nhất, để sự vụ cấp xã đang chọn không bị gộp với xã bên cạnh và vòng chọn
  // trùng với dấu của nó.
  const metresPerPx = (zoom, lat) => (40075016.686 * Math.cos((lat * Math.PI) / 180)) / (512 * 2 ** zoom);
  const distM = ([lat1, lon1], [lat2, lon2]) => {
    const la = (((lat1 + lat2) / 2) * Math.PI) / 180;
    return 6371000 * Math.hypot((((lon2 - lon1) * Math.PI) / 180) * Math.cos(la), ((lat2 - lat1) * Math.PI) / 180);
  };

  test("ở mức phóng khi chọn, hai tâm xã gần nhau nhất của dữ liệu tham chiếu không bị gom chung", () => {
    const csv = readFileSync(new URL("../../data/reference/admin_aliases.csv", import.meta.url), "utf8").trim().split(/\r?\n/);
    const head = csv[0].split(",");
    const iLat = head.indexOf("new_lat");
    const iLon = head.indexOf("new_lon");
    assert.ok(iLat > 0 && iLon > 0, "admin_aliases.csv phải có new_lat, new_lon");
    // Cột tọa độ nằm sau các ô có dấu phẩy trong ngoặc kép, nên đếm từ cuối dòng.
    const fromEnd = (cells, i) => Number(cells[cells.length - (head.length - i)]);
    const centroids = [
      ...new Set(
        csv.slice(1).map((line) => {
          const cells = line.split(",");
          return `${fromEnd(cells, iLat)},${fromEnd(cells, iLon)}`;
        }),
      ),
    ].map((k) => k.split(",").map(Number));
    assert.ok(centroids.length >= 2);
    let nearest = Infinity;
    for (let i = 0; i < centroids.length; i++)
      for (let j = i + 1; j < centroids.length; j++) nearest = Math.min(nearest, distM(centroids[i], centroids[j]));
    const clusterM = INCIDENT_CLUSTER.clusterRadius * metresPerPx(SELECT_MIN_ZOOM, 13);
    assert.ok(clusterM < nearest, `gom ${Math.round(clusterM)} m ≥ tâm xã gần nhất ${Math.round(nearest)} m`);
  });
});
