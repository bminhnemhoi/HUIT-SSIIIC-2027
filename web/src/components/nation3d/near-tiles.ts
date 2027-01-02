/**
 * Phần thuần của lớp nhìn gần cả nước: hạng đường, mạng đường từ ô vector, kiểu nhà theo chiều cao, mật độ cây theo bản đồ
 * tán lá. Không đụng tới card đồ họa nên kiểm thử được.
 */
import type { Net, NetEdge } from "../province3d/network";
import { KIT, chooseKit, eaveOf, riseOf, type KitId, type RoofTone } from "../province3d/kit";

/** Hạng đường theo loại trong nguồn. Lối đi bộ, bậc thang không có trong bảng nên không dựng. */
const RANK: Record<string, number> = { motorway: 0, trunk: 0, primary: 1, secondary: 2, tertiary: 2, residential: 3, living_street: 3, unclassified: 4, service: 4, unknown: 4, track: 5 };
export const roadRank = (cls: unknown): number => (typeof cls === "string" ? (RANK[cls] ?? -1) : -1);

/** Loại đất trong kênh R của be-mat.pmtiles. */
export const LAND = { tree: 1, field: 4, built: 5, water: 8, mangrove: 10 } as const;

export type RoadLine = { rank: number; bridge: boolean; pts: [number, number][]; /** Đầu này bị cắt ở mép ô. */ cutStart: boolean; cutEnd: boolean };

/** Nối các đoạn đường của một ô thành mạng, hai đầu cách nhau dưới 30 cm coi là một nút. */
export function netOf(lines: RoadLine[]): Net {
  const xs: number[] = [];
  const ys: number[] = [];
  const at: number[][] = [];
  const open = new Set<number>();
  const ids = new Map<string, number>();
  const node = ([x, y]: [number, number], cut: boolean) => {
    const k = `${Math.round(x / 0.3)}/${Math.round(y / 0.3)}`;
    let i = ids.get(k);
    if (i === undefined) {
      i = xs.length;
      ids.set(k, i);
      xs.push(x);
      ys.push(y);
      at.push([]);
    }
    if (cut) open.add(i);
    return i;
  };
  const edges: NetEdge[] = [];
  for (const l of lines) {
    let m = 0;
    for (let i = 1; i < l.pts.length; i++) m += Math.hypot(l.pts[i][0] - l.pts[i - 1][0], l.pts[i][1] - l.pts[i - 1][1]);
    if (l.pts.length < 2 || m < 0.5) continue;
    const a = node(l.pts[0], l.cutStart);
    const b = node(l.pts[l.pts.length - 1], l.cutEnd);
    at[a].push(edges.length);
    if (b !== a) at[b].push(edges.length);
    edges.push({ a, b, rank: l.rank, bridge: l.bridge, depth: [0, 0, 0], spare: [-50, -50, -50], pts: l.pts, m });
  }
  return { x: Float32Array.from(xs), y: Float32Array.from(ys), edges, at, main: new Uint8Array(xs.length).fill(1), open };
}

/** Nhà cao từ mức này (m) thì dựng thành khối nhiều tầng, không ép vào mẫu nhà ở. */
const TALL_M = 11.5;
const STOREY_M = 3.3;
export type HouseLook = { kit: KitId; eave: number; rise: number; floors: number; tall: boolean };

export function lookOf(h: { length: number; width: number; height: number; measured: boolean }, tone: RoofTone, roadM: number, seed: number): HouseLook {
  if (h.height > TALL_M || (h.measured && h.height > 7.5)) return { kit: KIT.flat, eave: h.height, rise: 0, floors: Math.max(Math.round(h.height / STOREY_M), 2), tall: true };
  let kit = chooseKit(h.length, h.width, tone, roadM, seed);
  const narrow = h.width < 7.2 && h.length / h.width > 1.4 && h.width >= 2.6;
  if (narrow && h.height > 8.4) kit = KIT.tube3;
  else if (narrow && h.height > 5.6) kit = KIT.tube2;
  const floors = kit === KIT.tube3 ? 3 : kit === KIT.tube2 || kit === KIT.school ? 2 : 1;
  return { kit, eave: eaveOf(kit, Math.min(h.height, 4.6), seed), rise: riseOf(kit, h.width, seed), floors, tall: false };
}

/** Cây trong một điểm ảnh `area` m²: số cây kỳ vọng và bán kính tán, từ tỉ lệ phủ tán và chiều cao trung bình. */
export function canopy(cover: number, height: number, area: number): { count: number; radius: number } {
  if (cover < 0.04 || height < 1.5) return { count: 0, radius: 0 };
  const radius = Math.min(Math.max(height * 0.3, 1.2), 4);
  return { count: Math.min((cover * area) / (Math.PI * radius * radius), 3), radius };
}

/** Đánh dấu trong kênh A của ô mặt đất: dải đất ngay sau bãi cát. */
const BELT = 254;
const BELT_M = [-75, -14] as const;
/**
 * Đánh dấu dải sau bãi cát trên ô mặt đất `px`. `sea`: ô số liệu biển 258 × 516 (cách đọc ở đầu data/tools/vn3d/bien.py), `at`: góc và
 * cạnh của ô mặt đất trong ô đó. Bờ kè, cảng, bờ đá, trong sông có số đo bãi bằng 0 nên không dính.
 */
export function markBelt(px: Uint8ClampedArray, sea: ArrayLike<number>, at: readonly [number, number, number]): void {
  for (let r = 0; r < 256; r++) {
    const j = Math.floor((at[1] + ((r + 0.5) / 256) * at[2]) * 256) + 1;
    for (let c = 0; c < 256; c++) {
      const q = (j * 258 + Math.floor((at[0] + ((c + 0.5) / 256) * at[2]) * 256) + 1) * 4;
      if (sea[q + 258 * 258 * 4] < 128) continue;
      const off = 60 * Math.sinh(((sea[q] - 128) / 127) * 3.9778);
      const k = (r * 256 + c) * 4;
      if (off >= BELT_M[0] && off <= BELT_M[1] && px[k] !== LAND.built && px[k] !== LAND.water) px[k + 3] = BELT;
    }
  }
}

/** Quanh điểm này từng ấy điểm ảnh (khoảng 65 m) đều trống số đo mới coi là lỗ hổng của nguồn. */
const HOLE = 3;
/** Bản đồ đất ghi là rừng mà tán phủ dưới mức này thì số đo tán bị hỏng. */
const SPARSE = 0.15;

/**
 * Đất và cây tại một điểm ảnh của ô mặt đất 256x256 (RGBA). Nguồn chiều cao cây thủng theo dải ảnh và theo mây nhưng ghi số 0;
 * nơi bản đồ đất ghi là rừng thì trồng cây minh họa: lỗ nhỏ (bóng mây, dải ảnh) theo cây quanh đó, cả vùng trống thì theo cỡ thường gặp.
 */
export function surfaceAt(px: ArrayLike<number>, x: number, y: number): { land: number; cover: number; height: number; guessed: boolean; belt: boolean } {
  const k = (y * 256 + x) * 4;
  const land = px[k];
  const belt = px[k + 3] === BELT;
  const seen = { land, cover: px[k + 2] / 255, height: px[k + 1] * 0.2, guessed: false, belt };
  // Hàng dừa, phi lao sau bãi thưa quá nên số đo tán 10 m hay bỏ sót: trồng thưa để minh họa.
  if (belt && seen.cover < 0.18) return { land, cover: 0.18, height: 8, guessed: true, belt };
  if (seen.cover >= SPARSE || (land !== LAND.tree && land !== LAND.mangrove)) return seen;
  let [n, cover, height] = [0, 0, 0];
  for (let r = Math.max(y - HOLE, 0); r <= Math.min(y + HOLE, 255); r++)
    for (let c = Math.max(x - HOLE, 0); c <= Math.min(x + HOLE, 255); c++) {
      const q = (r * 256 + c) * 4;
      if (px[q + 2] < SPARSE * 255) continue;
      n++;
      cover += px[q + 2] / 255;
      height += px[q + 1] * 0.2;
    }
  if (n) return { land, cover: Math.max((cover / n) * 0.8, 0.35), height: height / n, guessed: true, belt };
  return { land, cover: 0.55, height: land === LAND.mangrove ? 6 : 9, guessed: true, belt };
}

/** Phần dừa trong đám cây: nhiều ở đồng bằng phía nam và ven biển thấp, gần như không có trên núi và ngoài Bắc. `belt`: ngay sau bãi cát. */
export function palmShare(lat: number, ground: number, land: number, belt = false): number {
  if (ground > 120 || land === LAND.mangrove) return 0;
  if (belt) return lat < 16.5 ? 0.8 : lat < 18.5 ? 0.35 : 0.05;
  return lat < 11.2 ? 0.34 : lat < 16.5 ? 0.16 : 0.03;
}

export const rand = (a: number, b: number) => {
  const v = Math.sin(a * 127.1 + b * 311.7) * 43758.5453;
  return v - Math.floor(v);
};

/** Số ô nhỏ trên một cạnh ô z14, và số điểm bề mặt trên một cạnh ô nhỏ. */
export const SUB = 16;
export const PX = 256 / SUB;

export type Sprout = { /** Vị trí trong điểm ảnh, 0–1. */ fx: number; fy: number; s: number; size: number };
/** Chỗ mọc của từng cây trong điểm ảnh (c, r) của ô nhỏ (cx, cy). Lớp gần và lớp xa cùng gọi hàm này nên một cây chỉ có một chỗ đứng. */
export function sprouts(cx: number, cy: number, c: number, r: number, count: number, each: (t: Sprout) => void) {
  const s0 = rand(cx * 31 + c, cy * 17 + r);
  const n = Math.floor(count) + (s0 < count % 1 ? 1 : 0);
  for (let q = 0; q < n; q++) {
    const s = rand(s0 * 97 + q, c * 3 + r);
    const size = rand(s * 91, r + c + q);
    each({ fx: s, fy: rand(size, s * 53), s, size });
  }
}

/** Loài và dáng một cây: mã loài cộng hạt, bán kính tán, chiều cao (m). Sau bãi cát, cây không phải dừa là phi lao: cao, tán hẹp. */
export function treeShape(t: Sprout, high: number, radius: number, palms: number, belt = false): [number, number, number] {
  const palm = high < 14 && rand(t.size * 7, t.s) < palms;
  const h = palm ? Math.max(high * 0.9, 6) + t.size * 3.5 : belt ? 9 + t.size * 5 : high * (0.75 + t.size * 0.5);
  return [(palm ? 3 : Math.floor(((t.s * 7.77) % 1) * 3)) + Math.min(t.s, 0.98), palm ? 2.6 : belt ? h * 0.18 : radius * (0.85 + t.size * 0.35), h];
}

/** Thứ tự bớt cây khi lùi xa, 0–1: số nhỏ còn lại lâu nhất. `kind` là số đầu của `treeShape`. */
export const thinRank = (kind: number) => ((kind % 1) * 13.7) % 1;

/** Tán rừng dưới nắng sáng hơn màu gốc từng này lần; nền rừng trên sườn (slope-layer.ts) cũng theo số này nên cây và đất cùng một tông. */
export const CANOPY_LIT = 1.12;

/**
 * Nắng ấm chỉ đổi sáng tối của lá, không nhuộm vàng: sắc giữ theo tấm màu tại chỗ. Xa thì cả cây còn vài điểm ảnh, sáng tối cũng dồn về
 * màu sườn, không thành đốm đen hay đốm vàng chanh. Lớp gần và lớp xa dùng chung để không đổi màu khi chuyển.
 */
export const LEAF_FAR_GLSL = `  float afar = smoothstep(700.0, 3600.0, length(uEye - vWorld)), toneL = dot(vTone, vec3(0.30, 0.59, 0.11));
  lit = mix(lit, vTone / toneL * mix(dot(lit, vec3(0.30, 0.59, 0.11)), toneL * ${CANOPY_LIT}, afar * 0.55), max(leaf, mix(0.35, 0.6, afar)) * mix(0.85, 1.0, afar));
  // Tán hứng nắng: nén vùng sáng, để lá không ngả vàng chanh và cây trên vách không thành chấm sáng.
  float litL = dot(lit, vec3(0.30, 0.59, 0.11)), top = toneL * 1.25;
  lit *= min(1.0, (top + (litL - top) * 0.35) / max(litL, 0.001));
`;
/** Màu lá trong shader dùng chung, và bản thay: sáng tối lấy từ ảnh cây, sắc lấy từ tấm màu tại chỗ (tone-map.ts). */
export const LEAF_TINT = ["mix(vec3(lum), col, 0.62) * fresh * mix(0.82, 1.12, vKind.y)", "vTone * clamp(lum / 0.31, 0.35, 1.32) * mix(vec3(0.90, 0.95, 0.92), vec3(1.10, 1.05, 1.0), fract(vKind.x * 7.3))"] as const;

/** Làm mềm mép một tấm 0–255 cạnh `n`, để ao theo lưới 10 m không hiện thành bậc thang; ngưỡng giữa vẫn nằm đúng bờ cũ. */
export function softEdge(a: Uint8Array, n: number): Uint8Array {
  const w = [1, 2, 3, 2, 1];
  const pass = (src: Uint8Array, dx: number, dy: number) => {
    const out = new Uint8Array(src.length);
    for (let y = 0; y < n; y++)
      for (let x = 0; x < n; x++) {
        let s = 0;
        for (let k = -2; k <= 2; k++) s += w[k + 2] * src[Math.min(Math.max(y + k * dy, 0), n - 1) * n + Math.min(Math.max(x + k * dx, 0), n - 1)];
        out[y * n + x] = Math.round(s / 9);
      }
    return out;
  };
  return pass(pass(a, 1, 0), 0, 1);
}
