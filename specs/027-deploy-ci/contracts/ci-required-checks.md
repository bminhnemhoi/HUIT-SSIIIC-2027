# Hợp đồng CI và bước bắt buộc (F27)

Nguồn: `.github/workflows/ci.yml` trên nhánh `docs/speckit-specs` (đọc ngày 10/12/2026). Mọi job chạy trên `pull_request`, `push`
vào `main` và `workflow_dispatch`, quyền `contents: read`, không dùng bí mật nào (AG7: PR từ nhánh của người ngoài vẫn chạy đủ).

## Job hiện có (GĐ0)

| Id job | Tên hiển thị (dùng trong bảo vệ nhánh) | Bước | Dòng |
|---|---|---|---|
| `backend` | backend (ruff, pyright, pytest, replay S1) | `ruff check`, `ruff format --check` cho `backend/`, `eval/`, `tools/`; `pyright src`; `pytest -q --cov=cuunan`; `cuunan-replay --provider none --json \| tee replay-s1.json` (lệnh thoát 1 khi có lỗi phát lại, nhưng shell mặc định của bước là `bash -e` không có `pipefail` nên mã thoát bị `tee` che: lỗi đã biết, sửa ở T021); tải lên `replay-s1.json` | 19-46 |
| `licenses` | giấy phép phụ thuộc (ADR-0007) | `uv export --no-dev` → `tools/check_licenses.py python --only`; `pnpm licenses list --prod --json` → `tools/check_licenses.py node` | 48-69 |
| `specs` | cấu trúc spec (Spec Kit, FEATURES.md mục 5) | `python tools/check_specs.py` (chế độ mặc định) | 71-81 |
| `web` | web (lint, typecheck, build) | `pnpm install --frozen-lockfile`, `pnpm lint`, `pnpm typecheck`, `pnpm build` | 83-98 |
| `secrets` | quét bí mật (gitleaks) | gitleaks v8.30.1 `git . --redact --verbose`; tự nạp `.gitleaks.toml` ở gốc kho khi tệp có mặt (tệp đang làm ở nhánh `feat/goong-geo`) | 100-111 |

Cập nhật 31/12/2026: `pytest` chạy khoảng 30 phút trên một máy nên job `backend` được chia. `backend-lint` chạy ruff, pyright, bộ
kiểm kịch bản và phát lại S1; `backend-tests` chạy `pytest` theo bốn phần tệp; `backend` giữ nguyên tên hiển thị trong danh sách bắt
buộc, gộp độ phủ và đỏ khi một phần đỏ. Kiểm thử trình duyệt cũng vậy: `e2e-parts` chạy ba phần (`--shard`), `e2e` mang tên trong
danh sách bắt buộc và đỏ khi một phần không đạt. Tệp danh sách đã đủ bảy tên của T054; `test_required_checks_match_ci_jobs` cấm ghi tên
job chia theo ma trận vì GitHub không bao giờ báo kết quả cho tên đó.

Kiểm thử mới của F27 (`test_infra_config.py`, `test_llm_cache.py`, `test_deploy_smoke.py`, `test_e2e_slice.py`,
`test_reset_state.py`, thêm ca ở `test_check_licenses.py`) chạy trong job `backend` qua `pytest`, không cần job mới.

## Bước bắt buộc (T022)

`.github/required-checks.txt` liệt kê tên hiển thị của bốn job đã chạy trên CI: `backend`, `licenses`, `web`, `secrets`. Job `specs`
chưa chạy trên CI (chỉ có ở nhánh `docs/speckit-specs`) và lệnh kiểm spec toàn kho ngày 10/12/2026 thoát 1 vì lỗi ở spec khác, nên
nó vào danh sách ở GĐ1 (T054). Áp cho `feat/khung-du-an` ngay (mọi PR của lát cắt GĐ0 nhắm nhánh này); `main` chỉ bật bước bắt buộc
sau khi PR #5 gộp vào `du-an/mo-ta-va-harness`, vì `main` chưa có `ci.yml` và PR #1 sẽ không bao giờ có lượt CI. Cài đặt (Vai A):

```bash
# đọc lại sau khi cài; phải liệt kê đủ bốn tên (GĐ0)
gh api repos/bminhnemhoi/HUIT-SSIIIC-2027/branches/feat%2Fkhung-du-an/protection --jq '.required_status_checks.contexts'
gh api repos/bminhnemhoi/HUIT-SSIIIC-2027/rulesets
```

Yêu cầu: bắt buộc bốn bước (GĐ0), bắt buộc một lượt duyệt của người khác tác giả, cấm đẩy thẳng vào nhánh được bảo vệ. Kiểm thử
`backend/tests/test_infra_config.py::test_required_checks_match_ci_jobs` khẳng định mỗi dòng không phải chú thích trong
`.github/required-checks.txt` khớp đúng một `jobs.<id>.name` trong `ci.yml`.

Cập nhật 31/12/2026 (T054): danh sách có đủ bảy job, thêm `eval`, `e2e`, `specs`, và áp cho cả `main` vì `main` đã có `ci.yml`. Quy
tắc để Vai A nhập nằm ở `.github/ruleset-bao-ve-nhanh.json`; cách bật và lệnh kiểm mới ở `quickstart.md` mục 6. Mỗi job bắt buộc phải
luôn chạy: không lọc theo nhánh hay đường dẫn, không `continue-on-error`, tên không chứa biến ma trận, và có `needs` thì phải có
`if: ${{ !cancelled() }}` (GitHub coi job bị bỏ qua là đạt).

## Job thêm ở GĐ1

| Id job (dự kiến) | Tên hiển thị | Ghi chú |
|---|---|---|
| `eval` | đánh giá bộ ca khi đổi lời nhắc (promptfoo, quy tắc) | luôn chạy; tự bỏ bước nặng khi PR không đổi `backend/src/cuunan/extraction/**` hoặc `eval/**` (research R8); `eval/promptfooconfig.ci.yaml` |
| `e2e` | do F12 thêm (kiểm thử trình duyệt; kế hoạch của F12 dùng máy chủ giả lập trong CI) | F27 chỉ thêm vào danh sách bắt buộc (T054); job phải đỏ khi mọi ca bị bỏ qua vì không với tới máy chủ (`web/e2e/smoke.spec.ts:8-19` tự bỏ qua) |
| `specs` | cấu trúc spec (đã có trong `ci.yml` của nhánh `docs/speckit-specs`) | vào danh sách bắt buộc ở T054 khi lệnh kiểm spec toàn kho thoát 0 |
| `pilot-db` | CSDL thí điểm (lược đồ trên PostGIS tạm) | dựng ảnh từ `infra/db/Dockerfile` (`postgis/postgis:17-3.5` + pgvector) ngay trong job rồi `docker run` (khối `services:` của GitHub Actions không dựng được Dockerfile); mật khẩu tạo ngẫu nhiên trong job, không phải bí mật của kho; chạy `test_schema_sql.py` với `CUUNAN_TEST_DB_URL` |
