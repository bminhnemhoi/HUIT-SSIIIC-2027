# Kế hoạch triển khai (Implementation Plan): F28 — Gói minh bạch và tuân thủ

**Nhánh**: `docs/speckit-specs` | **Ngày**: 2026-12-10 | **Spec**: [spec.md](./spec.md)

**Đầu vào**: `specs/028-transparency-pack/spec.md`; hiến pháp `.specify/memory/constitution.md`; ADR-0007 (giấy phép), ADR-0008 (nhật ký); `docs/KHAI-BAO-SU-DUNG-AI.md`; spec F24 (`specs/024-eval-harness/`: bảng chỉ số, sổ đóng băng) và F27 (`specs/027-deploy-ci/`: bước kiểm giấy phép trong CI)

**Đối chiếu mã**: commit `f79e2cc` ngày 10/12/2026 (cùng commit với mục "Hiện trạng" của spec; riêng `docs/KHAI-BAO-SU-DUNG-AI.md` và `.github/workflows/ci.yml` đọc ở nhánh `docs/speckit-specs`, khác f79e2cc một dòng khai báo và job `specs`)

**Chủ spec**: Tiến (theo #2) — bản nháp do Minh chuẩn bị để Tiến dùng hoặc sửa.

**Tên mà spec nói bằng lời**: "dịch vụ bản đồ và địa chỉ trong nước" và "nhánh tích hợp bản đồ" = Goong, đang làm — nhánh feat/goong-geo (cổng geo chỉ chạy ONLINE, luật POL-007, phiên bản bộ luật mới); F28 không làm lại phần này, chỉ khai báo và thêm dòng DPIA khi nhánh được gộp. "Mô hình ngôn ngữ cục bộ" = Ollama (`qwen3:1.7b` trên máy dev; `gemma4:e4b` là mô hình đã chốt, chưa kéo về). "Mô hình đám mây" = API Claude qua gói `anthropic` (nhóm tùy chọn `cloud`). "Thư viện phụ trợ có thể gửi vết chạy" = `langsmith`, phụ thuộc bắc cầu của `langgraph` qua `langchain-core`.

## Tóm tắt (Summary)

F28 dựng **gói minh bạch** ở `docs/minh-bach/` (mới) gồm hai phần. Phần sinh tự động do `tools/transparency_pack.py` (mới,
thư viện chuẩn) làm: bảng phụ thuộc đủ mọi gói của `backend/uv.lock` và `web/pnpm-lock.yaml` kèm mã SPDX, nhóm, phân loại
ADR-0007; bảng phiên bản lấy từ nhật ký quyết định đã kiểm chuỗi. Phần viết tay có bước kiểm: thẻ mô hình, DPIA, hồ sơ tự
phân loại, chính sách lưu giữ, datasheet, mục ghi công. Bước kiểm chạy bằng pytest (`backend/tests/test_transparency_pack.py`,
`backend/tests/test_khai_bao.py`, đều mới) và một bước trong job `licenses` của CI (phối hợp F27).

Đã có ở f79e2cc: `tools/check_licenses.py` phân loại giấy phép (có kiểm thử `test_classify`), job CI `licenses` chặn gói cấm
ở nhóm sản phẩm; `docs/KHAI-BAO-SU-DUNG-AI.md` có bảng phụ thuộc viết tay gộp theo nhóm; `DecisionLogEntry` mang
`ruleset_version` trên mọi bản ghi và `model_version` trên bản ghi trích xuất, xếp mức (`backend/src/cuunan/service/center.py:269`, `:357`; các bản ghi khác để trống); datasheet S1. Khoảng hở: nhóm tùy chọn `cloud` không được kiểm giấy phép;
`_python_license` lấy nhãn phân loại hay văn bản tự do thay cho SPDX; khai báo AI có ba câu sai với mã. GĐ0 (trước 16:00
11/12) chỉ sửa khai báo AI và thêm kiểm thử đối chiếu khai báo với mã (T001, T002, T003); mọi phần còn lại ở GĐ1.

## Bối cảnh kỹ thuật (Technical Context)

**Ngôn ngữ/Phiên bản (Language/Version)**: Python 3.12 (`tools/`, `backend/tests/`); Markdown cho tài liệu ở `docs/minh-bach/`; JSON cho tệp đọc được bằng máy

**Phụ thuộc chính (Primary Dependencies)**: thư viện chuẩn (`tomllib` đọc `backend/uv.lock`, `importlib.metadata` đọc giấy phép gói đã cài, `json`, `ast` để liệt kê gói được nhập, `hashlib`); `pyyaml` (đã có trong nhóm dev, MIT) chỉ để đọc `web/pnpm-lock.yaml` nhiều tài liệu; đầu ra `pnpm licenses list --json` làm nguồn giấy phép gói Node như `tools/check_licenses.py` đang dùng

**Lưu trữ (Storage)**: không thêm kho. Tệp sinh tự động cam kết trong `docs/minh-bach/` (`phu-thuoc.md`, `phu-thuoc.json`, `phien-ban.md`); bảng ánh xạ và danh sách ngoại lệ viết tay ở `docs/minh-bach/giay-phep-anh-xa.json`; nhật ký đọc từ `backend/.state/ledger.jsonl` (khi `CUUNAN_PERSIST_LEDGER=true`) hoặc tệp xuất của F02

**Kiểm thử (Testing)**: pytest `backend/tests/test_transparency_pack.py` (mới), `backend/tests/test_khai_bao.py` (mới), `backend/tests/test_check_licenses.py` (có sẵn); dữ liệu kiểm thử là tệp khóa và nhật ký mẫu nhỏ trong `backend/tests/fixtures/minh_bach/` (mới); chặn mạng bằng cách thay `socket.socket` trong kiểm thử

**Nền tảng đích (Target Platform)**: máy lập trình (Windows 11, Linux) và CI `ubuntu-latest`; chạy OFFLINE

**Loại dự án (Project Type)**: công cụ và tài liệu cho ứng dụng web (backend `backend/src/cuunan/` + bàn trực `web/`); F28 không thêm mã vào `backend/src/`

**Mục tiêu hiệu năng (Performance Goals)**: sinh toàn bộ phần tự động ≤ 60 giây trên laptop demo `[Mục tiêu]`; bước kiểm gói trong CI ≤ 2 phút `[Mục tiêu]`

**Ràng buộc (Constraints)**: không mở kết nối mạng (AG7); không chép tải trọng nhật ký, chỉ đọc khóa `policy_version` (AG6, I7); không gói cấm trong nhóm sản phẩm và tùy chọn (ADR-0007); không đoán giấy phép; không ghi số đo tập phát triển vào thẻ mô hình (AG8); đầu ra tất định (sắp xếp theo hệ sinh thái, tên, phiên bản; không dấu thời gian chạy); không sửa phần đang làm ở nhánh feat/goong-geo

**Quy mô/Phạm vi (Scale/Scope)**: `backend/uv.lock` 79 gói (66 gói trong bao đóng sản phẩm gồm gói chỉ có trên một hệ điều hành; nhóm tùy chọn `cloud` thêm `anthropic`, `jiter`, `docstring-parser`; nhóm dev thêm pytest, ruff, pyright, pyyaml và phụ thuộc của chúng); `web/pnpm-lock.yaml` khoảng 700 khóa gói ở mục `packages` (đếm thô ngày 10/12/2026, gồm cả nhóm dev); 13 hợp đồng dữ liệu trong `backend/src/cuunan/domain/models.py` cộng 9 lược đồ đầu vào (`backend/src/cuunan/api/schemas.py`, hai lớp quyết định ở `backend/src/cuunan/service/center.py`) và kho dữ liệu cá nhân; 4 bộ dữ liệu cần datasheet ở GĐ1 (S1, `data/reference/` gồm đội, vùng ngập, bí danh địa danh; `eval/cases/`), thêm kịch bản GĐ1 khi F04 tạo

### Mã hiện có liên quan

| Đường dẫn | Vai trò | Ghi chú (lỗi đã biết, việc còn thiếu) |
|---|---|---|
| `tools/check_licenses.py` | Phân loại giấy phép, thoát 1 khi có gói cấm | Dòng 31-32: `EXCEPTIONS` rỗng, không có vai duyệt; dòng 54-64: lấy nhãn phân loại hoặc dòng đầu văn bản tự do; dòng 98-123 chỉ in dòng CẤM, CẦN XEM. F27 sửa phân loại (BSL-1.0, văn bản tự do); F28 dùng lại `classify()` và thêm bảng ánh xạ |
| `.github/workflows/ci.yml` | Job `licenses` (dòng 48-69) | Dòng 57: `uv export --no-dev` không kèm `--extra cloud`; F28 thêm bước kiểm bảng phụ thuộc và kiểm gói, phối hợp F27 |
| `docs/KHAI-BAO-SU-DUNG-AI.md` | Khai báo dùng AI, mục 4 "Phụ thuộc" | Dòng 21: số ca kiểm thử ghi cứng; dòng 23: "cú pháp qua pglast" (không có trong `backend/uv.lock`); dòng 40: `langgraph-checkpoint-sqlite` "dùng ở" `backend/src/cuunan/graph/` nhưng mã dùng `InMemorySaver` (`backend/src/cuunan/graph/pipelines.py:15`); thiếu `numpy` (nhập ở `backend/src/cuunan/dispatch/solver.py:71`) |
| `backend/src/cuunan/domain/models.py` | 13 hợp đồng dữ liệu | Bước kiểm DPIA đọc danh sách trường qua `model_fields`, không đọc dữ liệu |
| `backend/src/cuunan/api/schemas.py`, `backend/src/cuunan/service/center.py` | Lược đồ đầu vào (`MessageIn` … `ReplayIn`, dòng 13-55; `ReviewDecision`, `PlanDecision`, dòng 80-88) | `MessageIn.phone` (dòng 17) là chỗ duy nhất số điện thoại thô đi vào trước kho dữ liệu cá nhân; các ô `reason`, `note` là chữ tự do. Bước kiểm DPIA phải đọc cả 9 lớp này, không chỉ hợp đồng miền |
| `backend/src/cuunan/ledger/ledger.py` | Nạp lại, `verify()`, `LedgerIntegrityError` | Dòng 40-49, 96-104; bảng phiên bản gọi `verify()` trước khi đọc |
| `backend/src/cuunan/policy/engine.py` | `POLICY_VERSION` (dòng 35) | Dòng 66-79: `policy_version` chỉ trong tải trọng bản ghi khác `CHO_PHEP`; nhánh feat/goong-geo nâng phiên bản bộ luật |
| `backend/src/cuunan/__init__.py`, `backend/src/cuunan/extraction/service.py`, `backend/src/cuunan/extraction/llm.py`, `backend/src/cuunan/triage/scoring.py` | Phiên bản khai trong mã | `RULESET_VERSION` (dòng 8), `RULES_VERSION` (dòng 24), `PROMPT_VERSION` (dòng 21), `TRIAGE_MODEL_VERSION` (dòng 50) |
| `backend/src/cuunan/extraction/llm.py` | Kênh ra ngoài: `OllamaClient` (dòng 68-95, `httpx` tới `ollama_url`), `AnthropicClient` (dòng 98-131) | Bảng kênh ra ngoài của DPIA lấy từ đây; `backend/src/cuunan/extraction/service.py:170-182` chặn mô hình đám mây ở OFFLINE và qua POL-003 |
| `backend/src/cuunan/config.py` | Cấu hình mô hình | Dòng 46-50: `llm_provider` mặc định `none`, `ollama_model` `qwen3:1.7b`, mô hình đám mây tùy chọn |
| `backend/src/cuunan/service/center.py` | Ghi nhật ký | Dòng 504-515 (lý do tự do khi đổi mức), 536-541 (ghi chú tự do khi gọi lại), 587-592 (tọa độ khi ghim vị trí), 716-722 (ghi chú khi duyệt phương án): rủi ro mở trong DPIA, F02 sửa |
| `backend/src/cuunan/nlp/normalize.py`, `backend/src/cuunan/policy/rules/pol_003_cloud_pii.py` | Che số điện thoại | Dòng 14 và dòng 12: chỉ số di động; khoảng hở số máy bàn và họ tên ghi ở DPIA, F06 và F18 sửa |
| `infra/db/schema.sql` | Lược đồ thí điểm | Dòng 113-118: `pii.contact.purge_after` là chỗ thực thi thời hạn lưu dữ liệu cá nhân |
| `data/scenarios/S1-dong-dak-lak-2025-11/datasheet.md` | Datasheet mẫu (mục 1-11) | Khung datasheet chung lấy theo tệp này |

### Phụ thuộc mới và giấy phép (CC-09)

| Gói | Phiên bản | Giấy phép (SPDX) | Lý do | Đã ghi vào `docs/KHAI-BAO-SU-DUNG-AI.md` |
|---|---|---|---|---|
| — | — | — | Không thêm phụ thuộc mới vào `backend/` hay `web/`. `tools/transparency_pack.py` dùng thư viện chuẩn; đọc `web/pnpm-lock.yaml` bằng `pyyaml` đã có trong nhóm dev | — |

## Kiểm tra hiến pháp (Constitution Check)

*CỔNG: phải qua trước Phase 0 và kiểm lại sau Phase 1.*

| Cổng | Nguyên tắc | Câu hỏi | Kết luận | Bằng chứng (tệp, kiểm thử) hoặc lý do |
|---|---|---|---|---|
| CC-01 | I | Hành động có hậu quả đều có người phê duyệt hoặc mẫu đã duyệt? | ĐẠT | Nộp gói, duyệt ngoại lệ giấy phép, ghi số đo vào thẻ đều do Vai A duyệt (spec, bảng "Hành động có hậu quả"); ngoại lệ thiếu lý do hoặc vai duyệt làm bước kiểm đỏ: `backend/tests/test_transparency_pack.py::test_review_packages_need_reason` (T011); bật kênh có thể mang dữ liệu thật cần hợp đồng xử lý dữ liệu, ghi ở DPIA (T031) |
| CC-02 | II | Mọi bàn giao là hợp đồng có validator ngữ nghĩa? | KHÔNG ÁP DỤNG | F28 không thêm hay đổi hợp đồng miền; chỉ đọc lược đồ hợp đồng và nhật ký. Tệp JSON sinh ra có lược đồ ở `contracts/transparency-pack-cli.md`, kiểm bằng `backend/tests/test_transparency_pack.py` |
| CC-03 | III | Mọi chuyển trạng thái đi qua `transition()`? | KHÔNG ÁP DỤNG | F28 không đổi trạng thái sự vụ, không gọi máy trạng thái |
| CC-04 | IV | Ưu tiên và phân công do quy tắc hoặc solver quyết, LLM chỉ trích xuất và diễn giải? | KHÔNG ÁP DỤNG | F28 không dùng LLM và không quyết ưu tiên hay phân công; thẻ mô hình chỉ mô tả |
| CC-05 | V | Tác dụng phụ qua Policy Guardian, sau `interrupt()`, có khóa idempotency? | KHÔNG ÁP DỤNG | Không có tác dụng phụ ra người dân hay đội; lệnh sinh gói chỉ ghi tệp trong `docs/minh-bach/`, chạy lại cho cùng kết quả (`backend/tests/test_transparency_pack.py::test_deps_offline_deterministic`, T010) |
| CC-06 | VI | Mỗi quyết định sinh đúng một bản ghi nhật ký, chuỗi băm không đứt? | ĐẠT | Bảng phiên bản gọi `verify()` của `backend/src/cuunan/ledger/ledger.py` trước khi đọc và dừng khi đứt chuỗi: `backend/tests/test_transparency_pack.py::test_broken_ledger_stops` (T020); không ghi bản ghi nào |
| CC-07 | VII | Chạy OFFLINE, có nhãn nguồn và nhãn chế độ, số chưa đo có [Mục tiêu]? | ĐẠT | Lệnh sinh chạy khi chặn mạng: `backend/tests/test_transparency_pack.py::test_deps_offline_deterministic` (T010); số trong thẻ mô hình có nguồn hoặc `[Mục tiêu]`: `backend/tests/test_transparency_pack.py::test_model_card_numbers_sourced` (T021); thẻ ghi nhãn `live`, `cached`, `rules` (T022, T025) |
| CC-08 | VIII | Không dữ liệu cá nhân thô ra API nước ngoài hay vào nhật ký? | ĐẠT | Bảng phiên bản không chép tải trọng: `backend/tests/test_transparency_pack.py::test_versions_from_ledger_no_payload` (T020); DPIA liệt kê mọi kênh ra ngoài, kiểm tự động: `backend/tests/test_transparency_pack.py::test_dpia_outbound_channels_zero_real_pii` (T031); kênh mô hình đám mây đã chặn ở OFFLINE `backend/tests/test_extraction_service.py::test_cloud_llm_not_called_offline` |
| CC-09 | IX | Không phụ thuộc mới thuộc nhóm giấy phép bị cấm? | ĐẠT | Không phụ thuộc mới; bảng phụ thuộc kiểm cả nhóm tùy chọn: `backend/tests/test_transparency_pack.py::test_dependency_table_covers_lockfiles` (T010); phân loại có sẵn `backend/tests/test_check_licenses.py::test_classify` |
| CC-10 | X | Không dùng mã, dữ liệu, thuật ngữ của công trình tham khảo; đã khai báo AI? | ĐẠT | Spec, plan, tasks không dùng thuật ngữ cấm; khai báo AI khớp với mã: `backend/tests/test_khai_bao.py::test_declared_usage_matches_imports` (T001); khai báo cho F28 ở T003, T062 (`docs/KHAI-BAO-SU-DUNG-AI.md`) |
| CC-11 | XI | Kịch bản chấp nhận có kiểm thử viết trước, đủ định nghĩa hoàn thành? | ĐẠT | Mỗi phase có "Kiểm thử" trước "Cài đặt"; ma trận AC → kiểm thử ở `tasks.md`; AC chỉ rà được bằng người (AC-F28-15, AC-F28-16, AC-F28-18) có thêm bước kiểm cấu trúc `backend/tests/test_transparency_pack.py::test_self_classification_sections` (T040) |
| CC-12 | XII | Chuỗi giao diện tiếng Việt có dấu; đầu vào thực địa có trong kịch bản? | ĐẠT | Tài liệu gói viết tiếng Việt có dấu; AC-F28-13 dùng tin không dấu kèm số máy bàn, AC-F28-17 dùng tên đơn vị hành chính cũ không dấu; thông điệp lỗi của lệnh bằng tiếng Việt (`backend/tests/test_transparency_pack.py::test_table_drift_detected`, T012) |

**Kiểm lại sau Phase 1**: 10/12/2026 — giữ nguyên kết luận. Thiết kế Phase 1 thêm `tools/transparency_pack.py` và tài liệu ở `docs/minh-bach/`, không thêm mã vào `backend/src/`, không thêm hợp đồng miền hay tác dụng phụ; không cổng nào đổi sang VI PHẠM.

## Cấu trúc dự án (Project Structure)

### Tài liệu (tính năng này)

```text
specs/028-transparency-pack/
├── spec.md
├── plan.md                          # tệp này
├── research.md                      # Phase 0: R1–R9, câu hỏi cho trưởng nhóm
├── data-model.md                    # Phase 1: dòng phụ thuộc, dòng phiên bản, dòng DPIA, kênh ra ngoài, quy tắc lưu giữ, datasheet
├── quickstart.md                    # Phase 1: lệnh kiểm chứng
├── contracts/
│   └── transparency-pack-cli.md     # lệnh tools/transparency_pack.py: đối số, mã thoát, tệp đầu ra, lược đồ JSON
├── checklists/
│   └── requirements.md
└── tasks.md
```

### Mã nguồn (gốc repo)

```text
tools/transparency_pack.py                         # (mới) lệnh deps, versions, check, build (T013–T016, T023, T024, T035, T036, T054)
docs/minh-bach/README.md                           # (mới) mục lục gói, trạng thái từng phần (T003, T070)
docs/minh-bach/phu-thuoc.md                        # (mới, sinh tự động) bảng phụ thuộc (T013)
docs/minh-bach/phu-thuoc.json                      # (mới, sinh tự động) bản đọc được bằng máy (T013)
docs/minh-bach/giay-phep-anh-xa.json               # (mới, viết tay) bảng ánh xạ SPDX và danh sách ngoại lệ (T015, T018)
docs/minh-bach/phien-ban.md                        # (mới, sinh tự động) bảng phiên bản từ nhật ký (T023)
docs/minh-bach/the-mo-hinh.md                      # (mới) thẻ mô hình (T025)
docs/minh-bach/dpia.md                             # (mới) bản nháp DPIA (T034, T036)
docs/minh-bach/tu-phan-loai-ai.md                  # (mới) bản nháp hồ sơ tự phân loại (T042)
docs/minh-bach/chinh-sach-luu-giu.md               # (mới) chính sách lưu giữ (T043)
docs/minh-bach/ghi-cong.md                         # (mới) ghi công nguồn bên thứ ba, rủi ro chủ quyền (T053)
data/reference/datasheet.md                        # (mới) datasheet dữ liệu tham chiếu (T051)
eval/cases/datasheet.md                            # (mới) datasheet tệp ca đánh giá (T052)
docs/KHAI-BAO-SU-DUNG-AI.md                        # sửa: câu sai (T002), dòng F28 (T003, T062), dòng dịch vụ bản đồ (T061)
.github/workflows/ci.yml                           # sửa: bước kiểm gói trong job licenses, kèm nhóm cloud (T017)
backend/tests/test_khai_bao.py                     # (mới) T001, T060
backend/tests/test_transparency_pack.py            # (mới) T010–T012, T020–T022, T030–T033, T040, T050
backend/tests/fixtures/minh_bach/                  # (mới) tệp khóa, nhật ký, bảng chỉ số mẫu nhỏ (T004)
```

**Quyết định cấu trúc**: theo `docs/kien-truc/README.md` mục 2, M7 gồm công cụ và tài liệu tuân thủ; F28 không thêm mã vào
`backend/src/cuunan/`. `tools/transparency_pack.py` đặt cạnh `tools/check_licenses.py`, nhập `classify()` của tệp đó bằng
`importlib` (như `backend/tests/test_check_licenses.py`) để một bộ phân loại duy nhất được dùng cho CI và gói. Kiểm thử nằm ở
`backend/tests/` để chạy chung `uv run pytest -q`; bước kiểm DPIA nhập `cuunan.domain.models` để đọc `model_fields`, không
khởi tạo dịch vụ nào. Tài liệu viết tay nằm ở `docs/minh-bach/` để BTC và giám khảo tìm thấy một chỗ.

## Theo dõi độ phức tạp (Complexity Tracking)

> Chỉ điền khi có cổng VI PHẠM; mỗi cổng VI PHẠM một dòng.

| Cổng | Vi phạm | Vì sao cần | Phương án đơn giản hơn bị loại vì | Người duyệt |
|---|---|---|---|---|
| — | Không có vi phạm | — | — | — |

## Phase 0: Nghiên cứu (research.md)

- R1: Nguồn tên gói và giấy phép: `tomllib` trên `backend/uv.lock` (nhóm sản phẩm, `optional-dependencies`, `dev-dependencies`, đánh dấu nền tảng) và `importlib.metadata`; `web/pnpm-lock.yaml` hai tài liệu YAML cùng đầu ra `pnpm licenses list --json`.
- R2: Mã SPDX: `License-Expression` trước, rồi bảng ánh xạ cho nhãn phân loại và văn bản tự do, không có thì "chưa xác định"; phối hợp sửa phân loại của F27.
- R3: Phạm vi "mọi gói" và nhóm áp chặn (clarify 1); gói chỉ có trên một hệ điều hành.
- R4: Bảng phiên bản từ nhật ký: khóa được đọc, nhãn "khai trong mã, chưa thấy trong nhật ký".
- R5: Thẻ mô hình: nguồn số đo là `eval/results/<id>/report.json` chế độ `ket-qua` của F24 và băm trong `eval/FROZEN.md`.
- R6: DPIA: khung theo Nghị định 356/2025/NĐ-CP (mức chắc chắn thứ cấp), cơ sở pháp lý Luật 91/2025/QH15 Điều 19, phân loại vị trí là dữ liệu nhạy cảm.
- R7: Kênh ra ngoài: liệt kê từ mã (`httpx`, `anthropic`, `langsmith`), kiểm tự động bằng `ast`; dịch vụ bản đồ trong nước đang làm — nhánh feat/goong-geo.
- R8: Chính sách lưu giữ: loại dữ liệu, thời hạn mặc định `[Mục tiêu]`, chỗ thực thi.
- R9: Kiểm khai báo AI với mã: ánh xạ tên mô-đun → tên gói; phạm vi GĐ0.
- Sau phase này không còn điểm cần làm rõ trong spec và plan; câu hỏi cần cả nhóm quyết nằm ở research.md mục "Câu hỏi cho trưởng nhóm" kèm giả định mặc định.

## Phase 1: Thiết kế (data-model.md, contracts/, quickstart.md)

- **data-model.md**: dòng phụ thuộc, bảng ánh xạ và ngoại lệ, dòng phiên bản, dòng chỉ số của thẻ mô hình, dòng trường DPIA, kênh ra ngoài, rủi ro mở, quy tắc lưu giữ, khung datasheet; quy tắc tất định khi sinh.
- **contracts/**: `transparency-pack-cli.md` mô tả `python tools/transparency_pack.py deps|versions|check|build`, mã thoát, thông điệp tiếng Việt, tệp đầu ra và lược đồ `phu-thuoc.json`, `giay-phep-anh-xa.json`.
- **quickstart.md**: lệnh kiểm chứng theo `AGENTS.md` mục 8 cùng lệnh của gói, chạy khi chặn mạng.
