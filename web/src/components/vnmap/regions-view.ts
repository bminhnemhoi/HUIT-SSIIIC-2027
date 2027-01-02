import { t } from './dict';
import type { RegionSummary } from './types';

export function levelName(severity: number): string {
  return t.levels[severity] ?? t.levels[0]!;
}

/** Số tỉnh hiện trong "Nơi cần nhất lúc này" trên máy tính, và vòng ‹ › của ngăn kênh. */
export const TOP_COUNT = 5;

/**
 * Thứ tự danh sách tỉnh: nơi cần nhất (theo server) trước, rồi các tỉnh còn lại theo tên.
 * Danh sách đủ 34 tỉnh là lối thay thế cho bản đồ khi dùng bàn phím hoặc trình đọc màn hình.
 */
export function zoneOrder(regions: readonly RegionSummary[], needMost: readonly string[]) {
  const byCode = new Map(regions.map((r) => [r.code, r]));
  const top = needMost.filter((c) => byCode.has(c));
  const rest = regions
    .filter((r) => !top.includes(r.code))
    .sort((a, b) => a.name.localeCompare(b.name, 'vi'))
    .map((r) => r.code);
  return { top: top.slice(0, TOP_COUNT), all: [...top, ...rest] };
}

const CITIES = new Set(['Hà Nội', 'Hải Phòng', 'Huế', 'Đà Nẵng', 'Hồ Chí Minh', 'Cần Thơ']);

export const isCity = (name: string) => CITIES.has(name);

/** "Huế" → "thành phố Huế", "Gia Lai" → "tỉnh Gia Lai". */
export function unitName(name: string): string {
  return isCity(name) ? t.city(name) : t.province(name);
}

/** "3" → "03": bộ đếm ‹ 01 / 05 › của ngăn kênh. */
export const pad2 = (n: number) => String(n).padStart(2, '0');

/**
 * Vị trí nhãn ghim kiểu chú thích atlas (bản mẫu `placePin`): ưu tiên bên phải (ra biển), không đủ chỗ thì sang
 * trái, cả hai đều chật thì chọn bên rộng hơn và ép vào khung. `want*` là độ dài đường dẫn cần để nhãn ra khỏi tỉnh.
 */
export function pinLead(x: number, provinceLeft: number, provinceRight: number, frameWidth: number, tagWidth: number) {
  const wantR = provinceRight - x + 18;
  const wantL = x - provinceLeft + 18;
  const roomR = frameWidth - 8 - x - tagWidth;
  const roomL = x - 8 - tagWidth;
  if (wantR <= roomR) return { lead: Math.max(18, wantR), flip: false };
  if (wantL <= roomL) return { lead: Math.max(18, wantL), flip: true };
  if (roomR >= roomL) return { lead: Math.max(18, roomR), flip: false };
  return { lead: Math.max(18, roomL), flip: true };
}
