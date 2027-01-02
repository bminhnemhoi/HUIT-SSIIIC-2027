/**
 * Ba bậc độ tin cậy C của sự vụ (F13 T031, AC-F13-20). Ngưỡng [Mục tiêu], chưa hiệu chỉnh trên tập giữ riêng
 * (specs/013-human-review-override/research.md R8):
 * - Thấp: C < 0,25 (bằng LOW_CREDIBILITY ở backend/src/cuunan/triage/scoring.py).
 * - Vừa: 0,25 ≤ C < 0,65.
 * - Cao: C ≥ 0,65 (nền 0,20 + nhất quán 0,15 + gọi lại xác nhận 0,30; một tin đơn lẻ chưa gọi lại tối đa 0,55).
 */
export type CredibilityBand = "cao" | "vua" | "thap";

export const CREDIBILITY_BAND_VI: Record<CredibilityBand, string> = {
  cao: "Cao",
  vua: "Vừa",
  thap: "Thấp",
};

export const CREDIBILITY_LOW = 0.25;
export const CREDIBILITY_HIGH = 0.65;

/**
 * Bậc của C trong [0; 1]. Làm tròn về 2 chữ số thập phân TRƯỚC khi so để tổng trọng số (0,2 + 0,15 + 0,3 =
 * 0,6499…) không rớt khỏi bậc Cao. Giá trị thiếu hoặc không phải số thì trả `null` (giao diện không hiện dòng này).
 */
export function credibilityBand(c: number | null | undefined): CredibilityBand | null {
  if (typeof c !== "number" || !Number.isFinite(c)) return null;
  const rounded = Math.round(c * 100) / 100;
  if (rounded >= CREDIBILITY_HIGH) return "cao";
  return rounded >= CREDIBILITY_LOW ? "vua" : "thap";
}
