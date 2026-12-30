import type { PendingAction, PendingStatus } from "@/lib/api/policy-queries";
import { minutesBetween } from "@/lib/format";

/** Quyết định vừa có còn hiện cho người yêu cầu trong bấy nhiêu phút, rồi tự ẩn khỏi bàn trực. */
export const DECIDED_VISIBLE_MIN = 30;

const ACTION_VI: Record<string, string> = {
  XUAT_BAO_CAO: "Xuất bản tin cảnh báo CAP 1.2",
  GUI_TIN_DAN: "Gửi tin cho người dân",
  GUI_DOI_TAC: "Gửi thẻ sự vụ cho đối tác",
};

export const PENDING_STATUS_VI: Record<PendingStatus, string> = {
  CHO: "Đang chờ người chỉ huy",
  DA_DUYET: "Người chỉ huy đã duyệt",
  TU_CHOI: "Người chỉ huy từ chối",
  HET_HAN: "Đã hết hạn, chưa ai quyết",
};

/** Loại hành động lạ thì hiện nguyên mã, không đoán nghĩa. */
export const pendingActionVi = (action: string): string => ACTION_VI[action] ?? action;

const NEEDS_PREVIEW = new Set(["GUI_TIN_DAN", "GUI_DOI_TAC"]);

/** Vì sao chưa duyệt được: người chỉ huy phải đọc đủ nội dung sẽ gửi (F18 T063). `null` khi duyệt được. */
export function approveBlockedVi(p: PendingAction): string | null {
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

/** `human:truc-xa-demo` → `truc-xa-demo`. */
export const requesterName = (by: string): string => by.slice(by.indexOf(":") + 1);

/**
 * Mục hiện ở bàn trực. Người quyết được chỉ thấy mục còn chờ. Vai khác thấy mục còn chờ và quyết định mới có của chính
 * mình, để người yêu cầu biết kết quả.
 */
export function visiblePending(
  items: readonly PendingAction[],
  { canDecide, actorId, now }: { canDecide: boolean; actorId: string; now?: string },
): PendingAction[] {
  return items.filter((p) => {
    if (p.status === "CHO") return true;
    if (canDecide || p.requested_by !== `human:${actorId}` || !p.decided_at) return false;
    const age = minutesBetween(p.decided_at, now);
    return age === null || age <= DECIDED_VISIBLE_MIN;
  });
}
