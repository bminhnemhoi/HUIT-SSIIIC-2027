/**
 * Lấy mẫu dữ liệu nền quanh điểm nhấn: đổi hình nhà và vùng đất (GeoJSON kinh/vĩ độ) sang mét cục bộ, đo đặc trưng cho
 * `classifyArea`, và trả danh sách nhà thật cho `generateScene`. Hàm thuần: lớp bản đồ lấy đối tượng từ MapLibre rồi gọi vào.
 */
import type { AreaFeatures } from "./classify";
import { RADIUS_M, type RealBuilding } from "./generate";

type Ring = number[][];
export type GeoFeature = {
  /** Mã đối tượng của ô vector (MapLibre trả ở `feature.id`); cùng một nhà bị cắt qua nhiều ô thì cùng mã. */
  id?: string | number;
  geometry: { type: string; coordinates: unknown };
  properties?: Record<string, unknown> | null;
};

/** Nhà từ 4 tầng trở lên (khớp chú thích `tallShare` trong classify.ts). */
export const TALL_M = 12;
/** Bước lưới lấy mẫu vùng đất (m): đĩa 200 m có khoảng 1 250 điểm, đủ mịn cho tỷ lệ ruộng và rừng. */
const LANDUSE_STEP_M = 10;
const M_PER_DEG_LAT = 111_320;
const FARM_KINDS = new Set(["farmland", "farmyard", "orchard", "vineyard", "plant_nursery", "allotments", "meadow"]);
const FOREST_KINDS = new Set(["forest", "wood", "natural_wood"]);

/** Chiếu kinh/vĩ độ sang mét quanh tâm (phép chiếu chữ nhật đều, sai số không đáng kể trong bán kính vài trăm mét). */
export function localProjector([lng0, lat0]: [number, number]) {
  const mPerDegLng = M_PER_DEG_LAT * Math.cos((lat0 * Math.PI) / 180);
  return ([lng, lat]: number[]): [number, number] => [(lng - lng0) * mPerDegLng, -(lat - lat0) * M_PER_DEG_LAT];
}

/** Các đa giác (vòng ngoài, rồi các lỗ) của Polygon hoặc MultiPolygon; kiểu hình khác bị bỏ qua. */
function polygonsOf(f: GeoFeature): Ring[][] {
  if (f.geometry.type === "Polygon") return [f.geometry.coordinates as Ring[]];
  if (f.geometry.type === "MultiPolygon") return f.geometry.coordinates as Ring[][];
  return [];
}

function ringArea(ring: Ring): number {
  let a = 0;
  for (let i = 0, j = ring.length - 1; i < ring.length; j = i++) a += ring[j][0] * ring[i][1] - ring[i][0] * ring[j][1];
  return Math.abs(a) / 2;
}

function inRing(x: number, z: number, ring: Ring): boolean {
  let inside = false;
  for (let i = 0, j = ring.length - 1; i < ring.length; j = i++) {
    const [xi, zi] = ring[i];
    const [xj, zj] = ring[j];
    if (zi > z !== zj > z && x < ((xj - xi) * (z - zi)) / (zj - zi) + xi) inside = !inside;
  }
  return inside;
}

/**
 * Hình chữ nhật bao nhỏ nhất theo hướng một cạnh của các vòng ngoài: đủ tốt cho chân nhà, thường gần chữ nhật.
 * Nhận nhiều vòng để ghép các mảnh của cùng một nhà bị cắt ở mép ô dữ liệu.
 */
function orientedBox(rings: Ring[]) {
  const points = rings.flat();
  let best = { area: Number.POSITIVE_INFINITY, x: 0, z: 0, w: 0, d: 0, theta: 0 };
  for (const ring of rings)
  for (let i = 0; i + 1 < ring.length; i++) {
    const theta = Math.atan2(ring[i + 1][1] - ring[i][1], ring[i + 1][0] - ring[i][0]);
    const c = Math.cos(theta);
    const s = Math.sin(theta);
    let [u0, u1, v0, v1] = [Infinity, -Infinity, Infinity, -Infinity];
    for (const [x, z] of points) {
      const u = x * c + z * s;
      const v = -x * s + z * c;
      [u0, u1, v0, v1] = [Math.min(u0, u), Math.max(u1, u), Math.min(v0, v), Math.max(v1, v)];
    }
    const area = (u1 - u0) * (v1 - v0);
    if (area < best.area - 1e-9) {
      const uc = (u0 + u1) / 2;
      const vc = (v0 + v1) / 2;
      best = { area, x: uc * c - vc * s, z: uc * s + vc * c, w: u1 - u0, d: v1 - v0, theta };
    }
  }
  return best;
}

function heightOf(props: GeoFeature["properties"]): number | undefined {
  const h = Number(props?.height);
  return Number.isFinite(h) && h > 0 ? h : undefined;
}

export function sampleArea({
  center,
  buildings,
  landuse,
  radius = RADIUS_M,
}: {
  center: [number, number];
  buildings: GeoFeature[];
  landuse: GeoFeature[];
  radius?: number;
}): { features: AreaFeatures; real: RealBuilding[] } {
  const project = localProjector(center);
  const real: RealBuilding[] = [];
  let footprint = 0;
  let withHeight = 0;
  let tall = 0;

  // MapLibre trả một nhà thành nhiều mảnh khi nó vắt qua mép ô (có vùng đệm chồng nhau), hoặc trả thêm bản ở ô mức
  // thu phóng khác. Gom theo mã đối tượng; không có mã thì gom theo vị trí và diện tích của mảnh.
  const groups = new Map<string, { outers: Ring[]; area: number; h: number | undefined }>();
  for (const f of buildings) {
    const h = heightOf(f.properties);
    for (const poly of polygonsOf(f)) {
      const rings = poly.map((r) => r.map(project));
      if (rings.length === 0 || rings[0].length < 4) continue;
      const area = ringArea(rings[0]) - rings.slice(1).reduce((s, r) => s + ringArea(r), 0);
      if (area <= 0) continue;
      let key: string;
      if (f.id !== undefined) key = `id:${f.id}`;
      else {
        const b = orientedBox([rings[0]]);
        key = `geo:${b.x.toFixed(1)}|${b.z.toFixed(1)}|${area.toFixed(0)}`;
      }
      const g = groups.get(key);
      if (!g) groups.set(key, { outers: [rings[0]], area, h });
      else if (f.id !== undefined) {
        g.outers.push(rings[0]);
        g.area += area;
      }
    }
  }
  for (const g of groups.values()) {
    const box = orientedBox(g.outers);
    if (Math.hypot(box.x, box.z) > radius) continue;
    // Các mảnh chồng nhau ở vùng đệm: diện tích không vượt quá hộp bao của cả nhà.
    footprint += Math.min(g.area, box.w * box.d);
    if (g.h !== undefined) {
      withHeight++;
      if (g.h >= TALL_M) tall++;
    }
    real.push({ x: box.x, z: box.z, w: box.w, d: box.d, h: g.h, rotY: -box.theta });
  }

  // Chỉ giữ vùng đất có hộp bao chạm vào vùng lấy mẫu; mỗi điểm thử hộp bao trước rồi mới thử từng cạnh.
  const zones = landuse.flatMap((f) => {
    const kind = String(f.properties?.kind ?? "");
    const type = FARM_KINDS.has(kind) ? "farm" : FOREST_KINDS.has(kind) ? "forest" : null;
    if (!type) return [];
    return polygonsOf(f).flatMap((poly) => {
      const rings = poly.map((r) => r.map(project));
      if (rings.length === 0) return [];
      let [x0, x1, z0, z1] = [Infinity, -Infinity, Infinity, -Infinity];
      for (const [x, z] of rings[0]) [x0, x1, z0, z1] = [Math.min(x0, x), Math.max(x1, x), Math.min(z0, z), Math.max(z1, z)];
      if (x1 < -radius || x0 > radius || z1 < -radius || z0 > radius) return [];
      return [{ type, rings, x0, x1, z0, z1 }];
    });
  });
  let samples = 0;
  let farm = 0;
  let forest = 0;
  for (let x = -radius + LANDUSE_STEP_M / 2; x < radius; x += LANDUSE_STEP_M)
    for (let z = -radius + LANDUSE_STEP_M / 2; z < radius; z += LANDUSE_STEP_M) {
      if (Math.hypot(x, z) > radius) continue;
      samples++;
      const hit = zones.find(
        (zone) =>
          x >= zone.x0 &&
          x <= zone.x1 &&
          z >= zone.z0 &&
          z <= zone.z1 &&
          inRing(x, z, zone.rings[0]) &&
          !zone.rings.slice(1).some((hole) => inRing(x, z, hole)),
      );
      if (hit?.type === "farm") farm++;
      else if (hit?.type === "forest") forest++;
    }

  const count = real.length;
  return {
    features: {
      coverage: footprint / (Math.PI * radius * radius),
      count,
      tallShare: withHeight === 0 ? 0 : tall / withHeight,
      heightKnown: count === 0 ? 0 : withHeight / count,
      farmShare: samples === 0 ? 0 : farm / samples,
      forestShare: samples === 0 ? 0 : forest / samples,
      // Móc cho DEM (Copernicus GLO-30 hoặc FABDEM) khi nhóm duyệt tải về; chưa có thì không đoán.
      slopeDeg: 0,
      reliefM: 0,
    },
    real,
  };
}
