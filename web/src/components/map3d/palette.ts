import { MAP_COLORS } from "@/components/map/geo";

/**
 * Màu cho khối 3D: dịu, ít bão hòa, đủ xa màu mức ưu tiên (kiểm thử canh ΔE). Gốc của màu 2D vẫn là `MAP_COLORS`.
 *
 * Khi nối vào giao diện Kairos, P3 đổi từ xám xanh sang xám ấm `#8f887c` nên 8 màu dưới tụt xuống 13 đến 29 so với P3
 * (ngưỡng 30; mái nhà chỉ cách 13, dễ nhầm với dấu P3). Các màu đã chỉnh nhẹ để cách P3 từ 31 trở lên, giữ nguyên ngưỡng.
 * Mái nhà chuyển từ nâu nhạt sang nâu sẫm (ngói tối); xanh không dùng vì nhà ngập được tô xanh theo độ sâu. Khi F41 chốt
 * bảng màu thì kiểm lại ở đây.
 */
export const PALETTE_3D = {
  dat_thap: "#dfe3d6",
  dat_cao: "#d7dfca",
  tuong_nha: "#e8e4d9",
  mai_nha: "#4e3930",
  than_cao_oc: "#d1d9e1",
  kinh_cao_oc: "#b9d2e0",
  cay_thap: "#8fbe90",
  rung: "#518d62",
  rung_toi: "#497b4e",
  lua: "#a9c487",
  dat_ruong: "#e7d5b1",
  ca_phe: "#78a772",
  nuoc_mo_phong: "#a4c6dd",
} as const;

/**
 * Màu nhà theo độ ngập (mô phỏng): xanh nhạt tới xanh sẫm theo độ sâu, còn nhà ngập tới mái đổi hẳn sang chàm để nổi
 * bật. Không dùng cam, đỏ hay vàng: các màu đó dành cho mức ưu tiên sự vụ (P1, P2, chờ người duyệt).
 */
export const FLOOD_3D = {
  nong: "#a8d3e8",
  sau: "#6bb0d6",
  rat_sau: "#3d7fbf",
  ngap_mai: "#4a3aa8",
} as const;

export type Rgb = readonly [number, number, number];

const toLinear = (c: number) => (c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4);
const toSrgb = (c: number) => (c <= 0.0031308 ? c * 12.92 : 1.055 * c ** (1 / 2.4) - 0.055);

export function hexToRgb(hex: string): Rgb {
  const n = Number.parseInt(hex.slice(1), 16);
  return [(n >> 16) & 255, (n >> 8) & 255, n & 255];
}

export function rgbToHex([r, g, b]: Rgb): string {
  return `#${[r, g, b].map((v) => Math.round(Math.min(255, Math.max(0, v))).toString(16).padStart(2, "0")).join("")}`;
}

function toLab(hex: string): [number, number, number] {
  const [r, g, b] = hexToRgb(hex).map((v) => toLinear(v / 255));
  const x = (0.4124 * r + 0.3576 * g + 0.1805 * b) / 0.95047;
  const y = 0.2126 * r + 0.7152 * g + 0.0722 * b;
  const z = (0.0193 * r + 0.1192 * g + 0.9505 * b) / 1.08883;
  const f = (t: number) => (t > 0.008856 ? Math.cbrt(t) : 7.787 * t + 16 / 116);
  return [116 * f(y) - 16, 500 * (f(x) - f(y)), 200 * (f(y) - f(z))];
}

/** Độ cách biệt màu CIE76 trong hệ Lab; dưới khoảng 20 thì mắt dễ nhầm hai màu. */
export function deltaE(a: string, b: string): number {
  const [l1, a1, b1] = toLab(a);
  const [l2, a2, b2] = toLab(b);
  return Math.hypot(l1 - l2, a1 - a2, b1 - b2);
}

/** Nội suy trong không gian tuyến tính (không bị tối ở giữa), kẹp `t` vào [0, 1]. Dùng khi chuyển cảnh 2D sang 3D. */
export function lerpHex(from: string, to: string, t: number): string {
  const k = Math.min(1, Math.max(0, t));
  const a = hexToRgb(from).map((v) => toLinear(v / 255));
  const b = hexToRgb(to).map((v) => toLinear(v / 255));
  return rgbToHex(a.map((v, i) => toSrgb(v + (b[i] - v) * k) * 255) as unknown as Rgb);
}

/** Cặp màu (2D gốc, 3D) để chuyển mượt khi vào và thoát chế độ 3D. */
export const PAIRS_2D_TO_3D = {
  mat_dat: [MAP_COLORS.paper, PALETTE_3D.dat_thap],
  nuoc: [MAP_COLORS.flood, PALETTE_3D.nuoc_mo_phong],
} as const;
