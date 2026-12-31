"use client";

import { keepPreviousData, useMutation, useQuery, useQueryClient, type QueryKey } from "@tanstack/react-query";
import { useIdentity } from "@/lib/identity";
import { api, type Identity } from "./client";
import { fetchCapXml, resetDemo, startReplay, stopReplay } from "./commands";
import { viewerKey } from "./incident-cache";
import { qk } from "./keys";
import type { components } from "./schema";
import type {
  CallbackIn,
  DispatchPlan,
  FloodZoneProps,
  GeoCandidate,
  GeoStatus,
  GeoSuggest,
  Health,
  IncidentDetail,
  IncidentView,
  LedgerEntry,
  LedgerVerify,
  LocationCandidates,
  LocationIn,
  MessageIn,
  TicketReceipt,
  Meta,
  OutboxMessage,
  PlanDecision,
  PriorityIn,
  ReplayIn,
  ReplayStatus,
  ReviewDecision,
  Sitrep,
  Team,
  TeamUpdateIn,
  TicketStatus,
  CitizenReplyKind,
  CitizenReplyOut,
} from "./types";

export { qk };

/* ------------------------------------------------------------------ đọc */

export function useHealth() {
  return useQuery({
    queryKey: qk.health,
    queryFn: ({ signal }) => api<Health>("/health", { signal }),
    refetchInterval: 5000,
    retry: false,
  });
}

export function useMeta() {
  return useQuery({
    queryKey: qk.meta,
    queryFn: ({ signal }) => api<Meta>("/api/meta", { signal }),
    staleTime: Infinity,
  });
}

/**
 * Hàng đợi, đã sắp theo thứ tự của backend (P1 → chờ duyệt → P2 → P3, rồi U giảm dần). Gửi kèm danh tính vì backend
 * che đề xuất của máy theo từng người ở chế độ đánh giá độc lập.
 */
export function useIncidents() {
  const identity = useIdentity();
  return useQuery({
    queryKey: [...qk.incidents, ...viewerKey(identity)],
    queryFn: ({ signal }) => api<IncidentView[]>("/api/incidents", { signal, identity }),
    refetchInterval: 20000,
  });
}

export function useFailedIntake() {
  const identity = useIdentity();
  return useQuery({
    queryKey: ["intake", "failed", identity.actorId, identity.role],
    queryFn: ({ signal }) => api<components["schemas"]["FailedIntakeOut"][]>("/api/intake/failed", { identity, signal }),
    enabled: identity.role === "truc_xa" || identity.role === "chi_huy",
    refetchInterval: 5000,
  });
}

export function useIncident(id: string | null) {
  const identity = useIdentity();
  return useQuery({
    queryKey: [...qk.incident(id ?? "none"), ...viewerKey(identity)],
    queryFn: ({ signal }) =>
      api<IncidentDetail>(`/api/incidents/${encodeURIComponent(id!)}`, { signal, identity }),
    enabled: Boolean(id),
  });
}

export function useReviews() {
  return useQuery({
    queryKey: qk.reviews,
    queryFn: ({ signal }) => api<string[]>("/api/reviews", { signal }),
    refetchInterval: 20000,
  });
}

export function useTeams() {
  return useQuery({
    queryKey: qk.teams,
    queryFn: ({ signal }) => api<Team[]>("/api/teams", { signal }),
    refetchInterval: 30000,
  });
}

export function usePlans() {
  return useQuery({
    queryKey: qk.plans,
    queryFn: ({ signal }) => api<DispatchPlan[]>("/api/dispatch/plans", { signal }),
  });
}

export function useOutbox(limit = 100) {
  const identity = useIdentity();
  return useQuery({
    queryKey: [...qk.outbox, limit, ...viewerKey(identity)],
    queryFn: ({ signal }) => api<OutboxMessage[]>(`/api/outbox?limit=${limit}`, { signal, identity }),
  });
}

type Delivery = Pick<OutboxMessage, "channel" | "ticket_code" | "template_id"> & {
  item_id: string;
  status: "cho_gui" | "dang_gui" | "da_gui" | "chua_gui_duoc" | "da_thay";
  attempts: number;
  simulated: boolean;
  fallback_used: boolean;
};

export function useDeliveryStatus(failedOnly: boolean) {
  const identity = useIdentity();
  return useQuery({
    queryKey: [...qk.outbox, "delivery", failedOnly, ...viewerKey(identity)],
    queryFn: ({ signal }) => api<{ items: Delivery[]; counts: Record<string, number> }>(
      "/api/outbox/delivery?limit=100" + (failedOnly ? "&status=chua_gui_duoc" : ""), { signal, identity },
    ),
    refetchInterval: 10_000,
  });
}

/** Nhật ký, đọc theo danh tính: backend ẩn dòng mang mức/lý do của máy với người chưa đánh giá độc lập. */
export function useLedger(limit = 200) {
  const identity = useIdentity();
  return useQuery({
    queryKey: [...qk.ledger, limit, ...viewerKey(identity)],
    queryFn: ({ signal }) => api<LedgerEntry[]>(`/api/ledger?limit=${limit}`, { signal, identity }),
  });
}

export function useSitrep() {
  return useQuery({
    queryKey: qk.sitrep,
    queryFn: ({ signal }) => api<Sitrep>("/api/reports/sitrep", { signal }),
  });
}

export function useReplay() {
  return useQuery({
    queryKey: qk.replay,
    queryFn: ({ signal }) => api<ReplayStatus>("/api/replay", { signal }),
    refetchInterval: (q) => (q.state.data?.running ? 1000 : 10000),
  });
}

export interface FloodCollection {
  type: "FeatureCollection";
  features: GeoJSON.Feature<GeoJSON.Polygon | GeoJSON.MultiPolygon, FloodZoneProps>[];
}

/** Lớp vùng ngập dùng làm bằng chứng. Bản demo là dữ liệu TỔNG HỢP. */
export function useFloodZones() {
  return useQuery({
    queryKey: qk.flood,
    queryFn: ({ signal }) => api<FloodCollection>("/api/reference/flood-zones", { signal }),
    staleTime: Infinity,
    retry: 1,
  });
}

/* ------------------------------------------------------------------ địa chỉ (danh bạ cục bộ + Goong khi được phép) */

/** Chi tiết dịch vụ địa chỉ. Thanh trạng thái làm mới trạng thái chính qua `/health` (5 giây); đây là phần còn lại. */
export function useGeoStatus() {
  return useQuery({
    queryKey: qk.geoStatus,
    queryFn: ({ signal }) => api<GeoStatus>("/api/geo/status", { signal }),
    refetchInterval: 30000,
    retry: false,
  });
}

/** Số ký tự tối thiểu trước khi hỏi gợi ý (backend nhận từ 2; dưới 3 ký tự kết quả quá rộng). */
export const GEO_SUGGEST_MIN_CHARS = 3;

/**
 * Gợi ý địa danh cho ô địa chỉ. `q` phải là giá trị ĐÃ debounce.
 * `live=false`: chỉ danh bạ cục bộ, không bao giờ gọi Goong (cổng người dân luôn dùng chế độ này).
 * `live=true` (bàn trực): gửi kèm danh tính demo, vì backend chỉ gọi Goong cho người trực; thiếu danh tính thì
 * backend trả gợi ý cục bộ kèm `note_vi` giải thích.
 * Kết quả giữ trong bộ đệm truy vấn 5 phút nên gõ lùi lại không hỏi lại backend.
 */
export function useGeoSuggest(q: string, { live, limit = 8 }: { live: boolean; limit?: number }) {
  const identity = useIdentity();
  const text = q.trim().slice(0, 120); // backend nhận tối đa 120 ký tự
  const who = live ? identity : null;
  return useQuery({
    queryKey: [...qk.geoSuggest(text, live, limit), who?.actorId ?? null],
    queryFn: ({ signal }) =>
      api<GeoSuggest>(`/api/geo/suggest?${new URLSearchParams({ q: text, limit: String(limit), live: String(live) })}`, {
        signal,
        identity: who,
      }),
    enabled: text.length >= GEO_SUGGEST_MIN_CHARS,
    staleTime: 5 * 60_000,
    retry: false,
    placeholderData: keepPreviousData,
  });
}

/**
 * Tọa độ của một gợi ý (`local:…` hoặc `goong:…`). Chỉ gọi khi người trực chọn một gợi ý.
 * Gửi kèm danh tính demo: backend chỉ gọi Goong (mã `goong:` chưa có trong bộ đệm) cho người trực.
 */
export function useGeoPlace() {
  const identity = useIdentity();
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (ref: string) =>
      qc.fetchQuery({
        queryKey: qk.geoPlace(ref),
        queryFn: ({ signal }) =>
          api<GeoCandidate>(`/api/geo/place?ref=${encodeURIComponent(ref)}`, { signal, identity }),
        staleTime: 10 * 60_000,
      }),
    onSettled: () => qc.invalidateQueries({ queryKey: qk.geoStatus }),
  });
}

/**
 * Ứng viên vị trí cho một sự vụ. KHÔNG tự chạy (mỗi lần gọi ghi một dòng `GEO:CANDIDATES` đứng tên người
 * trực vào nhật ký và có thể tốn lượt Goong, nên backend nhận POST kèm danh tính demo): người trực bấm nút
 * thì mới gọi `refetch()`. Kết quả giữ trong bộ đệm truy vấn nên đổi tab rồi quay lại không gọi lại.
 */
export function useLocationCandidates(id: string) {
  const identity = useIdentity();
  const qc = useQueryClient();
  return useQuery({
    queryKey: qk.locationCandidates(id),
    queryFn: async ({ signal }) => {
      const r = await api<LocationCandidates>(`/api/incidents/${encodeURIComponent(id)}/location-candidates`, {
        method: "POST",
        signal,
        identity,
      });
      void qc.invalidateQueries({ queryKey: qk.incident(id) });
      void qc.invalidateQueries({ queryKey: qk.geoStatus });
      void qc.invalidateQueries({ queryKey: qk.health });
      return r;
    },
    enabled: false,
    staleTime: Infinity,
    gcTime: 15 * 60_000,
    retry: false,
  });
}

/* ------------------------------------------------------------------ ghi (có danh tính demo) */

function useInvalidate() {
  const qc = useQueryClient();
  return (...keys: QueryKey[]) => Promise.all(keys.map((k) => qc.invalidateQueries({ queryKey: k })));
}

const AFTER_INCIDENT_CHANGE: QueryKey[] = [qk.incidents, qk.reviews, qk.ledger, qk.sitrep, qk.outbox, qk.health];

export function useIncidentAction<TBody>(kind: "callback" | "location" | "priority" | "review") {
  const identity = useIdentity();
  const invalidate = useInvalidate();
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ id, body }: { id: string; body: TBody }) =>
      api<IncidentDetail>(`/api/incidents/${encodeURIComponent(id)}/${kind}`, { method: "POST", body, identity }),
    onSuccess: (_d, v) => {
      // Khoảng cách của ứng viên vị trí tính từ điểm cũ: đặt vị trí mới thì bỏ danh sách cũ.
      if (kind === "location") qc.removeQueries({ queryKey: qk.locationCandidates(v.id) });
    },
    onSettled: (_d, _e, v) => invalidate(qk.incident(v.id), ...AFTER_INCIDENT_CHANGE),
  });
}

export const useCallbackAction = () => useIncidentAction<CallbackIn>("callback");
export const useLocationAction = () => useIncidentAction<LocationIn>("location");
export const usePriorityAction = () => useIncidentAction<PriorityIn>("priority");
export const useReviewAction = () => useIncidentAction<ReviewDecision>("review");

export function useProposeDispatch() {
  const identity = useIdentity();
  const invalidate = useInvalidate();
  return useMutation({
    mutationFn: () => api<DispatchPlan>("/api/dispatch/propose", { method: "POST", identity }),
    onSettled: () => invalidate(qk.plans, qk.teams, ...AFTER_INCIDENT_CHANGE),
  });
}

export function useDecidePlan() {
  const identity = useIdentity();
  const invalidate = useInvalidate();
  return useMutation({
    mutationFn: ({ planId, body }: { planId: string; body: PlanDecision }) =>
      api<DispatchPlan>(`/api/dispatch/${encodeURIComponent(planId)}/decision`, { method: "POST", body, identity }),
    onSettled: () => invalidate(qk.plans, qk.teams, ...AFTER_INCIDENT_CHANGE),
  });
}

export function useTeamStatus() {
  const identity = useIdentity();
  const invalidate = useInvalidate();
  return useMutation({
    mutationFn: ({ teamId, body }: { teamId: string; body: TeamUpdateIn }) =>
      api<IncidentDetail>(`/api/teams/${encodeURIComponent(teamId)}/status`, { method: "POST", body, identity }),
    onSettled: (_d, _e, v) => invalidate(qk.teams, qk.incident(v.body.incident_id), ...AFTER_INCIDENT_CHANGE),
  });
}

export function useVerifyLedger() {
  return useMutation({ mutationFn: () => api<LedgerVerify>("/api/ledger/verify") });
}

export function useReplayStart() {
  const identity = useIdentity();
  const invalidate = useInvalidate();
  return useMutation({
    mutationFn: (body: ReplayIn) => startReplay(identity, body),
    onSettled: () => invalidate(qk.replay, qk.health),
  });
}

export function useReplayStop() {
  const identity = useIdentity();
  const invalidate = useInvalidate();
  return useMutation({
    mutationFn: () => stopReplay(identity),
    onSettled: () => invalidate(qk.replay, qk.health),
  });
}

/**
 * Làm mới dữ liệu demo (hợp đồng C4). Luồng SSE đang mở nhận `stream.reset` và tự xóa trạng thái cục bộ; ở đây
 * vẫn đọc lại mọi truy vấn, phòng khi luồng đang đứt đúng lúc đó.
 */
export function useDemoReset() {
  const identity = useIdentity();
  const qc = useQueryClient();
  return useMutation({
    mutationFn: () => resetDemo(identity),
    // Không chờ đọc lại xong: hộp thoại xác nhận đóng ngay khi backend đã làm mới.
    onSuccess: () => void qc.invalidateQueries(),
  });
}

/* ------------------------------------------------------------------ cổng người dân (không danh tính) */

export function useSendMessage() {
  return useMutation({
    // F05 T039: cùng một bản nháp luôn mang cùng Idempotency-Key, nên gửi lại sau khi rớt mạng không tạo tin thứ hai.
    mutationFn: ({ body, idempotencyKey }: { body: MessageIn; idempotencyKey: string }) =>
      api<TicketReceipt>("/api/messages", { method: "POST", body, headers: { "Idempotency-Key": idempotencyKey } }),
  });
}

export function useManualCall() {
  const identity = useIdentity();
  return useMutation({
    mutationFn: (body: { text: string; phone: string | null }) =>
      api<TicketReceipt>("/api/intake/calls", { method: "POST", body, identity }),
  });
}

export function useCitizenReply() {
  return useMutation({
    mutationFn: ({ code, kind }: { code: string; kind: CitizenReplyKind }) =>
      api<CitizenReplyOut>(`/api/tickets/${encodeURIComponent(code.trim().toUpperCase())}/reply`, {
        method: "POST",
        body: { kind },
      }),
  });
}

export function useTicketLookup() {
  return useMutation({
    mutationFn: (code: string) => api<TicketStatus>(`/api/tickets/${encodeURIComponent(code.trim().toUpperCase())}`),
  });
}

/** Tải CAP 1.2 XML về máy (không gửi ra ngoài). Gửi kèm danh tính; backend chỉ cho người chỉ huy (hợp đồng C3). */
export async function downloadCap(identity: Identity): Promise<void> {
  const xml = await fetchCapXml(identity);
  const blob = new Blob([xml], { type: "application/xml" });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  const stamp = new Date().toISOString().slice(0, 19).replaceAll(":", "");
  a.href = url;
  a.download = `cap-${stamp}.xml`;
  document.body.appendChild(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 2000);
}
