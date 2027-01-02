import { inBounds, type Bounds } from "./pins";
import type { DeskRoute } from "./plan-lines";

export type DeskScene = "ward" | "nation";

/** Khung dữ liệu của cảnh Đông Hòa (`baseBounds` trong meta.json), cần biết trước khi tải cảnh để chọn cảnh. */
export const WARD_BOX: Bounds = [109.2, 12.85, 109.42, 13.12];

/**
 * Cảnh cần mở cho thứ đang chọn. Việc nằm ngoài Đông Hòa thì sang cảnh cả nước; việc nằm trong thì giữ cảnh đang mở, vì
 * cảnh cả nước cũng vẽ được Đông Hòa và đổi cảnh mất vài giây mỗi lần.
 */
export function pickScene(current: DeskScene, at: [number, number] | null, routes: readonly DeskRoute[] = []): DeskScene {
  if (at) return inBounds(at, WARD_BOX) ? current : "nation";
  return routes.some((r) => !inBounds(r.from, WARD_BOX) || !inBounds(r.to, WARD_BOX)) ? "nation" : current;
}

/** Mức phóng để vòng ước lượng bán kính `radius` mét chiếm khoảng 230 điểm ảnh quanh tâm. */
export const areaZoom = (radius: number, lat: number, min: number) => Math.min(16.5, Math.max(min, Math.log2((156543 * Math.cos((lat * Math.PI) / 180) * 115) / radius)));
