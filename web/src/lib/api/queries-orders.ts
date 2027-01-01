"use client";

import { useMutation, useQueries, useQuery, useQueryClient } from "@tanstack/react-query";
import { useIdentity } from "@/lib/identity";
import { api } from "./client";
import { qk } from "./keys";
import type { ContactReveal, IncidentDetail, LedgerEntry, Role, TaskCard, TeamContactResult } from "./types";

/** Lệnh đã giao: thẻ của đội, thu hồi lệnh, ghi kết quả gọi đội (F15, F01 T058, F29 AC-F29-15). */

/** `incident.recall`: chỉ người chỉ huy. */
export const RECALL_ROLES: readonly Role[] = ["chi_huy"];
/** `team.contact` và số người báo trên thẻ (`card.contact`, khi không qua đăng nhập): bàn trực. */
export const DESK_ROLES: readonly Role[] = ["truc_xa", "chi_huy"];

function cardsQuery(teamId: string, identity: ReturnType<typeof useIdentity>) {
  return {
    queryKey: [...qk.teamCards, teamId, identity.role, identity.actorId],
    // Kèm thẻ vừa thu hồi trong 24 giờ: đội phải biết lệnh nào không còn hiệu lực.
    queryFn: ({ signal }: { signal: AbortSignal }) =>
      api<TaskCard[]>(`/api/teams/${encodeURIComponent(teamId)}/cards?include_revoked=true`, { signal, identity }),
    refetchInterval: 30_000,
  };
}

/** Thẻ của một đội, mới nhất trước. */
export function useTeamCards(teamId: string) {
  const identity = useIdentity();
  return useQuery({ ...cardsQuery(teamId, identity), enabled: teamId !== "" });
}

/** Thẻ của mọi đội cho bàn trực. `unread`: đội mà lần đọc nào cũng lỗi, màn hình phải nói là chưa biết. */
export function useAllCards(teamIds: readonly string[]): { cards: TaskCard[]; unread: string[] } {
  const identity = useIdentity();
  const desk = DESK_ROLES.includes(identity.role);
  return useQueries({
    queries: desk ? teamIds.map((id) => cardsQuery(id, identity)) : [],
    combine: (results) => ({
      cards: results.flatMap((r) => r.data ?? []),
      unread: teamIds.filter((_, i) => results[i]?.isError && !results[i].data),
    }),
  });
}

/**
 * Số của người báo trên một thẻ. Mỗi lần gọi là một bản ghi `CONTACT:XEM`, nên chỉ gọi khi người dùng bấm và không giữ
 * trong bộ đệm.
 */
export function useRevealContact() {
  const identity = useIdentity();
  return useMutation({
    mutationFn: (cardId: string) => api<ContactReveal>(`/api/cards/${encodeURIComponent(cardId)}/contact`, { identity }),
    gcTime: 0,
  });
}

function useAfterOrderChange() {
  const qc = useQueryClient();
  return () =>
    Promise.all(
      [qk.incidents, ["incident"], qk.teams, qk.teamCards, qk.plans, qk.ledger, qk.outbox].map((queryKey) =>
        qc.invalidateQueries({ queryKey }),
      ),
    );
}

export function useRecallOrder() {
  const identity = useIdentity();
  const onSettled = useAfterOrderChange();
  return useMutation({
    /** `teamId` là đội đang hiện trên màn hình: sự vụ đã sang đội khác thì máy chủ từ chối, không rút nhầm lệnh mới. */
    mutationFn: ({ incidentId, teamId, reason }: { incidentId: string; teamId: string; reason: string }) =>
      api<IncidentDetail>(`/api/incidents/${encodeURIComponent(incidentId)}/recall`, {
        method: "POST",
        body: { reason, team_id: teamId },
        identity,
      }),
    onSettled,
  });
}

export function useTeamContact() {
  const identity = useIdentity();
  const onSettled = useAfterOrderChange();
  return useMutation({
    mutationFn: ({ teamId, result }: { teamId: string; result: TeamContactResult }) =>
      api<{ alerts_closed: number }>(`/api/teams/${encodeURIComponent(teamId)}/contact`, {
        method: "POST",
        body: { result },
        identity,
      }),
    onSettled,
  });
}

/** Nhật ký của một sự vụ: lời đội ghi khi báo không tiếp cận được chỉ nằm ở đây. */
export function useIncidentLedger(incidentId: string) {
  const identity = useIdentity();
  return useQuery({
    queryKey: [...qk.ledger, "incident", incidentId, identity.role, identity.actorId],
    queryFn: ({ signal }) =>
      api<LedgerEntry[]>(`/api/ledger?incident_id=${encodeURIComponent(incidentId)}&limit=5000`, { signal, identity }),
  });
}

export interface ClosureFeature {
  properties: { closure_id: string; kind: string; captured_at: string | null };
  geometry: { coordinates: [number, number][][] };
}

/** Lớp chặn đường đang dùng. Chỉ đọc: vẽ và lưu vùng chặn nằm ở Bàn trực. */
export function useClosures(enabled: boolean) {
  return useQuery({
    queryKey: ["closures"],
    queryFn: ({ signal }) => api<{ features: ClosureFeature[] }>("/api/reference/closures", { signal }),
    enabled,
  });
}
