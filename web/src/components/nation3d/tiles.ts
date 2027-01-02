/** Ô dữ liệu cả nước: giải mã nhà và độ cao. Hàm thuần, định dạng ghi ở đầu data/tools/vn3d/houses.py. */

export const HOUSE_Z = 14;
export const DEM_Z = 12;
export const EARTH_M = 6378137;

export type HouseTile = {
  n: number;
  /** Tâm nhà trong ô, 0–1, y từ bắc xuống nam. */
  x: Float32Array;
  y: Float32Array;
  /** Mét thật. */
  length: Float32Array;
  width: Float32Array;
  height: Float32Array;
  /** Radian, ngược chiều kim đồng hồ từ hướng đông. */
  angle: Float32Array;
  /** 1: chiều cao có trong nguồn; 0: ước tính để minh họa. */
  measured: Uint8Array;
  seed: Uint8Array;
};

export function parseHouseTile(buf: ArrayBuffer): HouseTile {
  const v = new DataView(buf);
  const n = v.getUint32(0, true);
  let o = 4;
  const u16 = (k: number) => {
    const out = new Float32Array(n);
    for (let i = 0; i < n; i++) out[i] = v.getUint16(o + i * 2, true) * k;
    o += n * 2;
    return out;
  };
  const u8 = () => {
    const out = new Uint8Array(buf, o, n);
    o += n;
    return out;
  };
  const x = u16(1 / 65536);
  const y = u16(1 / 65536);
  const length = u16(0.02);
  const width = u16(0.02);
  const angle = u16(Math.PI / 65536);
  const height = Float32Array.from(u8(), (h) => h / 10);
  const measured = u8();
  const seed = u8();
  o = Math.ceil(o / 4) * 4;
  const m = v.getUint32(o, true);
  for (let i = 0; i < m; i++) height[v.getUint32(o + 4 + i * 4, true)] = v.getUint16(o + 4 + m * 4 + i * 2, true) / 10;
  return { n, x, y, length, width, height, angle, measured, seed };
}

/** Giữ lại những căn nhà thỏa điều kiện. */
export function keepHouses(h: HouseTile, ok: (i: number) => boolean): HouseTile {
  const keep = Array.from({ length: h.n }, (_, i) => i).filter(ok);
  if (keep.length === h.n) return h;
  const f = (a: Float32Array) => Float32Array.from(keep, (i) => a[i]);
  const b = (a: Uint8Array) => Uint8Array.from(keep, (i) => a[i]);
  return { n: keep.length, x: f(h.x), y: f(h.y), length: f(h.length), width: f(h.width), height: f(h.height), angle: f(h.angle), measured: b(h.measured), seed: b(h.seed) };
}

const SLAB_M = 90;
const SLAB_RELIEF_M = 15;
/** Khối dài trên 90 m mà bốn góc chênh nhau trên 15 m là nền nhà nhận nhầm trên sườn núi. `side`: bề ngang ô (m); `z`: độ cao tại (x, y) của ô. */
export const withoutSlopeSlabs = (h: HouseTile, side: number, z: (x: number, y: number) => number) =>
  keepHouses(h, (i) => {
    if (h.length[i] < SLAB_M || h.measured[i]) return true;
    const [c, s] = [Math.cos(h.angle[i]), Math.sin(h.angle[i])];
    const at = [[1, 1], [1, -1], [-1, 1], [-1, -1]].map(([p, q]) => {
      const [a, b] = [(p * h.length[i]) / 2, (q * h.width[i]) / 2];
      return z(h.x[i] + (a * c - b * s) / side, h.y[i] - (a * s + b * c) / side);
    });
    return Math.max(...at) - Math.min(...at) < SLAB_RELIEF_M;
  });

/**
 * Độ cao (m) trong ô terrarium 256 điểm. Điểm thứ i là số đo ở TÂM ô vuông của nó, tức vị trí (i + 0,5)/256 của ô: tệp được dựng
 * như vậy và MapLibre cũng vẽ như vậy. Đặt nhầm vào mép thì mọi vật lệch 18 m theo phương ngang, trên sườn dốc thành chìm hoặc lơ lửng.
 */
export function demAt(px: Uint8ClampedArray, fx: number, fy: number): number {
  const c = Math.min(Math.max(fx * 256 - 0.5, 0), 254.999);
  const r = Math.min(Math.max(fy * 256 - 0.5, 0), 254.999);
  const [i, j] = [Math.floor(c), Math.floor(r)];
  const at = (a: number, b: number) => {
    const k = (b * 256 + a) * 4;
    return px[k] * 256 + px[k + 1] + px[k + 2] / 256 - 32768;
  };
  const [u, w] = [c - i, r - j];
  return (at(i, j) * (1 - u) + at(i + 1, j) * u) * (1 - w) + (at(i, j + 1) * (1 - u) + at(i + 1, j + 1) * u) * w;
}

/** Các ô z14 phủ khung nhìn, gần tâm trước, tối đa `cap` ô. `c`: tâm nhìn (tọa độ Mercator 0–1). */
export function tilesAround(box: { x0: number; y0: number; x1: number; y1: number }, c: { x: number; y: number }, cap: number): { x: number; y: number }[] {
  const N = 2 ** HOUSE_Z;
  const [cx, cy] = [c.x * N, c.y * N];
  // Nghiêng máy quay thì khung nhìn kéo dài tới chân trời: chỉ xét vùng đủ chứa `cap` ô quanh tâm.
  const r = Math.ceil(Math.sqrt(cap)) + 1;
  const out: { x: number; y: number; d: number }[] = [];
  for (let y = Math.max(Math.floor(box.y0 * N), Math.floor(cy) - r); y <= Math.min(Math.floor(box.y1 * N), Math.floor(cy) + r); y++)
    for (let x = Math.max(Math.floor(box.x0 * N), Math.floor(cx) - r); x <= Math.min(Math.floor(box.x1 * N), Math.floor(cx) + r); x++)
      out.push({ x, y, d: Math.hypot(x + 0.5 - cx, y + 0.5 - cy) });
  return out.sort((a, b) => a.d - b.d).slice(0, cap);
}
