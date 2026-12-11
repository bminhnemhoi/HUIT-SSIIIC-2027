/**
 * Nhận diện kiểu khu vực cho sa bàn 3D (F40, việc "sa bàn 3D" của #41). Hàm thuần, không phụ thuộc bản đồ hay WebGL.
 * Ngưỡng ở đây là điểm xuất phát, sẽ hiệu chỉnh bằng mẫu thật của tệp nền Đắk Lắk (xem docs thiết kế mục 3).
 */
export type AreaKind = "dothi_dong" | "dancu_thua" | "nongthon" | "rungnui";

export const KIND_LABEL_VI: Record<AreaKind, string> = {
  dothi_dong: "Đô thị đông",
  dancu_thua: "Dân cư thưa",
  nongthon: "Nông thôn, đồng ruộng",
  rungnui: "Rừng núi",
};

/** Đặc trưng đo trong vùng quanh điểm nhấn; mọi tỷ lệ nằm trong [0, 1]. */
export type AreaFeatures = {
  /** Diện tích chân nhà chia diện tích vùng. */
  coverage: number;
  /** Số nhà. */
  count: number;
  /** Tỷ lệ nhà từ 4 tầng trở lên (chiều cao từ 12 m). */
  tallShare: number;
  /** Tỷ lệ nhà có thuộc tính chiều cao (để biết dữ liệu thật đến đâu). */
  heightKnown: number;
  farmShare: number;
  forestShare: number;
  /** Độ dốc trung bình (độ) và chênh cao (m) từ mẫu DEM. */
  slopeDeg: number;
  reliefM: number;
};

export type AreaResult = {
  /** `null` khi dữ liệu quá ít để nói một kiểu nào. */
  kind: AreaKind | null;
  scores: Record<AreaKind, number>;
  /** Chênh lệch giữa hai điểm cao nhất. */
  confidence: number;
  /** Dưới ngưỡng thì giao diện ghi "chưa chắc" và nhấn mạnh nút Đổi kiểu. */
  uncertain: boolean;
};

export const MIN_SCORE = 0.2;
export const UNCERTAIN_BELOW = 0.15;

const clamp01 = (x: number) => Math.min(1, Math.max(0, x));
const ramp = (x: number, lo: number, hi: number) => clamp01((x - lo) / (hi - lo));

export function scoreKinds(f: AreaFeatures): Record<AreaKind, number> {
  const crowded = ramp(f.coverage, 0.12, 0.3);
  const built = ramp(f.coverage, 0.008, 0.04);
  const open = 1 - ramp(f.coverage, 0.05, 0.15);
  return {
    dothi_dong: 0.6 * crowded + 0.25 * ramp(f.count, 40, 120) + 0.15 * ramp(f.tallShare, 0.02, 0.15),
    dancu_thua: built * (1 - ramp(f.coverage, 0.06, 0.2)),
    nongthon: ramp(f.farmShare, 0.2, 0.6) * (0.6 + 0.4 * open) * open,
    rungnui: (0.7 * ramp(f.forestShare, 0.25, 0.6) + 0.3 * Math.max(ramp(f.slopeDeg, 6, 18), ramp(f.reliefM, 40, 150))) * open,
  };
}

export function classifyArea(f: AreaFeatures): AreaResult {
  const scores = scoreKinds(f);
  const ranked = (Object.entries(scores) as [AreaKind, number][]).sort((a, b) => b[1] - a[1]);
  const [top, second] = ranked;
  const confidence = top[1] - second[1];
  const enough = top[1] >= MIN_SCORE;
  return {
    kind: enough ? top[0] : null,
    scores,
    confidence,
    uncertain: !enough || confidence < UNCERTAIN_BELOW,
  };
}
