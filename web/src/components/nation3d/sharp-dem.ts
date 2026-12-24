/**
 * Độ cao cho MapLibre: z5–z12 lấy từ terrain.pmtiles; z13, z14 lấy từ vach-2.pmtiles ở vùng núi đá vôi.
 * Ngoài biên giới lấy từ vien.pmtiles, để chân trời không cụt. MapLibre không giữ ô cha khi ô con
 * trống, nên ô z13, z14 nơi khác được nội suy từ z12 ngay tại đây, đúng phép mà data/tools/vn3d/vach.py dùng ở rìa vùng: hai bên khớp nhau.
 */
import type { PMTiles } from "pmtiles";
import type { RasterDEMSourceSpecification, RequestParameters, StyleSpecification } from "maplibre-gl";
import { DEM_Z } from "./tiles";

export const DEM_SCHEME = "docao";
const TOP_Z = 14;
const SIDE = 256;
const KEEP = 48;
/** MapLibre hiểu mảng rỗng là ô không có số đo. */
const EMPTY = new ArrayBuffer(0);
/** Khung chung của terrain.pmtiles và vien.pmtiles. */
const BOUNDS: [number, number, number, number] = [100.1, 6.8, 117.9, 24.9];

/** Ô `z/x/y` (z > 12) nội suy song tuyến từ lưới z12. `at`: độ cao tại điểm z12 theo chỉ số toàn cục. */
export function enlarge(at: (col: number, row: number) => number, z: number, x: number, y: number): Float32Array {
  const k = 2 ** (z - DEM_Z);
  const w = SIDE / k + 2;
  const [c0, r0] = [(x * SIDE) / k - 1, (y * SIDE) / k - 1];
  const src = new Float32Array(w * w);
  for (let r = 0; r < w; r++) for (let c = 0; c < w; c++) src[r * w + c] = at(c0 + c, r0 + r);
  const out = new Float32Array(SIDE * SIDE);
  for (let j = 0; j < SIDE; j++) {
    const v = (j + 0.5) / k + 0.5;
    const r = Math.floor(v);
    const fr = v - r;
    for (let i = 0; i < SIDE; i++) {
      const u = (i + 0.5) / k + 0.5;
      const c = Math.floor(u);
      const fc = u - c;
      const o = r * w + c;
      out[j * SIDE + i] = (src[o] * (1 - fc) + src[o + 1] * fc) * (1 - fr) + (src[o + w] * (1 - fc) + src[o + w + 1] * fc) * fr;
    }
  }
  return out;
}

/** Độ cao từ điểm ảnh terrarium. Vòng lặp trần: chạy trên luồng vẽ, hàng chục ô tới cùng lúc khi kéo nhanh. */
function heightsOf(px: Uint8ClampedArray): Float32Array {
  const out = new Float32Array(SIDE * SIDE);
  for (let i = 0, k = 0; i < out.length; i++, k += 4) out[i] = px[k] * 256 + px[k + 1] + px[k + 2] / 256 - 32768;
  return out;
}

function picture(h: Float32Array): Promise<ImageBitmap> {
  const img = new ImageData(SIDE, SIDE);
  const d = img.data;
  for (let i = 0, k = 0; i < h.length; i++, k += 4) {
    const q = Math.round((h[i] + 32768) * 256);
    d[k] = q >> 16;
    d[k + 1] = (q >> 8) & 255;
    d[k + 2] = q & 255;
    d[k + 3] = 255;
  }
  return createImageBitmap(img, { colorSpaceConversion: "none", premultiplyAlpha: "none" });
}

async function decode(data: ArrayBuffer): Promise<Float32Array> {
  const bmp = await createImageBitmap(new Blob([data], { type: "image/png" }), { colorSpaceConversion: "none", premultiplyAlpha: "none" });
  const g = new OffscreenCanvas(SIDE, SIDE).getContext("2d", { willReadFrequently: true })!;
  g.drawImage(bmp, 0, 0);
  bmp.close();
  return heightsOf(g.getImageData(0, 0, SIDE, SIDE).data);
}

let cliffFile: PMTiles | null = null;
const cliffKnown = new Map<string, Promise<boolean>>();
/** Ô z14 này có nằm trong vùng núi đá vôi không: tệp vách chỉ chứa ô của vùng đó. */
export function onLimestone(x: number, y: number): Promise<boolean> {
  if (!cliffFile) return Promise.resolve(false);
  const [a, b] = [x >> 1, y >> 1];
  const key = `${a}/${b}`;
  const p = cliffKnown.get(key) ?? cliffFile.getZxy(TOP_Z - 1, a, b).then((r) => !!r, () => false);
  cliffKnown.set(key, p);
  return p;
}

/** Bộ nạp cho `addProtocol(DEM_SCHEME, …)`. Thiếu vach-2.pmtiles thì cả nước dùng số đo nội suy; thiếu vien.pmtiles thì ngoài biên giới là mặt phẳng. */
export function sharpDem(base: PMTiles, cliffs: PMTiles, rim: PMTiles) {
  const wide = async (z: number, x: number, y: number, signal?: AbortSignal) => (await rim.getZxy(z, x, y, signal).catch(() => undefined)) ?? base.getZxy(z, x, y, signal);
  cliffFile = cliffs;
  cliffKnown.clear();
  const kept = new Map<string, Promise<Float32Array | null>>();
  const coarse = (x: number, y: number) => {
    const key = `${x}/${y}`;
    const p = kept.get(key) ?? wide(DEM_Z, x, y).then((r) => (r ? decode(r.data) : null));
    kept.delete(key);
    kept.set(key, p);
    p.catch(() => kept.delete(key));
    if (kept.size > KEEP) kept.delete(kept.keys().next().value!);
    return p;
  };
  return async ({ url }: RequestParameters, { signal }: AbortController): Promise<{ data: ArrayBuffer | ImageBitmap }> => {
    const [z, x, y] = url.slice(DEM_SCHEME.length + 3).split("/").map(Number);
    const made = await (z > DEM_Z ? cliffs.getZxy(z, x, y, signal).catch(() => undefined) : wide(z, x, y, signal));
    signal.throwIfAborted();
    if (made || z <= DEM_Z) return { data: made?.data ?? EMPTY };
    const k = 2 ** (z - DEM_Z);
    const [px, py] = [Math.floor(x / k), Math.floor(y / k)];
    // Ô con sát mép ô z12 cần thêm một hàng điểm của ô bên cạnh.
    const near = (v: number, p: number) => [p, ...(v % k === 0 ? [p - 1] : []), ...(v % k === k - 1 ? [p + 1] : [])];
    const parts = new Map<number, Float32Array | null>();
    await Promise.all(near(y, py).flatMap((b) => near(x, px).map(async (a) => void parts.set((b - py + 1) * 3 + a - px + 1, await coarse(a, b)))));
    signal.throwIfAborted();
    if (!parts.get(4)) return { data: EMPTY };
    const [cx, cy] = [(px - 1) * SIDE, (py - 1) * SIDE];
    const at = (col: number, row: number) => {
      const [c, r] = [col - cx, row - cy];
      return parts.get((r >> 8) * 3 + (c >> 8))?.[(r & 255) * SIDE + (c & 255)] ?? 0;
    };
    return { data: await picture(enlarge(at, z, x, y)) };
  };
}

/** Đổi nguồn độ cao của mặt đất và bóng núi sang bộ nạp trên. Bóng núi dừng ở z12: vách đá vôi đã có lớp sườn núi lo. */
export function withSharpDem(style: StyleSpecification): StyleSpecification {
  const dem: RasterDEMSourceSpecification = { type: "raster-dem", tiles: [`${DEM_SCHEME}://{z}/{x}/{y}`], encoding: "terrarium", tileSize: 256, minzoom: 5, maxzoom: TOP_Z, bounds: BOUNDS };
  return { ...style, sources: { ...style.sources, dem, "dem-bong": { ...dem, maxzoom: DEM_Z } } };
}
