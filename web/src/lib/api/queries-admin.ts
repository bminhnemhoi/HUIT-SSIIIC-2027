"use client";

/**
 * Gọi và hook cho ba màn của cụm quản trị: tổng quan theo xã (F33), bàn 113 mô phỏng (F36), hàng phản ánh về dữ liệu cá
 * nhân (F28 T073).
 */
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useIdentity } from "@/lib/identity";
import { api } from "./client";
import { qk } from "./keys";
import type { components } from "./schema";
import type { Role } from "./types";

type Schemas = components["schemas"];

/* ------------------------------------------------------------------ F33: tổng quan theo xã */

export type ProvinceOverview = Schemas["ProvinceOverview"];
export type CommuneCounts = Schemas["CommuneCounts"];

/** Vai có quyền `report.view`. Vai khác không gọi: mỗi lần bị từ chối là một dòng trong nhật ký. */
export const OVERVIEW_ROLES: readonly Role[] = ["truc_xa", "chi_huy", "quan_tri"];

/** Khóa nằm dưới `sitrep`: mỗi sự kiện đổi sự vụ đã làm mới báo cáo nhanh thì cũng làm mới bảng này, hai nơi không lệch số. */
export function useProvinceOverview(enabled: boolean) {
  const identity = useIdentity();
  return useQuery({
    queryKey: [...qk.sitrep, "overview", identity.actorId, identity.role],
    queryFn: ({ signal }) => api<ProvinceOverview>("/api/province/overview", { identity, signal }),
    enabled,
    refetchInterval: 30_000,
  });
}

/* ------------------------------------------------------------------ F36: bàn 113 mô phỏng */

export type HandoffKind = Schemas["HandoffKind"];
export type HandoffTargets = Schemas["HandoffTargetsOut"];
export type HandoffPreview = Schemas["HandoffPreview"];
export type Handoff = Schemas["HandoffOut"];
export type DeskMode = Schemas["DeskModeIn"]["mode"];

/** `interop/sim.py:DeskEntry`, bỏ mã băm. `body` rỗng khi thẻ đã xóa theo hạn lưu. */
export interface DeskEntry {
  acceptance_code: string;
  received_at: string;
  body: Schemas["HandoffBody"] | null;
  deliveries: number;
}

export interface Desk113 {
  mode: DeskMode;
  received: DeskEntry[];
}

/** Đề nghị gửi và xem bàn mô phỏng (`interop.send.propose`). Duyệt thẻ nằm ở hàng "Chờ người có thẩm quyền". */
export const INTEROP_ROLES: readonly Role[] = ["truc_xa", "chi_huy"];

export function useDesk113(enabled: boolean) {
  const identity = useIdentity();
  return useQuery({
    queryKey: [...qk.interop, "desk", identity.actorId, identity.role],
    queryFn: ({ signal }) => api<Desk113>("/api/interop/desk", { identity, signal }),
    enabled,
    refetchInterval: 5_000,
  });
}

/** Các thẻ phía bàn trực, cũ trước. */
export function useHandoffs(enabled: boolean, incidentId?: string) {
  const identity = useIdentity();
  const query = incidentId ? `?incident_id=${encodeURIComponent(incidentId)}` : "";
  return useQuery({
    queryKey: [...qk.interop, "handoffs", incidentId ?? "", identity.actorId, identity.role],
    queryFn: ({ signal }) => api<Handoff[]>(`/api/interop/handoffs${query}`, { identity, signal }),
    enabled,
    refetchInterval: 5_000,
  });
}

export function useHandoffTargets(enabled: boolean) {
  const identity = useIdentity();
  return useQuery({
    queryKey: [...qk.interop, "targets", identity.actorId, identity.role],
    queryFn: ({ signal }) => api<HandoffTargets>("/api/interop/handoff-targets", { identity, signal }),
    enabled,
    staleTime: Infinity,
  });
}

export function useHandoffPreview(incidentId: string, kind: HandoffKind | "") {
  const identity = useIdentity();
  return useQuery({
    queryKey: [...qk.interop, "preview", incidentId, kind, identity.actorId, identity.role],
    queryFn: ({ signal }) =>
      api<HandoffPreview>("/api/interop/handoffs/preview", { method: "POST", body: { incident_id: incidentId, kind }, identity, signal }),
    enabled: kind !== "",
  });
}

export function useProposeHandoff() {
  const identity = useIdentity();
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (body: { incident_id: string; kind: HandoffKind }) => api<Handoff>("/api/interop/handoffs", { method: "POST", body, identity }),
    onSettled: () => qc.invalidateQueries({ queryKey: qk.interop }),
  });
}

export function useSetDeskMode() {
  const identity = useIdentity();
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (mode: DeskMode) => api<Desk113>("/api/interop/desk", { method: "PUT", body: { mode }, identity }),
    onSettled: () => qc.invalidateQueries({ queryKey: qk.interop }),
  });
}

/* ------------------------------------------------------------------ F28 T073: phản ánh về dữ liệu cá nhân */

export type DataRequest = Schemas["DataRequestOut"];
export type DataRequestKind = Schemas["DataRequestKind"];
export type DataRequestOutcome = Schemas["DataRequestOutcome"];

export const DATA_REQUEST_ROLES: readonly Role[] = ["chi_huy", "quan_tri"];

export function useDataRequests(enabled: boolean) {
  const identity = useIdentity();
  return useQuery({
    queryKey: [...qk.dataRequests, identity.actorId, identity.role],
    queryFn: ({ signal }) => api<DataRequest[]>("/api/data-requests", { identity, signal }),
    enabled,
    refetchInterval: 30_000,
  });
}

export function useAnswerDataRequest(requestId: string) {
  const identity = useIdentity();
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (
      step: { step: "respond"; body: { kind: DataRequestKind } } | { step: "close"; body: { outcome: DataRequestOutcome; note: string | null } },
    ) => api<DataRequest>(`/api/data-requests/${encodeURIComponent(requestId)}/${step.step}`, { method: "POST", body: step.body, identity }),
    onSettled: () => qc.invalidateQueries({ queryKey: qk.dataRequests }),
  });
}

/** Xem số để gọi lại: mỗi lần gọi có một dòng nhật ký, nên chỉ chạy khi người chỉ huy bấm, không giữ trong bộ đệm. */
export function useDataRequestPhone(requestId: string) {
  const identity = useIdentity();
  return useMutation({
    mutationFn: () => api<{ phone: string }>(`/api/data-requests/${encodeURIComponent(requestId)}/contact`, { identity }),
  });
}
