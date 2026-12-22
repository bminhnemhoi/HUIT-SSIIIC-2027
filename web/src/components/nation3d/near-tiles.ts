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

/** Quanh điểm này từng ấy điểm ảnh (khoảng 65 m) đều trống số đo mới coi là lỗ hổng của nguồn. */
const HOLE = 3;

/**
 * Đất và cây tại một điểm ảnh của ô mặt đất 256x256 (RGBA). Nguồn chiều cao cây thủng theo dải ảnh và theo mây nhưng ghi số 0;
 * nơi bản đồ đất ghi là rừng mà cả vùng trống số đo thì trồng cây minh họa, khoảng trống nhỏ trong rừng thì giữ nguyên.
 */
export function surfaceAt(px: ArrayLike<number>, x: number, y: number): { land: number; cover: number; height: number; guessed: boolean } {
  const k = (y * 256 + x) * 4;
  const land = px[k];
  const seen = { land, cover: px[k + 2] / 255, height: px[k + 1] * 0.2, guessed: false };
  if (px[k + 2] > 0 || (land !== LAND.tree && land !== LAND.mangrove)) return seen;
  for (let r = Math.max(y - HOLE, 0); r <= Math.min(y + HOLE, 255); r++)
    for (let c = Math.max(x - HOLE, 0); c <= Math.min(x + HOLE, 255); c++) if (px[(r * 256 + c) * 4 + 2] > 0) return seen;
  return { land, cover: 0.55, height: land === LAND.mangrove ? 6 : 9, guessed: true };
}

/** Phần dừa trong đám cây: nhiều ở đồng bằng phía nam và ven biển thấp, gần như không có trên núi và ngoài Bắc. */
export function palmShare(lat: number, ground: number, land: number): number {
  if (ground > 120 || land === LAND.mangrove) return 0;
  return lat < 11.2 ? 0.34 : lat < 16.5 ? 0.16 : 0.03;
}
