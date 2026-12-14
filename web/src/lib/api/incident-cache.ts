/**
 * Khóa truy vấn theo người xem và cách gộp sự kiện SSE vào hàng đợi.
 *
 * Backend che đề xuất của máy theo từng người ở chế độ đánh giá độc lập, nên hàng đợi phải đọc theo danh tính.
 * SSE phát chung cho mọi người xem nên luôn ở dạng che; gộp nó vào bộ đệm của một người không được đè bản mà người
 * đó vừa mở ra sau khi tự đánh giá — lần đọc lại ngay sau đó sẽ đưa bản đúng.
 *
 * Thuần TypeScript, không import React: kiểm thử node gọi được.
 */
import type { Identity } from "./client";
import type { IncidentView } from "./types";

/** Đuôi khóa truy vấn: đổi vai là đổi khóa, nên không hiện bản đọc của người trước. */
export function viewerKey(identity: Identity) {
  return [identity.role, identity.actorId] as const;
}

/** Gộp một `incident.upserted` vào hàng đợi đã có. `old` undefined nghĩa là người này chưa đọc hàng đợi. */
export function mergeIncident(
  old: IncidentView[] | undefined,
  view: IncidentView,
): IncidentView[] | undefined {
  if (!old) return undefined;
  const i = old.findIndex((x) => x.incident_id === view.incident_id);
  if (i < 0) return [...old, view];
  // SSE luôn che (không có danh tính người xem): giữ nguyên bản người này đã được xem, không đè bằng bản che.
  if (view.blind_pending === true && old[i].blind_pending !== true) return old;
  const next = old.slice();
  next[i] = view;
  return next;
}
