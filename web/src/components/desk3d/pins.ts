import { MARKER_RANK, markerKey, type MarkerKey } from "@/components/map/geo";
import { exactPlace } from "@/components/province3d/places";
import type { IncidentView } from "@/lib/api/types";

/** Ghim của một sự vụ trên bản đồ 3D của Bàn trực. `exact`: biết đúng chỗ; không thì điểm chỉ là tâm thôn hoặc tâm xã. */
export type Pin = { id: string; at: [number, number]; key: MarkerKey; label: string; exact: boolean };
/** Một dấu trên màn: một ghim, hoặc nhiều ghim đứng quá gần nhau ở mức phóng hiện tại. */
export type PinGroup = { ids: string[]; at: [number, number]; key: MarkerKey; label: string; exact: boolean };

export type Bounds = [west: number, south: number, east: number, north: number];

export const inBounds = ([x, y]: [number, number], [w, s, e, n]: Bounds) => x > w && x < e && y > s && y < n;

/** Sự vụ đang chờ người trực tự đánh giá thì ghim không được lộ mức máy đề xuất (F13 T030). */
export const pinKey = (i: IncidentView): MarkerKey => (i.blind_pending === true ? "none" : markerKey(i));

export function pinsOf(incidents: readonly IncidentView[], bounds: Bounds): Pin[] {
  return incidents.flatMap((i) => {
    const { lon, lat } = i.location;
    if (lon == null || lat == null || !inBounds([lon, lat], bounds)) return [];
    return [{ id: i.incident_id, at: [lon, lat] as [number, number], key: pinKey(i), label: i.location.commune ?? "Chưa rõ xã", exact: exactPlace(i) }];
  });
}

/**
 * Gộp các ghim cách nhau dưới `gap` điểm ảnh. Ghim đang chọn luôn đứng riêng để người trực không mất dấu nó. Nhóm mang
 * hình của mức cao nhất bên trong và đứng đúng chỗ của ghim đó, không đứng ở điểm trung bình nơi không có ai.
 */
export function groupPins(pins: readonly Pin[], project: (at: [number, number]) => { x: number; y: number }, selectedId: string | null, gap = 44): PinGroup[] {
  const sorted = [...pins].sort((a, b) => MARKER_RANK[b.key] - MARKER_RANK[a.key]);
  const out: (PinGroup & { x: number; y: number })[] = [];
  for (const p of sorted) {
    const { x, y } = project(p.at);
    const near = p.id === selectedId ? undefined : out.find((g) => g.ids[0] !== selectedId && Math.hypot(g.x - x, g.y - y) < gap);
    if (near) near.ids.push(p.id);
    else out.push({ ids: [p.id], at: p.at, key: p.key, label: p.label, exact: p.exact, x, y });
  }
  return out.map(({ ids, at, key, label, exact }) => ({ ids, at, key, label, exact }));
}
