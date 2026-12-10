# Hợp đồng: trang đồng hành chạy ngoại tuyến, hộp thư đi trên máy, chuỗi dự phòng (F42)

**Ngày**: 2026-12-10 | **Spec**: [../spec.md](../spec.md) | **Mã**: `web/src/app/(public)/dong-hanh/`, `web/src/app/sw.ts`,
`web/src/app/manifest.ts`, `web/src/lib/companion/outbox.ts`, `web/src/lib/companion/guide.ts`

## 1. Đường vào

Tin xác nhận của F16 có đường dẫn `/dong-hanh/<mã phiếu>?k=<khóa trang>`. Lần mở đầu tiên (khi có mạng) đăng ký service worker, tải trước khung
trang và gói nội dung của xã, rồi lưu `{ticket, k, commune_code}` vào IndexedDB để mở lại khi không có mạng.

## 2. Service worker (Serwist)

| Loại yêu cầu | Chiến lược |
|---|---|
| Khung trang `/dong-hanh/*`, tệp tĩnh của trang | Tải trước lúc cài; phục vụ từ bộ đệm khi không có mạng |
| `GET /api/companion/guide/{xa}` | Mạng trước, hết 3 giây thì bộ đệm; lưu bản cuối kèm `ETag` và giờ tải |
| `GET /api/companion/session`, `/replies` | Mạng trước; không có mạng thì trả bản cuối đã lưu trong IndexedDB (đánh dấu "lúc …") |
| `POST /api/companion/messages` | Không đi qua bộ đệm; do hộp thư đi (mục 3) gửi |
| Mọi điểm khác của `/api/*` | Chỉ mạng; không lưu đệm |

Trang khác ngoài `/dong-hanh/*`, `/nguoi-than/*` không bị service worker can thiệp (phạm vi đăng ký `/dong-hanh/`).

## 3. Hộp thư đi

```ts
type OutboxItem = {
  update_id: string;        // crypto.randomUUID() lúc soạn
  ticket: string; k: string;
  composed_at: string;      // ISO 8601, giờ máy lúc bấm gửi
  text: string;             // ≤ 1000 ký tự
  battery_pct?: number;
  state: "cho_song" | "dang_gui" | "da_gui";
  attempts: number;
  sent_at?: string;         // giờ máy chủ trả về
};
```

- Lưu vào IndexedDB (`idb`, kho `outbox`) **trước** khi thử gửi; giao diện hiện "đang chờ sóng" khi `cho_song`.
- Gửi khi: bấm gửi, sự kiện `online`, mở trang, và Background Sync (thẻ `companion-outbox`) khi trình duyệt có.
- Mỗi lần gửi dùng đúng `update_id` đã lưu. Máy chủ trả `da_nhan` hay `trung` đều đặt `da_gui`; lỗi mạng hay 5xx giữ `cho_song`, lùi thời gian
  thử 5 s, 15 s, 60 s, rồi mỗi 5 phút; 4xx (trừ 429) đặt `da_gui` với lỗi hiện cho người dùng.
- Khóa Web Locks `companion-outbox` bảo đảm một thẻ hay service worker gửi một lúc.
- Tin `da_gui` giữ 24 giờ để hiện lịch sử rồi xóa.

## 4. Chuỗi dự phòng

Lấy từ gói nội dung (`fallback_chain`), hiện kể cả khi không có mạng, theo thứ tự:

| Bước | Nút | Hành động |
|---|---|---|
| 1 | "Nhắn tin SMS cho xã" | `sms:<số tiếp nhận>?body=<nội dung>` trên Android, `sms:<số>&body=<nội dung>` trên iOS; nội dung không dấu: `Ma <ticket>: <tin cuối chưa gửi hoặc "con can cuu">`; ẩn khi xã chưa có số |
| 2 | "Gọi 112" | `tel:112` |
| 3 | "Chuyển qua máy gần" | Chỉ hiện trong ứng dụng có tính năng chuyển tiếp (GĐ4) |
| 4 | "Có đội hay ca nô đi ngang" | Hướng dẫn: vẫy, đưa máy có ứng dụng cho đội (GĐ4) hoặc đọc mã phiếu |
| 5 | "Tín hiệu khi không còn cách nào" | Hướng dẫn tín hiệu vật lý theo mẫu đã duyệt |

## 5. Trang

- Đầu trang: mã phiếu, trạng thái hiển thị của F16 (bản cuối đã lưu khi ngoại tuyến, kèm giờ), nút "Tôi đã an toàn" của F16 (cùng thành phần,
  cùng điểm gọi), nút "Ổn" và "Cần giúp" của đợt F32 khi `session.check_in_round` có giá trị.
- Ô hỏi: soạn tin và gửi (mục 3); câu trả lời của trợ lý hiện như tin có nhãn "Tin tự động" và mã mẫu.
- Hướng dẫn an toàn: các mẫu trong gói nội dung, theo chủ đề.
- "Báo cho bạn bè": chỉ dẫn tính năng SOS của Zalo theo mẫu `DONG_HANH_ZALO_SOS`; trang không có nút chia sẻ lên mạng xã hội, không xin quyền danh bạ.
- Chân trang: "Nội dung phiên bản {version}, tải lúc {giờ}".
- Phần trăm pin: `navigator.getBattery()` khi có; không có thì hỏi một lần "Pin máy bạn còn khoảng bao nhiêu?" (0–100), lưu trong phiên.

## 6. Kiểm thử

- `web/e2e/companion-offline.spec.ts` ([[T:offline_e2e]]): mở khi có mạng, cắt mạng (`context.setOffline(true)`), tải lại, hướng dẫn và chuỗi dự
  phòng vẫn hiện.
- `web/e2e/companion-outbox.spec.ts` ([[T:outbox_e2e]]): soạn khi mất mạng, ba lần thử, tải lại, đóng và mở lại ngữ cảnh, có mạng; máy chủ giả đếm
  đúng một lần cho `update_id`; đồng hồ giả (`page.clock`) kiểm lùi thời gian thử và cách xử lý 4xx, 429, 5xx.
- `web/e2e/companion-fallback.spec.ts` ([[T:fallback_e2e]]): thứ tự, đường dẫn `sms:` theo hệ điều hành giả lập, ẩn khi không có số.
