import { ApiError, NetworkError } from "@/lib/api/client";
import { API_BASE } from "@/lib/config";

// Ảnh của form người dân (F21 T034, F05 T038). Mọi hỏng hóc ở đây chỉ làm mất ảnh, không bao giờ chặn phần chữ.

export const MAX_PHOTOS = 3;
export const MAX_PHOTO_BYTES = 10 * 1024 * 1024;
/** Ảnh dưới mức này gửi nguyên; lớn hơn thì thu nhỏ để kịp tải trên 3G (84 KB/s) [Mục tiêu]. */
const KEEP_BELOW = 500 * 1024;
const LONG_EDGE = 1600;
const JPEG_QUALITY = 0.8;

export type PhotoProblem = "qua_lon" | "khong_doc_duoc";
export class PhotoError extends Error {
  readonly problem: PhotoProblem;
  constructor(problem: PhotoProblem) {
    super(problem);
    this.problem = problem;
  }
}

export const PROBLEM_VI: Record<PhotoProblem, string> = {
  qua_lon: "Ảnh quá lớn (trên 10 MB). Hãy chọn ảnh khác, hoặc gửi tin không kèm ảnh.",
  khong_doc_duoc: "Không đọc được ảnh này. Hãy chọn ảnh khác, hoặc gửi tin không kèm ảnh.",
};

/** Câu báo số ảnh đã tới bàn trực, theo số máy chủ trả về chứ không theo số đã chọn. */
export function photoOutcomeVi(chosen: number, received: number): string | null {
  if (chosen === 0) return null;
  if (received >= chosen) return `Đã gửi kèm ${received} ảnh.`;
  if (received > 0) return `Đã gửi kèm ${received} ảnh. ${chosen - received} ảnh chưa tới được bàn trực.`;
  return "Ảnh chưa tới được bàn trực, tin của bạn đã được gửi không kèm ảnh.";
}

/** Cỡ mới để cạnh dài không quá `edge`; ảnh nhỏ giữ nguyên cỡ. */
export function fitSize(width: number, height: number, edge = LONG_EDGE): [number, number] {
  const k = Math.min(1, edge / Math.max(width, height));
  return [Math.max(1, Math.round(width * k)), Math.max(1, Math.round(height * k))];
}

/**
 * Đoạn EXIF của tệp JPEG, đã đặt chiều ảnh về "đứng thẳng" vì ảnh vẽ lại đã xoay sẵn. Giữ lại vì máy chủ đọc giờ chụp để
 * nhận ra ảnh cũ và vị trí để gợi ý cho cán bộ (AC-F21-10, AC-F21-16), rồi mới xóa khỏi bản lưu. Không có thì `null`.
 */
export function exifOf(jpeg: Uint8Array): Uint8Array | null {
  if (jpeg[0] !== 0xff || jpeg[1] !== 0xd8) return null;
  let at = 2;
  while (at + 4 <= jpeg.length && jpeg[at] === 0xff) {
    const marker = jpeg[at + 1]!;
    const end = at + 2 + (jpeg[at + 2]! << 8) + jpeg[at + 3]!;
    if (marker === 0xda || end > jpeg.length) return null; // tới dữ liệu ảnh, hoặc đoạn bị cắt cụt
    if (marker === 0xe1 && String.fromCharCode(...jpeg.subarray(at + 4, at + 10)) === "Exif\0\0") {
      return upright(jpeg.slice(at, end));
    }
    at = end;
  }
  return null;
}

/** Đổi thẻ Orientation (0x0112) trong IFD đầu tiên thành 1, ngay trên mảng nhận vào. */
function upright(segment: Uint8Array): Uint8Array {
  const tiff = new DataView(segment.buffer, segment.byteOffset + 10, segment.byteLength - 10);
  try {
    const little = tiff.getUint16(0) === 0x4949;
    const ifd = tiff.getUint32(4, little);
    const entries = tiff.getUint16(ifd, little);
    for (let i = 0; i < entries; i++) {
      const entry = ifd + 2 + i * 12;
      if (tiff.getUint16(entry, little) === 0x0112) tiff.setUint16(entry + 8, 1, little);
    }
  } catch {
    // Bảng thẻ hỏng: máy chủ tự bỏ qua EXIF không đọc được
  }
  return segment;
}

/** Chèn đoạn EXIF ngay sau hai byte mở đầu của tệp JPEG. */
export function withExif(jpeg: Uint8Array, exif: Uint8Array): Uint8Array<ArrayBuffer> {
  const out = new Uint8Array(jpeg.length + exif.length);
  out.set(jpeg.subarray(0, 2));
  out.set(exif, 2);
  out.set(jpeg.subarray(2), 2 + exif.length);
  return out;
}

/** Ảnh sẵn sàng để tải lên: kiểm cỡ, mở thử, thu nhỏ khi cần. Ném `PhotoError` khi quá lớn hoặc không mở được. */
export async function preparePhoto(file: File): Promise<Blob> {
  if (file.size > MAX_PHOTO_BYTES) throw new PhotoError("qua_lon");
  let bitmap: ImageBitmap;
  try {
    bitmap = await createImageBitmap(file, { imageOrientation: "from-image" });
  } catch {
    throw new PhotoError("khong_doc_duoc");
  }
  try {
    if (file.size <= KEEP_BELOW) return file;
    const [width, height] = fitSize(bitmap.width, bitmap.height);
    const canvas = document.createElement("canvas");
    canvas.width = width;
    canvas.height = height;
    const ctx = canvas.getContext("2d");
    if (!ctx) return file;
    ctx.fillStyle = "white"; // JPEG không có nền trong suốt
    ctx.fillRect(0, 0, width, height);
    ctx.drawImage(bitmap, 0, 0, width, height);
    const small = await new Promise<Blob | null>((done) => canvas.toBlob(done, "image/jpeg", JPEG_QUALITY));
    if (!small || small.size >= file.size) return file;
    const exif = exifOf(new Uint8Array(await file.slice(0, 256 * 1024).arrayBuffer()));
    if (!exif) return small;
    return new Blob([withExif(new Uint8Array(await small.arrayBuffer()), exif)], { type: "image/jpeg" });
  } finally {
    bitmap.close();
  }
}

/** Tải một ảnh lên giữ tạm ở máy chủ, trả mã để gửi kèm tin. */
export async function uploadPhoto(photo: Blob, signal: AbortSignal): Promise<string> {
  let res: Response;
  try {
    res = await fetch(`${API_BASE}/api/attachments`, {
      method: "POST",
      headers: { "Content-Type": photo.type || "application/octet-stream" },
      body: photo,
      signal,
    });
  } catch {
    throw new NetworkError();
  }
  if (res.status === 413) throw new PhotoError("qua_lon");
  if (res.status === 415) throw new PhotoError("khong_doc_duoc");
  if (!res.ok) throw new ApiError(res.status, res.statusText);
  return ((await res.json()) as { attachment_id: string }).attachment_id;
}
