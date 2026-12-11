/**
 * Nối sa bàn với lớp vùng ngập tham chiếu (F40): điểm nhấn nằm trong đa giác ngập nào thì mực nước gợi ý là mực nước
 * quy đổi từ lớp độ sâu của đa giác đó. Thuần hình học và chữ, không đụng WebGL hay mạng.
 *
 * Dữ liệu hiện là TỔNG HỢP (`minh_hoa_tong_hop`), nên chữ luôn nói rõ điều đó; khi nhóm thay bằng dữ liệu Copernicus EMSR848
 * thật, nhãn "tổng hợp" tự biến mất theo trường `source`, còn mã lớp độ sâu mới thì thêm vào bảng dưới đây.
 */
import { waterLabelVi } from "./hazard";

/** Mực nước (m) gợi ý cho từng lớp độ sâu của dữ liệu tham chiếu: lấy giữa khoảng, riêng lớp mở "trên 2 m" lấy 2,5 m. */
export const DEPTH_CLASS_WATER_M: Readonly<Record<string, number>> = {
  duoi_0_5m: 0.3,
  "0_5_1m": 0.8,
  "1_2m": 1.5,
  tren_2m: 2.5,
};

const DEPTH_CLASS_LABEL_VI: Readonly<Record<string, string>> = {
  duoi_0_5m: "dưới 0,5 m",
  "0_5_1m": "0,5 đến 1 m",
  "1_2m": "1 đến 2 m",
  tren_2m: "trên 2 m",
};

type Ring = readonly (readonly number[])[];
export type ZoneFeature = {
  properties?: { zone_id?: string; source?: string; depth_class?: string } | null;
  geometry?: { type: string; coordinates: unknown } | null;
};
export type ZoneCollection = { features: readonly ZoneFeature[] };

export type FloodLink =
  | { status: "trong_vung"; zoneId: string; depthClass: string; waterM: number | null; source: string; synthetic: boolean }
  | { status: "ngoai_vung" };

/** Tia ngang từ điểm sang phải: số lần cắt cạnh lẻ thì điểm ở trong vòng. */
function inRing(x: number, y: number, ring: Ring): boolean {
  let inside = false;
  for (let i = 0, j = ring.length - 1; i < ring.length; j = i++) {
    const [xi, yi] = ring[i];
    const [xj, yj] = ring[j];
    if (yi > y !== yj > y && x < ((xj - xi) * (y - yi)) / (yj - yi) + xi) inside = !inside;
  }
  return inside;
}

/** Một đa giác = vòng ngoài rồi các lỗ; điểm trong lỗ không tính là ngập. */
function inPolygon(x: number, y: number, rings: readonly Ring[]): boolean {
  return rings.length > 0 && inRing(x, y, rings[0]) && !rings.slice(1).some((hole) => inRing(x, y, hole));
}

function contains(x: number, y: number, g: NonNullable<ZoneFeature["geometry"]>): boolean {
  const c = g.coordinates;
  if (!Array.isArray(c)) return false;
  if (g.type === "Polygon") return inPolygon(x, y, c as Ring[]);
  if (g.type === "MultiPolygon") return (c as Ring[][]).some((p) => Array.isArray(p) && inPolygon(x, y, p));
  return false;
}

const SYNTHETIC = /minh_hoa|tong_hop|synthetic/i;

/** null khi chưa nạp được dữ liệu vùng ngập: lúc đó sa bàn không đụng vào thanh trượt. */
export function linkFlood(center: readonly [number, number], zones: ZoneCollection | null | undefined): FloodLink | null {
  if (!zones || zones.features.length === 0) return null;
  const [x, y] = center;
  if (!Number.isFinite(x) || !Number.isFinite(y)) return { status: "ngoai_vung" };
  let best: Extract<FloodLink, { status: "trong_vung" }> | null = null;
  for (const f of zones.features) {
    if (!f.geometry || !contains(x, y, f.geometry)) continue;
    const depthClass = f.properties?.depth_class ?? "";
    const waterM = DEPTH_CLASS_WATER_M[depthClass] ?? null;
    const source = f.properties?.source ?? "";
    // Vùng chồng nhau: lấy vùng sâu hơn, vì cảnh báo thiếu an toàn tệ hơn cảnh báo thừa.
    if (best && (waterM ?? 0) <= (best.waterM ?? 0)) continue;
    best = { status: "trong_vung", zoneId: f.properties?.zone_id ?? "?", depthClass, waterM, source, synthetic: SYNTHETIC.test(source) };
  }
  return best ?? { status: "ngoai_vung" };
}

export function floodLinkTextVi(link: FloodLink | null, currentWaterM: number): string {
  if (link === null) return "";
  if (link.status === "ngoai_vung") {
    return "Điểm này nằm ngoài các vùng ngập đã nạp nên mực nước để 0 m; kéo tay nếu muốn thử.";
  }
  const cls = DEPTH_CLASS_LABEL_VI[link.depthClass] ?? link.depthClass;
  const origin = link.synthetic ? `Vùng ngập tổng hợp ${link.zoneId}` : `Vùng ngập ${link.zoneId} (nguồn ${link.source})`;
  if (link.waterM === null) {
    return `${origin}, lớp ${cls}: chưa biết độ sâu quy đổi nên mực nước giữ nguyên.`;
  }
  const hint = `${origin}, lớp ${cls}, gợi ý mực nước ${waterLabelVi(link.waterM)}.${link.synthetic ? " Dữ liệu minh họa, không phải số đo thật." : ""}`;
  return Math.abs(currentWaterM - link.waterM) < 1e-9 ? hint : `${hint} Bạn đã chỉnh tay thành ${waterLabelVi(currentWaterM)}.`;
}
