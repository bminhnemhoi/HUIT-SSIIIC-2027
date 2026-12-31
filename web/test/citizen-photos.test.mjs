import assert from "node:assert/strict";
import { test } from "node:test";
import { ApiError, NetworkError } from "@/lib/api/client";
import { checkPhotos, postCitizenRequest } from "@/lib/citizen-photos";

const MiB = 1024 * 1024;
const photo = { type: "image/jpeg", size: 10 * MiB };

test("form chỉ nhận tối đa ba ảnh JPEG, PNG hoặc WebP, mỗi ảnh không quá 10 MB", () => {
  assert.equal(checkPhotos([]), null);
  assert.equal(checkPhotos([photo, { type: "image/png", size: 1 }, { type: "image/webp", size: 1 }]), null);
  assert.match(checkPhotos(Array(4).fill({ ...photo, size: 1 })), /3 ảnh/);
  assert.match(checkPhotos([{ ...photo, size: 10 * MiB + 1 }]), /10 MB/);
  assert.ok(checkPhotos([{ ...photo, size: 0 }]));
  assert.ok(checkPhotos([{ ...photo, type: "image/svg+xml" }]));
});

test("chặn trước khi ba ảnh vừa đủ 10 MB mỗi ảnh vượt trần 40 MB sau mã hóa và đóng gói", () => {
  assert.ok(checkPhotos([photo, photo, photo]));
  assert.equal(checkPhotos([photo, photo, { ...photo, size: 9 * MiB }]), null);
});

const request = {
  idempotencyKey: "tin-tong-hop",
  body: {
    channel: "web",
    text: "Nước lên tới mái",
    sender_kind: "nan_nhan",
    phone: "0900000123",
    address: "thôn Mỹ Xuân, xã Hòa Thịnh",
    location: { lat: 12.889, lon: 109.257, accuracy_m: 35 },
  },
};
const withPhoto = { ...request, body: { ...request.body, images: [{ mime: "image/png", data_b64: "aA==" }] } };
const ticket = { ticket_code: "ABC123", ack_vi: "Đã ghi nhận, chưa phải xác nhận cứu hộ." };

test("khi ảnh bị từ chối, chỉ bỏ ảnh và gửi lại đúng một lần với cùng khóa, địa chỉ và vị trí", async () => {
  for (const rejection of [
    new ApiError(413, "Ảnh quá lớn"),
    new ApiError(415, "Không đọc được ảnh"),
    new ApiError(422, "Ảnh không hợp lệ", { fields: ["images.0.mime: sai định dạng"] }),
  ]) {
    const sent = [];
    const notices = [];
    const result = await postCitizenRequest(withPhoto, async (message) => {
      sent.push(message);
      if (sent.length === 1) throw rejection;
      return ticket;
    }, (notice) => notices.push(notice));
    assert.deepEqual(sent, [withPhoto, request]);
    assert.deepEqual(result, ticket);
    assert.equal(notices.length, 1);
    assert.match(notices[0], /ảnh/i);
  }
});

test("không tự đổi nội dung khi rớt mạng, lỗi phần chữ, tin không ảnh hoặc tin chỉ có ảnh", async () => {
  for (const [message, error] of [
    [withPhoto, new NetworkError()],
    [withPhoto, new ApiError(422, "Sai tọa độ", { fields: ["location.lat: ngoài phạm vi"] })],
    [withPhoto, new ApiError(503, "Máy chủ bận")],
    [request, new ApiError(413, "Quá lớn")],
    [{ ...withPhoto, body: { ...withPhoto.body, text: "" } }, new ApiError(413, "Quá lớn")],
  ]) {
    const sent = [];
    await assert.rejects(postCitizenRequest(message, async (attempt) => {
      sent.push(attempt);
      throw error;
    }, assert.fail), (e) => e === error);
    assert.deepEqual(sent, [message]);
  }
});
