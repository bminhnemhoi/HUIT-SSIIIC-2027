# Hợp đồng: hàng "Cần người xem", giao diện kho và điểm lưu

**Chủ spec**: Hiếu Yuto (theo #13 mục 10) | **Spec**: [../spec.md](../spec.md) | **Mô hình**: [../data-model.md](../data-model.md)

Danh tính: GĐ0 theo hai tiêu đề demo (`backend/src/cuunan/api/deps.py:27-37`); GĐ1 theo phiên đăng nhập của F26. Điểm
vào mới có dòng trong bảng quyền của F26 (T030). Thông báo tiếng Việt có dấu.

## 1. `GET /api/needs-review` (GĐ1)

Tham số: `reason` (một trong các lý do ở data-model.md mục 1, tùy chọn), `status` (mặc định `mo`).

Trả danh sách `{item_id, msg_id, incident_id, ticket_code, reason, reason_vi, attempts, priority_at_flag, status, created_at,
text_redacted}`, mới nhất trước. `priority_at_flag` là null khi người xem chưa chọn mức ở chế độ đánh giá độc lập (F13). `text_redacted` là văn bản tin đã che số (`RawMessage.text`), không có số điện thoại.

Quyền: `truc_xa`, `chi_huy`, `quan_tri`. Vai khác: 403, ghi `AUTH:TU_CHOI` theo F26.

## 2. `POST /api/needs-review/{item_id}/rerun` (GĐ1)

Chạy lại luồng tiếp nhận cho tin của mục, mã luồng mới `msg:<msg_id>:r<n>`, giữ tin gốc. Sự vụ đã có thì cập nhật, không
tạo sự vụ thứ hai.

| Mã | Khi nào | Thân trả về |
|---|---|---|
| 200 | chạy lại xong | `{item_id, status: "da_chay_lai", new_item_id | null, incident_id}`; `new_item_id` có khi vẫn lỗi; ghi `NEEDS_REVIEW:CHAY_LAI` |
| 403 | vai không được phép | theo F26 |
| 404 | không có mục | "Không tìm thấy mục cần xem." |
| 409 | mục không còn `mo`, hoặc đang được chạy lại | "Mục này đã được chạy lại hoặc đã đóng." |
| 409 | đang dừng tự động hóa (F13 US6) | "Đang dừng tự động hóa: không gọi mô hình, chưa chạy lại được." |

Quyền: `truc_xa`, `chi_huy`.

Chạy lại dựng lại sự vụ từ các tin, giữ trường người trực đã sửa và vị trí đã ghim; không gửi lại tin cho người dân; sàn P1 giữ
nguyên. Chi tiết và danh sách sự vụ có `needs_review`: `{item_id, reason, reason_vi}` của mục còn mở, hoặc null.

## 3. `POST /api/dispatch/{plan_id}/decision` (đã có; GĐ1 đổi thông báo)

| Mã | Khi nào | Thân trả về |
|---|---|---|
| 409 | phương án đã có quyết định (người thứ hai, hoặc gửi lại) | `{"code": "PLAN:DA_CO_QUYET_DINH", "message_vi": "Phương án này đã có quyết định lúc {giờ:phút}: kế hoạch không còn chờ duyệt.", "detail": …}` (`detail` bằng `message_vi`, cho web hiện có); giờ Việt Nam; không tác dụng phụ |
| 409 | điểm lưu của phương án không đọc lại được sau khi khởi động, và lệnh có duyệt ít nhất một sự vụ | `{"detail": "…không duyệt được…"}`; gửi `approve: []` để trả sự vụ về hàng chờ |

## 4. Giao diện kho (`backend/src/cuunan/store/`, GĐ1)

`MemoryStore` là giao diện: các bảng, `lock`, `emit`, `events_since`, `reset`. `SqliteStore(MemoryStore)` đọc và ghi trên
bộ nhớ y như vậy, thêm bản chép xuống đĩa. Không có `base.py` riêng: hai bản dùng chung mã nên không thể lệch nhau.

```text
durable: bool                                   # dữ liệu còn sau khi tắt
restored: bool                                  # vừa nạp lại phiên trước
write_ok: bool                                  # lần ghi đĩa gần nhất có được không
attach(name, kind, live, restore, *, mutable, pair)   # trạng thái phiên ngoài các bảng, đi cùng giao dịch
peek(name), commit(), close(commit=True)
```

Khóa kho (`CommitLock`) chép thay đổi ngay trước khi nhả ở lớp ngoài cùng: không chỗ ghi nào phải gọi "lưu". `sqlite3` mở
với `journal_mode=WAL`, `locking_mode=EXCLUSIVE`, `secure_delete=ON`. Bộ kiểm thử hợp đồng chung
`backend/tests/store/test_store_contract.py` chạy trên cả hai bản.

## 5. Chọn điểm lưu (`backend/src/cuunan/store/checkpoints.py`, GĐ1)

```text
def open_checkpointer(backend, path, *, sync) -> BaseCheckpointSaver
    # memory  → InMemorySaver()
    # sqlite  → SqliteSaver trên <state_dir>/checkpoints.sqlite; tệp hỏng được cất sang tên khác, mở tệp mới
```

Ở `store/` chứ không ở `graph/`, vì chỉ lớp lưu trữ được nhập `sqlite3` (ADR-0005). Ba hàm `build_*_graph` nhận checkpointer từ đối số thay vì tự tạo `InMemorySaver`.
