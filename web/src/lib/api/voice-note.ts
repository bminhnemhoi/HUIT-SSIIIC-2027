import { API_BASE } from "@/lib/config";
import { ApiError, NetworkError } from "./client";
import type { components } from "./schema";
import type { SenderKind } from "./types";

export type VoiceTicket = components["schemas"]["VoiceTicketOut"];

/** Bản ghi âm đã chọn, chưa gửi. Mỗi bản một khóa: gửi lại không tạo tin thứ hai. */
export interface VoiceRecording {
  file: File;
  key: string;
}

/** Trần giữ âm thanh của máy chủ (contracts/voice-intake-api.md mục 1); lớn hơn thì gửi lên cũng không ai nghe được. */
export const MAX_VOICE_BYTES = 40 * 1024 * 1024;

export function voiceFileProblemVi(file: { size: number }): string | null {
  if (file.size === 0) return "Bản ghi âm này trống. Hãy ghi lại, hoặc viết vài chữ ở ô trên.";
  if (file.size > MAX_VOICE_BYTES) return "Bản ghi âm quá lớn (trên 40 MB). Hãy ghi lại ngắn hơn, hoặc viết vài chữ ở ô trên.";
  return null;
}

export function voiceSendErrorVi(err: unknown): string {
  return err instanceof NetworkError
    ? "Chưa gửi được vì không kết nối được hệ thống. Bản ghi âm vẫn còn, hãy bấm Gửi lại tin thoại. Nguy hiểm thì gọi 112."
    : "Chưa gửi được tin thoại. Hãy thử lại, hoặc viết vài chữ ở ô trên. Nguy hiểm thì gọi 112.";
}

/** `POST /api/messages/audio`: thân là chính tệp âm thanh; số điện thoại ở tiêu đề, không ở địa chỉ. */
export async function sendVoiceNote(
  file: Blob,
  { who, phone, key }: { who: SenderKind; phone: string; key: string },
): Promise<VoiceTicket> {
  let res: Response;
  try {
    res = await fetch(`${API_BASE}/api/messages/audio`, {
      method: "POST",
      headers: {
        "Content-Type": file.type || "application/octet-stream",
        "X-Sender-Kind": who,
        "Idempotency-Key": key,
        ...(phone ? { "X-Sender-Phone": phoneHeader(phone) } : {}),
      },
      body: file,
    });
  } catch {
    throw new NetworkError();
  }
  if (!res.ok) throw new ApiError(res.status, res.statusText);
  return (await res.json()) as VoiceTicket;
}

/** Tiêu đề HTTP không mang được chữ có dấu: chỉ giữ phần số, để `fetch` không ném lỗi và mất cả tin. */
function phoneHeader(phone: string): string {
  return phone.replace(/[^\d+(). -]/g, "").trim();
}
