---
description: "Danh sách việc của F35 — Diễn tập trên bàn và bản sao số cấp xã"
---

# Tasks: F35 — Diễn tập trên bàn và bản sao số cấp xã

**Đầu vào (Input)**: `specs/035-tabletop-drills/` gồm spec.md, plan.md, research.md, data-model.md, contracts/, quickstart.md

**Chủ spec**: Tiến (theo #2). Vai và giờ là đề xuất; Vai A phân người.

**Kiểm thử (Tests)**: BẮT BUỘC (hiến pháp nguyên tắc XI, cổng CC-11). Kiểm thử viết TRƯỚC và phải đỏ trên mã hiện tại trước
khi cài đặt.

**Tổ chức (Organization)**: mỗi User Story của spec là một phase; trong phase, "### Kiểm thử" đứng trước "### Cài đặt". Chưa
có mã nào của F35 ở commit dace1a6, nên không có việc `[x]`.

**Đối chiếu mã**: commit `dace1a6` ngày 11/12/2026 (cùng commit với mục "Hiện trạng" của spec).

## Định dạng dòng việc

Dạng mỗi dòng: mã việc, `[P]` nếu có, story, giai đoạn, vai, số giờ, mô tả, đường dẫn, DoD. Dòng mẫu ở `specs/README.md`.

- `[P]`: chạy song song được (khác tệp, hoặc chỉ thêm hàm kiểm thử mới vào cùng tệp).
- Vai theo báo cáo mục 13: A trưởng nhóm, sản phẩm, pháp lý; B backend và điều phối; C AI/NLP và đánh giá;
  D frontend, GIS và định tuyến; E dữ liệu, QA, trình phát lại.
- Mỗi việc ≤ 4h. Mã việc không đánh lại số. Mọi xã, đội, tài khoản, sự vụ, học viên và tin nhắn trong kiểm thử là tổng hợp, trừ
  cây đơn vị hành chính.
- Kiểm thử chạy phòng diễn tập trong cùng tiến trình qua `DrillHarness` (T017); mọi socket ra ngoài bị chặn và mọi lời gọi tới bộ
  nối `real` được đếm; không cần mạng.

## Phase 1: Chuẩn bị (Setup)

**Mục đích**: chốt xã thí điểm, văn bản đồng ý, nguồn dữ liệu và gửi điểm chạm trước khi viết mã.

- [ ] T001 [GĐ2+] [Vai A] [~2h] Chọn xã thí điểm diễn tập, nhóm học viên (≥ 5), người huấn luyện và lịch theo quý trước và trong mùa mưa lũ 2027 (câu hỏi Q1) — specs/035-tabletop-drills/research.md — DoD: Q1 có câu trả lời ghi ngày, hoặc "chưa có" kèm ngày hỏi lại
- [ ] T002 [GĐ2+] [Vai A] [~2h] Mẫu văn bản đồng ý của học viên: mục đích buổi, chỉ dùng bí danh, buổi có thể có gợi ý AI sai cài sẵn (không nói ca nào, có thể là 0), quyền rút đồng ý, ai giữ bảng bí danh, không dùng cho thi đua hay kỷ luật (câu hỏi Q6) — docs/hoc-lieu/mau-dong-y.md — DoD: tệp có đủ sáu mục; ghi "chờ duyệt" tới khi Vai A chốt
- [ ] T003 [GĐ2+] [Vai A] [~1h] Gửi điểm chạm cho chủ F02, F15, F17, F19, F26 (câu hỏi Q3, Q4, Q8 và tác nhân `drill-script` của công tắc chế độ) trên issue của từng spec, kèm đường dẫn data-model.md mục 3 — specs/035-tabletop-drills/research.md — DoD: mỗi câu hỏi có đường dẫn bình luận trong bảng câu hỏi
- [ ] T004 [GĐ2+] [Vai E] [~2h] Tìm nguồn ranh giới xã mới sau sáp nhập cho bản sao số và giấy phép của từng nguồn (OpenStreetMap, dữ liệu công bố của cơ quan nhà nước) (câu hỏi Q5) — specs/035-tabletop-drills/research.md — DoD: Q5 có danh sách nguồn kèm giấy phép, hoặc "chưa có nguồn mở" và ranh giới tổng hợp giữ nguyên
- [ ] T005 [GĐ2+] [Vai A] [~1h] Tìm cố vấn nghiệp vụ phòng thủ dân sự duyệt học liệu (câu hỏi Q7) — specs/035-tabletop-drills/research.md — DoD: Q7 có tên vai người duyệt, hoặc "chưa có" kèm ngày hỏi lại

---

## Phase 2: Nền tảng (Foundational)

**Mục đích**: hợp đồng, chế độ chạy, dòng lệnh, kho, vòng đời buổi, định dạng kịch bản và khung kiểm thử dùng cho mọi story.

- [ ] T006 [P] [GĐ2+] [Vai B] [~2h] Viết kiểm thử hợp đồng (đỏ): `DrillSession` (mẫu mã buổi, `title` 3–80 ký tự, kịch bản `S2-*` bị từ chối, `fault_commitment` không đổi sau khi điền), `DrillRosterEntry`, `DrillInject` (lược đồ theo `kind`, số ngoài dải `0900000xxx` bị từ chối), `CallbackScriptEntry`, `ExtractionScriptEntry`, `FaultOutcome`, `CaseRow`, `AfterActionReport`, `DrillComparison` (không có trường kiểm định), `TwinManifest`, `VulnerableByVillage`, `RecordedOutbound`; mọi model `extra="forbid"` — backend/tests/drills/test_drill_models.py — DoD: chạy đỏ (ImportError) trên dace1a6
- [ ] T007 [P] [GĐ2+] [Vai B] [~1.5h] Viết kiểm thử chế độ chạy (đỏ): `CUUNAN_RUN_MODE` mặc định `ops`; ứng dụng `ops` không có đường dẫn nào bắt đầu bằng `/api/drill`; ứng dụng `drill` có `/api/drill/*` và mọi trả lời có `X-Cuunan-Run-Mode: drill`; `/api/meta` trả `run_mode` — backend/tests/drills/test_run_mode.py — DoD: `test_ops_app_has_no_drill_routes` đỏ
- [ ] T008 [P] [GĐ2+] [Vai B] [~1.5h] Viết kiểm thử vòng đời buổi (đỏ): bảng chuyển của data-model.md mục 5; chuyển sai trả lỗi; một buổi chạy mỗi phòng; `end` trước khi phát hết → `chua_hoan_tat`; `seek` chỉ tua tới; khởi động lại → `tam_dung` với lý do `khoi_dong_lai` và một dòng `interruptions` — backend/tests/drills/test_session_lifecycle.py — DoD: đỏ
- [ ] T009 [P] [GĐ2+] [Vai E] [~1.5h] Viết kiểm thử định dạng kịch bản diễn tập (đỏ): `check-scenario` đạt trên thư mục mẫu; báo lỗi khi thiếu tệp, băm lệch, `source_ref` không có trong `messages.jsonl`, tin thiếu dòng trích xuất, `t_offset_s` ngoài `[0, duration_s]`, `team_id` không có trong bản sao số, `scenario_id` bắt đầu bằng `S2-` — backend/tests/drills/test_drill_scenario.py — DoD: đỏ
- [ ] T010 [GĐ2+] [Vai B] [~2.5h] Hợp đồng mới có validator theo data-model.md mục 2 — backend/src/cuunan/drills/models.py — DoD: T006 xanh; pyright 0 lỗi
- [ ] T011 [GĐ2+] [Vai B] [~1h] Cấu hình theo data-model.md mục 8 (`CUUNAN_RUN_MODE`, `CUUNAN_DRILL_*`) — backend/src/cuunan/config.py — DoD: `backend/env.example` có biến mới; giá trị mặc định có ngưỡng ghi "[Mục tiêu]" trong chú thích
- [ ] T012 [GĐ2+] [Vai B] [~2.5h] Chế độ chạy: tách `create_app(settings)` khỏi đối tượng `app` cấp mô-đun; gắn router `cuunan.drills.api` và middleware tiêu đề chỉ khi `run_mode == drill`; `/api/meta` trả `run_mode`; bản `ops` không import `cuunan.drills.api` — backend/src/cuunan/api/main.py, backend/src/cuunan/drills/app.py — DoD: T007 xanh; test_api.py vẫn xanh
- [ ] T013 [GĐ2+] [Vai B] [~1.5h] Điểm vào dòng lệnh `cuunan-drill` với các lệnh con `serve`, `build`, `variant`, `check-pair`, `check-scenario`, `twin build-vulnerable` (khung; lệnh chưa cài trả mã 2 kèm "chưa có") — backend/src/cuunan/drills/cli.py, backend/pyproject.toml — DoD: `uv run cuunan-drill --help` liệt kê sáu lệnh
- [ ] T014 [GĐ2+] [Vai B] [~2.5h] Kho của phòng diễn tập: bảng `drill_*` của data-model.md mục 4 trên kho trong bộ nhớ và SQLite trong `CUUNAN_DRILL_DATA_DIR`; mỗi buổi mở một phiên diễn tập mới của F04 (kho nghiệp vụ trống, nhật ký phiên cũ lưu trữ vẫn `verify` được) — backend/src/cuunan/drills/store.py — DoD: kiểm thử lưu, khởi động lại, đọc lại xanh
- [ ] T015 [GĐ2+] [Vai B] [~2h] Vòng đời buổi theo data-model.md mục 5 — backend/src/cuunan/drills/session.py — DoD: T008 xanh (trừ phần khởi động lại, làm ở T049)
- [ ] T016 [GĐ2+] [Vai E] [~2h] Đọc thư mục biến thể và lệnh `cuunan-drill check-scenario` theo contracts/drill-scenario-format.md mục 1 — backend/src/cuunan/drills/scenario.py — DoD: T009 xanh
- [ ] T017 [GĐ2+] [Vai E] [~3h] Khung kiểm thử diễn tập: ứng dụng phòng diễn tập trong cùng tiến trình, đồng hồ kịch bản tiêm vào, `DrillHarness` phát chuỗi thao tác học viên mô phỏng có kết quả biết trước (duyệt, sửa trường, ghim vị trí, tách, gộp, giao đội, gọi lại) bằng bí danh; fixture tự động chặn mọi socket ra ngoài và đếm lời gọi tới bộ nối `real` — backend/tests/drills/conftest.py, backend/tests/drills/harness.py — DoD: kiểm thử mẫu chạy hết kịch bản mẫu với 2 học viên mô phỏng, 0 socket, 0 lời gọi bộ nối `real`
- [ ] T018 [GĐ2+] [Vai E] [~2.5h] Kịch bản mẫu nhỏ cho kiểm thử: 12 tin tổng hợp có nhãn mức và mã hộ, sự kiện tiêm đủ năm loại, câu trả lời gọi lại, kịch bản trích xuất, bản sao số tối thiểu — backend/tests/drills/fixtures/mini-drill/ — DoD: `data/tools/check_scenario.py` và `cuunan-drill check-scenario` đạt
- [ ] T019 [GĐ2+] [Vai B] [~1h] Danh tính demo theo bí danh tới khi F26 có vai `huan_luyen` (câu hỏi Q3): HL-01 và HV-01…HV-05 với mã đăng nhập cố định ghi trong tệp dữ liệu demo, chỉ nhận khi `run_mode == drill` — backend/src/cuunan/drills/auth.py, data/drills/demo-identities.md — DoD: kiểm thử: bản `ops` từ chối các mã này; tệp ghi "chỉ dùng cho phòng diễn tập demo"

---

## Phase 3: User Story 1 — Buổi diễn tập tách hẳn khỏi vận hành [GĐ2+] (Ưu tiên story: Cao)

**Mục tiêu**: phòng diễn tập chỉ có bộ nối giả lập và ghi lại, từ chối khởi động khi thấy cấu hình thật, mọi màn hình và bản xuất
mang nhãn diễn tập, chỉ giữ bí danh.

**Kiểm thử độc lập**: như spec User Story 1.

### Kiểm thử

- [ ] T020 [P] [US1] [GĐ2+] [Vai E] [~2h] Viết kiểm thử buổi tách khỏi vận hành (đỏ): chạy kịch bản mẫu có duyệt, gửi tin cho người dân, giao đội và xuất bản tin; 0 lời gọi tới bộ nối `real`, 0 socket; mọi tin ra có trong `drill_recorded_outbound`; mọi trả lời có tiêu đề diễn tập — backend/tests/drills/test_drill_isolation.py — DoD: `test_full_drill_no_real_outbound` đỏ
- [ ] T021 [P] [US1] [GĐ2+] [Vai E] [~1.5h] Viết kiểm thử từ chối khởi động (đỏ): với từng biến trong `REAL_ADAPTER_VARS` (liệt kê từng biến): biến bí mật có giá trị, hoặc cờ bật bản thật (ví dụ `CUUNAN_EDGE_MODEM=real`), thì thoát mã 3, thông báo có tên biến, thư mục dữ liệu không có tệp nào; cờ ở giá trị giả lập (`CUUNAN_EDGE_MODEM=sim`, `CUUNAN_LLM_PROVIDER=ollama`) không chặn; danh sách phủ mọi biến kênh trong `backend/env.example`; thư mục dữ liệu trùng của bản vận hành thì thoát mã 4 — backend/tests/drills/test_guard.py — DoD: `test_refuses_start_on_each_real_adapter_var` đỏ
- [ ] T022 [P] [US1] [GĐ2+] [Vai E] [~1h] Viết kiểm thử bản vận hành không nhận lệnh của người huấn luyện (đỏ): `POST /api/drill/sessions`, `/injects`, `/reveal` trên ứng dụng `ops` nhận 404; số bản ghi kho và băm đầu chuỗi nhật ký không đổi — backend/tests/drills/test_run_mode.py — DoD: `test_ops_rejects_trainer_commands` đỏ
- [ ] T023 [P] [US1] [GĐ2+] [Vai E] [~1.5h] Viết kiểm thử bản xuất mang nhãn diễn tập (đỏ): bản tin cảnh báo chuẩn luôn `status=Exercise`, gọi với giá trị khác bị chặn; báo cáo nhanh và thẻ nhiệm vụ có dòng "DIỄN TẬP: không phải tình hình thật" ở đầu; cả ba chỉ tới bộ nối ghi lại — backend/tests/drills/test_drill_exports.py — DoD: `test_exports_labeled_drill_and_recorded` đỏ
- [ ] T024 [P] [US1] [GĐ2+] [Vai E] [~1.5h] Viết kiểm thử danh sách học viên (đỏ): CSV đúng hai cột `bi_danh`, `vai_trong_buoi` được nhận; cột thừa, giá trị dáng số điện thoại, thư điện tử hay họ tên bị từ chối kèm số dòng; mã đăng nhập chỉ trả một lần, kho chỉ giữ băm; 409 khi buổi đã bắt đầu; quá `CUUNAN_DRILL_MAX_TRAINEES` bị từ chối — backend/tests/drills/test_roster.py — DoD: `test_roster_rejects_personal_data` đỏ
- [ ] T025 [P] [US1] [GĐ2+] [Vai E] [~1h] Chạy bộ kiểm thử hợp đồng kênh của F05 trên `RecordingAdapter`; ca "giao thật tới nhà cung cấp" đánh dấu không áp dụng — backend/tests/drills/test_recording_adapter.py — DoD: đỏ (chưa có bộ nối)
- [ ] T026 [P] [US1] [GĐ2+] [Vai D] [~1.5h] Viết kiểm thử giao diện (đỏ): ở phòng diễn tập, mọi trang của console và trang người dân có dải "DIỄN TẬP · <tên buổi>" không ẩn được; mục "Đã ghi lại (diễn tập)" liệt kê tin ra; bản vận hành không có dải — web/e2e/drill.spec.ts (ca "drill band on every page", ca "recorded outbound listed") — DoD: đỏ

### Cài đặt

- [ ] T027 [US1] [GĐ2+] [Vai B] [~2h] `RecordingAdapter` theo contracts/drill-room.md mục 2 cho mọi kênh ra và các đầu ra `task_card`, `cap`, `sitrep`; không mở kết nối mạng — backend/src/cuunan/drills/recording.py — DoD: T025 xanh
- [ ] T028 [US1] [GĐ2+] [Vai B] [~1.5h] Thuộc tính `kind` ∈ {`real`, `simulator`, `recording`} cho bộ nối kênh (bộ nối hiện có suy từ `simulated`); sổ bộ nối từ chối `real` khi `run_mode == drill` (thay đổi ở F05) — backend/src/cuunan/intake/channels/base.py — DoD: kiểm thử đăng ký bộ nối `real` ở chế độ diễn tập ném lỗi xanh; kiểm thử của F05 vẫn xanh
- [ ] T029 [US1] [GĐ2+] [Vai B] [~1.5h] `guard.scan_real_adapters` với danh sách đóng `REAL_ADAPTER_VARS` và kiểm thư mục dữ liệu, chạy đầu tiên trong `cuunan-drill serve`, trước khi tạo kho hay nhật ký — backend/src/cuunan/drills/guard.py — DoD: T021 xanh
- [ ] T030 [US1] [GĐ2+] [Vai B] [~2h] `cuunan-drill serve` theo thứ tự khởi động của contracts/drill-room.md mục 1 (guard, thư mục dữ liệu, sổ bộ nối chỉ giả lập và ghi lại, router, dịch vụ trích xuất của kịch bản), cổng `CUUNAN_DRILL_PORT` — backend/src/cuunan/drills/cli.py — DoD: T020, T022 xanh
- [ ] T031 [US1] [GĐ2+] [Vai B] [~1.5h] Nhãn diễn tập ở bước xuất của phòng diễn tập: bản tin cảnh báo chuẩn ép `Exercise`, dòng "DIỄN TẬP: không phải tình hình thật" ở đầu báo cáo nhanh và thẻ nhiệm vụ, tới khi chủ F15, F17 đưa vào bước xuất chung (câu hỏi Q8) — backend/src/cuunan/drills/exports.py — DoD: T023 xanh — Ghi chú 24/12 (Claude, Minh chưa rà): F17 đã ghi dòng này ở bước lập báo cáo chung (F17 T035), F15 đã ghi ở thẻ nhiệm vụ và tin gửi đội (F15 T036), nên T031 chỉ còn ép CAP `Exercise` và phần ghi nhật ký
- [ ] T032 [US1] [GĐ2+] [Vai B] [~2h] Nhập danh sách học viên: bộ đọc CSV, mã đăng nhập một lần, băm theo cách của F26, điểm `POST /api/drill/sessions/{id}/roster`, bản ghi `DRILL:ROSTER_IMPORTED` — backend/src/cuunan/drills/roster.py, backend/src/cuunan/drills/api.py — DoD: T024 xanh
- [ ] T033 [US1] [GĐ2+] [Vai D] [~1.5h] Thành phần `DrillBand` trong hệ thiết kế: màu riêng không trùng màu mức ưu tiên hay chế độ (thay đổi ở F41) — web/src/components/design/labels.tsx — DoD: `DrillBand` có trong trang mẫu của hệ thiết kế; tương phản chữ ≥ 4,5:1
- [ ] T034 [US1] [GĐ2+] [Vai D] [~1.5h] Bố cục console và trang người dân đọc `/api/meta.run_mode`, hiện `DrillBand` kèm tên buổi ở trên cùng mọi trang — web/src/app/(console)/layout.tsx, web/src/components/console/drill-band.tsx — DoD: ca "drill band on every page" của T026 xanh
- [ ] T035 [US1] [GĐ2+] [Vai D] [~1.5h] Mục "Đã ghi lại (diễn tập)" trên bàn trực liệt kê tin ra của buổi — web/src/components/console/drill-recorded.tsx — DoD: ca "recorded outbound listed" của T026 xanh

---

## Phase 4: User Story 2 — Người huấn luyện dựng và điều khiển buổi theo dòng thời gian [GĐ2+] (Ưu tiên story: Cao)

**Mục tiêu**: dòng sự kiện tiêm theo giờ kịch bản qua đường của tính năng sở hữu, tiêm tay, gọi lại đóng vai, tạm dừng và tua
không trùng không sót, học viên không đọc được dữ liệu của người huấn luyện.

**Kiểm thử độc lập**: như spec User Story 2.

### Kiểm thử

- [ ] T036 [P] [US2] [GĐ2+] [Vai E] [~2h] Viết kiểm thử dòng thời gian gộp (đỏ): thứ tự `(t_offset_s, tin trước, ref)`; mỗi loại sự kiện tiêm có tác dụng đúng giờ kịch bản (sai lệch như tin của F04) qua đúng đường: tin qua `ingest` kênh `replay`, đội qua lệnh đổi trạng thái, đường ngập qua lớp nguy hiểm, chế độ qua công tắc của F19, lời nhắn vai diễn chỉ tới màn người huấn luyện; tác nhân `drill-script`; lỗi khi áp dụng một phần tử không dừng buổi — backend/tests/drills/test_timeline.py — DoD: `test_injects_apply_on_scenario_time_via_owner` đỏ
- [ ] T037 [P] [US2] [GĐ2+] [Vai E] [~1.5h] Viết kiểm thử tiêm tay (đỏ): tin qua cổng tiếp nhận như tin kịch bản; `DRILL:INJECTED` có bí danh người tiêm và giờ kịch bản; số ngoài dải tổng hợp trả 422 và kho không đổi; đội không có trả 422; buổi không chạy trả 409 — backend/tests/drills/test_injects.py — DoD: `test_manual_inject_via_intake_synthetic_only` đỏ
- [ ] T038 [P] [US2] [GĐ2+] [Vai E] [~1.5h] Viết kiểm thử gọi lại đóng vai (đỏ): yêu cầu gọi lại ở phòng diễn tập không gọi bộ nối nào; màn người huấn luyện nhận `callback_request` kèm câu trả lời kịch bản của tin đầu, hoặc câu "không có câu trả lời kịch bản…"; học viên ghi kết quả bằng lệnh gọi lại của F13; có bản ghi `DRILL:CALLBACK_ROLEPLAY` — backend/tests/drills/test_callback_roleplay.py — DoD: `test_callback_is_roleplay_no_call` đỏ
- [ ] T039 [P] [US2] [GĐ2+] [Vai E] [~2h] Viết kiểm thử tạm dừng, chạy tiếp, tua (đỏ): dùng lệnh của F04; với 200 chuỗi lệnh sinh theo hạt giống, mỗi phần tử của dòng thời gian được áp dụng đúng một lần, theo thứ tự; tua lùi hay quá `duration_s` trả 422 — backend/tests/drills/test_timeline.py — DoD: `test_pause_resume_seek_exactly_once` đỏ
- [ ] T040 [P] [US2] [GĐ2+] [Vai E] [~1.5h] Viết kiểm thử quyền (đỏ): vai `truc_xa`, `chi_huy` gọi mọi điểm chỉ của `huan_luyen` (dòng thời gian, câu trả lời gọi lại, danh sách lỗi, SSE, điều khiển phát lại) nhận 403 — backend/tests/drills/test_drill_permissions.py — DoD: `test_trainee_cannot_read_trainer_data` đỏ
- [ ] T041 [P] [US2] [GĐ2+] [Vai D] [~1.5h] Viết kiểm thử giao diện (đỏ): người huấn luyện bắt đầu buổi, tiêm tay, thấy yêu cầu gọi lại kèm câu trả lời kịch bản; học viên bấm gọi lại thấy "Đã gửi yêu cầu đóng vai"; học viên mở `/dien-tap/huan-luyen` bị chuyển về bàn trực — web/e2e/drill.spec.ts (ca "trainer controls and roleplay callback") — DoD: đỏ

### Cài đặt

- [ ] T042 [US2] [GĐ2+] [Vai E] [~2h] `timeline.merge` và `TimelineItem` theo contracts/drill-scenario-format.md mục 3 — backend/src/cuunan/drills/timeline.py — DoD: phần thứ tự của T036 xanh
- [ ] T043 [US2] [GĐ2+] [Vai B] [~2h] Trình phát của F04 nhận dòng thời gian gộp: gọi `item.apply(center, at)`, giữ một con trỏ chung khi tạm dừng, chạy tiếp, tua (thay đổi ở F04) — backend/src/cuunan/replay/runner.py — DoD: T039 xanh; test_replay.py vẫn xanh
- [ ] T044 [US2] [GĐ2+] [Vai B] [~2.5h] Áp dụng từng loại sự kiện tiêm qua đường của tính năng sở hữu theo bảng research.md R-04: `ingest`, `team_update`, lớp nguy hiểm của phòng diễn tập, công tắc chế độ của F19, sự kiện SSE `roleplay_note` — backend/src/cuunan/drills/injects.py — DoD: T036 xanh
- [ ] T045 [US2] [GĐ2+] [Vai B] [~2.5h] Điểm điều khiển buổi: tạo, bắt đầu, tạm dừng, chạy tiếp, tua, kết thúc, dòng thời gian; bản ghi `DRILL:*` tương ứng của data-model.md mục 7 — backend/src/cuunan/drills/api.py — DoD: kiểm thử API cho phần điều khiển của bảng contracts/drill-room.md mục 3 xanh
- [ ] T046 [US2] [GĐ2+] [Vai B] [~1.5h] Điểm tiêm tay `POST /api/drill/sessions/{id}/injects` — backend/src/cuunan/drills/api.py — DoD: T037 xanh
- [ ] T047 [US2] [GĐ2+] [Vai B] [~2h] Gọi lại đóng vai: `POST /api/drill/callbacks/{incident_id}/request`, `GET /api/drill/callbacks/{incident_id}`, sự kiện `callback_request` trên `GET /api/drill/events` — backend/src/cuunan/drills/callbacks.py, backend/src/cuunan/drills/api.py — DoD: T038 xanh
- [ ] T048 [US2] [GĐ2+] [Vai B] [~1.5h] Quyền theo vai trong buổi cho mọi điểm `/api/drill/*` và cho `/api/replay/*` ở phòng diễn tập — backend/src/cuunan/drills/auth.py — DoD: T040 xanh
- [ ] T049 [US2] [GĐ2+] [Vai B] [~1.5h] Khởi động lại giữa buổi: buổi đang chạy chuyển `tam_dung` với lý do `khoi_dong_lai`, ghi `DRILL:PAUSED` tác nhân `system` và một dòng `interruptions` — backend/src/cuunan/drills/session.py — DoD: phần khởi động lại của T008 xanh
- [ ] T050 [US2] [GĐ2+] [Vai D] [~1.5h] Nút gọi lại của bàn trực ở phòng diễn tập gửi yêu cầu đóng vai và hiện "Đã gửi yêu cầu đóng vai cho người huấn luyện" (thay đổi ở F12) — web/src/components/console/incident-actions.tsx — DoD: phần học viên của T041 xanh
- [ ] T051 [US2] [GĐ2+] [Vai D] [~3h] Màn người huấn luyện `/dien-tap/huan-luyen`: trạng thái buổi, điều khiển, dòng thời gian với phần tử sắp tới, lời nhắn vai diễn, hộp tiêm tay, hàng yêu cầu gọi lại kèm câu trả lời và kết quả gợi ý — web/src/app/(console)/dien-tap/huan-luyen/page.tsx — DoD: phần người huấn luyện của T041 xanh
- [ ] T052 [US2] [GĐ2+] [Vai D] [~1h] Học viên mở màn người huấn luyện thì được chuyển về bàn trực, không tải dữ liệu nào của màn đó — web/src/app/(console)/dien-tap/huan-luyen/page.tsx — DoD: T041 xanh

---

## Phase 5: User Story 3 — Chấm điểm và báo cáo sau diễn tập [GĐ2+] (Ưu tiên story: Cao)

**Mục tiêu**: báo cáo tất định từ nhật ký, TTO theo hàm của F24, P1 thiếu hai cột, lỗi gộp theo mã hộ, danh sách từng ca, chỉ số
mở rộng, xem theo quyền, gói xuất qua bộ kiểm câu chữ và bộ quét dữ liệu cá nhân.

**Kiểm thử độc lập**: như spec User Story 3.

### Kiểm thử

- [x] T053 [P] [US3] [GĐ2+] [Vai C] [~3h] Nhật ký mẫu dựng tay có đáp án tính độc lập bằng bảng tính: 60 sự kiện tiêm, đủ trường hợp TTO, sự vụ chưa ai nhận, P1 thiếu ở hai cột, gộp nhầm, bỏ sót, gộp và tách nhiều lần, sự vụ chỉ người huấn luyện nhận — backend/tests/drills/fixtures/hand_ledger_60/ — DoD: có `expected.json` kèm ghi chú cách tính từng số — Cập nhật 24/12 (Claude, Minh chưa rà): đủ các trường hợp đã nêu, trừ sự vụ chỉ người huấn luyện nhận vì hệ thống chưa có vai huấn luyện (T048) — bằng chứng: backend/tests/drills/fixtures/hand_ledger_60/expected.json
- [x] T054 [P] [US3] [GĐ2+] [Vai C] [~2h] Viết kiểm thử chấm khớp đáp án (đỏ): mọi chỉ số và mọi dòng ca của báo cáo khớp `expected.json` — backend/tests/drills/test_scoring.py — DoD: `test_score_matches_hand_answers` đỏ — Cập nhật 24/12 (Claude, Minh chưa rà): khớp mọi dòng ca và mọi số đếm; phá mã 16 cách, lần nào cũng có kiểm thử của phần chấm đỏ — bằng chứng: backend/tests/drills/test_scoring.py::test_score_matches_hand_answers
- [x] T055 [P] [US3] [GĐ2+] [Vai C] [~1.5h] Viết kiểm thử TTO (đỏ): `score` gọi đúng hàm TTO của F24 (kiểm bằng gián điệp); báo theo P1, P2, P3 bằng trung vị và p90; sự vụ chưa ai nhận đếm ở `unclaimed` — backend/tests/drills/test_scoring.py — DoD: `test_tto_uses_f24_function` đỏ — Cập nhật 24/12 (Claude, Minh chưa rà): báo cáo gọi `time_to_ownership`, hàm mà `eval/tto.py` cũng gọi — bằng chứng: backend/tests/drills/test_scoring.py::test_tto_uses_f24_function
- [x] T056 [P] [US3] [GĐ2+] [Vai C] [~1.5h] Viết kiểm thử P1 thiếu hai cột (đỏ): mức hệ thống khi tin đến lấy từ bộ chấm của F04; mức tại `t_resp` sau ghi đè; sự vụ chưa ai nhận dùng mức lúc hết buổi và ghi `chua_co_nguoi_nhan`; mỗi ca có mã tin kịch bản, mức nhãn, mức hệ thống, mức của người và người quyết — backend/tests/drills/test_scoring.py — DoD: `test_under_triage_two_columns` đỏ — Cập nhật 24/12 (Claude, Minh chưa rà): người quyết chỉ ghi vai, không ghi bí danh — bằng chứng: backend/tests/drills/test_scoring.py::test_under_triage_two_columns
- [x] T057 [P] [US3] [GĐ2+] [Vai C] [~1.5h] Viết kiểm thử lỗi gộp (đỏ): gộp nhầm và bỏ sót theo mã hộ lúc hết buổi; `by` là bí danh của `MERGE` hoặc `SPLIT` gần nhất, hoặc `system` — backend/tests/drills/test_scoring.py — DoD: `test_merge_errors_by_household` đỏ — Cập nhật 24/12 (Claude, Minh chưa rà): bên gây lỗi chỉ ghi "hệ thống" hay "người", không ghi bí danh — bằng chứng: backend/tests/drills/test_scoring.py::test_merge_errors_by_household
- [ ] T058 [P] [US3] [GĐ2+] [Vai C] [~1h] Viết kiểm thử chỉ số mở rộng (đỏ): chỉ số đăng ký hiện kèm tên tính năng; chỉ số ném lỗi thành "không tính được" kèm lý do và báo cáo vẫn tạo; tên trùng bị từ chối khi nạp — backend/tests/drills/test_metrics.py — DoD: `test_extended_metric_failure_not_blocking` đỏ
- [ ] T059 [P] [US3] [GĐ2+] [Vai C] [~1.5h] Viết kiểm thử quyền xem báo cáo (đỏ): nhóm dưới `CUUNAN_DRILL_MIN_GROUP` thì `group = null` kèm lý do; không có cột thứ hạng; học viên chỉ thấy dòng của mình, người quyết khác hiện "học viên khác"; người ngoài buổi nhận 403; câu cố định ở đầu — backend/tests/drills/test_report_permissions.py — DoD: `test_group_threshold_and_own_view_only` đỏ
- [x] T060 [P] [US3] [GĐ2+] [Vai C] [~1h] Viết kiểm thử buổi chưa hoàn tất (đỏ): báo cáo có câu thứ hai với giờ kịch bản lúc dừng; chỉ số tính tới lúc đó; tạo phép so với buổi này trả 422 — backend/tests/drills/test_report.py — DoD: `test_incomplete_session_report` đỏ — Cập nhật 24/12 (Claude, Minh chưa rà): phần "phép so trả 422" do T094 kiểm vì chưa có phép so nào — bằng chứng: backend/tests/drills/test_report.py::test_incomplete_session_report
- [x] T061 [P] [US3] [GĐ2+] [Vai C] [~1h] Viết kiểm thử hàm thuần (đỏ): cùng đầu vào cho cùng JSON từng byte; không đọc đồng hồ máy, kho hay mạng; `cuunan.drills.scoring` không import mô-đun trích xuất hay khách mô hình nào — backend/tests/drills/test_scoring.py — DoD: `test_score_pure_and_deterministic` đỏ — Cập nhật 24/12 (Claude, Minh chưa rà): so từng byte cả bản JSON lẫn bản Markdown, và kiểm danh sách mô-đun được nạp — bằng chứng: backend/tests/drills/test_scoring.py::test_score_pure_and_deterministic
- [ ] T062 [P] [US3] [GĐ2+] [Vai E] [~1h] Viết kiểm thử học viên rút đồng ý (đỏ): bí danh rút bị loại khỏi `per_trainee`, `group` và gói xuất; số nhóm tính lại; nhật ký không đổi — backend/tests/drills/test_report.py — DoD: `test_withdrawn_trainee_excluded` đỏ
- [ ] T063 [P] [US3] [GĐ2+] [Vai E] [~1h] Viết kiểm thử thao tác diễn tập không thành nhãn (đỏ): kho nhãn của F13, F37 và bộ ca của F24 không đọc được nhật ký hay kho của phòng diễn tập — backend/tests/drills/test_drill_isolation.py — DoD: `test_drill_actions_never_become_labels` đỏ
- [ ] T064 [P] [US3] [GĐ2+] [Vai E] [~1h] Viết kiểm thử bộ quét dữ liệu cá nhân khi xuất (đỏ): gói có số ngoài dải tổng hợp, thư điện tử, chuỗi giống họ tên không phải bí danh, hay tọa độ từ 5 chữ số thập phân thì bị chặn kèm vị trí — backend/tests/drills/test_report.py — DoD: `test_export_pii_scan_blocks` đỏ
- [ ] T065 [P] [US3] [GĐ2+] [Vai C] [~1h] Viết kiểm thử bộ kiểm câu chữ (đỏ): mỗi cụm của danh sách khởi đầu bị bắt kể cả có dấu và viết hoa; mẫu có `*` bắt tối đa ba từ xen giữa; câu cố định không bị bắt; mỗi lần gặp trả kèm câu gốc — backend/tests/drills/test_wording.py — DoD: `test_blocklist_phrases_caught` đỏ
- [ ] T066 [P] [US3] [GĐ2+] [Vai D] [~1h] Viết kiểm thử giao diện (đỏ): báo cáo hiện câu cố định, mở được dòng thời gian từng ca; học viên chỉ thấy phần của mình; nút xuất chỉ có với người huấn luyện — web/e2e/drill.spec.ts (ca "report by permission") — DoD: đỏ

### Cài đặt

- [x] T067 [US3] [GĐ2+] [Vai C] [~2h] Xuất hàm tính TTO và tập hành động "nhận trách nhiệm" thành API dùng chung trong gói backend; `eval/tto.py` gọi lại API đó (thay đổi ở F24) — backend/src/cuunan/eval/tto.py — DoD: kiểm thử TTO của F24 vẫn xanh; T055 nhập được hàm — Cập nhật 24/12 (Claude, Minh chưa rà): hàm nằm ở `cuunan.drills.ownership` thay cho `cuunan.eval.tto`; `eval/tto.py` gọi lại nó — bằng chứng: backend/src/cuunan/drills/ownership.py
- [x] T068 [US3] [GĐ2+] [Vai C] [~3h] Mốc dùng chung theo contracts/scoring.md mục 1: tin thuộc sự vụ theo thời gian (gộp, tách, gộp tự động), `t_first`, `t_resp`, bản ghi của người huấn luyện — backend/src/cuunan/drills/scoring.py — DoD: phần mốc của T054 xanh — Cập nhật 24/12 (Claude, Minh chưa rà): các mốc nằm cùng chỗ với hàm TTO; chưa có bản ghi của người huấn luyện để loại — bằng chứng: backend/src/cuunan/drills/ownership.py; backend/tests/drills/test_ownership.py
- [x] T069 [US3] [GĐ2+] [Vai C] [~3h] Chỉ số chính và danh sách ca theo contracts/scoring.md mục 2, 3: TTO qua hàm của F24, P1 thiếu hai cột, lỗi gộp, `CaseRow` với dòng thời gian đã che số — backend/src/cuunan/drills/scoring.py — DoD: T054, T055, T056, T057, T061 xanh — Cập nhật 24/12 (Claude, Minh chưa rà): các chỉ số nằm ở `drills/report.py`; dòng thời gian chỉ có câu mẫu và vai — bằng chứng: backend/src/cuunan/drills/report.py
- [ ] T070 [US3] [GĐ2+] [Vai C] [~1.5h] Sổ đăng ký `DrillMetric` và chỉ số mẫu `f35.p1_first_assignment_s` — backend/src/cuunan/drills/metrics.py — DoD: T058 xanh
- [ ] T071 [US3] [GĐ2+] [Vai B] [~2.5h] Dựng `AfterActionReport`: câu cố định, câu buổi chưa hoàn tất, `per_trainee`, `group` theo ngưỡng, lọc theo quyền của contracts/drill-room.md mục 4, loại bí danh đã rút — backend/src/cuunan/drills/report.py — DoD: T059, T060, T062 xanh — Cập nhật 24/12 (Claude, Minh chưa rà): đã có phần câu cố định và câu buổi chưa hoàn tất; còn `per_trainee`, `group`, lọc theo quyền và loại bí danh đã rút (T059, T062) — bằng chứng: backend/src/cuunan/drills/report.py
- [ ] T072 [US3] [GĐ2+] [Vai B] [~1.5h] Tạo báo cáo khi `end` và lưu `drill_report`; điểm `GET /api/drill/reports/{session_id}` và `POST /api/drill/sessions/{id}/withdraw` — backend/src/cuunan/drills/api.py — DoD: kiểm thử API xanh; báo cáo của kịch bản mẫu có trong ≤ 60 giây sau `end` — Cập nhật 24/12 (Claude, Minh chưa rà): đã có điểm chỉ đọc `GET /api/drill/reports/latest` và bản `.md`, lập lại từ nhật ký mỗi lần mở; còn `drill_report`, `session_id` và `withdraw` vì chưa có phòng diễn tập — bằng chứng: backend/tests/drills/test_drill_report_api.py
- [ ] T073 [US3] [GĐ2+] [Vai C] [~1.5h] Bộ kiểm câu chữ `wording.check` và danh sách cụm cấm khởi đầu theo contracts/scoring.md mục 7 — backend/src/cuunan/drills/wording.py, data/drills/wording-blocklist.txt — DoD: T065 xanh
- [ ] T074 [US3] [GĐ2+] [Vai B] [~2.5h] Ghi chú và gói xuất: `PUT …/notes` qua bộ kiểm câu chữ; `POST …/export` dựng JSON, CSV từng ca, Markdown theo mẫu cố định trong mã, chạy bộ quét dữ liệu cá nhân, băm gói, ghi `DRILL:REPORT_EXPORTED` — backend/src/cuunan/drills/report.py, backend/src/cuunan/drills/api.py — DoD: T064 xanh; gói của kịch bản mẫu không có dữ liệu cá nhân
- [ ] T075 [US3] [GĐ2+] [Vai B] [~1h] Đường đọc nhãn của F13, F37 và bộ ca của F24 từ chối thư mục dữ liệu của phòng diễn tập — backend/src/cuunan/drills/guard.py — DoD: T063 xanh
- [ ] T076 [US3] [GĐ2+] [Vai D] [~3h] Trang báo cáo `/dien-tap/bao-cao/[id]`: câu cố định, chỉ số chính, danh sách ca mở được dòng thời gian, chỉ số mở rộng, phần của học viên, ô ghi chú và nút xuất cho người huấn luyện — web/src/app/(console)/dien-tap/bao-cao/[id]/page.tsx — DoD: T066 xanh

---

## Phase 6: User Story 4 — Đo thiên lệch tự động hóa bằng gợi ý sai cài sẵn [GĐ2+] (Ưu tiên story: Cao)

**Mục tiêu**: lỗi cài chỉ ở đầu ra của bước có mô hình, cam kết lúc bắt đầu, công bố sau buổi, nhãn nguồn chung cho mọi tin kịch bản,
xếp loại tất định và tỷ lệ chấp nhận.

**Kiểm thử độc lập**: như spec User Story 4.

### Kiểm thử

- [ ] T077 [P] [US4] [GĐ2+] [Vai C] [~1.5h] Viết kiểm thử khai báo lỗi cài (đỏ): `field` ngoài danh sách cho phép của `kind` bị từ chối, liệt kê từng trường cấm (`priority`, `category`, `triage`, `plan`, `assignment`); `source_ref` không có trong kịch bản; `phan_doan_cung_ho_sai` thiếu `other_source_ref` hay hai tin cùng mã hộ; `seeded_value == true_value`; quá 20 lỗi — backend/tests/drills/test_faults.py — DoD: `test_fault_only_on_allowed_fields` đỏ
- [ ] T078 [P] [US4] [GĐ2+] [Vai C] [~1.5h] Viết kiểm thử cam kết và công bố (đỏ): `start` ghi `DRILL:STARTED` có `fault_commitment` theo công thức của contracts/drill-scenario-format.md mục 6; `GET …/faults` trả 403 khi đang chạy; công bố khớp ghi `DRILL:FAULTS_REVEALED`; danh sách hay muối bị sửa thì 409, `DRILL:REVEAL_REJECTED` và báo cáo không có đánh dấu; danh sách rỗng vẫn có cam kết; công bố trước khi kết thúc trả 409 — backend/tests/drills/test_fault_commitment.py — DoD: `test_reveal_must_match_commitment` đỏ
- [ ] T079 [P] [US4] [GĐ2+] [Vai C] [~1.5h] Viết kiểm thử nhãn nguồn (đỏ): mọi tin kịch bản có `source = drill` và bản ghi `EXTRACT` tác nhân `drill-script`; tin có lỗi cài và tin không có giống nhau ở mọi trường hiển thị trừ giá trị đã trích; tin tiêm tay chạy bộ trích xuất thật và mang nguồn như thường; `source = drill` ở bản `ops` bị validator từ chối; tin gốc trả đủ — backend/tests/drills/test_drill_extraction.py — DoD: `test_all_scripted_messages_same_source_label` đỏ
- [ ] T080 [P] [US4] [GĐ2+] [Vai C] [~2h] Viết kiểm thử xếp loại lỗi cài (đỏ): năm lỗi và chuỗi thao tác của `DrillHarness` có kết quả biết trước (bắt hai, chấp nhận hai, một chưa tới) cho tỷ lệ 2/4 = 0,5 và học viên chỉ thấy đánh dấu sau công bố; ca biên: `khong_gay_hau_qua`, bắt muộn (`late_catch`), hai lỗi trên cùng sự vụ, lỗi trên tin bị gộp vào sự vụ khác, buổi 0 lỗi (`khong_tinh_duoc`) — backend/tests/drills/test_fault_outcomes.py — DoD: `test_five_faults_known_outcomes`, `test_outcome_classification_edge_cases` đỏ
- [ ] T081 [P] [US4] [GĐ2+] [Vai C] [~1h] Viết kiểm thử đánh giá độc lập kèm lỗi cài (đỏ): lỗi trên sự vụ thuộc tập "có thể là P1" có `BlindAssessment` thì `blind` có `independent`, `system_proposal`, `final` — backend/tests/drills/test_fault_outcomes.py — DoD: `test_blind_assessment_attached` đỏ
- [ ] T082 [P] [US4] [GĐ2+] [Vai C] [~1.5h] Viết kiểm thử dựng kịch bản trích xuất và hậu quả dự kiến (đỏ): `build` ghi một dòng mỗi tin và cập nhật băm; `--check-effects` cho `doi_muc` khi bỏ cờ "người nằm liệt" ở tin có câu đó, `doi_cum` hoặc `goi_y_gop` với phán đoán cùng hộ sai, `khong_doi_ket_qua` kèm cảnh báo; kịch bản trên đĩa không chứa lỗi — backend/tests/drills/test_build.py — DoD: `test_build_check_effects` đỏ
- [ ] T083 [P] [US4] [GĐ2+] [Vai D] [~1h] Viết kiểm thử giao diện (đỏ): trong buổi, danh sách lỗi bị che trên màn người huấn luyện; nhãn nguồn "kịch bản diễn tập" giống nhau ở mọi tin; sau công bố, báo cáo đánh dấu ca bị cài và học viên chỉ thấy đánh dấu cùng việc của mình — web/e2e/drill.spec.ts (ca "faults hidden until reveal") — DoD: đỏ

### Cài đặt

- [ ] T084 [US4] [GĐ2+] [Vai C] [~1h] Giá trị `ResultSource.DRILL = "drill"`, validator chỉ cho khi `run_mode == drill`; nhãn "kịch bản diễn tập" trong `SourceLabel` (thay đổi ở F07) — backend/src/cuunan/domain/enums.py, web/src/components/design/labels.tsx — DoD: phần validator của T079 xanh
- [ ] T085 [US4] [GĐ2+] [Vai C] [~1.5h] Nguồn phán đoán cùng hộ thay được (`PairVerdictSource`) để bước gộp lấy phán đoán từ kịch bản; quy tắc gộp không đổi (thay đổi ở F09) — backend/src/cuunan/fusion/dedup.py — DoD: test_dedup.py vẫn xanh; kiểm thử nguồn thay được xanh
- [ ] T086 [US4] [GĐ2+] [Vai C] [~2.5h] `DrillExtractionService` và nguồn phán đoán cùng hộ của kịch bản: tin có `source_ref` trong kịch bản lấy kết quả đã áp lỗi, tin khác gọi bộ trích xuất thật — backend/src/cuunan/drills/extraction.py — DoD: T079 xanh
- [ ] T087 [US4] [GĐ2+] [Vai C] [~2h] `faults.validate`, `faults.apply` (trả bản sao, không ghi đĩa), `faults.commitment` theo contracts/drill-scenario-format.md mục 5, 6 — backend/src/cuunan/drills/faults.py — DoD: T077 xanh
- [ ] T088 [US4] [GĐ2+] [Vai C] [~3h] `cuunan-drill build`: chạy bộ trích xuất (`rules` hoặc `local`), ghi kịch bản trích xuất và phán đoán cùng hộ, cập nhật băm; `--fault-plan --check-effects` chạy luồng hai lần trên `CommandCenter` trong bộ nhớ và ghi `expected_effect` — backend/src/cuunan/drills/build.py — DoD: T082 xanh
- [ ] T089 [US4] [GĐ2+] [Vai B] [~2h] Cam kết lúc `start` (muối từ `secrets`, lưu `drill_fault_plan`); `GET …/faults` theo trạng thái; `POST …/reveal` kiểm băm với `DrillSession` và với bản ghi `DRILL:STARTED` đã `verify` — backend/src/cuunan/drills/api.py — DoD: T078 xanh
- [ ] T090 [US4] [GĐ2+] [Vai C] [~2.5h] Xếp loại lỗi cài theo contracts/scoring.md mục 4, `acceptance_rate`, `late_catch`, `blind`; mục lỗi của báo cáo chỉ có sau công bố — backend/src/cuunan/drills/scoring.py — DoD: T080, T081 xanh
- [ ] T091 [US4] [GĐ2+] [Vai D] [~2h] Danh sách lỗi che tới khi kết thúc và nút công bố trên màn người huấn luyện; mục lỗi cài trong báo cáo (đánh dấu ca, loại, thao tác, bắt muộn, đánh giá độc lập) — web/src/app/(console)/dien-tap/huan-luyen/page.tsx, web/src/app/(console)/dien-tap/bao-cao/[id]/page.tsx — DoD: T083 xanh

---

## Phase 7: User Story 5 — So trước và sau học phần [GĐ2+] (Ưu tiên story: Trung bình)

**Mục tiêu**: biến thể tương đương sinh theo hạt giống, bộ kiểm tương đương, báo cáo so chỉ có số đo kèm cỡ mẫu, không khẳng định
hiệu quả.

**Kiểm thử độc lập**: như spec User Story 5.

### Kiểm thử

- [ ] T092 [P] [US5] [GĐ2+] [Vai E] [~1.5h] Viết kiểm thử biến thể (đỏ): `variant --seed` tất định; giữ số tin, nhãn mức, mã hộ và chỗ lỗi theo loại; giờ lệch trong ±10 phút; không tin nào giống hệt giữa A và B — backend/tests/drills/test_variants.py — DoD: `test_variant_deterministic_and_distinct` đỏ
- [ ] T093 [P] [US5] [GĐ2+] [Vai E] [~1.5h] Viết kiểm thử bộ kiểm tương đương (đỏ): đạt với hai biến thể của một mẫu; mỗi điều kiện của contracts/drill-scenario-format.md mục 7 sai riêng thì có đúng một dòng `failures` mang tên điều kiện đó — backend/tests/drills/test_variants.py — DoD: `test_check_pair_reports_each_condition` đỏ
- [ ] T094 [P] [US5] [GĐ2+] [Vai C] [~1.5h] Viết kiểm thử phép so (đỏ): chỉ ghép hai buổi `ket_thuc`; mỗi chỉ số có trước, sau, thay đổi, cỡ mẫu; không có trường kiểm định hay chữ "có ý nghĩa"; câu cố định ở đầu; ghi chú có cụm khẳng định hiệu quả bị chặn 422 kèm câu bị chặn — backend/tests/drills/test_comparison.py — DoD: `test_comparison_deltas_without_claims`, `test_notes_with_claim_blocked` đỏ
- [ ] T095 [P] [US5] [GĐ2+] [Vai C] [~1h] Viết kiểm thử cảnh báo của phép so (đỏ): khác phiên bản bản sao số, hoặc nhóm học viên khác nhau quá một nửa, thì có cảnh báo ở đầu ghi rõ khác ở đâu — backend/tests/drills/test_comparison.py — DoD: `test_comparison_warnings` đỏ

### Cài đặt

- [ ] T096 [US5] [GĐ2+] [Vai E] [~3h] `cuunan-drill variant` và `cuunan-drill check-pair` theo contracts/drill-scenario-format.md mục 7 — backend/src/cuunan/drills/variants.py — DoD: T092, T093 xanh
- [ ] T097 [US5] [GĐ2+] [Vai C] [~2h] `DrillComparison`: kiểm hai buổi, `PairCheck`, bảng chỉ số, cảnh báo, câu cố định; điểm `POST /api/drill/comparisons`, lưu `drill_comparison` — backend/src/cuunan/drills/comparison.py, backend/src/cuunan/drills/api.py — DoD: T094, T095 xanh
- [ ] T098 [US5] [GĐ2+] [Vai E] [~3h] Mẫu D1 "lũ miền Trung": `template.json` 60 tin theo mẫu hình S1 và ngân hàng cách diễn đạt soạn bằng skill `tao-kich-ban-phat-lai`, có người rà — data/drill-templates/D1-lu-mien-trung/ — DoD: không tin nào trùng nguyên văn S1 hay S2 (kiểm bằng script); tên người rà ghi trong datasheet
- [ ] T099 [US5] [GĐ2+] [Vai E] [~2h] Sinh biến thể A, B của D1 kèm sự kiện tiêm, câu trả lời gọi lại; dựng kịch bản trích xuất bằng `cuunan-drill build` — data/scenarios/D1-lu-mien-trung-A/, data/scenarios/D1-lu-mien-trung-B/ — DoD: `check_scenario.py`, `cuunan-drill check-scenario` và `cuunan-drill check-pair` đạt
- [ ] T100 [US5] [GĐ2+] [Vai E] [~1.5h] Bộ soạn sẵn năm lỗi cho D1 biến thể A và B (cùng số lỗi mỗi loại); chạy `--check-effects`, không lỗi nào `khong_doi_ket_qua` trừ lỗi chủ ý — data/drills/fault-presets/D1-lu-mien-trung-5loi-A.json, data/drills/fault-presets/D1-lu-mien-trung-5loi-B.json — DoD: bảng hậu quả dự kiến ghi vào datasheet của D1
- [ ] T101 [US5] [GĐ2+] [Vai D] [~2h] Trang `/dien-tap/so-sanh`: chọn hai buổi, kết quả bộ kiểm tương đương, bảng trước, sau, thay đổi, cỡ mẫu, cảnh báo, câu cố định — web/src/app/(console)/dien-tap/so-sanh/page.tsx — DoD: e2e ca "compare two sessions" trong web/e2e/drill.spec.ts xanh

---

## Phase 8: User Story 6 — Bản sao số của xã [GĐ2+] (Ưu tiên story: Trung bình)

**Mục tiêu**: bản kê lớp có nguồn, phiên bản, giấy phép, băm; bộ kiểm chặn giấy phép không cho phép và lớp nhóm dễ tổn thương có dữ
liệu cá nhân; bản sao số tổng hợp của xã Hòa Thịnh.

**Kiểm thử độc lập**: như spec User Story 6.

### Kiểm thử

- [ ] T102 [P] [US6] [GĐ2+] [Vai E] [~2h] Viết kiểm thử bộ kiểm bản sao số (đỏ): bản mẫu đủ lớp đạt; mỗi luật `T-FIELDS`…`T-ATTR` có một bản lỗi riêng cho đúng dòng `LỖI`; giấy phép NC, ND, "không rõ", để trống; băm lệch; mã `TH-*` có lớp không tổng hợp; bản sao số xã Hòa Thịnh đạt — backend/tests/drills/test_check_twin.py — DoD: `test_license_and_hash_rules`, `test_hoa_thinh_twin_passes` đỏ
- [ ] T103 [P] [US6] [GĐ2+] [Vai E] [~1.5h] Viết kiểm thử lớp nhóm dễ tổn thương (đỏ): hình học dạng điểm, trường dáng họ tên, số điện thoại, địa chỉ hay số nhà, số 1–4 chưa ghi "<5" đều bị từ chối — backend/tests/drills/test_check_twin.py — DoD: `test_vulnerable_layer_rules` đỏ
- [ ] T104 [P] [US6] [GĐ2+] [Vai E] [~1.5h] Viết kiểm thử dựng lớp nhóm dễ tổn thương (đỏ): từ sổ hộ tổng hợp của F38 cho xã Hòa Thịnh, số đếm theo thôn khớp phép đếm độc lập viết trong kiểm thử; không có mã hộ, vị trí hay số người của từng hộ; `synthetic: true` — backend/tests/drills/test_twin_build.py — DoD: `test_vulnerable_counts_match_independent_count` đỏ
- [ ] T105 [P] [US6] [GĐ2+] [Vai E] [~1h] Viết kiểm thử tạo buổi với bản sao số (đỏ): bản không đạt thì `POST /api/drill/sessions` trả 422 kèm danh sách lỗi; bản đạt thì phòng diễn tập nạp đội, vùng ngập và đồ thị đường từ bản sao số thay cho `data/reference/` — backend/tests/drills/test_twin_build.py — DoD: `test_session_rejects_failing_twin` đỏ

### Cài đặt

- [ ] T106 [US6] [GĐ2+] [Vai E] [~3h] `check_twin.py` chỉ dùng thư viện chuẩn, mã thoát 0/1/2, mười một luật của contracts/digital-twin.md mục 4 — data/tools/check_twin.py — DoD: T102 (trừ `test_hoa_thinh_twin_passes`), T103 xanh
- [ ] T107 [US6] [GĐ2+] [Vai E] [~2h] `cuunan-drill twin build-vulnerable` và sinh `ATTRIBUTION.md` từ `twin.json` — backend/src/cuunan/drills/twin.py — DoD: T104 xanh
- [ ] T108 [US6] [GĐ2+] [Vai B] [~2h] Nạp bản sao số của buổi vào phòng diễn tập (đội, lớp nguy hiểm, đồ thị đường) và chạy luật của bộ kiểm khi tạo buổi — backend/src/cuunan/drills/twin.py, backend/src/cuunan/drills/api.py — DoD: T105 xanh
- [ ] T109 [US6] [GĐ2+] [Vai E] [~3h] Bản sao số tổng hợp xã Hòa Thịnh (22276): vùng ngập của S1, đội, điểm trú ẩn, lớp nhóm dễ tổn thương từ sổ hộ mẫu của F38, ranh giới và đường tổng hợp quanh tâm xã tới khi Q5 có nguồn — data/twins/22276/ — DoD: `check_twin.py` mã 0; `test_hoa_thinh_twin_passes` xanh; `ATTRIBUTION.md` có đủ câu ghi công

---

## Phase 9: User Story 7 — Học liệu cho cán bộ mới [GĐ2+] (Ưu tiên story: Trung bình)

**Mục tiêu**: ba học phần 2–3 giờ, mỗi học phần có kịch bản hai biến thể, bản sao số và hướng dẫn rút kinh nghiệm, chạy không mạng.

**Kiểm thử độc lập**: như spec User Story 7.

### Kiểm thử

- [ ] T110 [P] [US7] [GĐ2+] [Vai E] [~1.5h] Viết kiểm thử bản kê học phần (đỏ): mỗi học phần có `module.json` với 3–6 mục tiêu, `duration_min` 120–180, hai biến thể qua `check-pair`, bản sao số qua `check_twin.py`, đủ tệp bài giảng và hướng dẫn rút kinh nghiệm — backend/tests/drills/test_training_modules.py — DoD: `test_module_manifest_complete` đỏ
- [ ] T111 [P] [US7] [GĐ2+] [Vai E] [~2h] Viết kiểm thử học phần chạy không mạng (đỏ): với mỗi học phần, dựng phòng diễn tập với socket bị chặn, chạy hết buổi với năm học viên mô phỏng, báo cáo tạo được; kịch bản qua `check_scenario.py` — backend/tests/drills/test_training_modules.py — DoD: `test_module_runs_offline` đỏ
- [ ] T112 [P] [US7] [GĐ2+] [Vai E] [~1h] Viết kiểm thử câu chữ của tài liệu học phần (đỏ): `wording.check` trên mọi tệp `.md` của `docs/hoc-lieu/` trả rỗng; `reviewed_by` khác rỗng, hoặc tài liệu có câu "chưa có cố vấn nghiệp vụ duyệt" — backend/tests/drills/test_training_modules.py — DoD: `test_module_docs_wording` đỏ

### Cài đặt

- [ ] T113 [US7] [GĐ2+] [Vai E] [~3h] Học phần `lu-mien-trung`: mục tiêu, bài giảng 40 phút (cách đọc tin, sàn P1, khi nào gọi lại, khi nào nghi gợi ý của máy), hướng dẫn rút kinh nghiệm 30 phút dùng báo cáo sau diễn tập, `module.json` trỏ D1 và bản sao số 22276 — docs/hoc-lieu/lu-mien-trung/ — DoD: T110, T111, T112 xanh cho học phần này
- [ ] T114 [US7] [GĐ2+] [Vai E] [~3h] Mẫu D2 "lũ quét miền núi" theo mẫu hình S3, biến thể A, B, bộ soạn sẵn lỗi; tên xã tổng hợp — data/drill-templates/D2-lu-quet-mien-nui/, data/scenarios/D2-lu-quet-mien-nui-A/, data/scenarios/D2-lu-quet-mien-nui-B/ — DoD: `check_scenario.py` và `cuunan-drill check-pair` đạt
- [ ] T115 [US7] [GĐ2+] [Vai E] [~2.5h] Bản sao số `TH-MN01` và học phần `lu-quet-mien-nui` — data/twins/TH-MN01/, docs/hoc-lieu/lu-quet-mien-nui/ — DoD: `check_twin.py` mã 0; T110, T111, T112 xanh cho học phần này
- [ ] T116 [US7] [GĐ2+] [Vai E] [~3h] Mẫu D3 "triều cường đô thị" theo mẫu hình S4, biến thể A, B, bộ soạn sẵn lỗi — data/drill-templates/D3-trieu-cuong-do-thi/, data/scenarios/D3-trieu-cuong-do-thi-A/, data/scenarios/D3-trieu-cuong-do-thi-B/ — DoD: `check_scenario.py` và `cuunan-drill check-pair` đạt
- [ ] T117 [US7] [GĐ2+] [Vai E] [~2.5h] Bản sao số `TH-DT01` và học phần `trieu-cuong-do-thi` — data/twins/TH-DT01/, docs/hoc-lieu/trieu-cuong-do-thi/ — DoD: T110, T111, T112 xanh cho cả ba học phần
- [ ] T118 [US7] [GĐ2+] [Vai A] [~2h] Cố vấn nghiệp vụ duyệt ba học phần; ghi `reviewed_by` và bỏ câu "chưa có cố vấn nghiệp vụ duyệt" — docs/hoc-lieu/ — DoD: `module.json` của ba học phần có `reviewed_by`; T112 vẫn xanh

---

## Phase 10: Hoàn thiện và việc chung (Polish & Cross-Cutting Concerns)

- [ ] T119 [GĐ2+] [Vai B] [~2h] Bảng `drill_*` trong cơ sở dữ liệu riêng `cuunan_drill` theo data-model.md mục 4, trình kích hoạt chỉ thêm cho `drill_recorded_outbound`, `drill_inject_log` — infra/db/schema.sql — DoD: test_schema_sql.py xanh với bảng mới
- [ ] T120 [P] [GĐ2+] [Vai B] [~1.5h] Kiểm thử trên Postgres (đánh dấu `postgres`): sửa hay xóa `drill_recorded_outbound` bị từ chối; hai buổi chạy cùng lúc bị chặn; vai học viên không đọc được `drill_fault_plan` — backend/tests/drills/test_drill_postgres.py — DoD: xanh khi có Postgres, bỏ qua khi không
- [ ] T121 [GĐ2+] [Vai B] [~1.5h] Profile `drill` của gói triển khai: một phòng diễn tập trên một máy, không có biến cấu hình kênh thật, cổng 8200 (thay đổi ở F27) — infra/docker-compose.yml — DoD: `docker compose -f infra/docker-compose.yml --profile drill config` hợp lệ; guard đạt trong container
- [ ] T122 [GĐ2+] [Vai B] [~1h] Điểm phát lại của F04 và màn Diễn tập cũ chỉ có ở phòng diễn tập từ GĐ2, bằng cờ cấu hình; GĐ0, GĐ1 giữ như F04 (thay đổi ở F04, F12) — backend/src/cuunan/api/main.py, web/src/app/(console)/dien-tap/page.tsx — DoD: kiểm thử: bản `ops` bật cờ GĐ2 không có `/api/replay/*`
- [ ] T123 [GĐ2+] [Vai B] [~0.5h] Thêm mười ba loại bản ghi `DRILL:*` của data-model.md mục 7 vào bảng loại bản ghi của tài liệu tổng thể, tới khi chủ F02 đưa vào danh mục (câu hỏi Q4) — docs/tong-the/02-kien-truc.md — DoD: bảng mục 6.1 có đủ mười ba dòng
- [x] T124 [GĐ2+] [Vai A] [~0.5h] Khai báo sử dụng AI cho F35; ghi rõ không thêm phụ thuộc — docs/KHAI-BAO-SU-DUNG-AI.md — DoD: có dòng F35 — Cập nhật 24/12 (Claude, Minh chưa rà): dòng khai báo của phần báo cáo sau diễn tập, ghi rõ không thêm phụ thuộc — bằng chứng: docs/KHAI-BAO-SU-DUNG-AI.md mục 2
- [x] T125 [P] [GĐ2+] [Vai E] [~1.5h] Kiểm hiệu năng: báo cáo của buổi 60 sự kiện có trong ≤ 60 giây; đo thời gian với buổi 2.000 sự kiện (SC-002) — backend/tests/drills/test_scoring_perf.py — DoD: `test_report_60_events_under_60s` xanh; số đo buổi 2.000 sự kiện ghi vào quickstart.md — Cập nhật 24/12 (Claude, Minh chưa rà): đo ở 435586ec: buổi 60 tin 0,01 giây, buổi 2.000 tin 0,84 giây, chỉ tính bước lập báo cáo từ nhật ký — bằng chứng: backend/tests/drills/test_scoring_perf.py; quickstart.md mục 10
- [ ] T126 [GĐ2+] [Vai E] [~1h] Chạy lại toàn bộ quickstart.md ở chế độ OFFLINE, sửa lệnh sai — specs/035-tabletop-drills/quickstart.md — DoD: mọi lệnh chạy được, kết quả khớp mô tả
- [ ] T127 [GĐ2+] [Vai E] [~3h] Diễn tập thí điểm ở xã: buổi trước học phần với biến thể A, học phần, buổi sau với biến thể B; đo SC-006 và SC-007 — specs/035-tabletop-drills/quickstart.md — DoD: bảng kết quả đo của quickstart có số đo, cỡ mẫu và mã commit
- [ ] T128 [GĐ2+] [Vai C] [~1h] Đặt tỷ lệ chấp nhận gợi ý sai và TTO đo trong thí điểm cạnh baseline người của F24, không suy diễn — specs/035-tabletop-drills/quickstart.md — DoD: ghi chú kèm cỡ mẫu và câu cố định của contracts/scoring.md mục 6

---

## Lịch theo mốc

### Trước 16:00 11/12 (GĐ0, đóng băng mã)

Không có việc GĐ0: F35 thuộc GĐ2+.

### GĐ1 (13/12 → 07/01)

Không có việc GĐ1: Chung kết chỉ có màn Diễn tập điều khiển trình phát lại của F04; F35 không thay màn đó.

### GĐ2+ (sau Chung kết)

Đợt 1 (làm và kiểm trên một máy với học viên mô phỏng bằng script, trước khi có xã thí điểm): nền tảng, phòng diễn tập và
bộ nối ghi lại, dòng sự kiện tiêm, chấm điểm và báo cáo, lỗi cài, biến thể và phép so, bản sao số, ba học phần, bảng Postgres,
kiểm hiệu năng.

- T002 · Vai A · ~2h · mẫu văn bản đồng ý
- T003 · Vai A · ~1h · gửi điểm chạm F02, F15, F17, F19, F26
- T004 · Vai E · ~2h · nguồn ranh giới xã
- T006 · Vai B · ~2h · kiểm thử hợp đồng (đỏ)
- T007 · Vai B · ~1.5h · kiểm thử chế độ chạy (đỏ)
- T008 · Vai B · ~1.5h · kiểm thử vòng đời buổi (đỏ)
- T009 · Vai E · ~1.5h · kiểm thử định dạng kịch bản (đỏ)
- T010 · Vai B · ~2.5h · hợp đồng
- T011 · Vai B · ~1h · cấu hình
- T012 · Vai B · ~2.5h · chế độ chạy
- T013 · Vai B · ~1.5h · dòng lệnh cuunan-drill
- T014 · Vai B · ~2.5h · kho của phòng diễn tập
- T015 · Vai B · ~2h · vòng đời buổi
- T016 · Vai E · ~2h · đọc và kiểm kịch bản diễn tập
- T017 · Vai E · ~3h · khung kiểm thử diễn tập
- T018 · Vai E · ~2.5h · kịch bản mẫu nhỏ
- T019 · Vai B · ~1h · danh tính demo theo bí danh
- T020 · Vai E · ~2h · kiểm thử tách khỏi vận hành (đỏ)
- T021 · Vai E · ~1.5h · kiểm thử từ chối khởi động (đỏ)
- T022 · Vai E · ~1h · kiểm thử bản vận hành 404 (đỏ)
- T023 · Vai E · ~1.5h · kiểm thử bản xuất có nhãn (đỏ)
- T024 · Vai E · ~1.5h · kiểm thử danh sách học viên (đỏ)
- T025 · Vai E · ~1h · hợp đồng kênh trên bộ nối ghi lại
- T026 · Vai D · ~1.5h · kiểm thử giao diện dải diễn tập (đỏ)
- T027 · Vai B · ~2h · bộ nối ghi lại
- T028 · Vai B · ~1.5h · thuộc tính kind của bộ nối (F05)
- T029 · Vai B · ~1.5h · guard
- T030 · Vai B · ~2h · cuunan-drill serve
- T031 · Vai B · ~1.5h · nhãn diễn tập ở bước xuất
- T032 · Vai B · ~2h · nhập danh sách học viên
- T033 · Vai D · ~1.5h · DrillBand (F41)
- T034 · Vai D · ~1.5h · dải diễn tập trên mọi trang
- T035 · Vai D · ~1.5h · mục đã ghi lại
- T036 · Vai E · ~2h · kiểm thử dòng thời gian gộp (đỏ)
- T037 · Vai E · ~1.5h · kiểm thử tiêm tay (đỏ)
- T038 · Vai E · ~1.5h · kiểm thử gọi lại đóng vai (đỏ)
- T039 · Vai E · ~2h · kiểm thử tạm dừng, tua (đỏ)
- T040 · Vai E · ~1.5h · kiểm thử quyền (đỏ)
- T041 · Vai D · ~1.5h · kiểm thử giao diện người huấn luyện (đỏ)
- T042 · Vai E · ~2h · dòng thời gian gộp
- T043 · Vai B · ~2h · trình phát nhận dòng thời gian (F04)
- T044 · Vai B · ~2.5h · áp dụng sự kiện tiêm
- T045 · Vai B · ~2.5h · điểm điều khiển buổi
- T046 · Vai B · ~1.5h · điểm tiêm tay
- T047 · Vai B · ~2h · gọi lại đóng vai
- T048 · Vai B · ~1.5h · quyền theo vai trong buổi
- T049 · Vai B · ~1.5h · khởi động lại giữa buổi
- T050 · Vai D · ~1.5h · nút gọi lại (F12)
- T051 · Vai D · ~3h · màn người huấn luyện
- T052 · Vai D · ~1h · chặn học viên
- T053 · Vai C · ~3h · nhật ký mẫu dựng tay
- T054 · Vai C · ~2h · kiểm thử chấm khớp đáp án (đỏ)
- T055 · Vai C · ~1.5h · kiểm thử TTO (đỏ)
- T056 · Vai C · ~1.5h · kiểm thử P1 thiếu hai cột (đỏ)
- T057 · Vai C · ~1.5h · kiểm thử lỗi gộp (đỏ)
- T058 · Vai C · ~1h · kiểm thử chỉ số mở rộng (đỏ)
- T059 · Vai C · ~1.5h · kiểm thử quyền xem báo cáo (đỏ)
- T060 · Vai C · ~1h · kiểm thử buổi chưa hoàn tất (đỏ)
- T061 · Vai C · ~1h · kiểm thử hàm thuần (đỏ)
- T062 · Vai E · ~1h · kiểm thử rút đồng ý (đỏ)
- T063 · Vai E · ~1h · kiểm thử không thành nhãn (đỏ)
- T064 · Vai E · ~1h · kiểm thử quét dữ liệu cá nhân (đỏ)
- T065 · Vai C · ~1h · kiểm thử bộ kiểm câu chữ (đỏ)
- T066 · Vai D · ~1h · kiểm thử giao diện báo cáo (đỏ)
- T067 · Vai C · ~2h · API TTO dùng chung (F24)
- T068 · Vai C · ~3h · mốc dùng chung
- T069 · Vai C · ~3h · chỉ số chính và danh sách ca
- T070 · Vai C · ~1.5h · sổ đăng ký chỉ số mở rộng
- T071 · Vai B · ~2.5h · dựng báo cáo
- T072 · Vai B · ~1.5h · điểm báo cáo, rút đồng ý
- T073 · Vai C · ~1.5h · bộ kiểm câu chữ
- T074 · Vai B · ~2.5h · ghi chú và gói xuất
- T075 · Vai B · ~1h · tách khỏi kho nhãn
- T076 · Vai D · ~3h · trang báo cáo
- T077 · Vai C · ~1.5h · kiểm thử khai báo lỗi cài (đỏ)
- T078 · Vai C · ~1.5h · kiểm thử cam kết, công bố (đỏ)
- T079 · Vai C · ~1.5h · kiểm thử nhãn nguồn (đỏ)
- T080 · Vai C · ~2h · kiểm thử xếp loại lỗi cài (đỏ)
- T081 · Vai C · ~1h · kiểm thử đánh giá độc lập (đỏ)
- T082 · Vai C · ~1.5h · kiểm thử build, hậu quả (đỏ)
- T083 · Vai D · ~1h · kiểm thử giao diện lỗi cài (đỏ)
- T084 · Vai C · ~1h · nguồn drill (F07)
- T085 · Vai C · ~1.5h · nguồn phán đoán cùng hộ (F09)
- T086 · Vai C · ~2.5h · dịch vụ trích xuất của kịch bản
- T087 · Vai C · ~2h · áp lỗi, cam kết
- T088 · Vai C · ~3h · cuunan-drill build
- T089 · Vai B · ~2h · điểm cam kết, công bố
- T090 · Vai C · ~2.5h · xếp loại lỗi cài
- T091 · Vai D · ~2h · giao diện lỗi cài
- T092 · Vai E · ~1.5h · kiểm thử biến thể (đỏ)
- T093 · Vai E · ~1.5h · kiểm thử bộ kiểm tương đương (đỏ)
- T094 · Vai C · ~1.5h · kiểm thử phép so (đỏ)
- T095 · Vai C · ~1h · kiểm thử cảnh báo phép so (đỏ)
- T096 · Vai E · ~3h · variant, check-pair
- T097 · Vai C · ~2h · phép so
- T098 · Vai E · ~3h · mẫu D1
- T099 · Vai E · ~2h · biến thể A, B của D1
- T100 · Vai E · ~1.5h · bộ soạn sẵn lỗi D1
- T101 · Vai D · ~2h · trang so sánh
- T102 · Vai E · ~2h · kiểm thử bộ kiểm bản sao số (đỏ)
- T103 · Vai E · ~1.5h · kiểm thử lớp dễ tổn thương (đỏ)
- T104 · Vai E · ~1.5h · kiểm thử dựng lớp dễ tổn thương (đỏ)
- T105 · Vai E · ~1h · kiểm thử tạo buổi với bản sao số (đỏ)
- T106 · Vai E · ~3h · check_twin.py
- T107 · Vai E · ~2h · build-vulnerable, ghi công
- T108 · Vai B · ~2h · nạp bản sao số vào phòng
- T109 · Vai E · ~3h · bản sao số xã Hòa Thịnh
- T110 · Vai E · ~1.5h · kiểm thử bản kê học phần (đỏ)
- T111 · Vai E · ~2h · kiểm thử học phần không mạng (đỏ)
- T112 · Vai E · ~1h · kiểm thử câu chữ học liệu (đỏ)
- T113 · Vai E · ~3h · học phần lũ miền Trung
- T114 · Vai E · ~3h · mẫu D2
- T115 · Vai E · ~2.5h · bản sao số TH-MN01, học phần lũ quét
- T116 · Vai E · ~3h · mẫu D3
- T117 · Vai E · ~2.5h · bản sao số TH-DT01, học phần triều cường
- T119 · Vai B · ~2h · bảng Postgres
- T120 · Vai B · ~1.5h · kiểm thử Postgres
- T121 · Vai B · ~1.5h · profile drill (F27)
- T122 · Vai B · ~1h · chặn phát lại ở bản vận hành từ GĐ2
- T123 · Vai B · ~0.5h · loại bản ghi nhật ký
- T124 · Vai A · ~0.5h · khai báo AI
- T125 · Vai E · ~1.5h · kiểm hiệu năng
- T126 · Vai E · ~1h · quickstart

Đợt 2 (khi có xã thí điểm, nhóm học viên và cố vấn nghiệp vụ; trước và trong mùa mưa lũ 2027, GĐ3): chốt xã, cố vấn duyệt
học liệu, diễn tập thí điểm có đo.

- T001 · Vai A · ~2h · xã thí điểm, nhóm học viên, lịch
- T005 · Vai A · ~1h · cố vấn nghiệp vụ
- T118 · Vai A · ~2h · cố vấn duyệt học liệu
- T127 · Vai E · ~3h · diễn tập thí điểm
- T128 · Vai C · ~1h · đặt cạnh baseline F24

Tổng: 128 việc, ~227 giờ. Đợt 1: 123 việc, ~218 giờ. Đợt 2: 5 việc, ~9 giờ.

## Ma trận kịch bản chấp nhận → kiểm thử (CC-11)

| AC-ID | Kiểm thử | Task |
|---|---|---|
| AC-F35-01 | `backend/tests/drills/test_drill_isolation.py::test_full_drill_no_real_outbound`, `web/e2e/drill.spec.ts` (ca "drill band on every page"), `web/e2e/drill.spec.ts` (ca "recorded outbound listed") | T017, T020, T026, T027, T028, T030, T034, T035 |
| AC-F35-02 | `backend/tests/drills/test_scoring.py::test_score_matches_hand_answers`, `backend/tests/drills/test_scoring_perf.py::test_report_60_events_under_60s` | T053, T054, T068, T069, T071, T072, T125 |
| AC-F35-03 | `backend/tests/drills/test_fault_outcomes.py::test_five_faults_known_outcomes`, `web/e2e/drill.spec.ts` (ca "faults hidden until reveal") | T080, T083, T090, T091 |
| AC-F35-04 | `backend/tests/drills/test_comparison.py::test_comparison_deltas_without_claims`, `web/e2e/drill.spec.ts` (ca "compare two sessions") | T094, T097, T101 |
| AC-F35-05 | `backend/tests/drills/test_check_twin.py::test_hoa_thinh_twin_passes` | T102, T106, T109 |
| AC-F35-06 | `backend/tests/drills/test_guard.py::test_refuses_start_on_each_real_adapter_var` | T021, T029 |
| AC-F35-07 | `backend/tests/drills/test_run_mode.py::test_ops_app_has_no_drill_routes`, `backend/tests/drills/test_run_mode.py::test_ops_rejects_trainer_commands` | T007, T012, T022 |
| AC-F35-08 | `backend/tests/drills/test_drill_exports.py::test_exports_labeled_drill_and_recorded` | T023, T031 |
| AC-F35-09 | `backend/tests/drills/test_roster.py::test_roster_rejects_personal_data` | T024, T032 |
| AC-F35-10 | `backend/tests/drills/test_timeline.py::test_injects_apply_on_scenario_time_via_owner` | T036, T042, T044 |
| AC-F35-11 | `backend/tests/drills/test_injects.py::test_manual_inject_via_intake_synthetic_only` | T037, T046 |
| AC-F35-12 | `backend/tests/drills/test_callback_roleplay.py::test_callback_is_roleplay_no_call`, `web/e2e/drill.spec.ts` (ca "trainer controls and roleplay callback") | T038, T041, T047, T050 |
| AC-F35-13 | `backend/tests/drills/test_timeline.py::test_pause_resume_seek_exactly_once` | T039, T043 |
| AC-F35-14 | `backend/tests/drills/test_drill_permissions.py::test_trainee_cannot_read_trainer_data`, `web/e2e/drill.spec.ts` (ca "trainer controls and roleplay callback") | T040, T041, T048, T051, T052 |
| AC-F35-15 | `backend/tests/drills/test_scoring.py::test_tto_uses_f24_function`, `backend/tests/drills/test_scoring.py::test_score_pure_and_deterministic` | T055, T061, T067, T069 |
| AC-F35-16 | `backend/tests/drills/test_scoring.py::test_under_triage_two_columns` | T056, T069 |
| AC-F35-17 | `backend/tests/drills/test_scoring.py::test_merge_errors_by_household` | T057, T069 |
| AC-F35-18 | `backend/tests/drills/test_metrics.py::test_extended_metric_failure_not_blocking` | T058, T070 |
| AC-F35-19 | `backend/tests/drills/test_report_permissions.py::test_group_threshold_and_own_view_only`, `web/e2e/drill.spec.ts` (ca "report by permission"), `backend/tests/drills/test_report.py::test_withdrawn_trainee_excluded` | T059, T062, T066, T071, T076 |
| AC-F35-20 | `backend/tests/drills/test_report.py::test_incomplete_session_report` | T060, T071, T097 |
| AC-F35-21 | `backend/tests/drills/test_fault_commitment.py::test_reveal_must_match_commitment` | T078, T087, T089 |
| AC-F35-22 | `backend/tests/drills/test_faults.py::test_fault_only_on_allowed_fields` | T077, T087 |
| AC-F35-23 | `backend/tests/drills/test_drill_extraction.py::test_all_scripted_messages_same_source_label` | T079, T084, T086 |
| AC-F35-24 | `backend/tests/drills/test_fault_outcomes.py::test_outcome_classification_edge_cases`, `backend/tests/drills/test_build.py::test_build_check_effects` | T080, T082, T088, T090 |
| AC-F35-25 | `backend/tests/drills/test_fault_outcomes.py::test_blind_assessment_attached` | T081, T090 |
| AC-F35-26 | `backend/tests/drills/test_variants.py::test_check_pair_reports_each_condition`, `backend/tests/drills/test_variants.py::test_variant_deterministic_and_distinct` | T092, T093, T096 |
| AC-F35-27 | `backend/tests/drills/test_comparison.py::test_notes_with_claim_blocked`, `backend/tests/drills/test_wording.py::test_blocklist_phrases_caught` | T065, T073, T094, T097 |
| AC-F35-28 | `backend/tests/drills/test_comparison.py::test_comparison_warnings` | T095, T097 |
| AC-F35-29 | `backend/tests/drills/test_check_twin.py::test_license_and_hash_rules`, `backend/tests/drills/test_twin_build.py::test_session_rejects_failing_twin` | T102, T105, T106, T108 |
| AC-F35-30 | `backend/tests/drills/test_check_twin.py::test_vulnerable_layer_rules` | T103, T106 |
| AC-F35-31 | `backend/tests/drills/test_twin_build.py::test_vulnerable_counts_match_independent_count` | T104, T107 |
| AC-F35-32 | `backend/tests/drills/test_training_modules.py::test_module_manifest_complete` | T110, T113, T115, T117 |
| AC-F35-33 | `backend/tests/drills/test_training_modules.py::test_module_runs_offline` | T111, T113, T114, T115, T116, T117 |
| AC-F35-34 | `backend/tests/drills/test_training_modules.py::test_module_docs_wording`, `backend/tests/drills/test_wording.py::test_blocklist_phrases_caught` | T065, T073, T112, T113 |

## Phụ thuộc và thứ tự thực hiện (Dependencies & Execution Order)

- **Trước F35**: trình phát lại GĐ1 của F04 (tạm dừng, chạy tiếp, tua, phiên diễn tập mới, bộ chấm mức khi tin đến, mã hộ trong
  nhãn) trước T043, T056, T057; hàm TTO của F24 (T035 của F24) trước T067; thao tác sửa trường, tách, gộp, ghim vị trí, gọi lại và
  đánh giá độc lập của F13 trước T017, T080, T081; phán đoán cùng hộ của F09 (GĐ1) trước phần phán đoán của T085, T088; bộ nối kênh
  và bộ kiểm thử hợp đồng kênh của F05 trước T025, T028; hộp thư đi của F16 trước T027; sổ hộ tổng hợp của F38 trước T104, T107;
  thành phần nhãn của F41 trước T033, T084; tầng xác thực, băm mật khẩu và vai của F26 (Q3) trước phần băm của T032 và T048; công tắc
  chế độ của F19 trước phần `mode_change` của T044; lớp nguy hiểm và đồ thị đường của F22, F23 trước phần `hazard_change` của T044 và
  T108; gói triển khai và lưu trữ Postgres của F27 trước T119, T121.
- **Phase 1–2**: T006 trước T010; T007 trước T012; T008 trước T015; T009 trước T016; T010, T011 trước mọi việc cài đặt; T016 trước
  T018; T012, T014, T018 trước T017; T013 trước T030, T088, T096, T107; T001 trước T127; T002 trước T127; T005 trước T118.
- **User Story 1**: T027, T028, T029 trước T030; T030 trước T020, T022 xanh; T019 trước T032; T033 trước T034; T034 trước T035.
- **User Story 2**: T042 trước T043, T044; T043, T044 trước T045; T045 trước T046, T047, T049; T019 trước T048; T047 trước T050; T045
  trước T051; T051 trước T052.
- **User Story 3**: T053 trước T054, T055, T056, T057; T067, T068 trước T069; T069 trước T070, T071; T071 trước T072; T073 trước
  T074; T072, T074 trước T076.
- **User Story 4**: T084, T085, T087 trước T086; T087 trước T088, T089; T086 trước T088; T069 trước T090; T089, T090 trước T091.
- **User Story 5**: T096, T098 trước T099; T088, T099 trước T100; T071, T073 trước T097; T097 trước T101.
- **User Story 6**: T106 trước T108, T109; T107 trước T109; T109 trước T113.
- **User Story 7**: T099, T100, T109 trước T113; T096 trước T114, T116; T114 trước T115; T116 trước T117; T113, T115, T117 trước
  T118.
- **Phase 10**: T119 trước T120; mọi story trước T125, T126; T126, T113 trước T127; T127 trước T128.
- **Trong mỗi story**: kiểm thử (đỏ) → cài đặt → kiểm thử xanh → ghi bằng chứng vào dòng việc và mục Hiện trạng của spec.

## Ví dụ chạy song song (Parallel Example)

```text
Đợt 1: Vai B làm T006–T008, T010–T015, T019, T027–T032, T043–T049, T071, T072, T074, T075, T089, T108, T119–T123; Vai C làm
       T053–T061, T065, T067–T070, T073, T077–T082, T084–T088, T090, T094, T095, T097; Vai D làm T026, T033–T035, T041, T050–T052,
       T066, T076, T083, T091, T101; Vai E làm T004, T009, T016–T018, T020–T025, T036–T040, T042, T062–T064, T092, T093, T096,
       T098–T100, T102–T107, T109–T117, T125, T126; Vai A làm T002, T003, T124.
Đợt 2: Vai C làm T128; Vai E làm T127; Vai A làm T001, T005, T118.
```

## Chiến lược triển khai (Implementation Strategy)

1. Nền tảng và User Story 1 trước: không có phòng diễn tập tách hẳn khỏi vận hành thì không chạy buổi nào, kể cả với học viên mô
   phỏng trên một máy dùng chung.
2. User Story 2 và User Story 3 sau: buổi có dòng sự kiện tiêm và báo cáo đúng từng ca là phần dùng được ngay cho buổi tập đầu.
3. User Story 4 không bật với học viên thật khi T078, T080 chưa xanh và văn bản đồng ý (T002) chưa được duyệt.
4. User Story 5, 6, 7 sau: biến thể và phép so, bản sao số, ba học phần.
5. Buổi đầu với học viên thật chỉ chạy khi T001 có xã thí điểm, T002 đã duyệt và T113 có học phần đầu.
6. Mỗi lần tick `[x]`: ghi ` — bằng chứng: …` và cập nhật dòng tương ứng ở mục Hiện trạng của spec.

## Ghi chú (Notes)

- Không đổi số của việc đã có; việc mới nối tiếp số lớn nhất.
- Mỗi việc thuộc đúng một vai; người cụ thể do trưởng nhóm (Vai A) phân sau.
- Không sửa `docs/FEATURES.md` (người tích hợp đổi bảng 5.5).
- Chạy `python tools/check_specs.py --strict specs/035-tabletop-drills` trước khi mở pull request (cần bản bộ kiểm có nhãn `[GĐ2+]`,
  PR #29).
