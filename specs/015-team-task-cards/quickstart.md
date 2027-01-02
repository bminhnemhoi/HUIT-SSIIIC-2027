# Quickstart: F15 — Thẻ nhiệm vụ cho đội cứu hộ

Các lệnh chạy trong `backend/` (trừ khi ghi khác), ở chế độ OFFLINE, không cần mô hình đám mây hay mạng ngoài.

## GĐ0 (trước 16:00 11/12)

### Bước 1 — Ba kiểm thử khóa (AC-F15-02, AC-F15-03, AC-F15-08, AC-F15-09, AC-F15-13, AC-F15-15)

```bash
uv run pytest -q tests/test_team_buttons.py tests/test_contact_visibility.py tests/test_team_citizen_messages.py
uv run pytest -q tests/test_center_flow.py
```

Mong đợi: tất cả xanh trên mã hiện tại. Sau khi F18-T023 gộp, chạy thêm
`uv run pytest -q tests/policy/test_pol_009_no_eta_before_en_route.py` cho AC-F15-14 (T022).

### Bước 2 — Luồng giao đội trên giao diện, rút mạng

1. Rút cáp mạng hoặc tắt Wi-Fi. `uv run cuunan-api`, rồi trong `web/`: `pnpm dev`; mở `http://localhost:3000`.
2. Phát S1 từ màn Diễn tập. Ở danh tính "Cán bộ trực xã", bấm đề xuất điều động; thử duyệt: bị chặn (POL-004).
3. Đổi danh tính "Người chỉ huy", duyệt phương án. Hộp thư đi có tin `DA_GIAO_DOI`; chưa có tin `DOI_DANG_DEN`.
4. Đổi danh tính "Đội trưởng", mở trang Đội, chọn đội có nhiệm vụ, bấm Nhận. Hộp thư đi có thêm một tin `DOI_DANG_DEN`
   (hoặc `DOI_DANG_DEN_ETA` khi có giờ ước tính) kết thúc bằng dòng tin tự động; sự vụ ở `EN_ROUTE`.
5. Bấm "Không tiếp cận được" kèm ghi chú với một nhiệm vụ khác: sự vụ về hàng chờ, nhật ký có ghi chú, đội về
   "sẵn sàng" nếu không còn việc nào khác.
6. Không màn nào hiện số điện thoại của người dân. `curl -s http://127.0.0.1:8000/api/ledger/verify` trả chuỗi hợp lệ.

## GĐ1 (sau User Story 1, 3 và 6)

Các bước dưới dùng đăng nhập của F26; ví dụ ghi danh tính demo cho dễ đọc.

### Bước 3 — Thẻ sinh một lần (AC-F15-01, AC-F15-04, AC-F15-05)

```bash
uv run pytest -q tests/test_task_cards.py tests/test_task_card_idempotency.py tests/test_task_card_updates.py
curl -s http://127.0.0.1:8000/api/teams/<team_id>/cards -H "X-Actor-Id: doi-truong-demo" -H "X-Actor-Role: doi_truong"
```

Mong đợi: mỗi sự vụ đã duyệt có đúng một thẻ `hieu_luc` cho đội được giao; trường thiếu hiện "chưa có"; thẻ không có số
điện thoại.

### Bước 4 — Đã tới và bấm sai lúc (AC-F15-07, AC-F15-10)

```bash
uv run pytest -q tests/test_team_arrived.py
```

Trên giao diện: chưa "Nhận" thì thẻ không có nút "Đã tới"; gọi thẳng API lúc đó trả 409 "Bấm Nhận trước khi báo tiến độ.".
Sau "Nhận" thì bấm được "Đã tới" và bàn trực thấy giờ tới.

### Bước 5 — Phạm vi đội và xem số (AC-F15-03, AC-F15-11, AC-F15-12)

```bash
uv run pytest -q tests/test_contact_assigned_team.py tests/test_team_scope_buttons.py tests/test_team_scope_support.py tests/test_team_cards_api.py
```

Đăng nhập đội trưởng đội A: "Xem số" hiện số, nhật ký có `CONTACT:XEM` chỉ mang mã thẻ và mã tin. Đăng nhập đội trưởng đội B:
không thấy thẻ của đội A, bấm Nhận bị từ chối, nhật ký có `AUTH:TU_CHOI`.

### Bước 6 — Kênh đội và dấu "đã kiểm tra" (AC-F15-16 đến AC-F15-19)

```bash
uv run pytest -q tests/test_team_channel.py tests/test_card_household_check.py
```

Trên giao diện: thẻ ghi "mô phỏng" khi dùng bản mô phỏng kênh; đánh dấu một hộ "Đã kiểm tra" thì hàng rà soát của F38 không
còn hộ đó.

### Bước 7 — Kiểm thử trình duyệt

```bash
cd web && pnpm exec playwright test e2e/field-card.spec.ts
```

Mong đợi: xanh khi chặn mọi yêu cầu ra ngoài, như `web/e2e/smoke.spec.ts`. Ca đăng nhập chỉ chạy khi web và API ở chế độ
`login`, với `NEXT_PUBLIC_AUTH_MODE=login` và các biến `FIELD_CONTACT_TEST_USER`, `FIELD_CONTACT_TEST_OTHER_USER`,
`FIELD_CONTACT_TEST_COMMANDER`, `FIELD_CONTACT_TEST_PASSWORD` (ba tài khoản tổng hợp chung mật khẩu thử: đội trưởng hai đội
khác nhau và người chỉ huy).
