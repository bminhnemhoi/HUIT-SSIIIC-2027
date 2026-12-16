# Hợp đồng: hàm cổng tiếp nhận

Mã hiện có: `CommandCenter.ingest` ở `backend/src/cuunan/service/center.py:203-240`.

## GĐ0: thêm khóa idempotency

```text
def ingest(
    self, text, channel, received_at=None, *,
    sender_kind=SenderKind.KHONG_RO, phone=None, source_ref=None,
    idempotency_key: str | None = None,          # MỚI
) -> IngestResult
```

Hậu điều kiện:

1. `idempotency_key` rỗng: hành vi như hiện tại (trình phát lại không gửi khóa nên phát lại hai lần vẫn tạo đủ tin).
2. Cặp (`channel`, `idempotency_key`) đã gặp: không tạo `RawMessage`, không gọi đồ thị tiếp nhận, ghi một bản ghi
   `MSG:DUPLICATE`, trả lại `IngestResult` của lần đầu (cùng `msg_id`, `incident_id`, `ticket_code`).
3. Cặp chưa gặp: như hiện tại, rồi ghi cặp vào chỉ mục cùng lúc lưu tin (trong khóa kho).

Chỉ mục GĐ0 là một `dict[(Channel, str), IngestResult]` trong `backend/src/cuunan/store/memory.py`, xóa khi đặt lại kho.

## GĐ1: tách "nhận" khỏi "xử lý"

```text
def accept(self, item: IntakeItem) -> IntakeReceipt     # đồng bộ, không gọi mô hình, ≤ 5 giây [Mục tiêu]
    # 1 kiểm tin  2 idempotency  3 che số (HMAC)  4 lưu tin + biên nhận + dòng inbox trong MỘT giao dịch
    # 5 NOTIFY tiến trình nền; trả biên nhận

class IntakeWorker:                                     # chạy nền trong vòng đời ứng dụng
    def run_once(self) -> bool                          # lấy 1 dòng theo (process_rank, received_at), SKIP LOCKED
        # gọi đồ thị tiếp nhận (F03); trong CÙNG giao dịch ghi sự vụ: đặt processed_at, trỏ biên nhận tới sự vụ
```

`IntakeItem` là dạng chung của form, nhập tay và `ChannelUpdate` sau bước kiểm. `ingest` cũ được giữ làm hàm bao gọi
`accept` rồi `run_once` liền, để trình phát lại và kiểm thử cũ chạy đồng bộ như trước.

Lỗi khi xử lý: tăng `attempts`, ghi `last_error`, nhả dòng; sau 3 lần, sự vụ tạm được tạo ở hàng "Cần người xem" với văn
bản gốc (theo AG1 và F03), không bao giờ bỏ tin.
