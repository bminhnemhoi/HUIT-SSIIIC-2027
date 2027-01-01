import type { Hazard, IncidentDetail, IncidentRequest, ResultSource, Vulnerable } from "@/lib/api/types";
import { fmtNum } from "@/lib/format";
import { HAZARD_VI, SPEAKER_VI, VULNERABLE_VI } from "@/lib/vocab";

// Ảnh và tin thoại trong chi tiết sự vụ (F21 T033, F20 T024, T033). OpenAPI chưa khai các trường này nên kiểu viết tay
// theo contracts/image-api.md và contracts/voice-intake-api.md mục 4. Thuần TypeScript: kiểm thử node gọi được.

export interface ImageFlag {
  flag_id: string;
  kind: string;
  reason_vi: string;
  status: "mo" | "da_ket_luan";
  conclusion: string | null;
  note: string | null;
  reviewed_role: string | null;
  /** Sự vụ kia có ảnh trùng, với cờ `trung_anh_su_vu_khac` và `co_the_dang_lai`. */
  related_incident_id?: string | null;
}

export interface ImageObservation {
  water_level: string;
  people_visible: number | null;
  on_roof: string;
  boat_visible: string;
  structural_damage: string;
  repost_signs: string[];
  scene_vi: string;
  source: ResultSource;
  disclaimer_vi: string;
}

export interface IncidentImage {
  image_id: string;
  msg_id: string;
  media_url: string;
  status: "cho_mo_ta" | "da_mo_ta" | "chua_mo_ta_duoc" | "khong_mo_ta";
  captured_at: string | null;
  captured_at_vi: string;
  geo_hint_vi: string | null;
  observation: ImageObservation | null;
  flags: ImageFlag[];
}

export interface TranscriptSegment {
  start_s: number;
  end_s: number;
  text: string;
  confidence: number;
  speaker: keyof typeof SPEAKER_VI;
  unclear: boolean;
}

export interface Transcript {
  duration_s: number;
  segments: TranscriptSegment[];
  source: ResultSource;
  synthetic: boolean;
  placeholder: boolean;
  audio_available: boolean;
}

export type RereadField = "people_count" | "location" | "age" | "hazard" | "vulnerable";

export interface RereadFlag {
  field: RereadField;
  reason: "self_correction" | "conflicting_values" | "noise_adjacent" | "low_confidence";
  heard: string[];
  chosen: string | null;
  status: "open" | "confirmed" | "corrected";
}

export type VoiceRequest = IncidentRequest & { transcript?: Transcript | null; reread?: RereadFlag[] };

/** Ảnh của sự vụ; máy chủ cũ không gửi thì coi như không có. */
export const imagesOf = (d: IncidentDetail): IncidentImage[] => (d as { images?: IncidentImage[] }).images ?? [];
/**
 * Câu nhắc trên phiếu khi ảnh còn cờ chưa ai kết luận, để cờ không nằm khuất trong tab Bằng chứng. Dấu hiệu tính mạng nói
 * trước; `null` khi mọi cờ đã có kết luận.
 */
export function imageNoticeVi(images: readonly IncidentImage[]): string | null {
  const open = images.flatMap((i) => i.flags).filter((f) => f.status === "mo");
  if (open.some((f) => f.kind === "dau_hieu_tinh_mang_trong_anh")) {
    return "Ảnh có dấu hiệu nguy hiểm tính mạng, chưa có người xem.";
  }
  return open.length ? "Ảnh kèm tin có điều cần người xem." : null;
}
/** Bốn câu cố định cho lần gọi lại; máy chủ chỉ gửi khi vị trí nghe không chắc. */
export const callbackQuestionsOf = (d: IncidentDetail): string[] =>
  (d as { callback_questions?: string[] | null }).callback_questions ?? [];

export const REREAD_FIELD_VI: Record<RereadField, string> = {
  people_count: "Số người",
  location: "Vị trí",
  age: "Tuổi",
  hazard: "Nguy hiểm",
  vulnerable: "Người dễ tổn thương",
};

/** Hai trường này máy chủ gửi mã, các trường khác gửi đúng chữ nghe được. */
function heardVi(field: RereadField, value: string): string {
  if (field === "hazard") return HAZARD_VI[value as Hazard] ?? value;
  if (field === "vulnerable") return VULNERABLE_VI[value as Vulnerable] ?? value;
  return value;
}

/** Máy nghe được gì và vì sao phải hỏi lại, ví dụ "5 → 6 (người gọi tự sửa)" (AC-F20-03). */
export function rereadVi(flag: RereadFlag): string {
  const heard = flag.heard.map((v) => heardVi(flag.field, v));
  switch (flag.reason) {
    case "self_correction":
      return `${heard.join(" → ")} (người gọi tự sửa)`;
    case "conflicting_values":
      return `${heard.join(" và ")} (hai chỗ nói khác nhau)`;
    case "noise_adjacent":
      return `${heard.join(", ")} (sát chỗ nghe không rõ)`;
    default:
      return `${heard.join(", ")} (máy nghe không chắc)`;
  }
}

/** Giây trong tin thoại thành "1:05". */
export function atSecond(seconds: number): string {
  const s = Math.max(0, Math.floor(seconds));
  return `${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")}`;
}

/** Dưới mức này thì gạch chân độ chắc của đoạn; cùng ngưỡng gắn cờ của máy chủ (`asr_reread_below`) [Mục tiêu]. */
export const UNSURE_BELOW = 0.6;
export const sureVi = (confidence: number): string => `chắc ${fmtNum(confidence * 100, 0)}%`;

/** Cờ chưa ai xem đứng trước, giữ thứ tự của máy chủ (dấu hiệu tính mạng đứng đầu). */
export function flagsInOrder(flags: readonly ImageFlag[]): ImageFlag[] {
  return [...flags.filter((f) => f.status === "mo"), ...flags.filter((f) => f.status !== "mo")];
}
