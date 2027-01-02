/**
 * Độ cao nền cho sa bàn từ Copernicus DEM GLO-30 (30 m). Thuần số học, không đụng WebGL hay mạng.
 *
 * Dữ liệu là mô hình BỀ MẶT (gồm cả tán cây và mái nhà) đã làm trơn trung vị 3x3, nên chỉ đáng tin ở mức "xu hướng dốc" trên vài
 * trăm mét: 30 m một điểm cho khoảng 13 điểm trên đường kính 400 m của sa bàn. Sa bàn dùng độ cao TƯƠNG ĐỐI so với điểm nhấn
 * (tâm = 0), vì cảnh dựng quanh mực biển của bản đồ; dùng độ cao tuyệt đối sẽ kéo cả cảnh lên không trung.
 */
import type { Elevation } from "./elevation";

export type DemWindow = { id: string; west: number; north: number; cols: number; rows: number; offset: number };
export type DemMeta = { version: 1; unit: "decimetre"; cell_deg: number; notice: string; disclaimer: string; windows: DemWindow[] };
export type Dem = { meta: DemMeta; data: Int16Array };

/** Bán kính (m) quanh điểm nhấn phải nằm trọn trong một cửa sổ mới dùng DEM: mặt nền sa bàn bán kính 224 m, cộng đệm cho đa giác 8 cạnh. */
export const COVER_RADIUS_M = 250;
const M_PER_DEG_LAT = 110_574;
const M_PER_DEG_LNG_EQUATOR = 111_320;

export function parseDem(meta: unknown, buffer: ArrayBuffer): Dem {
  const m = meta as Partial<DemMeta> | null;
  if (!m || m.version !== 1) throw new Error("dem: phiên bản không được hỗ trợ");
  if (m.unit !== "decimetre") throw new Error("dem: đơn vị phải là decimét");
  if (typeof m.cell_deg !== "number" || !(m.cell_deg > 0) || !Array.isArray(m.windows)) throw new Error("dem: thiếu mô tả ô hoặc cửa sổ");
  const view = new DataView(buffer);
  const total = Math.floor(buffer.byteLength / 2);
  for (const w of m.windows) {
    if (!Number.isInteger(w.cols) || !Number.isInteger(w.rows) || w.cols < 2 || w.rows < 2) throw new Error(`dem: cửa sổ ${w.id} sai kích thước`);
    if (!Number.isInteger(w.offset) || w.offset < 0 || w.offset + w.cols * w.rows > total) throw new Error(`dem: cửa sổ ${w.id} vượt quá dữ liệu`);
  }
  // Đọc từng số 16 bit little-endian bằng DataView để không phụ thuộc thứ tự byte của máy.
  const data = new Int16Array(total);
  for (let i = 0; i < total; i++) data[i] = view.getInt16(i * 2, true);
  return { meta: m as DemMeta, data };
}

/** Nội suy song tuyến trong một cửa sổ; tọa độ tính theo tâm ô, và kẹp vào mép (dùng khi đã biết điểm gần cửa sổ). */
function sampleWindow(dem: Dem, w: DemWindow, lng: number, lat: number, clamp: boolean): number | null {
  const c = dem.meta.cell_deg;
  let u = (lng - w.west) / c - 0.5;
  let v = (w.north - lat) / c - 0.5;
  if (!Number.isFinite(u) || !Number.isFinite(v)) return null;
  if (clamp) {
    u = Math.min(Math.max(u, 0), w.cols - 1);
    v = Math.min(Math.max(v, 0), w.rows - 1);
  } else if (u < 0 || v < 0 || u > w.cols - 1 || v > w.rows - 1) return null;
  const i0 = Math.min(Math.floor(u), w.cols - 2);
  const j0 = Math.min(Math.floor(v), w.rows - 2);
  const fu = u - i0;
  const fv = v - j0;
  const at = (i: number, j: number) => dem.data[w.offset + j * w.cols + i];
  const top = at(i0, j0) * (1 - fu) + at(i0 + 1, j0) * fu;
  const bottom = at(i0, j0 + 1) * (1 - fu) + at(i0 + 1, j0 + 1) * fu;
  return (top * (1 - fv) + bottom * fv) / 10;
}

/** Độ cao bề mặt (m so với mực biển) tại một điểm; null khi điểm nằm ngoài mọi cửa sổ. */
export function dsmAt(dem: Dem, lng: number, lat: number): number | null {
  for (const w of dem.meta.windows) {
    const h = sampleWindow(dem, w, lng, lat, false);
    if (h !== null) return h;
  }
  return null;
}

/**
 * Hàm độ cao (m) theo vị trí mét cục bộ quanh `center` (x về đông, z về nam), tương đối so với điểm nhấn.
 * Trả null khi vùng bán kính COVER_RADIUS_M quanh điểm chưa nằm trọn trong một cửa sổ: lúc đó sa bàn dùng nền phẳng.
 */
export function localGround(dem: Dem, center: readonly [number, number]): Elevation | null {
  const [lng0, lat0] = center;
  const mLng = M_PER_DEG_LNG_EQUATOR * Math.cos((lat0 * Math.PI) / 180);
  const toLngLat = (x: number, z: number): [number, number] => [lng0 + x / mLng, lat0 - z / M_PER_DEG_LAT];
  const probes: [number, number][] = [[0, 0]];
  for (let k = 0; k < 8; k++) {
    const a = (k * Math.PI) / 4;
    probes.push([COVER_RADIUS_M * Math.cos(a), COVER_RADIUS_M * Math.sin(a)]);
  }
  for (const w of dem.meta.windows) {
    if (!probes.every(([x, z]) => sampleWindow(dem, w, ...toLngLat(x, z), false) !== null)) continue;
    const base = sampleWindow(dem, w, lng0, lat0, true) as number;
    return (x, z) => (sampleWindow(dem, w, ...toLngLat(x, z), true) as number) - base;
  }
  return null;
}

/** Chênh cao lớn nhất (m) trong đĩa bán kính `radiusM` quanh gốc, lấy mẫu lưới 9x9. */
export function reliefOf(ground: Elevation, radiusM: number): number {
  let lo = Number.POSITIVE_INFINITY;
  let hi = Number.NEGATIVE_INFINITY;
  const f = typeof ground === "number" ? () => ground : ground;
  for (let i = -4; i <= 4; i++) {
    for (let j = -4; j <= 4; j++) {
      const x = (i / 4) * radiusM;
      const z = (j / 4) * radiusM;
      if (Math.hypot(x, z) > radiusM) continue;
      const h = f(x, z);
      lo = Math.min(lo, h);
      hi = Math.max(hi, h);
    }
  }
  return hi - lo;
}

const vn1 = (n: number) => n.toFixed(1).replace(".", ",");

/** Một dòng cho bảng: nền lấy từ đâu và dốc cỡ nào (`null` = chưa có dữ liệu độ cao ở điểm này). */
export function terrainTextVi(reliefM: number | null): string {
  if (reliefM === null) return "Địa hình: nền phẳng, chưa có dữ liệu độ cao ở điểm này.";
  const base = `Địa hình: dữ liệu độ cao Copernicus GLO-30 (30 m), chênh cao ${vn1(reliefM)} m trong 200 m quanh điểm.`;
  return reliefM < 2 ? `${base} Gần như phẳng.` : base;
}
