# Kết quả Claude 4: F25 T003, T016, T028

**Ngày đo**: 30/12/2026. **Nhánh**: `hieuhcod0904/kairos-claude-4`, gốc `bccde856`. **Dữ liệu**: tổng hợp, `CUUNAN_MODE=OFFLINE`.

## Kết luận

| Việc | Trạng thái | Bằng chứng | Còn thiếu |
|---|---|---|---|
| T016 | **Đạt** | S1 với `qwen3:1.7b` thật, không dùng bộ đệm: 0 dãy dữ liệu cá nhân | Người rà |
| T003 | Còn mở | Langfuse, Jaeger, mô hình và API đã đo trên máy này | Xác nhận đây là laptop demo, hoặc đo lại trên laptop demo |
| T028 | Còn mở | Vết mở được, có ảnh và video dự phòng | Người đóng vai giám khảo, bấm giờ từ bàn trực |

**Đề xuất cho Q3: dùng Jaeger chạy thẳng trên Windows.** Langfuse giữ đủ vết nhưng RAM trống của máy tụt còn 82 MiB.
Quyết định ngày 11/12 ở `specs/025-observability/research.md` R8 ghi: cạn RAM thì dùng Jaeger.

## Cấu hình thực tế

- Máy: Windows 10 (10.0.19045), Intel Core i5-12500H, 16 luồng, 16.004 MiB RAM, NVIDIA RTX 3050 Laptop 4 GiB.
- Mô hình thật: Ollama 0.40.26 bản zip chính thức, đã kiểm SHA-256, `qwen3:1.7b` (Q4_K_M), chạy trên GPU.
- Langfuse thật: 4.97.0 từ `infra/docker-compose.observability.yml`, trong VM VirtualBox 2 vCPU, 4 GiB, qua đường hầm SSH.
- Jaeger thật: 2.23.0 bản Windows, chạy thẳng, lưu trong bộ nhớ, đã kiểm SHA-256.
- API: tiến trình riêng ở `127.0.0.1:8104`, trạng thái tạm. Công cụ đo: `backend/tests/obs_loopback.py`.
- Trong lúc đo, máy còn chạy các phiên làm việc khác. RAM trống của cả máy vì vậy không phải của riêng Kairos.

## T016: quét dữ liệu cá nhân trên S1

77 tin S1 và tin AC-F25-04 có `0900000123`, bộ đệm rỗng, bộ nhận OTLP loopback:

| Chỉ số | Mô hình thật `qwen3:1.7b` | Mô hình giả lập, nhại lại nguyên tin |
|---|---|---|
| Tin, lỗi phát lại, nhật ký | 78, 0, hợp lệ | 78, 0, hợp lệ |
| Vết đủ gốc và bốn đoạn | 78/78 | 78/78 |
| Đoạn, thuộc tính | 504, 2.040 | 482, 1.985 |
| Đoạn "Gọi mô hình", có số token | 78, 78 | 78, 78 (số giả) |
| Dãy khớp mẫu dữ liệu cá nhân | 0 | 0 |
| Số điện thoại, 20 ký tự đầu của từng tin trong byte OTLP | 0, 0 | 0, 0 |
| Thời gian phát | 112,0 giây | 4,5 giây |

Ca đối chứng: cài sẵn số điện thoại và chữ của tin vào gói OTLP thì cả bốn phép quét đều phát hiện.

SC-005, `cuunan-replay --provider ollama --json`, bộ đệm rỗng: 77 lần gọi, 0 lần không đo được token, 0 lỗi, 34.729 token
vào, 7.086 token ra, `p1_recall=1.0`, nhật ký hợp lệ.

## T003: trình xem vết, mô hình thật và API cùng chạy

20 tin gửi lần lượt qua `POST /api/messages`:

| Chỉ số | Langfuse 4.97.0 trong VM | Jaeger 2.23.0 trên Windows |
|---|---|---|
| RAM trống của máy lúc bắt đầu | 1.510 MiB | 7.837 MiB |
| RAM trống của máy thấp nhất | **82 MiB** | 7.353 MiB |
| RAM của trình xem | VM dùng tới 2.482 MiB | 66 MiB |
| CPU của trình xem | Từng container tới 121% một luồng | trung bình 1,2% một luồng |
| Ollama: RAM, VRAM của máy, GPU đỉnh | 985 MiB, 1.999 MiB, 88% | 854 MiB, 2.001 MiB, 94% |
| API: RAM đỉnh, CPU | 187 MiB, 2,1% một luồng | 187 MiB, 2,1% một luồng |
| Vết tới trình xem | 20/20 | 20/20 |
| Từ lúc API trả lời tới lúc đọc được vết, trung vị và lớn nhất | 4,0 và 5,46 giây | 2,0 và 3,87 giây |
| Đoạn bị bỏ, rò rỉ | 0, 0 | 0, 0 |

Hai lượt không cùng tải nền: lúc đo Langfuse, VM và các phiên khác đã chiếm sẵn RAM. Không trừ hai cột "RAM trống" cho
nhau. RAM của từng thành phần thì so được. Laptop thi đóng hết ứng dụng khác có thể đủ cho Langfuse, nhưng chưa đo.

Container trong VM, RAM đỉnh: web 911 MiB, ClickHouse 577 MiB, worker 419 MiB, SeaweedFS 183 MiB, PostgreSQL 78 MiB,
Valkey 17 MiB.

## T028: đường trình diễn và dự phòng

- Khả thi: vết đọc được sau 2 tới 6 giây, dưới mục tiêu 30 giây của SC-006. Đây là số tự động, chưa có người thao tác.
- Lượt diễn tập hiện tại dùng trang xem cổng 8114 theo quyết định của Codex, runbook mục 6.13.
- Bằng chứng, tất cả ghi ngày 30/12/2026 với `qwen3:1.7b` thật:
  - `hinh/f25-vet-du-phong.webm`, `.png`: trang xem dự phòng, dải đầu trang ghi "GHI HÌNH TRƯỚC". Không phải Langfuse,
    không quay bàn trực. Vết hiện sau 3,88 và 3,36 giây.
  - `hinh/f25-langfuse-mo-hinh-that-30-12.png`: một vết trong Langfuse thật.
  - `hinh/f25-jaeger-mo-hinh-that-30-12.png`: một vết trong Jaeger thật.

## Lệnh

Chạy trong `backend/`, đặt `PYTHONIOENCODING=utf-8`:

```bash
uv sync --extra obs
uv run python -m tests.obs_loopback scan --ollama-url http://127.0.0.1:11434 --model qwen3:1.7b
uv run python -m tests.obs_loopback api --ollama-url http://127.0.0.1:11434 --jaeger
uv run python -m tests.obs_loopback api --ollama-url http://127.0.0.1:11434 --langfuse-url http://127.0.0.1:3035   # khóa ở F25_LANGFUSE_KEYS
uv run --with playwright python -m tests.obs_loopback video --ollama-url http://127.0.0.1:11434 --out ../docs/HUIT-SSIIC-2026/hinh
uv run python -m tests.obs_loopback xem
uv run cuunan-replay --provider ollama --json
```

Bỏ `--ollama-url` thì dùng mô hình giả lập, kết quả có nhãn. Lệnh trả mã 1 khi có rò rỉ hoặc thiếu vết.

Jaeger mặc định mở cổng 16685 và 16686 trên mọi giao diện mạng. Khi diễn phải giới hạn về máy này:

```powershell
.\jaeger.exe --set extensions.jaeger_query.http.endpoint=127.0.0.1:16686 --set extensions.jaeger_query.grpc.endpoint=127.0.0.1:16685
```

## Kiểm thử

Nhóm kiểm thử F25, `test_code_map.py` và `test_rbac_matrix.py` đạt trên bản này. Toàn bộ 307 tệp kiểm thử backend đạt ở
`0b6f69c1`; sau đó chỉ sửa công cụ đo, kiểm thử của nó và tài liệu. Lượt chạy lại toàn bộ bị dừng giữa chừng khi tạm nghỉ.

`ruff check`, `ruff format --check`, `pyright src` và `check_specs.py --strict specs/025-observability` đều 0 lỗi.
Không chạy kiểm thử web vì không sửa `web/`.

## Vấn đề

- Jaeger v2.23 bỏ API `/api/traces`; công cụ đo dùng `/api/v3/traces`.
- Jaeger tự thêm cảnh báo vào đoạn dài 0 ns (đồng hồ Windows). Cảnh báo có mốc nano giây trông giống dãy số dài, không
  phải dữ liệu người dân. Phép quét bỏ đúng khóa `@jaeger@warnings`.
- Langfuse dựng riêng cho lượt đo đã được xóa cùng volume và mật khẩu tạm. Dữ liệu có sẵn trong VM không bị đổi.

## Yêu cầu đang chờ phản hồi

| Người nhận | Kênh | Cần gì | Trạng thái, 30/12/2026 |
|---|---|---|---|
| Codex (điều phối) | Orca | Duyệt đổi trình xem khi diễn từ trang cổng 8114 sang Jaeger | Chờ |
| Hiếu | Phiên làm việc Claude 4 | Máy này có phải laptop demo không; nếu không thì máy nào, lúc nào đo được | Chờ |
| Hiếu | Phiên làm việc Claude 4 | Một người đóng vai giám khảo cho T028, khoảng 15 phút | Chờ |

Hạn đề nghị: 04/01/2027, để còn thời gian đo lại trước Chung kết dự kiến 08/01/2027.
