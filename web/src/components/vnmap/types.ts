/** Kiểu dữ liệu của bản đồ cả nước (trang Toàn quốc). */

/** Một tỉnh trên bản đồ: cấp rủi ro lũ 1–5, 0 là chưa có dữ liệu (không phải an toàn), và số nơi cần cứu đang mở. */
export type RegionSummary = {
  code: string;
  name: string;
  severity: number;
  /** Số sự vụ đang mở. Chỉ Đắk Lắk có số thật (bàn trực xã); tỉnh khác là null. */
  incidents: number | null;
  /** Một dòng tình hình (mô phỏng theo kịch bản S1). */
  note: string;
  /** Mưa 72 giờ đo được (mm), null khi chưa có số. */
  rain72mm: number | null;
};

/** Thời tiết tại một điểm đo. Quy ước như Open-Meteo: hướng gió là hướng THỔI TỪ, độ. */
export type WeatherPointNow = {
  lat: number;
  lon: number;
  /** Mã tỉnh của điểm trên đất liền; null là điểm trên biển. */
  code: string | null;
  rainMmh: number;
  windKmh: number;
  windFromDeg: number;
  gustKmh: number;
  cloudPct: number;
  tempC: number | null;
};

export type WaveNow = { lat: number; lon: number; heightM: number };

/** Sông đang vượt mức thường ngày (lưu lượng / trung vị 30 ngày trước ≥ 1,5). Không phải cấp báo động chính thức. */
export type RiverNow = { id: string; name: string; lat: number; lon: number; ratio: number; level: 1 | 2 | 3 };

export type WeatherNowResponse = {
  fetchedAt: string | null;
  points: WeatherPointNow[];
  waves: WaveNow[];
  rivers: RiverNow[];
  /** `cached`: số lưu sẵn của ngày lũ; `live`: lấy Open-Meteo lúc xem. */
  source?: "cached" | "live";
};

const isNum = (v: unknown): v is number => typeof v === "number" && Number.isFinite(v);

/** Kiểm khuôn thô cho số thời tiết nhận từ mạng; sai khuôn thì bỏ. */
export function parseWeather(body: unknown): WeatherNowResponse | null {
  if (!body || typeof body !== "object") return null;
  const b = body as Record<string, unknown>;
  if (!Array.isArray(b.points) || !Array.isArray(b.waves) || !Array.isArray(b.rivers)) return null;
  const pointsOk = b.points.every(
    (p) => p && isNum(p.lat) && isNum(p.lon) && isNum(p.rainMmh) && isNum(p.windKmh) && isNum(p.windFromDeg) && isNum(p.gustKmh) && isNum(p.cloudPct),
  );
  if (!pointsOk) return null;
  return b as unknown as WeatherNowResponse;
}
