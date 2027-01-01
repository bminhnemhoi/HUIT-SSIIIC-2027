// Ảnh và tin thoại của form người dân (F21 T034, F05 T038, F20): phần thuần, không cần trình duyệt.
import assert from "node:assert/strict";
import { test } from "node:test";
import { MAX_VOICE_BYTES, sendVoiceNote, voiceFileProblemVi, voiceSendErrorVi } from "../src/lib/api/voice-note.ts";
import { NetworkError } from "../src/lib/api/client.ts";
import { exifOf, fitSize, MAX_PHOTO_BYTES, photoOutcomeVi, preparePhoto, withExif } from "../src/lib/photo.ts";

/** Đoạn APP1 "Exif" có hai thẻ: Orientation (6: xoay 90 độ) và một thẻ khác, theo thứ tự byte cho trước. */
function exifSegment(little) {
  const tiff = new DataView(new ArrayBuffer(8 + 2 + 2 * 12 + 4));
  tiff.setUint16(0, little ? 0x4949 : 0x4d4d);
  tiff.setUint16(2, 42, little);
  tiff.setUint32(4, 8, little);
  tiff.setUint16(8, 2, little);
  tiff.setUint16(10, 0x010f, little);
  tiff.setUint16(22, 0x0112, little);
  tiff.setUint16(24, 3, little);
  tiff.setUint32(26, 1, little);
  tiff.setUint16(30, 6, little);
  const body = [...Buffer.from("Exif\0\0", "latin1"), ...new Uint8Array(tiff.buffer)];
  return [0xff, 0xe1, (body.length + 2) >> 8, (body.length + 2) & 255, ...body];
}
const JFIF = [0xff, 0xe0, 0, 4, 1, 2];
const SCAN = [0xff, 0xda, 0, 2, 9, 9, 9, 0xff, 0xd9];
const orientation = (seg, little) => new DataView(seg.buffer, seg.byteOffset + 10).getUint16(30, little);

for (const little of [true, false]) {
  test(`giữ EXIF và đặt chiều ảnh đứng thẳng (${little ? "II" : "MM"})`, () => {
    const segment = exifSegment(little);
    const jpeg = new Uint8Array([0xff, 0xd8, ...JFIF, ...segment, ...SCAN]);
    const exif = exifOf(jpeg);
    assert.ok(exif);
    assert.equal(exif.length, segment.length);
    assert.equal(orientation(exif, little), 1);
    assert.equal(jpeg[2 + JFIF.length + 10 + 30 + (little ? 0 : 1)], 6, "không sửa tệp gốc");

    const small = new Uint8Array([0xff, 0xd8, ...SCAN]);
    const joined = withExif(small, exif);
    assert.deepEqual([...joined.subarray(0, 4)], [0xff, 0xd8, 0xff, 0xe1]);
    assert.deepEqual([...joined.subarray(2 + exif.length)], SCAN);
    assert.deepEqual([...exifOf(joined)], [...exif]);
  });
}

test("tệp không có EXIF, không phải JPEG hoặc bị cắt cụt thì không có đoạn nào", () => {
  assert.equal(exifOf(new Uint8Array([0xff, 0xd8, ...JFIF, ...SCAN])), null);
  assert.equal(exifOf(new Uint8Array([0x89, 0x50, 0x4e, 0x47])), null);
  assert.equal(exifOf(new Uint8Array([0xff, 0xd8, ...exifSegment(true)]).subarray(0, 20)), null);
  assert.equal(exifOf(new Uint8Array()), null);
});

test("bảng thẻ EXIF trỏ ra ngoài tệp không làm hỏng việc gửi ảnh", () => {
  const segment = exifSegment(true);
  segment[14] = 0xff; // độ lệch IFD0 sai
  assert.equal(exifOf(new Uint8Array([0xff, 0xd8, ...segment, ...SCAN])).length, segment.length);
});

test("thu nhỏ theo cạnh dài, không phóng to ảnh nhỏ", () => {
  assert.deepEqual(fitSize(4000, 3000), [1600, 1200]);
  assert.deepEqual(fitSize(3000, 4000), [1200, 1600]);
  assert.deepEqual(fitSize(800, 600), [800, 600]);
  assert.deepEqual(fitSize(20000, 3), [1600, 1]);
});

test("ảnh quá cỡ bị chặn trước khi mở và trước khi tải lên", async () => {
  await assert.rejects(preparePhoto({ size: MAX_PHOTO_BYTES + 1 }), { problem: "qua_lon" });
});

test("câu báo ảnh theo số máy chủ nhận được, không theo số đã chọn", () => {
  assert.equal(photoOutcomeVi(0, 0), null);
  assert.equal(photoOutcomeVi(2, 2), "Đã gửi kèm 2 ảnh.");
  assert.equal(photoOutcomeVi(3, 1), "Đã gửi kèm 1 ảnh. 2 ảnh chưa tới được bàn trực.");
  assert.equal(photoOutcomeVi(1, 0), "Ảnh chưa tới được bàn trực, tin của bạn đã được gửi không kèm ảnh.");
});

test("bản ghi âm trống hoặc quá 40 MB bị chặn, kèm cách khác để báo tin", () => {
  assert.equal(voiceFileProblemVi({ size: 1 }), null);
  assert.equal(voiceFileProblemVi({ size: MAX_VOICE_BYTES }), null);
  assert.match(voiceFileProblemVi({ size: 0 }), /viết vài chữ/);
  assert.match(voiceFileProblemVi({ size: MAX_VOICE_BYTES + 1 }), /viết vài chữ/);
});

test("tin thoại: số điện thoại ở tiêu đề, không ở địa chỉ; ký tự lạ không làm mất tin", async (t) => {
  let sent;
  t.mock.method(globalThis, "fetch", async (url, init) => {
    sent = { url: String(url), headers: new Headers(init.headers) };
    return Response.json({ ticket_code: "ABC123" }, { status: 202 });
  });
  const file = new Blob(["x"], { type: "audio/ogg" });
  await sendVoiceNote(file, { who: "nan_nhan", phone: "0900 000\u200b 123 số nhà", key: "khoa-0001" });
  assert.ok(sent.url.endsWith("/api/messages/audio"));
  assert.equal(sent.headers.get("x-sender-phone"), "0900 000 123");
  assert.equal(sent.headers.get("content-type"), "audio/ogg");
  assert.equal(sent.headers.get("idempotency-key"), "khoa-0001");
});

test("tin thoại chưa gửi được: luôn chỉ cách gửi lại và số 112", async (t) => {
  t.mock.method(globalThis, "fetch", async () => {
    throw new TypeError("Failed to fetch");
  });
  const err = await sendVoiceNote(new Blob(["x"]), { who: "khong_ro", phone: "", key: "khoa-0002" }).catch((e) => e);
  assert.ok(err instanceof NetworkError);
  assert.match(voiceSendErrorVi(err), /Bản ghi âm vẫn còn.*112/);
  assert.match(voiceSendErrorVi(new Error("khác")), /112/);
});
