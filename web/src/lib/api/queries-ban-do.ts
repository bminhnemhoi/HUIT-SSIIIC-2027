"use client";

/**
 * Các lớp của bản đồ bàn trực: nguy cơ theo xã (F22), vùng nên tìm trước (F08 US8), vùng chặn đường và tuyến của phương án
 * (F23). Máy chủ trả GeoJSON thô cho ba lớp nên kiểu viết tay ở đây, theo khuôn `FloodZoneProps`.
 */
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useIdentity } from "@/lib/identity";
import { ApiError, api } from "./client";
import { qk } from "./keys";
import type { components } from "./schema";
import type { Assignment, IncidentLocation, IncidentView, Role, TeamMode } from "./types";

type Schemas = components["schemas"];

/** Lỗi máy chủ đã trả lời rõ (không có quyền, không tìm thấy) thì hỏi lại cũng vậy. */
const retryOnce = (count: number, err: Error) => count < 1 && !(err instanceof ApiError && err.status < 500);

/* ------------------------------------------------------------------ F22: nguy cơ theo xã */

export type RiskBand = "thap" | "trung_binh" | "cao" | "chua_co_du_lieu";

/** `properties` của mỗi xã (`backend/src/cuunan/geo/risk_layer.py:layer_geojson`). */
export interface CommuneRiskProps {
  commune_code: string;
  commune_name: string;
  old_names: string[];
  band: RiskBand;
  /** Lớp minh họa. */
  level?: number | null;
  /** Lớp đã tính. `p_kind` "xap_xi" không được gọi là xác suất (AC-F22-11). */
  p?: number | null;
  p_kind?: "tap_du_bao" | "xap_xi" | null;
  e?: number | null;
  n?: number;
  raw?: number | null;
  score?: number | null;
  capped?: boolean;
  no_data?: boolean;
}

export interface CommuneRiskLayer {
  status: "ok" | "tu_choi" | "khong_co";
  reason_vi?: string;
  /** Lớp luôn đọc từ tệp lưu sẵn, kể cả khi ONLINE (AC-F22-23). */
  source_label: string;
  version?: string;
  kind?: "minh_hoa" | "da_tinh";
  source?: string;
  license?: string;
  attribution?: string;
  data_time?: string;
  valid_from?: string;
  valid_to?: string;
  in_validity?: boolean;
  geometry?: "da_giac" | "tam_xa";
}

export interface CommuneRiskCollection {
  type: "FeatureCollection";
  layer: CommuneRiskLayer;
  features: GeoJSON.Feature<GeoJSON.Point | GeoJSON.Polygon | GeoJSON.MultiPolygon, CommuneRiskProps>[];
}

/**
 * Lớp nguy cơ theo xã. Tệp không đổi khi máy chủ đang chạy, nhưng số sự vụ đang mở và hạn của lớp thì có, nên đọc lại mỗi
 * phút. `enabled` tắt thì không gọi.
 */
export function useCommuneRisk(enabled: boolean) {
  const identity = useIdentity();
  return useQuery({
    queryKey: qk.communeRisk,
    queryFn: ({ signal }) => api<CommuneRiskCollection>("/api/reference/commune-risk", { identity, signal }),
    enabled,
    staleTime: 60_000,
    refetchInterval: 60_000,
    retry: retryOnce,
  });
}

/* ------------------------------------------------------------------ F08: nên tìm ở đâu trước */

export type SearchArea = Schemas["SearchAreaOut"];
export type SearchPlace = Schemas["SearchPlaceOut"];
/** Hai phần của vùng tìm: `tim_truoc` rồi `tim_tiep`. */
export type SearchAreaCollection = GeoJSON.FeatureCollection<GeoJSON.MultiPolygon, { part: "tim_truoc" | "tim_tiep" }>;

/** Có tọa độ đo hoặc chưa biết xã thì máy chủ chắc chắn không có vùng nào: khỏi hỏi (`geo/search_area.py:clue_of`). */
export function mayHaveSearchArea(loc: IncidentLocation): boolean {
  return loc.lat != null && loc.commune_code != null && loc.resolution !== "toa_do";
}

/** Khóa mang cả vị trí: ghim lại hay định vị lại thì vùng cũ không còn đúng. */
export function useSearchArea(incident: Pick<IncidentView, "incident_id" | "location"> | null) {
  const identity = useIdentity();
  const loc = incident?.location;
  const id = incident?.incident_id ?? "";
  return useQuery({
    queryKey: [...qk.searchArea(id), loc?.lat, loc?.lon, loc?.resolution, loc?.commune_code],
    queryFn: ({ signal }) => api<SearchArea>(`/api/incidents/${encodeURIComponent(id)}/search-area`, { identity, signal }),
    enabled: loc != null && mayHaveSearchArea(loc),
    staleTime: 60_000,
    retry: retryOnce,
  });
}

/* ------------------------------------------------------------------ F23: vùng chặn đường và tuyến */

/** Vai được vẽ, gỡ vùng chặn và đọc tuyến (`auth/permissions.py`: `closure.edit`, `routes.view`). Máy chủ vẫn chặn thật. */
export const CLOSURE_ROLES: readonly Role[] = ["truc_xa", "chi_huy"];

/** `properties` của một vùng chặn (`CommandCenter.closures_view`): không có lý do hay người vẽ. */
export interface ClosureProps {
  closure_id: string;
  kind: "nguoi_ve" | "vung_ngap";
  source: string;
  depth_class: string | null;
  captured_at: string | null;
  label_vi: string;
}

export interface ClosureCollection {
  type: "FeatureCollection";
  layer_id: string;
  content_hash: string;
  /** Phiên bản lớp chặn, cùng chuỗi ghi trong phương án (`closures_snapshot`). */
  closures_snapshot: string;
  restored: boolean;
  features: GeoJSON.Feature<GeoJSON.Polygon, ClosureProps>[];
}

/** Trả về khi thêm hoặc gỡ một vùng chặn. `pending_plans_flagged`: phương án chờ duyệt nay nên đề xuất lại. */
export interface ClosureChange {
  closure_id: string;
  closures_snapshot: string;
  pending_plans_flagged: string[];
}

export function useClosures(enabled: boolean) {
  const identity = useIdentity();
  return useQuery({
    queryKey: qk.closures,
    queryFn: ({ signal }) => api<ClosureCollection>("/api/reference/closures", { identity, signal }),
    enabled,
    staleTime: 60_000,
    retry: retryOnce,
  });
}

function useClosureChanged() {
  const qc = useQueryClient();
  // Vùng chặn đổi thì cờ "nên đề xuất lại" của phương án cũng đổi.
  return () =>
    Promise.all([qk.closures, qk.plans, qk.ledger].map((queryKey) => qc.invalidateQueries({ queryKey })));
}

export function useAddClosure() {
  const identity = useIdentity();
  const changed = useClosureChanged();
  return useMutation({
    mutationFn: (body: { polygon: number[][]; reason: string }) =>
      api<ClosureChange>("/api/closures", { method: "POST", body, identity }),
    onSuccess: changed,
  });
}

export function useRemoveClosure() {
  const identity = useIdentity();
  const changed = useClosureChanged();
  return useMutation({
    mutationFn: ({ id, reason }: { id: string; reason: string }) =>
      api<ClosureChange>(`/api/closures/${encodeURIComponent(id)}`, { method: "DELETE", body: { reason }, identity }),
    onSuccess: changed,
  });
}

/** `properties` của một tuyến (`backend/src/cuunan/dispatch/routes.py:RouteGeometry.feature`). */
export interface PlanRouteProps {
  route_ref: string;
  incident_id: string;
  team_id: string;
  mode: TeamMode;
  route_source: NonNullable<Assignment["route_source"]>;
  access_point_only: boolean;
  crosses_closure: boolean;
  length_m: number;
  duration_s: number;
  label_vi: string;
}

export interface PlanRoutes {
  type: "FeatureCollection";
  plan_id: string;
  closures_snapshot: string;
  features: GeoJSON.Feature<GeoJSON.LineString, PlanRouteProps>[];
}

/** Tuyến của một phương án: chỉ vai bàn trực đọc được (điểm cuối tuyến là chỗ người bị nạn). */
export function usePlanRoutes(planId: string | null, enabled: boolean) {
  const identity = useIdentity();
  return useQuery({
    queryKey: qk.planRoutes(planId ?? ""),
    queryFn: ({ signal }) =>
      api<PlanRoutes>(`/api/dispatch/${encodeURIComponent(planId ?? "")}/routes`, { identity, signal }),
    enabled: enabled && planId !== null,
    retry: retryOnce,
  });
}
