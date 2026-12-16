/**
 * Phép chiếu Mercator của bản đồ trang chủ (DESIGN.md mục 10), dùng chung cho script xuất bản đồ
 * (`scripts/build-map.ts`) và phần chạy trên trình duyệt (đặt nhãn biển, ảnh địa hình theo kinh vĩ độ).
 *
 * "Tọa độ thế giới" là Mercator đã đổi thang để khung BOUNDS rộng đúng WORLD_W đơn vị, gốc ở góc trên trái.
 * Trùng phép chiếu EPSG:3857 của ảnh địa hình NASA GIBS nên ảnh đặt theo hai góc là khớp.
 */

/** Khung nhìn cả nước, gồm trọn Hoàng Sa và Trường Sa (bản mẫu dừng ở 115,9° Đ, 7,4° B vì chỉ có vài đảo minh họa). */
export const BOUNDS = { w: 102.1, e: 117.5, s: 6.0, n: 23.45 } as const;
export const WORLD_W = 1000;

const RAD = Math.PI / 180;
const my = (lat: number) => Math.log(Math.tan(Math.PI / 4 + (lat * RAD) / 2));

/** Số đơn vị thế giới trên một radian kinh độ. */
export const WORLD_SCALE = WORLD_W / ((BOUNDS.e - BOUNDS.w) * RAD);
export const WORLD_H = WORLD_SCALE * (my(BOUNDS.n) - my(BOUNDS.s));

export function project(lon: number, lat: number): [number, number] {
  return [WORLD_SCALE * (lon - BOUNDS.w) * RAD, WORLD_SCALE * (my(BOUNDS.n) - my(lat))];
}

/** Khung vừa: tọa độ thế giới → điểm trên bản đồ (pixel, khi chưa zoom). */
export type Fit = { k: number; ox: number; oy: number };

export function fitWorld(width: number, height: number, pad = 12): Fit {
  const k = Math.min((width - 2 * pad) / WORLD_W, (height - 2 * pad) / WORLD_H);
  return { k, ox: (width - k * WORLD_W) / 2, oy: (height - k * WORLD_H) / 2 };
}

/** Số pixel trên một km ở vĩ độ 16° (giữa dải đất miền Trung), cho thước tỉ lệ. */
export function pxPerKm(fitK: number, camK: number): number {
  return (fitK * camK * WORLD_SCALE * 1000) / (6378137 * Math.cos(16 * RAD));
}

const NICE_KM = [5, 10, 20, 25, 50, 100, 200, 250, 500];

/** Thước tỉ lệ như bản đồ in: độ dài "tròn" lớn nhất mà vẫn ngắn hơn `maxPx`. */
export function scaleBar(pxKm: number, maxPx = 110): { km: number; px: number } {
  let km = NICE_KM[0]!;
  for (const n of NICE_KM) if (n * pxKm <= maxPx) km = n;
  return { km, px: km * pxKm };
}

/** 15.1234 → "15°07′ B" */
export function formatDegree(deg: number, hemi: string): string {
  const a = Math.abs(deg);
  let d = Math.floor(a);
  let m = Math.round((a - d) * 60);
  if (m === 60) {
    d += 1;
    m = 0;
  }
  return `${d}°${m < 10 ? '0' : ''}${m}′ ${hemi}`;
}
