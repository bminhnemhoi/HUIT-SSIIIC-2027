"use client";

import { useMutation, useQueryClient, type QueryKey } from "@tanstack/react-query";
import { useIdentity } from "@/lib/identity";
import { api } from "./client";
import { qk } from "./keys";
import type { components } from "./schema";
import type { IncidentState, Priority } from "./types";

/**
 * Hook cho hai lệnh tay của F09: tách một tin khỏi sự vụ và gộp sự vụ khác vào sự vụ đang mở. Mẫu theo
 * `useEditIncidentFields` trong `gd1-queries.ts`: gửi kèm danh tính demo, xong thì làm mới chi tiết cả hai sự vụ,
 * danh sách, hàng duyệt, nhật ký và sitrep.
 */

type Schemas = components["schemas"];
/** `POST /api/incidents/{id}/split` — `api/schemas.py:SplitIn`. */
export type SplitIn = Schemas["SplitIn"];
/** `POST /api/incidents/{id}/merge` — `api/schemas.py:MergeIncidentsIn`. */
export type MergeIncidentsIn = Schemas["MergeIncidentsIn"];

/** `service/center.py:split_report` trả `{origin, new, warnings}`. */
export interface SplitResult {
  origin: { incident_id: string; ticket_code: string | null; report_count: number; priority: Priority | null };
  new: { incident_id: string; ticket_code: string | null; state: IncidentState; priority: Priority | null };
  warnings: string[];
}

/** `service/center.py:merge_incidents` trả `{kept, absorbed}`. */
export interface MergeResult {
  kept: { incident_id: string; ticket_code: string | null; report_count: number; priority: Priority | null };
  absorbed: { incident_id: string; ticket_code: string | null; state: IncidentState };
}

/* ------------------------------------------------------------------ ghi */

/** Tách một tin khỏi sự vụ; sự vụ mới nhận mã phiếu riêng nên làm mới cả hai chi tiết. */
export function useSplitReport() {
  const identity = useIdentity();
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ id, body }: { id: string; body: SplitIn }) =>
      api<SplitResult>(`/api/incidents/${encodeURIComponent(id)}/split`, { method: "POST", body, identity }),
    onSettled: (data, _e, v) => {
      const keys: QueryKey[] = [qk.incident(v.id), qk.incidents, qk.reviews, qk.ledger, qk.sitrep];
      if (data?.new.incident_id) keys.push(qk.incident(data.new.incident_id));
      return Promise.all(keys.map((k) => qc.invalidateQueries({ queryKey: k })));
    },
  });
}

/** Gộp sự vụ `absorb_incident_id` vào sự vụ trong đường dẫn; làm mới cả chi tiết hai sự vụ. */
export function useMergeIncidents() {
  const identity = useIdentity();
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ id, body }: { id: string; body: MergeIncidentsIn }) =>
      api<MergeResult>(`/api/incidents/${encodeURIComponent(id)}/merge`, { method: "POST", body, identity }),
    onSettled: (_d, _e, v) =>
      Promise.all(
        [
          qk.incident(v.id),
          qk.incident(v.body.absorb_incident_id),
          qk.incidents,
          qk.reviews,
          qk.ledger,
          qk.sitrep,
        ].map((k) => qc.invalidateQueries({ queryKey: k })),
      ),
  });
}
