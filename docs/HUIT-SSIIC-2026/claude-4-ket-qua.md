# Kết quả Claude 4: F25 T003, T016, T028

**Ngày đo**: 30/12/2026. **Nhánh**: `hieuhcod0904/kairos-claude-4`, gốc `bccde856`. **Dữ liệu**: tổng hợp, `CUUNAN_MODE=OFFLINE`.

## Kết luận

Cả ba việc **chưa đạt**, giữ `[ ]` trong `specs/025-observability/tasks.md`. Máy này không có Ollama, Langfuse hay
Jaeger; Docker trỏ tới VM `docker-local-vbox` đang tắt (`Connection refused`, cổng 22275). Phần chạy được đã đo bằng bộ
nhận OTLP loopback và mô hình giả lập.

| Việc | Đã có bằng chứng | Còn thiếu để đạt |
|---|---|---|
| T003 | RAM, CPU của API khi gửi vết | Langfuse, Ollama thật và API cùng chạy trên laptop demo |
| T016 | S1 không dùng bộ đệm, 78 đoạn "Gọi mô hình", 0 rò rỉ | Một lượt với Ollama thật |
| T028 | Vết hiện trên trang xem trong khoảng 2 giây; video dự phòng | Người đóng vai giám khảo, bấm giờ từ bàn trực |

## Cấu hình thực tế

- Máy: Windows 10 (10.0.19045), Intel Core i5-12500H, 12 nhân, 16 luồng, 16.004 MiB RAM. Chưa xác nhận đây là laptop demo.
- API: tiến trình riêng ở `127.0.0.1:8104`, trạng thái và bộ đệm trong thư mục tạm, xóa sau lượt đo.
- Bộ nhận: `backend/tests/obs_loopback.py`, nhận OTLP/HTTP protobuf thật trên 127.0.0.1. Không phải Langfuse hay Jaeger.
- Mô hình: máy chủ giả trả lời theo giao thức Ollama, chép nguyên tin vào `address_text` để thử trường hợp mô hình nhại
  lại tin. Số token (100 vào, 20 ra) là số cố định, không phải số đo.

## Số đo với mô hình giả lập và bộ nhận loopback

**T016**, 77 tin S1 và tin AC-F25-04 có `0900000123`:

| Chỉ số | Kết quả |
|---|---|
| Tin xử lý, lỗi phát lại, nhật ký | 78, 0, hợp lệ |
| Vết đủ một gốc và bốn đoạn theo thứ tự | 78/78 |
| Vết khác | 7 vết "Duyệt sự vụ" (luồng riêng của T013) |
| Đoạn, thuộc tính, gói OTLP | 482, 1.985, 3 |
| Đoạn "Gọi mô hình", có trường token | 78, 78 |
| Dãy khớp mẫu dữ liệu cá nhân (`scan_spans`) | 0 |
| Số điện thoại, 20 ký tự đầu của từng tin trong byte gốc OTLP | 0, 0 |
| Đoạn bị bỏ, thuộc tính bị bỏ | 0, 0 |

Có ca đối chứng: cài sẵn số điện thoại và chữ của tin vào gói OTLP thì cả bốn phép quét đều phát hiện.

**T003 và phần tự động của T028**, 20 tin gửi lần lượt qua `POST /api/messages`:

| Chỉ số | Kết quả |
|---|---|
| RAM đỉnh của API | 187 MiB |
| CPU của API, tính trên một luồng, gồm cả lúc chờ vết | 2,4% |
| RAM trống của cả máy, trước và thấp nhất | 5.862 và 5.722 MiB |
| Thời gian trả lời `POST`, trung vị | 4,7 ms |
| Từ lúc API trả lời tới lúc bộ nhận có vết, trung vị và lớn nhất | 2,0 và 2,01 giây |
| Tin có vết | 20/20 |

Khoảng 2 giây khớp với nhịp gửi lô `schedule_delay_millis=2000` trong `obs/tracing.py`. RAM trống của máy gồm cả các phiên
khác đang chạy: lượt thử trước đó ghi 3.858 rồi 2.291 MiB dù API vẫn chỉ dùng 186 MiB. Không dùng số này để kết luận Q3.

## Số đo với dịch vụ thật

Không có số mới. Số đã có là lượt 11/12/2026 trên VM 2 vCPU, 3,8 GiB (`specs/025-observability/research.md` R8):
Langfuse còn trống 31 MiB và tới 17/20 vết; Jaeger 13 MiB và 20/20 vết, cùng `qwen3:1.7b`.

## Đường trình diễn vết và dự phòng

- Khả thi về phía ứng dụng: từ lúc API trả lời tới lúc vết hiện trên trình duyệt là 1,90 và 1,38 giây (2 tin, tự động,
  mô hình giả lập). Mục tiêu SC-006 là 30 giây có người thao tác, chưa đo. Mô hình thật sẽ cộng thêm thời gian trích xuất.
- Không có Langfuse hay Jaeger thì dùng trang xem loopback ở cổng 8114 (chế độ `xem`).
- Video dự phòng: `hinh/f25-vet-du-phong.webm`, ảnh `hinh/f25-vet-du-phong.png`. Dải đầu trang ghi "GHI HÌNH TRƯỚC",
  mô hình giả lập, không phải Langfuse. Video không quay bàn trực. Không giới thiệu video này là vết Langfuse.
- Codex quyết ngày 30/12/2026: lượt diễn tập hiện tại dùng trang xem cổng 8114, ghi rõ bộ nhận loopback; Langfuse đo riêng
  khi máy thi sẵn sàng. Đã thêm mục 6.13 vào `11-runbook-chung-ket.md` theo quyết định này.

## Lệnh

Chạy trong `backend/`, đặt `PYTHONIOENCODING=utf-8`:

```bash
uv sync --extra obs
uv run python -m tests.obs_loopback scan
uv run python -m tests.obs_loopback api
uv run --with playwright python -m tests.obs_loopback video --out ../docs/HUIT-SSIIC-2026/hinh
uv run python -m tests.obs_loopback xem
uv run pytest -q tests/test_obs_*.py
```

`video` cần Chromium của Playwright có sẵn trên máy. Lệnh trả mã 1 khi có rò rỉ hoặc thiếu vết.

## Kiểm thử

Toàn bộ 307 tệp kiểm thử backend chạy theo bốn nhóm song song, cả bốn trả mã 0. `ruff check`, `ruff format --check`,
`pyright src` và `check_specs.py --strict specs/025-observability` đều 0 lỗi. Không chạy kiểm thử web vì không sửa `web/`.

## Vấn đề

- Đầu phiên cổng 3000 và 8000 đang nghe; khoảng 21:02 cả hai không còn, tới 21:10 đã có lại với tiến trình khác. Công cụ
  đo chỉ dừng tiến trình API do chính nó mở. Chưa rõ ai dừng demo.

## Bước còn chờ

1. Bật Ollama có `qwen3:1.7b`, chạy `scan --ollama-url http://127.0.0.1:11434 --model qwen3:1.7b`. Đủ 78 vết và mọi mục
   `ro_ri` bằng 0 thì ghi số vào quickstart mục 6 và đóng T016.
2. Trên laptop demo, bật `infra/docker-compose.observability.yml` cùng Ollama và API, lặp lại cách đo của R8. Cạn RAM hoặc
   rơi vết thì dùng Jaeger. Ghi bảng vào R8 rồi đóng T003.
3. Diễn tập có người: chạy `xem` hoặc Langfuse, bấm giờ từ lúc tin hiện trên bàn trực tới lúc mở đúng vết, ghi vào
   biên bản T028 trong quickstart.

## Yêu cầu đang chờ phản hồi

| Người nhận | Kênh | Cần gì | Trạng thái, 30/12/2026 |
|---|---|---|---|
| Codex (điều phối) | Orca | Có thêm bước mở vết vào runbook không, dùng công cụ nào | Đã quyết |
| Hiếu | Phiên làm việc Claude 4 | Laptop nào là laptop demo và lúc nào dùng được để đo T003 | Chờ |
| Hiếu | Phiên làm việc Claude 4 | Cài Ollama và `qwen3:1.7b` trên laptop đó cho T016, T003 | Chờ |
| Hiếu | Phiên làm việc Claude 4 | Một người đóng vai giám khảo cho T028, khoảng 15 phút | Chờ |

Hạn đề nghị: 04/01/2027, để còn thời gian đo lại trước Chung kết dự kiến 08/01/2027.
