import type { CallbackIn, CallbackResult, EvidenceItem, IncidentState, Priority, Verification } from "@/lib/api/types";
import { VERIFICATION_VI } from "@/lib/vocab";

/**
 * Gọi lại xác minh (F10): nhãn xác minh của sự vụ, số lần gọi không được, và thân lệnh ghi kết quả gọi lại.
 * Thuần TypeScript, không phụ thuộc React.
 */

export type VerificationTone = "warn" | "quiet" | "ok";

export interface VerificationMark {
  status: Verification;
  /** Câu đầy đủ, đúng nhãn của máy chủ. */
  text: string;
  /** Phần nhìn thấy trên dòng hàng đợi (hẹp); phần còn lại của câu chỉ trình đọc màn hình đọc. */
  short: string;
  tone: VerificationTone;
}

const SHORT: Record<Verification, string> = {
  chua_xac_minh: "chưa xác minh",
  da_xac_minh: "đã xác minh",
  goi_lai_bao_sai: "báo sai",
  da_an_toan: "đã an toàn",
};

/**
 * Nhãn của một sự vụ (AC-F10-04, AC-F10-08, SC-003). Ca P1 chưa xác minh dùng tông cảnh báo; mức khác, hay mức đang bị
 * che (đánh giá độc lập, `priority` là `null`), dùng tông thường để màu không nói thay mức. Sự vụ đã đóng mà chưa gọi
 * lại thì không còn việc phải gọi nên không có nhãn. Gọi lại báo an toàn mà sự vụ còn mở (đang có lệnh) thì vẫn là việc
 * phải làm: tông cảnh báo, và chữ nói rõ đó là lời qua điện thoại. Máy chủ cũ không gửi trường này: `null`.
 */
export function verificationMark(i: {
  verification?: Verification;
  priority: Priority | null;
  closed: boolean;
}): VerificationMark | null {
  const v = i.verification;
  if (!v || !Object.hasOwn(VERIFICATION_VI, v)) return null;
  if (v === "chua_xac_minh" && i.closed) return null;
  const safeButOpen = v === "da_an_toan" && !i.closed;
  const warn = v === "goi_lai_bao_sai" || safeButOpen || (v === "chua_xac_minh" && i.priority === "P1");
  const tone: VerificationTone = warn ? "warn" : v === "chua_xac_minh" ? "quiet" : "ok";
  return { status: v, text: VERIFICATION_VI[v], short: safeButOpen ? "gọi lại: an toàn" : SHORT[v], tone };
}

/** Đang có lệnh thì gọi lại không gỡ được lệnh; đây là người phải gỡ. */
const ORDER_STEP: Partial<Record<IncidentState, string>> = {
  PROPOSED: "Báo người chỉ huy bỏ sự vụ này khỏi phương án đang chờ duyệt.",
  ASSIGNED: "Báo người chỉ huy thu hồi lệnh của đội.",
  EN_ROUTE: "Gọi báo đội đang tới; đội bấm “Đã an toàn” thì sự vụ đóng.",
};
/** Trạng thái mà kết quả "đã an toàn" đóng được sự vụ: `record_callback`, kiểm ở backend/tests/test_callback_close.py. */
const SAFE_CLOSES: readonly IncidentState[] = ["NEED_INFO", "UNCONFIRMED", "TRIAGED", "REVIEW", "STALE", "ESCALATED"];

/**
 * Ghi kết quả này khi sự vụ ở trạng thái `state` thì điều gì xảy ra với sự vụ; `null` khi không có gì cần nói thêm. Dùng
 * trước khi ghi (trạng thái đang có) và sau khi ghi (trạng thái máy chủ trả về), để form không hứa điều máy chủ không làm.
 */
export function callbackOutcome(result: CallbackResult, state: IncidentState): string | null {
  const step = ORDER_STEP[state] ? ` ${ORDER_STEP[state]}` : "";
  if (result === "da_an_toan") {
    if (state === "RESOLVED") return "Sự vụ đã đóng.";
    return SAFE_CLOSES.includes(state) ? "Ghi xong thì sự vụ đóng lại." : `Sự vụ chưa đóng.${step}`;
  }
  if (result === "sai_thong_tin") {
    if (state === "TRIAGED") return "Sự vụ sẽ vào hàng chờ duyệt để bác bỏ.";
    if (state === "REVIEW") return "Sự vụ đang ở hàng chờ duyệt để bác bỏ.";
    return `Chỉ ghi nhãn báo sai, sự vụ chưa vào hàng chờ duyệt.${step}`;
  }
  return null;
}

/** Số lần gọi "chưa liên lạc được" và giờ của lần gần nhất, đếm từ sổ bằng chứng (F10 T041). */
export function failedCalls(evidence: readonly Pick<EvidenceItem, "callback_result" | "at">[]): {
  count: number;
  lastAt: string | null;
} {
  const missed = evidence.filter((e) => e.callback_result === "chua_lien_lac_duoc");
  return { count: missed.length, lastAt: missed.reduce<string | null>((max, e) => (max && max > e.at ? max : e.at), null) };
}

/** Bốn câu cố định của một lần gọi lại (AC-F10-17), giữ nguyên chữ đang gõ. */
export interface AnswerDraft {
  who: string;
  where: string;
  people: string;
  danger: string;
}

export const EMPTY_ANSWERS: AnswerDraft = { who: "", where: "", people: "", danger: "" };

/** Câu hỏi đọc cho người nghe máy, đúng thứ tự hỏi. */
export const ANSWER_QUESTIONS: Record<keyof AnswerDraft, string> = {
  who: "Ai đang gặp nạn?",
  where: "Ở đâu, theo mốc gần nhà?",
  people: "Mấy người?",
  danger: "Nguy hiểm gì ngay lúc này?",
};

/** Nhãn khi phần đã trả lời phải đi cùng ghi chú; khớp cách máy chủ ghép bốn câu vào bằng chứng. */
const NOTE_LABEL: Record<keyof AnswerDraft, string> = { who: "Ai", where: "Ở đâu", people: "Số người", danger: "Nguy hiểm" };
const KEYS = Object.keys(ANSWER_QUESTIONS) as (keyof AnswerDraft)[];
/** Ghi chú dài nhất máy chủ nhận (`api/schemas.py:CallbackIn`). */
export const NOTE_MAX = 500;

/** Câu đã trả lời đúng dạng máy chủ nhận: có chữ; riêng số người là số nguyên từ 1 tới 500 (`CallbackAnswers`). */
function answered(draft: AnswerDraft, k: keyof AnswerDraft): boolean {
  const text = draft[k].trim();
  if (k !== "people") return text !== "";
  return /^\d{1,3}$/.test(text) && Number(text) >= 1 && Number(text) <= 500;
}

/**
 * Thân lệnh `POST /api/incidents/{id}/callback`. Đủ bốn câu thì gửi `answers`; thiếu câu nào thì không chặn (người gọi
 * có thể cúp máy ngay sau khi kêu cứu) mà chuyển phần đã nghe được vào ghi chú, để không mất chữ nào.
 * "Chưa liên lạc được" thì không gửi câu trả lời nào, kể cả chữ còn sót lại trong ô. Ghi chú ghép có thể dài hơn
 * `NOTE_MAX`; ô nhập phải báo trước khi gửi, hàm này không tự cắt.
 */
export function callbackBody(result: CallbackResult, draft: AnswerDraft, note: string): CallbackIn {
  const text = note.trim();
  if (result === "chua_lien_lac_duoc") return { result, note: text };
  if (KEYS.every((k) => answered(draft, k))) {
    return {
      result,
      note: text,
      answers: {
        who: draft.who.trim(),
        where: draft.where.trim(),
        people: Number(draft.people),
        danger: draft.danger.trim(),
      },
    };
  }
  const heard = KEYS.filter((k) => draft[k].trim() !== "")
    .map((k) => `${NOTE_LABEL[k]}: ${draft[k].trim()}`)
    .join("; ");
  return { result, note: [heard, text].filter(Boolean).join("; ") };
}

/** Những câu còn thiếu khi đã bắt đầu trả lời; rỗng khi chưa trả lời câu nào hoặc đã đủ. */
export function missingAnswers(draft: AnswerDraft): string[] {
  if (KEYS.every((k) => draft[k].trim() === "")) return [];
  return KEYS.filter((k) => !answered(draft, k)).map((k) => NOTE_LABEL[k].toLowerCase());
}
