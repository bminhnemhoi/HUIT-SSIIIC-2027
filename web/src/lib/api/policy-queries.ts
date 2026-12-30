"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useIdentity } from "@/lib/identity";
import { api } from "./client";
import { viewerKey } from "./incident-cache";
import { qk } from "./keys";
import type { Channel, Role } from "./types";

/**
 * Hàng "Chờ người có thẩm quyền" (F18 T045; `specs/018-policy-guardian/contracts/policy-api.md` mục 3). Hành động cổng
 * chính sách trả `HOI_NGUOI` nằm chờ ở đây; mọi vai xem được, chỉ người chỉ huy quyết.
 */

/** Vai được duyệt hoặc từ chối (`policy.decide`). */
export const POLICY_DECIDE_ROLES: readonly Role[] = ["chi_huy"];

export type PendingStatus = "CHO" | "DA_DUYET" | "TU_CHOI" | "HET_HAN";

export interface PendingRule {
  rule_id: string;
  verdict: string;
  reason_vi: string;
}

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

/** Một mục của `GET /api/policy/pending` — `api/main.py:_pending_view`. */
export interface PendingAction {
  action_id: string;
  /** Loại hành động của cổng, ví dụ `XUAT_BAO_CAO`, `GUI_TIN_DAN`, `GUI_DOI_TAC`. */
  action: string;
  incident_id: string | null;
  /** Dạng `human:<mã>` hoặc `system:<mã>`. */
  requested_by: string;
  requested_at: string;
  expires_at: string | null;
  rules: PendingRule[];
  status: PendingStatus;
  decided_by: string | null;
  decided_at: string | null;
  note: string | null;
  /** Nội dung sẽ gửi nếu duyệt; `null` khi mục đã quyết, người xem không có quyền, hoặc loại việc không có bản xem. */
  preview?: MessagePreview | PartnerPreview | null;
}

/** Hàng chờ, cũ trước mới sau. Luồng sự kiện báo khi có thay đổi; vẫn đọc lại mỗi 20 giây vì mục có thể tự hết hạn. */
export function usePolicyPending() {
  const identity = useIdentity();
  return useQuery({
    queryKey: [...qk.policyPending, ...viewerKey(identity)],
    queryFn: ({ signal }) => api<PendingAction[]>("/api/policy/pending", { identity, signal }),
    refetchInterval: 20000,
    retry: false,
  });
}

/** Duyệt hoặc từ chối một mục. Duyệt thì máy chủ chạy hành động ngay, đúng một lần. */
export function useDecidePending() {
  const identity = useIdentity();
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ actionId, approve, note }: { actionId: string; approve: boolean; note: string }) =>
      api<PendingAction>(`/api/policy/pending/${encodeURIComponent(actionId)}/decision`, {
        method: "POST",
        body: { approve, note },
        identity,
      }),
    onSettled: () =>
      Promise.all([qk.policyPending, qk.ledger, qk.outbox].map((k) => qc.invalidateQueries({ queryKey: k }))),
  });
}
