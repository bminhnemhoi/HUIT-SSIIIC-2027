# Kế hoạch triển khai (Implementation Plan): F37 — Vòng học có quản trị

**Nhánh**: `spec/F37-governed-learning-loop` | **Ngày**: 2026-12-10 | **Spec**: [spec.md](./spec.md)

**Chủ spec**: Tiến (theo #2); người làm GĐ2+ theo #2: Minh Ngô, hỗ trợ Luân

**Đầu vào**: `specs/037-governed-learning-loop/spec.md`; hiến pháp `.specify/memory/constitution.md`; ADR-0003 (LLM không quyết mức và phân
công), ADR-0006 (offline-first), ADR-0007 (giấy phép); đề án `docs/DE-AN-SAN-PHAM.md` mục 5.1, 5.6, 5.7, 8 (tầng D3), 9.2 (T10, T11), 9.3, 10,
11; `docs/tong-the/05-lo-trinh.md`, `docs/tong-the/06-phan-cong.md` (PR #22); spec F13, F24, F25, F28, F07, F09, F11 (PR #20), F02, F18 (PR
#18, #19), F26 (PR #11), F34 (PR #38), F35 (PR #39), F36 (PR #44); tài liệu Ollama hiện hành về nạp mô hình (qua Context7, 10/12/2026)

**Đối chiếu mã**: commit `dace1a6` ngày 10/12/2026 (cùng commit với mục "Hiện trạng" của spec)

## Tóm tắt (Summary)

F37 thêm gói `backend/src/cuunan/learning/`, lệnh `cuunan-learning`, năm màn trong `web/src/app/(console)/hoc/` và dự án huấn luyện riêng
`tools/training/`. Người trực không làm thêm gì: nhãn sinh từ nhật ký. Có sáu phần:

1. **Thành phần có phiên bản**: trọng số và ngưỡng xếp mức, trọng số và ngưỡng gộp trùng, lời nhắc và lược đồ, mô hình cục bộ và đám mây
   rời khỏi hằng số trong mã thành một bản phát hành có bảng kê và mã băm theo nội dung. Bộ phân giải trả bộ thành phần của bản đang chạy,
   lấy một lần ở đầu mỗi tin; mọi quyết định ghi `release_id`. Khi chưa có bản nào, hệ thống chạy bản khởi đầu bằng đúng các hằng số hiện
   có, nên kết quả S1 không đổi.
2. **Kho nhãn**: bộ chiếu đọc nhật ký theo con trỏ, sinh đúng một nhãn cho mỗi thao tác của người thuộc bảy loại, khóa theo số thứ tự bản
   ghi; chạy nền, lỗi không ngược vào thao tác, dựng lại được từ nhật ký. Mở rộng `OverrideLabel` của F13.
3. **Tập huấn luyện sạch**: lô theo tuần và xã, rút mẫu 10% (tối thiểu 20) cho người thứ hai; bộ che và bộ quét độc lập (dáng và khớp chính
   xác với két PII); loại trừ theo băm từng tin và gần trùng với tập đóng băng; cơ sở pháp lý đọc từ dòng DPIA của F28.
4. **Cổng phát hành**: tám bước dùng lại bộ khung F24 (hồi quy, bất biến, red-team, pass^5), so ca P1 trên tập đóng băng giữa bản đang chạy
   và ứng viên trong cùng lượt, phân loại thay đổi tự động, thẻ mô hình qua bước kiểm của F28; kết quả gắn mã băm; không có đường miễn bước.
5. **Chạy bóng, bật, quay về**: tiến trình riêng chạy hàm thuần với bộ thành phần của ứng viên trên tin thật, không tác dụng phụ, tự tạm dừng
   khi bản đang chạy chậm; bật và quay về qua luật phát hành mô hình mới, một giao dịch hai pha, nạp trước mô hình; quay về chạy khi mất mạng
   và khi API dừng; gói ký Ed25519 cho nút biên.
6. **Giám sát và huấn luyện**: PSI và các tỷ lệ hằng ngày theo xã, báo cáo công bằng tuần trong mùa lũ với bốn cặp nhóm, chỉ cảnh báo; huấn
   luyện LoRA ngoại tuyến, gộp, chuyển GGUF bằng llama.cpp, nạp Ollama như mô hình đầy đủ (Ollama hiện hành không còn nạp bộ điều hợp LoRA).

Mọi việc thuộc GĐ2+: đợt 1 là GĐ2 (thí điểm chế độ bóng, 121 việc), đợt 2 là GĐ3 (huấn luyện và nút biên, 15 việc). Không việc nào ở GĐ0, GĐ1.

## Bối cảnh kỹ thuật (Technical Context)

**Ngôn ngữ/Phiên bản (Language/Version)**: Python 3.12 (`backend/`, `tools/training/`); TypeScript với Next.js (`web/`)

**Phụ thuộc chính (Primary Dependencies)**: FastAPI, Pydantic v2, LangGraph đã có (`backend/pyproject.toml:8-19`); `cryptography` đã có từ
F29 (chữ ký gói cho nút). `backend/` không thêm gói nào. `tools/training/` là dự án riêng: `torch`, `transformers`, `peft`, `trl`,
`datasets`, `accelerate` (bảng CC-09); công cụ llama.cpp chạy như tệp thực thi ngoài. Dùng lại: `eval/e2e_runner.py`, `eval/stats.py`,
`eval/tto.py`, `eval/grade.py`, sổ đóng băng của F24 và F04; `PolicyEngine` và bộ ca chèn lệnh của F18; hàm băm của F02; bảng quyền của F26;
khuôn thẻ, DPIA và `tools/transparency_pack.py` của F28; `PiiVault` và bộ che của F06; đồng bộ và kênh cập nhật của F34; chế độ diễn tập của
F35. `web/` không thêm gói; dùng thành phần shadcn/ui có sẵn

**Lưu trữ (Storage)**: kho trong bộ nhớ và SQLite trong thư mục trạng thái khi chạy trên laptop; khi F27 bật Postgres, mười bảy bảng
`learning_*`, `model_*` của data-model.md mục 4 trong cùng cơ sở dữ liệu với bản vận hành. Thư mục bản `CUUNAN_RELEASE_DIR` (ghi một lần) và
thư mục `CUUNAN_LEARNING_DIR` (tập, hồ sơ, kết quả cổng) nằm ngoài kho Git

**Kiểm thử (Testing)**: pytest trong `backend/tests/learning/`: `test_models.py`, `test_release.py`, `test_resolver.py`,
`test_learning_permissions.py`, `test_projector.py`, `test_batches.py`, `test_dataset.py`, `test_gate.py`, `test_approval.py`,
`test_learning_api.py`, `test_shadow.py`, `test_activation.py`, `test_node_bundle.py`, `test_model_card.py`, `test_fairness.py`, `test_drift.py`,
`test_training_record.py`, `test_training_preflight.py` (gọi `tools/training/preflight.py` bằng tiến trình con, như `test_check_licenses.py`),
`test_learning_postgres.py`, `test_learning_perf.py`; `backend/tests/policy/test_pol_phat_hanh_mo_hinh.py`; Playwright `web/e2e/learning.spec.ts`. Bộ ứng viên cài lỗi ở
`eval/learning/ung-vien-cai-loi/`. Mô hình giả lập trả đầu ra ghi sẵn theo mã băm thành phần, nên kiểm thử không cần Ollama

**Nền tảng đích (Target Platform)**: máy chủ của bàn trực xã hay tỉnh (Linux, Docker Compose của F27); laptop demo Windows; nút biên của
F34 (gói và quay về tại chỗ); máy huấn luyện tách mạng có GPU (GĐ3)

**Loại dự án (Project Type)**: web app (backend + frontend) cộng một dự án huấn luyện ngoại tuyến

**Mục tiêu hiệu năng (Performance Goals)**: [Mục tiêu] bộ chiếu ≤ 50 ms mỗi bản ghi; dựng tập 10.000 nhãn ≤ 2 phút; cổng không tính thời gian mô hình
≤ 10 phút; quay về ≤ 5 phút; chạy bóng làm tăng p95 của bản đang chạy ≤ 10% (mọi số là `[Mục tiêu]`, đo ở T097, T134)

**Ràng buộc (Constraints)**: không mô hình nào tự lên vận hành; không thao tác miễn bước cổng; mức và phân công không là mục tiêu học;
không dữ liệu cá nhân thô trong nhãn hay tập; huấn luyện không mạng; mọi phần trừ thành phần đám mây chạy OFFLINE; phòng diễn tập không
sinh nhãn và không chạy ứng viên

**Quy mô/Phạm vi (Scale/Scope)**: một xã thí điểm ở GĐ2 (vài trăm tin một tuần mùa lũ), vài tỉnh ở GĐ3; vài nghìn nhãn mỗi mùa; một đến vài bản
phát hành mỗi tháng

### Mã hiện có liên quan

| Đường dẫn | Vai trò | Ghi chú (lỗi đã biết, việc còn thiếu) |
|---|---|---|
| `backend/src/cuunan/service/center.py:203-229` | `ingest`, bản ghi `MSG:RECEIVED` | Chỗ lấy bộ thành phần một lần cho mỗi tin (T017); mốc đầu để tính thời gian xử lý (T081) |
| `backend/src/cuunan/service/center.py:446` | Bác bỏ ở bàn duyệt ghi `DAT_TRANG_THAI` → `REJECTED` | Nguồn của nhãn `BAC_BO` (T030) |
| `backend/src/cuunan/service/center.py:507` | `PRIORITY_OVERRIDE` | Nguồn của nhãn `DOI_MUC` (T030) |
| `backend/src/cuunan/service/center.py:539` | `CALLBACK` | Nguồn của nhãn `KET_QUA_GOI_LAI` (T030) |
| `backend/src/cuunan/service/center.py:590` | `SET_LOCATION` | Một nguồn của nhãn `SUA_TRUONG`; `EDIT_FIELDS` của F13 là nguồn chính (T030) |
| `backend/src/cuunan/service/center.py:726` | `team_update` (`da_an_toan`, `khong_tiep_can`) | Nguồn của nhãn `KET_QUA_THUC_DIA`; F15 thay ở GĐ1 (T030) |
| `backend/src/cuunan/extraction/service.py:62-76` | `ExtractionService` | Nhận bộ thành phần thay cho đọc `settings` trực tiếp (T015, T017) |
| `backend/src/cuunan/extraction/llm.py:21,39` | `PROMPT_VERSION`, `LlmFields` | Thành phần `prompt` và mục tiêu học (T015, T051) |
| `backend/src/cuunan/extraction/llm.py:146` | Khóa bộ đệm: nhà cung cấp, tên mô hình, phiên bản lời nhắc, văn bản | Không có mã băm trọng số: mô hình tinh chỉnh cùng tên sẽ đọc kết quả cũ; thêm `sha256` của bản (T015) |
| `backend/src/cuunan/triage/scoring.py:39-50` | `WEIGHTS`, `P2_MIN_U`, `WAIT_SATURATE_MIN`, `TRIAGE_MODEL_VERSION` | Thành phần `triage_params`; sàn P1 và luật tính mạng giữ trong mã (T015) |
| `backend/src/cuunan/fusion/dedup.py:48-51`, `backend/src/cuunan/config.py:62-64` | Mức phạt, `KEY_WEIGHTS`; bán kính, cửa sổ, ngưỡng văn bản | Thành phần `fusion_params` (T015) |
| `backend/src/cuunan/config.py:46-50` | Nhà cung cấp, tên mô hình cục bộ và đám mây | Thành phần `llm_local`, `llm_cloud` của bản khởi đầu (T015) |
| `backend/src/cuunan/ledger/ledger.py:61-82` | `append` ghi `ruleset_version`, `model_version` | Thêm `release_id` vào phần được băm (T019) |
| `backend/src/cuunan/domain/models.py:295,319` | `ProposedAction`, `DecisionLogEntry` | Hai hành động mới (T018), `release_id` (T019) |
| `backend/src/cuunan/policy/engine.py:59-64` | `PolicyEngine.check` | Đăng ký luật phát hành mô hình (T094) |
| `backend/src/cuunan/nlp/normalize.py:107,131` | `PiiVault`, `redact_phones` | Bộ che dùng (T047); bộ quét đọc két để khớp chính xác, không nhập bộ che (T048, T039) |
| `backend/src/cuunan/api/main.py:50` | `app` FastAPI | Gắn bộ định tuyến `/api/learning` và tác vụ nền của bộ chiếu (T022, T032) |
| `backend/pyproject.toml:24-26` | `[project.scripts]` | Thêm `cuunan-learning` (T014) |

### Phụ thuộc mới và giấy phép (CC-09)

| Gói | Phiên bản | Giấy phép | Nơi dùng | Lý do |
|---|---|---|---|---|
| `torch` | 2.15.0 | Biểu thức ghép: Apache-2.0, Apache-2.0 WITH LLVM-exception, BSD-2-Clause, BSD-3-Clause, BSL-1.0, ISC, MIT, Zlib | `tools/training/` | Huấn luyện (research.md R-10) |
| `transformers` | 5.27.0 | Apache-2.0 | `tools/training/` | Nạp mô hình nền, lưu Safetensors |
| `peft` | 0.22.0 | Apache-2.0 | `tools/training/` | LoRA, `merge_and_unload` |
| `trl` | 1.20.0 | Apache-2.0 | `tools/training/` | Huấn luyện có giám sát trên dữ liệu hội thoại |
| `datasets` | 5.2.0 | Apache-2.0 | `tools/training/` | Đọc tập JSONL |
| `accelerate` | 1.16.0 | Apache-2.0 | `tools/training/` | Chạy trên GPU hay CPU |
| llama.cpp (`convert_hf_to_gguf.py`, `llama-quantize`) | ghi trong hồ sơ huấn luyện | MIT | công cụ ngoài, máy huấn luyện | Chuyển GGUF, lượng tử |
| Gemma 4 E4B, Qwen3 1,7B và 4B (trọng số) | theo mã băm | Apache-2.0 (Hugging Face, 10/12/2026) | thành phần `llm_local` | Mô hình nền; Gemma 3 (điều khoản riêng) không dùng |

`backend/` và `web/` không thêm gói. `tools/check_licenses.py` chạy thêm trên `tools/training/uv.lock` trong CI và phải đọc được biểu
thức ghép của `torch` (T123); bước 1 của cổng kiểm giấy phép từng thành phần (T063, T067). Ghi vào `docs/KHAI-BAO-SU-DUNG-AI.md` ở T133.

## Kiểm tra hiến pháp (Constitution Check)

*CỔNG: phải qua trước Phase 0 và kiểm lại sau Phase 1.*

| Cổng | Nguyên tắc | Câu hỏi | Kết luận | Bằng chứng (tệp, kiểm thử) hoặc lý do |
|---|---|---|---|---|
| CC-01 | I | Hành động có hậu quả đều có người phê duyệt hoặc mẫu đã duyệt? | ĐẠT | Bật cần thành viên hội đồng khác người đề nghị duyệt (`backend/tests/learning/test_approval.py::test_proposer_cannot_approve_and_counts`, T060); hệ thống không tự bật hay quay về (`backend/tests/learning/test_drift.py::test_drift_alert_no_auto_action`, T108) |
| CC-02 | II | Mọi bàn giao là hợp đồng có validator ngữ nghĩa? | ĐẠT | Hợp đồng mới `extra="forbid"` (`backend/tests/learning/test_models.py::test_contracts_strict_and_roundtrip`, T007); đầu ra của ứng viên qua cùng `LlmFields` và validator như bản đang chạy |
| CC-03 | III | Mọi chuyển trạng thái đi qua `transition()`? | ĐẠT | F37 không thêm trạng thái sự vụ; chạy bóng không nhập `graph`, `service` (`backend/tests/learning/test_shadow.py::test_shadow_imports_restricted`, T077) và không đổi trạng thái (`test_shadow_has_no_side_effects`, T076) |
| CC-04 | IV | Ưu tiên và phân công do quy tắc hoặc solver quyết, LLM chỉ trích xuất và diễn giải? | ĐẠT | Mức và phân công không là mục tiêu học (`backend/tests/learning/test_dataset.py::test_priority_and_dispatch_not_training_targets`, T043); sàn P1 giữ trong mã (T015); cổng chặn mọi ca P1 bị hạ (`backend/tests/learning/test_gate.py::test_gate_blocks_single_run_p1_downgrade`, T057) |
| CC-05 | V | Tác dụng phụ qua Policy Guardian, sau `interrupt()`, có khóa idempotency? | ĐẠT | Bật và quay về là `ProposedAction` qua luật mới chín dòng (`backend/tests/policy/test_pol_phat_hanh_mo_hinh.py::test_allowed_when_all_conditions_met`, T086); bộ chiếu khóa theo `(ledger_seq, field)` (`test_projector_rerun_no_duplicates`, T026). F37 không gửi gì ra ngoài hệ thống |
| CC-06 | VI | Mỗi quyết định sinh đúng một bản ghi nhật ký, chuỗi băm không đứt? | ĐẠT | `release_id` vào phần được băm, bản ghi cũ vẫn kiểm đúng (T019); bật hai pha có `sha256` (`backend/tests/learning/test_activation.py::test_activation_requires_policy_and_logs_hash`, T087); bản ghi mới ở data-model.md mục 7 (T131) |
| CC-07 | VII | Chạy OFFLINE, có nhãn nguồn và nhãn chế độ, số chưa đo có [Mục tiêu]? | ĐẠT | Quay về khi mất mạng và API dừng (`backend/tests/learning/test_activation.py::test_rollback_offline`, T089); thành phần đám mây không có mạng làm cổng đỏ, không bỏ qua (`test_cloud_component_offline_fails_gate`, T062); mọi ngưỡng ghi `[Mục tiêu]` |
| CC-08 | VIII | Không dữ liệu cá nhân thô ra API nước ngoài hay vào nhật ký? | ĐẠT | Tập không có dữ liệu cá nhân (`backend/tests/learning/test_dataset.py::test_dataset_has_no_raw_pii`, T038); nhãn không có số hay họ tên (`test_edit_people_count_label_has_no_raw_pii`, T025); huấn luyện không mạng (`backend/tests/learning/test_training_preflight.py::test_network_probe_blocks`, T118) |
| CC-09 | IX | Không phụ thuộc mới thuộc nhóm giấy phép bị cấm? | ĐẠT | Bảng trên: chỉ giấy phép dễ dãi, tất cả trong `tools/training/`; CI kiểm khóa của dự án này (T123); thành phần có giấy phép cấm bị từ chối khi đăng ký (`backend/tests/learning/test_release.py::test_register_refuses_bad_license`, T063) |
| CC-10 | X | Không dùng mã, dữ liệu, thuật ngữ của công trình tham khảo; đã khai báo AI? | ĐẠT | F37 xây theo đề án mục 5.7 và 9.3 (vòng học, cổng phát hành, hội đồng mô hình); không dùng mã, tên tác tử hay thuật ngữ của công trình tham khảo; khai báo ở `docs/KHAI-BAO-SU-DUNG-AI.md` (T133) |
| CC-11 | XI | Kịch bản chấp nhận có kiểm thử viết trước, đủ định nghĩa hoàn thành? | ĐẠT | Ma trận AC → kiểm thử trong `specs/037-governed-learning-loop/tasks.md` phủ 38/38 AC; mỗi phase có "Kiểm thử" trước "Cài đặt" |
| CC-12 | XII | Chuỗi giao diện tiếng Việt có dấu; đầu vào thực địa có trong kịch bản? | ĐẠT | Năm màn bằng tiếng Việt có dấu (`web/e2e/learning.spec.ts`, T029, T044, T064, T092, T110); nhãn đến từ thao tác thật của người trực ở chế độ bóng; dữ liệu kiểm thử gồm tin không dấu, viết tắt (T024) |

**Kiểm lại sau Phase 1**: 10/12/2026 — giữ nguyên kết luận. Thiết kế cuối giữ bốn điểm: bản phát hành định danh theo nội dung, nên không
có cách nào bật một bản khác với bản đã qua cổng (T058); kho nhãn là bản chiếu của nhật ký, nên không có đường ghi thứ hai cạnh thao tác
của người (T026); chạy bóng là tiến trình riêng chỉ gọi hàm thuần, kiểm tĩnh bằng danh sách nhập (T077); đường đưa mô hình vào Ollama đã
đổi theo tài liệu hiện hành (gộp và chuyển GGUF thay cho bộ điều hợp), được thử trước khi chốt mô hình nền (T005).

## Cấu trúc dự án (Project Structure)

### Tài liệu (tính năng này)

```text
specs/037-governed-learning-loop/
├── spec.md
├── plan.md               # tệp này
├── research.md           # Phase 0: R-01 … R-22, câu hỏi Q1 … Q11
├── data-model.md         # Phase 1: hợp đồng, bảng, vòng đời, bản khởi đầu, bản ghi, cấu hình
├── quickstart.md         # Phase 1: chạy thử từng story trên máy phát triển
├── contracts/
│   ├── learning-api.md          # điểm /api/learning/*, thao tác và vai, mã lỗi
│   ├── learning-cli.md          # cuunan-learning, cuunan-edge release, mã thoát
│   ├── release-manifest.md      # bảng kê, thư mục bản, bộ phân giải, gói cho nút
│   ├── training-dataset.md      # JSONL, bộ che, bộ quét, loại trừ, hồ sơ huấn luyện
│   ├── gate-and-shadow.md       # tám bước cổng, so ca P1, chạy bóng, báo cáo bóng, thẻ mô hình
│   └── activation-and-policy.md # bật, quay về, thu hồi, luật phát hành mô hình
├── checklists/
│   └── requirements.md
└── tasks.md
```

### Mã nguồn (gốc repo)

```text
backend/src/cuunan/learning/__init__.py
backend/src/cuunan/learning/models.py              # (mới) hợp đồng của data-model.md mục 2 (T011)
backend/src/cuunan/learning/store.py               # (mới) kho bộ nhớ và SQLite (T013)
backend/src/cuunan/learning/cli.py                 # (mới) cuunan-learning (T014 và các lệnh con)
backend/src/cuunan/learning/api.py                 # (mới) /api/learning/* (T022, T035, T046, T071, T095, T116)
backend/src/cuunan/learning/params/bootstrap.json  # (mới) bản khởi đầu (T015)
backend/src/cuunan/learning/release.py, resolver.py, bundle.py   # (mới) bảng kê, bộ phân giải, gói cho nút (T016, T017, T100)
backend/src/cuunan/learning/label_mapping.py, projector.py       # (mới) kho nhãn (T030, T031, T034)
backend/src/cuunan/learning/batches.py, legal.py                 # (mới) rà mẫu, cơ sở pháp lý (T045, T050)
backend/src/cuunan/learning/masking.py, scanner.py, exclusion.py, dataset.py   # (mới) tập huấn luyện (T047–T049, T051)
backend/src/cuunan/learning/gate.py, gate_steps.py, p1_compare.py, model_card.py   # (mới) cổng (T066–T070, T104)
backend/src/cuunan/learning/approvals.py, activation.py          # (mới) duyệt, bật, quay về (T071, T095, T096)
backend/src/cuunan/learning/shadow.py, shadow_report.py, latency.py   # (mới) chạy bóng (T080–T082)
backend/src/cuunan/learning/drift.py, fairness.py, scheduler.py  # (mới) giám sát (T112–T115)
backend/src/cuunan/policy/rules/pol_phat_hanh_mo_hinh.py         # (mới) luật phát hành mô hình (T094)
backend/src/cuunan/edge/release.py                 # (mới, F34) nhận gói, quay về tại chỗ (T101)
backend/src/cuunan/triage/scoring.py, fusion/dedup.py, extraction/llm.py, extraction/service.py   # sửa: nhận bộ thành phần (T015, T017)
backend/src/cuunan/service/center.py               # sửa: lấy bộ thành phần mỗi tin, ghi release_id (T017)
backend/src/cuunan/domain/models.py, ledger/ledger.py   # sửa: hành động mới, release_id, OverrideLabel (T018, T019, T021)
backend/src/cuunan/auth/permissions.py             # sửa (F26): vai và thao tác learning.* (T020)
backend/src/cuunan/obs/tracing.py                  # sửa (F25): release_id trên vết (T084)
backend/src/cuunan/config.py, backend/env.example  # sửa: CUUNAN_LEARNING_*, RELEASE_*, SHADOW_*, DRIFT_*, FAIRNESS_* (T012)
backend/src/cuunan/api/main.py                     # sửa: gắn bộ định tuyến, tác vụ nền (T022, T032)
backend/tests/learning/                            # (mới) kiểm thử, conftest, data/ tổng hợp
backend/tests/policy/test_pol_phat_hanh_mo_hinh.py # (mới, T086)
eval/e2e_runner.py, eval/provider.py, eval/run_summary.py   # sửa (F24): nhận CUUNAN_RELEASE_OVERRIDE (T065)
eval/learning/ung-vien-cai-loi/                    # (mới) bộ ứng viên cài lỗi (T055)
tools/transparency_pack.py                         # sửa (F28): --model-card (T103)
tools/training/                                    # (mới) dự án huấn luyện riêng; preflight.py chỉ dùng thư viện chuẩn (T122, T124, T125)
data/reference/tinh-mien.csv                       # (mới) tỉnh → miền (T111)
docs/minh-bach/dpia.md                             # sửa: dòng cai_thien_mo_hinh (T003)
docs/POLICY.md, docs/tong-the/02-kien-truc.md, docs/KHAI-BAO-SU-DUNG-AI.md   # sửa (T094, T131, T133)
infra/db/schema.sql, infra/docker-compose.yml      # sửa: 17 bảng, profile learning (T129, T132)
.github/workflows/ci.yml                           # sửa: kiểm giấy phép tools/training (T123)
web/src/app/(console)/hoc/nhan/, ra-mau/, phat-hanh/, phat-hanh/[ma]/, giam-sat/   # (mới) năm màn
web/src/components/learning/                       # (mới) bảng nhãn, rà mẫu, bước cổng, báo cáo bóng, thẻ, nút, bảng công bằng
web/src/components/app-header.tsx                  # sửa (F12): mã bản đang chạy (T098)
web/e2e/learning.spec.ts                           # (mới)
```

**Quyết định cấu trúc**: theo `docs/FEATURES.md` mục 3 (F37: `backend/src/cuunan/learning/`, `eval/`). Huấn luyện tách thành dự án riêng để
môi trường vận hành không mang `torch` và không thể huấn luyện trên máy vận hành (research.md R-10).

## Theo dõi độ phức tạp (Complexity Tracking)

> Chỉ điền khi có cổng VI PHẠM; mỗi cổng VI PHẠM một dòng.

| Cổng | Vi phạm | Vì sao cần | Phương án đơn giản hơn bị loại vì | Người duyệt |
|---|---|---|---|---|
| — | Không có vi phạm | — | — | — |

## Phase 0: Nghiên cứu (research.md)

- R-01 Phạm vi: GĐ2 kho nhãn, cổng, chạy bóng, bật, quay về, giám sát; GĐ3 huấn luyện và nút biên; không phần nào ở GĐ0, GĐ1.
- R-02 Bản phát hành là bảng kê JSON chuẩn hóa, mã băm theo nội dung; bảy loại thành phần; mã quy tắc và luật không thuộc bản.
- R-03 Bộ phân giải đọc một lần mỗi tin; `release_id` trên mọi quyết định; nạp trước để quay về nhanh; bản khởi đầu bằng hằng số hiện có.
- R-04 Kho nhãn là bản chiếu của nhật ký; bảng ánh xạ bảy loại; nguồn theo chế độ chạy; diễn tập không sinh nhãn.
- R-05 Mở rộng `OverrideLabel` của F13, không tạo mô hình nhãn thứ hai.
- R-06 Bộ che và bộ quét độc lập hai lớp (dáng, khớp chính xác với két PII).
- R-07 Rà mẫu theo lô tuần và xã, 10% tối thiểu 20, người rà khác người sửa, ngưỡng sai 5% `[Mục tiêu]`.
- R-08 Loại trừ theo băm từng tin và gần trùng với tập đóng băng; mười lý do loại.
- R-09 Cơ sở pháp lý cho mục đích huấn luyện từ dòng DPIA do Vai A duyệt.
- R-10 Huấn luyện LoRA ngoại tuyến, gộp, chuyển GGUF, nạp Ollama như mô hình đầy đủ; mô hình nền Apache-2.0.
- R-11 Cổng tám bước dùng lại F24 và F18, tiến trình con, kết quả gắn mã băm.
- R-12 So ca P1 từng lượt giữa bản đang chạy và ứng viên; cộng điều kiện tổng.
- R-13 Phân loại thay đổi lớn hay nhỏ tự động.
- R-14 Chạy bóng là tiến trình riêng gọi hàm thuần; tự tạm dừng; 7 ngày và 200 tin `[Mục tiêu]`.
- R-15 Hai hành động mới, luật phát hành mô hình chín dòng, bật hai pha.
- R-16 Gói ký Ed25519 cho nút, quay về tại chỗ.
- R-17 Trôi dạt: PSI và các tỷ lệ theo xã, chỉ cảnh báo.
- R-18 Công bằng: bốn cặp nhóm, cách tính của F24, ô nhỏ "chưa đủ mẫu".
- R-19 Thẻ mô hình từng bản theo khuôn và bước kiểm của F28.
- R-20 Mười bảy bảng Postgres; thư mục ngoài kho Git.
- R-21 Năm màn giao diện.
- R-22 Phụ thuộc, giấy phép, hiệu năng.
- Mười một câu hỏi chờ trả lời (bốn điểm chạm F01, F18, F26, F02; mở rộng nhãn của F13; máy huấn luyện; dòng DPIA; chỉ mục đóng băng của
  F24; hội đồng; gói cho nút của F34; tháng mùa lũ), mỗi câu kèm cách làm trong lúc chờ.
- Sau phase này không còn điểm cần làm rõ trong spec và plan.

## Phase 1: Thiết kế (data-model.md, contracts/, quickstart.md)

- **data-model.md**: hợp đồng đã có mà F37 dùng; mười một nhóm hợp đồng mới có validator (nhãn vận hành, lô và mục mẫu, tập huấn luyện, hồ sơ
  huấn luyện, bản phát hành và thành phần, kết quả cổng và bước, lượt và kết quả bóng, duyệt, bật, báo cáo trôi dạt, báo cáo công bằng và ô);
  mười lăm thay đổi ở hợp đồng của tính năng khác; mười bảy bảng Postgres; bốn vòng đời; bảng bản khởi đầu; bản ghi nhật ký mới (đề nghị chủ
  F02 thêm vào danh mục); cấu hình và tệp dữ liệu.
- **contracts/**: `learning-api.md`, `learning-cli.md`, `release-manifest.md`, `training-dataset.md`, `gate-and-shadow.md`,
  `activation-and-policy.md` (như cây ở trên).
- **quickstart.md**: chạy thử từng story trên máy phát triển với mô hình giả lập và Ollama cục bộ, lệnh kiểm từng tiêu chí thành công.
- **Kiểm lại hiến pháp**: xem cuối mục "Kiểm tra hiến pháp".
