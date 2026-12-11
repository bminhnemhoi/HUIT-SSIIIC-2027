import landJson from "./data/weather-points.json";
import riverJson from "./data/river-points.json";
import seaJson from "./data/sea-points.json";
import type { RiverNow, WaveNow, WeatherNowResponse, WeatherPointNow } from "./types";

/**
 * Thời tiết lúc này cho trang Toàn quốc khi KHÔNG phát lại kịch bản, lấy Open-Meteo (CC BY 4.0) phía máy chủ Next.
 * Ba nguồn, mỗi nguồn một bộ đệm trong bộ nhớ: dự báo (mưa 3 giờ vừa qua, gió, giật, mây, nhiệt độ; 160 điểm, làm mới
 * 1 giờ), sóng (24 điểm biển, 1 giờ), lưu lượng sông GloFAS (20 sông, 6 giờ). Lỗi mạng thì giữ số cũ tới hạn, quá hạn thì
 * mảng rỗng; trang tự quay về số lưu sẵn. Không gửi dữ liệu người dân nào ra ngoài: chỉ tọa độ điểm đo cố định.
 */

type Station = { lat: number; lon: number; code: string | null };
type Pt = { lat: number; lon: number };
type RiverPoint = Pt & { id: string; name: string };

const STATIONS: Station[] = [
  ...(landJson as { provinceCode: string; lat: number; lon: number }[]).map((p) => ({ lat: p.lat, lon: p.lon, code: p.provinceCode })),
  ...(seaJson as Pt[]).map((p) => ({ lat: p.lat, lon: p.lon, code: null })),
];
const SEA = seaJson as Pt[];
const RIVERS = riverJson as RiverPoint[];
const HOUR = 3_600_000;
const RETRY_MS = 5 * 60_000;
const TIMEZONE = "Asia/Bangkok";

const coords = (pts: readonly Pt[]) => ({
  latitude: pts.map((p) => p.lat.toFixed(4)).join(","),
  longitude: pts.map((p) => p.lon.toFixed(4)).join(","),
});
const q = (o: Record<string, string>) => new URLSearchParams(o).toString();
const URLS = {
  forecast: `https://api.open-meteo.com/v1/forecast?${q({
    ...coords(STATIONS),
    hourly: "precipitation",
    current: "wind_speed_10m,wind_direction_10m,wind_gusts_10m,cloud_cover,temperature_2m",
    past_days: "1",
    forecast_days: "1",
    timezone: TIMEZONE,
    wind_speed_unit: "kmh",
  })}`,
  marine: `https://marine-api.open-meteo.com/v1/marine?${q({ ...coords(SEA), current: "wave_height" })}`,
  flood: `https://flood-api.open-meteo.com/v1/flood?${q({ ...coords(RIVERS), daily: "river_discharge", past_days: "30", forecast_days: "1" })}`,
};

type Num = number | null;
type Forecast = { hourly: { time: string[]; precipitation: Num[] }; current: Record<string, Num> };
type Marine = { current: { wave_height: Num } };
type Flood = { daily: { time: string[]; river_discharge: Num[] } };

/** Open-Meteo trả một đối tượng cho một điểm, một mảng cho nhiều điểm: đưa về mảng và kiểm số lượng. */
function items<T>(body: unknown, expected: number, ok: (x: unknown) => boolean): T[] {
  const arr = Array.isArray(body) ? body : [body];
  if (arr.length !== expected || !arr.every(ok)) throw new Error("phản hồi Open-Meteo sai khuôn");
  return arr as T[];
}
const isObj = (x: unknown): x is Record<string, unknown> => !!x && typeof x === "object";

const round1 = (v: number) => Math.round(v * 10) / 10;
const pad = (n: number) => String(n).padStart(2, "0");
function hourKeyVn(t: number): string {
  const d = new Date(Math.floor((t + 7 * HOUR) / HOUR) * HOUR);
  return `${d.getUTCFullYear()}-${pad(d.getUTCMonth() + 1)}-${pad(d.getUTCDate())}T${pad(d.getUTCHours())}:00`;
}
const dayKeyVn = (t: number) => hourKeyVn(t).slice(0, 10);

/** Mưa lúc này: 3 giờ vừa qua, trọng số 0,2 · 0,3 · 0,5; giờ gần nhất dưới 0,2 mm thì coi như đã tạnh. */
function rainMmh(h: Forecast["hourly"], now: number): number | null {
  const at = h.time.indexOf(hourKeyVn(now));
  if (at < 2) return null;
  const w = h.precipitation.slice(at - 2, at + 1);
  if (w.some((v) => v == null || v < 0)) return null;
  const [a, b, c] = w as [number, number, number];
  return c < 0.2 ? 0 : round1(0.2 * a + 0.3 * b + 0.5 * c);
}

function points(body: unknown, now: number): WeatherPointNow[] {
  const list = items<Forecast>(body, STATIONS.length, (x) => isObj(x) && isObj(x.hourly) && isObj(x.current));
  return list.flatMap((it, i) => {
    const s = STATIONS[i]!;
    const c = it.current;
    const rain = rainMmh(it.hourly, now);
    if (rain == null || c.wind_speed_10m == null || c.wind_direction_10m == null || c.wind_gusts_10m == null || c.cloud_cover == null) return [];
    return [
      {
        lat: s.lat,
        lon: s.lon,
        code: s.code,
        rainMmh: rain,
        windKmh: round1(Math.max(0, c.wind_speed_10m)),
        windFromDeg: Math.min(360, Math.max(0, c.wind_direction_10m)),
        gustKmh: round1(Math.max(0, c.wind_gusts_10m)),
        cloudPct: Math.min(100, Math.max(0, c.cloud_cover)),
        tempC: c.temperature_2m == null ? null : round1(c.temperature_2m),
      },
    ];
  });
}

function waves(body: unknown): WaveNow[] {
  return items<Marine>(body, SEA.length, (x) => isObj(x) && isObj(x.current)).flatMap((it, i) => {
    const h = it.current.wave_height;
    return h != null && h >= 0 ? [{ lat: SEA[i]!.lat, lon: SEA[i]!.lon, heightM: round1(h) }] : [];
  });
}

function median(v: number[]) {
  const s = [...v].sort((a, b) => a - b);
  const m = s.length >> 1;
  return s.length % 2 ? s[m]! : (s[m - 1]! + s[m]!) / 2;
}

function rivers(body: unknown, now: number): RiverNow[] {
  const today = dayKeyVn(now);
  return items<Flood>(body, RIVERS.length, (x) => isObj(x) && isObj(x.daily)).flatMap((it, i) => {
    const p = RIVERS[i]!;
    const at = it.daily.time.indexOf(today);
    const qv = at >= 0 ? it.daily.river_discharge[at] : null;
    const past = it.daily.river_discharge.slice(Math.max(0, at - 30), Math.max(0, at)).filter((v): v is number => v != null);
    if (qv == null || past.length < 15) return [];
    const base = median(past);
    if (base <= 0) return [];
    const ratio = Math.round((qv / base) * 100) / 100;
    const level = ratio >= 4 ? 3 : ratio >= 2.5 ? 2 : ratio >= 1.5 ? 1 : 0;
    return level ? [{ id: p.id, name: p.name, lat: p.lat, lon: p.lon, ratio, level: level as 1 | 2 | 3 }] : [];
  });
}

async function loadJson(url: string): Promise<unknown> {
  const res = await fetch(url, { signal: AbortSignal.timeout(15_000), cache: "no-store" });
  if (!res.ok) throw new Error(`Open-Meteo trả HTTP ${res.status}`);
  return res.json();
}

type Source<T> = {
  name: string;
  ttl: number;
  stale: number;
  url: string;
  build: (body: unknown, now: number) => T[];
  cache: { at: number; data: T[] } | null;
  failedAt: number;
  inflight: Promise<void> | null;
};
const source = <T,>(s: Pick<Source<T>, "name" | "ttl" | "stale" | "url" | "build">): Source<T> => ({ ...s, cache: null, failedAt: -Infinity, inflight: null });

const FORECAST = source({ name: "forecast", ttl: HOUR, stale: 3 * HOUR, url: URLS.forecast, build: points });
const MARINE = source({ name: "marine", ttl: HOUR, stale: 3 * HOUR, url: URLS.marine, build: (b) => waves(b) });
const FLOOD = source({ name: "flood", ttl: 6 * HOUR, stale: 12 * HOUR, url: URLS.flood, build: rivers });

async function read<T>(s: Source<T>, now: number) {
  const fresh = s.cache && now - s.cache.at < s.ttl;
  if (!fresh && now - s.failedAt > RETRY_MS) {
    s.inflight ??= loadJson(s.url)
      .then((body) => {
        s.cache = { at: now, data: s.build(body, now) };
      })
      .catch((e: unknown) => {
        s.failedAt = now;
        console.warn(`Thời tiết (${s.name}): không tải được Open-Meteo`, e instanceof Error ? e.message : e);
      })
      .finally(() => (s.inflight = null));
    await s.inflight;
  }
  return s.cache && now - s.cache.at <= s.stale ? s.cache : null;
}

export async function getWeatherNow(now = Date.now()): Promise<WeatherNowResponse> {
  const [p, w, r] = await Promise.all([read(FORECAST, now), read(MARINE, now), read(FLOOD, now)]);
  const latest = Math.max(...[p, w, r].map((e) => e?.at ?? -Infinity));
  return {
    fetchedAt: Number.isFinite(latest) ? new Date(latest).toISOString() : null,
    points: p?.data ?? [],
    waves: w?.data ?? [],
    rivers: r?.data ?? [],
    source: "live",
  };
}
