import { ApiError } from "@/lib/api/client";
import type { MessageIn, TicketReceipt } from "@/lib/api/types";

type Submission = { body: MessageIn; idempotencyKey: string };
type Photo = NonNullable<MessageIn["images"]>[number];

export const PHOTO_TYPES = ["image/jpeg", "image/png", "image/webp"];
const MIB = 1024 * 1024;

/** F21 T034 giới hạn 3 ảnh trên form. Kiểm trước khi đọc tệp để tránh tốn bộ nhớ trên điện thoại. */
export function checkPhotos(files: File[]): string | null {
  if (files.length > 3) return "Chỉ chọn tối đa 3 ảnh.";
  if (files.some((file) => !PHOTO_TYPES.includes(file.type) || !file.size)) return "Hãy chọn ảnh JPEG, PNG hoặc WebP.";
  if (files.some((file) => file.size > 10 * MIB)) return "Mỗi ảnh chỉ được tối đa 10 MB.";
  // Trần thân JSON 40 MiB. Chừa 16 KiB cho 2.220 ký tự của form (kể cả khi phải thoát ký tự) và tên trường.
  const encodedBytes = files.reduce((sum, file) => sum + 4 * Math.ceil(file.size / 3), 0);
  if (encodedBytes + 16 * 1024 > 40 * MIB) return "Tổng dung lượng ảnh quá lớn. Hãy chọn ít ảnh hơn.";
  return null;
}

export function readPhoto(file: File): Promise<Photo> {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onerror = reader.onabort = () => reject(reader.error);
    reader.onload = () => {
      const url = String(reader.result);
      resolve({ mime: file.type, data_b64: url.slice(url.indexOf(",") + 1) });
    };
    reader.readAsDataURL(file);
  });
}

/** Chỉ gửi lại phần chữ khi cổng đã từ chối ảnh. Mất phản hồi có thể là tin đã tới, phải giữ nguyên cả ảnh. */
export async function postCitizenRequest(
  request: Submission,
  send: (request: Submission) => Promise<TicketReceipt>,
  onRejected: (notice: string) => void,
): Promise<TicketReceipt> {
  try {
    return await send(request);
  } catch (error) {
    const { images, ...body } = request.body;
    if (!images?.length || !body.text.trim() || !(error instanceof ApiError)) throw error;
    const imageField = error.status === 422 && error.fields.some((field) => /^images[.:]/.test(field));
    if (error.status !== 413 && error.status !== 415 && !imageField) throw error;
    onRejected(error.status === 413 ? "Ảnh quá lớn" : "Không thể đính kèm ảnh");
    return send({ ...request, body });
  }
}
