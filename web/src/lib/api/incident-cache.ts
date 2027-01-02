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

const PRIORITY_RANK: Record<string, number> = { P1: 0, CHO_NGUOI_DUYET: 1, P2: 2, P3: 3 };

function priorityRank(priority: IncidentView["priority"]): number {
  return priority == null ? 4 : (PRIORITY_RANK[priority] ?? 4);
}

/**
 * Thứ tự hàng đợi, phải giống máy chủ: `triage/scoring.py:sort_key` (P1, CHO_NGUOI_DUYET, P2, P3; cùng bậc thì
 * urgency giảm dần, không có mức thì 4) và `service/blind.py:order` (nhóm còn chờ người đánh giá đứng đầu, theo
 * giờ báo tăng dần). Bằng nhau thì trả 0: Array.prototype.sort ổn định nên thứ tự đang có được giữ nguyên.
 */
export function compareQueue(
  a: Pick<IncidentView, "priority" | "urgency" | "first_reported_at" | "blind_pending">,
  b: Pick<IncidentView, "priority" | "urgency" | "first_reported_at" | "blind_pending">,
): number {
  const aWaiting = a.blind_pending === true;
  const bWaiting = b.blind_pending === true;
  if (aWaiting !== bWaiting) return aWaiting ? -1 : 1;
  if (aWaiting) return a.first_reported_at.localeCompare(b.first_reported_at);
  const byPriority = priorityRank(a.priority) - priorityRank(b.priority);
  if (byPriority !== 0) return byPriority;
  return (b.urgency ?? 0) - (a.urgency ?? 0);
}

/**
 * Gộp một `incident.upserted` vào hàng đợi đã có. `old` undefined nghĩa là người này chưa đọc hàng đợi.
 * Thêm mới hay thay dòng cũ đều trả mảng MỚI đã sắp bằng `compareQueue`, để sự kiện SSE hiện đúng thứ tự ngay
 * (F12 T023) thay vì chờ lần đọc lại. Mảng `old` không bị sửa tại chỗ.
 */
export function mergeIncident(
  old: IncidentView[] | undefined,
  view: IncidentView,
): IncidentView[] | undefined {
  if (!old) return undefined;
  const i = old.findIndex((x) => x.incident_id === view.incident_id);
  if (i < 0) return [...old, view].sort(compareQueue);
  // SSE luôn che (không có danh tính người xem): giữ nguyên bản người này đã được xem, không đè bằng bản che.
  if (view.blind_pending === true && old[i].blind_pending !== true) return old;
  const next = old.slice();
  // Dòng SSE không mang hai số đếm ảnh (tính lúc đọc hàng đợi): giữ số cũ tới lần đọc sau.
  next[i] = {
    ...view,
    image_count: view.image_count ?? old[i].image_count,
    open_image_flags: view.open_image_flags ?? old[i].open_image_flags,
  };
  return next.sort(compareQueue);
}

/** Cập nhật SSE tới trong lúc từng lượt đọc danh sách còn chờ máy chủ. */
const waitingReads = new Set<IncidentView[]>();

/** Luồng SSE gọi mỗi khi có cập nhật sự vụ, cùng lúc ghi vào bộ đệm. */
export function noteLiveIncidents(views: IncidentView[]): void {
  for (const live of waitingReads) live.push(...views);
}

/**
 * Đọc danh sách sự vụ rồi gộp lại các cập nhật tới trong lúc chờ. Thiếu bước này thì danh sách máy chủ chốt TRƯỚC khi sự
 * vụ tới sẽ ghi đè bộ đệm, và sự vụ mới biến khỏi hàng đợi cho tới lượt đọc sau (20 giây).
 */
export async function readIncidents(fetchList: () => Promise<IncidentView[]>): Promise<IncidentView[]> {
  const live: IncidentView[] = [];
  waitingReads.add(live);
  try {
    const rows = await fetchList();
    return live.reduce((all, view) => mergeIncident(all, view) ?? all, rows);
  } finally {
    waitingReads.delete(live);
  }
}
