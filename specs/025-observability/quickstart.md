# Quickstart: kiểm chứng F25 — Quan sát và truy vết

**Ngày**: 2026-12-10 | **Spec**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md)

Lệnh gốc lấy nguyên từ `AGENTS.md` mục 8. Biến và tùy chọn có ghi "(mới, sau Txxx)" chưa có trong mã ở commit
`f79e2cc`; chạy được sau khi việc đó xong. Trên Windows đặt `PYTHONIOENCODING=utf-8` khi chạy script in tiếng Việt.
Mọi tin là dữ liệu tổng hợp.

## 0. Kiểm cấu trúc gói spec (chạy được ngay)

```bash
python tools/check_specs.py --strict specs/025-observability
```

Mong đợi: dòng cuối "check_specs: đã kiểm 1 thư mục spec (1 đầy đủ, 0 nháp), 0 lỗi, …".

## 1. Kiểm thử tự động (không cần dịch vụ truy vết)

```bash
cd backend
uv sync                                   # cài phụ thuộc
uv sync --extra obs                       # (mới, sau T005) thêm SDK ghi vết và bộ gửi OTLP
uv run pytest -q                          # toàn bộ kiểm thử
uv run pytest -q tests/test_obs_tracing.py tests/test_obs_cost.py tests/test_obs_privacy.py tests/test_obs_export.py tests/test_obs_replay.py   # (mới, sau T006–T024)
uv run ruff check --fix . && uv run ruff format .
uv run pyright src                        # kiểu, phải 0 lỗi
```

Mong đợi: mọi kiểm thử F25 xanh; kiểm thử dùng bộ nhận vết trong bộ nhớ (đồ gá T004), không mở cổng mạng nào.

## 2. OFFLINE, truy vết tắt (mặc định): không đổi gì so với GĐ0

```bash
cd backend
uv run cuunan-replay --json               # phát lại S1, chỉ quy tắc, không LLM
```

Mong đợi: chỉ số giống hệt khi chưa có F25; khóa `llm_usage` (mới, sau T024) có `cost_status = "khong_goi_mo_hinh"`,
`messages = 77`, `messages_rules_only = 77`; không có dòng cảnh báo nào về truy vết.

## 3. OFFLINE, mô hình cục bộ, truy vết bật tới máy cục bộ

Đặt trong `backend/.env` (không commit):

```bash
CUUNAN_MODE=OFFLINE
CUUNAN_LLM_PROVIDER=ollama
CUUNAN_TRACE_ENABLED=true                                        # (mới, sau T005)
CUUNAN_TRACE_ENDPOINT=http://127.0.0.1:3035/api/public/otel/v1/traces  # (mới, sau T005) Langfuse cục bộ
# CUUNAN_TRACE_HEADERS=...                                       # (mới, sau T005) khóa của dịch vụ truy vết, chỉ ở .env
```

Dựng dịch vụ truy vết theo hồ sơ quan sát của F27 (việc "hồ sơ quan sát" ở `specs/027-deploy-ci/tasks.md`), rồi:

```bash
cd backend
uv run cuunan-replay --provider ollama    # phát lại với LLM cục bộ
uv run cuunan-api                         # API ở http://127.0.0.1:8000 (/docs, /health)
```

Gửi tin thực địa của AC-F25-04 qua form web hoặc `POST /api/messages`:
`nha e o thon 3 xa hoa thinh huyen tay hoa phu yen, nuoc ngap toi mai, 3 nguoi ko ra dc, sdt 0900000123`.

Mong đợi:

- công cụ xem vết có một vết "Tiếp nhận tin" với bốn đoạn Trích xuất → Gộp → Xếp mức → Phản hồi; dưới Trích xuất có
  "Gọi mô hình" với số token, `cuunan.cost_status = mo_hinh_cuc_bo`, chi phí 0;
- tìm chuỗi `0900000123` và `000 123` trong vết: không có kết quả;
- `GET /health` có `tracing.state = "dang_gui"`, `tracing.endpoint_kind = "may_cuc_bo"`.

## 4. Dịch vụ truy vết tắt hoặc treo (AC-F25-03, AC-F25-15)

Tắt dịch vụ truy vết (giữ `CUUNAN_TRACE_ENABLED=true`), chạy lại:

```bash
cd backend
uv run cuunan-replay --json
```

Mong đợi: lệnh thoát mã 0; chỉ số giống mục 2; trong toàn bộ đầu ra lỗi chuẩn có đúng một dòng cảnh báo "không gửi được
vết tới dịch vụ truy vết; xử lý tin vẫn chạy bình thường"; lệnh kết thúc trong vòng 5 giây sau tin cuối `[Mục tiêu]`.

## 5. Đích không hợp lệ (AC-F25-12)

```bash
CUUNAN_MODE=OFFLINE CUUNAN_TRACE_ENABLED=true CUUNAN_TRACE_ENDPOINT=https://vet.example.com/api/public/otel/v1/traces \
  uv run cuunan-replay --provider none --json   # (mới, sau T020)
```

Mong đợi: một cảnh báo "đích gửi vết không phải máy cục bộ và không có trong danh sách cho phép; không gửi vết"; không
có kết nối tới `vet.example.com`; chỉ số giống mục 2.

## 6. Đo cho tiêu chí thành công (T016, T027)

Ghi kết quả vào bảng dưới, kèm ngày, máy và lệnh; số chỉ được gắn `[Đã đo: …]` sau khi chạy thật.

| Tiêu chí | Cách đo | Kết quả |
|---|---|---|
| SC-001 | đếm vết có đủ bốn đoạn trên 77 tin S1 | [Đã đo: 11/12/2026, máy dev Windows x64, PR #100 tại 8cc39c1] 77/77 tin có đúng một gốc và bốn đoạn theo thứ tự (385 đoạn). Phát S1 bằng ReplayRunner với bộ quy tắc OFFLINE và InMemorySpanExporter; 0 lỗi phát lại, nhật ký hợp lệ. |
| SC-002 | quét toàn bộ vết S1 và bộ tin kiểm dữ liệu cá nhân bằng hàm quét của đồ gá T004 | [Đã đo: 11/12/2026, máy dev Windows x64, PR #101 tại 46782b1, `tests/obs_scan.py::scan_spans`] 0 dãy khớp trên 390 đoạn, 1.014 thuộc tính (78 vết: 77 tin S1 và tin AC-F25-04 có `0900000123`). Cấu hình OFFLINE, `llm_provider=ollama` `qwen3:1.7b`, bộ nhận vết trong bộ nhớ. 77 tin S1 lấy trích xuất từ bộ đệm 77 mục; tin AC-F25-04 gọi mô hình thật (Ollama trong VM, qua đường hầm SSH). Chưa có đoạn "Gọi mô hình" (chờ T006), nên phép quét chưa phủ thuộc tính `gen_ai.*`. [Đã đo: 30/12/2026, máy Windows 16 GiB, `uv run python -m tests.obs_loopback scan --ollama-url http://127.0.0.1:11434 --model qwen3:1.7b`, OFFLINE, mô hình thật, bộ đệm rỗng, bộ nhận OTLP loopback] **0 dãy** trên 504 đoạn, 2.040 thuộc tính, gồm 78 đoạn "Gọi mô hình" có token. SC-002 đạt. |
| SC-003 | mục 4 ở trên | [Đã đo: 11/12/2026, máy dev Windows x64, PR #101 tại cf1ba57, phát S1 77 tin trong tiến trình, `llm_provider=none`, OFFLINE] Dịch vụ tắt (cổng 127.0.0.1:9 đóng) và dịch vụ treo (bộ nhận giả giữ kết nối 30 giây): cả hai 77/77 tin xử lý xong, 0 lỗi phát lại, nhật ký hợp lệ, trạng thái `mat_ket_noi`, 393 đoạn bị bỏ có đếm, đúng 1 cảnh báo mỗi lượt, tắt bộ gửi mất 2,01 giây (giới hạn 5 giây). Đích không hợp lệ (`vet.example.com` ở OFFLINE): trạng thái `tu_choi_dich`, không mở kết nối, 0 đoạn bị bỏ. |
| SC-004 | research R9: trung vị thời gian xử lý mỗi tin, ba cấu hình | [Đã đo: 11/12/2026, máy dev Windows x64, PR #101 tại cf1ba57, phát S1 77 tin trong tiến trình, `llm_provider=none`, OFFLINE] Trung vị `CommandCenter.ingest` mỗi tin: tắt truy vết 15,14 ms; bật, gửi tới bộ nhận OTLP giả trên 127.0.0.1 (trả 200) 15,19 ms; bật, dịch vụ tắt 15,84 ms; bật, dịch vụ treo 16,31 ms; bật, đích không hợp lệ 15,50 ms. Chênh lệch lớn nhất so với tắt: 1,17 ms mỗi tin. Bộ nhận giả không phải Langfuse: số đo với Langfuse thật trên máy demo vẫn để ở T003. |
| SC-005 | khóa `llm_usage` sau `uv run cuunan-replay --provider ollama`: `calls_unmeasured` và số lần gọi có token; kiểm thử T007, T023 | [Đã đo: 11/12/2026, máy dev Windows x64, PR #102 tại ed0be7b, `uv run cuunan-replay --provider none --json`, OFFLINE, truy vết tắt] `llm_usage` = `{"price_table_version": "pricing-2026.12.11", "messages": 77, "messages_cached": 0, "messages_rules_only": 77, "cost_status": "khong_goi_mo_hinh", "total_cost_usd": 0.0, "models": []}`; `p1_recall=1.0`, `ledger_valid=true`, 0 lỗi phát lại. Lượt này không có lần gọi mô hình nào, nên chỉ cho thấy khóa có đủ trường khi truy vết tắt; tỉ lệ lần gọi có token hoặc ghi "chưa đo" vẫn chưa đo. Lượt `--provider ollama` chưa chạy được vì Ollama đang tắt; chạy lại khi Ollama bật. [Đã đo: 30/12/2026, máy Windows 16 GiB, `uv run cuunan-replay --provider ollama --json`, OFFLINE, `qwen3:1.7b`, bộ đệm rỗng] 77 lần gọi, `calls_unmeasured=0`, `calls_failed=0`, 34.729 token vào, 7.086 token ra, `cost_status=mo_hinh_cuc_bo`, `p1_recall=1.0`. |
| SC-006 | diễn tập bước 9 demo Chung kết (T028), bấm giờ từ lúc tin hiện trên bàn trực tới lúc mở được vết | Chưa diễn tập. Cần luồng có vết và người thử đóng vai giám khảo. Phần tự động [Đã đo: 30/12/2026, `tests.obs_loopback api`, `qwen3:1.7b` thật, 20 tin]: từ lúc API trả lời tới lúc đọc được vết, trung vị 4,0 giây với Langfuse, 2,0 giây với Jaeger. Số này không thay lượt có người thử. |

**Lượt chạy nền T027, 11/12/2026.** `uv run cuunan-replay --provider none --json`
ở chế độ OFFLINE xử lý 77 tin, `p1_recall=1.0`, `ledger_valid=true` và không có lỗi phát lại.
Để lấy trung vị, một lượt riêng dùng `uv run python -` gọi
`ReplayRunner(center).run_sync(load_scenario(settings.data_dir, "S1-dong-dak-lak-2025-11"))`.
Đặt `perf_counter()` trước và sau mỗi lần gọi `CommandCenter.ingest`, rồi tính
`statistics.median` từ 77 khoảng thời gian. Cấu hình dùng `provider=none`,
kho tạm và `persist_ledger=False`. Lượt này chỉ cung cấp mốc nền cho SC-004.

**Biên bản T028.** Trong lượt có người thử, ghi ngày, máy, mô hình, công cụ xem vết,
mã tin tổng hợp, thời điểm tin hiện trên bàn trực, thời điểm mở đúng vết và số giây
chênh lệch. So với mục tiêu 30 giây. Nếu phải dùng video, ghi rõ video đã ghi hình
trước và để kết quả diễn tập trực tiếp ở trạng thái chưa đo.

**Chuẩn bị T028, 30/12/2026.** Chạy `uv run python -m tests.obs_loopback xem` trong `backend/`: API riêng ở cổng 8104,
trang xem vết ở cổng 8114, Enter để dừng và in kết quả quét. Thêm `--ollama-url http://127.0.0.1:11434` để dùng mô hình
thật. Video dự phòng có nhãn: `docs/HUIT-SSIIC-2026/hinh/f25-vet-du-phong.webm` (`qwen3:1.7b` thật, không phải Langfuse).
Lượt có người thử chưa diễn ra.

## 7. Bàn trực (không đổi giao diện ở F25)

```bash
docker compose -f infra/docker-compose.yml --profile web up --build
```

Mong đợi: bàn trực chạy như GĐ0; F25 không thêm phần tử giao diện nào. Lỗi đã biết của F27 (ngoài phạm vi F25): tệp
compose bắt buộc `CUUNAN_DB_PASSWORD` cho dịch vụ CSDL thí điểm nên lệnh trên có thể dừng nếu `infra/.env` chưa đặt biến
này; xem `specs/027-deploy-ci/`.
