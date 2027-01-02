/** Tấm độ dốc mặt sóng, ghép liền bốn phía: tổng mọi đoàn sóng theo phổ gió Phillips. Tính một lần lúc mở bản đồ. */
import { DataTexture, LinearFilter, LinearMipmapLinearFilter, RGFormat, RepeatWrapping, UnsignedByteType } from "three";

export const RIPPLE_N = 256;
/** Số bước sóng ngắn nhất nằm vừa một cạnh tấm. */
const MODES = 56;
/** Bước sóng dài nhất còn mạnh, tính theo số bước trên một cạnh. */
const PEAK = 5;
/** Độ dốc bằng bao nhiêu lần độ lệch chuẩn thì chạm trần một byte. */
export const RIPPLE_SPAN = 4;

/** Hai byte mỗi điểm: độ dốc theo x và y, 128 là phẳng, đã chia cho độ lệch chuẩn. */
export function rippleSlopes(n = RIPPLE_N): Uint8Array {
  let seed = 20261224;
  const random = () => {
    seed = (seed + 0x6d2b79f5) | 0;
    let t = Math.imul(seed ^ (seed >>> 15), 1 | seed);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
  const w = 2 * MODES + 1;
  // Hệ số phức của (dốc x) + i (dốc y).
  const [re, im] = [new Float64Array(w * w), new Float64Array(w * w)];
  for (let ky = 0; ky <= MODES; ky++)
    for (let kx = -MODES; kx <= MODES; kx++) {
      const k = Math.hypot(kx, ky);
      if (k < 2 || k > MODES || (ky === 0 && kx < 0)) continue;
      const along = kx / k;
      const h = (Math.sqrt(-2 * Math.log(1 - random())) * Math.exp(-0.5 * (PEAK / k) ** 2) * (0.22 + 0.78 * along * along)) / (k * k);
      const a = 2 * Math.PI * random();
      const [c, s] = [h * Math.cos(a), h * Math.sin(a)];
      // i(kx + i ky)h ở k, và liên hợp của h ở -k, để hai độ dốc đều là số thực.
      for (const [sign, hs] of [[1, s], [-1, -s]] as const) {
        const [u, v] = [sign * kx, sign * ky];
        const at = (v + MODES) * w + u + MODES;
        re[at] = -u * hs - v * c;
        im[at] = u * c - v * hs;
      }
    }
  const cos = Float64Array.from({ length: n }, (_, i) => Math.cos((2 * Math.PI * i) / n));
  const sin = Float64Array.from({ length: n }, (_, i) => Math.sin((2 * Math.PI * i) / n));
  const out = new Float32Array(n * n * 2);
  const [rr, ri] = [new Float64Array(w), new Float64Array(w)];
  let sum = 0;
  for (let y = 0; y < n; y++) {
    rr.fill(0);
    ri.fill(0);
    for (let v = 0; v < w; v++) {
      const p = (((v - MODES) * y) % n + n) % n;
      const [c, s] = [cos[p], sin[p]];
      for (let u = 0, at = v * w; u < w; u++, at++) {
        rr[u] += re[at] * c - im[at] * s;
        ri[u] += re[at] * s + im[at] * c;
      }
    }
    for (let x = 0; x < n; x++) {
      let [a, b] = [0, 0];
      for (let u = 0, p = (((-MODES * x) % n) + n) % n; u < w; u++, p = (p + x) % n) {
        a += rr[u] * cos[p] - ri[u] * sin[p];
        b += rr[u] * sin[p] + ri[u] * cos[p];
      }
      out[(y * n + x) * 2] = a;
      out[(y * n + x) * 2 + 1] = b;
      sum += a * a + b * b;
    }
  }
  const unit = 127 / RIPPLE_SPAN / Math.sqrt(sum / (n * n * 2));
  return Uint8Array.from(out, (v) => Math.max(1, Math.min(255, Math.round(128 + v * unit))));
}

export function rippleTexture() {
  const t = new DataTexture(rippleSlopes(), RIPPLE_N, RIPPLE_N, RGFormat, UnsignedByteType);
  Object.assign(t, { wrapS: RepeatWrapping, wrapT: RepeatWrapping, minFilter: LinearMipmapLinearFilter, magFilter: LinearFilter, generateMipmaps: true, anisotropy: 8, unpackAlignment: 1, needsUpdate: true });
  return t;
}
