# Hợp đồng: định tuyến câu trả lời ngắn (`ReplyRouter`), GĐ1

**Chủ spec**: Tiến (theo #2) | **Spec**: [../spec.md](../spec.md)

Đặt ở `backend/src/cuunan/comms/replies.py`. Hàm `accept` của cổng F05 gọi `try_route` trước khi đưa tin vào hàng đợi xử lý.

## Giao diện

```python
class ReplyRouter:
    def parse(self, text: str) -> ParsedReply | None: ...
    def try_route(self, *, text: str, contact_ref: str | None, channel: Channel, at: datetime) -> RouteResult: ...

ParsedReply = an_toan | con_nguy_hiem | pin(pct: int) | chon_ma(code: str)

RouteResult:
  ROUTED(incident_id, reply_id)        # đã ghi câu trả lời, không đưa vào hàng đợi xử lý
  ASKED_TO_CHOOSE(ticket_codes)        # đã gửi mẫu CHON_MA, không đưa vào hàng đợi xử lý
  NOT_A_REPLY                          # cổng xử lý như tin mới
```

## Quy tắc

1. `parse`: bỏ dấu, viết thường, gộp khoảng trắng, bỏ dấu `.` `,` `!` và một tiếng đệm ("ạ", "nha", "nhé") ở cuối câu; so khớp nguyên câu với danh sách từ khóa đã duyệt (spec mục Giả định),
   hoặc mẫu pin ("15", "pin còn 15", "còn 15%", "15 phần trăm") với số trong 0–100; "còn 15" không có "pin" hay "%" thì không nhận. Câu dài hơn 40 ký tự không bao giờ là câu trả lời.
2. `try_route` chỉ nhận khi `contact_ref` có ít nhất một dòng `reply_prompt` trong 24 giờ cho sự vụ chưa `RESOLVED`.
3. Một sự vụ khớp: ghi `CitizenReply`, rồi
   - `an_toan`: ở `STALE` thì ghi lời báo và đưa vào danh sách gọi lại, không tự đóng; khác thì thêm bằng chứng "người dân báo đã an toàn" và đưa vào hàng chờ
     duyệt của F13.
   - `con_nguy_hiem`: ở `STALE` thì `STALE → TRIAGED`; khác thì ghi và báo bàn trực (`service/citizen_danger.py`).
   - `pin`: ghi `LastSeen` (câu mới hơn ghi đè) và làm mới sự vụ trên bàn trực (`incident.upserted`); không đổi trạng
     thái, không đổi ưu tiên.
4. Nhiều sự vụ khớp: gửi `CHON_MA` liệt kê mã; câu trả lời tiếp theo dạng mã phiếu được ghi `chon_ma` và áp lại câu trả lời
   đang chờ cho sự vụ đã chọn.
5. Không bao giờ đóng sự vụ khi không chắc thuộc sự vụ nào.

Cập nhật 19/12 (Claude, Minh chưa rà): dòng `reply_prompt` được ghi sau tin `CON_NGUY_HIEM` và sau tin `HOI_PIN` (chỉ
gửi theo tin của chính người gặp nạn, một lần mỗi sự vụ). Dòng `reply_prompt` còn sống trong phiên, chưa lưu xuống kho.

## Kiểm thử

`backend/tests/test_reply_router.py` (T034–T037).
