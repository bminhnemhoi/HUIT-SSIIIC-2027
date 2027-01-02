import type { AreaKind } from "./classify";

/**
 * DEM Copernicus GLO-30 là mô hình bề mặt (DSM): độ cao gồm cả tán cây và mái nhà. Dựng cây hay nhà thẳng lên mặt DSM
 * thì cộng chồng chiều cao. Mỗi kiểu khu vực trừ một độ cao tán ước lượng để lấy "nền" đặt đối tượng.
 * Các số này là giả định ban đầu; hiệu chỉnh bằng 20 điểm đất trống đã biết khi có DEM thật (xem docs thiết kế mục 11).
 */
export const CANOPY_OFFSET_M: Record<AreaKind, number> = {
  rungnui: 18,
  dancu_thua: 3,
  nongthon: 1,
  dothi_dong: 5,
};

/** Độ cao nền (m) từ độ cao DSM; không biết kiểu thì không trừ; cả hai nhánh đều không xuống dưới mực biển. */
export function baseElevation(dsmM: number, kind: AreaKind | null): number {
  if (kind === null) return Math.max(0, dsmM);
  return Math.max(0, dsmM - CANOPY_OFFSET_M[kind]);
}
