/**
 * Nguy cơ sạt lở minh họa: tô nâu các sườn dốc quanh điểm nhấn theo độ dốc của dữ liệu độ cao. Mức càng mạnh (đất càng bão hòa
 * nước sau mưa kéo dài) thì ngưỡng dốc càng thấp. Đây không phải mô hình ổn định mái dốc: ngưỡng chỉ gợi ý, lấy theo quan sát
 * sạt lở ở các sườn 28 đến 31° sau mưa lớn (một nghiên cứu ở Bình Định, 2005), không có hiệu chỉnh cho Tây Nguyên.
 * Logic thuần, không dùng WebGL.
 */
import type { Elevation } from "./elevation";
import type { EventLevel } from "./events";
import type { SceneObject } from "./generate";

/** Nâu đất: xa màu mức ưu tiên (đỏ, cam, vàng, xám P3) và màu ngập (kiểm thử canh ΔE). Sẫm hơn bản cũ `#6f4e37` để cách P3 mới từ 31. */
export const LANDSLIDE_3D = "#674229";

/** Bước lấy chênh cao (m): đúng độ phân giải dữ liệu độ cao, nhỏ hơn thì chỉ đo nhiễu nội suy. */
export const SLOPE_STEP_M = 30;

/** [bắt đầu có nguy cơ, nguy cơ tối đa] theo độ dốc (độ), cho từng mức. */
export const LANDSLIDE_THRESHOLDS_DEG: Record<EventLevel, readonly [number, number]> = {
  1: [24, 40],
  2: [18, 34],
  3: [12, 28],
};

const DEG = 180 / Math.PI;

/** Độ dốc (độ) tại một điểm của hàm độ cao, theo sai phân trung tâm. */
export function slopeDeg(ground: Elevation, x: number, z: number, step = SLOPE_STEP_M): number {
  if (typeof ground === "number") return 0;
  const h = step / 2;
  const dx = (ground(x + h, z) - ground(x - h, z)) / step;
  const dz = (ground(x, z + h) - ground(x, z - h)) / step;
  return Math.atan(Math.hypot(dx, dz)) * DEG;
}

export function landslideRisk(slope: number, level: EventLevel): number {
  const [a, b] = LANDSLIDE_THRESHOLDS_DEG[level];
  const t = Math.min(1, Math.max(0, (slope - a) / (b - a)));
  return t * t * (3 - 2 * t);
}

/** Nguy cơ từ độ cao nền tại một điểm. */
export const riskAt = (ground: Elevation, x: number, z: number, level: EventLevel) => landslideRisk(slopeDeg(ground, x, z), level);

export type LandslideStats = { houses: number; atRisk: number; maxSlopeDeg: number; flat: boolean };

/** Ngưỡng nguy cơ để tính một nhà là "nằm trên sườn có nguy cơ cao". */
export const HIGH_RISK = 0.5;
/** Dốc lớn nhất dưới mức này thì coi địa hình là phẳng: dưới ngưỡng bắt đầu của mọi mức. */
const FLAT_BELOW_DEG = 5;

export function landslideStats(objects: readonly SceneObject[], ground: Elevation, level: EventLevel, radius = 200): LandslideStats {
  let houses = 0;
  let atRisk = 0;
  for (const o of objects) {
    if (o.type !== "nha_thap" && o.type !== "cao_oc") continue;
    houses++;
    if (riskAt(ground, o.x, o.z, level) >= HIGH_RISK) atRisk++;
  }
  let maxSlope = 0;
  if (typeof ground !== "number") {
    for (let i = -8; i <= 8; i++)
      for (let j = -8; j <= 8; j++) {
        const x = (i / 8) * radius;
        const z = (j / 8) * radius;
        if (Math.hypot(x, z) <= radius) maxSlope = Math.max(maxSlope, slopeDeg(ground, x, z));
      }
  }
  return { houses, atRisk, maxSlopeDeg: maxSlope, flat: maxSlope < FLAT_BELOW_DEG };
}

