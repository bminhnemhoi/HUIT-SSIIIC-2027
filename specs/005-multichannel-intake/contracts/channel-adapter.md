# Hợp đồng: bộ nối kênh (`ChannelAdapter`), GĐ1

Áp dụng luật "mỗi kết nối ra ngoài phải có bản giả lập" (`docs/tong-the/02-kien-truc.md`, PR #22). Mọi bộ nối cài đặt cùng
giao diện; bản thật và bản giả lập đều qua cùng bộ kiểm thử.

## Giao diện

```text
class ChannelAdapter(Protocol):
    channel: Channel                     # zalo | telegram | sms
    simulated: bool                      # True với bản giả lập; giao diện bàn trực hiện nhãn "mô phỏng"

    def poll(self, after: str | None, timeout_s: int) -> list[ChannelUpdate]
        # Lấy các cập nhật có mã lớn hơn `after`. Không tự đánh dấu đã xác nhận.

    def acknowledge(self, update_id: str) -> None
        # Báo nhà cung cấp đã nhận tới update_id (với long polling: lần poll sau dùng offset = update_id + 1).

    def send(self, message: CitizenMessage) -> SendResult
        # Gửi một tin đã qua POL-002. Chỉ F16 gọi, qua hàng đợi tin ra.
```

## Vòng lặp của bộ nối

```text
con_trỏ = channel_cursor[channel]
lặp:
    các_cập_nhật = adapter.poll(after=con_trỏ, timeout_s=30)
    với mỗi u theo thứ tự update_id tăng dần:
        cổng.accept(u)                   # idempotency theo (channel, u.update_id); lưu tin trong một giao dịch
        channel_cursor[channel] = u.update_id   # ghi SAU khi cổng đã lưu
        adapter.acknowledge(u.update_id)
    lỗi mạng: chờ lùi dần 1, 2, 4 … tối đa 60 giây; chế độ OFFLINE: dừng poll, giữ con trỏ
```

Nếu tiến trình dừng giữa "cổng đã lưu" và "ghi con trỏ", lần sau nhận lại đúng cập nhật đó và bước idempotency bỏ qua nó,
nên không thiếu, không trùng (AC-F05-13).

## Ánh xạ cập nhật sang tin

| Thứ nhận được | Thành | Chuyển cho |
|---|---|---|
| Văn bản | `RawMessage.text` (đã che số) | F06, F07 qua F03 |
| Vị trí ghim | `ReportedLocation(source=pin)` | F08 |
| Ảnh | tệp đính kèm, `RawMessage.attachments` | F21 |
| Tin thoại | tệp đính kèm | F20 (khi kênh thoại đã duyệt); chưa duyệt thì gửi mẫu xin nhắn chữ của F16 |
| Đường dẫn bản đồ trong văn bản | giữ nguyên trong văn bản; cổng không mở đường dẫn | F08 đọc tọa độ |
| Sửa tin đã gửi | tin mới, `source_ref` trỏ tin cũ | F09 |

## Bản giả lập

- `FakeBotServer`: giữ danh sách cập nhật trong bộ nhớ, trả theo `offset`, giả lập mất mạng (ném lỗi kết nối trong một
  khoảng), giả lập giao lại cùng cập nhật. Dùng trong kiểm thử và khi diễn tập.
- `FakeSmsGateway`: nhận tin vào, ghi tin ra vào danh sách để kiểm thử đọc; từ chối tin ra dài hơn 160 ký tự hoặc có dấu.
- Bản giả lập không mở cổng mạng ra ngoài máy.
