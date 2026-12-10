# Hợp đồng: khối `tracing` trong `GET /health` (F25, AC-F25-16)

**Nơi cài**: `backend/src/cuunan/api/main.py` (hàm `health`, hiện ở dòng 90–108). Thêm một khóa, không đổi khóa cũ, nên
`backend/tests/test_api.py::test_health_and_meta` vẫn xanh và web không phải sinh lại kiểu ngay (chạy `pnpm gen:api` khi
bàn trực cần hiển thị).

## Dạng phản hồi (phần thêm)

```json
{
  "tracing": {
    "state": "mat_ket_noi",
    "endpoint_kind": "may_cuc_bo",
    "first_error_at": "2026-12-20T09:15:02+07:00",
    "dropped_spans": 42,
    "dropped_attrs": 0
  }
}
```

| Trường | Kiểu | Giá trị |
|---|---|---|
| `state` | chuỗi | `tat` (mặc định), `dang_gui`, `mat_ket_noi`, `tu_choi_dich` (đích không hợp lệ, AC-F25-12), `thieu_goi` (bật nhưng chưa cài nhóm phụ thuộc `obs`) |
| `endpoint_kind` | chuỗi hoặc `null` | `may_cuc_bo`, `danh_sach_cho_phep`, `khong_hop_le`; `null` khi `tat` |
| `first_error_at` | thời điểm ISO 8601 hoặc `null` | lần gửi lỗi đầu tiên của đợt mất kết nối hiện tại |
| `dropped_spans` | số nguyên ≥ 0 | đoạn bị bỏ do gửi lỗi hoặc hàng đợi đầy, từ lúc khởi động |
| `dropped_attrs` | số nguyên ≥ 0 | thuộc tính bị bỏ vì khóa ngoài danh sách cho phép; khác 0 là lỗi lập trình |

## Không bao giờ có trong phản hồi

- địa chỉ đầy đủ của đích gửi vết, tên máy trong danh sách cho phép;
- tiêu đề xác thực hay khóa của dịch vụ truy vết (`CUUNAN_TRACE_HEADERS`).

## Kiểm thử

- `backend/tests/test_api.py::test_health_reports_tracing_state` (sẽ viết ở T019): ba ca `tat`, `dang_gui` (bộ nhận
  trong bộ nhớ), `mat_ket_noi` (đích là cổng không có dịch vụ); khẳng định không có chuỗi khóa thử trong phản hồi.
