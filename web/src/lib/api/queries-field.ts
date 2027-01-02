"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { api } from "./client";
import { useIdentity } from "@/lib/identity";

/** Màn Đội (F15 T029): hộ trong phạm vi thẻ nhiệm vụ và dấu "Đã kiểm tra". Thẻ đọc ở `queries-orders.ts`. */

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

const key = {
  households: (cardId: string, teamId: string) => ["field", "households", cardId, teamId] as const,
};

/** Hộ trong phạm vi thẻ. Máy chủ chỉ trả cho đội trưởng của đúng đội cầm thẻ; lỗi hiện nguyên câu của máy chủ. */
export function useCardHouseholds(cardId: string, teamId: string) {
  const identity = useIdentity();
  return useQuery({
    queryKey: key.households(cardId, teamId),
    queryFn: async ({ signal }) => {
      const rows = await api<unknown[]>(
        `/api/cards/${encodeURIComponent(cardId)}/households?team_id=${encodeURIComponent(teamId)}`,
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
    // Chờ đọc lại xong: nút của hộ vừa ghi không mở lại trong lúc danh sách còn cũ.
    onSuccess: (_data, vars) => qc.invalidateQueries({ queryKey: key.households(vars.cardId, vars.teamId) }),
  });
}
