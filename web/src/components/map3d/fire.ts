/**
 * Cháy rừng minh họa: lửa bén từ một điểm rồi lan theo "trường thời điểm cháy tới" tính một lần trên lưới thô (đường đi ngắn
 * nhất có hướng, Dijkstra tám hướng). Tốc độ lan nhân với hệ số gió (thổi về đông) và hệ số độ dốc (lên dốc nhanh, xuống dốc
 * chậm). Các hệ số chỉ để hình ảnh hợp lý, KHÔNG phải mô hình Rothermel đã hiệu chỉnh và không dựa trên nhiên liệu hay độ ẩm
 * thật. Mỗi cây ở một trong ba trạng thái theo thời gian: chưa cháy, đang cháy (BURN_S giây), cháy trụi. Logic thuần.
 */
import { at, type Elevation } from "./elevation";
import type { EventLevel } from "./events";

/** Số nút mỗi chiều (lẻ để có nút ngay tâm). */
export const FIRE_GRID = 65;
export const FIRE_HALF_M = 250;
/** Tốc độ lan trên nền phẳng, không gió (m/s mô phỏng), theo mức. */
export const FIRE_RATE_M_S: Record<EventLevel, number> = { 1: 0.5, 2: 1, 3: 1.8 };
/** Gió thổi về đông (+x): tốc độ nhân từ 1 − WIND_BIAS (ngược gió) tới 1 + WIND_BIAS (xuôi gió). */
const WIND_BIAS = 0.4;
/** Mỗi cây cháy trong bấy nhiêu giây mô phỏng rồi trụi. */
export const BURN_S = 25;
/** Giây mô phỏng mỗi giây thật. */
export const FIRE_TIME_SCALE = 8;
/** Thời điểm (giây mô phỏng) hiện ra khi tắt chuyển động và dùng để đếm nhà, cây bị cháy tới. */
export const STATIC_FIRE_S = 120;

/** `chay`: màu than và tro (cây cháy trụi, đất cháy sém). Màu lửa nằm trong shader và luôn kèm khói, mô tả bằng chữ. */
export const FIRE_3D = { chay: "#2d2926", lua: "#f2701a" } as const;

export type FireOrigin = { x: number; z: number };
export type FireField = {
  origin: FireOrigin;
  /** Giây mô phỏng kể từ lúc châm lửa tới điểm (x, z) (nội suy song tuyến giữa các nút). */
  arrival: (x: number, z: number) => number;
  maxArrival: number;
  /** Thời điểm cây cuối cùng cháy trụi. */
  endS: number;
};

/** 0 chưa cháy, 1 đang cháy, 2 cháy trụi. */
export const treeState = (t: number, arrival: number): 0 | 1 | 2 => (t < arrival ? 0 : t < arrival + BURN_S ? 1 : 2);

const STEP = (2 * FIRE_HALF_M) / (FIRE_GRID - 1);
const nodeX = (i: number) => -FIRE_HALF_M + i * STEP;

function pickOrigin(ground: Elevation): FireOrigin {
  const r = FIRE_HALF_M * 0.5;
  let best: FireOrigin = { x: -0.35 * FIRE_HALF_M, z: 0.35 * FIRE_HALF_M };
  let bestH = at(ground, best.x, best.z);
  for (let a = 0; a < 64; a++) {
    const ang = (a / 64) * 2 * Math.PI;
    const p = { x: r * Math.cos(ang), z: r * Math.sin(ang) };
    const h = at(ground, p.x, p.z);
    if (h < bestH - 1e-3) {
      best = p;
      bestH = h;
    }
  }
  return best;
}

/** Hàng đợi ưu tiên nhị phân tối giản (khóa nhỏ nhất ra trước). */
class MinHeap {
  private keys: number[] = [];
  private vals: number[] = [];
  get size() {
    return this.keys.length;
  }
  push(key: number, val: number) {
    let i = this.keys.length;
    this.keys.push(key);
    this.vals.push(val);
    while (i > 0) {
      const p = (i - 1) >> 1;
      if (this.keys[p] <= this.keys[i]) break;
      this.swap(i, p);
      i = p;
    }
  }
  pop(): { key: number; val: number } {
    const top = { key: this.keys[0], val: this.vals[0] };
    const lastK = this.keys.pop() as number;
    const lastV = this.vals.pop() as number;
    if (this.keys.length > 0) {
      this.keys[0] = lastK;
      this.vals[0] = lastV;
      let i = 0;
      for (;;) {
        const l = 2 * i + 1;
        const r = l + 1;
        let m = i;
        if (l < this.keys.length && this.keys[l] < this.keys[m]) m = l;
        if (r < this.keys.length && this.keys[r] < this.keys[m]) m = r;
        if (m === i) break;
        this.swap(i, m);
        i = m;
      }
    }
    return top;
  }
  private swap(a: number, b: number) {
    [this.keys[a], this.keys[b]] = [this.keys[b], this.keys[a]];
    [this.vals[a], this.vals[b]] = [this.vals[b], this.vals[a]];
  }
}

// Mười sáu hướng (thêm nước đi quân mã) để mặt lửa tròn hơn tám hướng, vốn cho mặt lửa hình bát giác.
const NEIGHBOURS: ReadonlyArray<readonly [number, number]> = [
  [1, 0], [-1, 0], [0, 1], [0, -1], [1, 1], [1, -1], [-1, 1], [-1, -1],
  [2, 1], [2, -1], [-2, 1], [-2, -1], [1, 2], [1, -2], [-1, 2], [-1, -2],
];

export function createFireField(ground: Elevation, level: EventLevel, origin?: FireOrigin): FireField {
  const start = origin ?? pickOrigin(ground);
  const n = FIRE_GRID;
  const oi = Math.min(n - 1, Math.max(0, Math.round((start.x + FIRE_HALF_M) / STEP)));
  const oj = Math.min(n - 1, Math.max(0, Math.round((start.z + FIRE_HALF_M) / STEP)));
  const h = new Float32Array(n * n);
  for (let j = 0; j < n; j++) for (let i = 0; i < n; i++) h[j * n + i] = at(ground, nodeX(i), nodeX(j));
  const t = new Float32Array(n * n).fill(Infinity);
  const heap = new MinHeap();
  t[oj * n + oi] = 0;
  heap.push(0, oj * n + oi);
  const rate = FIRE_RATE_M_S[level];
  while (heap.size > 0) {
    const { key, val } = heap.pop();
    if (key > t[val]) continue;
    const i = val % n;
    const j = (val / n) | 0;
    for (const [di, dj] of NEIGHBOURS) {
      const ni = i + di;
      const nj = j + dj;
      if (ni < 0 || nj < 0 || ni >= n || nj >= n) continue;
      const dist = STEP * Math.hypot(di, dj);
      const dz = h[nj * n + ni] - h[val];
      const s = dz / dist;
      // Lên dốc nhanh (tăng theo độ dốc, trần 4 lần), xuống dốc chậm dần nhưng không dưới 0,35 lần.
      const slope = s >= 0 ? Math.min(4, 1 + 4 * s) : Math.max(0.35, 1 + 1.2 * s);
      const wind = 1 + WIND_BIAS * (di / Math.hypot(di, dj));
      const dt = dist / (rate * slope * wind);
      const k = nj * n + ni;
      if (key + dt < t[k]) {
        t[k] = key + dt;
        heap.push(t[k], k);
      }
    }
  }
  let maxArrival = 0;
  for (const v of t) maxArrival = Math.max(maxArrival, v);
  const arrival = (x: number, z: number) => {
    const fx = Math.min(n - 1.000001, Math.max(0, (x + FIRE_HALF_M) / STEP));
    const fz = Math.min(n - 1.000001, Math.max(0, (z + FIRE_HALF_M) / STEP));
    const i = Math.floor(fx);
    const j = Math.floor(fz);
    const u = fx - i;
    const v = fz - j;
    const a = t[j * n + i];
    const b = t[j * n + i + 1];
    const c = t[(j + 1) * n + i];
    const d = t[(j + 1) * n + i + 1];
    return (a * (1 - u) + b * u) * (1 - v) + (c * (1 - u) + d * u) * v;
  };
  return { origin: { x: nodeX(oi), z: nodeX(oj) }, arrival, maxArrival, endS: maxArrival + BURN_S };
}

export type FireStats = { houses: number; trees: number; burnedHouses: number; burnedTrees: number };

/** Số nhà và cây mà lửa đã lan tới sau `STATIC_FIRE_S` giây. */
export function fireStats(
  objects: readonly { type: string; x: number; z: number }[],
  ground: Elevation,
  level: EventLevel,
  origin?: FireOrigin,
): FireStats {
  const field = createFireField(ground, level, origin);
  const s: FireStats = { houses: 0, trees: 0, burnedHouses: 0, burnedTrees: 0 };
  for (const o of objects) {
    const house = o.type === "nha_thap" || o.type === "cao_oc";
    if (!house && o.type !== "cay") continue;
    const reached = field.arrival(o.x, o.z) <= STATIC_FIRE_S;
    if (house) {
      s.houses++;
      if (reached) s.burnedHouses++;
    } else {
      s.trees++;
      if (reached) s.burnedTrees++;
    }
  }
  return s;
}
