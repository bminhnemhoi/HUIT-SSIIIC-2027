import type { components } from "@/lib/api/schema";

/**
 * Hình học của công cụ vẽ vùng (F32 T045; F23 T027 dùng lại). Hàm thuần, không đụng bản đồ hay React, để kiểm bằng
 * `node --test`. Đỉnh giữ theo thứ tự GeoJSON `[kinh độ, vĩ độ]` và KHÔNG lặp đỉnh đầu; chỉ lúc xuất `AreaSpec` mới khép vòng.
 */
export type LonLat = [number, number];
/** Hợp đồng của máy chủ (`backend/src/cuunan/checkin/models.py`, specs/032 data-model.md mục 2.1). */
export type AreaSpec = components["schemas"]["AreaSpec"];

/** Hộp Việt Nam của máy chủ (`VN_LAT`, `VN_LON` trong `backend/src/cuunan/domain/models.py`). */
const VN = { lat: [8, 23.5], lon: [102, 110.5] } as const;
/** Máy chủ nhận 4–500 điểm kể cả điểm khép vòng, nên người vẽ đặt được 3–499 đỉnh. */
export const MIN_VERTICES = 3;
export const MAX_VERTICES = 499;

const M_PER_DEG_LAT = 111_195;

export function inVietnam([lon, lat]: LonLat): boolean {
  return lat >= VN.lat[0] && lat <= VN.lat[1] && lon >= VN.lon[0] && lon <= VN.lon[1];
}

/** Làm tròn 6 chữ số (khoảng 0,1 m), bằng số chữ số máy chủ dùng để băm đa giác. */
export function roundPoint([lon, lat]: LonLat): LonLat {
  return [Number(lon.toFixed(6)), Number(lat.toFixed(6))];
}

/** Đổi sang mét quanh một vĩ độ gốc: đủ chính xác ở tầm một xã. */
function metres(points: readonly LonLat[]): LonLat[] {
  const lat0 = points[0]?.[1] ?? 0;
  const lon0 = points[0]?.[0] ?? 0;
  const k = Math.cos((lat0 * Math.PI) / 180);
  return points.map(([lon, lat]) => [(lon - lon0) * M_PER_DEG_LAT * k, (lat - lat0) * M_PER_DEG_LAT]);
}

/** Hai đoạn có chạm nhau không, kể cả chạm đầu mút và nằm chồng lên nhau. */
function segmentsTouch(a: LonLat, b: LonLat, c: LonLat, d: LonLat): boolean {
  const side = (p: LonLat, q: LonLat, r: LonLat) => Math.sign((q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0]));
  const within = (p: LonLat, q: LonLat, r: LonLat) =>
    r[0] >= Math.min(p[0], q[0]) && r[0] <= Math.max(p[0], q[0]) && r[1] >= Math.min(p[1], q[1]) && r[1] <= Math.max(p[1], q[1]);
  const [s1, s2, s3, s4] = [side(a, b, c), side(a, b, d), side(c, d, a), side(c, d, b)];
  if (s1 !== s2 && s3 !== s4) return true;
  return (s1 === 0 && within(a, b, c)) || (s2 === 0 && within(a, b, d)) || (s3 === 0 && within(c, d, a)) || (s4 === 0 && within(c, d, b));
}

/** Vòng khép từ các đỉnh có tự cắt không. Hai cạnh kề nhau chung một đỉnh nên không tính. */
export function selfIntersects(points: readonly LonLat[]): boolean {
  const n = points.length;
  if (n < 4) return false;
  const p = metres(points);
  for (let i = 0; i < n; i += 1) {
    for (let j = i + 1; j < n; j += 1) {
      if (j === i + 1 || (i === 0 && j === n - 1)) continue;
      if (segmentsTouch(p[i], p[(i + 1) % n], p[j], p[(j + 1) % n])) return true;
    }
  }
  return false;
}

/** Diện tích vòng khép, tính bằng km². */
export function areaKm2(points: readonly LonLat[]): number {
  if (points.length < MIN_VERTICES) return 0;
  const p = metres(points);
  let twice = 0;
  for (let i = 0; i < p.length; i += 1) {
    const [x1, y1] = p[i];
    const [x2, y2] = p[(i + 1) % p.length];
    twice += x1 * y2 - x2 * y1;
  }
  return Math.abs(twice) / 2 / 1e6;
}

/** Chỗ chèn một đỉnh vào vòng đã khép: sau đầu của cạnh gần điểm đó nhất, để vòng không tự cắt vì chèn sai chỗ. */
export function insertIndex(points: readonly LonLat[], at: LonLat): number {
  if (points.length < 2) return points.length;
  const all = metres([...points, at]);
  const p = all[all.length - 1];
  let best = { index: points.length, d: Infinity };
  for (let i = 0; i < points.length; i += 1) {
    const [a, b] = [all[i], all[(i + 1) % points.length]];
    const [dx, dy] = [b[0] - a[0], b[1] - a[1]];
    const len = dx * dx + dy * dy;
    const t = len === 0 ? 0 : Math.max(0, Math.min(1, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / len));
    const d = Math.hypot(p[0] - a[0] - t * dx, p[1] - a[1] - t * dy);
    if (d < best.d) best = { index: i + 1, d };
  }
  return best.index;
}

/** Dời một điểm theo mét (phím mũi tên trên đỉnh đang chọn). */
export function nudge([lon, lat]: LonLat, eastM: number, northM: number): LonLat {
  const k = Math.cos((lat * Math.PI) / 180);
  return roundPoint([lon + eastM / (M_PER_DEG_LAT * k), lat + northM / M_PER_DEG_LAT]);
}

/**
 * Đọc một cặp tọa độ gõ hoặc dán: "13.05123, 109.18234", "13,05123 109,18234" hay "13,05; 109,18". Vĩ độ và kinh độ của
 * Việt Nam không giao nhau nên gõ ngược thứ tự vẫn đọc đúng. Không đọc được hoặc ngoài Việt Nam thì trả `null`.
 */
export function parseLatLon(text: string): LonLat | null {
  const m = /^\s*(\d{1,3}(?:[.,]\d+)?)\s*°?\s*[,;\s]\s*(\d{1,3}(?:[.,]\d+)?)\s*°?\s*$/.exec(text);
  if (!m) return null;
  const [a, b] = [Number(m[1].replace(",", ".")), Number(m[2].replace(",", "."))];
  const point = [[b, a], [a, b]].map((p) => roundPoint(p as LonLat)).find(inVietnam);
  return point ?? null;
}

/** Cách ghi một đỉnh trong danh sách: vĩ độ trước, như ô "Tọa độ" của phiếu sự vụ. `parseLatLon` đọc lại được. */
export function formatLatLon([lon, lat]: LonLat): string {
  return `${lat.toFixed(5)}, ${lon.toFixed(5)}`;
}

export type AreaProblem = "it_dinh" | "chua_dong" | "ngoai_viet_nam" | "tu_cat" | "qua_nhieu_dinh" | "khong_co_dien_tich";

/** Vì sao hình đang vẽ chưa dùng được; `null` là dùng được. */
export function areaProblem(points: readonly LonLat[], closed: boolean): AreaProblem | null {
  if (points.length < MIN_VERTICES) return "it_dinh";
  if (points.length > MAX_VERTICES) return "qua_nhieu_dinh";
  if (!points.every(inVietnam)) return "ngoai_viet_nam";
  if (selfIntersects(points)) return "tu_cat";
  if (areaKm2(points) * 1e6 < 1) return "khong_co_dien_tich";
  return closed ? null : "chua_dong";
}

/** `AreaSpec` đúng hợp đồng: vòng khép (điểm cuối trùng điểm đầu). Hình chưa dùng được thì `null`. */
export function toAreaSpec(points: readonly LonLat[], closed: boolean): AreaSpec | null {
  if (areaProblem(points, closed) !== null) return null;
  const ring = points.map(roundPoint);
  return { kind: "polygon", polygon: [...ring, [...ring[0]]] };
}

/** Mở lại một `AreaSpec` đã lưu để sửa: bỏ điểm khép vòng. Vùng theo thôn thì không có đỉnh nào. */
export function fromAreaSpec(area: AreaSpec): LonLat[] {
  const ring = area.kind === "polygon" ? (area.polygon ?? []) : [];
  return ring.slice(0, -1).map(([lon, lat]) => [lon, lat]);
}

// ---- Trạng thái vẽ

export interface DrawState {
  points: LonLat[];
  closed: boolean;
  /** Các bước trước, để hoàn tác. Kéo một đỉnh là MỘT bước dù bản đồ báo liên tục. */
  past: { points: LonLat[]; closed: boolean }[];
}

export type DrawAction =
  | { type: "add"; at: LonLat }
  /** `step: false` là đang kéo: đổi hình nhưng không thêm bước hoàn tác. */
  | { type: "move"; index: number; to: LonLat; step?: boolean }
  /** Ghi một bước hoàn tác trước khi bắt đầu kéo. */
  | { type: "mark" }
  | { type: "remove"; index: number }
  | { type: "close" }
  | { type: "undo" }
  | { type: "clear" }
  | { type: "load"; points: LonLat[] };

export const EMPTY_DRAW: DrawState = { points: [], closed: false, past: [] };
const MAX_PAST = 100;

export function drawReducer(s: DrawState, a: DrawAction): DrawState {
  const step = (next: { points: LonLat[]; closed: boolean }): DrawState => ({
    ...next,
    past: [...s.past, { points: s.points, closed: s.closed }].slice(-MAX_PAST),
  });
  switch (a.type) {
    case "add": {
      if (s.points.length >= MAX_VERTICES) return s;
      const at = roundPoint(a.at);
      if (s.points.some((p) => p[0] === at[0] && p[1] === at[1])) return s;
      const index = s.closed ? insertIndex(s.points, at) : s.points.length;
      return step({ points: [...s.points.slice(0, index), at, ...s.points.slice(index)], closed: s.closed });
    }
    case "move": {
      if (!s.points[a.index]) return s;
      const points = s.points.map((p, i) => (i === a.index ? roundPoint(a.to) : p));
      return a.step === false ? { ...s, points } : step({ points, closed: s.closed });
    }
    case "mark":
      return step({ points: s.points, closed: s.closed });
    case "remove": {
      if (!s.points[a.index]) return s;
      const points = s.points.filter((_, i) => i !== a.index);
      // Còn dưới ba đỉnh thì không còn là vùng: mở vòng để vẽ tiếp.
      return step({ points, closed: s.closed && points.length >= MIN_VERTICES });
    }
    case "close":
      return s.closed || s.points.length < MIN_VERTICES ? s : step({ points: s.points, closed: true });
    case "undo": {
      const last = s.past[s.past.length - 1];
      return last ? { ...last, past: s.past.slice(0, -1) } : s;
    }
    case "clear":
      return s.points.length === 0 ? s : step({ points: [], closed: false });
    case "load":
      return { points: a.points.map(roundPoint), closed: a.points.length >= MIN_VERTICES, past: [] };
  }
}
