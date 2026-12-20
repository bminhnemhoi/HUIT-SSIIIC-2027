/** Dải đường và cầu dựng từ mạng đường thật. Cầu được nâng lên khỏi mặt nước, có thành cầu và trụ. */
import { BufferAttribute, BufferGeometry } from "three";
import type { Net, NetEdge } from "./network";

/** Nửa bề rộng (m) theo hạng đường. */
export const HALF_WIDTH = [6.2, 4.6, 3.4, 2.3, 1.7, 1.3] as const;
const DECK_M = 4.2;
const RAMP_M = 70;
const STEP_M = 14;

/** Chia nhỏ đường gấp khúc để bám mặt đất. Mỗi điểm: x, y, quãng đường đã đi. */
export function resample(pts: [number, number][], step: number): [number, number, number][] {
  const out: [number, number, number][] = [[pts[0][0], pts[0][1], 0]];
  let s = 0;
  for (let i = 1; i < pts.length; i++) {
    const [ax, ay] = pts[i - 1];
    const [bx, by] = pts[i];
    const l = Math.hypot(bx - ax, by - ay);
    if (l < 1e-3) continue;
    const k = Math.max(1, Math.ceil(l / step));
    for (let j = 1; j <= k; j++) out.push([ax + ((bx - ax) * j) / k, ay + ((by - ay) * j) / k, s + (l * j) / k]);
    s += l;
  }
  return out;
}

/** Khoảng cách từ mỗi nút cầu tới đầu cầu gần nhất: đầu cầu nằm sát đường, giữa cầu lên cao. */
export function bridgeRamp(net: Net): Map<number, number> {
  const d = new Map<number, number>();
  const queue: number[] = [];
  for (const e of net.edges) {
    if (!e.bridge) continue;
    for (const n of [e.a, e.b]) {
      if (d.has(n)) continue;
      const end = net.at[n].length === 1 || net.at[n].some((k) => !net.edges[k].bridge);
      d.set(n, end ? 0 : Infinity);
      if (end) queue.push(n);
    }
  }
  while (queue.length) {
    const n = queue.shift()!;
    for (const k of net.at[n]) {
      const e = net.edges[k];
      if (!e.bridge) continue;
      const o = e.a === n ? e.b : e.a;
      const v = d.get(n)! + e.m;
      if (v < (d.get(o) ?? Infinity)) {
        d.set(o, v);
        queue.push(o);
      }
    }
  }
  return d;
}

const ease = (x: number) => {
  const t = Math.min(Math.max(x, 0), 1);
  return t * t * (3 - 2 * t);
};

export function buildRoads(net: Net, zAt: (x: number, y: number) => number): { flat: BufferGeometry; deck: BufferGeometry } {
  const ramp = bridgeRamp(net);
  const make = (edges: NetEdge[], bridge: boolean) => {
    const pos: number[] = [];
    const road: number[] = [];
    const idx: number[] = [];
    const v = (x: number, y: number, z: number, a: number, s: number, h: number, r: number) => {
      pos.push(x, y, z);
      road.push(a, s, h, r);
      return pos.length / 3 - 1;
    };
    for (const e of edges) {
      const half = HALF_WIDTH[e.rank] + (bridge ? 0.5 : 0);
      const p = resample(e.pts, STEP_M);
      const total = p[p.length - 1][2];
      const za = zAt(p[0][0], p[0][1]);
      const zb = zAt(p[p.length - 1][0], p[p.length - 1][1]);
      let prev: number[] | null = null;
      p.forEach(([x, y, s], i) => {
        const a = p[Math.max(i - 1, 0)];
        const b = p[Math.min(i + 1, p.length - 1)];
        const l = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1;
        const nx = -(b[1] - a[1]) / l;
        const ny = (b[0] - a[0]) / l;
        if (!bridge) {
          // Hai đầu kéo dài thêm một chút để các ngả rẽ khít nhau.
          const ext = i === 0 ? -half * 0.6 : i === p.length - 1 ? half * 0.6 : 0;
          const cx = x + ny * ext;
          const cy = y - nx * ext;
          const z = zAt(x, y) + 0.06;
          const cur = [v(cx - nx * half, cy - ny * half, z, -half, s, half, e.rank), v(cx + nx * half, cy + ny * half, z, half, s, half, e.rank)];
          if (prev) idx.push(prev[0], cur[0], prev[1], prev[1], cur[0], cur[1]);
          prev = cur;
          return;
        }
        const near = Math.min((ramp.get(e.a) ?? 0) + s, (ramp.get(e.b) ?? 0) + total - s);
        const base = za + (zb - za) * (total ? s / total : 0);
        const z = Math.max(base, zAt(x, y)) + 0.1 + DECK_M * ease(near / RAMP_M);
        const at = (side: number, dz: number, rank: number) => v(x + nx * half * side, y + ny * half * side, z + dz, half * side, s, half, rank);
        const w = 1 + 0.25 / half;
        // Mặt cầu, hai thành trong, hai thành ngoài (hạng -1 là bê tông).
        const cur = [at(-1, 0, e.rank), at(1, 0, e.rank), at(-1, 0.85, -1), at(-1, 0, -1), at(1, 0.85, -1), at(1, 0, -1), at(-w, 0.85, -1), at(-w, -1.1, -1), at(w, 0.85, -1), at(w, -1.1, -1)];
        if (prev) {
          for (const [m, n] of [
            [0, 1],
            [2, 3],
            [4, 5],
            [6, 7],
            [8, 9],
            [2, 6],
            [4, 8],
            [7, 9],
          ])
            idx.push(prev[m], cur[m], prev[n], prev[n], cur[m], cur[n]);
        }
        prev = cur;
        if (i % 2 === 1 && near > 12) {
          const tx = (b[0] - a[0]) / l;
          const ty = (b[1] - a[1]) / l;
          for (const side of [-0.55, 0.55]) {
            const c = [
              [-0.6, -0.6],
              [0.6, -0.6],
              [0.6, 0.6],
              [-0.6, 0.6],
            ].map(([f, g]) => [x + nx * (half * side + g) + tx * f, y + ny * (half * side + g) + ty * f]);
            for (let q = 0; q < 4; q++) {
              const m = c[q];
              const n = c[(q + 1) % 4];
              const k = [v(m[0], m[1], base - 4, 0, s, half, -1), v(n[0], n[1], base - 4, 0, s, half, -1), v(n[0], n[1], z - 1, 0, s, half, -1), v(m[0], m[1], z - 1, 0, s, half, -1)];
              idx.push(k[0], k[1], k[2], k[0], k[2], k[3]);
            }
          }
        }
      });
    }
    const g = new BufferGeometry();
    g.setAttribute("position", new BufferAttribute(new Float32Array(pos), 3));
    g.setAttribute("aRoad", new BufferAttribute(new Float32Array(road), 4));
    g.setIndex(new BufferAttribute(new Uint32Array(idx), 1));
    return g;
  };
  // Đường lớn vẽ sau để đè lên đường nhỏ ở ngã rẽ.
  const order = [...net.edges].sort((a, b) => b.rank - a.rank);
  return {
    flat: make(
      order.filter((e) => !e.bridge),
      false,
    ),
    deck: make(
      order.filter((e) => e.bridge),
      true,
    ),
  };
}
