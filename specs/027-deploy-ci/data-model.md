# Mô hình dữ liệu (Phase 1): F27 — Đóng gói, triển khai và CI

F27 không thêm hay đổi hợp đồng miền trong `backend/src/cuunan/domain/models.py`. Tài liệu này mô tả các tệp vận hành và
một trường cấu hình mới. Hợp đồng miền chỉ được **đọc**: `DecisionLogEntry` (lệnh đặt lại đếm bản ghi và kiểm chuỗi).

## 1. Gói demo ngoại tuyến (GĐ0)

```text
cuunan-demo-<YYYYMMDD>/
├── BUNDLE.txt                    # khóa=giá trị: ngay, commit, anh_api, anh_web, anh_ollama, mo_hinh, prompt_version, chi_quy_tac
├── SHA256SUMS                    # "<sha256>  <đường dẫn tương đối>" cho MỌI tệp khác trong gói (định dạng của sha256sum)
├── images/
│   ├── cuunan-api.tar            # docker save cuunan-api:<commit>
│   ├── cuunan-web.tar            # docker save cuunan-web:<commit>
│   └── ollama.tar                # docker save ollama/ollama:<thẻ ghim>   (không có khi chi_quy_tac=true)
├── models/
│   └── ollama-models.tar         # nội dung vùng lưu `ollama` (/root/.ollama)  (không có khi chi_quy_tac=true)
├── tiles/
│   ├── vn-dak-lak.pmtiles        # do việc tải nền của F12 tạo ra
│   └── basemaps-assets/          # fonts/, sprites/ cho nhãn tiếng Việt
└── infra/
    ├── docker-compose.yml        # bản sao từ kho, không có dịch vụ db
    ├── demo.env                  # biến không bí mật (mục 4)
    ├── start.sh
    ├── reset.sh
    └── README.md
```

Ràng buộc:

- Chỉ chép theo danh sách trên (danh sách cho phép trong `build-bundle.sh`). Không bao giờ chép `.env*`, `backend/.state/`,
  `infra/.env`, vùng lưu `api-state`, khóa, nhật ký dịch vụ.
- Thẻ ảnh không được là `latest`; `BUNDLE.txt` ghi thẻ thật của `ollama/ollama` lấy bằng `docker image inspect`.
- `prompt_version` lấy từ ảnh api (`python -c "from cuunan.extraction.llm import PROMPT_VERSION; print(PROMPT_VERSION)"`) sau khi
  làm nóng bộ đệm bằng chính ảnh đó.
- `chi_quy_tac=true` khi không có mô hình hoặc bộ đệm; khi đó `demo.env` đặt `CUUNAN_LLM_PROVIDER=none`.

## 2. Bảng kê gói (GĐ1, `manifest.json`)

Lược đồ: `contracts/bundle-manifest.schema.json`. Trường chính:

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| `bundle_version` | chuỗi | `1` |
| `created_at` | chuỗi ISO 8601 | giờ của máy chuẩn bị |
| `source_commit` | chuỗi | sha của commit dựng gói |
| `rules_only` | bool | `true` thì được thiếu mục loại `model`, `llm_cache`, ảnh `ollama` |
| `llm.model`, `llm.prompt_version` | chuỗi | bắt buộc khi `rules_only=false`; mọi bản ghi của bộ đệm có `model` bằng `llm.model` |
| `items[]` | mảng | mỗi mục: `name`, `kind` (`image`, `model`, `tiles`, `fonts`, `llm_cache`, `scenario`, `config`, `script`), `path`, `sha256`, `bytes`, `pinned` (thẻ hoặc digest), `license` (SPDX hoặc mô tả) |

Quy tắc kiểm của `tools/check_offline_bundle.py` (AC-F27-13, AC-F27-14):

1. Mọi `kind` bắt buộc có mặt (tùy `rules_only`); thiếu thì in `THIẾU <name>` và thoát 1.
2. `sha256` từng tệp khớp; lệch thì in `LỆCH <path>` và thoát 1.
3. Ảnh có `pinned` kết thúc bằng `:latest` hoặc không có thẻ → `ẢNH CHƯA GHIM <name>`, thoát 1. Từ T044: `pinned` phải là digest `sha256:…`.
4. Tệp có tên khớp `.env`, `.env.*`, `*.key`, `*.pem`, `ledger.jsonl`, `ledger.sqlite3`, `vault*`, hoặc nằm dưới `state/` → `TỆP CẤM <path>`, thoát 1.
5. Tệp văn bản (`.json`, `.jsonl`, `.txt`, `.md`, `.env`, `.yml`) có chuỗi khớp số điện thoại Việt Nam nhưng không thuộc dải `0900000xxx` → `SỐ ĐIỆN THOẠI <path>:<dòng>`, thoát 1.
6. Bộ đệm có bản ghi `model` khác `llm.model` → `BỘ ĐỆM SAI MÔ HÌNH`, thoát 1.
7. Đủ và đúng: in `GÓI HỢP LỆ: <n> mục, <GB> GB` và thoát 0.

## 3. Biên bản lưu trữ phiên (lệnh đặt lại)

```text
/state/archive/<YYYYMMDDTHHMMSS>/
├── ledger.jsonl                  # tệp phiên được CHUYỂN nguyên vẹn (không sửa)
├── … mọi tệp, thư mục khác của /state trừ cache/ và archive/
├── SHA256SUMS                    # mã băm từng tệp đã chuyển
└── LUU-TRU.txt                   # thoi_diem, so_ban_ghi_nhat_ky, kiem_chuoi (hop_le | dut_tai_dong_n | dong_hong_n | khong_co), tep[]
```

- Đọc `ledger.jsonl` bằng `DecisionLedger(path)` trong `try` (hàm khởi tạo tự gọi `verify()`, `backend/src/cuunan/ledger/ledger.py:40-49`);
  `LedgerIntegrityError` → ghi `dut_tai_dong_n`; dòng không đọc được theo hợp đồng `DecisionLogEntry` → ghi `dong_hong_n`; cả hai
  trường hợp vẫn lưu trữ nguyên tệp.
- Sau khi chuyển, `/state` chỉ còn `cache/` và `archive/`; máy chủ khởi động sau đó có nhật ký rỗng, `verify()` đúng.
- Lệnh không có `--yes`: in danh sách sẽ chuyển, thoát mã 2, không đổi gì.

## 4. Cấu hình mới và biến môi trường demo

| Biến | Nơi đặt | Giá trị | Ghi chú |
|---|---|---|---|
| `CUUNAN_LLM_CACHE_SEED_PATH` (mới, `Settings.llm_cache_seed_path: Path \| None = None`) | `backend/Dockerfile` | `/data/cache/llm_cache.json` | Chỉ đọc; nạp khi bộ đệm ghi được chưa có |
| `CUUNAN_LLM_CACHE_PATH` | `backend/Dockerfile` | `/state/cache/llm_cache.json` | Trước đây `/data/cache/llm_cache.json` (không ghi được) |
| `CUUNAN_MODE` | `infra/offline/demo.env` | `OFFLINE` | |
| `CUUNAN_LLM_PROVIDER` | `infra/offline/demo.env` | `none` | Chung kết chạy chỉ quy tắc (Vai A, 24/12/2026); đặt `ollama` trong cửa sổ lệnh khi trình diễn mô hình |
| `CUUNAN_OLLAMA_URL` | `infra/offline/demo.env` | `http://ollama:11434` | Gói dùng Ollama trong vùng chứa (research R4) |
| `CUUNAN_OLLAMA_MODEL` | `infra/offline/demo.env` | mô hình trong `BUNDLE.txt` | |
| `CUUNAN_PERSIST_LEDGER` | `infra/docker-compose.yml` | giữ `true` (giả định, research câu hỏi 3) | Đặt lại bằng `reset.sh` |
| `COMPOSE_PROFILES` | `infra/offline/demo.env` | `web` | `start.sh` tự thêm `ollama` khi bật mô hình |

`demo.env` không chứa khóa, mật khẩu hay đường dẫn tới tệp bí mật; kiểm bởi `test_default_start_needs_no_secret`.

## 5. Danh sách bước bắt buộc (`.github/required-checks.txt`)

Mỗi dòng là tên hiển thị của một job trong `.github/workflows/ci.yml`, dòng bắt đầu bằng `#` là chú thích:

```text
backend (ruff, pyright, pytest, replay S1)
giấy phép phụ thuộc (ADR-0007)
web (lint, typecheck, build)
quét bí mật (gitleaks)
đánh giá trích xuất (quy tắc)
web e2e (Playwright, máy chủ giả)
cấu trúc spec (Spec Kit, FEATURES.md mục 5)
```

Bốn dòng đầu là GĐ0 (T022). Ba dòng sau là GĐ1: job đánh giá (T053), job kiểm thử trình duyệt (của F12) và job kiểm spec (T054). `test_required_checks_match_ci_jobs` khẳng định mỗi dòng
khớp đúng một `jobs.<id>.name` trong `ci.yml`.

## 6. Chuyển trạng thái

Không có. Kiểm thử lát cắt đi qua các chuyển trạng thái có sẵn (`RECEIVED` → … → `TRIAGED` → `PROPOSED` → `ASSIGNED` → … → `RESOLVED`) bằng phương thức công khai của
`CommandCenter`; F27 không thêm chuyển trạng thái nào.
