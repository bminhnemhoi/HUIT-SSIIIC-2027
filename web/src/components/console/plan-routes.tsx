"use client";

import { useMemo } from "react";
import type { MapRoute } from "@/components/map/incident-map";
import { RouteKeyItems } from "@/components/map/route-key";
import { withPlanRoutes } from "@/components/map/route-layers";
import { CLOSURE_ROLES, usePlanRoutes } from "@/lib/api/queries-ban-do";
import type { DispatchPlan } from "@/lib/api/types";
import { useIdentity } from "@/lib/identity";
import { closureVersion } from "@/lib/vocab-ban-do";

/** Tuyến của phương án đang duyệt, theo hình học máy chủ khi có (F23 T026). Vai khác bàn trực không đọc được tuyến. */
export function usePlanMapRoutes(plan: DispatchPlan | null, routes: MapRoute[]): MapRoute[] {
  const identity = useIdentity();
  const geometry = usePlanRoutes(plan?.plan_id ?? null, CLOSURE_ROLES.includes(identity.role));
  return useMemo(() => withPlanRoutes(routes, geometry.data), [routes, geometry.data]);
}

/**
 * Nguồn của từng loại tuyến và phiên bản lớp chặn phương án đã dùng (AC-F23-12), trên tờ lệnh. Không đọc được
 * tuyến thì bản đồ vẽ đường chim bay, và phải nói ra: lệnh vẫn ghi thời gian theo tuyến đường bộ.
 */
export function PlanRouteKey({ plan, routes, on3d = false }: { plan: DispatchPlan; routes: readonly MapRoute[]; on3d?: boolean }) {
  const identity = useIdentity();
  const { isError } = usePlanRoutes(plan.plan_id, CLOSURE_ROLES.includes(identity.role));
  if (routes.length === 0) return null;
  const version = closureVersion(plan.closures_snapshot);
  return (
    <section aria-label="Tuyến trên bản đồ" className="space-y-1 pl-5.5 text-xs text-ink-soft">
      <h3 className="font-semibold text-ink">Tuyến trên bản đồ</h3>
      {/* Bản đồ 3D có chú giải riêng ngay trên bản đồ: nét ở đó nói đã duyệt hay chưa. */}
      {!on3d && (
        <ul className="space-y-1">
          <RouteKeyItems routes={routes} />
        </ul>
      )}
      {isError && <p className="font-medium text-ink">Chưa tải được tuyến của máy chủ, bản đồ đang vẽ đường chim bay.</p>}
      {version && (
        <p>
          Phiên bản lớp chặn: <span className="font-mono break-all">{version}</span>
        </p>
      )}
    </section>
  );
}
