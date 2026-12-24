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

/** Vị trí Mercator (0–1) và độ dài `size` theo tọa độ tấm màu: góc, rồi bề ngang và bề dọc. */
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

/** Đa giác nước được tô màu của một ô mức `z`, tọa độ 0–1. Hồ vắt qua mép ô luôn được tô, để hai ô kề nhau giống nhau. */
export function freshPath(layer: VectorTileLayer, z: number): Path2D | null {
  const path = new Path2D();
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
    for (const ring of rings) {
      ring.forEach((p, j) => (j ? path.lineTo(p.x * k, p.y * k) : path.moveTo(p.x * k, p.y * k)));
      path.closePath();
    }
  }
  return any ? path : null;
}

export const FRESH_GLSL = /* glsl */ `
uniform sampler2D uFreshMap;
uniform vec4 uFreshAt; // xem toneSpot()
/** Màu nước tại chỗ; dòng chảy đậm nhạt nhẹ nên không phẳng lì. broad, mid: nhiễu 0–1. */
vec3 freshTone(vec2 at, float broad, float mid) {
  return texture2D(uFreshMap, at).rgb * (1.0 + (broad - 0.5) * 0.20 + (mid - 0.5) * 0.09);
}
`;
