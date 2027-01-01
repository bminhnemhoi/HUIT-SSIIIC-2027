import type { NeedsReviewItem, NeedsReviewReason } from "@/lib/api/needs-review-queries";

/**
 * Lọc hàng "Cần người xem" theo lý do (F03 T023, AC-F03-13). Danh sách đọc về đã là mọi tin đang mở, nên lọc ngay trên
 * trình duyệt: đổi lý do không phải chờ, và số đếm từng lý do luôn khớp danh sách đang hiện.
 */
export const REASON_SHORT_VI: Record<NeedsReviewReason, string> = {
  sai_cau_truc: "Mô hình trả sai cấu trúc",
  sai_nghia: "Mô hình tự mâu thuẫn",
  het_thoi_gian: "Mô hình không trả lời kịp",
  loi_mo_hinh: "Mô hình từ chối đọc",
  diem_luu_hong: "Hệ thống dừng đột ngột",
  chua_bat_nhan_dang: "Tin thoại, chưa bật nhận dạng",
  khong_nghe_ra: "Tin thoại không nghe ra",
  tin_thoai_qua_lon: "Tin thoại quá lớn",
  khong_co_am_thanh: "Tin thoại không có âm thanh",
};

export interface ReasonOption {
  reason: NeedsReviewReason;
  label: string;
  count: number;
}

/** Chỉ những lý do đang có tin, nhiều tin đứng trước. Lý do lạ (backend mới hơn) vẫn lọc được, hiện câu chung. */
export function reasonOptions(items: readonly NeedsReviewItem[]): ReasonOption[] {
  const counts = new Map<NeedsReviewReason, number>();
  for (const it of items) counts.set(it.reason, (counts.get(it.reason) ?? 0) + 1);
  return [...counts]
    .map(([reason, count]) => ({ reason, label: REASON_SHORT_VI[reason] ?? "Lý do khác", count }))
    .sort((a, b) => b.count - a.count || a.label.localeCompare(b.label, "vi"));
}

/** Lý do đang chọn mà hết tin (vừa đọc lại xong) thì hiện lại mọi tin, không để người trực nhìn danh sách rỗng giả. */
export function filterByReason(items: readonly NeedsReviewItem[], reason: string): NeedsReviewItem[] {
  const picked = items.filter((it) => it.reason === reason);
  return picked.length > 0 ? picked : [...items];
}
