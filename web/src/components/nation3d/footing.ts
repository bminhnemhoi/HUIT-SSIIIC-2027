/**
 * Phép đo chân vật: dựng lại trên CPU đúng lưới tam giác MapLibre đang vẽ, rồi so với độ cao mà shader nhà, cây, đường dùng. Hai cách
 * tính độc lập nên lệch nhau là lỗi thật. Chỉ chạy khi gọi từ kịch bản kiểm tra (`layer.stats().near.footing()`).
 */
import type { Frame, GroundMap } from "./ground-map";

const EXTENT = 8192;
/** Số đoạn trên một cạnh ô mặt đất của MapLibre. */
const MESH = 128;
type Sampler = (x: number, y: number, extent: number) => number;
type Coverage = { zooms: number[]; samplerPerTile: Map<string, Sampler | null> };

/** Độ cao trên lưới của một ô tại (u, v) trong 0–1. Mỗi ô vuông chia hai tam giác theo đường chéo tây bắc – đông nam. */
export function meshHeight(at: Sampler, u: number, v: number): number {
  const [px, py] = [Math.min(u * MESH, MESH - 1e-6), Math.min(v * MESH, MESH - 1e-6)];
  const [i, j] = [Math.floor(px), Math.floor(py)];
  const [a, b] = [px - i, py - j];
  const h = (p: number, q: number) => at(Math.min((p * EXTENT) / MESH, EXTENT - 1e-6), Math.min((q * EXTENT) / MESH, EXTENT - 1e-6), EXTENT);
  const [nw, se] = [h(i, j), h(i + 1, j + 1)];
  if (b >= a) {
    const sw = h(i, j + 1);
    return nw + (sw - nw) * b + (se - sw) * a;
  }
  const ne = h(i + 1, j);
  return nw + (ne - nw) * a + (se - ne) * b;
}

/** Mặt đất đang vẽ tại một điểm Mercator 0–1; null khi chưa có số đo. */
export function drawnHeight(c: Coverage, x: number, y: number): number | null {
  for (const z of c.zooms) {
    const n = 2 ** z;
    const [tx, ty] = [Math.floor(x * n), Math.floor(y * n)];
    const s = c.samplerPerTile.get(`0/${z}/${tx}/${ty}`);
    if (s === undefined) continue;
    return s ? meshHeight(s, x * n - tx, y * n - ty) : null;
  }
  return null;
}

/** Như `groundAt` trong shader, đọc từ tấm đã chép về. */
export function sheetHeight(s: { data: ArrayLike<number>; size: number }, place: [number, number, number], x: number, y: number): number | null {
  const [qx, qy] = [place[0] + x * place[2], place[1] + y * place[2]];
  if (Math.min(qx, qy) < 0 || Math.max(qx, qy) >= s.size - 1) return null;
  const [i, j] = [Math.floor(qx), Math.floor(qy)];
  const at = (a: number, b: number) => s.data[(j + b) * s.size + i + a];
  const [p, q, r, t] = [at(0, 0), at(1, 0), at(0, 1), at(1, 1)];
  if (!p || !q || !r || !t) return null;
  const [fx, fy] = [qx - i, qy - j];
  return (p * (1 - fx) + q * fx) * (1 - fy) + (r * (1 - fx) + t * fx) * fy;
}

export type Footing = { n: number; sunk: number; floating: number; p50: number; p95: number; max: number; unknown: number };

/** `list`: x, y, z dự phòng, chiều cao vật. Chìm: ngập quá 15% chiều cao (ít nhất 1 m); lơ lửng: hở chân quá 1 m. */
export function footingOf(list: [number, number, number, number][], ground: (x: number, y: number) => number | null, stands: (x: number, y: number, z: number) => number): Footing {
  const gaps: number[] = [];
  let [sunk, floating, unknown] = [0, 0, 0];
  for (const [x, y, z, high] of list) {
    const real = ground(x, y);
    if (real === null) {
      unknown++;
      continue;
    }
    const e = stands(x, y, z) - real;
    if (e < -Math.max(high * 0.15, 1)) sunk++;
    if (e > 1) floating++;
    gaps.push(Math.abs(e));
  }
  gaps.sort((a, b) => a - b);
  const q = (f: number) => Math.round((gaps[Math.min(Math.floor(gaps.length * f), gaps.length - 1)] ?? 0) * 100) / 100;
  return { n: gaps.length, sunk, floating, p50: q(0.5), p95: q(0.95), max: q(1), unknown };
}

export function measureFooting(terrain: unknown, ground: GroundMap, f: Frame, sets: Record<string, [number, number, number, number][]>, stands = true): Record<string, Footing> | null {
  const cover = (terrain as { getCoverageIndex?: () => Coverage | null } | null)?.getCoverageIndex?.();
  const sheets = stands ? ([0, 1] as const).map((i) => ground.read(i)) : [];
  if (!cover) return null;
  const real = (x: number, y: number) => drawnHeight(cover, f.x + x * f.unit, f.y - y * f.unit);
  const at = (x: number, y: number, z: number) => {
    for (const s of sheets) {
      const h = s && sheetHeight(s, s.place(f), x, y);
      if (h !== null) return h;
    }
    return z;
  };
  return Object.fromEntries(Object.entries(sets).map(([k, list]) => [k, footingOf(list, real, at)]));
}
