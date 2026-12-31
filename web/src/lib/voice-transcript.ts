import type { IncidentDetail, IncidentRequest, RereadField, RereadFlag, RereadReason, Role } from "@/lib/api/types";
import { canListenAudio } from "@/lib/permissions";
import { AUDIO_UI_VI, CALLBACK_QUESTIONS_VI, REREAD_FIELD_VI, REREAD_REASON_VI } from "@/lib/vocab";

export type AudioPlaybackState =
  | { kind: "allowed" }
  | { kind: "purged"; message: string }
  | { kind: "denied"; message: string };

/** Định dạng mốc thời gian của một đoạn phiên âm thành `m:ss` (không âm). */
export function formatSegmentTime(seconds: number): string {
  const safe = Number.isFinite(seconds) && seconds > 0 ? Math.floor(seconds) : 0;
  const mins = Math.floor(safe / 60);
  const secs = safe % 60;
  return `${mins}:${String(secs).padStart(2, "0")}`;
}

/** Định dạng độ tin cậy (0..1) thành phần trăm nguyên `0%`..`100%`. */
export function formatConfidencePct(confidence: number): string {
  const clamped = Number.isFinite(confidence) ? Math.min(1, Math.max(0, confidence)) : 0;
  return `${Math.round(clamped * 100)}%`;
}

/**
 * Quyết định hiển thị trình nghe âm thanh gốc theo vai và trạng thái kho âm thanh (F20 T024).
 * Vai không có quyền (`doi_truong`, `quan_tri`) luôn thấy thông báo từ chối và giao diện không gọi API âm thanh.
 */
export function audioPlaybackState(opts: {
  role: Role | string | null | undefined;
  audioAvailable: boolean;
}): AudioPlaybackState {
  if (!canListenAudio(opts.role)) {
    return { kind: "denied", message: AUDIO_UI_VI.playbackDenied };
  }
  if (!opts.audioAvailable) {
    return { kind: "purged", message: AUDIO_UI_VI.audioPurged };
  }
  return { kind: "allowed" };
}

/** Tên tiếng Việt của trường có cờ "Đọc lại". */
export function rereadFieldLabel(field: string): string {
  return REREAD_FIELD_VI[field as RereadField] ?? field;
}

/**
 * Định dạng các giá trị nghe được của một cờ "Đọc lại" (F20 T033, AC-F20-14, AC-F20-15):
 * - Tự sửa (`self_correction`): `"5 → 6 (người gọi tự sửa)"`
 * - Giá trị khác nhau (`conflicting_values`): `"5 / 6 (giá trị khác nhau)"`
 * - Còn lại (`low_confidence`, `noise_adjacent`): `"Phú (nhiễu cạnh bên)"`
 */
export function formatRereadHeard(flag: Pick<RereadFlag, "reason" | "heard" | "chosen">): string {
  const reasonLabel = REREAD_REASON_VI[flag.reason as RereadReason] ?? flag.reason;
  const values = flag.heard.filter((v) => v.trim().length > 0);
  const sep = flag.reason === "self_correction" ? " → " : flag.reason === "conflicting_values" ? " / " : ", ";
  const joined = values.length > 0 ? values.join(sep) : (flag.chosen ?? "chưa rõ");
  return `${joined} (${reasonLabel})`;
}

/** Các trường còn cờ "Đọc lại" đang mở trên mọi tin của sự vụ, mỗi trường một lần, theo thứ tự nhãn (AC-F20-16). */
export function openRereadFields(requests: readonly Pick<IncidentRequest, "reread">[]): RereadField[] {
  const open = new Set(requests.flatMap((r) => (r.reread ?? []).filter((f) => f.status === "open").map((f) => f.field)));
  return (Object.keys(REREAD_FIELD_VI) as RereadField[]).filter((f) => open.has(f));
}

/** Những trường đã đánh dấu mà giá trị và cờ vẫn y như lúc đánh dấu; thứ gì đổi giữa chừng thì phải đánh dấu lại. */
export function stillAsRead(
  ticked: Partial<Record<RereadField, string>>,
  marks: Partial<Record<RereadField, string>> | undefined,
): RereadField[] {
  return (Object.keys(ticked) as RereadField[]).filter((f) => ticked[f] !== undefined && ticked[f] === marks?.[f]);
}

/** Kiểm tra sự vụ có cờ "Đọc lại" cho vị trí đang mở hay không. */
export function hasOpenLocationReread(requests: readonly Pick<IncidentRequest, "reread">[]): boolean {
  return requests.some((r) => (r.reread ?? []).some((f) => f.field === "location" && f.status === "open"));
}

/**
 * Danh sách câu hỏi khi gọi lại (F20 T033, AC-F20-15):
 * ưu tiên `callback_questions` do backend trả về; nếu backend chưa gắn trường này nhưng có cờ vị trí đang mở,
 * dùng đúng 4 câu cố định của hợp đồng `contracts/voice-intake-api.md` mục 4.
 */
export function resolveCallbackQuestions(
  detail: Pick<IncidentDetail, "callback_questions" | "requests">,
): readonly string[] {
  if (Array.isArray(detail.callback_questions) && detail.callback_questions.length > 0) {
    return detail.callback_questions;
  }
  return hasOpenLocationReread(detail.requests) ? CALLBACK_QUESTIONS_VI : [];
}
