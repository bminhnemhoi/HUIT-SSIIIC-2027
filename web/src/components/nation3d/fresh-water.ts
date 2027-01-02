/**
 * Nước sông, hồ lớn: kéo ảnh chụp về màu nước đo được của vùng đó, vì ảnh ghép từ nhiều ngày có chỗ đen, chỗ nâu, chỗ cắt ngang sông.
 * Ô nước phủ địa hình và mặt đất nhìn gần dùng chung tấm màu và chung cách chọn nước ở đây nên lại gần không đổi màu.
 * Tấm màu dựng bằng data/tools/vn3d/mau_nuoc.py.
 */
import type { VectorTileLayer } from "@mapbox/vector-tile";
import { EARTH_M } from "./tiles";

const TONE_URL = "/geo3d/vat-lieu/mau-nuoc.webp";
/** Khung tấm màu: kinh độ, vĩ độ. */
const FRAME = { w: 102, s: 8, e: 110, n: 23.6 };
const my = (lat: number) => (1 - Math.asinh(Math.tan((lat * Math.PI) / 180)) / Math.PI) / 2;
const [X0, Y0] = [(FRAME.w + 180) / 360, my(FRAME.n)];
const [DX, DY] = [(FRAME.e - FRAME.w) / 360, my(FRAME.s) - my(FRAME.n)];

/** Vị trí Mercator (0–1) và độ dài `size` theo tọa độ một nửa tấm màu (nửa trái sông, nửa phải hồ): góc, rồi bề ngang và bề dọc. */
export const toneSpot = (x: number, y: number, size: number): [number, number, number, number] => [(x - X0) / DX, (y - Y0) / DY, size / DX, size / DY];

let sheet: Promise<ImageBitmap | null> | null = null;
/** Không tải được thì thôi: sông giữ nguyên ảnh chụp, lần mở sau thử lại. */
export const toneSheet = () =>
  (sheet ??= fetch(TONE_URL)
    .then((r) => (r.ok ? r.blob() : Promise.reject(new Error(String(r.status)))))
    .then((b) => createImageBitmap(b, { colorSpaceConversion: "none", premultiplyAlpha: "none" }))
    .catch(() => ((sheet = null), null)));

const FLOWING = new Set(["ocean", "lagoon", "river", "canal", "stream", "tidal_channel", "dock"]);
/** Hồ nhỏ hơn mức này (ha) và ao nuôi giữ nguyên ảnh chụp. */
const LAKE_HA: Record<string, number> = { lake: 2, reservoir: 2, water: 2, basin: 2, oxbow: 2, moat: 2, pond: 10 };
export const paintsWater = (cls: unknown, ha: number) => typeof cls === "string" && (FLOWING.has(cls) || ha >= (LAKE_HA[cls] ?? Infinity));

type Pt = { x: number; y: number };
const area = (ring: Pt[]) => {
  let s = 0;
  for (let i = 0, j = ring.length - 1; i < ring.length; j = i++) s += ring[j].x * ring[i].y - ring[i].x * ring[j].y;
  return s / 2;
};

export type FreshPath = { flow: Path2D; lake: Path2D };
/** Độ đậm khi vẽ hồ trong tấm phủ: sông vẽ 1, hồ vẽ một nửa, shader dựa vào đó chọn màu; xem freshCover. */
const LAKE_ALPHA = 0.5;
export function fillFresh(g: OffscreenCanvasRenderingContext2D, p: FreshPath) {
  g.globalAlpha = LAKE_ALPHA;
  g.fill(p.lake, "nonzero");
  g.globalAlpha = 1;
  g.fill(p.flow, "nonzero");
}
/** Đa giác nước được tô màu của một ô mức `z`, tọa độ 0–1. Hồ vắt qua mép ô luôn được tô, để hai ô kề nhau giống nhau. */
export function freshPath(layer: VectorTileLayer, z: number): FreshPath | null {
  const [flow, lake] = [new Path2D(), new Path2D()];
  const k = 1 / layer.extent;
  const ha = ((2 * Math.PI * EARTH_M) / 2 ** z / layer.extent) ** 2 / 1e4;
  let any = false;
  for (let i = 0; i < layer.length; i++) {
    const f = layer.feature(i);
    const cls = f.properties.class;
    if (f.type !== 3 || !paintsWater(cls, Infinity)) continue;
    const rings = f.loadGeometry();
    const crosses = rings.some((r) => r.some((p) => p.x <= 0 || p.y <= 0 || p.x >= layer.extent || p.y >= layer.extent));
    if (!crosses && !paintsWater(cls, Math.abs(rings.reduce((s, r) => s + area(r), 0)) * ha)) continue;
    any = true;
    const path = FLOWING.has(cls as string) ? flow : lake;
    for (const ring of rings) {
      ring.forEach((p, j) => (j ? path.lineTo(p.x * k, p.y * k) : path.moveTo(p.x * k, p.y * k)));
      path.closePath();
    }
  }
  return any ? { flow, lake } : null;
}

/** Dòng chảy đậm nhạt nhẹ nên không phẳng lì. broad, mid: nhiễu 0–1. */
export const FRESH_GLSL = /* glsl */ `
/** Từ độ đậm trong tấm phủ (sông 1, hồ 0,5) ra phần phủ và phần là hồ. */
float freshCover(float a) { return min(a * 2.0, 1.0); }
float lakeShare(float a) { return smoothstep(0.85, 0.6, a); }
/** Trung vị cả năm ra nâu ô liu, lẫn vào đất: sông phù sa (đỏ hơn lục) đẩy sáng và ấm, sông trong đẩy về xanh. Nâu hay xanh vẫn theo số đo. */
vec3 clearOfLand(vec3 tone) { return tone * mix(vec3(0.96, 1.06, 1.18), vec3(1.25, 1.15, 1.10), smoothstep(-0.12, 0.08, tone.r - tone.g)); }
vec3 freshTone(vec3 tone, float broad, float mid) { return clearOfLand(tone) * (1.0 + (broad - 0.5) * 0.20 + (mid - 0.5) * 0.09); }
`;

/** Mặt đất nhìn gần đã dùng gần hết số tấm ảnh card cho phép, nên nhận thẳng một mảng điểm màu quanh chỗ nhìn, nội suy như đọc từ tấm. */
const SIDE = 6;
export const FRESH_NEAR_GLSL = /* glsl */ `${FRESH_GLSL}
uniform vec3 uFresh[${SIDE * SIDE * 2}]; // sông rồi tới hồ
uniform vec4 uFreshAt; // gốc hệ mét theo điểm của mảng, số điểm trên một mét
vec3 freshNear(vec2 p, int from) {
  vec2 t = clamp(uFreshAt.xy + vec2(p.x, -p.y) * uFreshAt.zw, 0.0, ${SIDE - 1}.0 - 0.001);
  ivec2 i = ivec2(t);
  vec2 f = fract(t);
  int k = from * ${SIDE * SIDE} + i.y * ${SIDE} + i.x;
  return mix(mix(uFresh[k], uFresh[k + 1], f.x), mix(uFresh[k + ${SIDE}], uFresh[k + ${SIDE + 1}], f.x), f.y);
}
`;

/** `width`: bề ngang một nửa tấm. */
export type ToneGrid = { width: number; height: number; data: ArrayLike<number> };
export const toneGrid = async (): Promise<ToneGrid | null> => {
  const img = await toneSheet();
  if (!img) return null;
  const g = new OffscreenCanvas(img.width, img.height).getContext("2d")!;
  g.drawImage(img, 0, 0);
  return { width: img.width / 2, height: img.height, data: g.getImageData(0, 0, img.width, img.height).data };
};
/** Góc của mảng điểm quanh `c` (Mercator 0–1) trên tấm màu. */
export const patchCorner = (g: ToneGrid, c: { x: number; y: number }): [number, number] => {
  const [u, v] = toneSpot(c.x, c.y, 0);
  return [Math.round(u * g.width - 0.5) - SIDE / 2 + 1, Math.round(v * g.height - 0.5) - SIDE / 2 + 1];
};
/** Chép mảng điểm của sông rồi của hồ vào `to` (RGB 0–1, từng hàng từ bắc xuống); ngoài tấm lấy điểm ở mép. */
export function patchTone(g: ToneGrid, [i, j]: [number, number], to: Float32Array) {
  for (let half = 0; half < 2; half++)
    for (let r = 0; r < SIDE; r++)
      for (let c = 0; c < SIDE; c++) {
        const q = (Math.min(Math.max(j + r, 0), g.height - 1) * g.width * 2 + half * g.width + Math.min(Math.max(i + c, 0), g.width - 1)) * 4;
        for (let e = 0; e < 3; e++) to[((half * SIDE + r) * SIDE + c) * 3 + e] = g.data[q + e] / 255;
      }
}
export const PATCH_LENGTH = SIDE * SIDE * 3 * 2;
