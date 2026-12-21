import type { IncidentView } from "@/lib/api/types";

export const place = (i: IncidentView): [number, number] | null => (i.location.lon != null && i.location.lat != null ? [i.location.lon, i.location.lat] : null);

/** Chỉ vị trí chính xác mới được dựng cột sáng lên đúng một căn nhà; còn lại gom theo xã. */
export const exactPlace = (i: IncidentView) => i.location.precise === true;

export function metres(a: [number, number], b: [number, number]) {
  const k = Math.cos((a[1] * Math.PI) / 180);
  return Math.hypot((a[0] - b[0]) * 111320 * k, (a[1] - b[1]) * 110574);
}
