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
4. Lỗi hẳn hoặc hết 5 lượt: nếu người báo có số và kênh chưa phải SMS thì tạo dòng mới kênh SMS (`fallback_used = true`);
   không thì `chua_gui_duoc`, ghi `OUTBOX:FAILED`, bàn trực thấy.
5. Chế độ OFFLINE: tiến trình không chạy; tin nằm ở `cho_gui` và hiện trong hộp thư đi trên bàn trực.

## Bộ nối mẫu tin nhà cung cấp

Giao diện `TemplateMessageAdapter.send_template(template_ref, slots, contact_ref)`; bản giả lập
`backend/src/cuunan/comms/channels/fake_template.py` trả "chưa duyệt" theo cấu hình để kiểm AC-F16-19. Bản thật thuộc F30.
