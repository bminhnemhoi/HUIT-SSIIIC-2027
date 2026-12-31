/** Đo nhịp khung hình trong vài giây đầu ở 3D (F40 T058). Hàm thuần tách riêng để kiểm thử không cần trình duyệt. */

export const PROBE_MS = 5_000;
export const SLOW_FPS = 30; // [Mục tiêu] dưới mức này thì đề nghị chuyển 2D

/** Số khung mỗi giây ở khoảng cách giữa hai khung trung vị; dưới hai khung thì `null`. */
export function medianFps(stamps: readonly number[]): number | null {
  if (stamps.length < 2) return null;
  const gaps = stamps.slice(1).map((t, i) => t - stamps[i]).sort((a, b) => a - b);
  const mid = gaps[gaps.length >> 1];
  return mid > 0 ? 1000 / mid : null;
}

/** Ghi giờ từng khung trong `ms` rồi gọi `done`. Trả hàm dừng. Thẻ bị ẩn giữa chừng thì bỏ lượt đo. */
export function probeFps(done: (fps: number) => void, ms = PROBE_MS): () => void {
  const stamps: number[] = [];
  let id = 0;
  const tick = (t: number) => {
    if (document.hidden) return;
    stamps.push(t);
    if (t - stamps[0] < ms) {
      id = requestAnimationFrame(tick);
      return;
    }
    const fps = medianFps(stamps);
    if (fps !== null) done(fps);
  };
  id = requestAnimationFrame(tick);
  return () => cancelAnimationFrame(id);
}
