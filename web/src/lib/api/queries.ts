"use client";

import { useMutation, useQuery, useQueryClient, type QueryKey } from "@tanstack/react-query";
import { useIdentity } from "@/lib/identity";
import { api, type Identity } from "./client";
import { fetchCapXml, resetDemo, startReplay, stopReplay } from "./commands";
import { qk } from "./keys";
import type { components } from "./schema";
import type {
  CallbackIn,
  DispatchPlan,
  FloodZoneProps,
  Health,
  IncidentDetail,
  IncidentView,
  LedgerEntry,
  LedgerVerify,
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

/** Hàng đợi, đã sắp theo thứ tự của backend (P1 → chờ duyệt → P2 → P3, rồi U giảm dần). */
export function useIncidents() {
  return useQuery({
    queryKey: qk.incidents,
    queryFn: ({ signal }) => api<IncidentView[]>("/api/incidents", { signal }),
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
  return useQuery({
    queryKey: qk.incident(id ?? "none"),
    queryFn: ({ signal }) => api<IncidentDetail>(`/api/incidents/${encodeURIComponent(id!)}`, { signal }),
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
  return useQuery({
    queryKey: [...qk.outbox, limit],
    queryFn: ({ signal }) => api<OutboxMessage[]>(`/api/outbox?limit=${limit}`, { signal }),
  });
}

export function useLedger(limit = 200) {
  return useQuery({
    queryKey: [...qk.ledger, limit],
    queryFn: ({ signal }) => api<LedgerEntry[]>(`/api/ledger?limit=${limit}`, { signal }),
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

/* ------------------------------------------------------------------ ghi (có danh tính demo) */

function useInvalidate() {
  const qc = useQueryClient();
  return (...keys: QueryKey[]) => Promise.all(keys.map((k) => qc.invalidateQueries({ queryKey: k })));
}

const AFTER_INCIDENT_CHANGE: QueryKey[] = [qk.incidents, qk.reviews, qk.ledger, qk.sitrep, qk.outbox, qk.health];

export function useIncidentAction<TBody>(kind: "callback" | "location" | "priority" | "review") {
  const identity = useIdentity();
  const invalidate = useInvalidate();
  return useMutation({
    mutationFn: ({ id, body }: { id: string; body: TBody }) =>
      api<IncidentDetail>(`/api/incidents/${encodeURIComponent(id)}/${kind}`, { method: "POST", body, identity }),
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
