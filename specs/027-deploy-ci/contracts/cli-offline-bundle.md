# Hợp đồng lệnh: gói ngoại tuyến và đặt lại (F27)

Mọi thông điệp cho người vận hành bằng tiếng Việt có dấu. Lệnh `.sh` chạy được trong Git Bash (Windows) và bash (Linux,
macOS); tệp giữ LF theo `.gitattributes` (`*.sh text eol=lf`). Mã thoát: 0 thành công, 1 lỗi phát hiện được (gói hỏng, cổng
bận…), 2 sai tham số hoặc thiếu xác nhận.

## `infra/offline/build-bundle.sh` (mới, máy chuẩn bị có Internet)

```text
build-bundle.sh --out <thư mục> [--model qwen3:1.7b] [--rules-only] [--skip-warm]
```

| Bước | Việc | Lỗi |
|---|---|---|
| 1 | Kiểm Python từ 3.12 chạy được, `docker info`, `web/public/tiles/vn-dak-lak.pmtiles`, `web/public/basemaps-assets/fonts/` | thiếu nền → thoát 1, nhắc chạy việc tải nền của F12 |
| 2 | `docker compose build api web`; gắn thẻ `cuunan-api:<commit>`, `cuunan-web:<commit>` | |
| 3 | (không `--rules-only`) `docker pull ollama/ollama:<thẻ ghim>`; `ollama pull <model>` trong vùng chứa tạm | |
| 4 | (không `--skip-warm`) làm nóng: `docker compose run --rm api cuunan-replay --provider ollama --json`; chép bộ đệm ra `data/cache/llm_cache.json`; dựng lại ảnh api | bộ đệm rỗng → thoát 1 |
| 5 | `docker save` ba ảnh vào `images/`; xuất vùng lưu mô hình vào `models/ollama-models.tar` | |
| 6 | Chép `tiles/`, `infra/` (danh sách cho phép); viết `BUNDLE.txt`; `sha256sum` mọi tệp vào `SHA256SUMS` | |
| 7 | In `GÓI: <thư mục>, <GB> GB, <n> tệp` | |

## `infra/offline/start.sh` (mới, máy demo, KHÔNG cần Internet)

```text
start.sh [--bundle <thư mục gói>]        # mặc định: thư mục cha của infra/
```

Mặc định chỉ chạy bộ quy tắc, theo `demo.env` (Vai A chọn cho Chung kết ngày 24/12/2026). `CUUNAN_LLM_PROVIDER=ollama` trước
lệnh thì nạp và bật thêm mô hình trong gói; gói không kèm mô hình thì thoát 1.

| Bước | Việc | Thông điệp khi lỗi (thoát 1) |
|---|---|---|
| 1 | `docker info` | "Trình chạy vùng chứa chưa bật. Mở Docker Desktop rồi chạy lại." |
| 2 | Có `manifest.json` và `SHA256SUMS`; `python tools/check_offline_bundle.py <gói>` nếu máy có Python từ 3.12 chạy được (gọi thử, không chỉ tìm thấy tệp `python3`), nếu không thì `sha256sum -c SHA256SUMS`, và mọi ảnh, mô hình, tệp cấu hình phải có tên trong danh sách | "Gói hỏng: <tệp>. Chép lại từ USB." |
| 3 | Kiểm chỗ trống ≥ 2 × dung lượng `images/` + `models/` | "Thiếu <n> GB trên ổ đĩa." |
| 4 | Kiểm cổng 8000, 3000 trên 127.0.0.1 còn trống; thêm 11434 khi bật mô hình | "Cổng <p> đang bận." |
| 5 | `docker load -i` cho ảnh còn thiếu hoặc khác mã ghim (`pinned` trong `manifest.json`); sau khi nạp mà mã ảnh vẫn khác thì dừng, không cần Python; khi bật mô hình thì nạp thêm ảnh ollama và `models/ollama-models.tar` (nếu vùng lưu `ollama` rỗng) | "Ảnh <tên> không khớp bảng kê (có <mã>, cần <mã>)." |
| 6 | `docker compose -f infra/docker-compose.yml --env-file infra/demo.env up -d --no-build --pull never` | |
| 7 | Chờ tối đa 600 giây: `GET http://127.0.0.1:8000/health` có `status=ok`, `ledger_valid=true`, `mode=OFFLINE`; `GET http://127.0.0.1:3000/basemap-status` có `tiles=true`, `labels=true` | "Quá 10 phút chưa sẵn sàng: <điểm chưa đạt>." |
| 8 | In "SẴN SÀNG sau <mm:ss>. Mở http://127.0.0.1:3000" | |

Không gửi tin nào vào phiên (FR-006). Không có `down -v`, `volume rm`, `system prune` trong tệp.

## `infra/offline/reset.sh` (mới)

```text
reset.sh            # hỏi lại "Gõ DAT-LAI để xác nhận"; không gõ đúng → thoát 2
reset.sh --yes      # không hỏi (dùng trong diễn tập có kịch bản)
```

Trình tự: `docker compose stop api` → `docker compose run --rm --no-deps api python -m cuunan.ops.reset --yes` →
`docker compose up -d --no-build --pull never api` → chờ `/health` như bước 7 của `start.sh`. In đường dẫn thư mục lưu trữ.

## `python -m cuunan.ops.reset` (mới, `backend/src/cuunan/ops/reset.py`)

```text
python -m cuunan.ops.reset [--state-dir <dir>] [--yes]
```

| Đầu vào | Kết quả | Mã thoát |
|---|---|---|
| không `--yes` | in "Sẽ lưu trữ: <danh sách>"; không đổi gì | 2 |
| `--yes`, `/state` chỉ có `cache/` | in "Không có gì để lưu trữ" | 0 |
| `--yes`, có tệp phiên | chuyển vào `archive/<ts>/`, ghi `SHA256SUMS`, `LUU-TRU.txt`; in đường dẫn | 0 |
| lỗi hệ tệp khi chuyển | in tệp lỗi; những tệp đã chuyển vẫn nằm trong `archive/<ts>/` | 1 |

Hàm công khai cho kiểm thử: `archive_session(state_dir: Path, *, now: datetime) -> Path`.

## `tools/check_offline_bundle.py` (mới, GĐ1, thư viện chuẩn)

```text
python tools/check_offline_bundle.py <thư mục gói>
```

Quy tắc và thông điệp: `data-model.md` mục 2. Thoát 0 khi hợp lệ, 1 khi có lỗi, 2 khi thiếu `manifest.json` hoặc sai tham số.
