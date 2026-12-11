/** Hộp đo hiệu năng cho máy demo: mở trang với `?debug=1`. Thuần chữ và số, không đụng WebGL nên kiểm thử được. */

export type DebugReading = {
  /** Thời gian trung bình một khung gần đây (ms); 0 nếu chưa có khung nào. */
  frameMs: number;
  /** Số lần vẽ và số tam giác của lần vẽ gần nhất (chỉ cảnh sa bàn, không tính bản đồ nền). */
  calls: number;
  triangles: number;
  qualityLabel: string;
  /** Bản đồ đang nghỉ: không có hoạt cảnh nên không có khung mới để đo. */
  idle: boolean;
};

export function isDebugOn(search: string): boolean {
  return new URLSearchParams(search).get("debug") === "1";
}

const decimal = (n: number) => n.toFixed(1).replace(".", ",");
const thousands = (n: number) => Math.round(n).toString().replace(/\B(?=(\d{3})+(?!\d))/g, ".");

export function debugLinesVi(r: DebugReading): string[] {
  const first = r.idle
    ? "đang nghỉ (không có hoạt cảnh)"
    : r.frameMs > 0
      ? `${decimal(r.frameMs)} ms (${Math.round(1000 / r.frameMs)} khung/giây)`
      : "chưa có khung";
  return [first, `lần vẽ: ${r.calls}`, `tam giác: ${thousands(r.triangles)}`, `chất lượng: ${r.qualityLabel}`];
}
