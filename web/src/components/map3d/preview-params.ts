/** Tham số trang xem thử `/sa-ban-3d`: `?tam=kinh_độ,vĩ_độ` đặt bản đồ ngay tại điểm cần xem (ví dụ giữa một vùng ngập). */

export type LngLat = [number, number];

export function parseCenterParam(search: string): LngLat | null {
  const raw = new URLSearchParams(search).get("tam");
  if (raw === null) return null;
  const parts = raw.split(",");
  if (parts.length !== 2 || parts.some((p) => p.trim() === "")) return null;
  const [lng, lat] = parts.map(Number);
  if (!Number.isFinite(lng) || !Number.isFinite(lat) || Math.abs(lng) > 180 || Math.abs(lat) > 85) return null;
  return [lng, lat];
}
