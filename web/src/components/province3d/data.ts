/**
 * Dữ liệu màn Toàn cảnh 3D (Đông Hòa), dựng sẵn bằng `data/tools/build_toan_canh_3d.py` vào web/public/geo3d.
 * Nhà: 18 byte một căn (6 số uint16 rồi 6 số uint8). Nước: ảnh ba kênh, mỗi kênh một ngày đo.
 */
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
  exaggeration: number;
  routes: { short: Route3D; safe: Route3D };
};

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
};

export function parseHouses(buf: ArrayBuffer, meta: Meta3D): Houses {
  const n = meta.houses;
  if (buf.byteLength !== n * 18) throw new Error(`houses.bin: cần ${n * 18} byte, nhận ${buf.byteLength}`);
  const a = new Uint16Array(buf, 0, n * 6);
  const b = new Uint8Array(buf, n * 12, n * 6);
  const [x0, y0, x1, y1] = meta.extent;
  const f = () => new Float32Array(n);
  const h: Houses = { n, x: f(), y: f(), length: f(), width: f(), angle: f(), ground: f(), eave: f(), depth: new Uint8Array(n * 3), ward: new Uint8Array(n), seed: new Uint8Array(n) };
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

export type World3D = { meta: Meta3D; houses: Houses; water: ImageData; ground: { w: number; h: number; z: Float32Array } };

export async function loadWorld(signal: AbortSignal): Promise<World3D> {
  const get = async (f: string) => {
    const r = await fetch(`${DATA_URL}/${f}`, { signal });
    if (!r.ok) throw new Error(`${f}: ${r.status}`);
    return r;
  };
  const meta = (await (await get("meta.json")).json()) as Meta3D;
  const [buf, water, g] = await Promise.all([get("houses.bin").then((r) => r.arrayBuffer()), pixels(`${DATA_URL}/water.png`), pixels(`${DATA_URL}/ground.png`)]);
  const z = new Float32Array(g.width * g.height);
  for (let i = 0; i < z.length; i++) z[i] = (g.data[i * 4] * 256 + g.data[i * 4 + 1]) * 0.05 * meta.exaggeration;
  return { meta, houses: parseHouses(buf, meta), water, ground: { w: g.width, h: g.height, z } };
}
