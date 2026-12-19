"use client";

/**
 * Gọi và hook cho các API ghi tình trạng hộ của F38 (T049). Tách khỏi `queries.ts`/`gd1-queries.ts` theo phiếu.
 * Mẫu theo `queries.ts`; danh tính demo gửi kèm, máy chủ vẫn là nơi quyết quyền (`household.status`).
 */
import { useMutation, useQueryClient, type QueryKey } from "@tanstack/react-query";
import { api, type Identity } from "./client";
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
