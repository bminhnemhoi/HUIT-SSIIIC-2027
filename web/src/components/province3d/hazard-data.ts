/** Lớp thiên tai hôm nay: câu chữ và hình vẽ tính từ `GET /api/hazards`. Hàm thuần, không phụ thuộc React hay bản đồ. */
import type { components } from "@/lib/api/schema";

type S = components["schemas"];
export type Hazards = S["HazardsOut"];
type Layer<K> = Extract<Hazards["layers"][number], { kind: K }>;
export type HazardKind = "flood" | "rain" | "storm" | "river";
export type HazardRow = {
  kind: HazardKind;
  label: string;
  /** Câu trả lời ngắn; không có dữ liệu thì nói thẳng là chưa có. */
  value: string;
  /** Nguồn và giờ. */
  from: string;
  /** Có gì để vẽ lên bản đồ không. */
  drawable: boolean;
  /** Năm của số liệu Copernicus (ngập GFM, sông GloFAS), để ghi công đúng câu nguồn đòi; dòng khác không có. */
  year?: string;
};

type Pos = number[];
type Ring = Pos[];

/** Bản lấy về quá lâu thì "hôm nay", "24 giờ tới" không còn đúng: phải ghi ngày. */
const FRESH_MS = 6 * 3600_000;
const VN = { timeZone: "Asia/Ho_Chi_Minh" } as const;
const num = new Intl.NumberFormat("vi-VN", { maximumFractionDigits: 0 });
const one = new Intl.NumberFormat("vi-VN", { maximumFractionDigits: 1 });
const dayFmt = new Intl.DateTimeFormat("vi-VN", { ...VN, day: "2-digit", month: "2-digit" });
const hourFmt = new Intl.DateTimeFormat("vi-VN", { ...VN, hour: "2-digit", minute: "2-digit", hourCycle: "h23" });
const part = (f: Intl.DateTimeFormat, d: Date, k: string) => f.formatToParts(d).find((p) => p.type === k)?.value ?? "";
export const dayOf = (iso: string) => `${part(dayFmt, new Date(iso), "day")}/${part(dayFmt, new Date(iso), "month")}`;
export const timeOf = (iso: string) => `${part(hourFmt, new Date(iso), "hour")}:${part(hourFmt, new Date(iso), "minute")} ngày ${dayOf(iso)}`;
/** Ngày theo giờ Việt Nam, dạng 2026-12-22. */
const isoDay = (ms: number) => new Date(ms + 7 * 3600_000).toISOString().slice(0, 10);

export const layerOf = <K extends HazardKind>(h: Hazards, kind: K) => h.layers.find((l): l is Layer<K> => l.kind === kind);

const gap = (a: Pos, b: Pos) => Math.hypot((a[0] - b[0]) * Math.cos((b[1] * Math.PI) / 180), a[1] - b[1]);

function flood(l: Layer<"flood">) {
  const seen = (l.coverage?.features ?? []).map((f) => f.properties.observed_at).sort();
  const [a, b] = [seen[0], seen[seen.length - 1]].map((d) => d && dayOf(d));
  const ha = (l.data?.features ?? []).reduce((s, f) => s + f.properties.area_ha, 0);
  return {
    value: !seen.length ? "Vệ tinh chưa chụp vùng này" : ha > 0 ? `${one.format(ha / 100)} km² có nước ngập` : "Không thấy nước ngập ở phần đã chụp",
    from: seen.length ? `Vệ tinh Copernicus, chụp ${a === b ? a : `${a} đến ${b}`}` : "Vệ tinh Copernicus",
    drawable: seen.length > 0,
    year: isoDay(Date.parse(seen[seen.length - 1] ?? l.fetched_at!)).slice(0, 4),
  };
}

function rain(l: Layer<"rain">, at: Pos, now: number) {
  const f = [...(l.data?.features ?? [])].filter((x) => x.properties.next_24h_mm != null).sort((x, y) => gap(x.geometry.coordinates, at) - gap(y.geometry.coordinates, at))[0];
  if (!f) return null;
  const { valid_from: t, next_24h_mm: mm } = f.properties;
  const when = now - Date.parse(t) < FRESH_MS ? "trong 24 giờ tới" : `trong 24 giờ từ ${timeOf(t)}`;
  return { value: `${num.format(mm!)} mm ${when}`, from: `Open-Meteo dự báo, lấy ${timeOf(l.fetched_at!)}`, drawable: true };
}

type RiverPoint = { at: Pos; name: string | null; flow: number };
/** Lưu lượng của một ngày ở mỗi đoạn sông; hôm nay nếu có, không thì ngày đầu của bản lưu. */
export function rivers(l: Layer<"river"> | undefined, now: number): { day: string; today: boolean; points: (RiverPoint & { trend: string })[] } {
  const today = isoDay(now);
  const fs = l?.data?.features ?? [];
  const hit = fs.some((f) => f.properties.days.some((d) => d.date === today));
  const day = hit ? today : (fs[0]?.properties.days[0].date ?? today);
  const points = fs.flatMap((f) => {
    const i = f.properties.days.findIndex((d) => d.date === day);
    const flow = f.properties.days[i]?.discharge_m3s;
    if (flow == null) return [];
    const later = f.properties.days.slice(i + 1).findLast((d) => d.discharge_m3s != null)?.discharge_m3s;
    const r = later == null || flow <= 0 ? 0 : later / flow - 1;
    return [{ at: f.geometry.coordinates, name: f.properties.name, flow, trend: later == null ? "" : r > 0.05 ? "sắp tăng" : r < -0.05 ? "sắp giảm" : "ổn định" }];
  });
  return { day, today: hit, points: points.sort((a, b) => b.flow - a.flow) };
}

function river(l: Layer<"river">, now: number) {
  const { day, today, points } = rivers(l, now);
  const p = points[0];
  if (!p) return { value: "Không có sông lớn trong vùng", from: `GloFAS ước tính, lấy ${timeOf(l.fetched_at!)}`, drawable: false };
  const when = today ? "" : ` ngày ${day.slice(8)}/${day.slice(5, 7)}`;
  return { value: `${num.format(p.flow)} m³/s${when}${p.trend ? `, ${p.trend}` : ""}`, from: `GloFAS ước tính, lấy ${timeOf(l.fetched_at!)}`, drawable: true, year: day.slice(0, 4) };
}

function storm(l: Layer<"storm">, now: number) {
  const names = [...new Map((l.data?.features ?? []).map((f) => [f.properties.storm_id, f.properties])).values()];
  const old = now - Date.parse(l.fetched_at!) >= FRESH_MS;
  const [s] = names;
  return {
    value: !s ? (old ? `Không có bão lúc ${timeOf(l.fetched_at!)}` : "Không có bão gần Việt Nam") : names.length > 1 ? `${names.length} cơn bão` : `Bão ${s.name}${s.max_wind_kmh ? `, gió ${num.format(s.max_wind_kmh)} km/h` : ""}`,
    from: `GDACS, lấy ${timeOf(l.fetched_at!)}`,
    drawable: names.length > 0,
  };
}

const LABEL: Record<HazardKind, string> = { flood: "Ngập", rain: "Mưa", river: "Sông", storm: "Bão" };
const NONE = { value: "Chưa có dữ liệu", from: "Chưa lấy được từ nguồn", drawable: false };

/** Bốn dòng của bảng, mỗi dòng một câu; `at` là nơi đang xem. */
export function hazardRows(h: Hazards | undefined, at: Pos, now: number): HazardRow[] {
  const [f, r, v, s] = h ? ([layerOf(h, "flood"), layerOf(h, "rain"), layerOf(h, "river"), layerOf(h, "storm")] as const) : [];
  const line = {
    flood: f?.data ? flood(f) : null,
    rain: r?.data ? rain(r, at, now) : null,
    river: v?.data ? river(v, now) : null,
    storm: s?.data ? storm(s, now) : null,
  };
  return (["flood", "rain", "river", "storm"] as const).map((kind) => ({ kind, label: LABEL[kind], ...(line[kind] ?? NONE) }));
}

export function within(p: Pos, ring: Ring): boolean {
  let on = false;
  for (let i = 0, j = ring.length - 1; i < ring.length; j = i++) {
    const [[ax, ay], [bx, by]] = [ring[i], ring[j]];
    if (ay > p[1] !== by > p[1] && p[0] < ((bx - ax) * (p[1] - ay)) / (by - ay) + ax) on = !on;
  }
  return on;
}

/**
 * Phần vệ tinh CHƯA nhìn thấy: khung lớn trừ các vùng đã chụp, cộng các lỗ bên trong vùng đã chụp mà không lượt nào khác phủ.
 * Chỗ này phải vẽ khác đi, vì để trống sẽ bị hiểu là khô.
 */
export function unseen(l: Layer<"flood"> | undefined, [w, s, e, n]: [number, number, number, number]): GeoJSON.FeatureCollection {
  const polys = (l?.coverage?.features ?? []).flatMap((f) => f.geometry.coordinates as Ring[][]);
  const outers = polys.map((p) => p[0]);
  const box: Ring = [[w, s], [e, s], [e, n], [w, n], [w, s]];
  const make = (coordinates: Ring[]): GeoJSON.Feature => ({ type: "Feature", properties: {}, geometry: { type: "Polygon", coordinates } });
  // Vùng nằm trong lỗ của vùng khác thì trừ ở lỗ đó, không trừ ở khung.
  const holes = polys.flatMap((p) => p.slice(1)).map((ring) => ({ ring, kids: [] as Ring[] }));
  const top: Ring[] = [];
  for (const o of outers) {
    const parent = holes.find((h) => within(o[0], h.ring));
    if (parent) parent.kids.push(o);
    else top.push(o);
  }
  return { type: "FeatureCollection", features: [make([box, ...top]), ...holes.map((h) => make([h.ring, ...h.kids]))] };
}
