# Kế hoạch triển khai (Implementation Plan): F11 — Xếp ưu tiên: quy tắc, đa tiêu chí, sàn P1 và từ chối

**Nhánh**: `docs/speckit-specs` | **Ngày**: 2026-12-10 | **Spec**: [spec.md](./spec.md)

**Đầu vào**: `specs/011-triage-scoring/spec.md`; hiến pháp `.specify/memory/constitution.md`; ADR-0003 (LLM không quyết ưu tiên), ADR-0006 (offline-first), ADR-0008 (nhật ký); `docs/DE-AN-SAN-PHAM.md` mục 5.3, 5.4; issue #13 mục 5, 6.2, 8–10

**Đối chiếu mã**: commit `f79e2cc` ngày 10/12/2026 (cùng commit với mục "Hiện trạng" của spec)

**Chủ spec**: Tiến (theo #2) — bản nháp do Minh chuẩn bị để Tiến dùng hoặc sửa

## Tóm tắt (Summary)

F11 là tầng L1 của chuỗi quyết định: luật `R_TINH_MANG_*` đặt sàn P1, điểm U sáu tiêu chí, tính khả thi A tách
riêng, từ chối tự quyết thành `CHO_NGUOI_DUYET`. Phần lõi đã có trong `backend/src/cuunan/triage/scoring.py` (luật,
công thức, A, từ chối khi bất định hay tin chia sẻ lại) và hợp đồng `TriageDecision` có validator sàn P1 ở
`backend/src/cuunan/domain/models.py`. GĐ0 còn ba việc: (1) thêm θ1, θ2 vào cấu hình, nhánh U ≥ θ1 không có luật
tính mạng thành `CHO_NGUOI_DUYET`, ghi ngưỡng vào bản ghi `TRIAGE` và `/api/meta`; (2) khóa hồi quy cho tiêu chí 1
và 2 bằng kiểm thử toàn luồng; (3) kiểm lại bản sửa lỗi "xếp lại tự hạ P1" do F01 (hàm `keep_p1_floor`, điểm gọi
`_retriage`) và F18 (cổng POL-001) làm, không sửa lần hai. GĐ1 thêm cổng lý do do mô hình viết
(`triage/rationale.py`), hiệu chuẩn conformal (`triage/conformal.py`), công cụ độ nhạy (`triage/sensitivity.py`) và
chấm lại theo thời gian chờ trong vòng kiểm tra định kỳ.

## Bối cảnh kỹ thuật (Technical Context)

**Ngôn ngữ/Phiên bản (Language/Version)**: Python 3.12 (`backend/`); TypeScript chỉ cho một nhãn ở bảng bằng chứng (`web/`, GĐ1)

**Phụ thuộc chính (Primary Dependencies)**: Pydantic v2 (hợp đồng, cấu hình qua pydantic-settings), FastAPI (`/api/meta`, `/api/incidents`), LangGraph 1.3 (nút `triage` của đồ thị tiếp nhận, `interrupt()` của đồ thị duyệt, thuộc F03); GĐ1: Ollama hoặc nhà cung cấp đám mây đã có ở `extraction/` cho bước viết lý do

**Lưu trữ (Storage)**: kho bộ nhớ `backend/src/cuunan/store/` (GĐ0); quyết định nằm trong `Incident.triage`, bản ghi `TRIAGE` trong nhật ký chuỗi băm `backend/src/cuunan/ledger/`; GĐ1: tệp ngưỡng conformal có phiên bản ở `data/reference/` (mới)

**Kiểm thử (Testing)**: pytest `backend/tests/test_triage.py`, `backend/tests/test_center_flow.py`, `backend/tests/test_api.py`, `backend/tests/test_eval_cases.py` (bộ ca `eval/cases/tiep-nhan.yaml` chạy bằng bộ quy tắc), `backend/tests/test_replay.py::test_s1_scenario_safety_bar`; GĐ1 thêm `test_triage_rationale.py`, `test_triage_conformal.py`, `test_triage_sensitivity.py` và ca promptfoo `eval/cases/ly-do.yaml`

**Nền tảng đích (Target Platform)**: laptop demo chạy OFFLINE (`CUUNAN_MODE=OFFLINE`, `CUUNAN_LLM_PROVIDER=none`); CI ubuntu-latest

**Loại dự án (Project Type)**: ứng dụng web: backend `backend/src/cuunan/` + bàn trực `web/`

**Mục tiêu hiệu năng (Performance Goals)**: chấm một sự vụ ≤ 50 ms trên laptop demo, không gọi mạng [Mục tiêu]; bước viết lý do bằng mô hình (GĐ1) chạy ngoài khóa kho, quá 5 giây thì dùng lý do theo mẫu [Mục tiêu]

**Ràng buộc (Constraints)**: chạy OFFLINE (AG7); không gửi dữ liệu cá nhân ra ngoài (AG6, POL-003); LLM không quyết mức (AG2); chỉ người hạ P1 (AG4, I3); đóng băng mã 16:00 ngày 11/12/2026 nên GĐ0 không đổi hợp đồng `TriageDecision` (thuộc F01) và không đổi `RULESET_VERSION` dùng chung

**Quy mô/Phạm vi (Scale/Scope)**: kịch bản S1 (77 tin tổng hợp, nhãn vàng 22 P1, 35 P2, 20 P3), bộ ca tiếp nhận 21 ca, 7 luật tính mạng, 6 tiêu chí; GĐ1 thêm S2 giữ riêng (F24)

### Mã hiện có liên quan

| Đường dẫn | Vai trò | Ghi chú (lỗi đã biết, việc còn thiếu) |
|---|---|---|
| `backend/src/cuunan/triage/scoring.py:39-50` | Trọng số, tên tiêu chí, `P2_MIN_U = 40`, `TRIAGE_MODEL_VERSION = "mcda-v2"` | `P2_MIN_U` là θ2 viết cứng; chưa có θ1 |
| `backend/src/cuunan/triage/scoring.py:75-111` | Bảy luật `R_TINH_MANG_*` (hàm thuần) | Chưa có yếu tố "ban đêm" trong tiêu chí L (xét ở GĐ1) |
| `backend/src/cuunan/triage/scoring.py:114-127` | Nhìn sự vụ qua các tin chưa báo an toàn | — |
| `backend/src/cuunan/triage/scoring.py:130-189` | Sáu tiêu chí, A | Tiêu chí R lấy từ xu hướng nước trong tin; GĐ1 thay bằng điểm nguy cơ xã (F22) |
| `backend/src/cuunan/triage/scoring.py:192-271` | `triage()`: thứ tự nhánh, lý do theo mẫu, `evidence_ids` | Nhánh cuối `U ≥ 40 → P2` (dòng 240) không có θ1; lý do không nhắc xác minh song song; `evidence_ids` lấy toàn bộ bằng chứng (dòng 268) |
| `backend/src/cuunan/triage/scoring.py:274-279` | `sort_key`: P1, `CHO_NGUOI_DUYET`, P2, P3, U giảm dần | Không dùng A (đúng thiết kế) |
| `backend/src/cuunan/domain/models.py:164-191` | `TriageDecision` + validator sàn P1, từ chối, lý do của người | Thuộc F01; GĐ0 không sửa |
| `backend/src/cuunan/service/center.py:322-366` | `_retriage()`: chấm, giữ quyết định của người, ghi `TRIAGE`, chuyển `TRIAGED`, `REVIEW` | Lỗi đã biết: quyết định cũ của hệ thống bị thay thẳng nên P1 bị hạ (dòng 328-342). F01 sửa bằng `keep_p1_floor`, F18 nối POL-001; F11 kiểm lại (T009). Dữ liệu kèm `TRIAGE` (dòng 343-359) chưa có θ |
| `backend/src/cuunan/config.py:66-69` | Nhóm cấu hình "Triage": `abstain_below_extraction_confidence`, `p1_escalation_minutes`, `stale_after_hours` | Thêm `triage_theta1`, `triage_theta2` |
| `backend/src/cuunan/api/main.py:111-126` | `/api/meta` công khai trọng số và tên tiêu chí | Thêm `triage_thresholds`, `triage_model_version` |
| `backend/src/cuunan/service/views.py:10-69` | `incident_view`: mức, U, C, A, `rule_hits`, lý do, `criteria` (chi tiết) | GĐ1: thêm nhãn nguồn của lý do |
| `backend/src/cuunan/fusion/evidence.py:81-108` | Điểm C (F10) | Bằng chứng vùng ngập từ đa giác tổng hợp làm luật "trong vùng nước" kích hoạt (F10 thay ở GĐ1) |
| `backend/src/cuunan/dispatch/solver.py` | Dùng mức và U làm điểm ưu tiên | Lỗi "hai P2 vượt một P1" thuộc F14 |

### Phụ thuộc mới và giấy phép (CC-09)

| Gói | Phiên bản | Giấy phép (SPDX) | Lý do | Đã ghi vào `docs/KHAI-BAO-SU-DUNG-AI.md` |
|---|---|---|---|---|
| — | — | — | Không thêm phụ thuộc mới ở GĐ0. GĐ1: conformal tách dấu và độ nhạy viết bằng thư viện chuẩn (xem research.md R-09, R-10); nếu đội chọn thư viện ngoài thì phải là MIT, Apache-2.0 hoặc BSD và ghi vào khai báo trong T038 | — |

## Kiểm tra hiến pháp (Constitution Check)

*CỔNG: phải qua trước Phase 0 và kiểm lại sau Phase 1.*

| Cổng | Nguyên tắc | Câu hỏi | Kết luận | Bằng chứng (tệp, kiểm thử) hoặc lý do |
|---|---|---|---|---|
| CC-01 | I | Hành động có hậu quả đều có người phê duyệt hoặc mẫu đã duyệt? | ĐẠT | F11 không tạo tác dụng phụ ra ngoài; xếp mức là đề xuất nội bộ. Hạ P1 chỉ người làm qua POL-001 (`backend/tests/policy/test_pol_001_p1_downgrade.py::test_system_cannot_downgrade_p1`). Lỗi xếp lại tự hạ P1 trong mã hiện tại được F01 và F18 sửa; F11 kiểm lại ở T009 với `backend/tests/test_center_flow.py::test_retriage_never_lowers_system_p1`. Kết luận ĐẠT phụ thuộc T022, T023 của `specs/001-domain-state-machine/tasks.md`; nếu tới giờ đóng băng phần đó chưa gộp thì cổng này đổi thành VI PHẠM và thêm dòng vào "Theo dõi độ phức tạp" do Vai A duyệt |
| CC-02 | II | Mọi bàn giao là hợp đồng có validator ngữ nghĩa? | ĐẠT | `TriageDecision` có validator sàn P1 và từ chối (`backend/src/cuunan/domain/models.py:182-191`, `backend/tests/test_models.py`); GĐ1: `TriageRationale` (mới) có validator mã bằng chứng, kiểm bằng `backend/tests/test_triage_rationale.py::test_invalid_evidence_ids_fall_back_to_template` (T018, T021) |
| CC-03 | III | Mọi chuyển trạng thái đi qua `transition()`? | ĐẠT | `_retriage` chuyển `TRIAGED`, `REVIEW` qua `_walk` → `transition()` (`backend/src/cuunan/service/center.py:198-200`, `360-365`); `backend/tests/test_center_flow.py::test_ledger_has_one_entry_per_transition`. GĐ1 chấm lại theo thời gian chờ cũng qua `_walk` (T035) |
| CC-04 | IV | Ưu tiên và phân công do quy tắc hoặc solver quyết, LLM chỉ trích xuất và diễn giải? | ĐẠT | Mức do `backend/src/cuunan/triage/scoring.py` quyết; ngưỡng và phiên bản ghi kèm quyết định và bản ghi `TRIAGE` (T015, T016); GĐ1: `backend/tests/test_triage_rationale.py::test_rationale_text_never_changes_category` (T018) |
| CC-05 | V | Tác dụng phụ qua Policy Guardian, sau `interrupt()`, có khóa idempotency? | ĐẠT | GĐ0 không có tác dụng phụ ra ngoài. GĐ1: lần gọi mô hình đám mây để viết lý do đi qua POL-003 (`backend/tests/policy/test_pol_003_cloud_pii.py::test_unmasked_phone_blocked`), chỉ ở ONLINE, khóa bộ đệm theo băm đầu vào nên chạy lại không gọi hai lần (T022, `backend/tests/test_triage_rationale.py`) |
| CC-06 | VI | Mỗi quyết định sinh đúng một bản ghi nhật ký, chuỗi băm không đứt? | ĐẠT | Mỗi lần chấm một bản ghi `TRIAGE` (`backend/src/cuunan/service/center.py:343-359`); thêm θ1, θ2 vào dữ liệu kèm (T016) và kiểm bằng `backend/tests/test_triage.py::test_theta2_boundary_and_thresholds_logged` (T012); GĐ1: thay lý do ghi `RATIONALE_FALLBACK`, chấm lại theo thời gian chờ chỉ ghi khi mức đổi (T034) |
| CC-07 | VII | Chạy OFFLINE, có nhãn nguồn và nhãn chế độ, số chưa đo có [Mục tiêu]? | ĐẠT | Chấm tất định, không gọi mạng; `backend/tests/test_eval_cases.py::test_rules_pipeline_on_eval_case` chạy với nhà cung cấp `none`; GĐ1 nhãn nguồn của lý do `backend/tests/test_triage_rationale.py::test_offline_uses_template_rationale_with_rules_label` (T019); mọi chỉ tiêu trong spec gắn [Mục tiêu] |
| CC-08 | VIII | Không dữ liệu cá nhân thô ra API nước ngoài hay vào nhật ký? | ĐẠT | F11 không đọc văn bản gốc; dữ liệu kèm `TRIAGE` chỉ có mã luật và số; `backend/tests/test_center_flow.py::test_raw_phone_never_stored_outside_vault`; GĐ1: đầu vào bước viết lý do không có văn bản thô, ca `eval/cases/ly-do.yaml` kiểm lý do không có dáng số điện thoại (T020, T022) |
| CC-09 | IX | Không phụ thuộc mới thuộc nhóm giấy phép bị cấm? | ĐẠT | Không thêm phụ thuộc; CI chạy `tools/check_licenses.py` |
| CC-10 | X | Không dùng mã, dữ liệu, thuật ngữ của công trình tham khảo; đã khai báo AI? | ĐẠT | Không thuật ngữ cấm (bộ kiểm `tools/check_specs.py`); khai báo bản nháp spec và mã ở `docs/KHAI-BAO-SU-DUNG-AI.md` (T036, T038) |
| CC-11 | XI | Kịch bản chấp nhận có kiểm thử viết trước, đủ định nghĩa hoàn thành? | ĐẠT | Ma trận AC → kiểm thử trong `specs/011-triage-scoring/tasks.md`; mỗi phase đặt "Kiểm thử" trước "Cài đặt"; ca promptfoo cho bước dùng LLM (T020) |
| CC-12 | XII | Chuỗi giao diện tiếng Việt có dấu; đầu vào thực địa có trong kịch bản? | ĐẠT | AC-F11-02, AC-F11-06, AC-F11-08 dùng tin không dấu và tên huyện cũ; kiểm thử `backend/tests/test_triage.py::test_diacritics_do_not_change_urgency_or_category` (T005); lý do sinh bằng tiếng Việt có dấu (`backend/tests/test_triage.py::test_rationale_cites_formula_and_location_level`) |

**Kiểm lại sau Phase 1**: 10/12/2026 — giữ nguyên kết luận. Thiết kế Phase 1 không đổi hợp đồng chung (`TriageDecision`), chỉ thêm dữ liệu kèm cho bản ghi `TRIAGE`, hai tham số cấu hình và hai khóa ở `/api/meta`; hợp đồng mới (`TriageRationale`, `ConformalThresholds`) chỉ ở GĐ1.

## Cấu trúc dự án (Project Structure)

### Tài liệu (tính năng này)

```text
specs/011-triage-scoring/
├── spec.md
├── plan.md            # tệp này
├── research.md        # Phase 0
├── data-model.md      # Phase 1
├── quickstart.md      # Phase 1
├── contracts/
│   ├── triage-function.md   # hàm triage() và thứ tự nhánh
│   └── triage-api.md        # /api/meta, /api/incidents, bản ghi TRIAGE
├── checklists/
│   └── requirements.md
└── tasks.md
```

### Mã nguồn (gốc repo)

```text
backend/src/cuunan/triage/scoring.py          # sửa: θ1, θ2 làm tham số; nhánh U ≥ θ1; câu xác minh song song; mcda-v3
backend/src/cuunan/triage/__init__.py         # sửa nếu xuất thêm tên
backend/src/cuunan/config.py                  # sửa: triage_theta1, triage_theta2 + kiểm θ2 < θ1 ≤ 100
backend/env.example                           # sửa: CUUNAN_TRIAGE_THETA1, CUUNAN_TRIAGE_THETA2
backend/src/cuunan/service/center.py          # sửa: truyền θ vào triage(); dữ liệu kèm TRIAGE; GĐ1 chấm lại trong tick()
backend/src/cuunan/api/main.py                # sửa: /api/meta trả triage_thresholds, triage_model_version
backend/src/cuunan/triage/rationale.py        # (mới, GĐ1) cổng lý do + bước viết lý do bằng mô hình
backend/src/cuunan/triage/conformal.py        # (mới, GĐ1) hiệu chuẩn tách dấu, tập dự đoán
backend/src/cuunan/triage/sensitivity.py      # (mới, GĐ1) công cụ độ nhạy trọng số
data/reference/conformal_thresholds.json      # (mới, GĐ1) ngưỡng có phiên bản
backend/tests/test_triage.py                  # sửa: AC-F11-01, 02, 03, 05, 08
backend/tests/test_api.py                     # sửa: /api/meta
backend/tests/test_triage_rationale.py        # (mới, GĐ1)
backend/tests/test_triage_conformal.py        # (mới, GĐ1)
backend/tests/test_triage_sensitivity.py      # (mới, GĐ1)
backend/tests/test_center_flow.py             # sửa: GĐ0 ca toàn luồng của nhánh θ1; GĐ1 chấm lại theo thời gian chờ
eval/cases/ly-do.yaml                         # (mới, GĐ1) ca promptfoo cho lý do
web/src/components/console/incident-detail.tsx  # sửa ở GĐ1: nhãn nguồn của lý do
```

**Quyết định cấu trúc**: mọi logic quyết mức nằm trong `backend/src/cuunan/triage/` đúng bảng mô-đun ở
`docs/kien-truc/README.md` mục 3 (`triage/` → F11, F22; ngưỡng θ1, θ2 thuộc `config.py`). Lời gọi, bản ghi nhật ký và
chuyển trạng thái giữ ở `service/center.py` như hiện nay để không chạm đồ thị của F03 trước giờ đóng băng. Hợp đồng
chung ở `domain/` thuộc F01 nên GĐ0 không sửa; ngưỡng được ghi ở dữ liệu kèm của bản ghi `TRIAGE`.

## Theo dõi độ phức tạp (Complexity Tracking)

> Chỉ điền khi có cổng VI PHẠM; mỗi cổng VI PHẠM một dòng.

| Cổng | Vi phạm | Vì sao cần | Phương án đơn giản hơn bị loại vì | Người duyệt |
|---|---|---|---|---|
| — | Không có vi phạm | — | — | — |

## Phase 0: Nghiên cứu (research.md)

- R-01: giá trị và chỗ đặt θ1, θ2 (θ1 = 65, θ2 = 40, cấu hình theo địa bàn).
- R-02: vị trí nhánh θ1 trong thứ tự quyết định của `triage()`.
- R-03: ghi ngưỡng ở đâu để tái lập quyết định mà không đổi hợp đồng chung trước giờ đóng băng.
- R-04: phân vai sửa lỗi xếp lại tự hạ P1 giữa F01, F18, F11.
- R-05: tin chia sẻ lại có dấu hiệu tính mạng: `CHO_NGUOI_DUYET` hay P1 (đối chiếu issue #13 mục 6.2 với nhãn S1).
- R-06: câu lý do "xác minh song song" cho P1 có C thấp.
- R-07: giao thức đo trước và sau khi bật θ1 trên S1 (tập phát triển) và bộ ca tiếp nhận.
- R-08 đến R-11 (GĐ1): thiết kế bước viết lý do, conformal, độ nhạy, chấm lại theo thời gian chờ.
- Sau phase này không còn điểm cần làm rõ trong spec và plan; các điểm thuộc quyền trưởng nhóm được ghi ở research.md
  mục "Câu hỏi cho trưởng nhóm" với giả định mặc định.

## Phase 1: Thiết kế (data-model.md, contracts/, quickstart.md)

- **data-model.md**: `TriageDecision` (trường, validator đang có), sáu tiêu chí và cách chuẩn hóa đúng như mã, A, bảy
  luật và mã luật phụ, thứ tự nhánh quyết định có θ1, dữ liệu kèm bản ghi `TRIAGE`, tham số cấu hình; GĐ1:
  `TriageRationale` (mới), `ConformalThresholds` (mới); chuyển trạng thái.
- **contracts/**: `triage-function.md` (chữ ký và hậu điều kiện của `triage()`), `triage-api.md` (`/api/meta`,
  `/api/incidents`, `/api/incidents/{id}`, `/api/reviews`, sự kiện SSE `incident.upserted`, bản ghi `TRIAGE`).
- **quickstart.md**: lệnh kiểm chứng ở chế độ OFFLINE lấy từ `AGENTS.md` mục 8 và kết quả mong đợi.
- Phần đang làm ở nhánh khác: gợi ý địa chỉ và vị trí ứng viên chỉ ở ONLINE, đang làm — nhánh feat/goong-geo; không
  ảnh hưởng U hay mức, chỉ làm tăng A khi cán bộ chọn vị trí tốt hơn.
