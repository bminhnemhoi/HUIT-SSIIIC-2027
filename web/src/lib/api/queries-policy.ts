"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useIdentity } from "@/lib/identity";
import { api } from "./client";
import { qk } from "./keys";
import type { Channel, Role } from "./types";

/** Hàng "Chờ người có thẩm quyền" (F18 US5, contracts/policy-api.md mục 3 và 4). */

export type PendingStatus = "CHO" | "DA_DUYET" | "TU_CHOI" | "HET_HAN";

/** Tin sẽ gửi người dân (F18 T063). */
export interface MessagePreview {
  kind: "GUI_TIN_DAN";
  template_id: string;
  ticket_code: string;
  channel: Channel;
  /** `false`: tin chỉ nằm ở hộp thư đi, không kênh nào đẩy tới máy người báo. */
  pushed: boolean;
  body_vi: string;
  /** Bản không dấu cho SMS: kênh chính là SMS, hoặc dự phòng khi kênh chính hỏng. */
  sms: string | null;
}

/** Thẻ sẽ gửi đối tác (F18 T063, F36). */
export interface PartnerPreview {
  kind: "GUI_DOI_TAC";
  partner_name_vi: string;
  simulated: boolean;
  card_version: number;
  fields: { name: string; label_vi: string; value_vi: string }[];
  /** Trường đang che với người xem vì chưa đánh giá độc lập (F13). */
  hidden_fields: string[];
  /** Trường mà dữ liệu sự vụ hiện nay đã khác thẻ: máy chủ sẽ không cho duyệt. */
  data_drift: string[];
}

export interface PendingAction {
  action_id: string;
  /** `XUAT_BAO_CAO`, `GUI_TIN_DAN`, `GUI_DOI_TAC`; loại mới của máy chủ vẫn hiện được bằng câu chung. */
  action: string;
  incident_id: string | null;
  /** `<loại>:<mã người>`, ví dụ `human:truc-xa-demo`. */
  requested_by: string;
  requested_at: string;
  expires_at: string | null;
  rules: { rule_id: string; reason_vi: string }[];
  status: PendingStatus;
  /** Nội dung sẽ gửi nếu duyệt; `null` khi mục đã quyết, người xem không có quyền, hoặc loại việc không có bản xem. */
  preview?: MessagePreview | PartnerPreview | null;
  decided_by: string | null;
  decided_at: string | null;
  note: string | null;
}

/** `policy.decide`: chỉ người chỉ huy; máy chủ vẫn là nơi từ chối. */
export const POLICY_DECIDER_ROLES: readonly Role[] = ["chi_huy"];

export function usePolicyPending(enabled = true) {
  const identity = useIdentity();
  return useQuery({
    queryKey: [...qk.policyPending, identity.role, identity.actorId],
    queryFn: ({ signal }) => api<PendingAction[]>("/api/policy/pending", { signal, identity }),
    // Mục hết hạn theo giờ, không theo sự kiện nào: đọc lại đều để không mời duyệt một việc đã hết hạn.
    refetchInterval: 30_000,
    enabled,
  });
}

/** Số việc đang chờ chính người này quyết; vai không được quyết thì luôn là 0. */
export function usePolicyWaiting(): number {
  const decider = POLICY_DECIDER_ROLES.includes(useIdentity().role);
  const q = usePolicyPending(decider);
  return decider ? (q.data ?? []).filter((p) => p.status === "CHO").length : 0;
}

export function useDecidePending() {
  const identity = useIdentity();
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ id, approve, note }: { id: string; approve: boolean; note: string }) =>
      api<PendingAction>(`/api/policy/pending/${encodeURIComponent(id)}/decision`, {
        method: "POST",
        body: { approve, note },
        identity,
      }),
    onSettled: () =>
      Promise.all([qk.policyPending, qk.ledger, qk.outbox].map((queryKey) => qc.invalidateQueries({ queryKey }))),
  });
}

/** Tệp do một việc đã duyệt phát hành (bản tin CAP): đúng bản người chỉ huy đã duyệt. */
export function usePendingDocument() {
  const identity = useIdentity();
  return useMutation({
    mutationFn: (id: string) => api<string>(`/api/policy/pending/${encodeURIComponent(id)}/result`, { identity }),
  });
}
