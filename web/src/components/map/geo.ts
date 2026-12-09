import type { IncidentView, Priority, Team } from "@/lib/api/types";
import { MAP_MAX_BOUNDS } from "@/lib/config";
import { CLOSED_STATES, RESOLUTION_RADIUS_KM } from "@/lib/vocab";

/** Màu dấu trên bản đồ (hex vì MapLibre đọc màu theo CSS cơ bản). Khớp token --p1, --review, --p2, --p3. */
export const MAP_COLORS = {
  P1: "#c4342c",
  CHO_NGUOI_DUYET: "#e09c1c",
  P2: "#e2661f",
  P3: "#687384",
  none: "#8b949f",
  ink: "#1c2530",
  primary: "#1f5288",
  flood: "#3b7cb8",
  floodLine: "#2c6699",
  paper: "#eef0ea",
  grid: "#d7dad1",
  gridMajor: "#c3c7bd",
} as const;

export function priorityColor(p: Priority | null): string {
  return p ? MAP_COLORS[p] : MAP_COLORS.none;
}

type Pt = [number, number];

/** Tọa độ nằm trong khung khóa bản đồ. Ngoài khung thì bản đồ không thể hiện điểm này (xem MAP_MAX_BOUNDS). */
export function inMapArea(lon: number, lat: number): boolean {
  const [[w, s], [e, n]] = MAP_MAX_BOUNDS;
  return lon >= w && lon <= e && lat >= s && lat <= n;
}

/** Đa giác tròn xấp xỉ (km) quanh một điểm, dùng để vẽ vùng bất định của vị trí cấp xã/thôn. */
export function circlePolygon(lon: number, lat: number, km: number, steps = 64): GeoJSON.Polygon {
  const dLat = km / 110.574;
  const dLon = km / (111.32 * Math.cos((lat * Math.PI) / 180));
  const ring: Pt[] = [];
  for (let i = 0; i <= steps; i++) {
    const t = (2 * Math.PI * i) / steps;
    ring.push([lon + dLon * Math.cos(t), lat + dLat * Math.sin(t)]);
  }
  return { type: "Polygon", coordinates: [ring] };
}

const IMPRECISE = new Set(["thon_to", "xa"]);

export function incidentFeatures(incidents: IncidentView[]): {
  points: GeoJSON.FeatureCollection<GeoJSON.Point>;
  areas: GeoJSON.FeatureCollection<GeoJSON.Polygon>;
} {
  const points: GeoJSON.Feature<GeoJSON.Point>[] = [];
  const areas: GeoJSON.Feature<GeoJSON.Polygon>[] = [];
  for (const i of incidents) {
    const { lat, lon, resolution } = i.location;
    if (lat == null || lon == null) continue;
    const color = priorityColor(i.priority);
    const closed = CLOSED_STATES.includes(i.state);
    const imprecise = IMPRECISE.has(resolution);
    points.push({
      type: "Feature",
      id: i.incident_id,
      geometry: { type: "Point", coordinates: [lon, lat] },
      properties: {
        id: i.incident_id,
        ticket: i.ticket_code ?? "",
        priority: i.priority ?? "",
        color,
        people: i.people_count ?? 1,
        closed,
        imprecise,
        assigned: ["ASSIGNED", "EN_ROUTE"].includes(i.state),
        rank: i.priority === "P1" ? 4 : i.priority === "CHO_NGUOI_DUYET" ? 3 : i.priority === "P2" ? 2 : 1,
      },
    });
    if (imprecise && !closed) {
      areas.push({
        type: "Feature",
        geometry: circlePolygon(lon, lat, RESOLUTION_RADIUS_KM[resolution]),
        properties: { id: i.incident_id, color },
      });
    }
  }
  return {
    points: { type: "FeatureCollection", features: points },
    areas: { type: "FeatureCollection", features: areas },
  };
}

export function teamFeatures(teams: Team[]): GeoJSON.FeatureCollection<GeoJSON.Point> {
  return {
    type: "FeatureCollection",
    features: teams.map((t) => ({
      type: "Feature",
      geometry: { type: "Point", coordinates: [t.lon, t.lat] },
      properties: { id: t.team_id, name: t.name, busy: t.status === "dang_lam_nhiem_vu" },
    })),
  };
}

/** Lưới kinh vĩ 0,1° để định hướng khi chưa có nền bản đồ ngoại tuyến. */
export function graticule(bounds: [[number, number], [number, number]]): GeoJSON.FeatureCollection<GeoJSON.LineString> {
  const [[w, s], [e, n]] = bounds;
  const features: GeoJSON.Feature<GeoJSON.LineString>[] = [];
  const step = 0.1;
  const pad = 0.6;
  for (let x = Math.floor((w - pad) * 10) / 10; x <= e + pad; x += step) {
    const v = Math.round(x * 10) / 10;
    features.push({
      type: "Feature",
      geometry: { type: "LineString", coordinates: [[v, s - pad], [v, n + pad]] },
      properties: { major: Math.abs((v * 2) % 1) < 1e-6 },
    });
  }
  for (let y = Math.floor((s - pad) * 10) / 10; y <= n + pad; y += step) {
    const v = Math.round(y * 10) / 10;
    features.push({
      type: "Feature",
      geometry: { type: "LineString", coordinates: [[w - pad, v], [e + pad, v]] },
      properties: { major: Math.abs((v * 2) % 1) < 1e-6 },
    });
  }
  return { type: "FeatureCollection", features };
}

/** Biểu tượng đội: hình vuông (khác hình tròn của sự vụ). Vẽ bằng canvas, không cần tải sprite. */
export function teamIcon(busy: boolean): { width: number; height: number; data: Uint8ClampedArray } {
  const size = 30;
  const c = document.createElement("canvas");
  c.width = size;
  c.height = size;
  const ctx = c.getContext("2d")!;
  ctx.fillStyle = "#ffffff";
  ctx.fillRect(3, 3, size - 6, size - 6);
  ctx.fillStyle = MAP_COLORS.ink;
  ctx.fillRect(6, 6, size - 12, size - 12);
  if (busy) {
    ctx.fillStyle = "#ffffff";
    ctx.fillRect(10, 10, size - 20, size - 20);
    ctx.fillStyle = MAP_COLORS.primary;
    ctx.fillRect(12, 12, size - 24, size - 24);
  }
  const img = ctx.getImageData(0, 0, size, size);
  return { width: size, height: size, data: img.data };
}
