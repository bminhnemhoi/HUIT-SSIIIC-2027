import { TOKENS } from "@/design/tokens";
import { inAreaFlag, uncertaintyMetres } from "@/lib/api/guards";
import type { IncidentLocation, IncidentView, Priority, Team } from "@/lib/api/types";
import { MAP_MAX_BOUNDS } from "@/lib/config";
import { fmtMetres } from "@/lib/format";
import { CLOSED_STATES, OUT_OF_AREA_VI, RESOLUTION_RADIUS_KM } from "@/lib/vocab";

/**
 * Màu dấu trên bản đồ, đọc từ tệp token (src/design/tokens.json → tokens.ts). MapLibre nhận màu dạng chuỗi CSS nên
 * dùng thẳng giá trị token. Sa bàn giữ bảng màu tối kể cả khi bàn trực chuyển sang "sổ sách" (F41 T018).
 */
export const MAP_COLORS = {
  P1: TOKENS.dark["p1"],
  CHO_NGUOI_DUYET: TOKENS.dark["review"],
  P2: TOKENS.dark["p2"],
  P3: TOKENS.dark["p3"],
  none: TOKENS.dark["map-incident-none"],
  ink: TOKENS.dark["map-ink"],
  cream: TOKENS.dark["map-label"],
  primary: TOKENS.dark["map-primary"],
  route: TOKENS.dark["map-route"],
  flood: TOKENS.dark["map-flood"],
  floodLine: TOKENS.dark["map-flood-line"],
  paper: TOKENS.dark["map-paper"],
  grid: TOKENS.dark["map-grid"],
  gridMajor: TOKENS.dark["map-grid-major"],
} as const;

export function priorityColor(p: Priority | null): string {
  return p ? MAP_COLORS[p] : MAP_COLORS.none;
}

/** Nhóm mức của một dấu: sự vụ đã đóng tách riêng để không quyết định màu của cả nhóm. */
export type MarkerKey = Priority | "none" | "closed";
export const MARKER_KEYS: readonly MarkerKey[] = ["P1", "CHO_NGUOI_DUYET", "P2", "P3", "none", "closed"];
/** Hạng vẽ: lớn hơn thì vẽ trên cùng và quyết định màu nhóm. Cùng thứ tự với hàng đợi; đã đóng luôn thấp nhất. */
export const MARKER_RANK: Record<MarkerKey, number> = { P1: 5, CHO_NGUOI_DUYET: 4, P2: 3, P3: 2, none: 1, closed: 0 };

export function markerKey(i: IncidentView): MarkerKey {
  return CLOSED_STATES.includes(i.state) ? "closed" : (i.priority ?? "none");
}

/** Màu vòng của dấu nhóm theo hạng cao nhất bên trong (nhóm toàn sự vụ đã đóng: xám). */
export function rankColor(rank: number): string {
  const key = MARKER_KEYS.find((k) => MARKER_RANK[k] === rank);
  return key === undefined || key === "closed" ? MAP_COLORS.none : MAP_COLORS[key];
}

type Pt = [number, number];

/** Tọa độ nằm trong khung khóa bản đồ. Ngoài khung thì bản đồ không thể hiện điểm này (xem MAP_MAX_BOUNDS). */
export function inMapArea(lon: number, lat: number): boolean {
  const [[w, s], [e, n]] = MAP_MAX_BOUNDS;
  return lon >= w && lon <= e && lat >= s && lat <= n;
}

/** Đa giác tròn xấp xỉ (km) quanh một điểm, dùng để vẽ vòng sai số của vị trí. */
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

/**
 * Ngoài địa bàn: theo `location.in_area` của backend khi có (hợp đồng C2). Backend cũ chưa gửi thì chỉ kết luận khi
 * tọa độ nằm ngoài khung bản đồ, vì khung này chứa trọn tỉnh cộng lề (test/basemap.test.mjs); trong khung thì
 * chưa đủ căn cứ để báo.
 */
export function isOutOfArea(loc: IncidentLocation): boolean {
  const flag = inAreaFlag(loc);
  if (flag !== null) return !flag;
  return loc.lat != null && loc.lon != null && !inMapArea(loc.lon, loc.lat);
}

/** Bán kính vòng lớn nhất (m): đủ phủ cả tỉnh, và giữ đa giác hợp lệ khi backend gửi số quá lớn. */
const RING_MAX_M = 100_000;
/** Cách cũ (backend chưa gửi `uncertainty_m`): chỉ vị trí cấp thôn và cấp xã có vòng. */
const IMPRECISE = new Set(["thon_to", "xa"]);

/**
 * Vòng sai số của một vị trí, `null` nếu không vẽ. Có `uncertainty_m` (hợp đồng C2) thì dùng đúng bán kính đó, kể cả
 * khi nhãn là thôn hay số nhà mà tọa độ vẫn là tâm xã. Chưa có thì giữ cách cũ theo độ phân giải.
 */
export function locationRing(loc: IncidentLocation): { radiusM: number; fromBackend: boolean } | null {
  const m = uncertaintyMetres(loc);
  if (m !== null) return m > 0 ? { radiusM: Math.min(m, RING_MAX_M), fromBackend: true } : null;
  return IMPRECISE.has(loc.resolution) ? { radiusM: RESOLUTION_RADIUS_KM[loc.resolution] * 1000, fromBackend: false } : null;
}

/** Thuộc tính vị trí của mỗi điểm sự vụ trên bản đồ (xem `incidentFeatures`). */
export interface LocationHintProps {
  /** Bán kính vòng sai số đang vẽ (m); 0 là không vẽ vòng. */
  radius_m: number;
  /** Bán kính do backend gửi (`uncertainty_m`), không phải suy theo độ phân giải. */
  radius_known: boolean;
  out_of_area: boolean;
}

/** Từ bán kính này trở lên, vị trí là suy ra từ địa danh (thôn, xã), không phải tọa độ đo hay ghim tay. */
const ESTIMATED_FROM_M = 250;

/**
 * Chú thích khi rê chuột lên một sự vụ. Chỉ nêu con số khi backend gửi bán kính; với backend cũ, bán kính theo
 * độ phân giải không đủ căn cứ để nói "sai số khoảng ...".
 */
export function locationHintVi(p: LocationHintProps): string[] {
  const lines: string[] = [];
  if (p.out_of_area) lines.push(OUT_OF_AREA_VI);
  if (p.radius_m <= 0) return lines;
  if (!p.radius_known) lines.push("Vị trí ước lượng (vòng nét đứt)");
  else if (p.radius_m >= ESTIMATED_FROM_M) lines.push(`Vị trí ước lượng, sai số khoảng ${fmtMetres(p.radius_m)} (vòng nét đứt)`);
  else lines.push(`Sai số vị trí khoảng ${fmtMetres(p.radius_m)}`);
  return lines;
}

export function incidentFeatures(incidents: IncidentView[]): {
  points: GeoJSON.FeatureCollection<GeoJSON.Point>;
  areas: GeoJSON.FeatureCollection<GeoJSON.Polygon>;
} {
  const points: GeoJSON.Feature<GeoJSON.Point>[] = [];
  // Một vòng cho mỗi tâm và bán kính: nhiều sự vụ chung tâm xã không chồng vòng mờ thành mảng đậm (trông như
  // chắc chắn hơn). Vòng lấy màu của sự vụ còn mở có mức cao nhất tại đó.
  const areas = new Map<string, { rank: number; feature: GeoJSON.Feature<GeoJSON.Polygon> }>();
  for (const i of incidents) {
    const { lat, lon } = i.location;
    if (lat == null || lon == null) continue;
    const color = priorityColor(i.priority);
    const key = markerKey(i);
    const closed = key === "closed";
    // Sự vụ đã đóng không vẽ vòng (và chú thích không nhắc tới vòng).
    const ring = closed ? null : locationRing(i.location);
    points.push({
      type: "Feature",
      id: i.incident_id,
      geometry: { type: "Point", coordinates: [lon, lat] },
      properties: {
        id: i.incident_id,
        ticket: i.ticket_code ?? "",
        priority: i.priority ?? "",
        key,
        color,
        people: i.people_count ?? 1,
        closed,
        radius_m: ring?.radiusM ?? 0,
        radius_known: ring?.fromBackend ?? false,
        out_of_area: isOutOfArea(i.location),
        assigned: ["ASSIGNED", "EN_ROUTE"].includes(i.state),
        rank: MARKER_RANK[key],
      },
    });
    if (ring) {
      const km = ring.radiusM / 1000;
      const at = `${lon},${lat},${km}`;
      const rank = MARKER_RANK[key];
      if ((areas.get(at)?.rank ?? -1) < rank) {
        areas.set(at, {
          rank,
          feature: { type: "Feature", geometry: circlePolygon(lon, lat, km), properties: { id: i.incident_id, color } },
        });
      }
    }
  }
  return {
    points: { type: "FeatureCollection", features: points },
    areas: { type: "FeatureCollection", features: [...areas.values()].map((a) => a.feature) },
  };
}

/** Điểm của sự vụ đang chọn (để vẽ vòng chọn trên cả chấm đơn lẫn dấu nhóm đang chứa nó). */
export function selectedFeature(incidents: IncidentView[], id: string | null): GeoJSON.FeatureCollection<GeoJSON.Point> {
  const i = id ? incidents.find((x) => x.incident_id === id) : undefined;
  const { lat, lon } = i?.location ?? {};
  return {
    type: "FeatureCollection",
    features:
      i && lat != null && lon != null
        ? [{ type: "Feature", geometry: { type: "Point", coordinates: [lon, lat] }, properties: { id: i.incident_id } }]
        : [],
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
  ctx.fillStyle = MAP_COLORS.cream;
  ctx.fillRect(3, 3, size - 6, size - 6);
  ctx.fillStyle = MAP_COLORS.ink;
  ctx.fillRect(6, 6, size - 12, size - 12);
  if (busy) {
    ctx.fillStyle = MAP_COLORS.cream;
    ctx.fillRect(10, 10, size - 20, size - 20);
    ctx.fillStyle = MAP_COLORS.primary;
    ctx.fillRect(12, 12, size - 24, size - 24);
  }
  const img = ctx.getImageData(0, 0, size, size);
  return { width: size, height: size, data: img.data };
}

type IconData = { width: number; height: number; data: Uint8ClampedArray };
/** Ảnh vẽ bằng canvas ở mật độ 2× (thêm vào bản đồ với `pixelRatio: 2`). */
const ICON_SCALE = 2;
const ICON_FONT = '"Be Vietnam Pro", system-ui, sans-serif';

function drawIcon(width: number, height: number, draw: (ctx: CanvasRenderingContext2D) => void): IconData {
  const c = document.createElement("canvas");
  c.width = Math.ceil(width * ICON_SCALE);
  c.height = Math.ceil(height * ICON_SCALE);
  const ctx = c.getContext("2d")!;
  ctx.scale(ICON_SCALE, ICON_SCALE);
  draw(ctx);
  const img = ctx.getImageData(0, 0, c.width, c.height);
  return { width: c.width, height: c.height, data: img.data };
}

function disc(ctx: CanvasRenderingContext2D, x: number, y: number, r: number, color: string) {
  ctx.beginPath();
  ctx.arc(x, y, r, 0, 2 * Math.PI);
  ctx.fillStyle = color;
  ctx.fill();
}

/** Đường kính (px CSS) của dấu nhóm theo số sự vụ bên trong. */
export function clusterDiameter(count: number): number {
  return count < 10 ? 28 : count < 100 ? 32 : 36;
}

/**
 * Dấu nhóm sự vụ: đĩa trắng có số sự vụ (chữ màu mực, tương phản cao trên mọi nền), vòng màu theo mức cao nhất
 * còn mở bên trong, viền ngoài màu mực để nổi trên nền sáng. Nhóm chỉ gồm sự vụ đã đóng thì vẽ mờ.
 */
export function clusterIcon(count: number, rank: number): IconData {
  const d = clusterDiameter(count);
  const size = d + 2;
  const c = size / 2;
  const label = count > 999 ? "999+" : String(count);
  return drawIcon(size, size, (ctx) => {
    ctx.globalAlpha = rank === MARKER_RANK.closed ? 0.55 : 1;
    disc(ctx, c, c, d / 2 + 1, MAP_COLORS.ink);
    disc(ctx, c, c, d / 2, rankColor(rank));
    disc(ctx, c, c, d / 2 - 4.5, MAP_COLORS.cream);
    ctx.fillStyle = MAP_COLORS.ink;
    ctx.font = `700 ${label.length > 2 ? 10.5 : 12.5}px ${ICON_FONT}`;
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    ctx.fillText(label, c, c + 0.5);
  });
}

/** Nhãn chữ "P1" gắn cạnh dấu: P1 nhận ra được cả khi không phân biệt màu (chữ than trên đỏ, tương phản ≥ 4,5:1). */
export function p1TagIcon(): IconData {
  const w = 21;
  const h = 14;
  return drawIcon(w, h, (ctx) => {
    ctx.beginPath();
    ctx.roundRect(0.75, 0.75, w - 1.5, h - 1.5, 3);
    ctx.fillStyle = MAP_COLORS.P1;
    ctx.fill();
    ctx.lineWidth = 1.5;
    ctx.strokeStyle = MAP_COLORS.ink;
    ctx.stroke();
    ctx.fillStyle = MAP_COLORS.ink;
    ctx.font = `700 9.5px ${ICON_FONT}`;
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    ctx.fillText("P1", w / 2, h / 2 + 0.5);
  });
}
