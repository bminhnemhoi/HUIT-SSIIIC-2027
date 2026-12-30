/**
 * Ảnh và tin thoại của form người dân ở máy chủ giả (F05 T038, F20): giữ đúng hình dạng trả lời của máy chủ thật, không
 * đọc nội dung ảnh, không phiên âm. Khối Ảnh và khối Thoại của bàn trực kiểm bằng máy chủ thật, không kiểm ở đây.
 */
import { createHash } from "node:crypto";

async function bytes(req) {
  const parts = [];
  for await (const part of req) parts.push(part);
  return Buffer.concat(parts);
}

const isImage = (b) => (b[0] === 0xff && b[1] === 0xd8) || b.subarray(1, 4).toString("latin1") === "PNG" || b.subarray(8, 12).toString("latin1") === "WEBP";

export async function handleMedia(req, res, url, json) {
  if (req.method !== "POST") return false;
  if (url.pathname === "/api/attachments") {
    const body = await bytes(req);
    if (body.length > 10 * 1024 * 1024) json(res, 413, { detail: "Ảnh quá lớn (tối đa 10 MB). Tin vẫn gửi được khi không có ảnh" });
    else if (!isImage(body)) json(res, 415, { detail: "Tệp này không phải ảnh. Hãy chọn ảnh JPG, PNG hoặc WebP" });
    else json(res, 201, { attachment_id: createHash("sha256").update(body).digest("hex") });
    return true;
  }
  if (url.pathname === "/api/messages/audio") {
    const body = await bytes(req);
    if (!body.length) json(res, 422, { detail: "Thiếu tệp âm thanh" });
    else
      json(res, 202, {
        ticket_code: "MOCKTT",
        ack_vi: "Đã ghi nhận tin thoại (máy chủ giả)",
        automated: true,
        images_received: 0,
        transcript_status: "giu_cho",
        ask_text_vi: "Máy chưa nghe được tin thoại của bạn. Nếu gõ được, hãy nhắn vài chữ. (máy chủ giả)",
      });
    return true;
  }
  return false;
}
