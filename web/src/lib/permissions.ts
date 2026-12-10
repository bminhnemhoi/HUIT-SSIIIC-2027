import type { Role } from "@/lib/api/types";

/**
 * Vai được thấy và dùng thẻ "Đổi mức", "Duyệt" ở bàn trực (F13 T013, tiêu chí F13 US1).
 * Chỉ là phần hiển thị: backend vẫn tự kiểm quyền qua lá chắn chính sách với header danh tính.
 */
export const PRIORITY_DECIDER_ROLES: ReadonlySet<Role> = new Set<Role>(["truc_xa", "chi_huy"]);

export function canDecidePriority(role: Role | string | null | undefined): boolean {
  return role != null && PRIORITY_DECIDER_ROLES.has(role as Role);
}

/** Lời nhắc dưới ô lý do của "Đổi mức" và "Duyệt": lý do vào nhật ký nên không được chứa dữ liệu cá nhân. */
export const REASON_PII_HINT = "Không ghi họ tên, số điện thoại";

export type ActionTab = "duyet" | "goi-lai" | "ghim" | "doi-muc";

/** Thẻ mở được với vai hiện tại; thẻ đang chọn bị ẩn (đổi vai giữa chừng) thì về thẻ mặc định. */
export function visibleTab(
  wanted: ActionTab,
  opts: { role: Role | string; pendingReview: boolean; noLocation: boolean },
): ActionTab {
  const decider = canDecidePriority(opts.role);
  const ok =
    wanted === "goi-lai" ||
    wanted === "ghim" ||
    (wanted === "doi-muc" && decider) ||
    (wanted === "duyet" && decider && opts.pendingReview);
  if (ok) return wanted;
  return opts.noLocation ? "ghim" : "goi-lai";
}
