import assert from "node:assert/strict";
import { test } from "node:test";

const { bodyToResend, canSendRequest, followUpText, notInVoiceVi, wordsToSend } = await import("../src/lib/citizen-message.ts");

const EMPTY = { text: "", address: "", place: false, photos: 0 };

test("gửi được khi có chữ, ảnh, vị trí hoặc địa chỉ; form trống thì không", () => {
  assert.equal(canSendRequest(EMPTY), false);
  assert.equal(canSendRequest({ ...EMPTY, text: " a " }), false);
  assert.equal(canSendRequest({ ...EMPTY, address: "   " }), false);
  assert.equal(canSendRequest({ ...EMPTY, text: "cứu" }), true);
  assert.equal(canSendRequest({ ...EMPTY, photos: 1 }), true);
  assert.equal(canSendRequest({ ...EMPTY, place: true }), true);
  assert.equal(canSendRequest({ ...EMPTY, address: "thôn 2" }), true);
});

test("không gõ chữ thì tin nói rõ là không kèm lời nhắn và vẫn là lời kêu cứu", () => {
  assert.equal(wordsToSend("  Nước lên tới mái "), "Nước lên tới mái");
  assert.equal(wordsToSend(""), "[Không kèm lời nhắn] Cần cứu hộ.");
  assert.equal(wordsToSend("ơi"), "[Không kèm lời nhắn] Cần cứu hộ. ơi"); // không bỏ chữ nào người dân đã gõ
});

test("tin thoại nói rõ phần nào chưa đi kèm", () => {
  assert.equal(notInVoiceVi(EMPTY), null);
  assert.equal(notInVoiceVi({ ...EMPTY, place: true }), "vị trí");
  assert.equal(notInVoiceVi({ ...EMPTY, place: true, address: "thôn 2" }), "vị trí và địa chỉ");
  assert.equal(notInVoiceVi({ text: "có", photos: 2, place: true, address: "thôn 2" }), "chữ, ảnh, vị trí và địa chỉ");
});

test("tin gửi tiếp nhắc mã phiếu của lần trước, một lần", () => {
  assert.equal(followUpText("", "AT2S7S"), "Cần cứu hộ. [Gửi thêm cho mã phiếu AT2S7S]");
  const once = followUpText("Nước lên tới mái", "AT2S7S");
  assert.equal(once, "Nước lên tới mái [Gửi thêm cho mã phiếu AT2S7S]");
  assert.equal(followUpText(once, "BBBBBB"), "Nước lên tới mái [Gửi thêm cho mã phiếu BBBBBB]");
});

test("gửi lại sau khi mất trả lời: đúng thân cũ khi form chưa đổi", () => {
  const last = { about: "nội dung", body: { text: "Cứu với", attachment_ids: ["a"] } };
  assert.equal(bodyToResend(null, "nội dung", []), null);
  assert.equal(bodyToResend(last, "nội dung", ["a"]), last.body);
  assert.equal(bodyToResend(last, "nội dung", ["a", "b"]), last.body); // ảnh vừa tải xong không được làm thành tin thứ hai
  assert.equal(bodyToResend(last, "nội dung đã sửa", ["a"]), null);
  assert.equal(bodyToResend(last, "nội dung", ["b"]), null); // người dân đã bỏ ảnh đó thì không gửi nữa
  const wordsOnly = { about: "nội dung", body: { text: "Cứu với" } };
  assert.equal(bodyToResend(wordsOnly, "nội dung", ["b", null]), wordsOnly.body);
});
