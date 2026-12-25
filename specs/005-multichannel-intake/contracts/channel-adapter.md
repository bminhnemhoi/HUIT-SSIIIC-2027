# Hợp đồng: bộ nối kênh (`ChannelAdapter`), GĐ1

Áp dụng luật "mỗi kết nối ra ngoài phải có bản giả lập" (`docs/tong-the/02-kien-truc.md`, PR #22). Mọi bộ nối cài đặt cùng
giao diện; bản thật và bản giả lập đều qua cùng bộ kiểm thử.

## Giao diện

```text
class ChannelAdapter(Protocol):
    channel: Channel                     # zalo | telegram | sms
    needs_internet: bool                 # False với SMS: vẫn nhận và gửi khi OFFLINE
    simulated: bool                      # True với bản giả lập; tin mang RawMessage.simulated, bàn trực hiện "mô phỏng"

    def poll(self, after: str | None, timeout_s: int) -> list[ChannelUpdate]
        # Lấy các cập nhật có mã lớn hơn `after`. Không tự đánh dấu đã xác nhận: với long polling, `after` của lần sau
        # chính là lời xác nhận.

    def send(self, item: OutboundItem, recipient: str) -> "da_gui" | "loi_tam" | "loi_han"
        # Gửi một tin đã qua POL-002. Chỉ hàng đợi tin ra của F16 gọi. `recipient` lấy từ kho dữ liệu cá nhân ngay trước
        # khi gửi. Lỗi mạng, hết hạn mức: loi_tam (F16 thử lại); người dùng chặn bot, tin sai dạng: loi_han.
```

## Vòng lặp của bộ nối

```text
con_trỏ = channel_cursor[channel]
lặp:
    các_cập_nhật = adapter.poll(after=con_trỏ, timeout_s=30)
    với mỗi u theo thứ tự update_id tăng dần:
        cổng.accept(u)                   # idempotency theo (channel, u.update_id); lưu tin trong một giao dịch
        channel_cursor[channel] = u.update_id   # ghi SAU khi cổng đã lưu
    lỗi mạng: chờ lùi dần 1, 2, 4 … tối đa 60 giây; lỗi liên tiếp thứ ba ghi MSG:CHANNEL_ERROR
    chế độ OFFLINE và kênh cần Internet: thôi lấy, giữ con trỏ, xem lại sau 5 giây
```

Nếu tiến trình dừng giữa "cổng đã lưu" và "ghi con trỏ", lần sau nhận lại đúng cập nhật đó và bước idempotency bỏ qua nó,
nên không thiếu, không trùng (AC-F05-13). Kho bền (F03) thì con trỏ nằm trong `<state_dir>/channel_cursor.json`; kho trong
bộ nhớ thì con trỏ cũng ở bộ nhớ, để tin đã mất theo tiến trình được giao lại.

## Ánh xạ cập nhật sang tin

| Thứ nhận được | Thành | Chuyển cho |
|---|---|---|
| Văn bản | `RawMessage.text` (đã che số) | F06, F07 qua F03 |
| Vị trí ghim | `ReportedLocation(source=pin)` | F08 |
| Ảnh | mã ảnh trong `RawMessage.attachments`; byte ở kho ảnh F21, đã xóa EXIF | F21 |
| Tin thoại | khóa `pii://audio/…` trong `RawMessage.attachments`; byte ở kho âm thanh F20, giữ 30 ngày | F20 phiên âm; máy chưa nghe được thì gửi mẫu `XIN_NHAN_CHU`, một lần cho mỗi tin, không gửi khi mất mạng |
| Tệp khác, tệp quá 10 MB, tệp hỏng | nhãn trong văn bản và `MSG:ATTACHMENT_REJECTED`; không lưu byte; tin thoại thì vào "Cần người xem" để gọi lại người gửi (F20) | không |
| Kênh báo có tin nhưng không giao nội dung (Zalo, tài khoản được bảo vệ) | tin "[Tin không đọc được nội dung]", vẫn có mã phiếu | F16 gửi mẫu `KHONG_DOC_DUOC` |
| Đường dẫn bản đồ trong văn bản | giữ nguyên trong văn bản; cổng không mở đường dẫn | F08 đọc tọa độ |
| Sửa tin đã gửi | tin mới, cùng khóa liên lạc với tin cũ | F09 gộp theo khóa liên lạc |

Mã cuộc trò chuyện nằm trong kho dữ liệu cá nhân dưới khóa `pii://account/<băm có khóa>`. Khóa này không phải số điện
thoại: bàn trực chỉ thấy "có số liên lạc" khi người gửi ghi số trong tin.

## Bản giả lập

- `FakeTelegramServer`, `FakeZaloServer`: giữ danh sách cập nhật trong bộ nhớ, trả theo `offset`, giả lập mất mạng (ném lỗi kết nối trong một
  khoảng), giả lập giao lại cùng cập nhật. Dùng trong kiểm thử và khi diễn tập.
- `FakeSmsGateway`: nhận tin vào, ghi tin ra vào danh sách để kiểm thử đọc; từ chối tin ra dài hơn 160 ký tự hoặc có dấu.
- Bản giả lập không mở cổng mạng ra ngoài máy.
