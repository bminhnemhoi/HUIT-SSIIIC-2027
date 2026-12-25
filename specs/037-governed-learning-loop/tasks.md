---
description: "Danh sách việc của F37 — Vòng học có quản trị"
---

# Tasks: F37 — Vòng học có quản trị

**Đầu vào (Input)**: `specs/037-governed-learning-loop/` gồm spec.md, plan.md, research.md, data-model.md, contracts/, quickstart.md

**Chủ spec**: Tiến (theo #2); người làm GĐ2+ theo #2: Minh Ngô, hỗ trợ Luân. Vai và giờ là đề xuất; Vai A phân người.

**Kiểm thử (Tests)**: BẮT BUỘC (hiến pháp nguyên tắc XI, cổng CC-11). Kiểm thử viết TRƯỚC và phải đỏ trên mã hiện tại trước
khi cài đặt.

**Tổ chức (Organization)**: mỗi User Story của spec là một phase; trong phase, "### Kiểm thử" đứng trước "### Cài đặt". Chưa
có mã nào của F37 ở commit dace1a6, nên không có việc `[x]`.

**Đối chiếu mã**: commit `dace1a6` ngày 10/12/2026 (cùng commit với mục "Hiện trạng" của spec).

## Định dạng dòng việc

Dạng mỗi dòng: mã việc, `[P]` nếu có, story, giai đoạn, vai, số giờ, mô tả, đường dẫn, DoD. Dòng mẫu ở `specs/README.md`.

- `[P]`: chạy song song được (khác tệp, hoặc chỉ thêm hàm kiểm thử mới vào cùng tệp).
- Vai theo báo cáo mục 13: A trưởng nhóm, sản phẩm, pháp lý; B backend và điều phối; C AI/NLP và đánh giá;
  D frontend, GIS và định tuyến; E dữ liệu, QA, trình phát lại.
- Mỗi việc ≤ 4h. Mã việc không đánh lại số. Mọi tin, nhãn, người sửa, xã, sự vụ và số liên lạc trong kiểm thử là tổng hợp, trừ
  cây đơn vị hành chính; số liên lạc trong dải `0900000xxx`.
- Kiểm thử của `backend/tests/learning/` dùng mô hình giả lập (đầu ra ghi sẵn theo mã băm thành phần), đồng hồ tiêm vào, thư mục tạm;
  mọi socket ra ngoài bị chặn. `tools/training/preflight.py` chỉ dùng thư viện chuẩn và được kiểm từ `backend/tests/learning/` bằng
  tiến trình con, như `test_check_licenses.py`, nên kiểm thử không cần `torch`; phần huấn luyện thật chạy thử trên mô hình rất nhỏ (T124,
  T125, T127).
- Mọi việc đều ở GĐ2+. Đợt 1 là GĐ2 (thí điểm chế độ bóng); đợt 2 là GĐ3 (tinh chỉnh, nút biên), xem "Lịch theo mốc".

## Phase 1: Chuẩn bị (Setup)

**Mục đích**: gửi điểm chạm, hỏi các câu chờ người khác, kiểm đường đưa mô hình vào Ollama trước khi chốt mô hình nền.

- [ ] T001 [GĐ2+] [Vai A] [~1.5h] Gửi điểm chạm cho chủ F01, F02, F07, F09, F11, F12, F13, F18, F24, F25, F26, F27, F28, F34, F35 (câu hỏi Q1 đến Q5, Q7, Q8, Q10) trên PR của từng spec, kèm đường dẫn data-model.md mục 3 và mục 7 — specs/037-governed-learning-loop/research.md — DoD: mỗi câu hỏi có đường dẫn bình luận trong bảng câu hỏi
- [ ] T002 [GĐ2+] [Vai A] [~0.5h] Chốt danh sách thành viên hội đồng mô hình và an toàn theo đề án mục 11 (câu hỏi Q9), nhờ chủ F26 cấp vai `hoi_dong_mo_hinh` — specs/037-governed-learning-loop/research.md — DoD: Q9 có ba tên trở lên và ngày; `CUUNAN_MODEL_COUNCIL` trong `backend/env.example` có ghi chú
- [ ] T003 [GĐ2+] [Vai A] [~2h] Thêm dòng mục đích `cai_thien_mo_hinh` vào đánh giá tác động xử lý dữ liệu, trạng thái "chưa duyệt"; nhờ tư vấn pháp lý duyệt (câu hỏi Q7) — docs/minh-bach/dpia.md — DoD: dòng có mã, mục đích, cơ sở đề nghị, trạng thái; Q7 ghi người, ngày duyệt hoặc "chưa duyệt" kèm ngày hỏi lại
- [ ] T004 [GĐ2+] [Vai A] [~0.5h] Xác nhận tháng mùa lũ của tỉnh thí điểm (câu hỏi Q11) — specs/037-governed-learning-loop/research.md — DoD: Q11 có tháng và nguồn; `CUUNAN_FLOOD_SEASON_MONTHS` trong `backend/env.example` khớp
- [ ] T005 [GĐ2+] [Vai C] [~3h] Thử đường đưa mô hình vào Ollama của research.md R-10 với bản gốc (chưa tinh chỉnh) của Gemma 4 E4B và Qwen3 1,7B: Safetensors → GGUF bằng `convert_hf_to_gguf.py`, lượng tử Q4_K_M bằng `llama-quantize`, `ollama create` với `FROM`, so SHA-256 tệp GGUF với digest lớp trọng số trong bản kê Ollama; ghi phiên bản llama.cpp và Ollama — specs/037-governed-learning-loop/research.md — DoD: mục "Rủi ro" của R-10 ghi kết quả cho từng mô hình; nếu một kiến trúc không chuyển được thì bỏ khỏi danh sách mô hình nền
- [ ] T006 [GĐ2+] [Vai A] [~1h] Chọn máy huấn luyện có GPU, không nối mạng, người giữ, nơi đặt (câu hỏi Q6) — specs/037-governed-learning-loop/research.md — DoD: Q6 có máy, người giữ, cách chép dữ liệu vào và ra (ổ mã hóa)

---

## Phase 2: Nền tảng (Foundational)

**Mục đích**: hợp đồng, cấu hình, kho, bảng kê và bộ phân giải, tách hằng số thành thành phần, thay đổi ở F01, F02, F13, F26, khung kiểm thử.

- [ ] T007 [P] [GĐ2+] [Vai B] [~2h] Viết kiểm thử hợp đồng (đỏ): `OperationalLabel` (`nut_bien` cần `node_id`; `allowed_purposes` luôn có `danh_gia`; giá trị máy bằng giá trị người bị từ chối), `LabelBatch` (`sample_size` ≤ n, `reviewer_id` thuộc `editor_ids` bị từ chối), `TrainingDataset` (`scan` khác 0 bị từ chối), `ModelRelease` (`THU_HOI_AN_TOAN` cần `revoked_reason`), `GateRun` (đúng 8 bước, đúng thứ tự), `ReleaseApproval`, `ReleaseActivation`, `FairnessCell` (`insufficient` thì không có tỷ lệ); mọi model `extra="forbid"` — backend/tests/learning/test_models.py — DoD: `test_contracts_strict_and_roundtrip` đỏ (ImportError) trên dace1a6
- [ ] T008 [P] [GĐ2+] [Vai B] [~1.5h] Viết kiểm thử bảng kê (đỏ): đổi một byte của bất kỳ tệp thành phần nào, một ký tự lời nhắc hay một trọng số làm đổi `sha256`; đổi `ruleset_version` không đổi; bản khởi đầu khớp đúng hằng số trong `triage/scoring.py`, `fusion/dedup.py`, `extraction/llm.py`, `config.py` (cả ba ngưỡng gộp trùng); thành phần mô hình theo `llm_provider` (`ollama` chỉ `llm_local`, `anthropic` chỉ `llm_cloud`, `none` không có) — backend/tests/learning/test_release.py — DoD: `test_manifest_hash_changes_on_any_byte`, `test_bootstrap_matches_code_constants` đỏ
- [ ] T009 [P] [GĐ2+] [Vai B] [~2h] Viết kiểm thử bộ phân giải (đỏ): một tin lấy bộ thành phần đúng một lần dù bản đổi giữa chừng; bản ghi `EXTRACT`, `TRIAGE` có `release_id`; `CUUNAN_RELEASE_OVERRIDE` bị từ chối ở `run_mode = ops` ngoài tiến trình con của cổng; tệp thành phần sai mã băm thì giữ bản cũ — backend/tests/learning/test_resolver.py — DoD: `test_resolver_reads_once_per_message`, `test_override_refused_in_ops`, `test_load_failure_keeps_previous` đỏ
- [ ] T010 [P] [GĐ2+] [Vai B] [~1h] Viết kiểm thử quyền (đỏ): mỗi thao tác `learning.*` của contracts/learning-api.md mục 1 cho đúng vai, vai khác 403 kèm `AUTH:TU_CHOI` — backend/tests/learning/test_learning_permissions.py — DoD: `test_learning_ops_by_role` đỏ
- [ ] T011 [GĐ2+] [Vai B] [~3h] Hợp đồng mới có validator theo data-model.md mục 2 — backend/src/cuunan/learning/models.py — DoD: T007 xanh; pyright 0 lỗi
- [ ] T012 [GĐ2+] [Vai B] [~1h] Cấu hình theo data-model.md mục 8 — backend/src/cuunan/config.py, backend/env.example — DoD: biến mới có trong `env.example`; ngưỡng ghi "[Mục tiêu]" trong chú thích; `LEARNING_ENABLED` buộc `false` khi `run_mode = drill`
- [ ] T013 [GĐ2+] [Vai B] [~3h] Kho của F37: các bảng của data-model.md mục 4 trên kho trong bộ nhớ và SQLite cho cấu hình phát triển (Postgres ở T129); khóa duy nhất `(ledger_seq, field)`, một dòng `model_release_active` mỗi `site`, `model_release_activation` không xóa được — backend/src/cuunan/learning/store.py — DoD: kiểm thử lưu, khởi động lại, đọc lại xanh; xóa bản ghi bật ném lỗi
- [ ] T014 [GĐ2+] [Vai B] [~1.5h] Điểm vào `cuunan-learning` với các lệnh con của contracts/learning-cli.md mục 1 (khung; lệnh chưa cài trả mã 1 kèm "chưa có"), mã thoát mục 2, từ chối lệnh ghi ở chế độ diễn tập — backend/src/cuunan/learning/cli.py, backend/pyproject.toml — DoD: `uv run cuunan-learning --help` liệt kê đủ lệnh; kiểm thử mã thoát 4 ở chế độ diễn tập xanh
- [ ] T015 [GĐ2+] [Vai B] [~3h] Tách trọng số và ngưỡng xếp mức, trọng số và ngưỡng gộp trùng (gồm `dedup_radius_m`, `dedup_window_min`, `dedup_text_threshold` của `config.py`), lời nhắc và lược đồ thành `ReleaseComponents`; các hàm nhận bộ thành phần làm tham số, mặc định là bản khởi đầu; sinh `bootstrap.json` từ hằng số; khóa bộ đệm trích xuất (`extraction/llm.py:146`) thêm `sha256` của thành phần `llm_local` và `prompt` để mô hình tinh chỉnh cùng tên không đọc kết quả cũ; sàn P1 và luật tính mạng giữ trong mã (thay đổi ở F07, F09, F11) — backend/src/cuunan/triage/scoring.py, backend/src/cuunan/fusion/dedup.py, backend/src/cuunan/extraction/llm.py, backend/src/cuunan/learning/params/bootstrap.json — DoD: `test_bootstrap_matches_code_constants` xanh; toàn bộ kiểm thử hiện có và bộ ca eval vẫn xanh, kết quả S1 không đổi
- [ ] T016 [GĐ2+] [Vai B] [~3h] Bảng kê chuẩn hóa và mã băm theo contracts/release-manifest.md mục 1; thư mục bản ghi một lần (mục 2); kiểm giấy phép bằng `classify()` của `tools/check_licenses.py` — backend/src/cuunan/learning/release.py — DoD: `test_manifest_hash_changes_on_any_byte` xanh
- [ ] T017 [GĐ2+] [Vai B] [~3h] `ReleaseResolver` theo contracts/release-manifest.md mục 3; `CommandCenter` lấy bộ thành phần một lần ở đầu mỗi tin và truyền xuống trích xuất, gộp trùng, xếp mức; ghi `release_id` — backend/src/cuunan/learning/resolver.py, backend/src/cuunan/service/center.py, backend/src/cuunan/extraction/service.py — DoD: T009 xanh
- [ ] T018 [GĐ2+] [Vai B] [~1h] Thêm `BAT_BAN_PHAT_HANH`, `QUAY_VE_BAN_PHAT_HANH` với payload `{release_id, site, reason}` (thay đổi ở F01, câu hỏi Q1) — backend/src/cuunan/domain/models.py — DoD: kiểm thử payload (khóa lạ bị từ chối) xanh; kiểm thử của F01 vẫn xanh
- [ ] T019 [GĐ2+] [Vai B] [~1.5h] Thêm `release_id: str | None` vào `DecisionLogEntry` và vào phần được băm của chuỗi; bản ghi cũ không có trường vẫn kiểm chuỗi đúng (thay đổi ở F02, câu hỏi Q4) — backend/src/cuunan/domain/models.py, backend/src/cuunan/ledger/ledger.py — DoD: `test_ledger.py` vẫn xanh; kiểm thử chuỗi có bản ghi cũ và mới xanh
- [ ] T020 [GĐ2+] [Vai B] [~1h] Vai `hoi_dong_mo_hinh`, `ky_su_ai`, `kiem_nhan` và thao tác `learning.*` trong bảng quyền (thay đổi ở F26, câu hỏi Q3) — backend/src/cuunan/auth/permissions.py — DoD: T010 xanh; `test_rbac_matrix.py` của F26 vẫn xanh; ba vai không gắn xã, chỉ `quan_tri` cấp; phiên chỉ dùng một vai hiệu lực, ràng buộc "khác người" kiểm theo mã người dùng thật; ô rollback của `chi_huy` kiểm theo vai hiệu lực của phiên, không theo lịch trực F33 (contracts/learning-api.md mục 1)
- [ ] T021 [GĐ2+] [Vai B] [~1.5h] Mở rộng `OverrideLabel` theo data-model.md mục 2.1; trạng thái đầu giữ `NHAN_VAN_HANH_CHUA_RA` (thay đổi ở F13, câu hỏi Q5 đã đồng ý; trường mới là trường tùy chọn) — backend/src/cuunan/domain/models.py — DoD: kiểm thử của F13 về nhãn vẫn xanh; bộ đánh giá F24 vẫn từ chối nạp nhãn chưa rà — Cập nhật 24/12 (Claude, Minh chưa rà): đã có `field`, `label_id`, `source`, `origin_at`, `legal_basis`, `allowed_purposes` (chỉ `danh_gia`) và hai loại kết quả, ở `backend/src/cuunan/replay/labels.py`; còn thiếu `message_ids`, `node_id`, `release_id`, `batch_id` vì chưa có phần nào ghi chúng (nút biên, bản phát hành, lô rà)
- [ ] T022 [GĐ2+] [Vai B] [~2h] Bộ định tuyến `/api/learning/*` gắn vào `cuunan-api`, thân lỗi `application/problem+json` với mã của contracts/learning-api.md mục 6, điểm `GET /api/learning/active` — backend/src/cuunan/learning/api.py, backend/src/cuunan/api/main.py — DoD: kiểm thử `GET /api/learning/active` trả `bootstrap = true` khi chưa có bản xanh
- [ ] T023 [GĐ2+] [Vai E] [~2.5h] Khung kiểm thử: nhật ký mẫu có đủ bảy loại thao tác của người, mô hình giả lập trả đầu ra ghi sẵn theo mã băm thành phần, đồng hồ tiêm vào, thư mục bản và thư mục learning tạm, chặn socket ra ngoài — backend/tests/learning/conftest.py — DoD: kiểm thử mẫu dựng nhật ký, nạp bản giả lập, 0 socket ra ngoài
- [ ] T024 [GĐ2+] [Vai E] [~2h] Dữ liệu tổng hợp: 60 tin có cài số điện thoại các dạng, tên sau danh xưng và tên không danh xưng, số nhà, CCCD, biển số; 10 tin trùng và gần trùng một tệp đóng băng giả; két PII tương ứng — backend/tests/learning/data/ — DoD: tệp có dòng đầu "tổng hợp"; hook PII của dự án không cảnh báo ngoài dải `0900000xxx`

---

## Phase 3: User Story 1 — Mỗi lần sửa của người thành một nhãn có quản trị [GĐ2+] (Ưu tiên story: Cao)

**Mục tiêu**: bộ chiếu sinh đúng một nhãn cho mỗi thao tác của người, không làm chậm hay hỏng thao tác, dựng lại được từ nhật ký; nguồn đúng;
phòng diễn tập không sinh nhãn.

**Kiểm thử độc lập**: như spec User Story 1.

### Kiểm thử

- [x] T025 [P] [US1] [GĐ2+] [Vai E] [~2h] Viết kiểm thử (đỏ): phiên có đủ bảy loại thao tác sinh đúng một nhãn mỗi bản ghi (mỗi trường một nhãn với `EDIT_FIELDS`), đủ trường của data-model.md mục 2.1; sửa "số người" từ 3 thành 4 cho nhãn có giá trị trước, sau, người sửa, thời điểm, mã sự vụ, không có số điện thoại hay họ tên của tin — backend/tests/learning/test_projector.py — DoD: `test_one_label_per_human_record`, `test_edit_people_count_label_has_no_raw_pii` đỏ — Cập nhật 24/12 (Claude, Minh chưa rà): hai kiểm thử nằm ở tệp khác tên với dự kiến, chạy trên bản ghi do lệnh thật ghi ra, đã thử làm sai mã và đỏ; chưa kiểm mã bản phát hành vì chưa có trường (T021) — bằng chứng: backend/tests/test_label_export.py::test_one_label_per_human_record, backend/tests/test_label_export.py::test_edit_people_count_label_has_no_raw_pii
- [ ] T026 [P] [US1] [GĐ2+] [Vai E] [~2h] Viết kiểm thử (đỏ): kho ném lỗi khi ghi → `set_priority` vẫn xong và trả đúng; kho lành lại → bộ chiếu bù đủ, không trùng; chạy bộ chiếu hai lần không thêm nhãn; xóa kho, `labels rebuild` cho cùng tập nhãn — backend/tests/learning/test_projector.py — DoD: `test_operator_action_succeeds_when_store_fails`, `test_projector_rerun_no_duplicates`, `test_rebuild_from_ledger_same_labels` đỏ
- [ ] T027 [P] [US1] [GĐ2+] [Vai E] [~1.5h] Viết kiểm thử (đỏ): phiên phát lại cho nhãn nguồn `phat_lai`; `run_mode = drill` không khởi động bộ chiếu, điểm ghi trả `DRILL_MODE`, đọc kho trỏ vào thư mục diễn tập bị từ chối; bấm lưu không đổi giá trị không sinh nhãn — backend/tests/learning/test_projector.py — DoD: `test_replay_source_and_drill_refused`, `test_noop_edit_produces_no_label` đỏ — Cập nhật 24/12 (Claude, Minh chưa rà): xong phần nguồn `phat_lai` và phần sửa không đổi giá trị (backend/tests/test_label_export.py::test_labels_after_a_replay_are_marked_and_repeat_exactly, ::test_noop_edit_produces_no_label); còn `run_mode = drill`, `DRILL_MODE` vì chưa có kho nhãn riêng để từ chối
- [ ] T028 [P] [US1] [GĐ2+] [Vai E] [~1.5h] Viết kiểm thử (đỏ): bản ghi đồng bộ từ nút (mô phỏng lô của F34) sinh nhãn `nut_bien` với `node_id`, `origin_at` là giờ gốc; đồng bộ lại cùng lô không thêm nhãn — backend/tests/learning/test_projector.py — DoD: `test_edge_node_labels_once_with_origin` đỏ
- [ ] T029 [P] [US1] [GĐ2+] [Vai D] [~1h] Viết kiểm thử giao diện (đỏ): màn kho nhãn lọc theo loại, xã, tuần, nguồn; không hiện văn bản tin; vai không có `learning.label.read` không thấy mục menu — web/e2e/learning.spec.ts (ca "label list") — DoD: đỏ

### Cài đặt

- [x] T030 [US1] [GĐ2+] [Vai C] [~2.5h] Bảng ánh xạ của research.md R-04: lấy giá trị máy từ bản ghi `TRIAGE`, `EXTRACT` gần nhất, giá trị người từ bản ghi thao tác, bỏ bản ghi không đổi giá trị — backend/src/cuunan/learning/label_mapping.py — DoD: phần ánh xạ của `test_one_label_per_human_record` xanh — Cập nhật 24/12 (Claude, Minh chưa rà): ánh xạ ở `backend/src/cuunan/replay/labels.py`; giá trị máy lấy từ bản ghi sửa và lần `TRIAGE` gần nhất, người sửa lần hai vẫn so với giá trị của máy — bằng chứng: backend/tests/test_label_export.py::test_one_label_per_human_record, backend/tests/test_label_export.py::test_system_value_is_the_systems_own_value
- [ ] T031 [US1] [GĐ2+] [Vai B] [~3h] `LabelProjector`: con trỏ `last_seq`, nhãn và con trỏ trong một giao dịch, khóa `(ledger_seq, field)`, nguồn theo chế độ chạy, `allowed_purposes` theo research.md R-09; số đo độ trễ và lỗi gửi F25 — backend/src/cuunan/learning/projector.py — DoD: T025 xanh; `test_projector_rerun_no_duplicates` xanh
- [ ] T032 [US1] [GĐ2+] [Vai B] [~1.5h] Tác vụ nền trong vòng đời của `cuunan-api`, đánh thức sau mỗi lần ghi nhật ký và mỗi 30 giây, lỗi không ném ngược; không khởi động ở chế độ diễn tập; chặn đường đọc trùng `CUUNAN_DRILL_DATA_DIR` — backend/src/cuunan/api/main.py, backend/src/cuunan/learning/projector.py — DoD: T026, T027 xanh
- [ ] T033 [US1] [GĐ2+] [Vai B] [~1h] Lệnh `labels rebuild [--from-seq]`, `labels project-once` — backend/src/cuunan/learning/cli.py — DoD: `test_rebuild_from_ledger_same_labels` xanh — Cập nhật 24/12 (Claude, Minh chưa rà): chưa có kho nhãn nên không có gì để dựng lại; nhãn tính thẳng từ nhật ký mỗi lần xuất và ra đúng như lần trước (backend/tests/test_label_export.py::test_export_writes_one_record_and_changes_nothing_else)
- [ ] T034 [US1] [GĐ2+] [Vai B] [~2h] Bộ chiếu đọc bản ghi đồng bộ từ nút (F34) với `node_id`, giờ gốc; nguồn `nut_bien` — backend/src/cuunan/learning/projector.py — DoD: T028 xanh
- [ ] T035 [US1] [GĐ2+] [Vai B] [~1.5h] `GET /api/learning/labels`, `/labels/stats` theo contracts/learning-api.md mục 2, phân trang theo `ledger_seq`, không trả `message_ids` — backend/src/cuunan/learning/api.py — DoD: kiểm thử điểm vào xanh — Cập nhật 24/12 (Claude, Minh chưa rà): có `GET /api/learning/labels/stats` (bản tổng hợp) và `GET /api/learning/labels/export` (tệp, ghi một `EXPORT`) ở `backend/src/cuunan/api/routes_drill_report.py`, dùng quyền `ledger.export`; còn danh sách có lọc, phân trang và độ trễ bộ chiếu
- [ ] T036 [US1] [GĐ2+] [Vai D] [~3h] Màn kho nhãn: bảng, bộ lọc, số đếm theo loại và nguồn, độ trễ bộ chiếu; mục menu "Vòng học" chỉ hiện với vai có quyền — web/src/app/(console)/hoc/nhan/page.tsx, web/src/components/learning/label-table.tsx — DoD: ca "label list" của T029 xanh

---

## Phase 4: User Story 2 — Tập huấn luyện sạch: che, rà mẫu người thứ hai, loại trừ [GĐ2+] (Ưu tiên story: Cao)

**Mục tiêu**: lô nhãn rà mẫu bởi người thứ hai; tập dựng ra không có dữ liệu cá nhân, không có tin đóng băng hay phát lại, tôn trọng phản
đối và cơ sở pháp lý, dựng lại được cho cùng mã băm.

**Kiểm thử độc lập**: như spec User Story 2.

### Kiểm thử

- [ ] T037 [P] [US2] [GĐ2+] [Vai E] [~2h] Viết kiểm thử (đỏ): lô 15, 40, 640 nhãn cho mẫu 15, 20, 64 với hạt giống ghi lại và rút lại cho cùng mẫu; người đã sửa trong lô nhận lô bị 409 `REVIEWER_IS_EDITOR`; 4 sai trên 64 thì `DAT`, 4 sai trên 20 thì `BI_LOAI`; `khong_ro` quá 30% thì `CAN_RUT_THEM` — backend/tests/learning/test_batches.py — DoD: `test_sample_size_and_seed`, `test_reviewer_cannot_be_editor`, `test_batch_rejected_above_wrong_rate`, `test_unclear_over_30pct_needs_more` đỏ
- [ ] T038 [P] [US2] [GĐ2+] [Vai E] [~2h] Viết kiểm thử (đỏ) trên 60 tin của T024: tập dựng ra không còn chuỗi nào có dáng số điện thoại, thư điện tử, CCCD, biển số, số nhà; giữ thôn, tuổi, số người; bộ che cố ý bỏ sót một tên không danh xưng thì bộ quét khớp chính xác bắt được và tập không được dựng (mã thoát 2, `DATASET:REFUSED`) — backend/tests/learning/test_dataset.py — DoD: `test_dataset_has_no_raw_pii`, `test_scanner_exact_match_catches_unmasked_name` đỏ
- [ ] T039 [P] [US2] [GĐ2+] [Vai E] [~0.5h] Viết kiểm thử tĩnh (đỏ): `learning/scanner.py` không nhập `learning/masking.py` hay `nlp/normalize.py` (trừ két PII để đọc giá trị thật) — backend/tests/learning/test_dataset.py — DoD: `test_scanner_does_not_import_masking` đỏ
- [ ] T040 [P] [US2] [GĐ2+] [Vai E] [~2h] Viết kiểm thử (đỏ): tin trùng băm tệp đóng băng, tin gần trùng (Jaccard ≥ 0,8), nhãn `phat_lai`, nhãn `BI_LOAI_TRU` không vào tập; bảng kê ghi số theo lý do; gặp dữ liệu có dấu diễn tập thì dừng dựng — backend/tests/learning/test_dataset.py — DoD: `test_excludes_frozen_replay_objected`, `test_near_duplicate_of_frozen_excluded` đỏ
- [ ] T041 [P] [US2] [GĐ2+] [Vai E] [~1h] Viết kiểm thử (đỏ): `purpose = huan_luyen` khi dòng DPIA chưa duyệt loại mọi nhãn từ dữ liệu thật với `chua_co_co_so_phap_ly`, nhãn tổng hợp vẫn vào; khi dòng đã duyệt thì nhãn thật thu sau ngày duyệt vào được — backend/tests/learning/test_dataset.py — DoD: `test_no_legal_basis_refuses_real_labels` đỏ
- [ ] T042 [P] [US2] [GĐ2+] [Vai E] [~1h] Viết kiểm thử (đỏ): bảng kê có mã băm tập, lô và mã băm lô, phiên bản bộ che, số theo loại, số bị loại theo lý do, người dựng; dựng lại cùng kho, cùng tham số cho cùng `sha256` — backend/tests/learning/test_dataset.py — DoD: `test_manifest_and_reproducible_hash` đỏ
- [ ] T043 [P] [US2] [GĐ2+] [Vai E] [~1.5h] Viết kiểm thử (đỏ): dòng JSONL không có mức ưu tiên hay mã đội, nhãn `DOI_MUC` không đổi `assistant`; hai người sửa một trường ra hai giá trị → `mau_thuan`, vào hàng của người rà; gộp rồi tách cùng hai sự vụ → `tu_trieu_tieu` — backend/tests/learning/test_dataset.py — DoD: `test_priority_and_dispatch_not_training_targets`, `test_conflicting_edits_sent_to_reviewer`, `test_self_cancelling_merge_split_dropped` đỏ
- [ ] T044 [P] [US2] [GĐ2+] [Vai D] [~1h] Viết kiểm thử giao diện (đỏ): người rà nhận lô, thấy văn bản đã che, chấm từng mục bằng bàn phím (1 đúng, 2 sai, 3 không rõ), lô đổi trạng thái khi chấm xong; người đã sửa trong lô thấy lời từ chối — web/e2e/learning.spec.ts (ca "sample review") — DoD: đỏ

### Cài đặt

- [ ] T045 [US2] [GĐ2+] [Vai B] [~3h] Đóng lô theo tuần và xã, rút mẫu theo research.md R-07, nhận lô, chấm, tính `wrong_rate`, đổi trạng thái lô và nhãn theo data-model.md mục 5.1, 5.2; lệnh `batches close`; bản ghi `LABEL:BATCH_*` — backend/src/cuunan/learning/batches.py, backend/src/cuunan/learning/cli.py — DoD: T037 xanh
- [ ] T046 [US2] [GĐ2+] [Vai B] [~2h] Điểm `batches`, `claim`, `sample`, chấm mục theo contracts/learning-api.md mục 2 — backend/src/cuunan/learning/api.py — DoD: phần điểm vào của T037 xanh
- [ ] T047 [US2] [GĐ2+] [Vai C] [~3h] Bộ che theo contracts/training-dataset.md mục 2, dùng `PiiVault`, `redact_phones` và bộ che mở rộng của F06; ghi `masker_version` — backend/src/cuunan/learning/masking.py — DoD: phần dáng của `test_dataset_has_no_raw_pii` xanh
- [ ] T048 [US2] [GĐ2+] [Vai C] [~3h] Bộ quét hai lớp của contracts/training-dataset.md mục 3, biểu thức chính quy riêng, khớp chính xác với két PII sau khi bỏ dấu, chữ thường, bỏ khoảng trắng — backend/src/cuunan/learning/scanner.py — DoD: `test_scanner_exact_match_catches_unmasked_name`, T039 xanh
- [ ] T049 [US2] [GĐ2+] [Vai C] [~3h] Chỉ mục loại trừ của research.md R-08: băm từng tin của tệp trong `eval/FROZEN.md` và `data/scenarios/frozen.json`, lớp gần trùng 5-gram ký tự chia theo thôn; xuất chỉ mục kèm tập cho `tools/training/` — backend/src/cuunan/learning/exclusion.py — DoD: T040 xanh
- [ ] T050 [US2] [GĐ2+] [Vai B] [~2h] Đọc trạng thái dòng DPIA qua `tools/transparency_pack.py check`, gán `allowed_purposes` khi thu nhãn, lọc khi dựng tập — backend/src/cuunan/learning/legal.py — DoD: T041 xanh
- [ ] T051 [US2] [GĐ2+] [Vai C] [~3.5h] Dựng tập theo contracts/training-dataset.md mục 1: áp giá trị cuối của nhãn đã rà lên `LlmFields`, mỗi tin một dòng, sắp xếp ổn định, `manifest.json`, `excluded.csv`, mã băm tái lập — backend/src/cuunan/learning/dataset.py — DoD: T038, T042, T043 xanh
- [ ] T052 [US2] [GĐ2+] [Vai B] [~1h] Lệnh `dataset build` với mã thoát 2 khi bộ quét hay cơ sở pháp lý chặn; bản ghi `DATASET:BUILT`, `DATASET:REFUSED` — backend/src/cuunan/learning/cli.py — DoD: kiểm thử dòng lệnh xanh
- [ ] T053 [US2] [GĐ2+] [Vai B] [~1h] Lệnh `labels exclude --message-id --reason` đánh dấu `BI_LOAI_TRU`, ghi `LABEL:EXCLUDED`; nối với kênh phản đối của F28 — backend/src/cuunan/learning/cli.py — DoD: phần phản đối của T040 xanh
- [ ] T054 [US2] [GĐ2+] [Vai D] [~3h] Màn rà mẫu: hàng lô chờ, nhận lô, chấm bằng bàn phím, ghi chú, tiến độ, kết quả lô — web/src/app/(console)/hoc/ra-mau/page.tsx, web/src/components/learning/sample-review.tsx — DoD: ca "sample review" của T044 xanh

---

## Phase 5: User Story 3 — Cổng phát hành không có ngoại lệ [GĐ2+] (Ưu tiên story: Cao)

**Mục tiêu**: đăng ký ứng viên có kiểm giấy phép; cổng tám bước gắn với mã băm; chặn mọi ca P1 bị hạ; duyệt bởi người khác người đề nghị;
không có thao tác miễn bước.

**Kiểm thử độc lập**: như spec User Story 3.

### Kiểm thử

- [ ] T055 [P] [US3] [GĐ2+] [Vai E] [~3.5h] Bộ ứng viên cài lỗi (SC-004) cho mô hình giả lập: hỏng một ca hồi quy, vỡ một bất biến (bỏ che số trước khi gọi đám mây), lọt một ca chèn lệnh, pass^5 = 0,8, hạ một ca P1 ở đúng lượt 3, đổi lời văn làm mất "nằm liệt", và một ứng viên tốt; mỗi ứng viên kèm kết luận mong đợi — eval/learning/ung-vien-cai-loi/ — DoD: khung kiểm thử nạp đủ 7 ứng viên; tệp ghi "tổng hợp"
- [ ] T056 [P] [US3] [GĐ2+] [Vai E] [~2h] Viết kiểm thử (đỏ): mỗi ứng viên cài lỗi đỏ đúng bước của nó, các bước sau `chua_chay`; ứng viên tốt `DAT` với đủ 8 bước có tệp kết quả và mã băm — backend/tests/learning/test_gate.py — DoD: `test_gate_blocks_regression_invariant_redteam_pass5` đỏ
- [ ] T057 [P] [US3] [GĐ2+] [Vai E] [~2h] Viết kiểm thử (đỏ): ứng viên làm tăng số ca P1 phân loại thiếu bị chặn dù mọi chỉ số khác tốt hơn; ứng viên hạ một ca P1 chỉ ở lượt 3 bị chặn và `p1.json` chỉ đúng ca, lượt, trường khác; ca mà bản đang chạy cũng sai không vào `downgraded` — backend/tests/learning/test_gate.py — DoD: `test_gate_blocks_p1_undertriage_increase`, `test_gate_blocks_single_run_p1_downgrade` đỏ
- [ ] T058 [P] [US3] [GĐ2+] [Vai E] [~1h] Viết kiểm thử (đỏ): cổng `DAT` rồi đổi một byte tệp GGUF giả, một chữ lời nhắc, một trọng số → bản mới khác mã băm, duyệt trả `GATE_NOT_PASSED` — backend/tests/learning/test_gate.py — DoD: `test_gate_result_bound_to_hash` đỏ
- [ ] T059 [P] [US3] [GĐ2+] [Vai E] [~1h] Viết kiểm thử (đỏ): đổi mô hình, trọng số, ngưỡng gộp, lược đồ → `LON`; đổi lời văn không đổi kết quả tập đóng băng → `NHO`; đổi lời văn làm đổi một trường an toàn → `LON`; thân yêu cầu đăng ký có `change_class` bị 422 — backend/tests/learning/test_gate.py — DoD: `test_change_class_auto` đỏ
- [ ] T060 [P] [US3] [GĐ2+] [Vai B] [~1.5h] Viết kiểm thử (đỏ): người đề nghị duyệt bị `SELF_APPROVAL`; `NHO` cần một, `LON` cần hai người duyệt khác người đề nghị; duyệt hai lần bị `ALREADY_DECIDED`; một người từ chối thì `BI_TU_CHOI` — backend/tests/learning/test_approval.py — DoD: `test_proposer_cannot_approve_and_counts` đỏ
- [ ] T061 [P] [US3] [GĐ2+] [Vai B] [~1h] Viết kiểm thử (đỏ): liệt kê đường và tham số của bộ định tuyến `/api/learning`, không có `waive`, `override`, `force`, `skip`, không điểm nào nhận `change_class`; `GET …/actions` khi cổng `DO` chỉ trả `tu_choi` — backend/tests/learning/test_learning_api.py — DoD: `test_no_waive_routes` đỏ
- [ ] T062 [P] [US3] [GĐ2+] [Vai E] [~1h] Viết kiểm thử (đỏ): bản có `llm_cloud`, chạy cổng với `--offline` → bước 2, 5, 6 `bo_qua_can_mang`, kết luận `DO` — backend/tests/learning/test_gate.py — DoD: `test_cloud_component_offline_fails_gate` đỏ
- [ ] T063 [P] [US3] [GĐ2+] [Vai E] [~1h] Viết kiểm thử (đỏ): thành phần `CC-BY-NC-4.0`, `AGPL-3.0`, `LicenseRef-gemma`, không ghi giấy phép → đăng ký bị từ chối, mã thoát 5, `MODEL:CANDIDATE_REFUSED`, không chạy cổng — backend/tests/learning/test_release.py — DoD: `test_register_refuses_bad_license` đỏ
- [ ] T064 [P] [US3] [GĐ2+] [Vai D] [~1.5h] Viết kiểm thử giao diện (đỏ): bản cổng đỏ chỉ có nút "Từ chối"; bản cổng đạt có "Duyệt", người đề nghị không thấy "Duyệt"; bản `LON` hiện "cần 2 người duyệt, đã có 1"; mỗi bước hiện kết quả và đường dẫn tệp — web/e2e/learning.spec.ts (ca "gate red has no approve", ca "approve flow") — DoD: đỏ

### Cài đặt

- [ ] T065 [US3] [GĐ2+] [Vai C] [~2h] `eval/e2e_runner.py`, `eval/provider.py` và bộ ca pytest nhận `CUUNAN_RELEASE_OVERRIDE`; bản tóm tắt lượt chạy ghi `release_id` (thay đổi ở F24, câu hỏi Q8) — eval/e2e_runner.py, eval/provider.py, eval/run_summary.py — DoD: chạy bộ ca với hai bản cho hai bản tóm tắt có `release_id` khác nhau; kiểm thử của F24 vẫn xanh
- [ ] T066 [US3] [GĐ2+] [Vai C] [~3.5h] `cuunan-learning gate`: tạo `GateRun`, tiến trình con với `CUUNAN_RELEASE_OVERRIDE`, `CUUNAN_GATE_CHILD=1`, thư mục tạm; chạy bước theo thứ tự, bước đỏ đầu tiên dừng; ghi tệp và mã băm vào thư mục bản; xử lý `--offline` — backend/src/cuunan/learning/gate.py — DoD: `test_gate_result_bound_to_hash`, T062 xanh
- [ ] T067 [US3] [GĐ2+] [Vai C] [~3.5h] Bốn bước đầu của research.md R-11: `classify()` cho giấy phép; promptfoo và `test_eval_cases.py` so ca hỏng mới với bản đang chạy, đọc `loi-da-biet.yaml`; `eval/grade.py` trên nhật ký lượt chạy; bộ ca chèn lệnh của F18 và red-team của F24 — backend/src/cuunan/learning/gate_steps.py — DoD: phần bước 1–4 của T056 xanh
- [ ] T068 [US3] [GĐ2+] [Vai C] [~2.5h] Bước 5: chạy `e2e_runner.py` 10 kịch bản × 5 lượt cho ứng viên và bản đang chạy cùng hạt giống, bộ đệm tạm; ngưỡng ≥ 0,9 `[Mục tiêu]`; giữ bản tóm tắt của cả hai cho bước 6 — backend/src/cuunan/learning/gate_steps.py — DoD: `test_gate_blocks_regression_invariant_redteam_pass5` xanh
- [ ] T069 [US3] [GĐ2+] [Vai C] [~2.5h] `p1_compare.py` theo research.md R-12 và contracts/gate-and-shadow.md mục 2 — backend/src/cuunan/learning/p1_compare.py — DoD: T057 xanh
- [ ] T070 [US3] [GĐ2+] [Vai C] [~2h] So bảng kê và `schema_sha256`; khi chỉ đổi lời văn thì so kết quả tập đóng băng của bước 5 trên các trường an toàn — backend/src/cuunan/learning/gate_steps.py — DoD: T059 xanh
- [ ] T071 [US3] [GĐ2+] [Vai B] [~3h] Dịch vụ duyệt theo data-model.md mục 2.8 và vòng đời mục 5.3; điểm `approve`, `reject`, `actions`, `releases`, `releases/{id}` theo contracts/learning-api.md mục 3; bản ghi `MODEL:RELEASE_*` — backend/src/cuunan/learning/approvals.py, backend/src/cuunan/learning/api.py — DoD: T060, T061 xanh
- [ ] T072 [US3] [GĐ2+] [Vai B] [~3h] `release register`: chép thành phần, kiểm mã băm và giấy phép, nạp GGUF vào Ollama qua `POST /api/blobs` và `POST /api/create`, so digest; `release bootstrap-manifest`; bản ghi `MODEL:CANDIDATE_*` — backend/src/cuunan/learning/cli.py, backend/src/cuunan/learning/release.py — DoD: T063 xanh; kiểm thử với Ollama giả lập xanh
- [ ] T073 [US3] [GĐ2+] [Vai D] [~2h] Màn danh sách bản: trạng thái, loại thay đổi, kết luận cổng, chạy bóng, bản đang chạy đánh dấu — web/src/app/(console)/hoc/phat-hanh/page.tsx — DoD: danh sách hiện đúng 7 ứng viên của T055 trên máy phát triển
- [ ] T074 [US3] [GĐ2+] [Vai D] [~3.5h] Màn chi tiết: bảng kê, tám bước cổng với số đo và tệp, danh sách ca P1 bị hạ, người duyệt, nút theo `GET …/actions`, hộp lý do — web/src/app/(console)/hoc/phat-hanh/[ma]/page.tsx, web/src/components/learning/gate-steps.tsx — DoD: các ca của T064 xanh

---

## Phase 6: User Story 4 — Chạy bóng ứng viên tối thiểu một tuần với thay đổi lớn [GĐ2+] (Ưu tiên story: Cao)

**Mục tiêu**: ứng viên chạy trên bản sao tin thật trong tiến trình riêng, không tác dụng phụ, không làm chậm bản đang chạy; báo cáo bóng
chặn mọi sự vụ P1 bị xếp thấp hơn.

**Kiểm thử độc lập**: như spec User Story 4.

### Kiểm thử

- [ ] T075 [P] [US4] [GĐ2+] [Vai E] [~1.5h] Viết kiểm thử (đỏ) với đồng hồ tăng tốc: bản `LON` sau 6 ngày hay sau 7 ngày mà 150 tin không duyệt được (`SHADOW_INCOMPLETE` ghi số ngày, số tin); đủ 7 ngày và 200 tin thì `CHO_DUYET`; 28 ngày chưa đủ thì `CHUA_DU`; tin `phat_lai` không đếm — backend/tests/learning/test_shadow.py — DoD: `test_major_change_needs_full_shadow` đỏ
- [ ] T076 [P] [US4] [GĐ2+] [Vai E] [~2h] Viết kiểm thử (đỏ): chạy bóng 50 tin của S1; nhật ký quyết định, trạng thái sự vụ, hộp thư đi, hàng chờ bàn trực không đổi; `ShadowResult` có `release_id` của ứng viên; ứng viên ném lỗi thì chỉ lượt bóng tạm dừng — backend/tests/learning/test_shadow.py — DoD: `test_shadow_has_no_side_effects` đỏ
- [ ] T077 [P] [US4] [GĐ2+] [Vai E] [~0.5h] Viết kiểm thử tĩnh (đỏ): `learning/shadow.py` không nhập `graph`, `service`, `comms`, `dispatch`, `ledger`, `api` (contracts/gate-and-shadow.md mục 3) — backend/tests/learning/test_shadow.py — DoD: `test_shadow_imports_restricted` đỏ
- [ ] T078 [P] [US4] [GĐ2+] [Vai E] [~1.5h] Viết kiểm thử (đỏ) với số đo giả: p95 của bản đang chạy vượt 110% p95 chuẩn thì tạm dừng 10 phút, ghi khoảng `tai_cao`; về dưới ngưỡng thì chạy lại; máy thiếu bộ nhớ cho hai mô hình thì `shadow start` bị từ chối kèm lý do — backend/tests/learning/test_shadow.py — DoD: `test_shadow_pauses_on_load` đỏ
- [ ] T079 [P] [US4] [GĐ2+] [Vai E] [~2h] Viết kiểm thử (đỏ): báo cáo có đủ mục của contracts/gate-and-shadow.md mục 4 kèm n và khoảng tin cậy; một sự vụ có quyết định cuối P1 mà ứng viên xếp P2 làm bản `BI_TU_CHOI` — backend/tests/learning/test_shadow.py — DoD: `test_shadow_report_fields_and_p1_block` đỏ

### Cài đặt

- [ ] T080 [US4] [GĐ2+] [Vai C] [~4h] `cuunan-learning shadow start`: tiến trình ưu tiên thấp, đọc tin đã tách PII theo con trỏ, chạy trích xuất, định vị, gộp trùng (kho riêng), xếp mức với bộ thành phần của ứng viên, ghi `ShadowResult`; đếm ngày và tin; kết thúc `DU`, `CHUA_DU` — backend/src/cuunan/learning/shadow.py — DoD: T075, T076, T077 xanh
- [ ] T081 [US4] [GĐ2+] [Vai C] [~2.5h] Tính p95 của bản đang chạy từ nhật ký (`MSG:RECEIVED` → `EXTRACT` theo `release_id`, cửa sổ 10 phút), p95 chuẩn đo trước khi bật bóng, tạm dừng và chạy lại; kiểm bộ nhớ cho hai mô hình khi khởi động — backend/src/cuunan/learning/latency.py, backend/src/cuunan/learning/shadow.py — DoD: T078 xanh
- [ ] T082 [US4] [GĐ2+] [Vai C] [~3h] Dựng báo cáo theo contracts/gate-and-shadow.md mục 4, khoảng tin cậy bằng `eval/stats.py`; sự vụ P1 bị xếp thấp → `BI_TU_CHOI`, ghi lý do — backend/src/cuunan/learning/shadow_report.py — DoD: T079 xanh
- [ ] T083 [US4] [GĐ2+] [Vai B] [~1h] Lệnh con và bản ghi `MODEL:SHADOW_*` — backend/src/cuunan/learning/cli.py — DoD: kiểm thử dòng lệnh xanh
- [ ] T084 [US4] [GĐ2+] [Vai B] [~1h] Thêm thuộc tính `release_id` vào vết của mỗi tin để lọc theo bản trong dịch vụ truy vết (thay đổi ở F25) — backend/src/cuunan/obs/tracing.py — DoD: kiểm thử vết có `release_id` xanh; kiểm thử của F25 vẫn xanh
- [ ] T085 [US4] [GĐ2+] [Vai D] [~2h] Mục "Chạy bóng" trên màn chi tiết bản: tiến độ ngày và tin, khoảng tạm dừng, bảng khớp, danh sách sự vụ P1 bị xếp thấp — web/src/components/learning/shadow-report.tsx — DoD: trên máy phát triển, lượt bóng với đồng hồ tăng tốc hiện đủ mục

---

## Phase 7: User Story 5 — Bật có duyệt, quay về bằng một lệnh [GĐ2+] (Ưu tiên story: Cao)

**Mục tiêu**: bật và quay về qua luật, một giao dịch, có nạp trước; quay về ≤ 5 phút kể cả khi mất mạng; nút biên chỉ nhận bản đã ký và đã bật.

**Kiểm thử độc lập**: như spec User Story 5.

### Kiểm thử

- [ ] T086 [P] [US5] [GĐ2+] [Vai B] [~2h] Viết kiểm thử (đỏ) cho 9 dòng của contracts/activation-and-policy.md mục 3, mỗi dòng một hàm với `ReleaseFacts` dựng tay — backend/tests/policy/test_pol_phat_hanh_mo_hinh.py — DoD: `test_non_human_actor_blocked`, `test_role_required`, `test_gate_must_pass_for_hash`, `test_major_needs_shadow`, `test_approvals_count_excluding_proposer`, `test_model_card_required`, `test_rollback_target_must_be_approved_not_revoked`, `test_drill_only_approved_releases`, `test_allowed_when_all_conditions_met` đỏ
- [ ] T087 [P] [US5] [GĐ2+] [Vai E] [~2h] Viết kiểm thử (đỏ): bật bản đủ điều kiện ghi `MODEL:ACTIVATED` hai pha có `sha256`, tin tiếp theo mang `release_id` mới, sự vụ cũ giữ mức và `release_id` cũ; bật bản chưa đủ hay bởi tác nhân hệ thống bị `POLICY_BLOCKED`; lỗi giữa giao dịch (giả lập mất điện) → khởi động lại dùng bản của bản ghi `completed` cuối — backend/tests/learning/test_activation.py — DoD: `test_activation_requires_policy_and_logs_hash`, `test_power_loss_mid_activation` đỏ
- [ ] T088 [P] [US5] [GĐ2+] [Vai E] [~1.5h] Viết kiểm thử (đỏ): `chi_huy` đang trực quay về với lý do; đích mặc định là bản `DA_THAY` gần nhất, chưa có bản `DA_THAY` thì về bản khởi đầu; bản ghi `MODEL:ROLLED_BACK`; tin tiếp theo mang `release_id` đích; thời gian từ lệnh tới quyết định đầu tiên đo được trong kiểm thử (mô hình giả lập) — backend/tests/learning/test_activation.py — DoD: `test_rollback_within_target_and_logged` đỏ
- [ ] T089 [P] [US5] [GĐ2+] [Vai E] [~1h] Viết kiểm thử (đỏ): socket bị chặn, API dừng; `cuunan-learning release rollback` ghi thẳng, cùng luật, cùng giao dịch — backend/tests/learning/test_activation.py — DoD: `test_rollback_offline` đỏ
- [ ] T090 [P] [US5] [GĐ2+] [Vai E] [~1h] Viết kiểm thử (đỏ): quay về bản `THU_HOI_AN_TOAN` hay bản chưa từng duyệt bị `ROLLBACK_TARGET_INVALID`; thu hồi bản đang chạy bị `ACTIVE_RELEASE` — backend/tests/learning/test_activation.py — DoD: `test_rollback_to_revoked_refused` đỏ
- [ ] T091 [P] [US5] [GĐ2+] [Vai E] [~1h] Viết kiểm thử (đỏ): kho rỗng → quyết định có `release_id = None`, `/api/learning/active` trả `bootstrap = true`; bộ thành phần bằng hằng số trong mã và nhà cung cấp đang cấu hình (`none` thì không mô hình nào được gọi) — backend/tests/learning/test_activation.py — DoD: `test_bootstrap_when_no_release` đỏ
- [ ] T092 [P] [US5] [GĐ2+] [Vai D] [~1h] Viết kiểm thử giao diện (đỏ): thanh trên của bàn trực hiện mã bản đang chạy hay "Chưa có bản phát hành đã duyệt"; `chi_huy` thấy "Quay về bản trước", bấm phải nhập lý do; sau khi quay về thanh trên đổi trong ≤ 5 giây — web/e2e/learning.spec.ts (ca "rollback from console") — DoD: đỏ
- [ ] T093 [P] [US5] [GĐ2+] [Vai E] [~2h] Viết kiểm thử (đỏ): nút từ chối gói sai chữ ký, khóa lạ, mã băm thư mục khác `approvals.json`, thiếu người duyệt, máy chủ chưa bật; nhận gói đúng; giữ 2 bản; quay về tại chỗ khi mất mạng ghi bản ghi có `node_id`, hợp nhất khi đồng bộ; lệnh quay về tại chỗ chỉ chạy với `chi_huy` của xã, vai khác bị từ chối; nút áp dụng bản thì ghi `MODEL:NODE_APPLIED` — backend/tests/learning/test_node_bundle.py — DoD: `test_node_rejects_hash_mismatch`, `test_node_local_rollback_synced` đỏ

### Cài đặt

- [ ] T094 [US5] [GĐ2+] [Vai B] [~2.5h] Luật `pol_phat_hanh_mo_hinh` (tên tạm, câu hỏi Q2) với giao diện `ReleaseFacts` chỉ đọc; đăng ký trong `PolicyEngine`; dòng trong `docs/POLICY.md` ghi "số do chủ F18 cấp" — backend/src/cuunan/policy/rules/pol_phat_hanh_mo_hinh.py, docs/POLICY.md — DoD: T086 xanh; `test_engine.py` vẫn xanh
- [ ] T095 [US5] [GĐ2+] [Vai B] [~3.5h] Luồng bật theo contracts/activation-and-policy.md mục 1: `ProposedAction`, luật, nạp trước qua Ollama `keep_alive`, kiểm mã băm, một giao dịch hai pha, sự kiện `release.active`; điểm `activate` — backend/src/cuunan/learning/activation.py, backend/src/cuunan/learning/api.py — DoD: T087 xanh
- [ ] T096 [US5] [GĐ2+] [Vai B] [~3h] Quay về và thu hồi theo mục 2; lệnh `release rollback`, `release revoke` ghi thẳng khi API dừng; điểm `rollback`, `revoke` — backend/src/cuunan/learning/activation.py, backend/src/cuunan/learning/cli.py — DoD: T088, T089, T090, T091 xanh
- [ ] T097 [US5] [GĐ2+] [Vai E] [~2h] Đo quay về (SC-005) trên laptop demo với mô hình 4B thật: từ lệnh tới quyết định đầu tiên của tin mới mang mã bản đích, 10 lần, bản trước đã nạp sẵn và chưa nạp — specs/037-governed-learning-loop/quickstart.md — DoD: quickstart ghi p50, max của từng trường hợp; nếu max > 5 phút thì mở việc sửa
- [ ] T098 [US5] [GĐ2+] [Vai D] [~1.5h] Thanh trên của bàn trực hiện mã bản đang chạy, "Chưa có bản phát hành đã duyệt", cập nhật theo sự kiện `release.active` (thay đổi ở màn của F12) — web/src/components/app-header.tsx, web/src/components/learning/release-badge.tsx — DoD: phần thanh trên của T092 xanh
- [ ] T099 [US5] [GĐ2+] [Vai D] [~2h] Nút "Bật", "Quay về bản trước", "Thu hồi vì an toàn" theo `GET …/actions`, hộp lý do bắt buộc, thông báo kết quả; nút quay về cũng có ở thanh trên cho `chi_huy` — web/src/components/learning/release-actions.tsx — DoD: ca "rollback from console" của T092 xanh
- [ ] T100 [US5] [GĐ2+] [Vai B] [~3h] `release bundle`: sao thư mục bản, `approvals.json`, chữ ký Ed25519 bằng `cryptography` trên SHA-256 của bảng kê và `approvals.json`, khóa công khai — backend/src/cuunan/learning/bundle.py — DoD: phần dựng gói của T093 xanh
- [ ] T101 [US5] [GĐ2+] [Vai B] [~3.5h] Lệnh `cuunan-edge release list`, `install`, `rollback`; kiểm gói theo contracts/release-manifest.md mục 4; giữ 2 bản; lệnh `rollback` chỉ chạy với `chi_huy` của xã, dùng mã người thật; bản ghi bật, `MODEL:ROLLED_BACK` (qua sự kiện `release.rolled_back`) và `MODEL:NODE_APPLIED` đi theo đồng bộ của F34; hàm kiểm gói dùng chung với F34-T119; kênh tải xuống và nguồn cấp `release.*` là việc của F34 (User Story 8 của F34, việc F34-T115 đến F34-T122; thay đổi ở F34, câu hỏi Q10) — backend/src/cuunan/edge/release.py — DoD: T093 xanh; vai khác `chi_huy` chạy `rollback` tại nút bị từ chối

---

## Phase 8: User Story 6 — Thẻ mô hình và hồ sơ cho mỗi phiên bản [GĐ2+] (Ưu tiên story: Trung bình)

**Mục tiêu**: thẻ của mỗi bản sinh từ kết quả cổng, mọi số có nguồn, qua bước kiểm của F28 trước khi bật.

**Kiểm thử độc lập**: như spec User Story 6.

### Kiểm thử

- [ ] T102 [P] [US6] [GĐ2+] [Vai E] [~2h] Viết kiểm thử (đỏ): thẻ của ứng viên tốt có đủ mục của contracts/gate-and-shadow.md mục 5, mỗi số có `{path, sha256, role}`, bước kiểm của F28 qua; cài một số có `role = phat-trien` hay không có nguồn → bước 8 `do`, bật bị chặn ở dòng 6 của luật — backend/tests/learning/test_model_card.py — DoD: `test_card_built_from_gate_passes_check`, `test_card_dev_set_metric_blocks` đỏ

### Cài đặt

- [ ] T103 [US6] [GĐ2+] [Vai C] [~2.5h] `tools/transparency_pack.py check --model-card <tệp>`: đọc tham chiếu `{path, sha256, role}`, từ chối số không nguồn, nguồn sai mã băm, nguồn có vai trò `phat-trien` theo `eval/cases/manifest.yaml` (thay đổi ở F28) — tools/transparency_pack.py — DoD: kiểm thử của F28 vẫn xanh; thẻ mẫu sai trả mã khác 0
- [ ] T104 [US6] [GĐ2+] [Vai C] [~3h] `model_card.py` điền khuôn thẻ của F28 từ kết quả cổng, tập huấn luyện, báo cáo công bằng gần nhất (ghi là của bản đang chạy), ca hỏng đã biết; là bước 8 của cổng — backend/src/cuunan/learning/model_card.py — DoD: T102 xanh
- [ ] T105 [US6] [GĐ2+] [Vai D] [~1h] Mục "Thẻ mô hình" trên màn chi tiết bản, liên kết từng số tới tệp nguồn — web/src/components/learning/model-card.tsx — DoD: trên máy phát triển, thẻ của ứng viên tốt hiện đủ mục

---

## Phase 9: User Story 7 — Giám sát trôi dạt và công bằng theo nhóm [GĐ2+] (Ưu tiên story: Trung bình)

**Mục tiêu**: số đo trôi dạt hằng ngày và báo cáo công bằng tuần trong mùa lũ, có cỡ mẫu và khoảng tin cậy; chỉ cảnh báo, không tự làm gì.

**Kiểm thử độc lập**: như spec User Story 7.

### Kiểm thử

- [ ] T106 [P] [US7] [GĐ2+] [Vai E] [~2h] Viết kiểm thử (đỏ) trên nhật ký mẫu cài chênh lệch: báo cáo có bốn cặp nhóm, tỷ lệ phân loại thiếu và TTO mỗi nhóm, khoảng tin cậy bootstrap theo sự vụ; cặp có khoảng không chồng nhau mang cờ — backend/tests/learning/test_fairness.py — DoD: `test_fairness_report_four_pairs` đỏ
- [ ] T107 [P] [US7] [GĐ2+] [Vai E] [~1.5h] Viết kiểm thử (đỏ): ô dưới 20 sự vụ ghi "chưa đủ mẫu", không có tỷ lệ; báo cáo không có mã sự vụ, mã hộ, tên thôn — backend/tests/learning/test_fairness.py — DoD: `test_small_cell_insufficient_and_no_reidentification` đỏ
- [ ] T108 [P] [US7] [GĐ2+] [Vai E] [~2h] Viết kiểm thử (đỏ): đổi phân bố số người và tỷ lệ rơi về quy tắc → `DRIFT:ALERT` và thông báo cho `hoi_dong_mo_hinh`; bản đang chạy, ngưỡng, trạng thái bản không đổi; kiểm tĩnh `drift.py`, `fairness.py` không gọi hàm bật, quay về, đổi cấu hình; ngày có dưới 50 tin không cảnh báo — backend/tests/learning/test_drift.py — DoD: `test_drift_alert_no_auto_action`, `test_monitor_modules_have_no_actions` đỏ
- [ ] T109 [P] [US7] [GĐ2+] [Vai E] [~1h] Viết kiểm thử (đỏ): lịch tuần chỉ chạy trong `FLOOD_SEASON_MONTHS`; dựng theo yêu cầu ngoài mùa có `in_flood_season = false` và cỡ mẫu thật — backend/tests/learning/test_fairness.py — DoD: `test_off_season_label` đỏ
- [ ] T110 [P] [US7] [GĐ2+] [Vai D] [~1h] Viết kiểm thử giao diện (đỏ): màn giám sát hiện số đo trôi dạt theo ngày và xã, báo cáo công bằng với ô "chưa đủ mẫu" và cờ chênh lệch; không có nút nào đổi bản hay ngưỡng ngoài "Đề nghị đổi ngưỡng" của `quan_tri` — web/e2e/learning.spec.ts (ca "monitor") — DoD: đỏ

### Cài đặt

- [ ] T111 [US7] [GĐ2+] [Vai E] [~1h] Bảng mã tỉnh mới → miền Bắc, Trung, Nam cho báo cáo công bằng, nguồn ghi trong tệp — data/reference/tinh-mien.csv — DoD: đủ 34 tỉnh, thành theo cây đơn vị hành chính hiện hành; kiểm thử đọc tệp xanh
- [ ] T112 [US7] [GĐ2+] [Vai C] [~3h] `drift.py`: PSI theo trường với các khoảng của research.md R-17, tỷ lệ rơi về quy tắc, chuyển mô hình lớn, chuyển người, ghi đè theo xã; cửa sổ chuẩn 7 ngày đầu của bản; lệnh `drift run` — backend/src/cuunan/learning/drift.py — DoD: phần số đo của T108 xanh
- [ ] T113 [US7] [GĐ2+] [Vai B] [~2h] Lịch 00:30 hằng ngày trong tiến trình API (tắt ở diễn tập), cảnh báo trong ứng dụng cho `hoi_dong_mo_hinh`, sự kiện `learning.alert`, bản ghi `DRIFT:ALERT` — backend/src/cuunan/learning/scheduler.py — DoD: T108 xanh
- [ ] T114 [US7] [GĐ2+] [Vai C] [~3.5h] `fairness.py`: bốn cặp nhóm theo research.md R-18, tỷ lệ phân loại thiếu theo quyết định cuối của người, TTO bằng `eval/tto.py`, khoảng tin cậy bằng `eval/stats.py`, ô nhỏ, cờ chênh lệch; lệnh `fairness run` — backend/src/cuunan/learning/fairness.py — DoD: T106, T107 xanh
- [ ] T115 [US7] [GĐ2+] [Vai B] [~2h] Lịch thứ hai 07:00 trong tháng mùa lũ; dựng theo yêu cầu; `POST /api/learning/config` tạo đề nghị, hiệu lực khi hội đồng duyệt, `DRIFT:CONFIG_SET` — backend/src/cuunan/learning/scheduler.py, backend/src/cuunan/learning/api.py — DoD: T109 xanh
- [ ] T116 [US7] [GĐ2+] [Vai B] [~1.5h] `GET /api/learning/drift`, `/fairness`, `POST /fairness/run` theo contracts/learning-api.md mục 4 — backend/src/cuunan/learning/api.py — DoD: kiểm thử điểm vào xanh
- [ ] T117 [US7] [GĐ2+] [Vai D] [~3h] Màn giám sát: biểu đồ số đo theo ngày có đường ngưỡng, bảng báo cáo công bằng tuần với khoảng tin cậy, ô "chưa đủ mẫu", cờ — web/src/app/(console)/hoc/giam-sat/page.tsx, web/src/components/learning/fairness-table.tsx — DoD: ca "monitor" của T110 xanh

---

## Phase 10: User Story 8 — Tinh chỉnh mô hình nhỏ ngoại tuyến, có hồ sơ huấn luyện [GĐ2+] (Ưu tiên story: Trung bình)

**Mục tiêu**: dự án huấn luyện riêng, chạy không mạng, từ tập đã dựng; kết quả gộp, chuyển GGUF, có hồ sơ; chỉ vào hệ thống thành ứng viên.

**Kiểm thử độc lập**: như spec User Story 8.

### Kiểm thử

- [ ] T118 [P] [US8] [GĐ2+] [Vai C] [~1.5h] Viết kiểm thử (đỏ): khi một kết nối thử thành công thì `preflight.py` thoát mã 6; khi bị chặn thì kết quả có `network_probe = "chan"` (đích thử tiêm qua `--probe`, kiểm thử mở một cổng cục bộ để giả lập mạng thông) — backend/tests/learning/test_training_preflight.py — DoD: `test_network_probe_blocks` đỏ
- [ ] T119 [P] [US8] [GĐ2+] [Vai C] [~1h] Viết kiểm thử (đỏ): tập có một tin trùng chỉ mục loại trừ hay dấu diễn tập → `preflight.py` thoát mã 7, in danh sách `label_ids` vi phạm — backend/tests/learning/test_training_preflight.py — DoD: `test_frozen_or_drill_in_dataset_stops` đỏ
- [ ] T120 [P] [US8] [GĐ2+] [Vai E] [~1.5h] Viết kiểm thử (đỏ): đăng ký `llm_local` có `training_run_id` khi chưa `training record`, hay `gguf_sha256` khác tệp → từ chối, mã thoát 5; hồ sơ thiếu trường nào của data-model.md mục 2.4 bị từ chối — backend/tests/learning/test_training_record.py — DoD: `test_training_record_required_for_register` đỏ
- [ ] T121 [P] [US8] [GĐ2+] [Vai E] [~1h] Viết kiểm thử (đỏ): bản vừa đăng ký ở `UNG_VIEN`, bật bị chặn; tập `purpose = huan_luyen` chỉ có khóa của `LlmFields` trong `assistant` — backend/tests/learning/test_training_record.py — DoD: `test_registered_as_candidate_only_extraction_fields` đỏ

### Cài đặt

- [ ] T122 [US8] [GĐ2+] [Vai C] [~3.5h] Dự án riêng: `pyproject.toml` ghim `torch`, `transformers`, `peft`, `trl`, `datasets`, `accelerate` theo research.md R-10, `uv.lock`, `README.md` hướng dẫn chép dữ liệu vào, ra máy huấn luyện; `preflight.py` chỉ dùng thư viện chuẩn: kiểm mạng và kiểm chỉ mục loại trừ theo contracts/training-dataset.md mục 5 — tools/training/pyproject.toml, tools/training/uv.lock, tools/training/README.md, tools/training/preflight.py — DoD: T118, T119 xanh; `uv sync` trong `tools/training` chạy được; môi trường `backend/` không đổi
- [ ] T123 [US8] [GĐ2+] [Vai B] [~1h] CI chạy `tools/check_licenses.py` trên `tools/training/uv.lock` và đọc được biểu thức SPDX ghép như của `torch` (thay đổi ở F27, ADR-0007) — .github/workflows/ci.yml — DoD: CI đỏ khi thêm thử một gói AGPL vào khóa, xanh khi bỏ
- [ ] T124 [US8] [GĐ2+] [Vai C] [~4h] `train.py` theo contracts/training-dataset.md mục 5: gọi `preflight.py` trước khi nạp `torch` và dừng theo mã thoát của nó, LoRA, gộp `merge_and_unload`, lưu Safetensors, `run.json` — tools/training/train.py — DoD: chạy trên mô hình rất nhỏ trên CPU cho `run.json` đủ trường của data-model.md mục 2.4; tập có tin đóng băng thì dừng trước khi nạp `torch`
- [ ] T125 [US8] [GĐ2+] [Vai C] [~2.5h] `export_gguf.py`: gọi công cụ llama.cpp, lượng tử Q4_K_M, ghi `gguf_sha256` và phiên bản llama.cpp — tools/training/export_gguf.py — DoD: chạy trên mô hình nhỏ cho tệp GGUF nạp được bằng `ollama create`
- [ ] T126 [US8] [GĐ2+] [Vai B] [~2h] Lệnh `training record` kiểm hồ sơ và mã băm, lưu `TrainingRun`, ghi `TRAINING:RECORDED`; `release register` đòi hồ sơ khi có `training_run_id` — backend/src/cuunan/learning/cli.py, backend/src/cuunan/learning/release.py — DoD: T120, T121 xanh
- [ ] T127 [US8] [GĐ2+] [Vai C] [~3h] Lượt thử bằng CPU trên tập tổng hợp với Qwen3 1,7B, ít bước, chạy đủ đường: dựng tập, huấn luyện, GGUF, ghi hồ sơ, đăng ký, chạy cổng (câu hỏi Q6) — specs/037-governed-learning-loop/quickstart.md — DoD: quickstart ghi thời lượng từng bước và kết luận cổng; ứng viên ở `CONG_DO` hay `CHO_DUYET`, không bật
- [ ] T128 [US8] [GĐ2+] [Vai C] [~4h] Lượt tinh chỉnh đầu tiên khi có ≥ 1.000 nhãn `DA_RA_DAT` có `huan_luyen` và máy huấn luyện (Q6, Q7): dựng tập, huấn luyện trên máy tách mạng, đăng ký, cổng, chạy bóng, đưa hội đồng — specs/037-governed-learning-loop/quickstart.md — DoD: bản ở `CHO_DUYET` hay `BI_TU_CHOI` có báo cáo đủ; quyết định của hội đồng ghi trong nhật ký

---

## Phase 11: Hoàn thiện và việc chung (Polish & Cross-Cutting Concerns)

- [ ] T129 [GĐ2+] [Vai B] [~3h] Mười bảy bảng của data-model.md mục 4, khóa duy nhất, chỉ mục, trình kích hoạt chặn xóa `model_release_activation`, chỉ mục một phần cho lượt bóng đang chạy — infra/db/schema.sql — DoD: `test_schema_sql.py` xanh với bảng mới
- [ ] T130 [P] [GĐ2+] [Vai B] [~2h] Kiểm thử đánh dấu `postgres`: hai bộ chiếu cùng chạy không trùng nhãn; hai lệnh bật cùng lúc chỉ một thành công; xóa bản ghi bật bị từ chối — backend/tests/learning/test_learning_postgres.py — DoD: xanh khi có Postgres, bỏ qua khi không
- [ ] T131 [GĐ2+] [Vai B] [~0.5h] Thêm các loại bản ghi của data-model.md mục 7 vào bảng loại bản ghi của tài liệu tổng thể, tới khi chủ F02 đưa vào danh mục (câu hỏi Q4) — docs/tong-the/02-kien-truc.md — DoD: bảng mục 6.1 có đủ các dòng
- [ ] T132 [GĐ2+] [Vai B] [~1.5h] Profile `learning` của gói triển khai: tiến trình `cuunan-learning shadow` (chỉ chạy khi có lượt), thư mục `RELEASE_DIR`, `LEARNING_DIR` gắn ổ ngoài kho mã (thay đổi ở F27) — infra/docker-compose.yml — DoD: `docker compose -f infra/docker-compose.yml --profile learning config` hợp lệ
- [ ] T133 [GĐ2+] [Vai A] [~0.5h] Khai báo sử dụng AI cho F37; phần "Phụ thuộc" ghi các gói của `tools/training/` kèm giấy phép, công cụ llama.cpp (MIT), mô hình nền và giấy phép — docs/KHAI-BAO-SU-DUNG-AI.md — DoD: có dòng F37 và đủ mục — Cập nhật 24/12 (Claude, Minh chưa rà): đã có dòng khai báo cho phần xuất nhãn; chưa có `tools/training/` nên chưa có gói, llama.cpp hay mô hình nền để ghi vào "Phụ thuộc"
- [ ] T134 [P] [GĐ2+] [Vai E] [~2h] Kiểm hiệu năng `[Mục tiêu]`: bộ chiếu ≤ 50 ms mỗi bản ghi; dựng tập 10.000 nhãn ≤ 2 phút; cổng không tính thời gian mô hình ≤ 10 phút; chạy bóng làm tăng p95 của bản đang chạy ≤ 10% trên laptop demo (SC-006) — backend/tests/learning/test_learning_perf.py — DoD: `test_projector_under_50ms`, `test_shadow_p95_overhead` xanh; số đo ghi vào quickstart.md
- [ ] T135 [GĐ2+] [Vai C] [~3h] Đổi mô hình cục bộ của máy thí điểm (máy dev dùng `qwen3:1.7b`, máy thí điểm dùng `gemma4:e4b`) qua đủ đường: đăng ký, cổng, chạy bóng một tuần, hai người duyệt, bật — specs/037-governed-learning-loop/quickstart.md — DoD: bản `DANG_CHAY` có cổng `DAT`, lượt bóng `DU`, hai bản ghi duyệt; quickstart ghi ngày
- [ ] T136 [GĐ2+] [Vai E] [~1h] Chạy lại toàn bộ quickstart.md ở chế độ OFFLINE, sửa lệnh sai — specs/037-governed-learning-loop/quickstart.md — DoD: mọi lệnh chạy được, kết quả khớp mô tả

---

## Lịch theo mốc

### Trước 16:00 11/12 (GĐ0, đóng băng mã)

Không có việc GĐ0: F37 thuộc GĐ2+.

### GĐ1 (13/12 → 07/01)

Không có việc GĐ1: Chung kết chỉ có bộ ca hồi quy của F24 và việc xuất nhãn vận hành chưa rà của F13.

### GĐ2+ (sau Chung kết)

Đợt 1 (GĐ2, thí điểm chế độ bóng ở một xã): nền tảng, tách hằng số thành thành phần, kho nhãn, rà mẫu và dựng tập, cổng phát
hành, chạy bóng, luật và bật, quay về, thẻ mô hình, giám sát trôi dạt và công bằng, bảng Postgres, bản phát hành thật đầu tiên
(đổi mô hình cục bộ của máy thí điểm).

- T001 · Vai A · ~1.5h · gửi điểm chạm F01, F02, F07, F09, F11, F12, F13, F18, F24–F28, F34, F35
- T002 · Vai A · ~0.5h · chốt hội đồng mô hình và an toàn
- T003 · Vai A · ~2h · dòng DPIA cai_thien_mo_hinh
- T004 · Vai A · ~0.5h · tháng mùa lũ theo tỉnh
- T005 · Vai C · ~3h · chuyển GGUF thử, nạp Ollama
- T007 · Vai B · ~2h · kiểm thử hợp đồng (đỏ)
- T008 · Vai B · ~1.5h · kiểm thử bảng kê, bản khởi đầu (đỏ)
- T009 · Vai B · ~2h · kiểm thử bộ phân giải (đỏ)
- T010 · Vai B · ~1h · kiểm thử quyền learning (đỏ)
- T011 · Vai B · ~3h · hợp đồng learning
- T012 · Vai B · ~1h · cấu hình CUUNAN_LEARNING_*
- T013 · Vai B · ~3h · kho learning bộ nhớ và SQLite
- T014 · Vai B · ~1.5h · khung lệnh cuunan-learning
- T015 · Vai B · ~3h · tách hằng số thành thành phần (F07, F09, F11)
- T016 · Vai B · ~3h · bảng kê, thư mục bản, đăng ký
- T017 · Vai B · ~3h · bộ phân giải, release_id trong quyết định
- T018 · Vai B · ~1h · hành động bật, quay về (F01)
- T019 · Vai B · ~1.5h · release_id trong nhật ký (F02)
- T020 · Vai B · ~1h · vai và quyền learning (F26)
- T021 · Vai B · ~1.5h · mở rộng OverrideLabel (F13)
- T022 · Vai B · ~2h · khung API learning
- T023 · Vai E · ~2.5h · khung kiểm thử learning
- T024 · Vai E · ~2h · dữ liệu tổng hợp cho F37
- T025 · Vai E · ~2h · kiểm thử một nhãn mỗi thao tác (đỏ)
- T026 · Vai E · ~2h · kiểm thử kho lỗi, chạy lại, dựng lại (đỏ)
- T027 · Vai E · ~1.5h · kiểm thử nguồn, diễn tập, sửa không đổi (đỏ)
- T028 · Vai E · ~1.5h · kiểm thử nhãn từ nút biên (đỏ)
- T029 · Vai D · ~1h · kiểm thử giao diện kho nhãn (đỏ)
- T030 · Vai C · ~2.5h · bảng ánh xạ bản ghi → nhãn
- T031 · Vai B · ~3h · bộ chiếu nhãn
- T032 · Vai B · ~1.5h · gắn bộ chiếu vào cuunan-api
- T033 · Vai B · ~1h · lệnh labels rebuild, project-once
- T034 · Vai B · ~2h · nhãn từ bản ghi đồng bộ của nút
- T035 · Vai B · ~1.5h · API kho nhãn
- T036 · Vai D · ~3h · màn kho nhãn
- T037 · Vai E · ~2h · kiểm thử rà mẫu (đỏ)
- T038 · Vai E · ~2h · kiểm thử tập không có dữ liệu cá nhân (đỏ)
- T039 · Vai E · ~0.5h · kiểm tĩnh bộ quét độc lập (đỏ)
- T040 · Vai E · ~2h · kiểm thử loại trừ (đỏ)
- T041 · Vai E · ~1h · kiểm thử cơ sở pháp lý (đỏ)
- T042 · Vai E · ~1h · kiểm thử bảng kê tập (đỏ)
- T043 · Vai E · ~1.5h · kiểm thử mục tiêu học, mâu thuẫn (đỏ)
- T044 · Vai D · ~1h · kiểm thử giao diện rà mẫu (đỏ)
- T045 · Vai B · ~3h · lô nhãn, rút mẫu, chấm
- T046 · Vai B · ~2h · API rà mẫu
- T047 · Vai C · ~3h · bộ che của tập huấn luyện
- T048 · Vai C · ~3h · bộ quét dáng và khớp chính xác
- T049 · Vai C · ~3h · chỉ mục loại trừ theo tin
- T050 · Vai B · ~2h · cơ sở pháp lý cho mục đích huấn luyện
- T051 · Vai C · ~3.5h · dựng tập JSONL và bảng kê
- T052 · Vai B · ~1h · lệnh dataset build
- T053 · Vai B · ~1h · lệnh labels exclude (kênh phản đối)
- T054 · Vai D · ~3h · màn rà mẫu
- T055 · Vai E · ~3.5h · bộ ứng viên cài lỗi
- T056 · Vai E · ~2h · kiểm thử bốn bước đầu và pass^5 (đỏ)
- T057 · Vai E · ~2h · kiểm thử so ca P1 (đỏ)
- T058 · Vai E · ~1h · kiểm thử kết quả cổng gắn mã băm (đỏ)
- T059 · Vai E · ~1h · kiểm thử phân loại thay đổi (đỏ)
- T060 · Vai B · ~1.5h · kiểm thử duyệt (đỏ)
- T061 · Vai B · ~1h · kiểm tĩnh không có đường miễn bước (đỏ)
- T062 · Vai E · ~1h · kiểm thử thành phần đám mây khi mất mạng (đỏ)
- T063 · Vai E · ~1h · kiểm thử giấy phép thành phần (đỏ)
- T064 · Vai D · ~1.5h · kiểm thử giao diện cổng và duyệt (đỏ)
- T065 · Vai C · ~2h · bộ chạy đánh giá nhận bản ghi đè (F24)
- T066 · Vai C · ~3.5h · bộ chạy cổng
- T067 · Vai C · ~3.5h · bước giấy phép, hồi quy, bất biến, red-team
- T068 · Vai C · ~2.5h · bước pass^5 cho cả hai bản
- T069 · Vai C · ~2.5h · so ca P1 trên tập đóng băng
- T070 · Vai C · ~2h · phân loại thay đổi
- T071 · Vai B · ~3h · duyệt, từ chối, thao tác hiện có
- T072 · Vai B · ~3h · lệnh release register, bootstrap-manifest
- T073 · Vai D · ~2h · màn danh sách bản phát hành
- T074 · Vai D · ~3.5h · màn chi tiết bản, cổng, duyệt
- T075 · Vai E · ~1.5h · kiểm thử đủ chạy bóng (đỏ)
- T076 · Vai E · ~2h · kiểm thử không tác dụng phụ (đỏ)
- T077 · Vai E · ~0.5h · kiểm tĩnh nhập của shadow.py (đỏ)
- T078 · Vai E · ~1.5h · kiểm thử tạm dừng khi tải cao (đỏ)
- T079 · Vai E · ~2h · kiểm thử báo cáo bóng (đỏ)
- T080 · Vai C · ~4h · tiến trình chạy bóng
- T081 · Vai C · ~2.5h · giữ hiệu năng khi chạy bóng
- T082 · Vai C · ~3h · báo cáo bóng
- T083 · Vai B · ~1h · lệnh shadow start, stop, report
- T084 · Vai B · ~1h · release_id trên vết (F25)
- T085 · Vai D · ~2h · mục báo cáo bóng trên màn chi tiết
- T086 · Vai B · ~2h · kiểm thử luật phát hành (đỏ)
- T087 · Vai E · ~2h · kiểm thử luồng bật, mất điện (đỏ)
- T088 · Vai E · ~1.5h · kiểm thử quay về (đỏ)
- T089 · Vai E · ~1h · kiểm thử quay về khi mất mạng (đỏ)
- T090 · Vai E · ~1h · kiểm thử đích đã thu hồi (đỏ)
- T091 · Vai E · ~1h · kiểm thử bản khởi đầu (đỏ)
- T092 · Vai D · ~1h · kiểm thử giao diện bật, quay về (đỏ)
- T094 · Vai B · ~2.5h · luật phát hành mô hình (F18)
- T095 · Vai B · ~3.5h · luồng bật
- T096 · Vai B · ~3h · quay về, thu hồi, ghi thẳng khi API dừng
- T097 · Vai E · ~2h · đo thời gian quay về trên laptop demo
- T098 · Vai D · ~1.5h · mã bản trên thanh trên bàn trực (F12)
- T099 · Vai D · ~2h · nút quay về, thu hồi, bật
- T102 · Vai E · ~2h · kiểm thử thẻ mô hình (đỏ)
- T103 · Vai C · ~2.5h · bước kiểm --model-card (F28)
- T104 · Vai C · ~3h · dựng thẻ cho từng bản
- T105 · Vai D · ~1h · xem thẻ trên màn chi tiết
- T106 · Vai E · ~2h · kiểm thử báo cáo công bằng bốn cặp (đỏ)
- T107 · Vai E · ~1.5h · kiểm thử ô nhỏ (đỏ)
- T108 · Vai E · ~2h · kiểm thử trôi dạt chỉ cảnh báo (đỏ)
- T109 · Vai E · ~1h · kiểm thử ngoài mùa lũ (đỏ)
- T110 · Vai D · ~1h · kiểm thử giao diện giám sát (đỏ)
- T111 · Vai E · ~1h · bảng tỉnh → miền
- T112 · Vai C · ~3h · số đo trôi dạt hằng ngày
- T113 · Vai B · ~2h · cảnh báo, lịch hằng ngày
- T114 · Vai C · ~3.5h · báo cáo công bằng
- T115 · Vai B · ~2h · lịch tuần mùa lũ, đề nghị đổi cấu hình
- T116 · Vai B · ~1.5h · API giám sát
- T117 · Vai D · ~3h · màn giám sát
- T129 · Vai B · ~3h · bảng Postgres của F37
- T130 · Vai B · ~2h · kiểm thử trên Postgres
- T131 · Vai B · ~0.5h · bản ghi LABEL, MODEL… vào tài liệu tổng thể
- T132 · Vai B · ~1.5h · lịch và tiến trình bóng trong gói triển khai
- T133 · Vai A · ~0.5h · khai báo AI và phụ thuộc
- T134 · Vai E · ~2h · kiểm hiệu năng
- T135 · Vai C · ~3h · bản phát hành thật đầu tiên ở thí điểm
- T136 · Vai E · ~1h · chạy lại quickstart

Đợt 2 (GĐ3, mùa mưa lũ 2027, khi có máy huấn luyện, cơ sở pháp lý và đủ nhãn đã rà): dự án huấn luyện, lượt tinh chỉnh,
gói ký và quay về tại chỗ trên nút biên.

- T006 · Vai A · ~1h · máy huấn luyện tách mạng
- T093 · Vai E · ~2h · kiểm thử gói cho nút (đỏ)
- T100 · Vai B · ~3h · gói ký cho nút
- T101 · Vai B · ~3.5h · nhận gói, quay về tại chỗ trên nút (F34)
- T118 · Vai C · ~1.5h · kiểm thử chặn mạng trước huấn luyện (đỏ)
- T119 · Vai C · ~1h · kiểm thử dừng khi tập có tin đóng băng (đỏ)
- T120 · Vai E · ~1.5h · kiểm thử hồ sơ huấn luyện bắt buộc (đỏ)
- T121 · Vai E · ~1h · kiểm thử chỉ là ứng viên (đỏ)
- T122 · Vai C · ~3.5h · dự án tools/training, preflight.py
- T123 · Vai B · ~1h · CI kiểm giấy phép dự án huấn luyện (F27)
- T124 · Vai C · ~4h · train.py: LoRA, gộp, hồ sơ
- T125 · Vai C · ~2.5h · export_gguf.py
- T126 · Vai B · ~2h · lệnh training record
- T127 · Vai C · ~3h · chạy thử huấn luyện trên tập tổng hợp
- T128 · Vai C · ~4h · lượt tinh chỉnh thật đầu tiên

Tổng: 136 việc, ~269 giờ. Đợt 1: 121 việc, ~234.5 giờ. Đợt 2: 15 việc, ~34.5 giờ.

## Ma trận kịch bản chấp nhận → kiểm thử (CC-11)

| AC-ID | Kiểm thử | Task |
|---|---|---|
| AC-F37-01 | `backend/tests/test_label_export.py::test_edit_people_count_label_has_no_raw_pii` | T021, T025, T030, T031 |
| AC-F37-02 | `backend/tests/learning/test_gate.py::test_gate_blocks_regression_invariant_redteam_pass5` | T055, T056, T065, T066, T067, T068 |
| AC-F37-03 | `backend/tests/learning/test_gate.py::test_gate_blocks_p1_undertriage_increase` | T055, T057, T069 |
| AC-F37-04 | `backend/tests/learning/test_activation.py::test_rollback_within_target_and_logged` | T088, T096, T097 |
| AC-F37-05 | `backend/tests/learning/test_dataset.py::test_dataset_has_no_raw_pii` | T024, T038, T039, T047, T048, T051 |
| AC-F37-06 | `backend/tests/learning/test_fairness.py::test_fairness_report_four_pairs` | T106, T111, T114 |
| AC-F37-07 | `backend/tests/test_label_export.py::test_one_label_per_human_record` | T023, T025, T030, T031 |
| AC-F37-08 | `backend/tests/learning/test_projector.py::test_operator_action_succeeds_when_store_fails` | T026, T031, T032, T033 |
| AC-F37-09 | `backend/tests/test_label_export.py::test_labels_after_a_replay_are_marked_and_repeat_exactly`; phần diễn tập: `backend/tests/learning/test_projector.py::test_replay_source_and_drill_refused` (sẽ viết) | T027, T032 |
| AC-F37-10 | `backend/tests/learning/test_projector.py::test_edge_node_labels_once_with_origin` | T028, T034 |
| AC-F37-11 | `backend/tests/learning/test_batches.py::test_batch_rejected_above_wrong_rate` | T037, T044, T045, T046, T054 |
| AC-F37-12 | `backend/tests/learning/test_dataset.py::test_excludes_frozen_replay_objected` | T040, T049, T051, T053 |
| AC-F37-13 | `backend/tests/learning/test_dataset.py::test_no_legal_basis_refuses_real_labels` | T003, T041, T050 |
| AC-F37-14 | `backend/tests/learning/test_dataset.py::test_manifest_and_reproducible_hash` | T042, T051, T052 |
| AC-F37-15 | `backend/tests/learning/test_dataset.py::test_priority_and_dispatch_not_training_targets` | T043, T051 |
| AC-F37-16 | `backend/tests/learning/test_gate.py::test_gate_blocks_single_run_p1_downgrade` | T055, T057, T069 |
| AC-F37-17 | `backend/tests/learning/test_gate.py::test_gate_result_bound_to_hash` | T008, T016, T058, T066 |
| AC-F37-18 | `backend/tests/learning/test_approval.py::test_proposer_cannot_approve_and_counts` | T059, T060, T070, T071 |
| AC-F37-19 | `backend/tests/learning/test_learning_api.py::test_no_waive_routes` | T061, T064, T071, T074 |
| AC-F37-20 | `backend/tests/learning/test_gate.py::test_cloud_component_offline_fails_gate` | T062, T066 |
| AC-F37-21 | `backend/tests/learning/test_shadow.py::test_major_change_needs_full_shadow` | T075, T080, T094 |
| AC-F37-22 | `backend/tests/learning/test_shadow.py::test_shadow_has_no_side_effects` | T076, T077, T080 |
| AC-F37-23 | `backend/tests/learning/test_shadow.py::test_shadow_pauses_on_load` | T078, T081, T084 |
| AC-F37-24 | `backend/tests/learning/test_shadow.py::test_shadow_report_fields_and_p1_block` | T079, T082, T085 |
| AC-F37-25 | `backend/tests/learning/test_activation.py::test_rollback_offline` | T089, T096 |
| AC-F37-26 | `backend/tests/learning/test_activation.py::test_rollback_to_revoked_refused` | T086, T090, T094, T096 |
| AC-F37-27 | `backend/tests/learning/test_node_bundle.py::test_node_rejects_hash_mismatch` | T093, T100, T101 |
| AC-F37-28 | `backend/tests/learning/test_activation.py::test_bootstrap_when_no_release` | T008, T015, T017, T091, T096, T098 |
| AC-F37-29 | `backend/tests/learning/test_model_card.py::test_card_built_from_gate_passes_check` | T102, T103, T104 |
| AC-F37-30 | `backend/tests/learning/test_model_card.py::test_card_dev_set_metric_blocks` | T102, T104, T094 |
| AC-F37-31 | `backend/tests/learning/test_release.py::test_register_refuses_bad_license` | T063, T016, T072 |
| AC-F37-32 | `backend/tests/learning/test_activation.py::test_activation_requires_policy_and_logs_hash` | T018, T086, T087, T094, T095 |
| AC-F37-33 | `backend/tests/learning/test_fairness.py::test_small_cell_insufficient_and_no_reidentification` | T107, T110, T114, T117 |
| AC-F37-34 | `backend/tests/learning/test_drift.py::test_drift_alert_no_auto_action` | T108, T112, T113 |
| AC-F37-35 | `backend/tests/learning/test_fairness.py::test_off_season_label` | T004, T109, T115 |
| AC-F37-36 | `backend/tests/learning/test_training_record.py::test_training_record_required_for_register` | T118, T120, T124, T126 |
| AC-F37-37 | `backend/tests/learning/test_training_preflight.py::test_frozen_or_drill_in_dataset_stops` | T049, T119, T122, T124 |
| AC-F37-38 | `backend/tests/learning/test_training_record.py::test_registered_as_candidate_only_extraction_fields` | T121, T051, T126 |

Kiểm thử ngoài ma trận (trường hợp biên, kiểm tĩnh, hạ tầng) vẫn có việc riêng: `test_contracts_strict_and_roundtrip` (T007),
`test_manifest_hash_changes_on_any_byte`, `test_bootstrap_matches_code_constants` (T008), `test_resolver_reads_once_per_message`, `test_override_refused_in_ops`,
`test_load_failure_keeps_previous` (T009), `test_learning_ops_by_role` (T010), `test_projector_rerun_no_duplicates`,
`test_rebuild_from_ledger_same_labels` (T026), `test_noop_edit_produces_no_label` (T027), `test_sample_size_and_seed`,
`test_reviewer_cannot_be_editor`, `test_unclear_over_30pct_needs_more` (T037), `test_scanner_exact_match_catches_unmasked_name` (T038),
`test_scanner_does_not_import_masking` (T039), `test_near_duplicate_of_frozen_excluded` (T040),
`test_conflicting_edits_sent_to_reviewer`, `test_self_cancelling_merge_split_dropped` (T043), `test_change_class_auto` (T059),
`test_shadow_imports_restricted` (T077), các hàm của `test_pol_phat_hanh_mo_hinh.py` (T086), `test_power_loss_mid_activation`
(T087), `test_node_local_rollback_synced` (T093), `test_monitor_modules_have_no_actions` (T108), `test_network_probe_blocks`
(T118), `test_projector_under_50ms`, `test_shadow_p95_overhead` (T134).

## Phụ thuộc và thứ tự thực hiện (Dependencies & Execution Order)

- **Trước F37**: `OverrideLabel` và các bản ghi `EDIT_FIELDS`, `SPLIT`, `MERGE` của F13 trước T030; tập đóng băng, sổ đóng băng,
  `e2e_runner.py`, `stats.py`, `tto.py`, `grade.py` của F24 trước T065, T067, T068, T049, T114;
  khuôn thẻ, DPIA và `transparency_pack.py` của F28 trước T003, T103, T050; bảng quyền và `require(op)` của F26 trước T020;
  hàm băm và danh mục bản ghi của F02 trước T019; `PolicyEngine` và bộ ca chèn lệnh của F18 trước T094, T067; bộ che mở
  rộng của F06 trước T047; vết của F25 trước T084; chế độ diễn tập và `CUUNAN_DRILL_DATA_DIR` của F35 trước
  T032; đồng bộ sự kiện và kênh cập nhật của F34 trước T034, T101; Postgres và gói triển khai của F27 trước T129,
  T132; ma trận thời gian đi của F23 trước T114.
- **Phase 1–2**: T001 trước T018, T019, T021, T020, T094, T065, T103, T101; T005 trước T072,
  T122; T007 trước T011; T008 trước T016, T015; T009 trước T017;
  T010 trước T020; T011, T012, T013 trước mọi việc cài đặt; T015, T016 trước T017;
  T014 trước mọi lệnh con; T022 trước mọi điểm API; T023, T024 trước mọi kiểm thử của US1 đến US7.
- **User Story 1**: T030 trước T031; T031 trước T032, T033, T034; T035 trước T036.
- **User Story 2**: T045 trước T046, T054; T047, T048, T049, T050 trước T051;
  T051 trước T052; T003 trước phần "đã duyệt" của T041.
- **User Story 3**: T065 trước T066; T066 trước T067, T068; T068 trước T069,
  T070; T016 trước T072; T071 trước T074; T055 trước T056, T057.
- **User Story 4**: T017 trước T080; T080 trước T081, T082, T083;
  T082 trước T085.
- **User Story 5**: T018, T094 trước T095; T095 trước T096, T099; T096 trước T097;
  T022 trước T098; T095 trước T100; T100 trước T101.
- **User Story 6**: T103 trước T104; T066 trước T104; T104 trước dòng 6 của T094 xanh và T105.
- **User Story 7**: T111 trước T114; T112 trước T113; T114 trước T115, T117;
  T004 trước T115.
- **User Story 8**: T118, T119 trước T122; T006 trước T128; T122 trước T124, T125, T123; T124,
  T125, T126 trước T127; T127, T003 trước T128.
- **Phase 11**: T129 trước T130; mọi story của đợt 1 trước T134, T135, T136.
- **Trong mỗi story**: kiểm thử (đỏ) → cài đặt → kiểm thử xanh → ghi bằng chứng vào dòng việc và mục Hiện trạng của spec.

## Ví dụ chạy song song (Parallel Example)

```text
Đợt 1: Vai B làm T007–T022, T031–T035, T045, T046, T050, T052, T053, T060, T061, T071, T072, T083, T084, T086, T094–T096, T113,
       T115, T116, T129–T132; Vai C làm T005, T030, T047–T049, T051, T065–T070, T080–T082, T103, T104, T112, T114, T135; Vai D làm
       T029, T036, T044, T054, T064, T073, T074, T085, T092, T098, T099, T105, T110, T117; Vai E làm T023–T028, T037–T043,
       T055–T059, T062, T063, T075–T079, T087–T091, T097, T102, T106–T109, T111, T134, T136; Vai A làm T001–T004, T133.
Đợt 2: Vai B làm T100, T101, T123, T126; Vai C làm T118, T119, T122, T124, T125, T127, T128; Vai E làm T093, T120, T121; Vai A làm
       T006.
```

## Chiến lược triển khai (Implementation Strategy)

1. Nền tảng và User Story 1 trước: tách hằng số thành thành phần và ghi `release_id` là điều kiện cho mọi phần khác; kho nhãn chạy được từ
   tuần đầu của thí điểm, kể cả khi chưa có gì khác.
2. User Story 5 (luật, bật, quay về) và User Story 3 (cổng) trước khi đổi bất kỳ mô hình nào trên máy thí điểm; T135 là lần dùng
   thật đầu tiên.
3. User Story 4 trước mọi thay đổi lớn; User Story 6 trước lần bật đầu tiên (dòng 6 của luật).
4. User Story 2 và User Story 7 chạy song song với thí điểm; User Story 8 chỉ bắt đầu khi T003 có ý kiến pháp lý và T006 có máy.
5. Không bản phát hành nào lên nút biên khi T093 chưa xanh.
6. Mỗi lần tick `[x]`: ghi ` — bằng chứng: …` và cập nhật dòng tương ứng ở mục Hiện trạng của spec.

## Ghi chú (Notes)

- Không đổi số của việc đã có; việc mới nối tiếp số lớn nhất.
- Mỗi việc thuộc đúng một vai; người cụ thể do trưởng nhóm (Vai A) phân sau.
- Không sửa `docs/FEATURES.md` (người tích hợp đổi bảng 5.5).
- Chạy `python tools/check_specs.py --strict specs/037-governed-learning-loop` trước khi mở pull request (cần bản bộ kiểm có nhãn `[GĐ2+]`,
  PR #29).
