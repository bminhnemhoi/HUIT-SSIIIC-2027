# Hợp đồng: luồng đợt điểm danh, định tuyến câu trả lời, bộ giả lập (GĐ1)

**Chủ spec**: Tiến (theo #2) | **Spec**: [../spec.md](../spec.md)

Đặt ở `backend/src/cuunan/checkin/`. `CommandCenter` giữ một `CheckInService` dùng chung khóa, đồng hồ và nhật ký.

## Giao diện

```python
class CheckInService:
    def draft(self, area: AreaSpec, event_kind: EventKind, deadline_minutes: int, actor: Actor) -> CheckInRound
    def preview(self, round_id: str) -> CheckInPreview
    def approve(self, round_id: str, actor: Actor) -> ApproveResult       # (round, queued: int)
    def cancel(self, round_id: str, reason: str, actor: Actor) -> CheckInRound
    def close(self, round_id: str, actor: Actor) -> CheckInRound
    def on_delivered(self, round_id: str, household_id: str, at: datetime) -> None   # hàng đợi tin ra gọi
    def on_failed(self, round_id: str, household_id: str) -> None                    # hàng đợi tin ra gọi
    def close_due(self, now: datetime) -> list[str]                                  # tick gọi
    def summary(self, round_id: str) -> CheckInSummary

def parse_checkin_reply(text: str) -> Literal["on", "can_giup", "da_so_tan"] | None
def apply_household_hint(req: ExtractedRequest, msg_id: str) -> ExtractedRequest
```

## `approve` theo thứ tự

1. Kiểm vai `chi_huy`; khác thì `PermissionError` (403).
2. Đợt phải ở `nhap`; tính lại bản xem trước (dữ liệu có thể đổi từ lúc soạn); không có người nhận thì 409.
3. Dựng tin `DIEM_DANH` cho từng người nhận; với mỗi tin gọi cổng chính sách với `ProposedAction(GUI_TIN_DAN, kind =
   "diem_danh", round_id, approver_id, approver_role)`. Một tin bị "hỏi người" hoặc "chặn" thì dừng cả đợt, không tin nào vào
   hàng đợi, trả 422 kèm lý do (mẫu thiếu người duyệt là trường hợp thường gặp, AC-F32-10).
4. Trong một giao dịch: chuyển đợt sang `da_duyet`, tạo `CheckInTarget`, xếp các `OutboundItem` với khóa chống gửi trùng
   `sha256(contact_ref | round_id | template_id | 0)`, ghi `reply_prompt` (`kind = diem_danh`), ghi `CHECKIN:APPROVED`.
5. Đợt mở trong phát lại hoặc diễn tập: mọi người nhận phải ở bộ nối giả lập; hàm chặn tin phát lại của F16 vẫn là lớp thứ hai.

## Định tuyến câu trả lời

Định tuyến câu trả lời ngắn của F16 tìm câu hỏi gần nhất còn hiệu lực của liên hệ. Câu hỏi đó có `kind = diem_danh` thì gọi
`CheckInService.route(text, contact_ref, channel, at, msg_id)`:

| `parse_checkin_reply` | Việc làm | Kết quả của router F16 |
|---|---|---|
| `on` | `record_status(o_lai_an_toan, dan_tra_loi)` của F38; F38 từ chối vì hộ có sự vụ mở thì thêm bằng chứng vào sự vụ và đưa vào hàng chờ duyệt của F13 | `ROUTED` (tin không vào hàng đợi xử lý) |
| `da_so_tan` | `record_status(da_so_tan, dan_tra_loi)` | `ROUTED` |
| `can_giup` | ghi `checkin_message_link(msg_id, household_id, round_id)` | `NOT_A_REPLY` (cổng xử lý như tin mới, `apply_household_hint` chạy sau trích xuất) |
| `None` | ghi `checkin_message_link`, kết quả `tra_loi_khac` | `NOT_A_REPLY` |

Mọi nhánh ghi `CheckInReply` và `CHECKIN:REPLY`, cập nhật `CheckInTarget.result` (câu sau thay câu trước) và phát sự kiện SSE.
Đợt đã đóng dưới 24 giờ: nhánh `on`, `da_so_tan` vẫn chạy và đặt `late = True`; quá 24 giờ thì router F16 không còn câu hỏi
hiệu lực và tin đi vào cổng như tin mới.

## Hết hạn

`close_due(now)` đóng mọi đợt `dang_cho` có `first_delivered_at + deadline ≤ now` với `close_reason = het_han`, ghi
`CHECKIN:CLOSED`. Không ghi sự kiện sổ hộ nào cho người nhận `chua_tra_loi` (AC-F32-04, AC-F32-18). Hàng rà soát của F38 đọc
`CheckInTarget` để thêm "không trả lời điểm danh lúc HH:MM" vào lý do.

## Bộ giả lập trả lời

```python
class CheckInSimulator:
    def __init__(self, seed: int, distribution: Mapping[str, float] | None = None,
                 delay_minutes: tuple[int, int] = (1, 15)) -> None
    def schedule(self, round: CheckInRound, targets: list[CheckInTarget]) -> list[ScheduledReply]
```

- Từ chối (`ValueError`) khi một người nhận không ở bộ nối giả lập (AC-F32-24).
- Thứ tự sinh: xếp người nhận theo mã hộ, rồi rút ngẫu nhiên theo hạt giống; cùng hạt giống cho cùng kết quả (AC-F32-23).
- Câu trả lời đến hạn được gửi bằng hàm nhận tin của F05 với bộ nối giả lập, cờ `simulated`; câu "trả lời khác" lấy từ danh
  sách câu tổng hợp có dấu và không dấu trong `data/reference/checkin_sim_replies.json`.
