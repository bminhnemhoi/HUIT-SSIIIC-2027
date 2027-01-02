# Hợp đồng: modem SMS tại xã (F34)

**Ngày**: 2026-12-11 | **Spec**: [../spec.md](../spec.md) | **Mã**: `backend/src/cuunan/edge/modem.py`

Modem chỉ chạy trên nút (`CUUNAN_ROLE=edge`). Bộ nối cài giao diện `ChannelAdapter` kiểu hỏi vòng của F05
(`specs/005-multichannel-intake/contracts/channel-adapter.md`) với khóa bộ nối `sms_modem`; tin gốc mang kênh `sms` như mọi tin nhắn.

## 1. Hai bản cài đặt

| Bản | `simulated` | Nguồn |
|---|---|---|
| `SimModemAdapter` | `True` | Thư mục `data/edge_sim/modem/inbox/*.json` (tin vào), ghi tin ra vào `outbox/`; không mở cổng nối tiếp, không mở mạng |
| `LocalModemAdapter` | `False` | Modem USB 4G qua cổng nối tiếp `CUUNAN_EDGE_MODEM_PORT` (pyserial), lệnh AT chế độ văn bản |

Chọn bằng `CUUNAN_EDGE_MODEM` (`sim` mặc định, `real`, `tat`). Đổi sang `real` đi qua `POST /api/channels/sms_modem:mode` của F30 và chỉ được
nhận khi báo cáo kiểm thử hợp đồng của mục 4 đạt mọi ca và trùng mã commit đang chạy.

## 2. Lệnh AT dùng tới (bản thật)

| Việc | Lệnh | Ghi chú |
|---|---|---|
| Kiểm modem, SIM | `AT`, `AT+CPIN?`, `AT+CSQ` | `AT+CSQ` cho mức tín hiệu ở trang sức khỏe |
| Chế độ văn bản, bảng mã | `AT+CMGF=1`, `AT+CSCS="GSM"` | Tin ra chỉ ký tự GSM 7 bit (không dấu) |
| Đọc tin | `AT+CMGL="ALL"` mỗi 5 giây | Ghép tin dài theo mã ghép như F30 R-08 |
| Xóa tin đã nhận | `AT+CMGD=<index>` | Chỉ sau khi cổng tiếp nhận của nút đã lưu tin (thứ tự của F05) |
| Gửi | `AT+CMGS="<số>"` rồi nội dung và Ctrl-Z | Chờ `+CMGS:`; lỗi `+CMS ERROR` thành `outcome` ở mục 3 |

`update_id` của một tin là băm SHA-256 của (số gửi, thời điểm tổng đài ghi trong tin, nội dung), nên đọc lại cùng tin sau khi khởi động lại
không tạo tin gốc thứ hai. Số gửi đi qua bộ che PII của F05 trước khi vào `RawMessage`.

## 3. Gửi tin ra

- Chỉ F16 gọi `send()`, qua hàng `modem_outbox`, sau POL-002. Nội dung là trường `sms` của mẫu đã duyệt (không dấu, ≤ 160 ký tự, có mã
  phiếu và "112"); bộ nối kiểm lại và từ chối trước khi chạm modem nếu sai.
- `outcome`: `sent`, `no_signal`, `no_credit` (lỗi nhà mạng báo hết tiền), `modem_error`, `rejected`. Lỗi tạm thời thử lại tối đa 5 lần cách
  1, 2, 4, 8, 16 phút; sau đó `loi`, bàn trực báo. Tin không bao giờ bị xóa khỏi hàng vì lỗi.
- Tin trả lời cho một tin đến qua modem luôn đi ra từ modem, để người dân nhận từ đúng số đã nhắn. Khi nơi ghi là máy chủ, F16 ở máy chủ
  đặt tin vào nguồn cấp của xã (`citizen_message.via_modem`); nút đưa vào `modem_outbox`, gửi, và báo kết quả bằng sự kiện
  `citizen_message.queued` kèm `outcome`.

## 4. Bộ kiểm thử hợp đồng (`backend/tests/edge/test_local_modem_contract.py`)

Tham số hóa theo bản: `sim` chạy trong CI; `real` đánh dấu `real`, chỉ chạy trên máy có modem cắm.

| Ca | Mong đợi |
|---|---|
| Một tin vào | `poll` ra một `ChannelUpdate`; cổng của nút tạo một tin gốc kênh `sms` |
| Đọc lại cùng tin sau khởi động lại | Không tạo tin gốc thứ hai |
| Tin dài ba phần | Ghép thành một tin; thiếu phần quá 2 phút thì đưa phần đã có vào cổng |
| Tin ra hợp lệ | `outcome = sent` |
| Tin ra có dấu hoặc dài hơn 160 ký tự | Bị từ chối trước khi gửi lệnh tới modem |
| Mất tín hiệu, hết tiền (bản giả lập tạo lỗi) | `no_signal`, `no_credit`; tin giữ ở hàng chờ |
| Bản giả lập | Không mở cổng nối tiếp, không mở mạng; `simulated = True`; giao diện ghi "mô phỏng" |

## 5. Báo cáo của bản thật

`uv run pytest -m real tests/edge/test_local_modem_contract.py --modem real --report ../infra/edge/modem-contract.json`. Báo cáo ghi loại modem
(`AT+CGMM`), nhà mạng, mã commit, ngày, ca đạt và không đạt; không ghi số điện thoại nào.
