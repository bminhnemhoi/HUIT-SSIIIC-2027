"use client";

import { useQuery } from "@tanstack/react-query";
import { CREDIBILITY_BAND_VI, credibilityBand } from "@/lib/credibility";
import { useIdentity } from "@/lib/identity";
import { CLOSED_STATES, PRIORITY_VI } from "@/lib/vocab";
import { api } from "./client";
import { viewerKey } from "./incident-cache";
import { qk } from "./keys";
import type { IncidentView, Priority, Role, Verification } from "./types";

/** Vai được xem danh sách cần gọi lại (`callback_queue.view` ở `auth/permissions.py`). */
export const CALLBACK_QUEUE_ROLES: readonly Role[] = ["truc_xa", "chi_huy"];

/** Cờ nguồn của sự vụ, chỉ người duyệt thấy (AC-F10-14, AC-F10-19); cờ không đổi mức và không chặn tin. */
export const SOURCE_FLAG_VI: Record<string, string> = {
  dong_loat: "nhiều số mới gửi giống nhau",
  so_tung_bao_sai: "số từng báo sai",
};

/** Một dòng của `GET /api/callback-queue` (`service/center.py:callback_queue`). */
export interface CallbackQueueRow {
  incident_id: string;
  /** `null` khi người xem chưa đánh giá độc lập: máy chủ che mức. */
  priority: Priority | null;
  credibility: number | null;
  waiting_minutes: number;
  verification: Verification;
  flags: string[];
  /** Người giữ mã phiếu báo đã an toàn lúc này; phải gọi lại mới đóng được. */
  citizen_reported_safe_at: string | null;
  /** Người giữ mã phiếu bấm "Tôi vẫn còn nguy hiểm" lúc này, chưa ai liên lạc lại. Backend cũ không gửi. */
  citizen_reported_danger_at?: string | null;
}

/**
 * Ghép danh sách của máy chủ với sự vụ đang có để biết tên nơi và mã phiếu. Giữ NGUYÊN thứ tự máy chủ (mức, rồi độ tin
 * cậy thấp trước, rồi chờ lâu trước: AC-F10-20). Sự vụ vừa đóng mà lần đọc kế tiếp chưa về thì bỏ ngay khỏi danh sách.
 */
export function joinCallbackQueue(
  rows: readonly CallbackQueueRow[],
  incidents: readonly IncidentView[],
): { row: CallbackQueueRow; incident: IncidentView | null }[] {
  const byId = new Map(incidents.map((i) => [i.incident_id, i]));
  return rows
    .map((row) => ({ row, incident: byId.get(row.incident_id) ?? null }))
    .filter(({ incident }) => incident == null || !CLOSED_STATES.includes(incident.state));
}

/**
 * Dòng thứ hai của một ca: mức và độ tin cậy. Máy chủ bỏ trống CẢ HAI khi người xem còn phải tự đánh giá; chỉ thiếu mức
 * là sự vụ chưa được xếp (ví dụ đang chờ hỏi lại vị trí).
 */
export function callbackLevelText(row: Pick<CallbackQueueRow, "priority" | "credibility">): string {
  if (row.credibility == null) return "Chờ bạn đánh giá";
  const level = row.priority ? PRIORITY_VI[row.priority] : "Chưa xếp mức";
  const band = credibilityBand(row.credibility);
  return band ? `${level}, độ tin cậy ${CREDIBILITY_BAND_VI[band].toLowerCase()}` : level;
}

/** Danh sách cần gọi lại; chỉ gọi khi vai được xem, đọc lại mỗi 20 giây như các thẻ khác trong khối trái. */
export function useCallbackQueue() {
  const identity = useIdentity();
  const allowed = CALLBACK_QUEUE_ROLES.includes(identity.role);
  return useQuery({
    queryKey: [...qk.callbackQueue, ...viewerKey(identity)],
    queryFn: ({ signal }) => api<CallbackQueueRow[]>("/api/callback-queue", { identity, signal }),
    enabled: allowed,
    refetchInterval: allowed ? 20000 : false,
    retry: false,
  });
}
