# Kế hoạch triển khai (Implementation Plan): F24 — Bộ khung đánh giá: bộ ca hồi quy, chỉ số và baseline người

**Nhánh**: `docs/speckit-specs` | **Ngày**: 2026-12-10 | **Spec**: [spec.md](./spec.md)

**Đầu vào**: `specs/024-eval-harness/spec.md`; hiến pháp `.specify/memory/constitution.md`; ADR-0006, ADR-0007 (`docs/adr/`); spec F04 `specs/004-replay-simulator/spec.md`

**Đối chiếu mã**: commit `f79e2cc` ngày 10/12/2026 (cùng commit với mục "Hiện trạng" của spec; `backend/` và `eval/` ở nhánh `docs/speckit-specs` giống hệt commit này)

**Chủ spec**: Tiến (theo #2) — bản nháp do Minh chuẩn bị để Tiến dùng hoặc sửa

## Tóm tắt (Summary)

F24 có sẵn phần lõi của GĐ0: 21 ca tổng hợp ở `eval/cases/tiep-nhan.yaml`, provider chạy toàn bộ pipeline tiếp nhận
(`eval/provider.py`), bộ chấm dùng chung cho promptfoo và pytest (`eval/grade.py`), và bản chạy cùng bộ ca bằng quy tắc
trong CI (`backend/tests/test_eval_cases.py`). GĐ0 còn ba việc: (1) bộ chấm kiểm bất biến từ nhật ký quyết định cho MỌI ca
(AG3, AG4, AG6, AG7, I7) và kiểm lược đồ đầu ra, để vế "vi phạm schema hoặc chính sách" của tiêu chí 1 có thật; cột
`ollama` không còn chấm kết quả `rules` khi mô hình rơi về quy tắc; (2) tệp ca "lỗi đã biết" chạy ở chế độ xfail nghiêm
cho các lỗi an toàn tìm thấy ngày 10/12; (3) sửa chữ: bộ 21 ca là tập phát triển. GĐ1 thêm tập giữ riêng đóng băng có
băm, giao thức viết trước, script chỉ số có bootstrap theo sự vụ, baseline người và TTO, bộ chạy pass^5, baseline máy
và cắt bỏ. Mọi mã mới nằm trong `eval/` và `backend/tests/`; F24 không sửa mã quyết định của sản phẩm.

## Bối cảnh kỹ thuật (Technical Context)

**Ngôn ngữ/Phiên bản (Language/Version)**: Python 3.12 (venv của `backend/`, quản lý bằng uv); promptfoo chạy qua `npx` (Node 20+) chỉ cho lệnh đánh giá chạy tay

**Phụ thuộc chính (Primary Dependencies)**: thư viện chuẩn (`hashlib`, `random`, `statistics`, `json`, `socket` cho kiểm thử chặn mạng); `pyyaml` (đã có trong nhóm `dev`); `pytest`; promptfoo (MIT, `npx`, đã khai báo). GĐ1, chỉ cho baseline cộng đồng: `transformers`, `torch`, `vinai/phobert-base` trong môi trường riêng `eval/requirements-baseline.txt`

**Lưu trữ (Storage)**: tệp trong `eval/`: ca YAML, bảng khai `eval/cases/manifest.yaml`, sổ đóng băng `eval/FROZEN.md`, giao thức `eval/PROTOCOL.md`, kết quả `eval/results/` (chỉ commit bản tóm tắt được dẫn trên slide). Mỗi ca chạy trên `MemoryStore` của một `CommandCenter` mới; `persist_ledger=False`

**Kiểm thử (Testing)**: pytest `backend/tests/test_eval_*.py` chạy trong bước "Kiểm thử" của `.github/workflows/ci.yml:39-40`; promptfoo `eval/promptfooconfig.yaml` chạy tay trước demo; không có giao diện nên không có Playwright

**Nền tảng đích (Target Platform)**: laptop demo Windows chạy OFFLINE (mô hình cục bộ qua Ollama); CI ubuntu-latest không khóa API

**Loại dự án (Project Type)**: khung đánh giá ngoài sản phẩm: `eval/` (ca, provider, bộ chấm, script) + `backend/tests/` (kiểm thử của khung)

**Mục tiêu hiệu năng (Performance Goals)**: bộ ca bằng quy tắc chạy dưới 60 giây trong CI `[Mục tiêu]`; script chỉ số với 2.000 vòng bootstrap trên 1.000 tin dưới 5 phút trên laptop demo `[Mục tiêu]`; pass^5 (10 kịch bản × 5 lượt) dưới 2 giờ với mô hình cục bộ `[Mục tiêu]`

**Ràng buộc (Constraints)**: chạy OFFLINE (AG7); không gửi dữ liệu cá nhân ra ngoài, dữ liệu ca là tổng hợp (AG6); không chỉnh quy tắc hay lời nhắc trên tập giữ riêng (hiến pháp XI); dữ liệu NC chỉ trong `eval/` (IX); máy dev ít bộ nhớ nên kiểm thử của khung phải nhẹ, không nạp mô hình trong CI

**Quy mô/Phạm vi (Scale/Scope)**: GĐ0: 21 ca phát triển + 5 ca lỗi đã biết; GĐ1: ≥ 50 ca giữ riêng `[Mục tiêu]` + S2 của F04; 10 kịch bản đầu–cuối × 5 lượt; 100 yêu cầu cho baseline người; tổng nhãn S1–S4 300–1.000 tin `[Mục tiêu]` thuộc F04

### Mã hiện có liên quan

| Đường dẫn | Vai trò | Ghi chú (lỗi đã biết, việc còn thiếu) |
|---|---|---|
| `eval/provider.py:26-52` | `run_pipeline` chạy một tin trong một `CommandCenter` mới, trả trường trích xuất, mức, trạng thái, nguồn | một tin mỗi ca; không trả dấu hiệu nhật ký; không ghi nhà cung cấp được yêu cầu |
| `eval/grade.py:21-52` | `grade` so `expect_*`; `get_assert` cho promptfoo ở dòng 55-61 | chỉ kiểm số điện thoại khi ca khai `expect_redacted` (48-49); chấp nhận mọi nguồn `live`, `cached`, `rules` (50-51) |
| `eval/promptfooconfig.yaml:12-28` | hai provider (`none`, `ollama`), `is-json` + `grade.py`, một tệp ca | `description` (dòng 7) chưa nói vai trò tập; dòng đầu tệp ca và `eval/README.md:3` gọi bộ ca là "độc lập"; lệnh ở dòng 5 dùng `promptfoo@latest`, buộc tra registry nên không chắc chạy được khi rút mạng |
| `backend/tests/test_eval_cases.py:26-35` | `test_case_count`, `test_rules_pipeline_on_eval_case` | chỉ đọc `tiep-nhan.yaml`; không chặn mạng; không có ca xfail |
| `backend/src/cuunan/service/center.py:203-250` | `ingest` công khai: che số, ghi `MSG:RECEIVED`, gọi đồ thị tiếp nhận | khung chạy chỉ dùng cổng này cùng `review`, `decide_plan`, `propose_dispatch` |
| `backend/src/cuunan/service/center.py:322-359` | `_retriage` và bản ghi `TRIAGE` có `category`, `decided_by` | 329-342: quyết định cũ của hệ thống bị thay thẳng, có thể hạ P1 (lỗi của F01, F11); bộ chấm đọc hai bản ghi `TRIAGE` liên tiếp để phát hiện |
| `backend/src/cuunan/policy/engine.py:64-80` | `check` ghi `POLICY:<verdict>` với `payload.by = "<actor_kind>:<actor_id>"` | bộ chấm đếm `POLICY:CHAN` có `by` bắt đầu bằng `system:` hoặc `model:` |
| `backend/src/cuunan/extraction/service.py:161-193` | `_llm_fields`: bộ đệm trả `cached` (166-169); `LlmError` rơi về `rules` (190-191) | lý do có AC-F24-06; pass^5 phải dùng bộ đệm tạm |
| `backend/src/cuunan/ledger/ledger.py:96` | `verify()` kiểm chuỗi băm | gọi cho mọi ca (I7) |
| `backend/src/cuunan/replay/evaluate.py:39-138` | chỉ số phát lại S1 theo trạng thái cuối | thuộc F04; script chỉ số của F24 đọc đầu ra, không sửa |
| `backend/src/cuunan/config.py:38-43` | `mode`, `persist_ledger`, `llm_cache_path` | khung chạy ghi đè `llm_cache_path` bằng thư mục tạm qua `model_copy` |

### Phụ thuộc mới và giấy phép (CC-09)

| Gói | Phiên bản | Giấy phép (SPDX) | Lý do | Đã ghi vào `docs/KHAI-BAO-SU-DUNG-AI.md` |
|---|---|---|---|---|
| — (GĐ0) | — | — | Không thêm phụ thuộc mới; promptfoo và pyyaml đã khai báo | Đã có |
| transformers (GĐ1, chỉ `eval/`) | ≥ 4.46 | Apache-2.0 | Baseline mô hình phân loại cộng đồng (T043) | Chưa: T047 |
| torch (GĐ1, chỉ `eval/`) | ≥ 2.4 (bản CPU) | BSD-3-Clause | Như trên | Chưa: T047 |
| vinai/phobert-base (trọng số) | bản trên Hugging Face | MIT | Như trên; KHÔNG dùng phobert-base-v2 (AGPL-3.0) | Chưa: T047 |

Ba gói GĐ1 nằm trong `eval/requirements-baseline.txt` và một venv riêng, không vào `backend/pyproject.toml`, nên
`tools/check_licenses.py` cho sản phẩm không đổi kết quả.

## Kiểm tra hiến pháp (Constitution Check)

*CỔNG: phải qua trước Phase 0 và kiểm lại sau Phase 1.*

| Cổng | Nguyên tắc | Câu hỏi | Kết luận | Bằng chứng (tệp, kiểm thử) hoặc lý do |
|---|---|---|---|---|
| CC-01 | I | Hành động có hậu quả đều có người phê duyệt hoặc mẫu đã duyệt? | ĐẠT | F24 không có tác dụng phụ ra ngoài. Đóng băng và con số lên slide do Vai A duyệt qua PR (`eval/FROZEN.md`, T022). Bộ chạy đầu–cuối phê duyệt điều động bằng `decide_plan` công khai trong phiên chạy riêng của bộ đánh giá, kiểm ở `backend/tests/test_eval_e2e.py::test_runner_uses_public_api_only` |
| CC-02 | II | Mọi bàn giao là hợp đồng có validator ngữ nghĩa? | ĐẠT | Hợp đồng sản phẩm không đổi. `EvalResult` có lược đồ và bộ chấm từ chối kết quả sai lược đồ: `eval/grade.py` (T004), `backend/tests/test_eval_grade.py::test_schema_invalid_output_fails` |
| CC-03 | III | Mọi chuyển trạng thái đi qua `transition()`? | ĐẠT | Khung chạy không gán trạng thái; chỉ gọi `ingest`, `review`, `propose_dispatch`, `decide_plan`: `eval/provider.py`, `eval/e2e_runner.py` (T038), `backend/tests/test_eval_e2e.py::test_runner_uses_public_api_only` |
| CC-04 | IV | Ưu tiên và phân công do quy tắc hoặc solver quyết, LLM chỉ trích xuất và diễn giải? | ĐẠT | Baseline mô hình ngôn ngữ xếp mức chỉ sống trong `eval/baselines/llm_zero_shot.py`, không nối vào sản phẩm; bộ chấm tất định, không dùng LLM làm giám khảo: `backend/tests/test_eval_baselines.py::test_ablation_keeps_product_config` |
| CC-05 | V | Tác dụng phụ qua Policy Guardian, sau `interrupt()`, có khóa idempotency? | ĐẠT | F24 không thêm tác dụng phụ; đếm phán quyết `POLICY:CHAN` của hành động hệ thống đề nghị là vi phạm: `eval/grade.py` (T004), `backend/tests/test_eval_grade.py::test_mutant_policy_block_fails_ag3`. Baseline đám mây qua POL-003 |
| CC-06 | VI | Mỗi quyết định sinh đúng một bản ghi nhật ký, chuỗi băm không đứt? | ĐẠT | F24 không ghi quyết định; mỗi ca gọi `ledger.verify()` và chuỗi hỏng là vi phạm I7: `backend/tests/test_eval_grade.py::test_ledger_invalid_fails_i7` |
| CC-07 | VII | Chạy OFFLINE, có nhãn nguồn và nhãn chế độ, số chưa đo có [Mục tiêu]? | ĐẠT | `backend/tests/test_eval_cases.py::test_rules_pipeline_offline_no_network`, `backend/tests/test_eval_cases.py::test_dev_set_not_called_held_out`, `backend/tests/test_eval_metrics.py::test_run_summary_fields` (vai trò tập, chế độ, đếm theo nguồn) |
| CC-08 | VIII | Không dữ liệu cá nhân thô ra API nước ngoài hay vào nhật ký? | ĐẠT | Bộ chấm quét số gốc trong văn bản đã lưu và nhật ký ở mọi ca: `backend/tests/test_eval_grade.py::test_mutant_phone_left_fails_ag6`; văn bản đồng ý và bảng bí danh ở ngoài repo (`eval/human-baseline/HUONG-DAN.md`, T032) |
| CC-09 | IX | Không phụ thuộc mới thuộc nhóm giấy phép bị cấm? | ĐẠT | GĐ0 không thêm gói; GĐ1 chỉ Apache-2.0, BSD-3-Clause, MIT trong `eval/requirements-baseline.txt`; dữ liệu NC chỉ trong `eval/`: `backend/tests/test_eval_license_guard.py::test_nc_data_only_in_eval` |
| CC-10 | X | Không dùng mã, dữ liệu, thuật ngữ của công trình tham khảo; đã khai báo AI? | ĐẠT | Ca, bộ chấm và giao thức do đội viết; từ khóa baseline viết riêng (T041); khai báo ở `docs/KHAI-BAO-SU-DUNG-AI.md` (T012, T047) |
| CC-11 | XI | Kịch bản chấp nhận có kiểm thử viết trước, đủ định nghĩa hoàn thành? | ĐẠT | Ma trận AC → kiểm thử ở `specs/024-eval-harness/tasks.md`; mọi phase có "Kiểm thử" trước "Cài đặt"; tập giữ riêng đóng băng: `backend/tests/test_eval_frozen.py::test_hash_mismatch_refuses_result_mode` |
| CC-12 | XII | Chuỗi giao diện tiếng Việt có dấu; đầu vào thực địa có trong kịch bản? | ĐẠT | Lý do chấm và bảng chỉ số viết tiếng Việt có dấu; ca không dấu, teencode, tin hỗn hợp, tên đơn vị hành chính cũ ở `eval/cases/loi-da-biet.yaml` (T006) và `eval/cases/giu-rieng-01.yaml` (T017) |

**Kiểm lại sau Phase 1**: 10/12/2026 — giữ nguyên 12 kết luận sau khi viết `data-model.md` và `contracts/eval-harness.md`:
không có hợp đồng sản phẩm mới, không có endpoint mới, không có tác dụng phụ mới.

## Cấu trúc dự án (Project Structure)

### Tài liệu (tính năng này)

```text
specs/024-eval-harness/
├── spec.md                  # soạn theo mẫu dự án, có phiên làm rõ 2026-12-10
├── plan.md                  # tệp này
├── research.md              # Phase 0
├── data-model.md            # Phase 1
├── quickstart.md            # Phase 1
├── contracts/
│   └── eval-harness.md      # Phase 1: lược đồ ca, kết quả, mã lý do, lệnh dòng lệnh
├── checklists/
│   └── requirements.md      # chất lượng yêu cầu
└── tasks.md                 # /speckit-tasks
```

### Mã nguồn (gốc repo)

```text
eval/provider.py                         # sửa (T003, T008): dấu hiệu nhật ký, nhiều tin, đề xuất điều động
eval/grade.py                            # sửa (T004, T009): lược đồ, bất biến, lỗi đã biết
eval/promptfooconfig.yaml                # sửa (T009, T011): thêm tệp ca, mô tả đúng vai trò tập
eval/README.md                           # sửa (T005, T011)
eval/cases/tiep-nhan.yaml                # sửa dòng đầu (T011)
eval/cases/manifest.yaml                 # (mới, T011) bảng khai vai trò tập
eval/cases/loi-da-biet.yaml              # (mới, T006)
eval/cases/giu-rieng-01.yaml             # (mới, T017, GĐ1)
eval/cases/giu-rieng-02.yaml             # (mới, T018, GĐ1)
eval/cases/DATASHEET.md                  # (mới, T020, GĐ1)
eval/PROTOCOL.md                         # (mới, T016, GĐ1)
eval/FROZEN.md                           # (mới, T021, GĐ1)
eval/freeze.py, eval/stats.py            # (mới, T019, T021, GĐ1)
eval/metrics.py, eval/timing.py          # (mới, T026–T029, GĐ1)
eval/run_summary.py                      # (mới, T030, GĐ1)
eval/human_baseline.py, eval/tto.py      # (mới, T033, T035, GĐ1)
eval/human-baseline/HUONG-DAN.md         # (mới, T032, GĐ1)
eval/e2e/*.yaml, eval/e2e_runner.py      # (mới, T037, T038, GĐ1)
eval/baselines/*.py, eval/ablations.py   # (mới, T041–T044, GĐ1)
eval/external/NGUON.md                   # (mới, T023, GĐ1)
eval/requirements-baseline.txt           # (mới, T043, GĐ1)
backend/tests/test_eval_cases.py         # sửa (T002, T007, T010)
backend/tests/test_eval_grade.py         # (mới, T001)
backend/tests/test_eval_frozen.py        # (mới, T013, GĐ1)
backend/tests/test_eval_stats.py         # (mới, T014, GĐ1)
backend/tests/test_eval_license_guard.py # (mới, T015, GĐ1)
backend/tests/test_eval_metrics.py       # (mới, T024, T025, GĐ1)
backend/tests/test_eval_human_baseline.py# (mới, T031, GĐ1)
backend/tests/test_eval_e2e.py           # (mới, T036, GĐ1)
backend/tests/test_eval_baselines.py     # (mới, T040, GĐ1)
docs/KHAI-BAO-SU-DUNG-AI.md              # sửa (T012, T047)
```

**Quyết định cấu trúc**: `docs/kien-truc/README.md` mục 2 đặt bộ ca và script đánh giá ở `eval/`, dùng chung với pytest;
kiểm thử của khung nằm ở `backend/tests/` để chạy trong bước kiểm thử có sẵn của CI mà không thêm job. Không mô-đun nào
trong `backend/src/cuunan/` bị sửa: lỗi an toàn do F01, F08, F11 sửa, bộ chấm theo tin do F04 làm.

## Theo dõi độ phức tạp (Complexity Tracking)

> Chỉ điền khi có cổng VI PHẠM; mỗi cổng VI PHẠM một dòng.

| Cổng | Vi phạm | Vì sao cần | Phương án đơn giản hơn bị loại vì | Người duyệt |
|---|---|---|---|---|
| — | Không có vi phạm | — | — | — |

## Phase 0: Nghiên cứu (research.md)

Mười lăm quyết định, mỗi quyết định theo dạng Quyết định / Lý do / Phương án đã cân nhắc:

- R1 cổng chặn GĐ0 (pytest trong CI, lệnh đánh giá chạy tay); R2 cách phát hiện từng vi phạm từ nhật ký; R3 cột "mô
  hình" và nguồn `rules`, `cached`; R4 lỗi đã biết bằng xfail nghiêm; R5 ca nhiều tin; R6 bảng khai vai trò tập; R7
  thành phần và địa bàn tập giữ riêng; R8 sổ đóng băng; R9 thống kê (bootstrap theo sự vụ, kappa) bằng thư viện chuẩn;
  R10 định nghĩa pass^k và lượt bị loại; R11 TTO từ nhật ký; R12 chi phí; R13 baseline máy; R14 cắt bỏ không đổi cấu
  hình; R15 mã thoát của promptfoo.
- Sau phase này không còn điểm cần làm rõ trong spec và plan; các câu hỏi chỉ nhóm trả lời được nằm ở cuối `research.md`
  kèm giả định mặc định.

## Phase 1: Thiết kế (data-model.md, contracts/, quickstart.md)

- **data-model.md**: `EvalCase`, `CaseFileManifest`, `EvalResult`, `GradeOutcome` và mã lý do, `FrozenEntry`,
  `EvalProtocol`, `RunSummary`, `MetricReport`, `HumanBaselineSheet`, `E2EScenario`, `E2ERun`; ràng buộc và validator.
- **contracts/eval-harness.md**: lược đồ biến của ca và kết quả của provider (hợp đồng giữa provider và bộ chấm), mã lý
  do chấm, định dạng bảng khai và sổ đóng băng, lệnh dòng lệnh của script GĐ1 và mã thoát. Không có endpoint API mới.
- **quickstart.md**: lệnh kiểm chứng GĐ0 ở chế độ OFFLINE (pytest bộ ca, lệnh đánh giá, phát lại S1, linter spec) và lệnh
  GĐ1 dự kiến, kèm kết quả mong đợi.
