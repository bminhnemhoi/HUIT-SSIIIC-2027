/** Dải đường và cầu dựng từ mạng đường thật. Cầu được nâng lên khỏi mặt nước, có lan can và trụ. */
import { BufferAttribute, BufferGeometry } from "three";
import type { Net, NetEdge } from "./network";

/** Nửa bề rộng (m) theo hạng đường. */
export const HALF_WIDTH = [6.2, 4.6, 3.4, 2.3, 1.7, 1.3] as const;
const DECK_M = 4.2;
const RAMP_M = 70;
const STEP_M = 14;
/** Đường trên đất chia dày hơn cầu để mép đường bám được chỗ đất dốc ngang. */
const FLAT_STEP_M = 6;
const FLAT_LIFT_M = 0.12;
/** Bề dày bản mặt cầu và chiều cao trụ mẫu (m). */
const SLAB_M = 1.1;
const PIER_M = 7;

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
      const cut = net.open?.has(n) ?? false;
      const end = !cut && (net.at[n].length === 1 || net.at[n].some((k) => !net.edges[k].bridge));
      d.set(n, end ? 0 : cut ? RAMP_M : Infinity);
      if (end || cut) queue.push(n);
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

/** Khoảng trống (m) từ một điểm trên tim đường ra hai bên, theo hướng đường (tx, ty): bên phải rồi bên trái. */
export type Room = (x: number, y: number, tx: number, ty: number) => [number, number];
const REACH_M = 18;
/** Đi dọc đường mỗi mét ra xa căn nhà thì lòng đường được rộng lại chừng này mét: chỗ hẹp mở ra từ từ. */
const TAPER = 0.3;
const BUCKET_M = 40;

/** `boxes`: 6 số mỗi nhà: x, y, cos, sin, nửa dài, nửa rộng. */
export function roomBeside(boxes: ArrayLike<number>): Room {
  const grid = new Map<string, number[]>();
  for (let i = 0; i < boxes.length; i += 6) {
    const r = Math.hypot(boxes[i + 4], boxes[i + 5]) + REACH_M;
    for (let a = Math.floor((boxes[i] - r) / BUCKET_M); a <= Math.floor((boxes[i] + r) / BUCKET_M); a++)
      for (let b = Math.floor((boxes[i + 1] - r) / BUCKET_M); b <= Math.floor((boxes[i + 1] + r) / BUCKET_M); b++) {
        const k = `${a}:${b}`;
        const l = grid.get(k);
        if (l) l.push(i);
        else grid.set(k, [i]);
      }
  }
  return (x, y, tx, ty) => {
    const out: [number, number] = [Infinity, Infinity];
    for (const i of grid.get(`${Math.floor(x / BUCKET_M)}:${Math.floor(y / BUCKET_M)}`) ?? []) {
      const [dx, dy, c, s, l, w] = [boxes[i] - x, boxes[i + 1] - y, boxes[i + 2], boxes[i + 3], boxes[i + 4], boxes[i + 5]];
      const across = dy * tx - dx * ty;
      const side = across > 0 ? 1 : 0;
      // Căn này không thể gần hơn chỗ hẹp nhất đã thấy thì khỏi tính bốn góc: phố cổ có hàng trăm căn mỗi ô.
      const size = l + w;
      if (Math.abs(across) - size + TAPER * Math.max(Math.abs(dx * tx + dy * ty) - size, 0) >= Math.min(out[side], REACH_M)) continue;
      const sign = side ? 1 : -1;
      // Bốn góc nhà theo trục dọc đường (t) và ngang đường (o).
      const corner = [[l, w], [-l, w], [-l, -w], [l, -w]].map(([p, q]) => {
        const [cx, cy] = [dx + p * c - q * s, dy + p * s + q * c];
        return [cx * tx + cy * ty, (cy * tx - cx * ty) * sign];
      });
      let gap = Infinity;
      corner.forEach(([t, o], j) => {
        gap = Math.min(gap, o + TAPER * Math.abs(t));
        // Cạnh nhà chạy ngang qua điểm đang xét: chỗ gần nhất nằm giữa hai góc.
        const [t1, o1] = corner[(j + 1) % 4];
        if (t * t1 < 0) gap = Math.min(gap, o + ((o1 - o) * t) / (t - t1));
      });
      out[side] = Math.min(out[side], Math.max(gap, 0));
    }
    return out;
  };
}

/** Hai mép đường (m, tính từ tim) sao cho không ăn vào nhà. Hẹp một bên thì nhích sang bên trống, tối đa 2 m. */
export function edgesOf(half: number, [right, left]: [number, number]): [number, number] {
  const [r, l] = [right - 0.5, left - 0.5];
  const side = (mine: number, other: number) => Math.max(Math.min(mine, half + Math.min(Math.max(half - other, 0), 2)), half * 0.3);
  return [side(r, l), side(l, r)];
}

const ease = (x: number) => {
  const t = Math.min(Math.max(x, 0), 1);
  return t * t * (3 - 2 * t);
};

type Roads = { flat: BufferGeometry; deck: BufferGeometry; /** Lan can và trụ, 8 số mỗi cái: x, y, z, góc, co giãn dài, ngang, cao, độ dốc. */ rails: number[]; piers: number[] };

export function buildRoads(net: Net, zAt: (x: number, y: number) => number, room?: Room): Roads {
  const steps = roadSteps(net, zAt, room);
  for (;;) {
    const r = steps.next();
    if (r.done) return r.value;
  }
}

/** Như `buildRoads` nhưng dừng sau mỗi đoạn đường, để nơi gọi chia việc ra nhiều khung hình. */
export function* roadSteps(net: Net, zAt: (x: number, y: number) => number, room?: Room): Generator<void, Roads> {
  const ramp = bridgeRamp(net);
  const rails: number[] = [];
  const piers: number[] = [];
  const make = function* (edges: NetEdge[], bridge: boolean): Generator<void, BufferGeometry> {
    const pos: number[] = [];
    const road: number[] = [];
    const idx: number[] = [];
    const v = (x: number, y: number, z: number, a: number, s: number, h: number, r: number) => {
      pos.push(x, y, z);
      road.push(a, s, h, r);
      return pos.length / 3 - 1;
    };
    for (const e of edges) {
      yield;
      const half = HALF_WIDTH[e.rank] + (bridge ? 0.5 : 0);
      const p = resample(e.pts, bridge ? STEP_M : FLAT_STEP_M);
      const total = p[p.length - 1][2];
      const za = zAt(p[0][0], p[0][1]);
      const zb = zAt(p[p.length - 1][0], p[p.length - 1][1]);
      let prev: number[] | null = null;
      let pz = 0;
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
          const [right, left] = room ? edgesOf(half, room(x, y, ny, -nx)) : [half, half];
          const w = (right + left) / 2;
          // Mỗi mép lấy cao độ đất ngay dưới nó: đất dốc ngang không trồi lên cắt mất mép đường.
          const edge = (o: number, a: number) => v(cx + nx * o, cy + ny * o, zAt(cx + nx * o, cy + ny * o) + FLAT_LIFT_M, a, s, w, e.rank);
          const cur = [edge(-right, -w), edge(left, w)];
          if (prev) idx.push(prev[0], cur[0], prev[1], prev[1], cur[0], cur[1]);
          prev = cur;
          return;
        }
        const near = Math.min((ramp.get(e.a) ?? 0) + s, (ramp.get(e.b) ?? 0) + total - s);
        const base = za + (zb - za) * (total ? s / total : 0);
        const z = Math.max(base, zAt(x, y)) + 0.1 + DECK_M * ease(near / RAMP_M);
        const at = (side: number, dz: number, rank: number) => v(x + nx * half * side, y + ny * half * side, z + dz, half * side, s, half, rank);
        // Mặt cầu, hai cạnh bản và đáy (hạng -1 là bê tông). Lan can và trụ là mẫu Blender, xếp riêng ở dưới.
        const cur = [at(-1, 0, e.rank), at(1, 0, e.rank), at(-1, 0, -1), at(-1, -SLAB_M, -1), at(1, 0, -1), at(1, -SLAB_M, -1)];
        if (prev) {
          for (const [m, n] of [
            [0, 1],
            [2, 3],
            [4, 5],
            [3, 5],
          ])
            idx.push(prev[m], cur[m], prev[n], prev[n], cur[m], cur[n]);
          const [px, py] = p[i - 1];
          const run = Math.hypot(x - px, y - py) || 1;
          const [ux, uy] = [(x - px) / run, (y - py) / run];
          for (const side of [-1, 1]) {
            const off = side * (half - 0.2);
            rails.push((x + px) / 2 - uy * off, (y + py) / 2 + ux * off, (z + pz) / 2 - 0.05, Math.atan2(uy, ux), (run + 0.1) / 12, 1, 1, (z - pz) / run);
          }
        }
        pz = z;
        prev = cur;
        if (i % 2 === 1 && near > 12) piers.push(x, y, z - SLAB_M - PIER_M, Math.atan2(b[1] - a[1], b[0] - a[0]), 1, (half * 2) / 8, 1, 0);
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
    flat: yield* make(
      order.filter((e) => !e.bridge),
      false,
    ),
    deck: yield* make(
      order.filter((e) => e.bridge),
      true,
    ),
    rails,
    piers,
  };
}
