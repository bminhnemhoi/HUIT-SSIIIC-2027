import type { DispatchPlan } from "@/lib/api/types";
import { planArc } from "@/components/map/route-layers";
import type { DeskRoute } from "./plan-lines";

/** Diễn tập không có GPS của đội: dấu chạy nhanh hơn giờ dự kiến chừng này lần, và luôn mang chữ "Mô phỏng". */
export const DRIVE_PACE = 20;

/**
 * Gắn chặng chạy mô phỏng cho nơi đầu tiên của mỗi đội. Giờ tới của các nơi sau tính cả lúc đội dừng làm việc và đi từ nơi
 * trước, còn bản đồ chỉ có tuyến từ căn cứ, nên không diễn các chặng đó. Tuyến cắt vùng ngập hoặc vùng chặn cũng không chạy.
 */
export function withDrives(plan: DispatchPlan | null, routes: readonly DeskRoute[], startedAt: number | undefined): DeskRoute[] {
  if (!plan || startedAt === undefined) return [...routes];
  const first = new Map<string, { id: string; eta: number }>();
  for (const a of [...plan.assignments, ...(plan.support_assignments ?? [])]) {
    if (!routes.some((r) => r.id === a.incident_id && r.team === a.team_id)) continue;
    const seen = first.get(a.team_id);
    if (!seen || a.eta_minutes < seen.eta) first.set(a.team_id, { id: a.incident_id, eta: a.eta_minutes });
  }
  return routes.map((r) => {
    const leg = r.team ? first.get(r.team) : undefined;
    if (!leg || leg.id !== r.id || r.crosses || r.outdated) return r;
    return { ...r, drive: { startedAt, ms: (leg.eta * 60_000) / DRIVE_PACE } };
  });
}

/** Điểm ở phần `t` (0 đến 1) chiều dài tuyến đang vẽ. */
export function pointAlong(route: Pick<DeskRoute, "path" | "from" | "to">, t: number): [number, number] {
  const path = route.path ?? planArc(route.from, route.to);
  const squash = Math.cos((path[0][1] * Math.PI) / 180);
  const len = path.slice(1).map((p, i) => Math.hypot((p[0] - path[i][0]) * squash, p[1] - path[i][1]));
  let left = len.reduce((a, b) => a + b, 0) * Math.min(Math.max(t, 0), 1);
  for (let i = 0; i < len.length; i += 1) {
    if (left <= len[i] && len[i] > 0) {
      const k = left / len[i];
      return [path[i][0] + (path[i + 1][0] - path[i][0]) * k, path[i][1] + (path[i + 1][1] - path[i][1]) * k];
    }
    left -= len[i];
  }
  return path[path.length - 1];
}
