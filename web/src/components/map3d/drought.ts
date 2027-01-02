/** Hạn hán minh họa: tán cây úa dần về màu rơm nhạt theo mức; đất nứt ô do lớp phủ nền (ground-overlay.ts) vẽ. Logic thuần. */
import type { EventLevel } from "./events";

/** `la`: màu tán cây khi úa hết mức; xám nâu nhạt để xa màu mức ưu tiên (cam, vàng). */
export const DROUGHT_3D = { la: "#a8987a" } as const;

const MIX: Record<EventLevel, number> = { 1: 0.35, 2: 0.6, 3: 0.85 };
/** Phần màu úa trộn vào màu lá gốc. */
export const droughtMix = (level: EventLevel) => MIX[level];
