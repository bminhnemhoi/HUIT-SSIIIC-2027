// Ghép tin của form người dân (F05, F20, F21), tách khỏi React để kiểm riêng được.

import type { MessageIn } from "@/lib/api/types";

export interface RequestContent {
  text: string;
  address: string;
  /** Đã lấy được vị trí của máy. */
  place: boolean;
  /** Số ảnh đang có trên form, kể cả ảnh chưa tải xong. */
  photos: number;
}

/** Dưới mức này máy chủ coi là không có chữ (`MessageIn` trong api/schemas.py). */
const MIN_CHARS = 3;

/**
 * Câu máy ghi hộ người không gõ được mà vẫn bấm gửi. Phần trong ngoặc cho cán bộ biết đó không phải lời người gửi. Máy chủ bỏ
 * cả câu khi so trùng (`nlp/own_words.py`), nên hai nhà cùng chỉ gửi vị trí không bị gộp làm một.
 */
export const CALL_VI = "Cần cứu hộ";
const WORDLESS_VI = `[Không kèm lời nhắn] ${CALL_VI}.`;
const FOLLOW_UP = / \[Gửi thêm cho mã phiếu [^\]]*\]$/;

/** Có một trong bốn thứ là gửi được: không gõ được chữ không được chặn lời kêu cứu. */
export const canSendRequest = ({ text, address, place, photos }: RequestContent) =>
  text.trim().length >= MIN_CHARS || address.trim() !== "" || place || photos > 0;

export function wordsToSend(typed: string): string {
  const text = typed.trim();
  return text.length >= MIN_CHARS ? text : `${WORDLESS_VI} ${text}`.trim();
}

/** Tin gửi tiếp phần còn lại nhắc mã phiếu của lần trước, để bàn trực ghép được dù người gửi không để lại số. */
export const followUpText = (text: string, ticket: string) =>
  `${text.trim().replace(FOLLOW_UP, "") || `${CALL_VI}.`} [Gửi thêm cho mã phiếu ${ticket}]`;

/** Những phần trên form mà tin thoại không mang theo, ví dụ "ảnh, vị trí và địa chỉ"; `null` khi form còn trống. */
export function notInVoiceVi({ text, address, place, photos }: RequestContent): string | null {
  const parts = [text.trim() && "chữ", photos > 0 && "ảnh", place && "vị trí", address.trim() && "địa chỉ"].filter(Boolean);
  const last = parts.pop();
  if (!last) return null;
  return parts.length ? `${parts.join(", ")} và ${last}` : String(last);
}

/** Lần gửi có thể đã tới máy chủ mà trả lời bị rớt: `about` là nội dung trên form lúc bấm, `body` là thân tin đã gửi. */
export interface Unanswered {
  about: string;
  body: MessageIn;
}

/**
 * Thân tin phải gửi lại nguyên vẹn, hoặc `null` khi được dựng thân mới. Máy chủ nhận ra tin lặp theo khóa kèm thân tin: thêm
 * một ảnh vừa tải xong vào lần gửi lại là thành tin thứ hai với mã phiếu thứ hai. Người dân đã sửa chữ hay bỏ bớt ảnh thì
 * phải theo nội dung mới.
 */
export function bodyToResend(last: Unanswered | null, about: string, photoIds: (string | null)[]): MessageIn | null {
  if (!last || last.about !== about) return null;
  return (last.body.attachment_ids ?? []).every((id) => photoIds.includes(id)) ? last.body : null;
}
