/**
 * Dữ liệu màn Toàn cảnh 3D (Đông Hòa), dựng sẵn bằng `data/tools/build_toan_canh_3d.py` vào web/public/geo3d.
 * Nhà: 18 byte một căn (6 số uint16 rồi 6 số uint8). Nước: ảnh ba kênh, mỗi kênh một ngày đo.
 */
import { headroom, raisedDepth, sampleGrid } from "./flood";
import { fillSpare, parseNet, type Net, type NetFile } from "./network";

export const DATA_URL = "/geo3d/dong-hoa";

export type Route3D = { km: number; floodedKm: number; line: [number, number][] };
export type Meta3D = {
  origin: [number, number];
  /** Khung dữ liệu theo mét cục bộ quanh `origin`: tây, nam, đông, bắc. */
  extent: [number, number, number, number];
  houses: number;
  wardHouses: number;
  /** Số nhà ngập trong phường theo ngày: dưới 1 m, 1–2 m, trên 2 m. */
  counts: [number, number, number][];
  dates: string[];
  baseBounds: [number, number, number, number];
  /** Khung có độ cao thật, rộng hơn ảnh nền để mặt biển và mũi đất phía xa không bị kéo giãn. */
  demBounds: [number, number, number, number];
  /** Khung của va-may.webp: ảnh Sentinel-2 phủ lên chỗ ảnh vệ tinh nét có mây. */
  patch: [number, number, number, number];
  exaggeration: number;
  routes: { short: Route3D; safe: Route3D };
  /** Khu có cây đo từ bản đồ chiều cao tán lá: tây, nam, đông, bắc (mét cục bộ). */
  detail: { bounds: [number, number, number, number]; trees: number };
  /** Khung vuông của bien-song.png: mép tây, mép bắc, cạnh (mét cục bộ). */
  sea: { box: [number, number, number]; /** Khung của bien-xa.png: chỉ có biển, thô hơn mà rộng hơn. */ far: [number, number, number] };
};

/** Mặt nước thường ngày theo bản đồ: hai số mỗi điểm (biển, sông hồ), 0–255. */
export type Sea = { size: number; rg: Uint8Array };
export function parseSea(img: { width: number; data: ArrayLike<number> }): Sea {
  const rg = new Uint8Array(img.width * img.width * 2);
  for (let i = 0; i < rg.length / 2; i++) {
    rg[i * 2] = img.data[i * 4];
    rg[i * 2 + 1] = img.data[i * 4 + 1];
  }
  return { size: img.width, rg };
}
/** Điểm này là biển, sông hay hồ: không trồng cây, không phủ cỏ. Ngoài khung thì coi như đất. */
export function onWater(sea: Sea, [left, top, side]: [number, number, number], x: number, y: number): boolean {
  const c = Math.floor(((x - left) / side) * sea.size);
  const r = Math.floor(((top - y) / side) * sea.size);
  if (c < 0 || r < 0 || c >= sea.size || r >= sea.size) return false;
  const k = (r * sea.size + c) * 2;
  return sea.rg[k] > 127 || sea.rg[k + 1] > 127;
}

export type Houses = {
  n: number;
  /** Tâm nhà, mét cục bộ. */
  x: Float32Array;
  y: Float32Array;
  length: Float32Array;
  width: Float32Array;
  angle: Float32Array;
  /** Cao độ nền đã nhân độ phóng cao. */
  ground: Float32Array;
  eave: Float32Array;
  /** Lớp độ sâu 0–5 cho từng ngày, xếp liền: n số ngày 1, n số ngày 2, n số ngày 3. */
  depth: Uint8Array;
  ward: Uint8Array;
  seed: Uint8Array;
  /** Mực dư (m) từng ngày khi giả định nước lên thêm, xếp như `depth`. */
  free: Float32Array;
};

export function parseHouses(buf: ArrayBuffer, meta: Meta3D): Houses {
  const n = meta.houses;
  if (buf.byteLength !== n * 18) throw new Error(`houses.bin: cần ${n * 18} byte, nhận ${buf.byteLength}`);
  const a = new Uint16Array(buf, 0, n * 6);
  const b = new Uint8Array(buf, n * 12, n * 6);
  const [x0, y0, x1, y1] = meta.extent;
  const f = () => new Float32Array(n);
  const h: Houses = { n, x: f(), y: f(), length: f(), width: f(), angle: f(), ground: f(), eave: f(), depth: new Uint8Array(n * 3), ward: new Uint8Array(n), seed: new Uint8Array(n), free: new Float32Array(n * 3) };
  for (let i = 0; i < n; i++) {
    const p = i * 6;
    h.x[i] = x0 + (a[p] / 65535) * (x1 - x0);
    h.y[i] = y0 + (a[p + 1] / 65535) * (y1 - y0);
    h.length[i] = a[p + 2] * 0.02;
    h.width[i] = a[p + 3] * 0.02;
    h.angle[i] = (a[p + 4] / 65535) * Math.PI;
    h.ground[i] = a[p + 5] * 0.05 * meta.exaggeration;
    h.eave[i] = b[p] * 0.1;
    for (let d = 0; d < 3; d++) h.depth[d * n + i] = b[p + 1 + d];
    h.ward[i] = b[p + 4];
    h.seed[i] = b[p + 5];
  }
  return h;
}

/** Căn nhà chứa điểm (mét cục bộ), hoặc căn gần nhất trong `slack` mét. Trả -1 khi không có. */
export function pickHouse(h: Houses, px: number, py: number, slack = 6): number {
  let best = -1;
  let bestD = slack;
  for (let i = 0; i < h.n; i++) {
    const dx = px - h.x[i];
    const dy = py - h.y[i];
    if (Math.abs(dx) > 120 || Math.abs(dy) > 120) continue;
    const c = Math.cos(h.angle[i]);
    const s = Math.sin(h.angle[i]);
    const ox = Math.max(Math.abs(dx * c + dy * s) - h.length[i] / 2, 0);
    const oy = Math.max(Math.abs(-dx * s + dy * c) - h.width[i] / 2, 0);
    const d = Math.hypot(ox, oy);
    if (d < bestD) {
      best = i;
      bestD = d;
      if (d === 0) return i;
    }
  }
  return best;
}

/** Lớp độ sâu của một căn tại thời điểm `t` (0–2). Giữa hai mốc lấy mốc gần hơn. */
export const depthClassAt = (h: Houses, i: number, t: number) => h.depth[Math.round(t) * h.n + i];

/** Độ sâu dùng để vẽ cho từng lớp (m), khớp MID trong script dựng dữ liệu. */
export const CLASS_DEPTH_M = [0, 0.3, 0.75, 1.5, 3, 4.5] as const;
export const CLASS_LABEL = ["Không ngập", "dưới 0,5 m", "0,5–1 m", "1–2 m", "2–4 m", "trên 4 m"] as const;

/** Số nhà ngập (ba mức) tại `t`; giữa hai mốc nội suy thẳng để thanh và con số chạy mượt. */
export function countsAt(counts: Meta3D["counts"], t: number): [number, number, number] {
  const i = Math.min(Math.floor(t), counts.length - 2);
  const f = t - i;
  const mix = (k: 0 | 1 | 2) => Math.round(counts[i][k] * (1 - f) + counts[i + 1][k] * f);
  return [mix(0), mix(1), mix(2)];
}

async function pixels(url: string): Promise<ImageData> {
  const res = await fetch(url);
  if (!res.ok) throw new Error(`${url}: ${res.status}`);
  const bmp = await createImageBitmap(await res.blob(), { colorSpaceConversion: "none", premultiplyAlpha: "none" });
  const canvas = new OffscreenCanvas(bmp.width, bmp.height);
  const ctx = canvas.getContext("2d", { willReadFrequently: true });
  if (!ctx) throw new Error("Không mở được canvas 2D");
  ctx.drawImage(bmp, 0, 0);
  return ctx.getImageData(0, 0, bmp.width, bmp.height);
}

/** Cây: x, y, cao, bán kính tán (m) và hạt ngẫu nhiên 0–1. */
export type Trees = { n: number; v: Float32Array };
export function parseTrees(buf: ArrayBuffer, meta: Meta3D): Trees {
  const n = meta.detail.trees;
  const a = new Uint16Array(buf, 0, n * 2);
  const b = new Uint8Array(buf, n * 4, n * 4);
  const [x0, y0, x1, y1] = meta.detail.bounds;
  const v = new Float32Array(n * 5);
  for (let i = 0; i < n; i++) {
    v[i * 5] = x0 + (a[i * 2] / 65535) * (x1 - x0);
    v[i * 5 + 1] = y0 + (a[i * 2 + 1] / 65535) * (y1 - y0);
    v[i * 5 + 2] = b[i * 4] * 0.1;
    v[i * 5 + 3] = b[i * 4 + 1] * 0.05;
    v[i * 5 + 4] = b[i * 4 + 2] / 255;
  }
  return { n, v };
}

/** Số nhà ngập trong phường (ba mức) khi nước ngày `day` lên thêm `rise` mét. */
export function countsRaised(h: Houses, day: number, rise: number): [number, number, number] {
  const c: [number, number, number] = [0, 0, 0];
  for (let i = 0; i < h.n; i++) {
    if (!h.ward[i]) continue;
    const d = raisedDepth(CLASS_DEPTH_M[h.depth[day * h.n + i]], h.free[day * h.n + i], rise);
    if (d > 0.04) c[d < 1 ? 0 : d < 2 ? 1 : 2]++;
  }
  return c;
}

/**
 * Bán kính (m) của EPSG:3857, hệ mà script dựng dữ liệu dùng. MapLibre đổi mét theo 6.371.008,8 m, nhỏ hơn 0,11%:
 * dùng lẫn hai số thì nhà lệch khỏi ảnh vệ tinh tới 8–10 m ở rìa phường.
 */
export const EARTH_M = 6378137;
/** Kinh vĩ độ sang mét cục bộ quanh `origin`: Web Mercator chia tỉ lệ tại gốc, cùng hệ với lớp vẽ 3D. */
export function toLocal(origin: [number, number], [lng, lat]: [number, number]): [number, number] {
  const rad = Math.PI / 180;
  const y = (v: number) => Math.log(Math.tan(Math.PI / 4 + (v * rad) / 2));
  const k = EARTH_M * Math.cos(origin[1] * rad);
  return [(lng - origin[0]) * rad * k, (y(lat) - y(origin[1])) * k];
}

/** Mực dư (m) tại một điểm cục bộ vào ngày `day`. */
export function spareAt(w: Pick<World3D, "meta" | "ground" | "free" | "water">, day: number, x: number, y: number): number {
  const [x0, , x1, y1] = w.meta.extent;
  const cell = (x1 - x0) / w.ground.w;
  const half = (0.5 * w.ground.w) / w.water.width;
  return sampleGrid(w.ground, w.free[day], (x - x0) / cell - half, (y1 - y) / cell - half);
}

export type World3D = {
  meta: Meta3D;
  houses: Houses;
  water: ImageData;
  sea: Sea;
  /** Biển ngoài khung gần, một số mỗi điểm. */
  seaFar: { size: number; r: Uint8Array };
  ground: { w: number; h: number; z: Float32Array };
  net: Net;
  trees: Trees;
  /** Mực dư từng ngày trên lưới mặt đất. */
  free: Float32Array[];
};

export async function loadWorld(signal: AbortSignal): Promise<World3D> {
  const get = async (f: string) => {
    const r = await fetch(`${DATA_URL}/${f}`, { signal });
    if (!r.ok) throw new Error(`${f}: ${r.status}`);
    return r;
  };
  const meta = (await (await get("meta.json")).json()) as Meta3D;
  const [buf, treeBuf, net, water, g, sea, seaFar] = await Promise.all([
    get("houses.bin").then((r) => r.arrayBuffer()),
    get("trees.bin").then((r) => r.arrayBuffer()),
    get("net.json").then((r) => r.json() as Promise<NetFile>),
    pixels(`${DATA_URL}/water.png`),
    pixels(`${DATA_URL}/ground.png`),
    pixels(`${DATA_URL}/bien-song.png`).then(parseSea),
    pixels(`${DATA_URL}/bien-xa.png`).then((img) => ({ size: img.width, r: Uint8Array.from({ length: img.width * img.width }, (_, i) => img.data[i * 4]) })),
  ]);
  const size = g.width * g.height;
  const z = new Float32Array(size);
  const real = new Float32Array(size);
  for (let i = 0; i < size; i++) {
    real[i] = (g.data[i * 4] * 256 + g.data[i * 4 + 1]) * 0.05;
    z[i] = real[i] * meta.exaggeration;
  }
  const step = water.width / g.width;
  const at = (meta.extent[2] - meta.extent[0]) / g.width;
  const [seaLeft, seaTop, seaSide] = meta.sea.box;
  const isSea = new Uint8Array(size);
  for (let r = 0; r < g.height; r++)
    for (let c = 0; c < g.width; c++) {
      const col = Math.floor(((meta.extent[0] + (c + 0.5) * at - seaLeft) / seaSide) * sea.size);
      const row = Math.floor(((seaTop - meta.extent[3] + (r + 0.5) * at) / seaSide) * sea.size);
      isSea[r * g.width + c] = sea.rg[(row * sea.size + col) * 2] > 127 ? 1 : 0;
    }
  const free = [0, 1, 2].map((d) => {
    const depth = new Float32Array(size);
    for (let r = 0; r < g.height; r++) for (let c = 0; c < g.width; c++) depth[r * g.width + c] = water.data[(r * step * water.width + c * step) * 4 + d] * 0.02;
    return headroom({ w: g.width, h: g.height }, real, depth, isSea);
  });
  const houses = parseHouses(buf, meta);
  const [x0, , , y1] = meta.extent;
  const cell = ((meta.extent[2] - x0) / water.width) * step;
  for (let i = 0; i < houses.n; i++)
    for (let d = 0; d < 3; d++) houses.free[d * houses.n + i] = Math.min(sampleGrid({ w: g.width, h: g.height }, free[d], (houses.x[i] - x0) / cell - 0.5 / step, (y1 - houses.y[i]) / cell - 0.5 / step), -0.05);
  const ground = { w: g.width, h: g.height, z };
  const roads = parseNet(net);
  fillSpare(roads, (d, x, y) => spareAt({ meta, ground, free, water }, d, x, y));
  return { meta, houses, water, sea, seaFar, ground, net: roads, trees: parseTrees(treeBuf, meta), free };
}
