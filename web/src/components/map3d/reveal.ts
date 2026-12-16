/**
 * Nhịp hiện sa bàn: ruộng trải ra, cây mọc, rồi nhà dựng lên, lan từ điểm nhấn ra rìa. Tổng dưới 1,2 giây và dịu
 * (easeOutCubic, không nảy quá đà) để người trực thấy ngay cảnh mà không bị phân tâm. Hàm thuần, kiểm thử trong Node.
 */
import { type ObjectType, RADIUS_M } from "./generate";

/** Thời gian một đối tượng mọc từ 0 tới đủ cỡ. */
export const REVEAL_GROW_S = 0.38;
/** Độ trễ từ tâm ra rìa. */
const STAGGER_S = 0.5;
const JITTER_S = 0.06;
/** Ở cùng một chỗ: mặt đất trước, cây sau, nhà cuối, cao ốc sau cùng. */
const TYPE_LAG_S: Record<ObjectType, number> = { thua_ruong: 0, cay: 0.06, nha_thap: 0.12, cao_oc: 0.16 };

export const REVEAL_TOTAL_S = Math.max(...Object.values(TYPE_LAG_S)) + STAGGER_S + JITTER_S + REVEAL_GROW_S;

export const easeOutCubic = (t: number) => 1 - (1 - t) ** 3;

export function revealDelay(o: { x: number; z: number; type: ObjectType }, i: number): number {
  const ring = Math.min(1, Math.hypot(o.x, o.z) / RADIUS_M);
  // Lệch nhỏ theo chỉ số để các nhà cùng vòng không mọc đồng loạt như một khối.
  const jitter = ((((i + 1) * 2654435761) >>> 0) % 1000) / 1000;
  return TYPE_LAG_S[o.type] + ring * STAGGER_S + jitter * JITTER_S;
}

export function revealProgress(elapsed: number, delay: number): number {
  const t = Math.min(1, Math.max(0, (elapsed - delay) / REVEAL_GROW_S));
  return easeOutCubic(t);
}
