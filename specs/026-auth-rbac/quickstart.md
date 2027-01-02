# Quickstart: F26 — Xác thực và phân quyền theo vai trò

Các lệnh chạy trong `backend/` (trừ khi ghi khác), ở chế độ OFFLINE.

## GĐ0 (trước 16:00 11/12)

### Bước 1 — Các ô đang đúng của ma trận (AC-F26-01, AC-F26-04 phần GĐ0)

```bash
uv run pytest -q tests/test_rbac_matrix_gd0.py tests/test_api.py::test_actions_need_identity_and_role
```

Mong đợi: xanh. `truc_xa`, `doi_truong`, `quan_tri` duyệt phương án điều động thì 403; `chi_huy` thì 200.

### Bước 2 — Tác nhân trong nhật ký (AC-F26-03, AC-F26-06, AC-F26-07)

```bash
uv run pytest -q tests/test_ledger_actors.py
```

Mong đợi: xanh; 0 bản ghi của thao tác người mang tác nhân `system`.

## GĐ1 (sau User Story 3 đến 5)

### Bước 3 — Thêm tài khoản và đăng nhập

```bash
uv run cuunan-account add --user-id cb-chihuy-xa-a --name "Chỉ huy xã A" --role chi_huy --commune <mã xã A> --by <mã quản trị>
uv run cuunan-account add --user-id cb-chihuy-xa-b --name "Chỉ huy xã B" --role chi_huy --commune <mã xã B> --by <mã quản trị>
```

Lệnh hỏi mật khẩu hai lần; khi chạy bằng script thì thêm `--password-stdin` và đưa mật khẩu vào đầu vào chuẩn. Tệp tài khoản
chỉ giữ mã băm. Khởi động lại máy chủ sau khi thêm tài khoản.

Đặt `CUUNAN_AUTH_MODE=login` và `CUUNAN_SESSION_SECRET` trong `backend/.env`, chạy `uv run cuunan-api`, rồi trong
`web/`: `pnpm dev`. Mở `http://localhost:3000`, đăng nhập bằng `cb-chihuy-xa-a`. Mong đợi: thanh trạng thái hiện mã người
và vai; tiêu đề `X-Actor-Role` gửi tay bị bỏ qua.

### Bước 4 — Phạm vi xã (AC-F26-02)

Mở một sự vụ của xã B bằng tài khoản xã A. Mong đợi: 403 "Sự vụ này không thuộc xã (hoặc đội) bạn phụ trách"; nhật ký có
`AUTH:TU_CHOI`.

### Bước 5 — Xác thực lại khi duyệt (AC-F26-16)

Bấm duyệt một phương án điều động. Mong đợi: hộp nhập lại mật khẩu; nhập đúng thì phương án được duyệt và nhật ký có
`AUTH:XAC_THUC_LAI` rồi `PLAN:DA_DUYET`.

### Bước 6 — Khóa tạm và điểm vào

Đăng nhập sai 5 lần liên tiếp. Mong đợi: lần sau trả 423 và nhật ký có `AUTH:KHOA_TAM`. Cuối cùng chạy
`uv run pytest -q tests/test_rbac_routes.py`: mọi điểm vào ngoài danh sách công khai có kiểm quyền;
`curl -s http://127.0.0.1:8000/api/ledger/verify` (kèm cookie phiên) trả chuỗi hợp lệ.
