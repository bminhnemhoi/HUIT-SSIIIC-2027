# Hợp đồng: API cho bàn trực, kịch bản và bản giả lập (GĐ2+)

**Chủ spec**: Tiến (theo #2) | **Spec**: [../spec.md](../spec.md)

Router `backend/src/cuunan/api/voice.py`. Vai theo F26.

## 1. Điểm HTTP

| Phương thức, đường dẫn | Ai gọi | Trả về | Lỗi |
|---|---|---|---|
| `GET /api/voice/sessions?active=true` | `truc_xa`, `chi_huy` | Danh sách phiên đang mở: bước, chế độ (lời nói hay chỉ phím bấm), nhánh, kết quả sàng lọc, thời gian chờ ở đầu hàng, lượt gần nhất kèm độ tin cậy, nhãn "mô phỏng"; nhánh nguy hiểm sắp trước | — |
| `GET /api/voice/sessions/{id}` | `truc_xa`, `chi_huy` | Hồ sơ: các lượt, đoạn phiên âm và độ tin cậy, khóa âm thanh, trường xác nhận (trước, sau), phiên bản kịch bản, người nhận, cách kết thúc | 404 |
| `GET /api/voice/sessions/{id}/audio/{seq}` | `truc_xa`, `chi_huy` | Âm thanh của lượt từ kho của F20 | 410 khi đã xóa theo hạn lưu |
| `POST /api/voice/sessions/{id}:take-over` | `truc_xa`, `chi_huy` | Phiên sau khi nhận, thẻ tóm tắt | 409 kèm tên người đã nhận; 410 khi cuộc gọi đã kết thúc |
| `GET /api/voice/scripts` | `truc_xa`, `chi_huy`, `quan_tri` | Các phiên bản kịch bản, trạng thái, người duyệt | — |
| `POST /api/voice/scripts` | `quan_tri` | Phiên bản mới ở `nhap` (từ tệp kịch bản) | 422 khi thiếu câu bắt buộc hoặc chỗ điền trỏ tới danh sách không có |
| `POST /api/voice/scripts/{version}:approve` | `chi_huy` | Phiên bản ở `da_duyet`; phiên bản cũ thành `ngung_dung` | 403 với vai khác; 409 khi mã băm âm thanh không khớp tệp, hoặc khi thiếu âm thanh mà kênh `tong_dai` ở `real` |
| `POST /api/voice/sim/agents` | `quan_tri` (chỉ chế độ `sim`) | Số máy lẻ rảnh của bản giả lập | 409 khi kênh `tong_dai` không ở `sim` |
| `WS /api/voice/sim/ws` | trang `/goi-thu` (chỉ chế độ `sim`) | Luồng của một cuộc gọi giả lập (mục 3) | Đóng với mã 4403 khi kênh không ở `sim` |

Thứ tự xử lý `:take-over`: cập nhật phiên có điều kiện `taken_over_by IS NULL`; thành công thì `stop_playback`, gửi phần `thu_thap` nếu
chưa gửi, `transfer_to_agent(máy lẻ của người nhận)`, ghi `VOICE:TAKEN_OVER`. `TransferResult(ok=False)` thì đưa cuộc gọi về đầu hàng
và báo người nhận.

## 2. Sự kiện SSE

| Sự kiện | Khi nào | Dữ liệu |
|---|---|---|
| `voice.session` | Phiên đổi bước, có lượt mới, được nhận, kết thúc | Như một dòng của `GET /api/voice/sessions` |
| `voice.alert` | Cuộc gọi nhánh nguy hiểm chờ quá 2 phút `[Mục tiêu]` | `session_id`, `incident_id`, `ticket_code`, thời gian chờ |
| `voice.queue` | Mỗi 5 giây khi hàng thay đổi | Số cuộc chờ người, số phiên bot đang dùng, số cán bộ rảnh theo đường dây |

## 3. Luồng WebSocket của bản giả lập

Khách gửi: `{"type": "call", "line_id", "caller": "sdt-tong-hop-…"}`, `{"type": "audio", "seq", "b64"}` (một đoạn lời, kết thúc bằng
im lặng hoặc nút "nói xong"), `{"type": "text", "text", "confidence"}` (khi không có micro), `{"type": "dtmf", "digits"}`,
`{"type": "hangup"}`. Máy chủ gửi: `{"type": "play", "clips": [...], "text": "..."}`, `{"type": "listen", "max_s"}`,
`{"type": "transferred", "to": "can_bo"}`, `{"type": "ended", "by"}`. Mọi tin của máy chủ có `"simulated": true`.
