import type { PendingAction } from "@/lib/api/queries-policy";

const NEEDS_PREVIEW = new Set(["GUI_TIN_DAN", "GUI_DOI_TAC"]);

/** Vì sao chưa duyệt được: người chỉ huy phải đọc đủ nội dung sẽ gửi (F18 T063). `null` khi duyệt được. */
export function approveBlockedVi(p: Pick<PendingAction, "action" | "preview">): string | null {
  if (!NEEDS_PREVIEW.has(p.action)) return null;
  if (!p.preview) return "Chưa đọc được nội dung sẽ gửi nên chưa duyệt được.";
  if (p.preview.kind !== "GUI_DOI_TAC") return null;
  if (p.preview.hidden_fields.length > 0) {
    return "Mức đang che vì bạn chưa đánh giá độc lập. Mở sự vụ để đánh giá trước khi duyệt.";
  }
  if (p.preview.data_drift.length > 0) {
    return "Dữ liệu sự vụ đã đổi sau khi đề xuất. Từ chối thẻ này rồi đề xuất lại.";
  }
  return null;
}
