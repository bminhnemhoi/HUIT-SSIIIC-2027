import type { Role } from "@/lib/api/types";

/**
 * Vai được thao tác trên một sự vụ ở bàn trực: "Duyệt", "Đổi mức", "Gọi lại", "Ghim vị trí" (F13 T013, ma trận F26).
 * Chỉ là phần hiển thị, không phải kiểm quyền. Phía máy chủ đã chặn riêng (AC-F13-08 vế 2, AC-F18-07): `/review`,
 * `/priority`, `/callback`, `/location`, `/dispatch/propose` chỉ nhận hai vai này, vai khác nhận 403 (backend #61).
 */
export const PRIORITY_DECIDER_ROLES: ReadonlySet<Role> = new Set<Role>(["truc_xa", "chi_huy"]);

export function canDecidePriority(role: Role | string | null | undefined): boolean {
  return role != null && PRIORITY_DECIDER_ROLES.has(role as Role);
}

/**
 * Vai được nghe âm thanh gốc của tin thoại (F20 AC-F20-09, contracts/voice-intake-api.md mục 2):
 * chỉ `truc_xa` và `chi_huy`; `doi_truong` và `quan_tri` bị máy chủ từ chối 403.
 */
export const AUDIO_PLAYBACK_ROLES: ReadonlySet<Role> = new Set<Role>(["truc_xa", "chi_huy"]);

export function canListenAudio(role: Role | string | null | undefined): boolean {
  return role != null && AUDIO_PLAYBACK_ROLES.has(role as Role);
}

/** Lời nhắc dưới ô lý do của "Đổi mức" và "Duyệt": lý do vào nhật ký nên không được chứa dữ liệu cá nhân. */
export const REASON_PII_HINT = "Không ghi họ tên, số điện thoại";

/**
 * Bốn thẻ chính ("duyet", "goi-lai", "ghim", "doi-muc") và năm thao tác ít dùng gom vào nút "⋯" ("sua", "tach", "gop",
 * "chuyen", "tra-ve"). Thao tác trong menu còn phụ thuộc trạng thái sự vụ (xem `incident-actions.tsx`).
 */
export type ActionTab = "duyet" | "goi-lai" | "ghim" | "doi-muc" | "sua" | "chuyen" | "tra-ve" | "tach" | "gop";

/**
 * Thẻ mở được với vai hiện tại; thẻ đang chọn không dùng được (sự vụ không chờ duyệt) thì về thẻ mặc định.
 * Vai ngoài `truc_xa`, `chi_huy` (kể cả `doi_truong`, `quan_tri`) không có thẻ nào: trả null để hiện chế độ chỉ xem.
 * Năm thao tác trong menu "⋯" ("sua", "tach", "gop", "chuyen", "tra-ve") theo cùng luật; điều kiện riêng của từng mục
 * (vai, trạng thái ESCALATED, số tin, sự vụ đã đóng) nằm ở `incident-actions.tsx` vì còn phụ thuộc sự vụ.
 * `blindPending` (F13 T030): chế độ đánh giá độc lập đang chờ người trực chọn mức; máy chưa hiện đề xuất nên chưa mở
 * được "Duyệt" và "Đổi mức". "Gọi lại" và "Ghim vị trí" vẫn mở được.
 */
export function visibleTab(
  wanted: ActionTab,
  opts: { role: Role | string; pendingReview: boolean; noLocation: boolean; blindPending?: boolean },
): ActionTab | null {
  if (!canDecidePriority(opts.role)) return null;
  if (opts.blindPending && (wanted === "duyet" || wanted === "doi-muc")) return null;
  if (wanted !== "duyet" || opts.pendingReview) return wanted;
  return opts.noLocation ? "ghim" : "goi-lai";
}
