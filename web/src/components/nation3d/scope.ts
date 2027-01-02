/**
 * Cắt số liệu thiên tai theo ranh giới thật. Máy chủ trả theo khung chữ nhật, khung cả nước gồm cả Lào, Campuchia, Thái Lan:
 * không cắt thì con số ghi dưới tên "Cả nước" hay tên một tỉnh là sai. Hàm thuần, trừ phần vẽ ở cuối.
 */
import { layerOf, within, type Hazards } from "../province3d/hazard-data";
import type { BBox4 } from "./communes";

type Pos = number[];
type Ring = Pos[];
type Poly = Ring[];
export type Shape = { code: string; name: string; polys: { rings: Poly; box: BBox4 }[] };

const boxOf = (r: Ring): BBox4 => {
  const b: BBox4 = [Infinity, Infinity, -Infinity, -Infinity];
  for (const [x, y] of r) {
    if (x < b[0]) b[0] = x;
    if (y < b[1]) b[1] = y;
    if (x > b[2]) b[2] = x;
    if (y > b[3]) b[3] = y;
  }
  return b;
};
const inBox = (p: Pos, b: BBox4) => p[0] >= b[0] && p[0] <= b[2] && p[1] >= b[1] && p[1] <= b[3];

export function shapesOf(fc: GeoJSON.FeatureCollection): Shape[] {
  return fc.features.flatMap(({ geometry: g, properties: p }) => {
    const list = g.type === "MultiPolygon" ? g.coordinates : g.type === "Polygon" ? [g.coordinates] : [];
    return list.length ? [{ code: String(p?.code), name: String(p?.name), polys: list.map((rings) => ({ rings, box: boxOf(rings[0]) })) }] : [];
  });
}

export const shapeAt = (p: Pos, shapes: Shape[]) =>
  shapes.find((s) => s.polys.some(({ rings, box }) => inBox(p, box) && within(p, rings[0]) && !rings.slice(1).some((h) => within(p, h))));

const midOf = (r: Ring): Pos => {
  const n = r.length - 1;
  let [x, y] = [0, 0];
  for (let i = 0; i < n; i++) {
    x += r[i][0];
    y += r[i][1];
  }
  return [x / n, y / n];
};
const ringArea = (r: Ring) => {
  let a = 0;
  for (let i = 0; i < r.length - 1; i++) a += r[i][0] * r[i + 1][1] - r[i + 1][0] * r[i][1];
  return Math.abs(a) / 2;
};
/** Diện tích gần đúng (sai dưới 1%), cùng công thức với máy chủ. */
const hectares = (p: Poly) => (ringArea(p[0]) - p.slice(1).reduce((s, h) => s + ringArea(h), 0)) * Math.cos((midOf(p[0])[1] * Math.PI) / 180) * 111.32 * 110.6 * 100;

type FloodFeature = NonNullable<NonNullable<ReturnType<typeof layerOf<"flood">>>["data"]>["features"][number];
/** Giữ những mảng ngập thỏa điều kiện và tính lại diện tích. Mỗi mảng nhỏ hơn nhiều so với một tỉnh nên xét bằng tâm. */
const keepFlood = (fs: FloodFeature[], ok: (mid: Pos) => boolean): FloodFeature[] =>
  fs.flatMap((f) => {
    const kept = (f.geometry.coordinates as Poly[]).filter((p) => ok(midOf(p[0])));
    return kept.length ? [{ ...f, geometry: { ...f.geometry, coordinates: kept as typeof f.geometry.coordinates }, properties: { ...f.properties, area_ha: kept.reduce((s, p) => s + hectares(p), 0) } }] : [];
  });

/** Chỉ giữ ngập, mưa, sông nằm trong ranh giới. Bão giữ nguyên vì bão ngoài khơi vẫn là tin cần biết. */
export function clipTo(h: Hazards, shapes: Shape[]): Hazards {
  const ok = (p: Pos) => shapeAt(p, shapes) != null;
  return {
    ...h,
    layers: h.layers.map((l) => {
      if (!l.data) return l;
      if (l.kind === "flood") return { ...l, data: { ...l.data, features: keepFlood(l.data.features, ok) } };
      if (l.kind === "rain") return { ...l, data: { ...l.data, features: l.data.features.filter((f) => ok(f.geometry.coordinates)) } };
      if (l.kind === "river") return { ...l, data: { ...l.data, features: l.data.features.filter((f) => ok(f.geometry.coordinates)) } };
      return l;
    }),
  };
}

/** Máy chủ chưa có bản 20 m thì trả tạm bản cả nước 160 m; vùng quan sát của hai bản khác cỡ ô nên phân biệt được cả khi không có ngập. */
export const isFine = (h: Hazards | undefined): h is Hazards => {
  const l = h && layerOf(h, "flood");
  return !!l?.data && !!l.coverage?.features.length && l.coverage.features.every((f) => f.properties.resolution_m < 1000);
};

/** Bản để vẽ khi đang xem một nơi: trong khung gần dùng bản chi tiết, ngoài khung giữ bản cả nước để không trông như khô. */
export function blend(nation: Hazards, near: Hazards, box: BBox4): Hazards {
  const [far, close] = [layerOf(nation, "flood"), layerOf(near, "flood")];
  return {
    ...nation,
    layers: nation.layers.map((l) => {
      if (l.kind === "rain") return layerOf(near, "rain") ?? l;
      if (l.kind !== "flood" || !far?.data || !close?.data) return l;
      return { ...far, data: { ...far.data, features: [...keepFlood(far.data.features, (p) => !inBox(p, box)), ...close.data.features] } };
    }),
  };
}

/** Vùng ngập của trận lũ đang xử lý, đúng lớp mà Bàn trực 2D và phép tính điều động dùng. `coverage`: phần ảnh có chụp. */
export type EventFlood = { features: readonly { geometry: unknown }[]; coverage?: unknown };
/**
 * Trong phần ảnh của trận lũ thì dùng vùng của trận lũ, ngoài đó giữ ảnh vệ tinh mới nhất. Thiếu hẳn ảnh vệ tinh vẫn phải
 * thấy trận lũ, nên `h` được phép trống.
 */
export function withEvent(h: Hazards | undefined, event: EventFlood | undefined): Hazards | undefined {
  if (!event?.features.length) return h;
  const seen = (event.coverage as { coordinates?: Poly } | undefined)?.coordinates?.[0];
  const ours = event.features.flatMap(({ geometry }) => {
    const g = geometry as GeoJSON.Geometry;
    const coordinates = g.type === "Polygon" ? [g.coordinates] : g.type === "MultiPolygon" ? g.coordinates : [];
    return coordinates.length ? [{ type: "Feature", properties: {}, geometry: { type: "MultiPolygon", coordinates } } as unknown as FloodFeature] : [];
  });
  const old = h && layerOf(h, "flood");
  const rest = old?.data ? keepFlood(old.data.features, (p) => !seen || !within(p, seen)) : [];
  const flood = { ...old, kind: "flood", data: { type: "FeatureCollection", features: [...rest, ...ours] } } as unknown as Hazards["layers"][number];
  return { ...h, layers: [...(h?.layers.filter((l) => l.kind !== "flood") ?? []), flood] } as Hazards;
}

/**
 * Bản thô xếp theo ô 160 m, lại gần thành mép vuông mà nước thật không có. Vạt góc ô, chia nhỏ cạnh rồi đẩy nhẹ theo một trường trơn.
 * Mép mới lệch mép cũ dưới nửa ô, tức nằm trong sai số của ảnh. Chỉ để vẽ; diện tích vẫn là số của nguồn.
 */
const CUT_M = 110;
const STEP_M = 28;
const SWAY_M = 34;
export function softRing(ring: Ring): Ring {
  const n = ring.length - 1;
  if (n < 4) return ring;
  const ky = 110_600;
  const kx = 111_320 * Math.cos((ring[0][1] * Math.PI) / 180);
  const out: Ring = [];
  const line = (ax: number, ay: number, bx: number, by: number) => {
    const k = Math.max(1, Math.round(Math.hypot((bx - ax) * kx, (by - ay) * ky) / STEP_M));
    for (let q = 0; q < k; q++) {
      const [x, y] = [(ax + ((bx - ax) * q) / k) * kx, (ay + ((by - ay) * q) / k) * ky];
      // Trường đẩy chỉ phụ thuộc vị trí, nên hai mảng kề nhau vẫn khít.
      const dx = Math.sin(y / 71 + Math.sin(x / 143) * 1.4) * 0.72 + Math.sin(y / 23 + x / 61) * 0.28;
      const dy = Math.sin(x / 67 + Math.sin(y / 131) * 1.4) * 0.72 + Math.sin(x / 21 - y / 57) * 0.28;
      out.push([(x + dx * SWAY_M) / kx, (y + dy * SWAY_M) / ky]);
    }
  };
  const cuts = ring.slice(0, n).map((a, i) => {
    const b = ring[i + 1];
    const k = Math.min(CUT_M / (Math.hypot((b[0] - a[0]) * kx, (b[1] - a[1]) * ky) || 1), 0.34);
    return [a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k, b[0] - (b[0] - a[0]) * k, b[1] - (b[1] - a[1]) * k];
  });
  cuts.forEach(([ax, ay, bx, by], i) => {
    const [cx, cy] = cuts[(i + 1) % n];
    line(ax, ay, bx, by);
    line(bx, by, cx, cy);
  });
  return [...out, out[0]];
}
/** Chỉ làm trong khung đang nhìn gần: ở xa không thấy khác, mà cả nước có hàng vạn mảng. */
export function softened(h: Hazards, box: BBox4): Hazards {
  return {
    ...h,
    layers: h.layers.map((l) => {
      if (l.kind !== "flood" || !l.data) return l;
      const soft = (p: Poly) => (inBox(p[0][0], box) ? p.map(softRing) : p);
      const features = l.data.features.map((f) => (f.properties.resolution_m < 100 ? f : { ...f, geometry: { ...f.geometry, coordinates: (f.geometry.coordinates as Poly[]).map(soft) as typeof f.geometry.coordinates } }));
      return { ...l, data: { ...l.data, features } };
    }),
  };
}

const mercY = (lat: number) => Math.log(Math.tan(Math.PI / 4 + (lat * Math.PI) / 360));

/** Vẽ phần đất vệ tinh CHƯA nhìn rõ lên một tấm ảnh, và tính phần đã nhìn rõ (0 đến 1). */
export function paintUnseen(h: Hazards, shapes: Shape[], box: BBox4, width: number, colour: string): { canvas: HTMLCanvasElement; seen: number } {
  const [w, s, e, n] = box;
  const [top, bottom] = [mercY(n), mercY(s)];
  const canvas = document.createElement("canvas");
  canvas.width = width;
  canvas.height = Math.round((width * (top - bottom)) / (((e - w) * Math.PI) / 180));
  const c = canvas.getContext("2d", { willReadFrequently: true })!;
  const fill = (polys: Poly[]) => {
    c.beginPath();
    for (const p of polys)
      for (const r of p) {
        r.forEach(([x, y], i) => c[i ? "lineTo" : "moveTo"](((x - w) / (e - w)) * canvas.width, ((top - mercY(y)) / (top - bottom)) * canvas.height));
        c.closePath();
      }
    c.fill("evenodd");
  };
  // Đếm theo diện tích thật: một hàng ảnh ở miền Bắc phủ ít đất hơn một hàng ở miền Nam.
  const ink = () => {
    const d = c.getImageData(0, 0, canvas.width, canvas.height).data;
    let sum = 0;
    for (let y = 0; y < canvas.height; y++) {
      const lat = Math.atan(Math.sinh(top - ((y + 0.5) / canvas.height) * (top - bottom)));
      let row = 0;
      for (let x = 0; x < canvas.width; x++) row += d[(y * canvas.width + x) * 4 + 3];
      sum += row * Math.cos(lat) ** 2;
    }
    return sum;
  };
  c.fillStyle = colour;
  for (const s of shapes) fill(s.polys.map((p) => p.rings));
  const land = ink();
  c.globalCompositeOperation = "destination-out";
  for (const f of layerOf(h, "flood")?.coverage?.features ?? []) for (const p of f.geometry.coordinates as Poly[]) fill([p]);
  return { canvas, seen: land ? 1 - ink() / land : 0 };
}
