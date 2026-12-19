"use client";

/**
 * Gọi và hook cho các API ghi tình trạng hộ của F38 (T049). Tách khỏi `queries.ts`/`gd1-queries.ts` theo phiếu.
 * Mẫu theo `queries.ts`; danh tính demo gửi kèm, máy chủ vẫn là nơi quyết quyền (`household.status`).
 */
import { useMutation, useQuery, useQueryClient, type QueryKey } from "@tanstack/react-query";
import { API_BASE } from "@/lib/config";
import { ApiError, NetworkError, api, type Identity } from "./client";
import type { components } from "./schema";
import { qk } from "./keys";
import { useIdentity } from "@/lib/identity";
import { MANUAL_SOURCE, type ManualHouseholdState } from "@/lib/household-state";

type Schemas = components["schemas"];

/** `POST /api/households/{id}/status` — `api/routes_households.py:write_status`. */
export interface HouseholdStatusResult {
  household_id: string;
  state: Schemas["HouseholdState"];
  source: Schemas["StatusSource"];
  /** Số sự kiện trong sổ sau khi ghi; sổ chỉ ghi thêm. */
  events?: number;
  [key: string]: unknown;
}

/** `POST /api/households/status:bulk` — trả mã đã ghi và mã không có trong sổ. */
export interface BulkStatusResult {
  updated: string[];
  unknown_ids: string[];
}

export function writeHouseholdStatus(
  identity: Identity,
  householdId: string,
  state: ManualHouseholdState,
  note = "",
): Promise<HouseholdStatusResult> {
  return api<HouseholdStatusResult>(`/api/households/${encodeURIComponent(householdId)}/status`, {
    method: "POST",
    body: { state, source: MANUAL_SOURCE, note } satisfies Schemas["StatusIn"],
    identity,
  });
}

export function bulkHouseholdStatus(
  identity: Identity,
  householdIds: string[],
  note = "",
): Promise<BulkStatusResult> {
  return api<BulkStatusResult>("/api/households/status:bulk", {
    method: "POST",
    body: {
      household_ids: householdIds,
      state: "da_so_tan",
      source: "diem_so_tan",
      note,
    } satisfies Schemas["BulkStatusIn"],
    identity,
  });
}

/** Hộ gần nhất để người trực chọn khi gắn không chắc (F38 AC-F38-21). */
export interface HouseholdCandidate {
  household_id: string;
  thon: string;
  distance_m: number;
}

/** `POST /api/incidents/{id}/household-link` — `domain/households.py:HouseholdLink`. */
export interface HouseholdLinkResult {
  household_id: string;
  incident_id: string;
  /** `domain/households.py:LinkMethod` (enum chưa có trong OpenAPI). */
  method: "khoang_cach" | "khoa_ho" | "nguoi_chon" | "kiem_tra" | "diem_danh";
  distance_m: number | null;
  actor_id: string;
  at: string;
  active: boolean;
}

export function fetchHouseholdCandidates(
  identity: Identity,
  incidentId: string,
  signal?: AbortSignal,
): Promise<HouseholdCandidate[]> {
  return api<HouseholdCandidate[]>(`/api/incidents/${encodeURIComponent(incidentId)}/household-candidates`, {
    identity,
    signal,
  });
}

export function linkHousehold(
  identity: Identity,
  incidentId: string,
  householdId: string,
): Promise<HouseholdLinkResult> {
  return api<HouseholdLinkResult>(`/api/incidents/${encodeURIComponent(incidentId)}/household-link`, {
    method: "POST",
    body: { household_id: householdId } satisfies Schemas["LinkIn"],
    identity,
  });
}

/**
 * `DELETE /api/incidents/{id}/household-link/{household_id}`: gỡ gắn, hộ về trạng thái trước lần gắn, phải ghi lý do.
 * `api()` chưa nhận phương thức DELETE nên gọi thẳng `fetch`, giữ cùng cách gửi danh tính và cùng `ApiError`/`NetworkError`.
 */
export async function unlinkHousehold(
  identity: Identity,
  incidentId: string,
  householdId: string,
  reason: string,
): Promise<{ restored_state: string }> {
  let res: Response;
  try {
    res = await fetch(
      `${API_BASE}/api/incidents/${encodeURIComponent(incidentId)}/household-link/${encodeURIComponent(householdId)}`,
      {
        method: "DELETE",
        headers: {
          Accept: "application/json",
          "Content-Type": "application/json",
          "X-Actor-Id": identity.actorId,
          "X-Actor-Role": identity.role,
        },
        body: JSON.stringify({ reason } satisfies Schemas["UnlinkIn"]),
        cache: "no-store",
      },
    );
  } catch {
    throw new NetworkError();
  }
  if (!res.ok) {
    let detail = res.statusText;
    try {
      const body = (await res.json()) as { detail?: unknown; message_vi?: string };
      detail = String(body.message_vi ?? body.detail ?? detail);
    } catch {
      /* giữ statusText */
    }
    throw new ApiError(res.status, detail);
  }
  return (await res.json()) as { restored_state: string };
}

function useInvalidate() {
  const qc = useQueryClient();
  return (...keys: QueryKey[]) => Promise.all(keys.map((k) => qc.invalidateQueries({ queryKey: k })));
}

/** Ghi tình trạng một hộ; làm mới hàng và độ phủ hộ cùng nhật ký. Hộ ghi xong tự rời hàng theo dữ liệu máy chủ. */
export function useWriteHouseholdStatus() {
  const identity = useIdentity();
  const invalidate = useInvalidate();
  return useMutation({
    mutationFn: ({ householdId, state, note }: { householdId: string; state: ManualHouseholdState; note?: string }) =>
      writeHouseholdStatus(identity, householdId, state, note),
    onSettled: () => invalidate(qk.householdReview, qk.householdCoverage, qk.ledger),
  });
}

/** Ghi "đã sơ tán" cho nhiều mã hộ một lượt (điểm sơ tán); trả mã nào vào sổ, mã nào không. */
export function useBulkHouseholdStatus() {
  const identity = useIdentity();
  const invalidate = useInvalidate();
  return useMutation({
    mutationFn: ({ ids, note }: { ids: string[]; note?: string }) => bulkHouseholdStatus(identity, ids, note),
    onSettled: () => invalidate(qk.householdReview, qk.householdCoverage, qk.ledger),
  });
}

/** Hộ gần nhất của một sự vụ, chỉ gọi khi tab Bằng chứng đang mở. */
export function useHouseholdCandidates(incidentId: string, enabled: boolean) {
  const identity = useIdentity();
  return useQuery({
    queryKey: ["households", "candidates", incidentId, identity.actorId, identity.role],
    queryFn: ({ signal }) => fetchHouseholdCandidates(identity, incidentId, signal),
    enabled,
    retry: false,
  });
}

/** Bàn trực chọn hộ cho sự vụ; làm mới danh sách ứng viên, chi tiết sự vụ và nhật ký. */
export function useLinkHousehold() {
  const identity = useIdentity();
  const invalidate = useInvalidate();
  return useMutation({
    mutationFn: ({ incidentId, householdId }: { incidentId: string; householdId: string }) =>
      linkHousehold(identity, incidentId, householdId),
    onSettled: (_d, _e, v) =>
      invalidate(["households", "candidates"], qk.incident(v.incidentId), qk.ledger),
  });
}

/** Gỡ gắn hộ khỏi sự vụ; phải có lý do. */
export function useUnlinkHousehold() {
  const identity = useIdentity();
  const invalidate = useInvalidate();
  return useMutation({
    mutationFn: ({ incidentId, householdId, reason }: { incidentId: string; householdId: string; reason: string }) =>
      unlinkHousehold(identity, incidentId, householdId, reason),
    onSettled: (_d, _e, v) =>
      invalidate(["households", "candidates"], qk.incident(v.incidentId), qk.ledger),
  });
}
