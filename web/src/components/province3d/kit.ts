/**
 * Khuôn nhà Việt Nam dùng khi nhìn gần. Mỗi đỉnh gồm neo (phần của dài, rộng, cao tường, độ cao mái) cộng độ lệch tính
 * bằng mét, nên một khuôn vừa với mọi nền nhà mà hiên, gờ, cột vẫn đúng cỡ thật.
 * Vị trí, kích thước, hướng nhà là dữ liệu thật; kiểu nhà chọn theo kích thước nền và màu mái trên ảnh (minh họa).
 */
import { BufferAttribute, type BufferGeometry } from "three";

export const PART = { wall: 0, roof: 1, porch: 2, slab: 3, trim: 4, steel: 5, rail: 6, shed: 7, ring: 8 } as const;
/** Mẫu dựng trong Blender (data/tools/blender_nha_3d.py) dùng thêm phần 9–20: tường trơn, kính, gỗ, cửa cuốn, sắt, lá... */
export const MODEL = { tile: 0, iron: 1, tube2: 2, tube3: 3, flat: 4, barn: 5, school: 6, shop: 7 } as const;
export const MODEL_COUNT = 8;
export const KIT = { gable: 0, tube2: 1, tube3: 2, flat: 3, barn: 4, school: 5, hut: 6, shop: 7 } as const;
export type KitId = (typeof KIT)[keyof typeof KIT];
export const KIT_COUNT = 8;

type P = [ax: number, ay: number, az: number, aw: number, ox: number, oy: number, oz: number];
type Out = { anchor: number[]; offset: number[]; part: number[] };

const tri = (o: Out, part: number, a: P, b: P, c: P) => {
  for (const p of [a, b, c]) {
    o.anchor.push(p[0], p[1], p[2], p[3]);
    o.offset.push(p[4], p[5], p[6]);
    o.part.push(part);
  }
};
const quad = (o: Out, part: number, a: P, b: P, c: P, d: P) => {
  tri(o, part, a, b, c);
  tri(o, part, a, c, d);
};
/** Hộp từ góc `l` tới góc `h`; bỏ đáy vì không bao giờ nhìn thấy. */
const box = (o: Out, part: number, l: P, h: P, top: number = part) => {
  const v = (i: number, j: number, k: number): P => {
    const x = i ? h : l;
    const y = j ? h : l;
    const z = k ? h : l;
    return [x[0], y[1], z[2], z[3], x[4], y[5], z[6]];
  };
  quad(o, part, v(0, 0, 0), v(1, 0, 0), v(1, 0, 1), v(0, 0, 1));
  quad(o, part, v(1, 1, 0), v(0, 1, 0), v(0, 1, 1), v(1, 1, 1));
  quad(o, part, v(1, 0, 0), v(1, 1, 0), v(1, 1, 1), v(1, 0, 1));
  quad(o, part, v(0, 1, 0), v(0, 0, 0), v(0, 0, 1), v(0, 1, 1));
  quad(o, top, v(0, 0, 1), v(1, 0, 1), v(1, 1, 1), v(0, 1, 1));
};
const h = 0.5;
const walls = (o: Out, part: number = PART.wall) => box(o, part, [-h, -h, 0, 0, 0, 0, -1.6], [h, h, 1, 0, 0, 0, 0], PART.slab);

/** Mái hai dốc có bề dày, đua ra `ex` ở đầu hồi và `ey` ở giọt gianh. */
const gableRoof = (o: Out, ex: number, ey: number, drop: number) => {
  for (const s of [-1, 1]) {
    const e = (x: number, t: number): P => [x * h, s * h, 1, 0, x * ex, s * ey, -drop + t];
    const r = (x: number, t: number): P => [x * h, 0, 1, 1, x * ex, 0, t];
    quad(o, PART.roof, e(-1, 0.14), e(1, 0.14), r(1, 0.14), r(-1, 0.14));
    quad(o, PART.trim, e(-1, 0), e(1, 0), e(1, 0.14), e(-1, 0.14));
    quad(o, PART.trim, e(1, 0), r(1, 0), r(1, 0.14), e(1, 0.14));
    quad(o, PART.trim, e(-1, 0), r(-1, 0), r(-1, 0.14), e(-1, 0.14));
  }
  for (const x of [-1, 1]) tri(o, PART.wall, [x * h, -h, 1, 0, 0, 0, 0], [x * h, h, 1, 0, 0, 0, 0], [x * h, 0, 1, 1, 0, 0, 0]);
  box(o, PART.roof, [-h, 0, 1, 1, -ex, -0.16, 0.1], [h, 0, 1, 1, ex, 0.16, 0.26]);
};
const post = (o: Out, ax: number, ay: number, ox: number, oy: number, az: number, top: number, w = 0.11) =>
  box(o, PART.trim, [ax, ay, 0, 0, ox - w, oy - w, -1.2], [ax, ay, az, 0, ox + w, oy + w, top]);

/** Hiên lợp tôn dọc mặt trước (cạnh -y), có cột và nền xi măng. */
const porch = (o: Out, depth: number, posts: number) => {
  const z = (out: boolean, t: number): number => (out ? -0.95 : -0.35) + t;
  const p = (x: number, out: boolean, t: number): P => [x * h, -h, 1, 0, x * 0.1, out ? -depth : 0, z(out, t)];
  quad(o, PART.porch, p(-1, true, 0.06), p(1, true, 0.06), p(1, false, 0.06), p(-1, false, 0.06));
  quad(o, PART.trim, p(-1, true, -0.06), p(1, true, -0.06), p(1, true, 0.06), p(-1, true, 0.06));
  for (let i = 0; i < posts; i++) {
    const a = i / (posts - 1) - 0.5;
    post(o, a, -h, a < 0 ? 0.15 : a > 0 ? -0.15 : 0, -depth + 0.18, 1, -0.95, 0.07);
  }
  box(o, PART.slab, [-h, -h, 0, 0, 0, -depth - 0.2, -1.2], [h, -h, 0, 0, 0, 0, 0.16]);
};
const tank = (o: Out, ax: number, ay: number, az: number, base: number) => {
  const r = 0.55;
  for (const x of [-0.7, 0.7]) box(o, PART.trim, [ax, ay, az, 0, x - 0.06, -0.45, base], [ax, ay, az, 0, x + 0.06, 0.45, base + 0.7]);
  const ring = (x: number, i: number): P => [ax, ay, az, 0, x, Math.cos((i / 10) * Math.PI * 2) * r, base + 1.2 + Math.sin((i / 10) * Math.PI * 2) * r];
  for (let i = 0; i < 10; i++) {
    quad(o, PART.steel, ring(-0.95, i), ring(0.95, i), ring(0.95, i + 1), ring(-0.95, i + 1));
    for (const x of [-0.95, 0.95]) tri(o, PART.steel, [ax, ay, az, 0, x * 1.12, 0, base + 1.2], ring(x, i), ring(x, i + 1));
  }
};
const parapet = (o: Out, high: number) => {
  const t = 0.16;
  box(o, PART.rail, [-h, -h, 1, 0, 0, 0, 0], [h, -h, 1, 0, 0, t, high]);
  box(o, PART.rail, [-h, h, 1, 0, 0, -t, 0], [h, h, 1, 0, 0, 0, high]);
  box(o, PART.rail, [-h, -h, 1, 0, 0, 0, 0], [-h, h, 1, 0, t, 0, high]);
  box(o, PART.rail, [h, -h, 1, 0, -t, 0, 0], [h, h, 1, 0, 0, 0, high]);
};
/** Nhà ống: mặt tiền ở đầu +x, ban công từng tầng, tum và bồn nước trên mái. */
const tube = (o: Out, floors: number) => {
  walls(o);
  parapet(o, 0.85);
  box(o, PART.wall, [-0.3, -h, 1, 0, 0, 0.2, 0], [-0.02, 0.1, 1, 0, 0, 0, 2.4], PART.slab);
  box(o, PART.slab, [-0.3, -h, 1, 0, -0.25, -0.05, 2.4], [-0.02, 0.1, 1, 0, 0.25, 0.25, 2.55]);
  tank(o, -0.4, 0.2, 1, 0);
  for (let f = 1; f < floors; f++) {
    const z = f / floors;
    box(o, PART.slab, [h, -h, z, 0, 0, 0, -0.1], [h, h, z, 0, 1.15, 0, 0.1]);
    box(o, PART.rail, [h, -h, z, 0, 1.07, 0, 0.1], [h, h, z, 0, 1.15, 0, 1.0]);
    for (const s of [-1, 1]) box(o, PART.rail, [h, s * h, z, 0, 0, s < 0 ? 0 : -0.08, 0.1], [h, s * h, z, 0, 1.15, s < 0 ? 0.08 : 0, 1.0]);
  }
  const a = (out: boolean, y: number): P => [h, y * h, 1 / floors, 0, out ? 2.1 : 0.02, 0, out ? -0.85 : -0.35];
  quad(o, PART.porch, a(true, -1), a(true, 1), a(false, 1), a(false, -1));
};

const BUILD: ((o: Out) => void)[] = [];
BUILD[KIT.gable] = (o) => {
  walls(o);
  gableRoof(o, 0.4, 0.55, 0.16);
  porch(o, 2.1, 4);
};
BUILD[KIT.tube2] = (o) => tube(o, 2);
BUILD[KIT.tube3] = (o) => tube(o, 3);
BUILD[KIT.flat] = (o) => {
  walls(o);
  parapet(o, 0.55);
  porch(o, 1.7, 3);
  tank(o, -0.28, 0.15, 1, 0);
};
BUILD[KIT.barn] = (o) => {
  walls(o, PART.shed);
  gableRoof(o, 0.5, 0.5, 0.1);
  box(o, PART.roof, [-0.4, 0, 1, 1, 0, -0.7, 0.25], [0.4, 0, 1, 1, 0, 0.7, 0.75]);
};
BUILD[KIT.school] = (o) => {
  walls(o);
  gableRoof(o, 0.5, 0.6, 0.1);
  for (const z of [0.5, 1]) box(o, PART.slab, [-h, -h, z, 0, 0, -2.0, -0.22], [h, -h, z, 0, 0, 0, -0.04]);
  box(o, PART.rail, [-h, -h, 0.5, 0, 0, -2.0, -0.04], [h, -h, 0.5, 0, 0, -1.9, 0.95]);
  for (let i = 0; i <= 10; i++) post(o, i / 10 - 0.5, -h, i === 0 ? 0.16 : i === 10 ? -0.16 : 0, -1.86, 1, -0.2, 0.13);
  box(o, PART.slab, [-h, -h, 0, 0, 0, -2.2, -1.2], [h, -h, 0, 0, 0, 0, 0.25]);
};
BUILD[KIT.hut] = (o) => {
  box(o, PART.shed, [-h, -h, 0, 0, 0.1, 0.1, -1.2], [h, h, 1, 0, -0.1, -0.1, -0.25], PART.slab);
  const p = (x: number, y: number, t: number): P => [x * h, y * h, 1, 0, x * 0.3, y * 0.35, (y > 0 ? 0.35 : -0.2) + t];
  quad(o, PART.porch, p(-1, -1, 0.08), p(1, -1, 0.08), p(1, 1, 0.08), p(-1, 1, 0.08));
  quad(o, PART.trim, p(-1, -1, 0), p(1, -1, 0), p(1, -1, 0.08), p(-1, -1, 0.08));
  for (const x of [-1, 1]) quad(o, PART.trim, p(x, -1, 0), p(x, 1, 0), p(x, 1, 0.08), p(x, -1, 0.08));
};

BUILD[KIT.shop] = BUILD[KIT.flat];

/** Viền báo ngập: dải phẳng quanh nền nhà, shader đặt nó ngay trên mặt nước. */
const ring = (o: Out) => {
  const i = 0.5;
  const w = 1.15;
  const c: [number, number][] = [[-1, -1], [1, -1], [1, 1], [-1, 1]];
  for (let k = 0; k < 4; k++) {
    const [a, b] = [c[k], c[(k + 1) % 4]];
    const v = ([x, y]: [number, number], d: number): P => [x * h, y * h, 0, 0, x * d, y * d, 0];
    quad(o, PART.ring, v(a, i + w), v(b, i + w), v(b, i), v(a, i));
  }
};

export type KitTemplate = { anchor: BufferAttribute; offset: BufferAttribute; part: BufferAttribute; triangles: number };

export function kitTemplates(): KitTemplate[] {
  return BUILD.map((build) => {
    const o: Out = { anchor: [], offset: [], part: [] };
    build(o);
    ring(o);
    return {
      anchor: new BufferAttribute(new Float32Array(o.anchor), 4),
      offset: new BufferAttribute(new Float32Array(o.offset), 3),
      part: new BufferAttribute(new Float32Array(o.part), 1),
      triangles: o.part.length / 3,
    };
  });
}
/** Đọc nha.bin và nha-xa.bin: mỗi mẫu [số đỉnh, số chỉ số, đỉnh i16 x 8, chỉ số u16, đệm tròn 4 byte]. */
export function parseModels(buf: ArrayBuffer): (KitTemplate & { index: BufferAttribute })[] {
  const out: (KitTemplate & { index: BufferAttribute })[] = [];
  let at = 0;
  while (at < buf.byteLength) {
    const [nv, ni] = new Uint32Array(buf, at, 2);
    const v = new Int16Array(buf, at + 8, nv * 8);
    const anchor = new Float32Array(nv * 4);
    const offset = new Float32Array(nv * 3);
    const part = new Float32Array(nv);
    for (let i = 0; i < nv; i++) {
      for (let k = 0; k < 4; k++) anchor[i * 4 + k] = v[i * 8 + k] / 10000;
      for (let k = 0; k < 3; k++) offset[i * 3 + k] = v[i * 8 + 4 + k] / 1000;
      part[i] = v[i * 8 + 7];
    }
    out.push({
      anchor: new BufferAttribute(anchor, 4),
      offset: new BufferAttribute(offset, 3),
      part: new BufferAttribute(part, 1),
      index: new BufferAttribute(new Uint16Array(buf.slice(at + 8 + nv * 16, at + 8 + nv * 16 + ni * 2)), 1),
      triangles: ni / 3,
    });
    at += Math.ceil((8 + nv * 16 + ni * 2) / 4) * 4;
  }
  if (out.length !== MODEL_COUNT) throw new Error(`mẫu nhà: cần ${MODEL_COUNT} mẫu, nhận ${out.length}`);
  return out;
}

/** Mẫu chi tiết cho căn này, hoặc -1 khi nền nhà quá nhỏ so với cửa và ban công của mẫu. */
export function modelFor(kit: KitId, length: number, width: number, tone: RoofTone): number {
  if (kit === KIT.gable) return length < 7 || width < 4 || length > 24 ? -1 : isTile(tone) ? MODEL.tile : MODEL.iron;
  if ((kit === KIT.tube2 || kit === KIT.tube3) && width >= 4 && length >= 8) return kit === KIT.tube2 ? MODEL.tube2 : MODEL.tube3;
  if (kit === KIT.flat && width >= 5 && length >= 7 && length <= 24) return MODEL.flat;
  if (kit === KIT.shop && width >= 5 && length >= 6 && length <= 20) return MODEL.shop;
  if (kit === KIT.barn && width >= 8 && length >= 12) return MODEL.barn;
  if (kit === KIT.school && width >= 6 && length >= 20) return MODEL.school;
  return -1;
}
export const applyKit = (g: BufferGeometry, t: KitTemplate & { index?: BufferAttribute }) => {
  if (t.index) g.setIndex(t.index);
  g.setAttribute("aAnchor", t.anchor);
  g.setAttribute("position", t.offset);
  g.setAttribute("aPart", t.part);
};

export type RoofTone = { r: number; g: number; b: number } | null;
/** Mái ngói đỏ trên ảnh: kênh đỏ trội hẳn. */
export const isTile = (c: RoofTone) => c != null && c.r > c.b * 1.22 && c.r > c.g * 1.12;

/** Chọn kiểu nhà từ kích thước nền, màu mái và khoảng cách tới đường. `seed` 0–1 cố định cho từng căn. */
export function chooseKit(length: number, width: number, tone: RoofTone, roadM: number, seed: number): KitId {
  const area = length * width;
  if (area < 24 || width < 2.6) return KIT.hut;
  if (length > 26 && width > 6 && width < 14 && length / width > 2.8) return isTile(tone) || seed > 0.5 ? KIT.school : KIT.barn;
  if (area > 330) return KIT.barn;
  if (isTile(tone)) return KIT.gable;
  // Nhà ống bám mặt đường, hẹp và sâu.
  if (width < 7.2 && length / width > 1.7 && roadM < 26) return seed < 0.22 ? KIT.tube3 : seed < 0.62 ? KIT.tube2 : KIT.gable;
  // Quán mái bằng, mặt mở ra đường.
  if (roadM < 14 && seed > 0.8) return KIT.shop;
  return seed < 0.2 ? KIT.flat : KIT.gable;
}

/** Cao tường (m) theo kiểu nhà. */
export const eaveOf = (kit: KitId, eave: number, seed: number) =>
  kit === KIT.tube2 ? 6.9 + seed * 0.5 : kit === KIT.tube3 ? 10.2 + seed * 0.6 : kit === KIT.school ? 7.2 : kit === KIT.barn ? 5.4 + seed : kit === KIT.hut ? 2.4 : Math.max(eave, 3.3);
/** Nóc cao hơn đầu tường bao nhiêu (m); với nhà mái bằng là chiều cao tầng 2, bằng 0 thì nhà một tầng. */
export const riseOf = (kit: KitId, width: number, seed: number) => (kit === KIT.flat ? (seed < 0.08 ? 3.4 : 0) : kit === KIT.barn ? Math.min(width * 0.12, 2.6) : kit === KIT.gable || kit === KIT.school ? Math.min(width * 0.27, 3.1) : 0);
