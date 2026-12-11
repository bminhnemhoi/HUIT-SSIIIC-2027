import type { AreaKind } from "./classify";

export const RADIUS_M = 200;
/** Trần số đối tượng mỗi cảnh, để giữ ngân sách khoảng 150 nghìn tam giác khi mỗi hình gộp vài chục tam giác. */
export const MAX_OBJECTS = 3000;

export type ObjectType = "nha_thap" | "cao_oc" | "cay" | "thua_ruong";
export type SceneObject = {
  type: ObjectType;
  /** Mét, gốc tại điểm nhấn; x sang đông, z sang nam. */
  x: number;
  z: number;
  w: number;
  d: number;
  h: number;
  rotY: number;
  /** `true` khi vị trí hoặc kích thước không lấy từ dữ liệu thật. */
  simulated: boolean;
};
export type RealBuilding = { x: number; z: number; w: number; d: number; h?: number };
export type Scene = {
  kind: AreaKind;
  objects: SceneObject[];
  /** Tỷ lệ mọi đối tượng (nhà, cây, ruộng) không lấy từ dữ liệu thật. */
  simulatedShare: number;
  /** Chỉ tính nhà; `null` khi cảnh không có nhà (rừng núi, phần lớn nông thôn), để giao diện không ghi "100% mô phỏng" sai ý. */
  buildingSimulatedShare: number | null;
};

/** Hạt giống từ tọa độ làm tròn tới khoảng 11 m, để nhấn lại cùng chỗ ra cùng cảnh. */
export function hashSeed(lat: number, lon: number): number {
  let h = 2166136261;
  for (const v of [Math.round(lat * 1e4), Math.round(lon * 1e4)]) {
    h = Math.imul(h ^ (v & 0xffff), 16777619);
    h = Math.imul(h ^ ((v >> 16) & 0xffff), 16777619);
  }
  return h >>> 0;
}

function mulberry32(seed: number) {
  let a = seed >>> 0;
  return () => {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = a;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

type Recipe = {
  type: ObjectType;
  /** Cạnh ô lưới (m): lớn hơn kích thước tối đa nên đối tượng không đè nhau. */
  cell: number;
  /** Xác suất một ô có đối tượng, theo từng vùng bán kính tính từ 0 (lõi) tới 1 (rìa). */
  fill: (r: number) => number;
  size: (rand: () => number, r: number) => { w: number; d: number; h: number };
};

const uni = (rand: () => number, lo: number, hi: number) => lo + (hi - lo) * rand();

const RECIPES: Record<AreaKind, Recipe[]> = {
  dothi_dong: [
    { type: "cao_oc", cell: 40, fill: (r) => 0.85 * (1 - r) ** 1.2, size: (g, r) => ({ w: uni(g, 20, 30), d: uni(g, 20, 30), h: uni(g, 50, 160) * (1.15 - 0.6 * r) }) },
    { type: "nha_thap", cell: 14, fill: (r) => 0.35 + 0.4 * r, size: (g) => ({ w: uni(g, 7, 11), d: uni(g, 7, 11), h: uni(g, 6, 15) }) },
  ],
  dancu_thua: [
    { type: "nha_thap", cell: 30, fill: () => 0.28, size: (g) => ({ w: uni(g, 8, 13), d: uni(g, 8, 13), h: uni(g, 3.5, 7) }) },
    { type: "cay", cell: 12, fill: () => 0.4, size: (g) => ({ w: uni(g, 4, 7), d: uni(g, 4, 7), h: uni(g, 5, 11) }) },
  ],
  nongthon: [
    { type: "thua_ruong", cell: 60, fill: () => 0.85, size: (g) => ({ w: uni(g, 40, 56), d: uni(g, 40, 56), h: 0.3 }) },
    { type: "nha_thap", cell: 70, fill: () => 0.12, size: (g) => ({ w: uni(g, 8, 12), d: uni(g, 8, 12), h: uni(g, 3.5, 6) }) },
    { type: "cay", cell: 20, fill: () => 0.08, size: (g) => ({ w: uni(g, 4, 7), d: uni(g, 4, 7), h: uni(g, 6, 12) }) },
  ],
  rungnui: [
    { type: "cay", cell: 9, fill: (r) => 0.85 - 0.25 * r, size: (g) => ({ w: uni(g, 4, 7), d: uni(g, 4, 7), h: uni(g, 14, 28) }) },
  ],
};

const BUILDINGS: ObjectType[] = ["nha_thap", "cao_oc"];

function simulatedHeight(kind: AreaKind, rand: () => number): number {
  return kind === "dothi_dong" ? uni(rand, 6, 30) : uni(rand, 3.5, 7);
}

export function generateScene({ kind, seed, real = [] }: { kind: AreaKind | null; seed: number; real?: RealBuilding[] }): Scene {
  if (kind === null) throw new Error("Chưa biết kiểu khu vực: không dựng cảnh");
  const rand = mulberry32(seed);
  // Chiều cao nhà thật bị thiếu dùng dòng ngẫu nhiên riêng, để số nhà thật nạp dần không xáo trộn phần cây và ruộng sinh thêm.
  const heightRand = mulberry32(seed ^ 0x9e3779b9);
  const objects: SceneObject[] = [];
  const fromReal: SceneObject[] = real
    .filter((b) => Math.hypot(b.x, b.z) <= RADIUS_M)
    .slice(0, MAX_OBJECTS)
    .map((b) => ({
      type: "nha_thap" as const,
      x: b.x,
      z: b.z,
      w: b.w,
      d: b.d,
      h: b.h ?? simulatedHeight(kind, heightRand),
      rotY: 0,
      simulated: b.h === undefined,
    }));
  objects.push(...fromReal);
  const taken = fromReal.map((b) => ({ x: b.x, z: b.z, r: Math.max(b.w, b.d) / 2 }));

  for (const recipe of RECIPES[kind]) {
    const n = Math.ceil((2 * RADIUS_M) / recipe.cell);
    for (let i = 0; i < n && objects.length < MAX_OBJECTS; i++) {
      for (let j = 0; j < n && objects.length < MAX_OBJECTS; j++) {
        const cx = -RADIUS_M + (i + 0.5) * recipe.cell;
        const cz = -RADIUS_M + (j + 0.5) * recipe.cell;
        const ring = Math.hypot(cx, cz) / RADIUS_M;
        if (ring > 1) continue;
        // Luôn rút đủ số số ngẫu nhiên cho mỗi ô để thứ tự ngẫu nhiên không phụ thuộc vào nhà thật có sẵn.
        const roll = rand();
        const size = recipe.size(rand, ring);
        const jitter = (recipe.cell - Math.max(size.w, size.d)) / 2;
        const x = cx + (rand() - 0.5) * 2 * Math.max(0, jitter);
        const z = cz + (rand() - 0.5) * 2 * Math.max(0, jitter);
        const rotY = rand() * Math.PI;
        if (roll >= recipe.fill(ring) || Math.hypot(x, z) > RADIUS_M) continue;
        const isBuilding = BUILDINGS.includes(recipe.type);
        // Nhà không đè nhà, cây không mọc trong nhà; thửa ruộng được phủ dưới nhà nên không kiểm.
        if (recipe.type !== "thua_ruong" && taken.some((t) => Math.hypot(t.x - x, t.z - z) < t.r + Math.max(size.w, size.d) / 2)) continue;
        if (isBuilding) taken.push({ x, z, r: Math.max(size.w, size.d) / 2 });
        objects.push({ type: recipe.type, x, z, ...size, rotY, simulated: true });
      }
    }
  }

  const share = (list: SceneObject[]) => list.filter((o) => o.simulated).length / list.length;
  const buildings = objects.filter((o) => BUILDINGS.includes(o.type));
  return {
    kind,
    objects,
    simulatedShare: objects.length === 0 ? 1 : share(objects),
    buildingSimulatedShare: buildings.length === 0 ? null : share(buildings),
  };
}
