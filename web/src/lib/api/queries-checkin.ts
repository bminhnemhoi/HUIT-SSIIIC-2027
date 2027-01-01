"use client";

/** Gọi và hook cho đợt điểm danh an toàn (F32 T044, `specs/032-safety-check-in/contracts/checkin-api.md`). */
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useIdentity } from "@/lib/identity";
import { api } from "./client";
import { qk } from "./keys";
import type { components } from "./schema";
import type { Role } from "./types";

type Schemas = components["schemas"];

export type CheckInRound = Schemas["CheckInRound"];
export type CheckInPreview = Schemas["CheckInPreview"];
export type CheckInArea = Schemas["CheckInArea"];
export type CheckInDraft = Schemas["DraftIn"];

/** Bốn trạng thái gửi và năm kết quả; năm kết quả chỉ tính trên tin đã gửi. */
export type CheckInCounts = Record<
  "da_gui" | "chua_gui_duoc" | "cho_gui" | "da_huy" | "on" | "can_giup" | "da_so_tan" | "tra_loi_khac" | "chua_tra_loi",
  number
>;

/** Số hộ trong vùng không được nhắn, theo lý do; chốt lúc duyệt, không nằm trong `counts`. */
export type CheckInExcluded = Record<"shared_contact" | "no_contact" | "open_incident" | "other_round", number>;

/** `service.py:_detail` (máy chủ trả dict nên OpenAPI không có kiểu). */
export interface CheckInDetail {
  round: CheckInRound;
  status_vi: string;
  deadline_at: string | null;
  /** Bộ giả lập trả lời đã bật cho đợt này. */
  simulator_on: boolean;
  /** Đang vận hành thật thì `false`: hộ giả không được đẩy sự vụ giả vào hàng cứu nạn. */
  simulator_allowed: boolean;
  counts: CheckInCounts;
  excluded: CheckInExcluded;
}

/** `service.py:summary`: chỉ mã hộ, mã sự vụ, số đếm và mã băm nhật ký. */
export interface CheckInSummary {
  round_id: string;
  counts: CheckInCounts;
  can_giup: { household_id: string; incident_id: string | null }[];
  no_reply: string[];
  other_reply: string[];
  late: string[];
  not_delivered: string[];
  shared_contact: string[];
  no_contact: string[];
  open_incident: string[];
  other_round: string[];
  approval_hash: string | null;
  close_hash: string | null;
}

/** Vai xem, soạn được đợt điểm danh (`checkin.view`, `checkin.draft`). Duyệt, hủy, đóng: chỉ người chỉ huy. */
export const CHECKIN_ROLES: readonly Role[] = ["truc_xa", "chi_huy"];

const roundPath = (id: string) => `/api/checkins/${encodeURIComponent(id)}`;

export function useCheckInRounds(enabled = true) {
  const identity = useIdentity();
  return useQuery({
    queryKey: [...qk.checkins, "list", identity.actorId, identity.role],
    queryFn: ({ signal }) => api<CheckInDetail[]>("/api/checkins", { identity, signal }),
    enabled,
    // Số đếm đi theo sự kiện `checkin`; nhịp này chỉ để phòng khi luồng đứt.
    refetchInterval: 15_000,
  });
}

export function useCheckInAreas() {
  const identity = useIdentity();
  return useQuery({
    queryKey: [...qk.checkins, "areas", identity.actorId, identity.role],
    queryFn: ({ signal }) => api<CheckInArea[]>("/api/checkins/areas", { identity, signal }),
  });
}

export function useCheckInPreview(roundId: string) {
  const identity = useIdentity();
  return useQuery({
    queryKey: [...qk.checkins, "preview", roundId, identity.actorId, identity.role],
    queryFn: ({ signal }) => api<CheckInPreview>(`${roundPath(roundId)}/preview`, { identity, signal }),
  });
}

export function useCheckInSummary(roundId: string) {
  const identity = useIdentity();
  return useQuery({
    queryKey: [...qk.checkins, "summary", roundId, identity.actorId, identity.role],
    queryFn: ({ signal }) => api<CheckInSummary>(`${roundPath(roundId)}/summary`, { identity, signal }),
  });
}

export function useDraftCheckIn() {
  const identity = useIdentity();
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (body: CheckInDraft) => api<CheckInRound>("/api/checkins", { method: "POST", body, identity }),
    onSettled: () => qc.invalidateQueries({ queryKey: qk.checkins }),
  });
}

/** Bốn lệnh trên một đợt đã có. Lỗi giữ ở nơi gọi để hiện ngay cạnh nút. */
export function useCheckInCommand(roundId: string) {
  const identity = useIdentity();
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ command, body }: { command: ":approve" | ":cancel" | ":close" | "/simulator"; body?: unknown }) =>
      api<unknown>(`${roundPath(roundId)}${command}`, { method: "POST", body: body ?? {}, identity }),
    onSettled: () => qc.invalidateQueries({ queryKey: qk.checkins }),
  });
}
