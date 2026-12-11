/**
 * Ba mức chất lượng cho sa bàn. Đo thời gian khung hình trong lúc hoạt cảnh mọc lên và về sau cả lúc mưa, sóng nước, gió
 * còn chạy; nếu chậm hơn 30 khung/giây thì hạ một mức cho các lần dựng sau. Chỉ hạ, không tự nâng lại trong phiên, để cảnh
 * không nhấp nháy qua lại giữa các mức.
 */
export type QualityLevel = 0 | 1 | 2;

export const QUALITY_LEVELS: readonly { label: string; treeKeep: number; shadows: boolean; coffeeRows: boolean; rainKeep: number }[] = [
  { label: "đầy đủ", treeKeep: 1, shadows: true, coffeeRows: true, rainKeep: 1 },
  { label: "vừa", treeKeep: 0.6, shadows: true, coffeeRows: true, rainKeep: 0.6 },
  { label: "nhẹ", treeKeep: 0.35, shadows: false, coffeeRows: false, rainKeep: 0.3 },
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

/** Số khung gom thành một lô đo khi cảnh còn chuyển động sau hoạt cảnh mọc lên (khoảng nửa giây ở 60 khung/giây). */
export const FRAME_BATCH = 30;
/** Hai lần vẽ cách nhau quá lâu là bản đồ đã nghỉ (hoặc tab bị ẩn), không phải một khung chậm. */
const IDLE_GAP_MS = 1000;

export type FrameSampler = {
  /** Ghi một khung vừa vẽ xong vào lúc `nowMs`. Trả về lô khoảng thời gian (ms) khi đủ `batch` mẫu, ngược lại null. */
  push: (nowMs: number) => number[] | null;
  /** Lấy phần mẫu còn dở và dọn sạch (cuối hoạt cảnh mọc lên). */
  flush: () => number[];
  /** Quên mọi thứ kể cả mốc thời gian: gọi khi thay cảnh, vì lần dựng lại bản thân đã là một khung rất dài. */
  reset: () => void;
};

export function createFrameSampler({ batch = FRAME_BATCH, maxGapMs = IDLE_GAP_MS }: { batch?: number; maxGapMs?: number } = {}): FrameSampler {
  let last: number | null = null;
  let samples: number[] = [];
  return {
    push(nowMs) {
      const prev = last;
      last = nowMs;
      if (prev === null) return null;
      const gap = nowMs - prev;
      if (gap > maxGapMs || gap < 0) return null;
      samples.push(gap);
      if (samples.length < batch) return null;
      const out = samples;
      samples = [];
      return out;
    },
    flush() {
      const out = samples;
      samples = [];
      return out;
    },
    reset() {
      last = null;
      samples = [];
    },
  };
}
