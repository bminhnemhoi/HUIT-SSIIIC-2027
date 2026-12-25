"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useIdentity } from "@/lib/identity";
import { api, type Identity } from "./client";
import { viewerKey } from "./incident-cache";
import { qk } from "./keys";
import type { Priority, Role } from "./types";

/**
 * Hàng "Cần người xem" (F03 T023, T026; `specs/003-supervisor-graph/contracts/needs-review-api.md`). Đầu ra mô hình
 * không dùng được: người trực đọc tin gốc đã che số, mở sự vụ hoặc cho máy đọc lại. Mẫu theo `gd1-queries.ts`.
 */

/** Vai được xem hàng "Cần người xem" (`needs_review.read`). */
export const NEEDS_REVIEW_READ_ROLES: readonly Role[] = ["truc_xa", "chi_huy", "quan_tri"];
/** Vai được chạy lại một tin (`needs_review.rerun`). */
export const NEEDS_REVIEW_RERUN_ROLES: readonly Role[] = ["truc_xa", "chi_huy"];

export type NeedsReviewReason =
  | "sai_cau_truc"
  | "sai_nghia"
  | "het_thoi_gian"
  | "loi_mo_hinh"
  | "diem_luu_hong"
  | "chua_bat_nhan_dang"
  | "khong_nghe_ra"
  | "tin_thoai_qua_lon"
  | "khong_co_am_thanh";

/** Một mục của hàng rà soát — `service/needs_review.py:NeedsReviewService._row`. Không có số điện thoại thô. */
export interface NeedsReviewItem {
  item_id: string;
  msg_id: string;
  /** Sự vụ đã dựng từ tin, nếu có; `null` khi tin còn dở dang. */
  incident_id: string | null;
  ticket_code: string | null;
  reason: NeedsReviewReason;
  /** Lý do tiếng Việt đã kèm số lần thử lại. */
  reason_vi: string;
  /** Số lần đã thử lại (0–2). */
  attempts: number;
  /** Mức lúc đánh dấu; `null` khi người xem chưa chọn mức ở chế độ đánh giá độc lập. */
  priority_at_flag: Priority | null;
  status: "mo" | "da_chay_lai" | "da_dong";
  created_at: string;
  /** Văn bản tin đã che số điện thoại. */
  text_redacted: string;
}

/** `POST /api/needs-review/{item_id}/rerun` — `service/needs_review.py:NeedsReviewService.rerun`. */
export interface NeedsReviewRerun {
  item_id: string;
  status: "da_chay_lai";
  /** Có khi chạy lại vẫn hỏng: mục thay thế vẫn còn trong hàng. */
  new_item_id: string | null;
  incident_id: string | null;
}

/* ------------------------------------------------------------------ gọi API */

/** `GET /api/needs-review`: các mục đang mở, mới nhất trước. Cần danh tính. */
export function fetchNeedsReview(identity: Identity, signal?: AbortSignal): Promise<NeedsReviewItem[]> {
  return api<NeedsReviewItem[]>("/api/needs-review", { identity, signal });
}

/** `POST /api/needs-review/{item_id}/rerun`: chạy lại luồng tiếp nhận cho tin của mục. Cần danh tính. */
export function rerunNeedsReview(identity: Identity, itemId: string): Promise<NeedsReviewRerun> {
  return api<NeedsReviewRerun>(`/api/needs-review/${encodeURIComponent(itemId)}/rerun`, {
    method: "POST",
    identity,
  });
}

/* ------------------------------------------------------------------ hook */

/** Hàng "Cần người xem"; chỉ gọi khi vai được xem, đọc lại mỗi 20 giây như hàng rà soát hộ. */
export function useNeedsReview() {
  const identity = useIdentity();
  const allowed = NEEDS_REVIEW_READ_ROLES.includes(identity.role);
  return useQuery({
    queryKey: [...qk.needsReview, ...viewerKey(identity)],
    queryFn: ({ signal }) => fetchNeedsReview(identity, signal),
    enabled: allowed,
    refetchInterval: allowed ? 20000 : false,
    retry: false,
  });
}

/** Chạy lại một tin cần người xem; xong thì làm mới hàng này, sự vụ, hàng duyệt và nhật ký. */
export function useRerunNeedsReview() {
  const identity = useIdentity();
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ itemId }: { itemId: string }) => rerunNeedsReview(identity, itemId),
    onSettled: () =>
      Promise.all(
        [qk.needsReview, qk.incidents, ["incident"], qk.reviews, qk.ledger].map((k) =>
          qc.invalidateQueries({ queryKey: k }),
        ),
      ),
  });
}
