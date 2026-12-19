# Kế hoạch triển khai (Implementation Plan): F27 — Đóng gói, triển khai và CI

**Nhánh**: `docs/speckit-specs` | **Ngày**: 2026-12-10 | **Spec**: [spec.md](./spec.md)

**Đầu vào**: `specs/027-deploy-ci/spec.md`; hiến pháp `.specify/memory/constitution.md`; ADR-0005 (lưu trữ), ADR-0006 (offline-first), ADR-0007 (giấy phép)

**Đối chiếu mã**: commit `f79e2cc` ngày 10/12/2026 (cùng commit với mục "Hiện trạng" của spec; riêng `.github/workflows/ci.yml` đọc ở nhánh `docs/speckit-specs`, có thêm job `specs`)

**Chủ spec**: Tiến (theo #2) — bản nháp do Minh chuẩn bị để Tiến dùng hoặc sửa.

**Tên nhánh mà spec nói bằng lời**: "nhánh tích hợp" = `feat/khung-du-an`; "nhánh chính" = `main` (chuỗi PR #5 → `du-an/mo-ta-va-harness` → PR #1 → `main`); "nhánh tích hợp bản đồ" = phần Goong đang làm — nhánh feat/goong-geo (PR nháp #16: `.gitleaks.toml` có luật `goong-api-key-env`, `backend/env.example`, cổng geo chỉ chạy ONLINE); F27 không làm lại phần này.

## Tóm tắt (Summary)

F27 có ba phần: (1) **gói demo ngoại tuyến** dựng bàn trực trên máy sạch bằng một lệnh, không Internet; (2) **CI** chặn mã
hỏng, giấy phép cấm và bí mật, với các bước là bước bắt buộc của nhánh chính; (3) **lát cắt ba lượt** lặp lại được, gồm
kiểm thử tự động trong CI và lệnh đặt lại giữa hai lượt demo. Đã có: `infra/docker-compose.yml` (api, web, ollama, db),
`backend/Dockerfile`, `web/Dockerfile` chạy non-root, CI có 4 job đã xanh ở lượt 48367108507 của PR #5 (job thứ năm `specs` chỉ có
ở nhánh `docs/speckit-specs`, commit bd44b25 chưa đẩy, chưa chạy trên CI), `tools/check_licenses.py` có kiểm thử phân loại,
kiểm thử khói Playwright chặn mạng ngoài. Còn làm ở GĐ0: sửa hai lỗi đã biết (biến `CUUNAN_DB_PASSWORD` bắt buộc trong
tệp compose mặc định; ảnh API không ghi được bộ đệm LLM nên tin mới trả 403), gắn nền bản đồ vào dịch vụ web, ghim thẻ ảnh
Ollama, lệnh dựng gói và lệnh khởi động không mạng, lệnh đặt lại có lưu trữ, kiểm thử lát cắt ba lượt, kiểm thử mã thoát
của bộ kiểm giấy phép, bật bảo vệ nhánh cho `feat/khung-du-an` (nhánh tích hợp mà mọi PR của lát cắt GĐ0 nhắm tới: #7–#12, #14,
#16). Nhánh `main` và `du-an/mo-ta-va-harness` chưa có `.github/workflows/ci.yml`; bảo vệ `main` bằng bước bắt buộc chỉ bật sau khi
PR #5 gộp vào `du-an/mo-ta-va-harness` (nếu bật sớm, PR #1 không bao giờ có lượt CI và bị chặn mãi). GĐ1: lệnh kiểm gói đầy đủ, ghim ảnh theo digest, bước promptfoo khi đổi prompt,
Playwright bắt buộc, sửa phân loại BSL-1.0 và văn bản tự do, hồ sơ quan sát (Langfuse theo F25), CSDL thí điểm thật trong CI.

## Bối cảnh kỹ thuật (Technical Context)

**Ngôn ngữ/Phiên bản (Language/Version)**: Python 3.12 (`backend/`, `tools/`); Bash (Git Bash trên Windows, bash trên Linux) cho `infra/offline/*.sh`; YAML cho Docker Compose và GitHub Actions; TypeScript chỉ ở kiểm thử Playwright có sẵn (`web/e2e/`)

**Phụ thuộc chính (Primary Dependencies)**: Docker Engine hoặc Docker Desktop với Compose v2 (máy demo, máy chuẩn bị); GitHub Actions (`actions/checkout@v5`, `astral-sh/setup-uv@v6`, `actions/setup-node@v5`, `actions/setup-python@v7`, `actions/upload-artifact@v4`); gitleaks v8.30.1 (MIT, tải bản phát hành); uv; pnpm; Ollama (ảnh `ollama/ollama`, MIT); pyyaml (đã có trong nhóm dev) cho kiểm thử cấu hình; thư viện chuẩn cho `tools/check_offline_bundle.py`

**Lưu trữ (Storage)**: không thêm kho. Vùng lưu Docker: `api-state` (`/state`: `ledger.jsonl` khi `CUUNAN_PERSIST_LEDGER=true`, thư mục `cache/` mới cho bộ đệm LLM ghi được, `archive/` mới cho lệnh đặt lại), `ollama` (trọng số mô hình). Bộ đệm hạt chỉ đọc `/data/cache/llm_cache.json` nằm trong ảnh. CSDL thí điểm theo `infra/db/schema.sql` chỉ ở tệp compose riêng (GĐ1 chạy trong CI)

**Kiểm thử (Testing)**: pytest `backend/tests/` (mới: `test_infra_config.py`, `test_llm_cache.py`, `test_deploy_smoke.py`, `test_e2e_slice.py`, `test_reset_state.py`, `test_offline_bundle.py`; sửa: `test_check_licenses.py`, `test_schema_sql.py`); Playwright `web/e2e/smoke.spec.ts` (có sẵn) chạy trên bàn trực dựng từ gói; diễn tập tay có biên bản ở `quickstart.md`; promptfoo `eval/` (GĐ1, chỉ nhà cung cấp quy tắc)

**Nền tảng đích (Target Platform)**: laptop demo và máy dự phòng (Windows 11 + Docker Desktop, hoặc Linux) chạy OFFLINE; máy chuẩn bị có Internet; CI `ubuntu-latest`

**Loại dự án (Project Type)**: hạ tầng và công cụ cho ứng dụng web: backend `backend/src/cuunan/` + bàn trực `web/`; tệp hạ tầng ở `infra/`, CI ở `.github/`, công cụ ở `tools/`

**Mục tiêu hiệu năng (Performance Goals)**: khởi động trên máy sạch ≤ 10 phút `[Mục tiêu]`; đặt lại ≤ 1 phút `[Mục tiêu]`; một lượt CI đủ bước bắt buộc ≤ 10 phút `[Mục tiêu]`; kiểm thử lát cắt ba lượt S1 bằng bộ quy tắc ≤ 60 giây trong CI `[Mục tiêu]`

**Ràng buộc (Constraints)**: chạy OFFLINE, không kéo ảnh hay mô hình khi khởi động (AG7, `--no-build --pull never`); không khóa, `.env` hay trạng thái phiên trong gói, ảnh hay kết quả CI (AG6); CI không cần bí mật (PR từ fork vẫn chạy); không thêm phụ thuộc nhóm cấm (ADR-0007); cổng chỉ mở trên `127.0.0.1`; không lệnh nào trong quy trình demo được `docker compose down -v` (xóa vùng lưu `ollama`); không sửa phần đang làm ở nhánh `feat/goong-geo` (`.gitleaks.toml`, `backend/env.example`, cổng geo)

**Quy mô/Phạm vi (Scale/Scope)**: kịch bản S1 (77 tin, `data/scenarios/S1-dong-dak-lak-2025-11/messages.jsonl`); 3 ảnh dịch vụ (api, web, ollama) + 1 ảnh CSDL thí điểm (GĐ1); mô hình `qwen3:1.7b` (khoảng 1,4 GB) hoặc `gemma4:e4b` (6,6–9,5 GB theo ADR-0006); gói dự kiến 4–15 GB `[Mục tiêu]`; 5 job trong `ci.yml` của nhánh `docs/speckit-specs` (backend, licenses, specs, web, secrets; 4 job đầu trừ `specs` đã chạy trên CI)

### Mã hiện có liên quan

| Đường dẫn | Vai trò | Ghi chú (lỗi đã biết, việc còn thiếu) |
|---|---|---|
| `infra/docker-compose.yml` | Dịch vụ api, web (profile `web`), ollama (profile `ollama`), db (profile `pilot`) | Dòng 58: `${CUUNAN_DB_PASSWORD:?…}` nằm trong tệp mặc định nên Compose đòi biến dù không bật profile `pilot` (lỗi đã biết); dòng 44: `ollama/ollama:latest`; dòng 29-40: web không gắn `public/tiles`, `public/basemaps-assets`; dòng 20: `CUUNAN_PERSIST_LEDGER: "true"` nên khởi động lại không làm sạch nhật ký |
| `backend/Dockerfile` | Ảnh API, uv, non-root `app` (uid 10001), healthcheck `/health` | Dòng 5, 15, 17: cần Internet khi dựng (ảnh uv, `uv sync`); dòng 20-27: `COPY data /data` thuộc root, `CUUNAN_LLM_CACHE_PATH=/data/cache/llm_cache.json` nên `JsonCache.put` gặp `PermissionError` |
| `web/Dockerfile` | Ảnh Next.js standalone, non-root `node` | Dòng 24: `pnpm install` cần Internet; nền `.pmtiles` và `basemaps-assets` bị `web/.dockerignore` loại, phải gắn khi chạy |
| `backend/src/cuunan/extraction/llm.py:134-162` | `JsonCache`: đọc tệp khi khởi tạo, `put()` ghi lại cả tệp | Không có đường hạt chỉ đọc; `put()` không bắt `OSError` |
| `backend/src/cuunan/extraction/service.py:161-193` | `_llm_fields`: tra bộ đệm, gọi LLM, `put()` | `put()` (dòng 192) nằm ngoài `try`, lỗi ghi lan ra `step_extract` |
| `backend/src/cuunan/api/main.py:75-79` | Bộ bắt `PermissionError` → HTTP 403 | Lỗi ghi bộ đệm thành 403 cho người gửi tin |
| `backend/src/cuunan/config.py:38-46` | `Settings`: `state_dir`, `persist_ledger`, `llm_cache_path`, `llm_provider`, `ollama_model` | Thêm `llm_cache_seed_path` (mới) |
| `backend/src/cuunan/ledger/ledger.py:40-49` | Nạp lại `ledger.jsonl` và `verify()` khi khởi tạo | Lệnh đặt lại dùng để đếm bản ghi và kiểm chuỗi trước khi lưu trữ |
| `backend/src/cuunan/replay/cli.py:21-59` | `cuunan-replay` | Cờ `--warm-cache` được khai báo nhưng không dùng (dòng 30); bộ đệm được ghi mỗi lần gọi trực tiếp nên vẫn làm nóng được với `--provider ollama` |
| `.github/workflows/ci.yml` | Job `backend`, `licenses`, `specs`, `web`, `secrets` | Dòng 41-42: `cuunan-replay … \| tee` chạy trong shell mặc định `bash -e` (không `pipefail`) nên lỗi phát lại không làm bước đỏ; chưa có job Playwright, promptfoo, CSDL thí điểm; `main`, `du-an/mo-ta-va-harness`, `feat/khung-du-an` chưa bảo vệ; job `specs` (dòng 71-81) chưa chạy trên CI, và `python tools/check_specs.py` toàn kho ở nhánh `docs/speckit-specs` ngày 10/12/2026 thoát 1 (lỗi ở spec khác) nên chưa đưa vào bước bắt buộc ở GĐ0 |
| `tools/check_licenses.py` | Phân loại giấy phép, thoát 1 khi có gói cấm | Dòng 22-25: `BSL-1` khớp cả BSL-1.0 (Boost); dòng 63-64: dòng đầu trường License tự do bị xếp `ok`; `main()` chưa có kiểm thử |
| `web/e2e/smoke.spec.ts` | Kiểm thử khói chặn mạng ngoài, kiểm ba vùng, nhãn chế độ | Không chạy trong CI; dùng trong diễn tập; tự bỏ qua mọi ca khi không với tới máy chủ (dòng 8-19), nên job CI chạy nó phải đỏ khi mọi ca bị bỏ qua (AC-F27-17) |
| `web/src/app/basemap-status/route.ts:16-22` | Báo có tệp nền và phông | `start.sh` dùng làm điểm sẵn sàng của nền |
| `web/scripts/fetch-tiles.mjs` | Cắt nền Đông Đắk Lắk từ bản dựng Protomaps (cần Internet) | Việc tải nền thuộc F12; F27 chép kết quả vào gói |

### Phụ thuộc mới và giấy phép (CC-09)

| Gói | Phiên bản | Giấy phép (SPDX) | Lý do | Đã ghi vào `docs/KHAI-BAO-SU-DUNG-AI.md` |
|---|---|---|---|---|
| — | — | — | Không thêm phụ thuộc mới vào `backend/` hay `web/`. Công cụ mới chỉ dùng thư viện chuẩn; kiểm thử cấu hình dùng pyyaml đã có trong nhóm dev | — |
| Ảnh `ollama/ollama` (ghim thẻ thay cho `latest`) | thẻ đang chạy trên máy chuẩn bị, ghi khi dựng gói (T013) | MIT | Đã dùng ở profile `ollama`; chỉ đổi cách ghim | Ghi ở T070 |
| Dịch vụ truy vết và thành phần phụ trợ (GĐ1) | theo lựa chọn của F25 | MIT cho lõi Langfuse (trừ `ee/`); kho đối tượng phải thay MinIO (AGPL) | Hồ sơ quan sát GĐ1 | Ghi ở T071, Vai A duyệt ở T045 |

## Kiểm tra hiến pháp (Constitution Check)

*CỔNG: phải qua trước Phase 0 và kiểm lại sau Phase 1.*

| Cổng | Nguyên tắc | Câu hỏi | Kết luận | Bằng chứng (tệp, kiểm thử) hoặc lý do |
|---|---|---|---|---|
| CC-01 | I | Hành động có hậu quả đều có người phê duyệt hoặc mẫu đã duyệt? | ĐẠT | Hành động vận hành có người duyệt: gộp mã qua bảo vệ nhánh (T022, `backend/tests/test_infra_config.py::test_required_checks_match_ci_jobs`); ngoại lệ giấy phép do Vai A duyệt (`tools/check_licenses.py` `EXCEPTIONS`); đặt lại cần cờ `--yes` (`backend/tests/test_reset_state.py::test_reset_requires_confirmation`). Không có tác dụng phụ ra người dân hay đội |
| CC-02 | II | Mọi bàn giao là hợp đồng có validator ngữ nghĩa? | KHÔNG ÁP DỤNG | F27 không thêm hay đổi hợp đồng miền; bảng kê gói và biên bản lưu trữ là tệp vận hành, kiểm bằng `tools/check_offline_bundle.py` (GĐ1) và kiểm thử đặt lại |
| CC-03 | III | Mọi chuyển trạng thái đi qua `transition()`? | ĐẠT | Kiểm thử lát cắt chỉ gọi `CommandCenter.ingest`, `propose_dispatch`, `decide_plan`, `team_update` (đều qua đồ thị và `transition()`), không đặt trạng thái tay: `backend/tests/test_e2e_slice.py::test_gd0_slice_three_consecutive_runs` (T030) |
| CC-04 | IV | Ưu tiên và phân công do quy tắc hoặc solver quyết, LLM chỉ trích xuất và diễn giải? | KHÔNG ÁP DỤNG | F27 không quyết ưu tiên hay phân công; CI chạy bằng bộ quy tắc, không gọi LLM |
| CC-05 | V | Tác dụng phụ qua Policy Guardian, sau `interrupt()`, có khóa idempotency? | KHÔNG ÁP DỤNG | Không có tác dụng phụ nghiệp vụ; kiểm thử lát cắt duyệt điều động qua `decide_plan` có sẵn (POL-004), không thêm đường vòng |
| CC-06 | VI | Mỗi quyết định sinh đúng một bản ghi nhật ký, chuỗi băm không đứt? | ĐẠT | Lệnh đặt lại không sửa hay xóa bản ghi, chỉ chuyển tệp nguyên vẹn và ghi mã băm, kết quả `verify()`: `backend/tests/test_reset_state.py::test_reset_archives_session_and_keeps_cache` (T031, T032); mỗi lượt lát cắt kiểm `ledger.verify()` (T030) |
| CC-07 | VII | Chạy OFFLINE, có nhãn nguồn và nhãn chế độ, số chưa đo có [Mục tiêu]? | ĐẠT | `infra/offline/start.sh` dùng `--no-build --pull never` (T015); kiểm thử khói chặn mạng `web/e2e/smoke.spec.ts`; tin thực địa có nhãn nguồn và OFFLINE `backend/tests/test_deploy_smoke.py::test_field_message_after_replay_reaches_queue_offline` (T012); mọi ngưỡng gắn `[Mục tiêu]` |
| CC-08 | VIII | Không dữ liệu cá nhân thô ra API nước ngoài hay vào nhật ký? | ĐẠT | Gói chỉ chép theo danh sách cho phép, không `.env`, không `/state` (T015); GĐ1 chặn tự động `backend/tests/test_offline_bundle.py::test_secret_and_state_files_rejected` (T040); CI không có bí mật, chỉ tải lên `replay-s1.json` tổng hợp |
| CC-09 | IX | Không phụ thuộc mới thuộc nhóm giấy phép bị cấm? | ĐẠT | Không phụ thuộc mới trong `backend/`, `web/`; mã thoát kiểm ở `backend/tests/test_check_licenses.py::test_main_exit_code_python_forbidden` (T020); bảng giấy phép ảnh và dịch vụ ở GĐ1 (T044, T045); MinIO AGPL bị loại khỏi hồ sơ quan sát (research.md R8) |
| CC-10 | X | Không dùng mã, dữ liệu, thuật ngữ của công trình tham khảo; đã khai báo AI? | ĐẠT | Spec, plan, tasks không dùng thuật ngữ cấm; khai báo AI ở T070 (`docs/KHAI-BAO-SU-DUNG-AI.md`) |
| CC-11 | XI | Kịch bản chấp nhận có kiểm thử viết trước, đủ định nghĩa hoàn thành? | ĐẠT | Mỗi phase có "Kiểm thử" trước "Cài đặt"; ma trận AC → kiểm thử ở `tasks.md`; AC chỉ kiểm được bằng diễn tập (AC-F27-01, AC-F27-03) có thêm kiểm thử tự động cho phần tự động hóa được (`backend/tests/test_infra_config.py`, `backend/tests/test_e2e_slice.py`) |
| CC-12 | XII | Chuỗi giao diện tiếng Việt có dấu; đầu vào thực địa có trong kịch bản? | ĐẠT | AC-F27-07 dùng tin không dấu có tên huyện cũ; lời nhắc của `start.sh`, `reset.sh`, `tools/check_offline_bundle.py` bằng tiếng Việt có dấu (`backend/tests/test_deploy_smoke.py`, `backend/tests/test_offline_bundle.py`) |

**Kiểm lại sau Phase 1**: 10/12/2026 — giữ nguyên kết luận. Thiết kế Phase 1 thêm mô-đun `cuunan/ops/reset.py` và trường cấu hình `llm_cache_seed_path`, không thêm hợp đồng miền hay tác dụng phụ; không cổng nào đổi sang VI PHẠM.

## Cấu trúc dự án (Project Structure)

### Tài liệu (tính năng này)

```text
specs/027-deploy-ci/
├── spec.md
├── plan.md                         # tệp này
├── research.md                     # Phase 0: R1–R10
├── data-model.md                   # Phase 1: gói, bảng kê, biên bản lưu trữ, cấu hình mới
├── quickstart.md                   # Phase 1: lệnh kiểm chứng và mẫu biên bản diễn tập
├── contracts/
│   ├── cli-offline-bundle.md       # build-bundle.sh, start.sh, reset.sh, check_offline_bundle.py
│   ├── readiness-endpoints.md      # /health và /basemap-status mà start.sh dựa vào
│   ├── bundle-manifest.schema.json # bảng kê gói (GĐ1)
│   └── ci-required-checks.md       # job CI và danh sách bước bắt buộc
├── checklists/
│   └── requirements.md
└── tasks.md
```

### Mã nguồn (gốc repo)

```text
infra/docker-compose.yml                    # sửa: bỏ db, ghim ollama, gắn nền, biến bộ đệm (T013)
infra/docker-compose.pilot.yml              # (mới) dịch vụ db thí điểm tách khỏi lệnh mặc định (T013)
infra/docker-compose.observability.yml      # (mới, GĐ1) hồ sơ quan sát theo F25 (T062)
infra/offline/demo.env                      # (mới) biến môi trường demo không bí mật (T013)
infra/offline/build-bundle.sh               # (mới) dựng gói trên máy có Internet (T015)
infra/offline/start.sh                      # (mới) một lệnh khởi động không mạng (T015)
infra/offline/reset.sh                      # (mới) đặt lại phiên, giữ mô hình (T032)
infra/offline/README.md                     # (mới) hướng dẫn gói (T015, T016)
infra/README.md                             # sửa: tệp pilot riêng, gói, cấm down -v (T013)
backend/Dockerfile                          # sửa: bộ đệm ghi được ở /state/cache, hạt ở /data/cache (T014)
backend/src/cuunan/config.py                # sửa: llm_cache_seed_path (T014)
backend/src/cuunan/extraction/llm.py        # sửa: JsonCache nạp hạt, put() không ném OSError (T014)
backend/src/cuunan/ops/__init__.py          # (mới)
backend/src/cuunan/ops/reset.py             # (mới) lưu trữ trạng thái phiên (T032)
tools/check_licenses.py                     # sửa GĐ1: BSL-1.0, văn bản tự do (T052)
tools/check_offline_bundle.py               # (mới, GĐ1) kiểm gói (T042)
.github/required-checks.txt                 # (mới) danh sách job bắt buộc (T022)
.github/workflows/ci.yml                    # sửa: pipefail cho bước phát lại (T021); GĐ1: job eval, job CSDL thí điểm (T053, T063)
eval/promptfooconfig.ci.yaml                # (mới, GĐ1) chỉ nhà cung cấp quy tắc (T051)
backend/tests/test_infra_config.py          # (mới) T010, T041, T060
backend/tests/test_llm_cache.py             # (mới) T011
backend/tests/test_deploy_smoke.py          # (mới) T012
backend/tests/test_e2e_slice.py             # (mới) T030
backend/tests/test_reset_state.py           # (mới) T031
backend/tests/test_offline_bundle.py        # (mới, GĐ1) T040
backend/tests/test_check_licenses.py        # sửa: T020, T050
backend/tests/test_schema_sql.py            # sửa GĐ1: T061
```

**Quyết định cấu trúc**: theo `docs/kien-truc/README.md` mục 2, `infra/` và `.github/` thuộc F27 (M7). Lệnh vỏ ở `infra/offline/`
chỉ gọi Docker Compose; mọi logic cần kiểm thử (lưu trữ phiên, bộ đệm) nằm trong gói `cuunan` để pytest chạy được không cần
Docker. Lệnh đặt lại chạy **bên trong** vùng chứa api (`docker compose run --rm --no-deps api python -m cuunan.ops.reset --yes`)
nên dùng đúng người dùng `app` và chỉ thấy vùng lưu `api-state`, không thể chạm vùng lưu `ollama`. `tools/check_offline_bundle.py`
đặt cạnh `tools/check_licenses.py` (thư viện chuẩn, nạp bằng `importlib` trong kiểm thử như `test_check_licenses.py`).

## Theo dõi độ phức tạp (Complexity Tracking)

> Chỉ điền khi có cổng VI PHẠM; mỗi cổng VI PHẠM một dòng.

| Cổng | Vi phạm | Vì sao cần | Phương án đơn giản hơn bị loại vì | Người duyệt |
|---|---|---|---|---|
| — | Không có vi phạm | — | — | — |

## Phase 0: Nghiên cứu (research.md)

- R1: Compose nội suy biến cho cả tệp trước khi lọc profile → tách `db` ra `infra/docker-compose.pilot.yml`.
- R2: Bộ đệm LLM trong ảnh: hạt chỉ đọc trong ảnh, bản ghi được trong `/state/cache`, `put()` không làm hỏng tiếp nhận.
- R3: Định dạng gói GĐ0 (`docker save`, xuất vùng lưu mô hình, `SHA256SUMS`) và GĐ1 (bảng kê JSON).
- R4: Ollama trong vùng chứa (profile `ollama`) hay trên máy chủ cho máy sạch; mô hình nào vào gói.
- R5: Next.js standalone phục vụ tệp `public/` gắn lúc chạy; phương án dự phòng.
- R6: Lệnh đặt lại: lưu trữ thay vì xóa; chạy trong vùng chứa api; khớp quy trình "lưu trữ kho cũ" của F02 và lời từ chối của F04.
- R7: Kiểm thử lát cắt ba lượt trong CI; xử lý lỗi an toàn của tính năng khác bằng `xfail(strict=True)`.
- R8: Bước bắt buộc với job có lọc đường dẫn (promptfoo); hồ sơ quan sát và MinIO AGPL.
- R9: Bảo vệ nhánh và danh sách bước bắt buộc trong kho.
- R10: Bộ phân loại giấy phép: BSL-1.0 so với BUSL; văn bản tự do.
- Sau phase này không còn điểm cần làm rõ trong spec và plan; câu hỏi cần cả nhóm quyết nằm ở research.md mục "Câu hỏi cho trưởng nhóm" kèm giả định mặc định.

## Phase 1: Thiết kế (data-model.md, contracts/, quickstart.md)

- **data-model.md**: cấu trúc thư mục gói, `SHA256SUMS` (GĐ0), bảng kê JSON (GĐ1), biên bản lưu trữ phiên, trường cấu hình mới `llm_cache_seed_path`, `demo.env`, danh sách bước bắt buộc.
- **contracts/**: lệnh dòng lệnh (`build-bundle.sh`, `start.sh`, `reset.sh`, `python -m cuunan.ops.reset`, `tools/check_offline_bundle.py`) với mã thoát và thông điệp; `/health` (`backend/src/cuunan/api/main.py:90-108`) và `/basemap-status` (`web/src/app/basemap-status/route.ts:16-22`) làm điểm sẵn sàng; lược đồ bảng kê; job CI và bước bắt buộc.
- **quickstart.md**: lệnh kiểm chứng theo `AGENTS.md` mục 8, diễn tập máy sạch (AC-F27-01), diễn tập ba lượt (AC-F27-03), mẫu biên bản.
