/** Đỏ gạch, đã chia cho độ sáng của chính nó. */
const BRICK = [1.42, 0.86, 0.73];

const unit = (v: number) => Math.min(Math.max(v, 0), 1);

/**
 * Mái đỏ tươi ngả về đỏ gạch, hơi tối đi, để không tranh màu với chấm đỏ của nơi cần cứu. Mái ngói ngả cam và mọi sắc khác
 * giữ nguyên; giữa hai loại thì đổi dần theo sắc và độ tươi, nên hai mái gần giống nhau không ra hai màu khác hẳn.
 */
export function calmRoof([r, g, b]: number[]): [number, number, number] {
  const [top, low] = [Math.max(r, g, b), Math.min(r, g, b)];
  if (r < top || top === low) return [r, g, b];
  // -1 là tím, 0 là đỏ thuần, 0,25 trở lên là ngói.
  const hue = (g - b) / (top - low);
  const w = unit((0.25 - hue) / 0.2) * unit((1 + hue) / 0.4) * unit((1 - low / top - 0.45) / 0.2);
  const lum = (r * 0.3 + g * 0.59 + b * 0.11) * 0.88;
  return [r + (lum * BRICK[0] - r) * w, g + (lum * BRICK[1] - g) * w, b + (lum * BRICK[2] - b) * w];
}
