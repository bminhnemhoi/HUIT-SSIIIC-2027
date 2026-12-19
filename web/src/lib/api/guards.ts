/**
 * Đọc an toàn các trường mới, tùy chọn của phản hồi API. Kiểu trong `types.ts` viết tay, không được máy chủ kiểm,
 * nên giá trị thiếu (backend cũ) hoặc sai kiểu phải ra `null` ("chưa biết") thay vì làm vẽ sai hay vỡ giao diện.
 */
import type { IncidentLocation } from "./types";

/** `location.uncertainty_m` (hợp đồng C2): số mét hữu hạn, không âm; còn lại là `null`. */
export function uncertaintyMetres(loc: IncidentLocation): number | null {
  const v: unknown = loc.uncertainty_m;
  return typeof v === "number" && Number.isFinite(v) && v >= 0 ? v : null;
}

/** `location.in_area` (hợp đồng C2): đúng `true`/`false`; thiếu hoặc sai kiểu là `null`. */
export function inAreaFlag(loc: IncidentLocation): boolean | null {
  const v: unknown = loc.in_area;
  return typeof v === "boolean" ? v : null;
}
