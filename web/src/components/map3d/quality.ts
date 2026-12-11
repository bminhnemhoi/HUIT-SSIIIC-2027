/**
 * Ba mức chất lượng cho sa bàn. Đo thời gian khung hình trong lúc hoạt cảnh chạy; nếu chậm hơn 30 khung/giây thì hạ một
 * mức cho các lần dựng sau. Chỉ hạ, không tự nâng lại trong phiên, để cảnh không nhấp nháy qua lại giữa các mức.
 */
export type QualityLevel = 0 | 1 | 2;

export const QUALITY_LEVELS: readonly { label: string; treeKeep: number; shadows: boolean; coffeeRows: boolean }[] = [
  { label: "đầy đủ", treeKeep: 1, shadows: true, coffeeRows: true },
  { label: "vừa", treeKeep: 0.6, shadows: true, coffeeRows: true },
  { label: "nhẹ", treeKeep: 0.35, shadows: false, coffeeRows: false },
];

/** 30 khung/giây. */
const SLOW_FRAME_MS = 1000 / 30;
/** Máy càng chậm thì hoạt cảnh 1,1 s càng ít khung; 4 khung (dưới 4 khung/giây) vẫn phải kết luận được. */
const MIN_SAMPLES = 4;

export function nextQuality(level: QualityLevel, frameMs: readonly number[]): QualityLevel {
  if (frameMs.length < MIN_SAMPLES || level === 2) return level;
  const sorted = [...frameMs].sort((a, b) => a - b);
  // Phân vị 75: vài khung giật lẻ (nạp ô dữ liệu, gom rác) không đủ để hạ mức.
  const p75 = sorted[Math.floor(sorted.length * 0.75)];
  return p75 > SLOW_FRAME_MS ? ((level + 1) as QualityLevel) : level;
}
