/**
 * Mô phỏng thiên tai trên sa bàn: ngập (mực nước dâng), mưa và bão. Đây là hình minh họa để bàn trực hình dung, không phải
 * mô hình thủy văn hay dự báo: mực nước do người dùng kéo, nền coi là phẳng khi chưa có DEM. Chỉ hiển thị; không tạo sự
 * vụ, không đổi mức ưu tiên, không ra lệnh (cùng nguyên tắc với F40). Tệp này là logic thuần, không dùng WebGL.
 */
import type { SceneObject } from "./generate";

export const MAX_WATER_M = 4;
export const WATER_STEP_M = 0.1;
/** Biên độ nghiêng ngọn cây (mét) ở gió cấp cao nhất và độ cao chuẩn 20 m. */
export const MAX_SWAY_M = 3;

export type StormLevel = 0 | 1 | 2 | 3;
export type Hazard = {
  /** Mực nước dâng trên nền ở tâm sa bàn (mét), 0 đến `MAX_WATER_M`. */
  water: number;
  storm: StormLevel;
};
export const NO_HAZARD: Hazard = { water: 0, storm: 0 };

/** `rain` và `wind` trong [0, 1]; `dim` là phần ánh sáng bị giảm khi trời kéo mây. */
export const STORMS: readonly { label: string; rain: number; wind: number; dim: number }[] = [
  { label: "Không mưa", rain: 0, wind: 0, dim: 0 },
  { label: "Mưa vừa", rain: 0.35, wind: 0.15, dim: 0.1 },
  { label: "Mưa to", rain: 0.7, wind: 0.45, dim: 0.22 },
  { label: "Bão", rain: 1, wind: 1, dim: 0.38 },
];

const finite = (v: number | undefined, fallback: number) => (v === undefined || Number.isNaN(v) ? fallback : v);

/** Đưa giá trị người dùng (hoặc nơi khác) về miền hợp lệ; giá trị hỏng về "không có". */
export function clampHazard(h: Partial<Hazard>): Hazard {
  const water = Math.min(MAX_WATER_M, Math.max(0, finite(h.water, 0)));
  const storm = Math.min(3, Math.max(0, Math.round(finite(h.storm, 0))));
  return { water: Math.round(water * 10) / 10, storm: storm as StormLevel };
}

export const isHazardActive = (h: Hazard) => h.water > 0 || h.storm > 0;

export type FloodClass = "kho" | "nong" | "sau" | "rat_sau" | "ngap_mai";

/** Phân cấp ngập theo độ sâu nước trên nền (m) và chiều cao tường. Nước tới đỉnh tường thì mái cũng chìm. */
export function floodClass(depth: number, wallHeight: number): FloodClass {
  if (!(depth > 0)) return "kho";
  if (depth >= wallHeight) return "ngap_mai";
  if (depth < 0.5) return "nong";
  if (depth < 1.5) return "sau";
  return "rat_sau";
}

/** Phần trộn màu ngập vào màu gốc của nhà theo cấp (cấp "kho" giữ nguyên). */
export const FLOOD_MIX: Record<FloodClass, number> = { kho: 0, nong: 0.4, sau: 0.6, rat_sau: 0.78, ngap_mai: 0.92 };

export type FloodStats = { houses: number; wet: number; roofUnder: number; maxDepth: number };

/** Đếm nhà và cao ốc bị ngập khi mặt nước ở `water` mét trên nền ở tâm; `ground(x, z)` là độ cao nền tại từng nhà. */
export function floodStats(objects: readonly SceneObject[], water: number, ground: (x: number, z: number) => number): FloodStats {
  const surface = ground(0, 0) + water;
  const stats: FloodStats = { houses: 0, wet: 0, roofUnder: 0, maxDepth: 0 };
  for (const o of objects) {
    if (o.type !== "nha_thap" && o.type !== "cao_oc") continue;
    stats.houses++;
    // Không có nước thì không có nhà ngập: nhà nằm thấp hơn điểm nhấn trên nền dốc không được tính là ngập.
    if (!(water > 0)) continue;
    const depth = surface - ground(o.x, o.z);
    const cls = floodClass(depth, o.h);
    if (cls === "kho") continue;
    stats.wet++;
    if (cls === "ngap_mai") stats.roofUnder++;
    stats.maxDepth = Math.max(stats.maxDepth, depth);
  }
  return stats;
}

/**
 * Độ nghiêng (mét, về cuối gió) của một điểm cách gốc cây `height` mét. Công thức này được chép nguyên sang GLSL trong
 * `build-scene.ts` (hàm `applyWind`); sửa một nơi phải sửa nơi kia. Gốc đứng yên, càng lên cao càng lắc; lệch pha theo
 * từng cây (`phase`) để cả rừng không đung đưa cùng nhịp.
 */
export function windSway(height: number, phase: number, t: number, wind: number): number {
  const lean = (Math.min(Math.max(height, 0), 30) / 20) ** 2;
  const amp = wind * MAX_SWAY_M * lean;
  const osc = 0.6 * Math.sin(t * (1.6 + 2 * wind) + phase) + 0.4 * Math.sin(t * 3.1 + phase * 1.7);
  return amp * (0.5 + 0.5 * osc);
}

export const waterLabelVi = (m: number) => `${m.toFixed(1).replace(".", ",")} m`;

export const DISCLAIMER_VI = "Đây là hình minh họa, không phải dự báo hay số đo thật";

/** Câu mô tả cho trình đọc màn hình và dòng tóm tắt trên bảng; rỗng khi không có thiên tai. */
export function hazardSummaryVi(h: Hazard, stats: FloodStats): string {
  if (!isHazardActive(h)) return "";
  const parts: string[] = [];
  if (h.water > 0) {
    if (stats.houses === 0) parts.push(`Mực nước dâng ${waterLabelVi(h.water)}; khu vực này không có nhà trong cảnh`);
    else {
      const roof = stats.roofUnder > 0 ? `, ${stats.roofUnder} nhà ngập tới mái` : "";
      parts.push(`Mực nước dâng ${waterLabelVi(h.water)}: ${stats.wet} trong ${stats.houses} nhà bị ngập${roof}`);
    }
  }
  if (h.storm > 0) parts.push(h.storm === 3 ? "Bão: mưa lớn, gió mạnh làm cây nghiêng" : STORMS[h.storm].label);
  return `${parts.join(". ")}. ${DISCLAIMER_VI}.`;
}
