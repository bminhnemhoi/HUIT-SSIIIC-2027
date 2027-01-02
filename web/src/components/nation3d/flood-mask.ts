/** Vùng ngập vệ tinh vẽ thành một tấm quanh chỗ đang nhìn, để mặt đất và mặt đường nhìn gần cùng đọc. Nguồn không có độ sâu nên không dâng nước lên tường nhà. */
import { DataTexture, LinearFilter, RedFormat, Vector3 } from "three";

const PX = 1024;
/** Nửa cạnh tấm (m): vùng nhìn gần rộng nhất 2,2 km, dư để không phải vẽ lại liên tục. */
const HALF_M = 5000;
const STALE_M = 2400;

export type FloodShape = { box: [number, number, number, number]; rings: Float64Array[] };
type Area = { geometry: { type: string; coordinates: unknown } };

const mx = (lon: number) => (lon + 180) / 360;
const my = (lat: number) => (1 - Math.asinh(Math.tan((lat * Math.PI) / 180)) / Math.PI) / 2;

/** GeoJSON → đa giác theo Mercator 0–1, kèm khung để lọc nhanh. */
export function floodShapes(features: readonly Area[]): FloodShape[] {
  const out: FloodShape[] = [];
  for (const { geometry: g } of features) {
    const polys = (g.type === "MultiPolygon" ? g.coordinates : g.type === "Polygon" ? [g.coordinates] : []) as number[][][][];
    for (const poly of polys) {
      const box: FloodShape["box"] = [Infinity, Infinity, -Infinity, -Infinity];
      const rings = poly.map((ring) => {
        const r = new Float64Array(ring.length * 2);
        ring.forEach(([lon, lat], i) => {
          const [x, y] = [mx(lon), my(lat)];
          r.set([x, y], i * 2);
          box[0] = Math.min(box[0], x);
          box[1] = Math.min(box[1], y);
          box[2] = Math.max(box[2], x);
          box[3] = Math.max(box[3], y);
        });
        return r;
      });
      out.push({ box, rings });
    }
  }
  return out;
}

export const touches = (a: FloodShape["box"], b: FloodShape["box"]) => a[0] <= b[2] && a[2] >= b[0] && a[1] <= b[3] && a[3] >= b[1];

export function createFloodMask() {
  const data = new Uint8Array(PX * PX);
  const map = new DataTexture(data, PX, PX, RedFormat);
  map.magFilter = map.minFilter = LinearFilter;
  map.needsUpdate = true;
  /** Mép tây, mép bắc (m trong hệ của lớp nhìn gần), nghịch đảo cạnh; z = 0 là không có ngập quanh đây. */
  const place = new Vector3();
  const drawnAt = { x: Infinity, y: Infinity };
  let shapes: FloodShape[] = [];
  let ctx: OffscreenCanvasRenderingContext2D | null = null;
  return {
    map,
    place,
    set(next: FloodShape[]) {
      shapes = next;
      drawnAt.x = Infinity;
    },
    /** Gốc hệ mét đổi thì vẽ lại. */
    reset() {
      drawnAt.x = Infinity;
    },
    update(at: { x: number; y: number }, origin: { x: number; y: number }, unit: number) {
      if (Math.hypot(at.x - drawnAt.x, at.y - drawnAt.y) < STALE_M) return;
      Object.assign(drawnAt, at);
      const [west, north] = [at.x - HALF_M, at.y + HALF_M];
      const [x0, y0, size] = [origin.x + west * unit, origin.y - north * unit, HALF_M * 2 * unit];
      const near = shapes.filter((s) => touches(s.box, [x0, y0, x0 + size, y0 + size]));
      place.set(west, north, near.length ? 1 / (HALF_M * 2) : 0);
      if (!near.length) return;
      ctx ??= new OffscreenCanvas(PX, PX).getContext("2d", { willReadFrequently: true })!;
      ctx.clearRect(0, 0, PX, PX);
      ctx.beginPath();
      for (const s of near)
        for (const r of s.rings) {
          for (let i = 0; i < r.length; i += 2) ctx[i ? "lineTo" : "moveTo"](((r[i] - x0) / size) * PX, ((r[i + 1] - y0) / size) * PX);
          ctx.closePath();
        }
      ctx.fill("evenodd");
      const rgba = ctx.getImageData(0, 0, PX, PX).data;
      for (let i = 0; i < data.length; i++) data[i] = rgba[i * 4 + 3];
      map.needsUpdate = true;
    },
    dispose: () => map.dispose(),
  };
}

/** `floodAt`: 0 khô, 1 ngập; mép bẻ nhẹ theo nhiễu để hết bậc thang của lưới vệ tinh. Cần `vnoise` khai báo trước. */
export const FLOOD_GLSL = /* glsl */ `
uniform sampler2D uFloodMap;
uniform vec3 uFloodAt;
float floodAt(vec2 p) {
  if (uFloodAt.z <= 0.0) return 0.0;
  vec2 uv = vec2(p.x - uFloodAt.x, uFloodAt.y - p.y) * uFloodAt.z;
  if (min(uv.x, uv.y) < 0.0 || max(uv.x, uv.y) > 1.0) return 0.0;
  vec2 e = vec2(3.0 / ${PX}.0, 0.0);
  float m = texture2D(uFloodMap, uv).r * 0.4 + (texture2D(uFloodMap, uv + e).r + texture2D(uFloodMap, uv - e).r + texture2D(uFloodMap, uv + e.yx).r + texture2D(uFloodMap, uv - e.yx).r) * 0.15;
  return smoothstep(0.44, 0.56, m + (vnoise(p * 0.035) - 0.5) * 0.34 + (vnoise(p * 0.21) - 0.5) * 0.12);
}
`;
