# Quickstart: F17 — Báo cáo tình hình và xuất CAP 1.2

Các lệnh chạy trong `backend/` (trừ khi ghi khác), ở chế độ OFFLINE, không cần mô hình đám mây hay mạng ngoài.

## GĐ0 (trước 16:00 11/12)

### Bước 1 — Kiểm thử khóa (AC-F17-01, AC-F17-04, AC-F17-05, AC-F17-11, AC-F17-12)

```bash
uv run pytest -q tests/test_sitrep_numbers.py tests/test_cap_structure.py tests/test_report_privacy.py
uv run pytest -q tests/test_api.py::test_reports_and_ledger tests/policy/test_pol_006_report_release.py
```

Mong đợi: tất cả xanh, trừ `test_cap_radius_from_location_uncertainty` chỉ xanh sau T020 (cần F08-T016). Sau khi F18-T024
gộp, chạy thêm `uv run pytest -q tests/test_api.py::test_cap_export_requires_commander` cho AC-F17-03, AC-F17-07,
AC-F17-08 (T010).

### Bước 2 — Màn báo cáo, rút mạng

1. Rút cáp mạng hoặc tắt Wi-Fi. `uv run cuunan-api`, rồi trong `web/`: `pnpm dev`; mở `http://localhost:3000`.
2. Phát S1 từ màn Diễn tập, mở màn Báo cáo. Sitrep có đủ tám mục, dòng cuối nhắc chỉ huy ký duyệt.
3. Ở danh tính "Cán bộ trực xã", bấm "Tải CAP 1.2": sau F18-T025 thấy "Lá chắn chính sách: cần người có thẩm quyền".
4. Đổi danh tính "Người chỉ huy", tải lại: tệp có `<status>Exercise</status>`, `<language>vi-VN</language>`,
   `<scope>Restricted</scope>`; không có số điện thoại hay tên người.
5. `curl -s http://127.0.0.1:8000/api/ledger/verify` trả chuỗi hợp lệ.

## GĐ1 (sau User Story 1, 2 và 6)

Các bước dưới dùng đăng nhập của F26; ví dụ ghi danh tính demo cho dễ đọc.

### Bước 3 — Nháp, thử xuất, duyệt, xuất (AC-F17-03, AC-F17-07 đến AC-F17-10)

```bash
uv run pytest -q tests/test_report_contracts.py tests/test_report_approval.py
H='-H X-Actor-Id:truc-xa-demo -H X-Actor-Role:truc_xa'
R=$(curl -s -X POST http://127.0.0.1:8000/api/reports/drafts $H | python -c "import sys,json;d=json.load(sys.stdin);print(d['report_id'],d['fingerprint'])")
set -- $R
curl -s -o /dev/null -w "%{http_code}\n" "http://127.0.0.1:8000/api/reports/$1/export?format=cap&audience=ben_ngoai" $H
curl -s -X POST "http://127.0.0.1:8000/api/reports/$1/approve" -H "X-Actor-Id: chi-huy-demo" -H "X-Actor-Role: chi_huy" \
  -H "Content-Type: application/json" -d "{\"fingerprint\": \"$2\"}"
curl -s "http://127.0.0.1:8000/api/reports/$1/export?format=cap&audience=ben_ngoai" -H "X-Actor-Id: chi-huy-demo" -H "X-Actor-Role: chi_huy" | head -5
```

Mong đợi: lần xuất đầu trả 403; duyệt trả 200; lần xuất sau trả tệp. Gửi thêm một tin rồi xuất lại bản cũ: vẫn đúng nội
dung cũ.

### Bước 4 — Lược đồ OASIS và vòng đời (AC-F17-02)

```bash
uv run pytest -q tests/test_cap_schema.py tests/test_cap_lifecycle.py tests/test_cap_structure.py
```

Mong đợi: xanh, không có yêu cầu mạng nào trong lúc chạy.

### Bước 5 — Neo nhật ký (AC-F17-16, AC-F17-17)

```bash
uv run pytest -q tests/test_report_anchor.py
curl -s http://127.0.0.1:8000/api/reports/<report_id>/anchor-check -H "X-Actor-Id: chi-huy-demo" -H "X-Actor-Role: chi_huy"
```

Mong đợi: `result` là `ok` khi nhật ký chưa bị sửa; kiểm thử sửa một bản ghi thì nhận `mismatch` kèm `first_bad_seq`.

### Bước 6 — Văn viết lại và mẫu (AC-F17-06, AC-F17-13 đến AC-F17-15)

```bash
uv run pytest -q tests/test_sitrep_rewrite.py tests/test_sitrep_template.py
```

### Bước 7 — Kiểm thử trình duyệt

```bash
cd web && pnpm exec playwright test e2e/reports.spec.ts
```
