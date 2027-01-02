# Kế hoạch triển khai (Implementation Plan): F35 — Diễn tập trên bàn và bản sao số cấp xã

**Nhánh**: `spec/F35-tabletop-drills` | **Ngày**: 2026-12-11 | **Spec**: [spec.md](./spec.md)

**Chủ spec**: Tiến (theo #2)

**Đầu vào**: `specs/035-tabletop-drills/spec.md`; hiến pháp `.specify/memory/constitution.md`; ADR-0006 (offline-first), ADR-0007
(giấy phép); đề án `docs/DE-AN-SAN-PHAM.md` mô-đun M5, mục đóng góp số 4 và số 8, mục nghiên cứu thiên lệch tự động hóa, mục đào tạo;
`docs/tong-the/02-kien-truc.md` mục 6.1, 8 và `docs/tong-the/03-giao-dien.md` (màn S20) (PR #22); spec F04, F06, F07, F09, F12, F13, F14,
F23, F24, F27 (PR #20), F05 (PR #23), F16 (PR #24), F38 (PR #25), F41 (PR #33), F29 (PR #34), F31 (PR #36), F33 (PR #37), F34 (PR #38);
spec F01, F02, F18 (PR #17, #18, #19), F15, F17, F19, F26 (PR #8, #9, #10, #11)

**Đối chiếu mã**: commit `dace1a6` ngày 11/12/2026 (cùng commit với mục "Hiện trạng" của spec)

## Tóm tắt (Summary)

F35 thêm gói `backend/src/cuunan/drills/` và cho cùng một phần mềm chạy ở chế độ thứ hai (`CUUNAN_RUN_MODE=drill`). Phòng diễn tập là
một tiến trình riêng với kho, nhật ký, danh sách người dùng và cổng riêng; học viên dùng đúng bàn trực của F12 trong phòng đó. Có năm
phần:

1. **Phòng diễn tập tách hẳn khỏi vận hành**: `cuunan-drill serve` quét cấu hình trước khi tạo bất cứ thứ gì và từ chối khởi động khi
   thấy biến của một kênh thật; sổ bộ nối chỉ nhận bộ nối giả lập và `RecordingAdapter`; router `/api/drill/*` chỉ gắn ở chế độ diễn tập,
   bản vận hành không import nó; dải "DIỄN TẬP" trên mọi trang; bản tin cảnh báo chuẩn ép `Exercise`; chỉ giữ bí danh học viên.
2. **Dòng thời gian và điều khiển**: mẫu kịch bản là kịch bản của F04 cộng sự kiện tiêm, câu trả lời gọi lại và kịch bản trích xuất;
   trình phát của F04 nhận một dòng thời gian gộp tin và sự kiện tiêm, mỗi sự kiện đi qua lệnh của tính năng sở hữu với tác nhân
   `drill-script`; tiêm tay qua cổng tiếp nhận; gọi lại là yêu cầu đóng vai gửi tới màn người huấn luyện.
3. **Chấm điểm và báo cáo**: hàm thuần trên nhật ký của buổi; TTO qua hàm của F24, P1 thiếu hai cột (hệ thống khi tin đến, sau quyết định
   của người), lỗi gộp theo mã hộ, danh sách từng ca có dòng thời gian, chỉ số mở rộng do tính năng khác đăng ký; xem theo quyền, nhóm
   từ 3 người, không xếp hạng; gói xuất qua bộ kiểm câu chữ và bộ quét dữ liệu cá nhân.
4. **Gợi ý sai cài sẵn**: danh mục lỗi đóng chỉ ở trường đã trích và phán đoán cùng hộ; áp lên kịch bản trích xuất dựng sẵn bằng bộ
   trích xuất thật; mọi tin kịch bản mang cùng nguồn `drill`; mã cam kết SHA-256 có muối ghi trong `DRILL:STARTED`, công bố sau buổi phải
   khớp; bốn loại kết quả tính tại mốc nhận trách nhiệm của F24.
5. **Biến thể, bản sao số và học liệu**: biến thể sinh tất định từ một mẫu theo hạt giống, bộ kiểm tương đương trước khi ghép cặp;
   bản kê bản sao số có nguồn, phiên bản, giấy phép, băm, bộ kiểm mười một luật, lớp nhóm dễ tổn thương chỉ số đếm theo thôn đã che ô nhỏ;
   ba học phần 2–3 giờ chạy không mạng.

F35 không gọi mô hình ngôn ngữ ngoài bộ trích xuất sẵn có của F06, F07 (lúc dựng kịch bản trích xuất và với tin tiêm tay); không thêm
trạng thái sự vụ; không thêm phụ thuộc. Tổng: 128 việc, cả 128 ở GĐ2+, khoảng 227 giờ; đợt 1 (làm trên một máy với học viên mô phỏng
bằng script, trước khi có xã thí điểm) 123 việc khoảng 218 giờ, đợt 2 (khi có xã thí điểm, nhóm học viên và cố vấn nghiệp vụ) 5 việc
khoảng 9 giờ.

## Bối cảnh kỹ thuật (Technical Context)

**Ngôn ngữ/Phiên bản (Language/Version)**: Python 3.12 (`backend/`); TypeScript với Next.js 16.5 (`web/`)

**Phụ thuộc chính (Primary Dependencies)**: FastAPI, Pydantic v2, `sse-starlette` đã có (`backend/pyproject.toml:8-19`); `ReplayRunner`,
`Scenario` và bộ chấm của F04; hàm TTO của F24; `ExtractionService` của F06, F07; `Deduplicator` và phán đoán cùng hộ của F09; giao diện bộ
nối kênh và bộ kiểm thử hợp đồng kênh của F05; dạng chuẩn hóa và `DecisionLedger` của F02; tầng xác thực của F26; sổ hộ của F38; thành
phần nhãn của F41. Thư viện chuẩn: `hashlib` (băm, cam kết), `secrets` (muối, mã đăng nhập), `csv` (danh sách học viên, gói xuất), `json`.
`web/` không thêm gói

**Lưu trữ (Storage)**: kho trong bộ nhớ và SQLite trong `CUUNAN_DRILL_DATA_DIR` khi chạy trên laptop; khi F27 bật Postgres, cơ sở dữ
liệu riêng `cuunan_drill` với bảy bảng `drill_*` (data-model.md mục 4), `drill_recorded_outbound` và `drill_inject_log` chỉ thêm bằng trình
kích hoạt. Bảng nghiệp vụ dùng chung lược đồ với bản vận hành; mỗi buổi là một phiên diễn tập mới của F04. Thư mục dữ liệu của phòng diễn
tập phải khác thư mục của bản vận hành (guard kiểm)

**Kiểm thử (Testing)**: pytest trong `backend/tests/drills/`: `test_drill_models.py`, `test_run_mode.py`, `test_session_lifecycle.py`,
`test_drill_scenario.py`, `test_drill_isolation.py`, `test_guard.py`, `test_drill_exports.py`, `test_roster.py`, `test_recording_adapter.py`,
`test_timeline.py`, `test_injects.py`, `test_callback_roleplay.py`, `test_drill_permissions.py`, `test_scoring.py`, `test_metrics.py`,
`test_report_permissions.py`, `test_report.py`, `test_wording.py`, `test_faults.py`, `test_fault_commitment.py`, `test_drill_extraction.py`,
`test_fault_outcomes.py`, `test_build.py`, `test_variants.py`, `test_comparison.py`, `test_check_twin.py`, `test_twin_build.py`,
`test_training_modules.py`, `test_drill_postgres.py` (đánh dấu `postgres`), `test_scoring_perf.py` (đều mới), cùng `conftest.py`, `harness.py`
và `fixtures/` (kịch bản mẫu nhỏ, nhật ký mẫu dựng tay 60 sự kiện có đáp án); Playwright `web/e2e/drill.spec.ts` (mới); hồi quy
`test_replay.py`, `test_api.py`, `test_dedup.py`, `test_extraction_service.py`, `test_ledger.py`, `test_schema_sql.py`, kiểm thử của F05, F24,
`web/e2e/smoke.spec.ts`. Mọi kiểm thử diễn tập chặn socket ra ngoài và đếm lời gọi tới bộ nối `real`. Không cần ca promptfoo mới: F35 không
thêm lời nhắc hay đầu ra mô hình; kịch bản trích xuất được dựng bằng bộ trích xuất đã có ca của F07

**Nền tảng đích (Target Platform)**: laptop của người huấn luyện chạy phòng diễn tập ở hội trường xã, không Internet; học viên dùng máy
tính hoặc máy tính bảng trong mạng nội bộ của laptop đó; có thể chạy trên máy của nút biên xã (F34) như một tiến trình riêng

**Loại dự án (Project Type)**: ứng dụng web chạy hai chế độ: gói mới `backend/src/cuunan/drills/`, dòng lệnh `cuunan-drill`, sửa nhỏ ở mã
của F04, F05, F07, F09, F12, F24, F27, F41; trang `/dien-tap/huan-luyen`, `/dien-tap/bao-cao/[id]`, `/dien-tap/so-sanh`; dữ liệu mẫu kịch
bản, bản sao số và học phần

**Mục tiêu hiệu năng (Performance Goals)**: báo cáo của buổi 60 sự kiện ≤ 60 giây sau khi kết thúc [Mục tiêu]; sự kiện tiêm có tác dụng
đúng giờ kịch bản với sai lệch như tin của F04; buổi 2–3 giờ với ≥ 5 học viên trên một laptop [Mục tiêu]

**Ràng buộc (Constraints)**: không tin, lệnh hay bản tin nào tới bộ nối thật (AG3, AG7); lỗi cài chỉ ở đầu ra của bước có mô hình, mọi
bước sau chạy nguyên (AG4, AG5); sự kiện tiêm đi qua lệnh của tính năng sở hữu (AG5); chỉ bí danh, lớp dễ tổn thương chỉ số đếm theo thôn
(AG6); không kiểm định thống kê, câu cố định, bộ kiểm câu chữ chặn khẳng định hiệu quả (AG8); chấm không dùng mô hình (F24 FR-022);
không dùng tập giữ riêng S2

**Quy mô/Phạm vi (Scale/Scope)**: một buổi chạy mỗi phòng diễn tập; 1–30 học viên [Mục tiêu]; buổi thường 60 tin và sự kiện, kiểm tới
2.000; 0–20 lỗi cài; ba học phần, ba mẫu kịch bản, mỗi mẫu hai biến thể; ba bản sao số (một của xã Hòa Thịnh, hai tổng hợp)

### Mã hiện có liên quan

| Đường dẫn | Vai trò | Ghi chú (lỗi đã biết, việc còn thiếu) |
|---|---|---|
| `backend/src/cuunan/replay/runner.py:37-39,65` | Đồng hồ kịch bản thay đồng hồ của cả `CommandCenter` | Lý do phòng diễn tập phải là tiến trình riêng (research.md R-01) |
| `backend/src/cuunan/replay/runner.py:49-61` | `start`, `stop` | Tạm dừng, chạy tiếp, tua là việc GĐ1 của F04; F35 cho trình phát nhận dòng thời gian gộp (T043) |
| `backend/src/cuunan/replay/runner.py:82-92` | `_send` gọi thẳng `center.ingest` rồi `tick` | Đường của tin kịch bản; sự kiện tiêm dùng cùng con trỏ (T042, T044) |
| `backend/src/cuunan/replay/scenario.py:30-52` | `Scenario`, tin kịch bản | Chưa có sự kiện tiêm; tệp diễn tập đọc riêng (T016) |
| `backend/src/cuunan/replay/evaluate.py:39-137` | Bộ chấm: độ đúng mức, P1 bỏ sót của hệ thống, gộp theo cặp mã cụm | Chỉ xét mức cuối của hệ thống (dòng 55-62); mức khi tin đến và mã hộ là việc GĐ1 của F04; F35 thêm mức sau quyết định của người (T069) |
| `backend/src/cuunan/api/main.py:43,50` | `CommandCenter` và `app` tạo ở cấp mô-đun | Tách `create_app(settings)` để gắn router theo chế độ (T012) |
| `backend/src/cuunan/api/main.py:111` | `/api/meta` | Thêm `run_mode` cho dải "DIỄN TẬP" (T012) |
| `backend/src/cuunan/api/main.py:220,242,247,258` | Đổi trạng thái đội, hộp thư đi, báo cáo nhanh, bản tin cảnh báo chuẩn | Đường của sự kiện `team_status` (T044); tin ra tới bộ nối ghi lại (T027); nhãn diễn tập ở bước xuất (T031) |
| `backend/src/cuunan/api/main.py:273-291` | `/api/replay`, `/start`, `/stop` trong chính API vận hành | Từ GĐ2 chỉ gắn ở phòng diễn tập (T122) |
| `backend/src/cuunan/reports/cap.py:38-42` | Bản tin cảnh báo chuẩn mặc định `status="Exercise"` | Phòng diễn tập ép giá trị này, chặn giá trị khác (T031) |
| `backend/src/cuunan/service/center.py:145,252-256` | `ExtractionService` thay được; `step_extract` | Phòng diễn tập dùng `DrillExtractionService` (T086) |
| `backend/src/cuunan/service/center.py:529,726` | `record_callback`, `team_update` | Học viên ghi kết quả gọi lại như thật (T047); sự kiện tiêm đội (T044) |
| `backend/src/cuunan/fusion/dedup.py:54,170` | Khóa hộ lấy từ văn bản tin | Chưa có phán đoán cùng hộ của mô hình (F09 GĐ1); F35 cần nguồn phán đoán thay được (T085) |
| `backend/src/cuunan/triage/scoring.py:6` | Sàn P1 đọc từ trường đã trích | Bỏ cờ dễ tổn thương làm hệ thống xếp thiếu thật; lỗi cài bắt được bằng cách đọc tin (research.md R-07) |
| `backend/src/cuunan/domain/enums.py:131-136` | `ResultSource` {`live`, `cached`, `rules`} | Thêm `drill`, chỉ hợp lệ ở chế độ diễn tập (T084) |
| `backend/src/cuunan/ledger/ledger.py:22,96` | Nhật ký chuỗi băm chỉ ghi thêm, `verify` | Nhật ký riêng của phòng diễn tập; mã cam kết nằm trong `DRILL:STARTED` (T089) |
| `backend/src/cuunan/config.py:33,40` | `Settings`, `state_dir` | Thêm `CUUNAN_RUN_MODE`, `CUUNAN_DRILL_*`; guard so `CUUNAN_DRILL_DATA_DIR` với `state_dir` (T011, T029) |
| `backend/src/cuunan/api/deps.py:27` | Danh tính từ tiêu đề tự khai (demo GĐ0) | Phòng diễn tập dùng danh tính theo bí danh (T019) tới khi F26 có vai `huan_luyen` |
| `backend/pyproject.toml:24-26` | Điểm vào `cuunan-api`, `cuunan-replay` | Thêm `cuunan-drill` (T013) |
| `data/tools/check_scenario.py` | Bộ kiểm kịch bản của F04 | Biến thể diễn tập phải qua; `cuunan-drill check-scenario` kiểm thêm tệp diễn tập (T016) |
| `data/README.md:18-19,53-55` | Ghi chú nguồn và giấy phép dữ liệu tổng hợp | Chưa kiểm được bằng máy; bản kê `twin.json` và `check_twin.py` (T106) |
| `web/src/app/(console)/dien-tap/page.tsx:1-8`, `web/src/components/console/replay-view.tsx:44-45` | Màn Diễn tập điều khiển phát lại trên chính bản đang chạy | Giữ cho GĐ0, GĐ1; từ GĐ2 chỉ ở phòng diễn tập (T122) |
| `web/src/app/(console)/layout.tsx` | Bố cục console | Thêm dải "DIỄN TẬP" (T034) |
| `web/src/components/app-header.tsx:46-51` | Nhãn chế độ trên thanh trên | Dải diễn tập đặt trên thanh này, không thay nhãn chế độ (T034) |
| `web/src/components/console/incident-actions.tsx:28,89` | Ghi kết quả gọi lại | Ở phòng diễn tập thêm yêu cầu đóng vai (T050) |
| `infra/docker-compose.yml:30,43,52` | Ba profile `web`, `ollama`, `pilot` | Thêm profile `drill` (T121) |

### Phụ thuộc mới và giấy phép (CC-09)

| Gói | Phiên bản | Giấy phép | Nơi dùng | Lý do |
|---|---|---|---|---|
| — | — | — | — | Không thêm phụ thuộc: băm, muối, CSV, JSON dùng thư viện chuẩn; `check_twin.py` chỉ dùng thư viện chuẩn như `check_scenario.py` |

Dữ liệu của bản sao số có giấy phép riêng từng lớp (contracts/digital-twin.md mục 3): ODbL-1.0, CC-BY-4.0, CC0-1.0, MIT, điều khoản
Copernicus EMS On-Demand Mapping, dữ liệu tổng hợp của đội; lớp phi thương mại hay không rõ giấy phép bị bộ kiểm chặn. Ghi vào
`docs/KHAI-BAO-SU-DUNG-AI.md` ở T124.

## Kiểm tra hiến pháp (Constitution Check)

*CỔNG: phải qua trước Phase 0 và kiểm lại sau Phase 1.*

| Cổng | Nguyên tắc | Câu hỏi | Kết luận | Bằng chứng (tệp, kiểm thử) hoặc lý do |
|---|---|---|---|---|
| CC-01 | I | Hành động có hậu quả đều có người phê duyệt hoặc mẫu đã duyệt? | ĐẠT | Thao tác của học viên đi qua điểm duyệt như thật, tác dụng chỉ tới bộ nối ghi lại (`backend/tests/drills/test_drill_isolation.py::test_full_drill_no_real_outbound`, T020); mọi lệnh của người huấn luyện chỉ vai `huan_luyen` gọi được (`backend/tests/drills/test_drill_permissions.py::test_trainee_cannot_read_trainer_data`, T040); xuất báo cáo chỉ người huấn luyện, qua bộ kiểm câu chữ và bộ quét dữ liệu cá nhân (`backend/tests/drills/test_report.py::test_export_pii_scan_blocks`, T064) |
| CC-02 | II | Mọi bàn giao là hợp đồng có validator ngữ nghĩa? | ĐẠT | Hợp đồng mới ở `backend/src/cuunan/drills/models.py`, `extra="forbid"`, lược đồ sự kiện tiêm theo `kind` (`backend/tests/drills/test_drill_models.py`, T006); lỗi cài chỉ ở trường cho phép (`backend/tests/drills/test_faults.py::test_fault_only_on_allowed_fields`, T077); thư mục kịch bản kiểm băm và tham chiếu (`backend/tests/drills/test_drill_scenario.py`, T009) |
| CC-03 | III | Mọi chuyển trạng thái đi qua `transition()`? | ĐẠT | Trong phòng diễn tập, sự vụ đi qua đúng máy trạng thái của bản vận hành; sự kiện tiêm đi qua lệnh của tính năng sở hữu, không ghi thẳng trạng thái (`backend/tests/drills/test_timeline.py::test_injects_apply_on_scenario_time_via_owner`, T036); F35 không thêm trạng thái sự vụ; vòng đời buổi là máy trạng thái riêng có kiểm thử (`backend/tests/drills/test_session_lifecycle.py`, T008) |
| CC-04 | IV | Ưu tiên và phân công do quy tắc hoặc solver quyết, LLM chỉ trích xuất và diễn giải? | ĐẠT | Lỗi cài không được đặt vào mức ưu tiên hay phương án điều động; quy tắc, sàn P1, điểm, gộp và bộ giải chạy nguyên trên đầu ra (T077, T082); chấm điểm là hàm thuần không import khách mô hình (`backend/tests/drills/test_scoring.py::test_score_pure_and_deterministic`, T061) |
| CC-05 | V | Tác dụng phụ qua Policy Guardian, sau `interrupt()`, có khóa idempotency? | ĐẠT | Tin cho người dân trong buổi theo mẫu và POL-002 rồi tới bộ nối ghi lại (T020, T027); phòng diễn tập từ chối khởi động khi có bộ nối thật (`backend/tests/drills/test_guard.py::test_refuses_start_on_each_real_adapter_var`, T021); sổ bộ nối từ chối bộ nối `real` ở chế độ diễn tập (T028); mỗi phần tử dòng thời gian áp dụng đúng một lần (`backend/tests/drills/test_timeline.py::test_pause_resume_seek_exactly_once`, T039) |
| CC-06 | VI | Mỗi quyết định sinh đúng một bản ghi nhật ký, chuỗi băm không đứt? | ĐẠT | Mười ba loại bản ghi `DRILL:*` chỉ trong nhật ký của phòng diễn tập (data-model.md mục 7, T123); mã cam kết nằm trong `DRILL:STARTED` trên chuỗi đã `verify`, công bố phải khớp (`backend/tests/drills/test_fault_commitment.py::test_reveal_must_match_commitment`, T078); sự kiện tiêm theo dòng thời gian sinh bản ghi của tính năng sở hữu với tác nhân `drill-script` (T036) |
| CC-07 | VII | Chạy OFFLINE, có nhãn nguồn và nhãn chế độ, số chưa đo có [Mục tiêu]? | ĐẠT | Phòng diễn tập và học phần chạy không mạng (`backend/tests/drills/test_training_modules.py::test_module_runs_offline`, T111); mọi tin kịch bản mang nguồn "kịch bản diễn tập", không ghi là kết quả của mô hình (`backend/tests/drills/test_drill_extraction.py::test_all_scripted_messages_same_source_label`, T079); dải "DIỄN TẬP" trên mọi trang (`web/e2e/drill.spec.ts` ca "drill band on every page", T026); mọi ngưỡng gắn [Mục tiêu] |
| CC-08 | VIII | Không dữ liệu cá nhân thô ra API nước ngoài hay vào nhật ký? | ĐẠT | Chỉ bí danh học viên, danh sách có dữ liệu dáng cá nhân bị từ chối (`backend/tests/drills/test_roster.py::test_roster_rejects_personal_data`, T024); lớp nhóm dễ tổn thương chỉ số đếm theo thôn đã che ô nhỏ (`backend/tests/drills/test_check_twin.py::test_vulnerable_layer_rules`, T103); gói xuất qua bộ quét dữ liệu cá nhân (T064); tin kịch bản chỉ có số trong dải tổng hợp (T037); F35 không gọi API nước ngoài |
| CC-09 | IX | Không phụ thuộc mới thuộc nhóm giấy phép bị cấm? | ĐẠT | Không thêm phụ thuộc; giấy phép từng lớp dữ liệu của bản sao số kiểm bằng `data/tools/check_twin.py` luật `T-LICENSE` (`backend/tests/drills/test_check_twin.py::test_license_and_hash_rules`, T102) |
| CC-10 | X | Không dùng mã, dữ liệu, thuật ngữ của công trình tham khảo; đã khai báo AI? | ĐẠT | Công trình tham khảo không có diễn tập trên bàn, lỗi cài hay bản sao số; mẫu kịch bản và ngân hàng cách diễn đạt do đội soạn bằng skill của dự án và có người rà (T098); khai báo ở `docs/KHAI-BAO-SU-DUNG-AI.md` (T124) |
| CC-11 | XI | Kịch bản chấp nhận có kiểm thử viết trước, đủ định nghĩa hoàn thành? | ĐẠT | Ma trận AC → kiểm thử trong `specs/035-tabletop-drills/tasks.md` phủ 34/34 AC; mỗi phase có "Kiểm thử" trước "Cài đặt"; điểm chấm khớp 100% đáp án dựng tay (`backend/tests/drills/test_scoring.py::test_score_matches_hand_answers`, T054) |
| CC-12 | XII | Chuỗi giao diện tiếng Việt có dấu; đầu vào thực địa có trong kịch bản? | ĐẠT | Dải diễn tập, màn người huấn luyện, báo cáo và câu cố định tiếng Việt có dấu (T026, T066); bộ kiểm câu chữ chuẩn hóa bỏ dấu nên bắt được cụm cấm viết có dấu, không dấu hay viết hoa (`backend/tests/drills/test_wording.py::test_blocklist_phrases_caught`, T065); mẫu D1 theo mẫu hình S1 với tin viết tắt, không dấu, địa danh cũ (T098) |

**Kiểm lại sau Phase 1**: 11/12/2026 — giữ nguyên kết luận. Thiết kế cuối giữ ba điểm: tách bằng tiến trình chứ không bằng cờ, nên một
nhánh điều kiện bị quên trong mã không thể làm tin diễn tập ra kênh thật (phòng diễn tập không nạp bộ nối thật và từ chối khởi động khi
thấy cấu hình của nó; T021, T028); lỗi cài sống ở kịch bản trích xuất dựng sẵn, nên buổi tất định, mọi bước sau chạy nguyên, và nhãn nguồn
chung "kịch bản diễn tập" vừa đúng sự thật vừa không lộ ca bị cài (T079); chấm là hàm thuần trên nhật ký, dùng mốc nhận trách nhiệm của
F24 cho cả TTO lẫn xếp loại lỗi cài, nên hai chỉ số cùng một định nghĩa "người đã quyết" và kiểm được bằng nhật ký dựng tay (T054, T080).

## Cấu trúc dự án (Project Structure)

### Tài liệu (tính năng này)

```text
specs/035-tabletop-drills/
├── spec.md
├── plan.md            # tệp này
├── research.md        # Phase 0: R-01 … R-18, câu hỏi chờ trả lời
├── data-model.md      # Phase 1: hợp đồng mới, thay đổi ở hợp đồng khác, bảng, vòng đời buổi, nhật ký, cấu hình
├── quickstart.md      # Phase 1: lệnh kiểm chứng OFFLINE, thử tay một buổi, bảng kết quả đo
├── contracts/
│   ├── drill-room.md              # khởi động ở chế độ diễn tập, bộ nối ghi lại, điểm HTTP, quyền xem báo cáo, giao diện
│   ├── drill-scenario-format.md   # thư mục biến thể, drill.json, dòng thời gian gộp, build, áp lỗi, cam kết, biến thể
│   ├── scoring.md                 # mốc, chỉ số chính, danh sách ca, xếp loại lỗi cài, câu cố định, bộ kiểm câu chữ
│   └── digital-twin.md            # thư mục, twin.json, giấy phép cho phép, luật của bộ kiểm, lớp dễ tổn thương
├── checklists/requirements.md
└── tasks.md
```

### Mã nguồn (gốc repo)

```text
backend/src/cuunan/drills/models.py       # (mới) hợp đồng của data-model.md mục 2
backend/src/cuunan/drills/app.py          # (mới) gắn router và middleware ở chế độ diễn tập
backend/src/cuunan/drills/cli.py          # (mới) cuunan-drill serve, build, variant, check-pair, check-scenario, twin
backend/src/cuunan/drills/store.py        # (mới) bảng drill_*, phiên diễn tập mới mỗi buổi
backend/src/cuunan/drills/session.py      # (mới) vòng đời buổi
backend/src/cuunan/drills/scenario.py     # (mới) đọc và kiểm thư mục biến thể
backend/src/cuunan/drills/auth.py         # (mới) danh tính theo bí danh, quyền theo vai trong buổi
backend/src/cuunan/drills/guard.py        # (mới) từ chối khởi động, tách khỏi kho nhãn
backend/src/cuunan/drills/recording.py    # (mới) RecordingAdapter
backend/src/cuunan/drills/exports.py      # (mới) nhãn diễn tập ở bước xuất
backend/src/cuunan/drills/roster.py       # (mới) danh sách học viên
backend/src/cuunan/drills/timeline.py, injects.py, callbacks.py      # (mới) dòng thời gian gộp, sự kiện tiêm, gọi lại đóng vai
backend/src/cuunan/drills/extraction.py, faults.py, build.py         # (mới) kịch bản trích xuất, lỗi cài, cam kết, dựng
backend/src/cuunan/drills/scoring.py, metrics.py, report.py, wording.py   # (mới) chấm, chỉ số mở rộng, báo cáo, bộ kiểm câu chữ
backend/src/cuunan/drills/variants.py, comparison.py                 # (mới) biến thể, bộ kiểm tương đương, phép so
backend/src/cuunan/drills/twin.py         # (mới) nạp bản sao số, dựng lớp dễ tổn thương
backend/src/cuunan/drills/api.py          # (mới) /api/drill/*
backend/src/cuunan/eval/tto.py            # (mới) hàm TTO dùng chung (F24)
backend/src/cuunan/api/main.py            # create_app theo chế độ, run_mode trong /api/meta, phát lại chỉ ở phòng diễn tập từ GĐ2
backend/src/cuunan/replay/runner.py       # dòng thời gian gộp (F04)
backend/src/cuunan/intake/channels/base.py  # thuộc tính kind của bộ nối (F05)
backend/src/cuunan/domain/enums.py        # ResultSource.DRILL (F07)
backend/src/cuunan/fusion/dedup.py        # nguồn phán đoán cùng hộ thay được (F09)
backend/src/cuunan/config.py              # CUUNAN_RUN_MODE, CUUNAN_DRILL_*
backend/pyproject.toml                    # điểm vào cuunan-drill
backend/tests/drills/                     # (mới) kiểm thử, harness, fixtures
infra/db/schema.sql                       # bảng drill_* trong cuunan_drill
infra/docker-compose.yml                  # profile drill
data/tools/check_twin.py                  # (mới) bộ kiểm bản sao số
data/drill-templates/, data/scenarios/D1-…, D2-…, D3-…   # (mới) mẫu và biến thể
data/drills/fault-presets/, data/drills/wording-blocklist.txt   # (mới)
data/twins/22276/, data/twins/TH-MN01/, data/twins/TH-DT01/     # (mới) bản sao số
docs/hoc-lieu/                            # (mới) ba học phần, mẫu văn bản đồng ý
web/src/components/design/labels.tsx      # DrillBand, nhãn nguồn "kịch bản diễn tập" (F41)
web/src/components/console/drill-band.tsx, drill-recorded.tsx   # (mới)
web/src/components/console/incident-actions.tsx   # gọi lại đóng vai (F12)
web/src/app/(console)/layout.tsx          # dải diễn tập
web/src/app/(console)/dien-tap/huan-luyen/page.tsx, bao-cao/[id]/page.tsx, so-sanh/page.tsx   # (mới)
web/e2e/drill.spec.ts                     # (mới)
```

**Quyết định cấu trúc**: một gói `drills/` vì mọi phần của F35 chỉ được nạp ở chế độ diễn tập; bản vận hành không import gói này, nên có
một ranh giới kiểm được bằng một kiểm thử (T007). Không có bàn trực, máy trạng thái hay bộ chấm thứ hai: học viên dùng bàn trực của F12,
sự vụ đi qua máy trạng thái của F01, mức khi tin đến lấy từ bộ chấm của F04, TTO từ hàm của F24. Mỗi chỗ sửa vào mã của F04, F05, F07, F09,
F12, F24, F27, F41 là một việc riêng có DoD "kiểm thử của tính năng đó vẫn xanh" (data-model.md mục 3); vai `huan_luyen` chờ chủ F26, bản
ghi `DRILL:*` chờ chủ F02, dòng "DIỄN TẬP" ở bước xuất chung chờ chủ F15, F17. Đường dẫn khớp danh mục (`docs/FEATURES.md` mục 3).

## Theo dõi độ phức tạp (Complexity Tracking)

> Chỉ điền khi có cổng VI PHẠM; mỗi cổng VI PHẠM một dòng.

| Cổng | Vi phạm | Vì sao cần | Phương án đơn giản hơn bị loại vì | Người duyệt |
|---|---|---|---|---|
| — | Không có vi phạm | — | — | — |

## Phase 0: Nghiên cứu (research.md)

- R-01 Phòng diễn tập là một tiến trình riêng; loại cờ "diễn tập" theo sự vụ, thuê bao diễn tập trong F33, bắt buộc máy riêng.
- R-02 Chỉ bộ nối giả lập và bộ nối ghi lại; từ chối khởi động khi có cấu hình thật; bản tin cảnh báo chuẩn ép `Exercise`.
- R-03 Bí danh, không tài khoản vận hành; mã đăng nhập một buổi; vai mới `huan_luyen`.
- R-04 Dòng sự kiện tiêm cùng đồng hồ với tin; năm loại, mỗi loại qua đường của tính năng sở hữu.
- R-05 Gọi lại là đóng vai với câu trả lời kịch bản.
- R-06 Kịch bản trích xuất dựng sẵn bằng bộ trích xuất thật; nguồn chung `drill`.
- R-07 Danh mục lỗi cài đóng và hậu quả dự kiến tính trước bằng chạy luồng hai lần.
- R-08 Cam kết SHA-256 có muối lúc bắt đầu, công bố sau buổi.
- R-09 Chấm là hàm thuần trên nhật ký, dùng lại TTO của F24 và bộ chấm của F04.
- R-10 Xếp loại lỗi cài tại mốc nhận trách nhiệm; bốn loại; tỷ lệ chấp nhận.
- R-11 Sổ đăng ký chỉ số mở rộng cho F29, F31, F33, F34.
- R-12 Báo cáo tất định, câu cố định, bộ kiểm câu chữ, không kiểm định thống kê.
- R-13 Biến thể tương đương từ một mẫu theo hạt giống; bộ kiểm tương đương.
- R-14 Bản kê bản sao số và danh sách giấy phép cho phép; GADM bị loại vì phi thương mại.
- R-15 Lớp nhóm dễ tổn thương: số đếm theo thôn, che ô nhỏ.
- R-16 Ba học phần, ba mẫu kịch bản; không đặt tên theo xã thật bị lũ quét.
- R-17 Học viên dùng chính bàn trực, có dải "diễn tập"; màn người huấn luyện riêng.
- R-18 Hiệu năng; không thêm phụ thuộc.
- Tám câu hỏi chờ trả lời (xã thí điểm, sổ hộ thật và ngưỡng che ô, vai `huan_luyen` của F26, bản ghi `DRILL:*` của F02, nguồn ranh giới
  xã mới, văn bản đồng ý, cố vấn nghiệp vụ, dòng "DIỄN TẬP" của F15 và F17), mỗi câu kèm giả định mặc định.
- Sau phase này không còn điểm cần làm rõ trong spec và plan.

## Phase 1: Thiết kế (data-model.md, contracts/, quickstart.md)

- **data-model.md**: hợp đồng đã có mà F35 dùng; mười sáu hợp đồng mới có validator (buổi, danh sách học viên, bản kê kịch bản, sự kiện
  tiêm, câu trả lời gọi lại, kịch bản trích xuất, lỗi cài, kết quả lỗi cài, dòng ca, báo cáo, phép so, chỉ số mở rộng, bản kê bản sao số,
  dòng lớp dễ tổn thương, học phần, tin ra đã ghi lại); mười bốn thay đổi ở hợp đồng của tính năng khác; bảy bảng của phòng diễn tập; vòng
  đời buổi; mười ba bản ghi nhật ký mới (đề nghị chủ F02 thêm vào danh mục); cấu hình và tệp dữ liệu.
- **contracts/**: `drill-room.md` (thứ tự khởi động, bộ nối ghi lại, điểm HTTP, quyền xem báo cáo, giao diện), `drill-scenario-format.md`
  (thư mục biến thể, dòng thời gian gộp, dựng kịch bản trích xuất, áp lỗi, mã cam kết, biến thể và bộ kiểm tương đương), `scoring.md`
  (mốc, chỉ số, danh sách ca, xếp loại lỗi cài, câu cố định, bộ kiểm câu chữ, bộ quét dữ liệu cá nhân, sổ đăng ký chỉ số), `digital-twin.md`
  (bản kê, giấy phép cho phép, mười một luật của bộ kiểm, dựng lớp dễ tổn thương, bản sao số của học phần).
- **quickstart.md**: lệnh từ `AGENTS.md` mục 8 để chạy kiểm thử F35 ở OFFLINE, thử tay một buổi trên một máy (khởi động phòng diễn tập,
  thử từ chối khởi động, nhập học viên, chạy buổi có sự kiện tiêm, gọi lại đóng vai, kết thúc, công bố, đọc báo cáo, so hai biến thể, kiểm
  bản sao số), và bảng kết quả đo.
