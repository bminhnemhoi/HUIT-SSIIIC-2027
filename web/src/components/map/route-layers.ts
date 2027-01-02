import type { ExpressionSpecification, FilterSpecification, LayerSpecification } from "maplibre-gl";
import type { PlanRoutes } from "@/lib/api/queries-ban-do";
import type { Assignment, TeamMode } from "@/lib/api/types";
import { MAP_COLORS, drawIcon } from "./geo";

/**
 * Tuyến của phương án trên màn Điều động (F23 T026, AC-F23-12, AC-F23-13). Nét nói nguồn của tuyến:
 * - nét liền: đường bộ do bộ định tuyến trả, đã tránh vùng chặn;
 * - nét đứt: ca nô, đường thẳng trên mặt nước;
 * - chấm: ước lượng đường chim bay. Không vẽ liền: nét liền sẽ bị đọc thành con đường có thật.
 */
export type RouteKind = "duong_bo" | "ca_no" | "uoc_luong";

export type MapRoute = {
  /** Mã sự vụ. Sự vụ tách cho nhiều đội có nhiều tuyến cùng mã, khác `team`. */
  id: string;
  team?: string;
  from: [number, number];
  to: [number, number];
  on: boolean;
  focus: boolean;
  kind?: RouteKind;
  /** Hình học của máy chủ. Thiếu thì vẽ cung chấm giữa hai điểm. */
  path?: [number, number][];
  /** Đường thẳng cắt vùng ngập hoặc vùng chặn: cần hỏi đội. */
  crosses?: boolean;
  /** Lớp chặn đã đổi sau khi tính tuyến: nét liền không còn nghĩa là đã tránh. */
  outdated?: boolean;
  /** Nơi cần tới đã đổi chỗ sau khi tính tuyến: tuyến của máy chủ dẫn tới chỗ cũ, không vẽ. */
  moved?: boolean;
  /** Đường bộ dừng ở mép vùng ngập, chặng cuối phải đi đường thủy. */
  edge?: boolean;
};

export const ROUTE_SOURCE = "routes";
export const ROUTE_ESTIMATE_LAYER = "routes";
export const ROUTE_ROAD_LAYER = "routes-road";
export const ROUTE_BOAT_LAYER = "routes-boat";
export const ROUTE_CROSS_LAYER = "routes-cross";
export const ROUTE_CROSS_IMAGE = "route-cross";

export function routeKind(mode: TeamMode, source: Assignment["route_source"]): RouteKind {
  if (mode === "ca_no") return "ca_no";
  return source === "tranh_ngap" ? "duong_bo" : "uoc_luong";
}

/** Gắn hình học của máy chủ vào tuyến đang vẽ, theo đúng cặp sự vụ và đội. Lệnh chưa có tuyến giữ cung ước lượng. */
export function withPlanRoutes(
  routes: readonly MapRoute[],
  geometry: PlanRoutes | undefined,
): MapRoute[] {
  const byPair = new Map((geometry?.features ?? []).map((f) => [`${f.properties.incident_id}|${f.properties.team_id}`, f]));
  return routes.map((r) => {
    const f = r.moved ? undefined : byPair.get(`${r.id}|${r.team}`);
    if (!f || f.geometry.coordinates.length < 2) return r;
    const p = f.properties;
    return {
      ...r,
      kind: routeKind(p.mode, p.route_source),
      path: f.geometry.coordinates as [number, number][],
      crosses: p.crosses_closure,
      edge: p.access_point_only,
    };
  });
}

/** Cung cong nhẹ giữa hai điểm để tuyến ước lượng không trùng đường thẳng ranh giới. */
export function planArc([x1, y1]: [number, number], [x2, y2]: [number, number]): [number, number][] {
  const mx = (x1 + x2) / 2 - (y2 - y1) * 0.18;
  const my = (y1 + y2) / 2 + (x2 - x1) * 0.18;
  return Array.from({ length: 25 }, (_, i) => {
    const t = i / 24;
    return [
      (1 - t) * (1 - t) * x1 + 2 * (1 - t) * t * mx + t * t * x2,
      (1 - t) * (1 - t) * y1 + 2 * (1 - t) * t * my + t * t * y2,
    ];
  });
}

/** Điểm giữa theo chiều dài của đường gấp khúc: chỗ đặt cờ cắt vùng chặn. */
export function midpoint(path: readonly [number, number][]): [number, number] {
  const len = path.slice(1).map((p, i) => Math.hypot(p[0] - path[i][0], p[1] - path[i][1]));
  let left = len.reduce((a, b) => a + b, 0) / 2;
  for (let i = 0; i < len.length; i += 1) {
    if (left <= len[i] && len[i] > 0) {
      const t = left / len[i];
      return [path[i][0] + (path[i + 1][0] - path[i][0]) * t, path[i][1] + (path[i + 1][1] - path[i][1]) * t];
    }
    left -= len[i];
  }
  return path[0];
}

export function routeFeatures(routes: readonly MapRoute[]): GeoJSON.FeatureCollection {
  const features: GeoJSON.Feature[] = [];
  for (const r of routes) {
    const path = r.path ?? planArc(r.from, r.to);
    const line = (kind: RouteKind, coordinates: [number, number][]) =>
      features.push({
        type: "Feature",
        properties: { id: r.id, on: r.on, focus: r.focus, kind },
        geometry: { type: "LineString", coordinates },
      });
    line(r.path ? (r.kind ?? "uoc_luong") : "uoc_luong", path);
    // Đường bộ dừng ở mép vùng ngập: đoạn còn lại chỉ là ước lượng, phải đi bằng đường thủy.
    if (r.path && r.edge) line("uoc_luong", [path[path.length - 1], r.to]);
    if (r.crosses) {
      features.push({
        type: "Feature",
        properties: { id: r.id, on: r.on, focus: r.focus, crosses: true },
        geometry: { type: "Point", coordinates: midpoint(path) },
      });
    }
  }
  return { type: "FeatureCollection", features };
}

const isKind = (kind: RouteKind) => ["==", ["get", "kind"], kind] as unknown as FilterSpecification;
const width = (focus: number, rest: number) => ["case", ["get", "focus"], focus, rest] as unknown as ExpressionSpecification;
const opacity = (on: number, off: number) => ["case", ["get", "on"], on, off] as unknown as ExpressionSpecification;

export function routeLayers(): LayerSpecification[] {
  const line = (id: string, kind: RouteKind, extra: Record<string, unknown> = {}): LayerSpecification => ({
    id,
    type: "line",
    source: ROUTE_SOURCE,
    filter: isKind(kind),
    layout: { "line-cap": kind === "ca_no" ? "butt" : "round", "line-join": "round" },
    paint: { "line-color": MAP_COLORS.route, "line-width": width(4, 2.8), "line-opacity": opacity(0.95, 0.35), ...extra },
  });
  return [
    {
      id: "routes-glow",
      type: "line",
      source: ROUTE_SOURCE,
      layout: { "line-cap": "round" },
      paint: {
        "line-color": MAP_COLORS.route,
        "line-width": width(12, 7),
        "line-blur": 6,
        "line-opacity": opacity(0.35, 0.08),
      },
    },
    line(ROUTE_ESTIMATE_LAYER, "uoc_luong", { "line-width": width(2.6, 1.6), "line-dasharray": [1, 1.6] }),
    // Viền mực dưới nét liền và nét đứt: màu tuyến nhạt nên trên nền giấy sáng dễ chìm.
    {
      id: "routes-casing",
      type: "line",
      source: ROUTE_SOURCE,
      filter: ["in", ["get", "kind"], ["literal", ["duong_bo", "ca_no"]]] as unknown as FilterSpecification,
      layout: { "line-cap": "round", "line-join": "round" },
      paint: { "line-color": MAP_COLORS.ink, "line-width": width(6.5, 5), "line-opacity": opacity(0.75, 0.2) },
    },
    line(ROUTE_ROAD_LAYER, "duong_bo"),
    line(ROUTE_BOAT_LAYER, "ca_no", { "line-dasharray": [2.4, 1.6] }),
    {
      id: ROUTE_CROSS_LAYER,
      type: "symbol",
      source: ROUTE_SOURCE,
      filter: ["==", ["get", "crosses"], true] as unknown as FilterSpecification,
      layout: { "icon-image": ROUTE_CROSS_IMAGE, "icon-allow-overlap": true, "icon-ignore-placement": true },
    },
  ];
}

/** Cờ cắt vùng chặn: tam giác cảnh báo có dấu chấm than, kèm chữ ở chú giải và ở từng lệnh. */
export function routeCrossIcon() {
  const w = 24;
  const h = 22;
  return drawIcon(w, h, (ctx) => {
    ctx.lineJoin = "round";
    ctx.beginPath();
    ctx.moveTo(w / 2, 2.5);
    ctx.lineTo(w - 2.5, h - 2.5);
    ctx.lineTo(2.5, h - 2.5);
    ctx.closePath();
    ctx.fillStyle = MAP_COLORS.CHO_NGUOI_DUYET;
    ctx.fill();
    ctx.lineWidth = 2;
    ctx.strokeStyle = MAP_COLORS.ink;
    ctx.stroke();
    ctx.fillStyle = MAP_COLORS.ink;
    ctx.fillRect(w / 2 - 1.1, 8, 2.2, 6);
    ctx.fillRect(w / 2 - 1.1, 15.5, 2.2, 2.2);
  });
}
