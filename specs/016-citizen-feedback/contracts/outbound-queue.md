# Hợp đồng: hàng đợi tin ra và người gửi tin, GĐ1

**Chủ spec**: Tiến (theo #2) | **Spec**: [../spec.md](../spec.md)

## Thông báo theo trạng thái (`CitizenNotifier`, `backend/src/cuunan/comms/notifier.py`)

```python
STATUS_TEMPLATES: dict[IncidentState, str] = {
    S.ASSIGNED: "DA_GIAO_DOI",
    S.EN_ROUTE: "DOI_DANG_DEN",      # hoặc DOI_DANG_DEN_ETA khi có giờ đến ước lượng
    S.CONFIRMED: "DA_XAC_MINH",
    S.BLOCKED: "PHAN_CONG_LAI",
    S.STALE: "CON_NGUY_HIEM",
    S.RESOLVED: "XAC_NHAN_AN_TOAN",
}

def on_transition(inc: Incident, prev: IncidentState, to: IncidentState, seq: int) -> list[OutboundItem]: ...
```

- Gọi sau mỗi `_walk` của `CommandCenter`, với trạng thái đích cuối của đường đi; trạng thái trung gian không sinh tin.
- Một tin cho mỗi người báo của sự vụ (theo biên nhận của F05), mỗi tin mang mã phiếu của người đó.
- Khóa chống gửi trùng: `sha256(contact_ref | incident_id | template_id | seq)`, `seq` là số thứ tự lần chuyển trạng thái.
- Tin của sự vụ có kênh `replay` vào hàng đợi với trạng thái `da_gui` ngay, không giao cho bộ nối (AC-F16-06).

## Tiến trình gửi (`OutboundWorker`, `backend/src/cuunan/comms/outbound.py`)

1. Lấy một dòng `cho_gui` có `next_attempt_at ≤ bây giờ` bằng `FOR UPDATE SKIP LOCKED`.
2. Gọi `ChannelAdapter.send(message)` của kênh (giao diện của F05). Kênh SMS gửi trường `sms` của mẫu.
3. Thành công: `da_gui`. Lỗi tạm thời: `attempts += 1`, `next_attempt_at` theo dãy 5 giây, 30 giây, 2 phút, 10 phút.
4. Lỗi hẳn hoặc hết 5 lượt: nếu người báo có số, kênh chưa phải SMS và có bộ nối SMS thì **chính dòng đó** chuyển sang
   kênh SMS (`fallback_used = true`, đếm lượt lại từ 0); không thì `chua_gui_duoc`, ghi `OUTBOX:FAILED`, bàn trực thấy.
5. Chế độ OFFLINE: tiến trình không chạy; tin nằm ở `cho_gui` và hiện trong hộp thư đi trên bàn trực.

Cập nhật 19/12 (Claude, Minh chưa rà), bản bộ nhớ ở `backend/src/cuunan/comms/outbound.py`:

- **Đổi dòng thay vì thêm dòng ở bước 4.** Một tin vẫn là một dòng với một khóa chống gửi trùng, và bộ lọc "chưa gửi
  được" không hiện tin đã tới nơi qua SMS.
- **Dòng nào vào hàng.** Tin của kênh đẩy (Zalo, SMS, Telegram) có khóa liên lạc thì `cho_gui`; tin phát lại thì `da_gui`
  ngay. Tin trang web và tin không có khóa liên lạc không có kênh đẩy, nên chỉ ở hộp thư đi. "Có số" nghĩa là khóa liên
  lạc trỏ tới một số trong kho PII; khóa của bộ nối Zalo thì không.
- **Bản SMS.** Mỗi dòng mang `sms`: câu đã duyệt đã điền khe, bỏ dấu, một dòng, thay dòng tin tự động bằng
  "Tin tu dong. Khan cap goi 112." (câu Vai A đã duyệt cho tin điểm danh ngày 19/12). Bộ nối SMS gửi trường này.
- **Khóa.** Tiến trình gọi `MemoryOutbox` dưới khóa của kho, nên kho SQLite giữ hàng đợi qua lần tắt máy. Dòng đang gửi
  dở (`dang_gui`) về `cho_gui` khi nạp lại: có thể gửi lại một lần. Bản Postgres (T039) mới khóa được đúng một lần.

Cập nhật 24/12 (Claude, Minh chưa rà), chi tiết ở `specs/030-zalo-oa-sms/contracts/send-routing.md` mục 2:

- **Bước 1** lấy dòng theo mức hiện tại của sự vụ (P1 trước) rồi thứ tự vào hàng. **Bước 5**: ở OFFLINE tiến trình vẫn chạy với kênh không
  cần Internet (SMS); tin của kênh khác nằm chờ.
- **`chua_gui_duoc` có hai nghĩa.** Hết đường gửi, hoặc tin của sự vụ P1 đã chờ quá 10 phút `[Mục tiêu]` (`overdue`) và vẫn đang được thử.
  Cả hai đều chỉ ghi một `OUTBOX:FAILED` cho mỗi tin.
- **`da_thay`**: đã có tin trạng thái mới hơn cho cùng người báo và sự vụ.

Cập nhật 22/12 (Claude, Minh chưa rà), bản Postgres ở `backend/src/cuunan/comms/pg_outbound.py`, bảng `citizen_outbox`
của `infra/db/schema.sql`:

- **Cùng giao diện với bản bộ nhớ** (`add`, `items`, `save`, `due`), nên `OutboundWorker` chạy nguyên vẹn; thêm `add_all`
  ghi mọi tin của một lần chuyển trạng thái trong một giao dịch.
- **Giữ dòng.** `due` chọn dòng đến hạn bằng `FOR UPDATE SKIP LOCKED` và đổi sang `dang_gui` kèm `claimed_at` trong cùng một
  câu lệnh: hai tiến trình gửi không lấy cùng một dòng, dòng đang bị khóa thì bỏ qua chứ không chờ.
- **Tiến trình dừng giữa chừng.** Dòng `dang_gui` giữ quá `CLAIM_LEASE` (2 phút) được tiến trình khác lấy lại; dòng `da_gui`
  không bao giờ bị lấy lại. Còn một khe: tiến trình dừng sau khi bộ nối nhận tin mà trước khi ghi `da_gui` thì tin đó được
  gửi lại một lần. Bộ nối nhận cả khóa chống gửi trùng, nên bộ nối thật (F30) bỏ được lần lặp.
- **Giờ** theo đồng hồ của ứng dụng (giờ kịch bản khi phát lại), không theo `now()` của CSDL.
- **Quyền.** Tài khoản ứng dụng đọc, thêm, sửa; không xóa được dòng.
- **Chưa có:** tin vào hàng trong cùng giao dịch với lần đổi trạng thái của sự vụ, vì kho sự vụ lúc chạy còn ở SQLite.
  Khi kho sự vụ chuyển sang Postgres (F27), hai việc dùng chung giao dịch của `add_all`.
- **Bàn trực đọc** `GET /api/outbox/delivery?status=chua_gui_duoc`. Mỗi dòng gồm mã phiếu, mã mẫu, kênh, trạng thái, số
  lượt, đã rơi về SMS chưa, và `simulated` (bộ nối giả lập, hiện nhãn "mô phỏng"), kèm số dòng theo trạng thái. Không có
  khóa liên lạc, số hay nội dung tin. Quyền `outbox.read`.
- **`OUTBOX:FAILED`** mang `template_id`, `attempts`, `channel`.
- **Tin hỏi chọn mã** (`CHON_MA`) liệt kê tối đa 5 mã để bản SMS vừa 160 ký tự; bộ định tuyến vẫn nhận mọi mã đang mở
  của số đó.

## Bộ nối mẫu tin nhà cung cấp

Giao diện `TemplateMessageAdapter.send_template(template_ref, slots, contact_ref)`; bản giả lập
`backend/src/cuunan/comms/channels/fake_template.py` trả "chưa duyệt" theo cấu hình để kiểm AC-F16-19. Bản thật thuộc F30.
