import { planArc, type MapRoute, type RouteKind } from "@/components/map/route-layers";
import { LINE_TONE } from "@/components/province3d/palette";
import type { DispatchPlan, IncidentView, Team } from "@/lib/api/types";
import { inBounds, type Bounds } from "./pins";

/** Tuyến vẽ trên bản đồ 3D. `approved`: chỉ huy đã duyệt lệnh và đội đang giữ lệnh. */
export type DeskRoute = MapRoute & {
  approved?: boolean;
  /** Chỉ trong Diễn tập: đội chạy mô phỏng dọc tuyến này từ lúc duyệt. */
  drive?: { startedAt: number; ms: number };
};
export type PlanLine = { points: [number, number][]; color: string; stroke: "solid" | "long" | "short" };

/**
 * Đề xuất là nét đứt ngắn. Duyệt rồi thì tuyến đường bộ của máy chủ thành nét liền; đường ước lượng, ca nô và tuyến tính
 * trước khi lớp chặn đổi chỉ thành nét đứt dài, vì nét liền sẽ bị đọc thành con đường chắc chắn đi được.
 */
export function planLines(routes: readonly DeskRoute[]): PlanLine[] {
  return routes.flatMap((r) => {
    const kind: RouteKind = r.path ? (r.kind ?? "uoc_luong") : "uoc_luong";
    const points = r.path ?? planArc(r.from, r.to);
    const tone = (k: RouteKind) => LINE_TONE[r.on ? k : "off"];
    const main: PlanLine = { points, color: tone(kind), stroke: !r.approved ? "short" : kind === "duong_bo" && !r.outdated ? "solid" : "long" };
    // Đường bộ dừng ở mép vùng ngập: chặng cuối chỉ là ước lượng.
    return r.path && r.edge ? [main, { points: [points[points.length - 1], r.to], color: tone("uoc_luong"), stroke: r.approved ? "long" : "short" }] : [main];
  });
}

/** Lệnh đã duyệt còn hiệu lực của một phương án: đội mà hệ thống đang ghi cho sự vụ, và đội chưa xong việc. */
export function approvedRoutes(plan: DispatchPlan | null, incidents: ReadonlyMap<string, IncidentView>, teams: ReadonlyMap<string, Team>): DeskRoute[] {
  if (plan?.status !== "DA_DUYET") return [];
  return [...plan.assignments, ...(plan.support_assignments ?? [])].flatMap((a) => {
    const inc = incidents.get(a.incident_id);
    const team = teams.get(a.team_id);
    if (!inc || !team || inc.location.lat == null || inc.location.lon == null) return [];
    if (inc.state !== "ASSIGNED" && inc.state !== "EN_ROUTE") return [];
    if (inc.assigned_team_id !== a.team_id && !inc.support_team_ids?.includes(a.team_id)) return [];
    return [{ id: a.incident_id, team: a.team_id, from: [team.lon, team.lat], to: [inc.location.lon, inc.location.lat], on: true, focus: false, crosses: a.crosses_closure === true, approved: true }];
  });
}

/** Chỉ vẽ tuyến có cả hai đầu trong vùng 3D: ngoài vùng không có địa hình để đặt đường lên. */
export const routesInside = <T extends MapRoute>(routes: readonly T[], bounds: Bounds): T[] => routes.filter((r) => inBounds(r.from, bounds) && inBounds(r.to, bounds));
