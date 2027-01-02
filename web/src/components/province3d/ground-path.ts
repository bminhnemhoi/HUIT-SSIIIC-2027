/**
 * Lối mòn nền đất từ cửa nhà ra đường gần nhất. Bản đồ không có các lối này: chúng được suy ra từ vị trí nhà và đường thật,
 * chỉ để minh họa, không dùng cho tính đường cứu hộ.
 *
 * Mỗi lối là một đoạn thẳng cong nhẹ. Lưới ô cho biết quanh mỗi điểm có những lối nào, rồi shader tính đúng khoảng cách tới tim
 * lối, nên mép lối sắc ở mọi cỡ phóng và không cần thêm lưới hình.
 */
import { DataTexture, FloatType, NearestFilter, RGBAFormat, RGBAIntegerFormat, UnsignedShortType, Vector4 } from "three";
import type { Houses } from "./data";
import type { Net } from "./network";
import { HALF_WIDTH, resample } from "./roads";

export const CELL_M = 14;
const LOOK_M = 40;
const MIN_M = 3;
const MAX_M = 42;
/** Nửa bề rộng lối cộng độ cong lớn nhất: khoảng cách xa nhất mà một lối còn chạm tới. */
const PAD_M = 2.4;
const SEG_W = 256;
export const PER_CELL = 4;

export type Paths = { /** x, y đầu nhà; x, y đầu đường, 4 số mỗi lối. */ seg: Float32Array; /** Căn nhà của từng lối. */ home: Int32Array; n: number; grid: Uint16Array; cols: number; rows: number };

type Boxes = Pick<Houses, "n" | "x" | "y" | "length" | "width" | "angle">;

/** Tính dần: nhường luồng chính sau mỗi nhịp, vì cả phường mất hơn một giây. */
export function* pathWork(H: Boxes, net: Pick<Net, "edges">, [x0, y0, x1, y1]: readonly number[]): Generator<void, Paths> {
  const hash = new Map<number, number[]>();
  const key = (x: number, y: number) => Math.floor(x / LOOK_M) * 65536 + Math.floor(y / LOOK_M);
  const put = (m: Map<number, number[]>, k: number, ...v: number[]) => {
    const l = m.get(k);
    if (l) l.push(...v);
    else m.set(k, v);
  };
  for (const [i, e] of net.edges.entries()) {
    if (i % 400 === 0) yield;
    if (!e.bridge) for (const [x, y] of resample(e.pts, 5)) put(hash, key(x, y), x, y, HALF_WIDTH[e.rank]);
  }
  const homes = new Map<number, number[]>();
  for (let i = 0; i < H.n; i++) put(homes, key(H.x[i], H.y[i]), i);
  const around = (m: Map<number, number[]>, x: number, y: number, f: (l: number[]) => void) => {
    for (let a = -1; a <= 1; a++)
      for (let b = -1; b <= 1; b++) {
        const l = m.get(key(x + a * LOOK_M, y + b * LOOK_M));
        if (l) f(l);
      }
  };
  /** Nhà khác nào chắn đoạn từ `from` tới `end` mét, đi từ (x, y) theo hướng (ux, uy)? Lọc trước nhà ở xa cho nhanh. */
  const near: number[] = [];
  const blocked = (self: number, x: number, y: number, ux: number, uy: number, from: number, end: number) => {
    near.length = 0;
    const mid = (from + end) / 2;
    const mx = x + ux * mid;
    const my = y + uy * mid;
    around(homes, mx, my, (l) => {
      for (const j of l) {
        const r = (end - from + H.length[j] + H.width[j]) / 2 + 1;
        if (j !== self && (H.x[j] - mx) ** 2 + (H.y[j] - my) ** 2 < r * r) near.push(j);
      }
    });
    return near.some((j) => {
      const c = Math.cos(H.angle[j]);
      const s = Math.sin(H.angle[j]);
      for (let t = from + 1.5; t < end; t += 1.5) {
        const dx = x + ux * t - H.x[j];
        const dy = y + uy * t - H.y[j];
        if (Math.abs(dx * c + dy * s) < H.length[j] / 2 + 0.4 && Math.abs(dy * c - dx * s) < H.width[j] / 2 + 0.4) return true;
      }
      return false;
    });
  };

  const seg: number[] = [];
  const home: number[] = [];
  for (let i = 0; i < H.n && seg.length < 65535 * 4; i++) {
    if (i % 300 === 0) yield;
    let best = Infinity;
    let to: [number, number, number] = [0, 0, 0];
    around(hash, H.x[i], H.y[i], (l) => {
      for (let q = 0; q < l.length; q += 3) {
        const d = (l[q] - H.x[i]) ** 2 + (l[q + 1] - H.y[i]) ** 2;
        if (d < best) {
          best = d;
          to = [l[q], l[q + 1], l[q + 2]];
        }
      }
    });
    if (best === Infinity) continue;
    const d = Math.sqrt(best);
    const ux = (to[0] - H.x[i]) / d;
    const uy = (to[1] - H.y[i]) / d;
    const c = Math.abs(ux * Math.cos(H.angle[i]) + uy * Math.sin(H.angle[i]));
    const s = Math.abs(uy * Math.cos(H.angle[i]) - ux * Math.sin(H.angle[i]));
    const wall = Math.min(H.length[i] / 2 / Math.max(c, 1e-6), H.width[i] / 2 / Math.max(s, 1e-6));
    const from = Math.max(wall - 0.3, 0);
    const end = d - to[2] * 0.6;
    if (end - from < MIN_M || end - from > MAX_M) continue;
    if (blocked(i, H.x[i], H.y[i], ux, uy, from, end)) continue;
    seg.push(H.x[i] + ux * from, H.y[i] + uy * from, H.x[i] + ux * end, H.y[i] + uy * end);
    home.push(i);
  }

  const n = seg.length / 4;
  const cols = Math.ceil((x1 - x0) / CELL_M);
  const rows = Math.ceil((y1 - y0) / CELL_M);
  const grid = new Uint16Array(cols * rows * PER_CELL);
  for (let i = 0; i < n; i++) {
    if (i % 600 === 0) yield;
    const [ax, ay, bx, by] = seg.slice(i * 4, i * 4 + 4);
    const steps = Math.ceil(Math.hypot(bx - ax, by - ay) / 4);
    const seen = new Set<number>();
    for (let k = 0; k <= steps; k++)
      for (const ox of [-PAD_M, PAD_M])
        for (const oy of [-PAD_M, PAD_M]) {
          const cx = Math.floor((ax + ((bx - ax) * k) / steps + ox - x0) / CELL_M);
          const cy = Math.floor((ay + ((by - ay) * k) / steps + oy - y0) / CELL_M);
          if (cx >= 0 && cy >= 0 && cx < cols && cy < rows) seen.add(cy * cols + cx);
        }
    for (const k of seen)
      for (let j = 0; j < PER_CELL; j++)
        if (grid[k * PER_CELL + j] === 0) {
          grid[k * PER_CELL + j] = i + 1;
          break;
        }
  }
  const rowsOf = Math.max(Math.ceil(n / SEG_W), 1);
  const packed = new Float32Array(SEG_W * rowsOf * 4);
  packed.set(seg);
  return { seg: packed, home: Int32Array.from(home), n, grid, cols, rows };
}

export function buildPaths(...args: Parameters<typeof pathWork>): Paths {
  const work = pathWork(...args);
  for (;;) {
    const r = work.next();
    if (r.done) return r.value;
  }
}

/** Mỗi nhịp khoảng 6 ms để cảnh vẫn mượt lúc đang nạp. */
export async function buildPathsInSlices(signal: AbortSignal, ...args: Parameters<typeof pathWork>): Promise<Paths | null> {
  const work = pathWork(...args);
  for (;;) {
    const until = performance.now() + 6;
    while (performance.now() < until) {
      const r = work.next();
      if (r.done) return r.value;
    }
    await new Promise((f) => setTimeout(f, 0));
    if (signal.aborted) return null;
  }
}

export function pathTextures(p: Omit<Paths, "home">, [x0, y0]: readonly number[]) {
  const grid = new DataTexture(p.grid, p.cols, p.rows, RGBAIntegerFormat, UnsignedShortType);
  grid.internalFormat = "RGBA16UI";
  const seg = new DataTexture(p.seg as Float32Array<ArrayBuffer>, SEG_W, p.seg.length / 4 / SEG_W, RGBAFormat, FloatType);
  for (const t of [grid, seg]) {
    t.minFilter = t.magFilter = NearestFilter;
    t.needsUpdate = true;
  }
  return { grid, seg, box: new Vector4(x0, y0, 1 / CELL_M, p.n) };
}

/** Cần sẵn: hash(). Trả về: lệch ngang so với tim lối (m), quãng đường dọc lối (m), nửa bề rộng (m), hạt; không có lối thì rộng 0. */
export const PATH_GLSL = /* glsl */ `
uniform highp usampler2D uPathGrid;
uniform highp sampler2D uPathSeg;
uniform vec4 uPathBox;
vec4 pathAt(vec2 q, out vec2 side) {
  side = vec2(0.0);
  vec4 best = vec4(9.0, 0.0, 0.0, 0.0);
  ivec2 cell = ivec2(floor((q - uPathBox.xy) * uPathBox.z));
  if (uPathBox.w < 0.5 || any(lessThan(cell, ivec2(0))) || any(greaterThanEqual(cell, textureSize(uPathGrid, 0)))) return best;
  uvec4 ids = texelFetch(uPathGrid, cell, 0);
  float near = 1.0;
  for (int i = 0; i < ${PER_CELL}; i++) {
    int id = int(ids[i]) - 1;
    if (id < 0) break;
    vec4 s = texelFetch(uPathSeg, ivec2(id % ${SEG_W}, id / ${SEG_W}), 0);
    vec2 d = s.zw - s.xy;
    float len = length(d), seed = hash(vec2(float(id), 0.37));
    d /= len;
    vec2 r = q - s.xy;
    float t = dot(r, d), u = clamp(t / len, 0.0, 1.0);
    // Người ta không đi thẳng tắp: lối uốn nhẹ, hai đầu vẫn đúng cửa và đúng đường.
    float across = dot(r, vec2(-d.y, d.x)) - sin(u * 3.1416) * (seed - 0.5) * min(len * 0.11, 2.2);
    float over = max(max(-t, t - len), 0.0);
    float wide = mix(0.90, 1.45, hash(vec2(float(id), 0.71)));
    // Loe ra chỗ bước vào sân và chỗ gặp đường.
    wide *= 1.0 + 0.55 * exp(-min(t, len - t) * 0.9);
    float k = length(vec2(across, over)) / (wide * 1.9);
    if (k < near) { near = k; side = vec2(-d.y, d.x); best = vec4(across, t, wide, seed + step(0.001, over) * 2.0); }
  }
  return best;
}
`;
