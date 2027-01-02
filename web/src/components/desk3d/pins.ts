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
 * Những nhóm đủ chỗ ghi tên xã bên dưới. Xét ghim đang chọn trước, rồi theo thứ tự khẩn; tên đè lên dấu hoặc tên khác thì bỏ,
 * vì một mớ chữ chồng nhau không đọc được. Kích thước ước theo cỡ chữ của `.desk-pin-note`.
 */
export function notesThatFit(groups: readonly { x: number; y: number; text: string | null; selected: boolean }[]): Set<number> {
  type Box = [number, number, number, number];
  const hit = (a: Box, b: Box) => a[0] < b[2] && a[2] > b[0] && a[1] < b[3] && a[3] > b[1];
  const heads = groups.map(({ x, y }): Box => [x - 28, y - 18, x + 28, y + 18]);
  const notes: Box[] = [];
  const out = new Set<number>();
  for (const i of groups.map((_, k) => k).sort((a, b) => Number(groups[b].selected) - Number(groups[a].selected))) {
    const { x, y, text, selected } = groups[i];
    if (!text) continue;
    const half = text.length * 3.6 + 10;
    const box: Box = [x - half, y + 20, x + half, y + 46];
    if (!selected && (heads.some((h, k) => k !== i && hit(h, box)) || notes.some((n) => hit(n, box)))) continue;
    notes.push(box);
    out.add(i);
  }
  return out;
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
