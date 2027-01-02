# Quickstart: F03 — Supervisor: đồ thị xử lý có điểm lưu trạng thái và điểm dừng chờ người duyệt

Các lệnh chạy trong `backend/` (trừ khi ghi khác), ở chế độ OFFLINE, không cần mô hình đám mây hay mạng ngoài.

## GĐ0 (trước 16:00 11/12)

### Bước 1 — Kiểm thử khóa (AC-F03-01, AC-F03-02, AC-F03-05, AC-F03-06, AC-F03-07, AC-F03-11, AC-F03-12, AC-F03-15)

```bash
uv run pytest -q tests/test_supervisor_flow.py tests/test_supervisor_graph.py tests/test_supervisor_invalid_output.py
uv run pytest -q tests/test_dispatch_resume.py tests/test_periodic_checks.py
uv run pytest -q tests/test_center_flow.py tests/test_state_machine.py
```

Mong đợi: xanh. `test_periodic_tick_without_replay` chỉ xanh sau T015; nếu `test_unaccented_message_merges_into_existing`
đỏ thì ghi vào mục Hiện trạng và báo chủ F09.

### Bước 2 — Đo S1 trong buổi diễn tập rút mạng (AC-F03-04)

> Hiếu Ngô quyết 03/01/2027: bỏ buổi rút mạng trên laptop demo, theo đề nghị ở F12 T054. Số đo trên laptop demo vẫn là "chưa đo".

1. Sau khi F07-T010 làm nóng bộ đệm S1 trên laptop demo, rút cáp mạng hoặc tắt Wi-Fi.
2. Chạy:

```bash
CUUNAN_TIMING=1 uv run pytest -q -s tests/test_s1_timing.py
```

3. Ghi số giây in ra vào dòng AC-F03-04 của mục Hiện trạng với nhãn [Đã đo: …] và ngày đo.

## GĐ1 (sau User Story 2, 3 và 4)

### Bước 3 — Tắt giữa lúc chờ duyệt (AC-F03-03, AC-F03-10)

```bash
uv run pytest -q tests/test_restart_resume.py tests/test_dispatch_resume.py tests/store/test_store_contract.py
```

Thử tay với `CUUNAN_STORE_BACKEND=sqlite` và `CUUNAN_CHECKPOINT_BACKEND=sqlite`:

1. `uv run cuunan-api`; phát S1; ở danh tính "Người chỉ huy" bấm đề xuất điều động, chưa duyệt.
2. Tắt máy chủ (Ctrl+C), mở lại `uv run cuunan-api`. Phương án vẫn ở "chờ duyệt", sự vụ vẫn ở `PROPOSED`.
3. Duyệt. Mỗi sự vụ có đúng một bản ghi chuyển `PROPOSED → ASSIGNED`; hộp thư đi có một tin giao đội cho mỗi người đã báo của sự vụ, không tin nào lặp.
4. `curl -s http://127.0.0.1:8000/api/ledger/verify` trả chuỗi hợp lệ.

### Bước 4 — Hàng "Cần người xem" (AC-F03-02, AC-F03-08, AC-F03-09, AC-F03-13, AC-F03-14)

```bash
uv run pytest -q tests/test_needs_review.py tests/test_needs_review_api.py
curl -s "http://127.0.0.1:8000/api/needs-review?reason=sai_cau_truc" -H "X-Actor-Id: truc-xa-demo" -H "X-Actor-Role: truc_xa"
```

Mong đợi: mỗi mục có lý do tiếng Việt và số lần thử; sự vụ P1 vẫn ở hàng P1 kèm ghi chú.

### Bước 5 — Kiểm thử trình duyệt

```bash
cd web && pnpm exec playwright test e2e/needs-review.spec.ts
```

Các ca cần máy chủ trỏ vào mô hình giả do chính ca kiểm dựng; cách bật ghi ở đầu tệp. Ngày 25/12/2026 (Claude, Minh chưa
rà): hai ca đạt ở OFFLINE. Ô lọc theo lý do chưa có trên màn hình nên chưa kiểm (T023, T026).
