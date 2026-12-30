"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { api, useSessionCookies } from "./client";
import type { LedgerEntry } from "./types";
import { useFieldSession, useIdentity } from "@/lib/identity";
import type { components } from "./schema";
import type { IncidentView } from "./types";

export type TeamCard = components["schemas"]["TaskCard"];
export type FieldSession = components["schemas"]["SessionOut"];
export type Contact = components["schemas"]["ContactReveal"];

export function activeCardFor(cards: TeamCard[], incident: IncidentView) {
  if (incident.state !== "ASSIGNED" && incident.state !== "EN_ROUTE") return;
  return cards.find((card) => card.status === "hieu_luc" && card.incident_id === incident.incident_id &&
    card.team_id === incident.assigned_team_id);
}

const changes: Record<string, string> = {
  lat: "tọa độ", lon: "tọa độ", plus_code: "Plus Code", people_count: "số người", vulnerable: "nhóm dễ tổn thương",
  address_new: "địa chỉ mới", address_old: "địa chỉ cũ", place_note_vi: "lưu ý vị trí", hazards: "nguy hiểm",
  priority: "mức ưu tiên", route_ref: "tuyến", eta_minutes: "giờ đến", mode: "phương tiện",
};

export function cardChangesVi(card: TeamCard) {
  return [...new Set((card.changed_fields ?? []).map((field) => changes[field]).filter(Boolean))].join(", ");
}

export function cardPositionVi({ lat, lon }: TeamCard) {
  return lat == null || lon == null ? "chưa có tọa độ" : `${lat.toFixed(5)}, ${lon.toFixed(5)}`;
}

export function channelWarningVi(card: TeamCard) {
  return card.channel_delivered === false ? "Đội chưa nhận qua kênh nhắn tin" : "";
}

export function canRevealContact(card: TeamCard, session?: FieldSession, now = Date.now()) {
  return card.has_contact && card.status === "hieu_luc" && session?.role === "doi_truong" &&
    session.team_id === card.team_id && Date.parse(session.expires_at) > now;
}

export function contactUntil(card: TeamCard, session: FieldSession, contact: Contact, now = Date.now()) {
  if (contact.card_id !== card.card_id || !canRevealContact(card, session, now)) return null;
  const until = Math.min(Date.parse(contact.valid_until), Date.parse(session.expires_at));
  return until > now ? until : null;
}

export function useTeamCards(teamId: string) {
  const identity = useIdentity();
  const session = useFieldSession();
  const viewer = useSessionCookies ? session.data?.user_id : identity.actorId;
  return useQuery({
    queryKey: ["field", "cards", teamId, viewer, useSessionCookies ? session.data?.role : identity.role],
    queryFn: ({ signal }) => api<TeamCard[]>(`/api/teams/${encodeURIComponent(teamId)}/cards`, { identity, signal }),
    enabled: Boolean(teamId && viewer && (!useSessionCookies || session.isSuccess)),
    retry: false,
    refetchInterval: 5000,
  });
}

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
  households: (cardId: string, teamId: string) => ["field", "households", cardId, teamId] as const,
};

/** Hộ trong phạm vi thẻ. Máy chủ chỉ trả cho đội trưởng của đúng đội cầm thẻ; lỗi hiện nguyên câu của máy chủ. */
export function useCardHouseholds(cardId: string | null, teamId: string) {
  const identity = useIdentity();
  const session = useFieldSession();
  const viewer = useSessionCookies ? session.data?.user_id : identity.actorId;
  const role = useSessionCookies ? session.data?.role : identity.role;
  return useQuery({
    queryKey: [...key.households(cardId ?? "", teamId), role, viewer],
    queryFn: async ({ signal }) => {
      const rows = await api<unknown[]>(
        `/api/cards/${encodeURIComponent(cardId ?? "")}/households?team_id=${encodeURIComponent(teamId)}`,
        { signal, identity },
      );
      return rows.map(parseCardHousehold).filter((row): row is CardHousehold => row !== null);
    },
    enabled: Boolean(cardId && teamId && viewer && (!useSessionCookies || session.isSuccess)),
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
