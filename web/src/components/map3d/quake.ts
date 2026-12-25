/**
 * Động đất minh họa: nhà rung theo độ cao, một phần nhà sập (hạ thấp và nghiêng), đất nứt (lớp phủ nền). Không phải mô phỏng
 * kết cấu: nhà nào sập chỉ do một số ngẫu nhiên ổn định theo từng nhà so với tỉ lệ của mức. Tường và mái của cùng một nhà
 * mang cùng số đó nên sập cùng nhau. Công thức rung được chép sang GLSL trong `build-scene.ts` (hàm `applyShake`).
 * Logic thuần, không dùng WebGL.
 */
import type { EventLevel } from "./events";
import type { SceneObject } from "./generate";

/** Tỉ lệ nhà sập một phần theo mức: mức nhẹ chỉ rung. */
export const COLLAPSE_FRACTION: Record<EventLevel, number> = { 1: 0, 2: 0.15, 3: 0.4 };
/** Biên độ rung theo mức (hệ số nhân của `shakeOffset`). */
export const SHAKE_AMPLITUDE: Record<EventLevel, number> = { 1: 0.4, 2: 0.7, 3: 1 };
/** Độ cao (m) tối đa tính vào độ rung: cao ốc 90 m không văng ra ngoài cảnh. */
export const SHAKE_CAP_M = 30;
export const SHAKE_GAIN = 0.04;
/** Tỉ lệ hạ thấp và nghiêng của nhà sập một phần, theo độ cao điểm đang xét. */
export const COLLAPSE_DROP = 0.55;
export const COLLAPSE_LEAN = 0.3;

/** Số ngẫu nhiên ổn định trong [0, 1) của đối tượng thứ `index` trong danh sách đối tượng của cảnh. */
export const quakeRand = (index: number) => ((((index + 1) * 2246822519) >>> 0) % 10000) / 10000;

export const isCollapsed = (index: number, level: EventLevel) => quakeRand(index) < COLLAPSE_FRACTION[level];

export function quakeStats(objects: readonly SceneObject[], level: EventLevel): { houses: number; collapsed: number } {
  let houses = 0;
  let collapsed = 0;
  objects.forEach((o, i) => {
    if (o.type !== "nha_thap" && o.type !== "cao_oc") return;
    houses++;
    if (isCollapsed(i, level)) collapsed++;
  });
  return { houses, collapsed };
}

/** Độ lệch ngang (m, theo đông và nam) của điểm cao `height` mét so với gốc nhà tại thời điểm `t`; gốc đứng yên. */
export function shakeOffset(height: number, phase: number, t: number, amp: number): [number, number] {
  const h = Math.min(Math.max(height, 0), SHAKE_CAP_M);
  const dx = amp * h * SHAKE_GAIN * Math.sin(t * 18 + phase);
  const dz = amp * h * SHAKE_GAIN * 0.75 * Math.cos(t * 15 + phase * 1.3);
  return [dx + 0, dz + 0];
}
