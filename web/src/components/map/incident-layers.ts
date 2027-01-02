/**
 * Lớp sự vụ trên bản đồ: nguồn GeoJSON gom cụm, kiểu vẽ, và việc gì xảy ra khi bấm vào một nhóm.
 *
 * Nhiều sự vụ chỉ có tọa độ tâm xã hoặc tâm thôn nên trùng nhau (S1: 49 sự vụ trên 15 điểm, có điểm 9 sự vụ).
 * Nguồn gom chúng thành một dấu có số đếm, tô theo mức cao nhất còn mở bên trong. Bấm để phóng to; nếu trùng tọa
 * độ hoặc đã ở mức tối đa thì mở danh sách để chọn từng sự vụ. Mọi nhãn trên dấu là ảnh vẽ bằng canvas (xem
 * `geo.ts`), nên chạy được cả khi chưa có phông glyph của nền bản đồ.
 */
import type { ExpressionSpecification, FilterSpecification, LayerSpecification } from "maplibre-gl";
import type { IncidentView } from "@/lib/api/types";
import { MAP_MAX_ZOOM } from "@/lib/config";
import { MAP_COLORS, MARKER_KEYS, MARKER_RANK, PIN_BASE_RADIUS, type MarkerKey, clusterDiameter, markerKey } from "./geo";

export const INCIDENT_SOURCE = "incidents";
export const SELECTED_SOURCE = "selected";
/** Điểm đang được rê chuột ở hàng đợi hoặc trên bản đồ (Bàn trực). */
export const HOVER_SOURCE = "hovered";
export const P1_TAG_IMAGE = "p1-tag";
const CLUSTER_IMAGE = "cluster:";

/** Lớp bấm được, lớp trên cùng trước (thứ tự của `queryRenderedFeatures`). */
export const CLICKABLE_LAYERS = ["inc-p1-tag", "inc-clusters", "inc-points"];
/** Như trên, cộng chấm đang chọn đã tách khỏi cụm (chỉ có khi `detachSelected`). */
export const CLICKABLE_LAYERS_DETACHED = ["inc-selected-tag", "inc-selected-dot", ...CLICKABLE_LAYERS];

/**
 * Bán kính vòng chọn (px): bao trọn cả dấu nhóm lớn nhất. Vòng đặt ở tọa độ thật của sự vụ, còn dấu nhóm nằm ở
 * trọng tâm các thành viên, nên vòng chỉ trùng dấu nhóm khi các thành viên cùng tọa độ (sự vụ cùng tâm xã/thôn).
 */
export const SELECT_RING_RADIUS = 21;

/**
 * Chọn một sự vụ thì bản đồ phóng tới ít nhất mức này. Ở đây bán kính gom cụm khoảng 1,6 km trên mặt đất, nhỏ hơn
 * khoảng cách giữa hai tâm xã gần nhau nhất (test/map-clusters.test.mjs), nên sự vụ đang chọn không bị gộp với xã
 * bên cạnh. Thu nhỏ tiếp thì các xã gộp lại và vòng chọn có thể nằm lệch khỏi dấu nhóm: vòng vẫn chỉ tọa độ thật.
 */
export const SELECT_MIN_ZOOM = 11;

const countKey = (k: MarkerKey) => `n_${k}`;

/** Tùy chọn gom cụm của nguồn `incidents` (trải vào `addSource`). */
export const INCIDENT_CLUSTER = {
  cluster: true,
  // Lớn hơn đường kính dấu nhóm lớn nhất để hai dấu không đè lên nhau.
  clusterRadius: 44,
  // Gom tới tận mức phóng to tối đa: sự vụ trùng tọa độ luôn là một dấu có số đếm, không bao giờ chồng khuất nhau.
  clusterMaxZoom: MAP_MAX_ZOOM,
  clusterProperties: {
    top: ["max", ["get", "rank"]],
    ...Object.fromEntries(MARKER_KEYS.map((k) => [countKey(k), ["+", ["case", ["==", ["get", "key"], k], 1, 0]]])),
  } as Record<string, [string, unknown]>,
};

/** Bán kính hình đơn theo số người đã biết: [số người, px]. */
const DOT_STOPS: [number, number][] = [
  [1, 7],
  [4, 8],
  [10, 10],
  [30, 13],
  [100, 16],
];
const byPeople = (out: (r: number) => unknown) =>
  ["interpolate", ["linear"], ["get", "people"], ...DOT_STOPS.flatMap(([n, r]) => [n, out(r)])] as ExpressionSpecification;
const DOT_RADIUS = byPeople((r) => r);
/** Viền mực ngoài cùng: hình màu sáng (chờ duyệt, P2) vẫn có ranh rõ trên nền sáng. */
const HALO = 1.25;

export const PIN_IMAGE = "pin:";
/** Ảnh theo mức và tình trạng giao đội, ví dụ `pin:P1:0`. Hình khác nhau theo mức nên không cần phân biệt màu. */
const PIN_LAYOUT = {
  "icon-image": ["concat", PIN_IMAGE, ["get", "key"], ":", ["case", ["get", "assigned"], "1", "0"]] as ExpressionSpecification,
  "icon-size": byPeople((r) => r / PIN_BASE_RADIUS),
  "icon-allow-overlap": true,
  "icon-ignore-placement": true,
};

/** Nhãn P1 đặt chéo lên góc phải, mép dưới trái chạm mép dấu: không che tâm dấu, lớn dần theo cỡ dấu. */
const tagOffset = (outerRadius: number): ExpressionSpecification => {
  const d = Math.round(outerRadius * 0.6 * 2) / 2;
  return ["literal", [d, -d]];
};
const TAG_OFFSET = [
  "case",
  ["has", "point_count"],
  [
    "step",
    ["get", "point_count"],
    tagOffset(clusterDiameter(1) / 2 + 1),
    10,
    tagOffset(clusterDiameter(10) / 2 + 1),
    100,
    tagOffset(clusterDiameter(100) / 2 + 1),
  ],
  byPeople((r) => tagOffset(r + 1.5 + HALO)),
] as ExpressionSpecification;

const SINGLE: FilterSpecification = ["!", ["has", "point_count"]];
const CLOSED_FADE = (closed: number) => ["case", ["get", "closed"], closed, 1] as ExpressionSpecification;

/**
 * Các lớp sự vụ, từ dưới lên: hình đơn theo mức, dấu nhóm, vòng chọn, nhãn P1.
 *
 * `detachSelected` (Bàn trực, H-05): sự vụ đang chọn đã bị lấy khỏi nguồn gom cụm và nằm trong `SELECTED_SOURCE` với
 * đủ thuộc tính, nên nó được vẽ thành chấm riêng có viền kem sát chấm, không bao giờ đè lên một dấu nhóm. Thêm vòng
 * sáng của điểm đang được rê chuột (`HOVER_SOURCE`).
 */
export function incidentLayers({ detachSelected = false }: { detachSelected?: boolean } = {}): LayerSpecification[] {
  const ringRadius = detachSelected ? (["+", DOT_RADIUS, 8] as ExpressionSpecification) : SELECT_RING_RADIUS;
  const detached: LayerSpecification[] = detachSelected
    ? [
        {
          id: "inc-hover",
          type: "circle",
          source: HOVER_SOURCE,
          paint: {
            "circle-color": "transparent",
            "circle-radius": ["+", DOT_RADIUS, 7] as ExpressionSpecification,
            "circle-stroke-color": MAP_COLORS.cream,
            "circle-stroke-width": 1.5,
            "circle-stroke-opacity": 0.7,
          },
        },
        {
          id: "inc-selected-dot",
          type: "symbol",
          source: SELECTED_SOURCE,
          layout: PIN_LAYOUT,
        },
      ]
    : [];
  return [
    {
      id: "inc-points",
      type: "symbol",
      source: INCIDENT_SOURCE,
      filter: SINGLE,
      layout: { ...PIN_LAYOUT, "symbol-sort-key": ["get", "rank"] },
      paint: { "icon-opacity": CLOSED_FADE(0.4) },
    },
    {
      id: "inc-clusters",
      type: "symbol",
      source: INCIDENT_SOURCE,
      filter: ["has", "point_count"],
      layout: {
        "icon-image": ["concat", CLUSTER_IMAGE, ["get", "point_count"], ":", ["get", "top"]],
        "icon-allow-overlap": true,
        "icon-ignore-placement": true,
        "symbol-sort-key": ["get", "top"],
      },
    },
    {
      id: "inc-selected-halo",
      type: "circle",
      source: SELECTED_SOURCE,
      paint: {
        "circle-color": "transparent",
        "circle-radius": ringRadius,
        "circle-stroke-color": MAP_COLORS.cream,
        "circle-stroke-width": detachSelected ? 2.5 : 5,
      },
    },
    {
      id: "inc-selected",
      type: "circle",
      source: SELECTED_SOURCE,
      paint: {
        "circle-color": "transparent",
        "circle-radius": detachSelected ? (["+", DOT_RADIUS, 9.25] as ExpressionSpecification) : SELECT_RING_RADIUS + 1.25,
        "circle-stroke-color": MAP_COLORS.ink,
        "circle-stroke-width": detachSelected ? 1.5 : 2.5,
      },
    },
    ...detached,
    {
      id: "inc-p1-tag",
      type: "symbol",
      source: INCIDENT_SOURCE,
      // Chấm đơn P1 còn mở, hoặc nhóm có ít nhất một P1 còn mở (hạng cao nhất là P1). Vẽ trên cùng, trên cả vòng
      // chọn, để chữ "P1" không bao giờ bị che.
      filter: ["==", ["coalesce", ["get", "top"], ["get", "rank"]], MARKER_RANK.P1],
      layout: {
        "icon-image": P1_TAG_IMAGE,
        "icon-anchor": "bottom-left",
        "icon-offset": TAG_OFFSET,
        "icon-allow-overlap": true,
        "icon-ignore-placement": true,
      },
    },
    ...(detachSelected
      ? ([
          {
            id: "inc-selected-tag",
            type: "symbol",
            source: SELECTED_SOURCE,
            filter: ["==", ["get", "rank"], MARKER_RANK.P1],
            layout: {
              "icon-image": P1_TAG_IMAGE,
              "icon-anchor": "bottom-left",
              "icon-offset": TAG_OFFSET,
              "icon-allow-overlap": true,
              "icon-ignore-placement": true,
            },
          },
        ] satisfies LayerSpecification[])
      : []),
  ];
}

/** Đọc mã ảnh do lớp `inc-points` sinh ra (`pin:<mức>:<đã giao đội>`); mã khác trả null. */
export function parsePinImage(id: string): { key: MarkerKey; assigned: boolean } | null {
  const m = /^pin:(\w+):([01])$/.exec(id);
  const key = MARKER_KEYS.find((k) => k === m?.[1]);
  return m && key ? { key, assigned: m[2] === "1" } : null;
}

/** Đọc mã ảnh do lớp `inc-clusters` sinh ra (`cluster:<số sự vụ>:<hạng cao nhất>`); mã khác trả null. */
export function parseClusterImage(id: string): { count: number; top: number } | null {
  const m = /^cluster:(\d+):(\d+)$/.exec(id);
  if (!m) return null;
  const count = Number(m[1]);
  const top = Number(m[2]);
  return count >= 1 && top <= MARKER_RANK.P1 ? { count, top } : null;
}

/** Lệch dưới khoảng 1 m (1e-5 độ) coi là cùng một điểm. */
const SAME_SPOT_DEG = 1e-5;

export function sameSpot(coords: readonly (readonly number[])[]): boolean {
  const [first] = coords;
  if (!first) return true;
  return coords.every(
    ([lon, lat]) => Math.abs(lon - first[0]) < SAME_SPOT_DEG && Math.abs(lat - first[1]) < SAME_SPOT_DEG,
  );
}

export type ClusterAction = { kind: "zoom"; zoom: number } | { kind: "list"; samePlace: boolean };

/**
 * Bấm vào một nhóm: phóng tới mức nhóm tách ra. Nếu các sự vụ trùng tọa độ, hoặc chỉ tách được khi vượt mức phóng
 * to tối đa, thì mở danh sách để người trực chọn từng sự vụ.
 */
export function clusterClickAction(o: {
  leaves: readonly (readonly number[])[];
  expansionZoom: number;
  zoom: number;
  maxZoom: number;
}): ClusterAction {
  const samePlace = sameSpot(o.leaves);
  const target = Math.min(o.expansionZoom, o.maxZoom);
  if (samePlace || o.expansionZoom > o.maxZoom || target <= o.zoom) return { kind: "list", samePlace };
  return { kind: "zoom", zoom: target };
}

/** Sự vụ tại một điểm theo thứ tự hàng đợi: mức cao trước, đã đóng cuối; cùng mức thì khẩn hơn trước. */
export function orderSpot(ids: readonly string[], incidents: IncidentView[]): IncidentView[] {
  const byId = new Map(incidents.map((i) => [i.incident_id, i]));
  return ids
    .flatMap((id) => byId.get(id) ?? [])
    .sort(
      (a, b) =>
        MARKER_RANK[markerKey(b)] - MARKER_RANK[markerKey(a)] ||
        (b.urgency ?? -1) - (a.urgency ?? -1) ||
        (a.ticket_code ?? "").localeCompare(b.ticket_code ?? ""),
    );
}

const SUMMARY_VI: Record<MarkerKey, string> = {
  P1: "P1",
  CHO_NGUOI_DUYET: "chờ người duyệt",
  P2: "P2",
  P3: "P3",
  none: "chưa xếp mức",
  closed: "đã đóng",
};

/** Tóm tắt một nhóm cho chú thích khi rê chuột, ví dụ "9 sự vụ · 2 P1 · 3 P2 · 1 đã đóng". */
export function clusterSummaryVi(props: Record<string, unknown>): string {
  const parts = [`${Number(props.point_count)} sự vụ`];
  for (const k of MARKER_KEYS) {
    const n = Number(props[countKey(k)] ?? 0);
    if (n > 0) parts.push(`${n} ${SUMMARY_VI[k]}`);
  }
  return parts.join(" · ");
}

/**
 * Nhãn tiếng Việt của nguồn vùng ngập (thuộc tính `source` của từng vùng, F12 T058). Bản demo dùng vùng tổng hợp;
 * khi lớp thật Copernicus EMSR848 vào thì cùng một hàm đọc ra tên nguồn, không đổi chỗ khác.
 */
export function floodSourceVi(source: unknown): string {
  const s = typeof source === "string" ? source.trim() : "";
  if (!s) return "chưa rõ nguồn";
  if (s === "minh_hoa_tong_hop") return "dữ liệu tổng hợp";
  if (/emsr|copernicus/i.test(s)) return "Copernicus EMSR848";
  return "nguồn khác";
}

/** Các nguồn khác nhau của những vùng ngập đang vẽ, theo thứ tự gặp (F12 T058). Không có vùng nào thì `null`. */
export function floodSourcesVi(flood: { features: readonly { properties: unknown }[] } | null | undefined): string | null {
  const names = new Set((flood?.features ?? []).map((f) => floodSourceVi((f.properties as { source?: unknown } | null)?.source)));
  return names.size === 0 ? null : [...names].join(" và ");
}
