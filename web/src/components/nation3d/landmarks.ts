/** Danh thắng 34 tỉnh: bảng vị trí, tệp mẫu và phép tính thuần. Khuôn tệp ghi ở data/tools/blender_danh_thang/khoi.py. */
import { fold } from "./communes";
import { keepHouses, type HouseTile } from "./tiles";

export const LANDMARK_DIR = "/geo3d/danh-thang";

export type Landmark = {
  id: string;
  ten: string;
  tinh: string;
  lon: number;
  lat: number;
  /** Hướng la bàn mà mặt trước nhìn ra (độ). */
  goc: number;
  dai: number;
  rong: number;
  cao: number;
  /** z = 0 của mẫu là mặt đất hay mặt nước. */
  mat_0: "dat" | "nuoc";
  uoc_tinh: boolean;
  /** Nền nhà mà mẫu thế chỗ. */
  thay_nha: [number, number][][];
};

/** Ảnh chụp thật, đã có người xem và chọn (data/tools/anh_danh_thang.py). */
export type SightPhoto = { rong: number; cao: number; tac_gia: string; giay_phep: string; trang_goc: string; nam: number | null };

export type Solid = { position: Float32Array; normal: Float32Array; color: Uint8Array; index: Uint16Array };

/** Hai mẫu gần và xa, đã xoay về trục đông, bắc, lên. Màu: đỏ, lục, lam, mã vật liệu. */
export function parseLandmark(buf: ArrayBuffer, goc: number): Solid[] {
  const g = (goc * Math.PI) / 180;
  const [c, s] = [Math.cos(g), Math.sin(g)];
  const out: Solid[] = [];
  for (let at = 0; at + 16 <= buf.byteLength; ) {
    const [nv, ni] = new Uint32Array(buf, at, 2);
    const step = new Float32Array(buf, at + 8, 1)[0];
    const v = new Int16Array(buf, at + 16, nv * 8);
    const position = new Float32Array(nv * 3);
    const normal = new Float32Array(nv * 3);
    const color = new Uint8Array(nv * 4);
    for (let i = 0; i < nv; i++) {
      const o = i * 8;
      const [x, y, nx, ny, rgb] = [v[o] * step, v[o + 1] * step, v[o + 3] / 32767, v[o + 4] / 32767, v[o + 7] & 0xffff];
      position.set([-x * c - y * s, x * s - y * c, v[o + 2] * step], i * 3);
      normal.set([-nx * c - ny * s, nx * s - ny * c, v[o + 5] / 32767], i * 3);
      color.set([((rgb >> 11) * 255) / 31, (((rgb >> 5) & 63) * 255) / 63, ((rgb & 31) * 255) / 31, v[o + 6]], i * 4);
    }
    const from = at + 16 + nv * 16;
    out.push({ position, normal, color, index: new Uint16Array(buf.slice(from, from + ni * 2)) });
    at = Math.ceil((from + ni * 2) / 4) * 4;
  }
  return out;
}

const inside = (x: number, y: number, ring: [number, number][]) => {
  let hit = false;
  for (let i = 0, j = ring.length - 1; i < ring.length; j = i++) {
    const [[x1, y1], [x2, y2]] = [ring[i], ring[j]];
    if (y1 > y !== y2 > y && x < ((x2 - x1) * (y - y1)) / (y2 - y1) + x1) hit = !hit;
  }
  return hit;
};

/** Bỏ những căn nhà gọn nằm đúng chỗ danh thắng đã dựng riêng. `tile`: ô ở mức `n` = 2^z. */
export function withoutLandmarks(h: HouseTile, tile: { x: number; y: number; n: number }, rings: [number, number][][]): HouseTile {
  const at = (i: number): [number, number] => [((tile.x + h.x[i]) / tile.n) * 360 - 180, (Math.atan(Math.sinh(Math.PI * (1 - (2 * (tile.y + h.y[i])) / tile.n))) * 180) / Math.PI];
  const [west, east] = [(tile.x / tile.n) * 360 - 180, ((tile.x + 1) / tile.n) * 360 - 180];
  const near = rings.filter((r) => r.some(([x]) => x >= west && x <= east));
  if (!near.length) return h;
  return keepHouses(h, (i) => !near.some((r) => inside(...at(i), r)));
}

/** Mức phóng thấy trọn công trình. */
export const landmarkZoom = (l: Landmark) => Math.min(Math.max(18.4 - Math.log2(Math.max(l.cao * 1.6, l.dai, l.rong, 30) / 40), 14.2), 18.2);

export function searchLandmarks(list: Landmark[], text: string, max = 3): Landmark[] {
  const q = fold(text);
  if (q.length < 2) return [];
  const words = q.split(/\s+/);
  return list.filter((l) => words.every((w) => fold(l.ten).includes(w))).slice(0, max);
}
