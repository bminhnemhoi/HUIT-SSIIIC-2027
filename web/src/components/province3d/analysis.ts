/** Hai phép tính cho chỉ huy: khoanh một vùng để đếm, và tìm những cụm nhà không còn đường khô để vào. */
import { raisedDepth } from "./flood";
import { WET_M, edgeDepth, type Net } from "./network";

export type Pt = [number, number];
type HouseSet = { n: number; x: Float32Array; y: Float32Array; depth: Uint8Array; free: Float32Array };
/** Độ sâu dùng để đếm cho từng lớp dữ liệu (m), khớp `CLASS_DEPTH_M`. */
const DEPTH_M = [0, 0.3, 0.75, 1.5, 3, 4.5] as const;

export const houseDepth = (h: HouseSet, i: number, day: number, rise: number) => raisedDepth(DEPTH_M[h.depth[day * h.n + i]], h.free[day * h.n + i], rise);

/** Điểm có nằm trong vùng khoanh không (luật chẵn lẻ, vùng tự cắt vẫn đếm được). */
export function inside(poly: Pt[], x: number, y: number): boolean {
  let hit = false;
  for (let i = 0, j = poly.length - 1; i < poly.length; j = i++) {
    const [xi, yi] = poly[i];
    const [xj, yj] = poly[j];
    if (yi > y !== yj > y && x < ((xj - xi) * (y - yi)) / (yj - yi) + xi) hit = !hit;
  }
  return hit;
}

export type AreaCount = { houses: number; flooded: number; levels: [number, number, number] };

/** Số nhà trong vùng khoanh và số nhà ngập theo ba mức. */
export function countArea(h: HouseSet, poly: Pt[], day: number, rise: number): AreaCount {
  const out: AreaCount = { houses: 0, flooded: 0, levels: [0, 0, 0] };
  if (poly.length < 3) return out;
  const xs = poly.map((p) => p[0]);
  const ys = poly.map((p) => p[1]);
  const [x0, x1, y0, y1] = [Math.min(...xs), Math.max(...xs), Math.min(...ys), Math.max(...ys)];
  for (let i = 0; i < h.n; i++) {
    const [x, y] = [h.x[i], h.y[i]];
    if (x < x0 || x > x1 || y < y0 || y > y1 || !inside(poly, x, y)) continue;
    out.houses++;
    const d = houseDepth(h, i, day, rise);
    if (d <= 0.04) continue;
    out.flooded++;
    out.levels[d < 1 ? 0 : d < 2 ? 1 : 2]++;
  }
  return out;
}

/** Bỏ bớt điểm của nét vẽ tay: chỉ giữ điểm cách điểm trước ít nhất `gap`. */
export function thin(pts: Pt[], gap: number): Pt[] {
  const out: Pt[] = [];
  for (const p of pts) {
    const q = out[out.length - 1];
    if (!q || Math.hypot(p[0] - q[0], p[1] - q[1]) >= gap) out.push(p);
  }
  return out;
}

export type CutOff = {
  /** Đoạn đường ngập từ 0,5 m. */
  blocked: number[];
  /** Cụm từ `minHouses` nhà trở lên, đông nhất trước. */
  groups: { at: Pt; houses: number }[];
  /** Tổng số nhà không có đường khô ra ngoài, kể cả nhà lẻ. */
  houses: number;
};

/**
 * Cụm nhà bị cô lập: từ ngả đường gần nhà không đi được ra rìa vùng dữ liệu mà không qua đoạn ngập từ 0,5 m.
 * `only`: chỉ đếm những căn được đánh dấu. `houseNode`: ngả đường gần nhất của từng nhà (-1 khi quá xa đường, không kết luận được).
 */
export function cutOff(net: Net, h: HouseSet, houseNode: Int32Array, extent: [number, number, number, number], day: number, rise: number, only?: Uint8Array, minHouses = 20): CutOff {
  const n = net.x.length;
  const open = net.edges.map((e) => edgeDepth(e, day, rise) < WET_M);
  const [x0, y0, x1, y1] = extent;
  const free = new Uint8Array(n);
  const queue: number[] = [];
  for (let i = 0; i < n; i++)
    if (net.main[i] && Math.min(net.x[i] - x0, x1 - net.x[i], net.y[i] - y0, y1 - net.y[i]) < 400) {
      free[i] = 1;
      queue.push(i);
    }
  for (let k = 0; k < queue.length; k++)
    for (const ei of net.at[queue[k]]) {
      const e = net.edges[ei];
      const j = e.a === queue[k] ? e.b : e.a;
      if (!open[ei] || free[j]) continue;
      free[j] = 1;
      queue.push(j);
    }
  // Gom thành "ốc đảo": các ngả đường còn đi lại được với nhau nhưng không ra ngoài được.
  const group = new Int32Array(n).fill(-1);
  let count = 0;
  for (let i = 0; i < n; i++) {
    if (free[i] || !net.main[i] || group[i] >= 0) continue;
    const g = count++;
    const q = [i];
    group[i] = g;
    for (let k = 0; k < q.length; k++)
      for (const ei of net.at[q[k]]) {
        const e = net.edges[ei];
        const j = e.a === q[k] ? e.b : e.a;
        if (!open[ei] || group[j] >= 0) continue;
        group[j] = g;
        q.push(j);
      }
  }
  const sum = Array.from({ length: count }, () => ({ x: 0, y: 0, houses: 0 }));
  for (let i = 0; i < h.n; i++) {
    const g = houseNode[i] < 0 || (only && !only[i]) ? -1 : group[houseNode[i]];
    if (g < 0) continue;
    sum[g].x += h.x[i];
    sum[g].y += h.y[i];
    sum[g].houses++;
  }
  const groups = sum
    .filter((s) => s.houses >= minHouses)
    .map((s) => ({ at: [s.x / s.houses, s.y / s.houses] as Pt, houses: s.houses }))
    .sort((a, b) => b.houses - a.houses);
  return { blocked: open.flatMap((ok, i) => (ok ? [] : [i])), groups, houses: sum.reduce((a, g) => a + g.houses, 0) };
}

/** Ngả đường gần nhất của từng nhà, tìm theo ô lưới 200 m; xa quá 400 m thì trả -1. */
export function houseNodes(net: Net, h: HouseSet): Int32Array {
  const CELL = 200;
  const grid = new Map<string, number[]>();
  for (let i = 0; i < net.x.length; i++) {
    if (!net.main[i]) continue;
    const k = `${Math.floor(net.x[i] / CELL)}:${Math.floor(net.y[i] / CELL)}`;
    const c = grid.get(k);
    if (c) c.push(i);
    else grid.set(k, [i]);
  }
  const out = new Int32Array(h.n).fill(-1);
  for (let i = 0; i < h.n; i++) {
    const [cx, cy] = [Math.floor(h.x[i] / CELL), Math.floor(h.y[i] / CELL)];
    let best = 400;
    for (let dx = -2; dx <= 2; dx++)
      for (let dy = -2; dy <= 2; dy++)
        for (const j of grid.get(`${cx + dx}:${cy + dy}`) ?? []) {
          const d = Math.hypot(net.x[j] - h.x[i], net.y[j] - h.y[i]);
          if (d < best) {
            best = d;
            out[i] = j;
          }
        }
  }
  return out;
}
