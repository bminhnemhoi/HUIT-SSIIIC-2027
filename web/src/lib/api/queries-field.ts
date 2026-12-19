"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { api } from "./client";
import type { LedgerEntry } from "./types";
import { useIdentity } from "@/lib/identity";

/**
 * Màn Đội (F15 T020, T026, T029): hộ trong phạm vi thẻ nhiệm vụ và dấu "Đã kiểm tra".
 *
 * Mã thẻ không có trong `IncidentView` và máy chủ chưa mở đường đọc thẻ, nên lấy mã thẻ đang hiệu lực từ nhật ký
 * quyết định của chính sự vụ: bản ghi `CARD:TAO` mang `card_id`, `team_id`; `CARD:THU_HOI` đánh dấu thẻ đã thu hồi.
 * Chỉ đọc, không đoán mã.
 */

export interface CardHousehold {
  household_id: string;
  thon: string;
  members: number | null;
  cannot_self_move: boolean;
  plus_code: string | null;
  state: string;
  checked: boolean;
}

/** Dòng hộ do máy chủ trả là `dict` tự do: chỉ nhận khi có mã hộ và thôn, thiếu thì bỏ dòng đó. */
export function parseCardHousehold(raw: unknown): CardHousehold | null {
  if (raw === null || typeof raw !== "object") return null;
  const row = raw as Record<string, unknown>;
  if (typeof row.household_id !== "string" || row.household_id === "") return null;
  if (typeof row.thon !== "string") return null;
  return {
    household_id: row.household_id,
    thon: row.thon,
    members: typeof row.members === "number" && Number.isFinite(row.members) ? row.members : null,
    cannot_self_move: row.cannot_self_move === true,
    plus_code: typeof row.plus_code === "string" && row.plus_code !== "" ? row.plus_code : null,
    state: typeof row.state === "string" && row.state !== "" ? row.state : "chua_ro",
    checked: row.checked === true,
  };
}

/** Mã thẻ đang hiệu lực của đội trong nhật ký của sự vụ; `null` khi chưa có thẻ hoặc thẻ đã thu hồi. */
export function findCardId(entries: readonly LedgerEntry[], incidentId: string, teamId: string): string | null {
  let candidate: string | null = null;
  const revoked = new Set<string>();
  for (const entry of entries) {
    if (entry.incident_id !== null && entry.incident_id !== incidentId) continue;
    const cardId = entry.payload?.card_id;
    if (typeof cardId !== "string" || cardId === "") continue;
    if (entry.action === "CARD:THU_HOI") revoked.add(cardId);
    if (entry.action === "CARD:TAO" && entry.payload?.team_id === teamId) candidate = cardId;
  }
  return candidate !== null && !revoked.has(candidate) ? candidate : null;
}

const key = {
  card: (incidentId: string, teamId: string) => ["field", "card", incidentId, teamId] as const,
  households: (cardId: string, teamId: string) => ["field", "households", cardId, teamId] as const,
};

/** Mã thẻ đang hiệu lực của đội cho một sự vụ đang mở. */
export function useActiveCardId(incidentId: string, teamId: string) {
  const identity = useIdentity();
  return useQuery({
    queryKey: key.card(incidentId, teamId),
    queryFn: async ({ signal }) => {
      const entries = await api<LedgerEntry[]>(
        `/api/ledger?incident_id=${encodeURIComponent(incidentId)}&limit=5000`,
        { signal, identity },
      );
      return findCardId(entries, incidentId, teamId);
    },
    enabled: Boolean(incidentId && teamId),
    staleTime: 30_000,
    retry: false,
  });
}

/** Hộ trong phạm vi thẻ. Máy chủ chỉ trả cho đội trưởng của đúng đội cầm thẻ; lỗi hiện nguyên câu của máy chủ. */
export function useCardHouseholds(cardId: string | null, teamId: string) {
  const identity = useIdentity();
  return useQuery({
    queryKey: key.households(cardId ?? "", teamId),
    queryFn: async ({ signal }) => {
      const rows = await api<unknown[]>(
        `/api/cards/${encodeURIComponent(cardId ?? "")}/households?team_id=${encodeURIComponent(teamId)}`,
        { signal, identity },
      );
      return rows.map(parseCardHousehold).filter((row): row is CardHousehold => row !== null);
    },
    enabled: Boolean(cardId && teamId),
    retry: false,
  });
}

/** Đội trưởng đánh dấu một hộ "Đã kiểm tra". Bấm lặp là vô hại: máy chủ trả sự kiện cũ. */
export function useMarkHouseholdChecked() {
  const identity = useIdentity();
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ cardId, householdId, teamId }: { cardId: string; householdId: string; teamId: string }) =>
      api<unknown>(
        `/api/cards/${encodeURIComponent(cardId)}/households/${encodeURIComponent(householdId)}/checked`,
        { method: "POST", body: { team_id: teamId }, identity },
      ),
    onSuccess: (_data, vars) => {
      void qc.invalidateQueries({ queryKey: key.households(vars.cardId, vars.teamId) });
    },
  });
}
