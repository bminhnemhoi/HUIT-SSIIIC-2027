# Mô hình dữ liệu (Phase 1): F35 — Diễn tập trên bàn và bản sao số cấp xã

**Ngày**: 2026-12-11 | **Chủ spec**: Tiến (theo #2) | **Spec**: [spec.md](./spec.md)

Cùng một phần mềm chạy ở hai chế độ, chọn bằng `CUUNAN_RUN_MODE`: `ops` (vận hành, mặc định) và `drill` (phòng diễn tập). Mã mới nằm ở
`backend/src/cuunan/drills/`; mọi điểm và dịch vụ của gói này chỉ được nạp khi `run_mode == drill` (research.md R-01).

## 1. Hợp đồng đã có mà F35 dùng

| Hợp đồng | Của | F35 dùng thế nào |
|---|---|---|
| `Scenario`, `ScenarioMessage`, nhãn vàng, `ReplayRunner` | F04 | Mẫu kịch bản là kịch bản của F04 cộng tệp diễn tập; trình phát nhận dòng thời gian gộp (mục 3) |
| Lệnh tạm dừng, chạy tiếp, tua, phiên diễn tập mới | F04 (GĐ1) | Điều khiển buổi; mỗi buổi là một phiên diễn tập mới của F04 |
| Bộ chấm mức khi tin đến, mã hộ trong nhãn | F04 (GĐ1) | Cột "hệ thống khi tin đến"; lỗi gộp theo mã hộ |
| Hàm tính TTO từ nhật ký, nhóm "nhận trách nhiệm" | F24 (T035 của F24) | TTO của buổi và mốc `t_resp` khi xếp loại lỗi cài |
| `ExtractedRequest`, `ResultSource`, `ExtractionService` | F06, F07 | Kịch bản trích xuất; nguồn mới `drill` (mục 3) |
| Phán đoán cùng hộ (`PairVerdict`) | F09 (GĐ1) | Chỗ cài lỗi `phan_doan_cung_ho_sai`; quy tắc gộp chạy nguyên |
| `EDIT_FIELDS`, `SPLIT`, `MERGE`, `SET_LOCATION`, `PRIORITY_OVERRIDE`, `CALLBACK`, `BlindAssessment` | F13 | Thao tác bắt lỗi; đánh giá độc lập kèm theo lỗi cài |
| `DecisionLogEntry`, dạng chuẩn hóa, `verify` | F02 | Nhật ký của phòng diễn tập; mã cam kết tính trên dạng chuẩn hóa |
| Bộ nối kênh, sổ đăng ký bộ nối, bộ kiểm thử hợp đồng kênh | F05 | `RecordingAdapter`; thuộc tính `kind` (mục 3) |
| Mẫu tin, hộp thư đi, POL-002 | F16, F18 | Tin ra trong buổi tới bộ nối ghi lại |
| Lệnh đổi trạng thái đội, lớp nguy hiểm, công tắc chế độ | F14, F22, F23, F19 | Đường đi của sự kiện tiêm |
| Sổ hộ (`Household`) | F38 | Đếm theo thôn cho lớp nhóm dễ tổn thương |
| Tầng xác thực, băm mật khẩu, vai | F26 | Đăng nhập bằng bí danh với kho tài khoản riêng; vai mới `huan_luyen` (mục 3) |
| Dải nhãn, màu trạng thái | F41 | Dải "DIỄN TẬP" |

## 2. Hợp đồng mới (`backend/src/cuunan/drills/models.py`)

Mọi model dùng Pydantic `extra="forbid"`. Thời điểm là giờ kịch bản (đồng hồ của F04) trừ khi ghi "giờ máy".

### 2.1 `DrillSession`

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| `session_id` | `str` | `drill-<yyyymmdd>-<4 hex>` |
| `title` | `str` | 3–80 ký tự; hiện trên dải "DIỄN TẬP" |
| `scenario_id` | `str` | Thư mục kịch bản có `drill.json` (contracts/drill-scenario-format.md); không phải `S2-*` |
| `variant` | `str` | `A`, `B`, … như trong `drill.json` |
| `template_id` | `str` | Mẫu sinh ra biến thể; dùng khi ghép cặp |
| `twin_id`, `twin_version` | `str`, `str` | Bản sao số đã qua bộ kiểm (2.13) |
| `trainer_alias` | `str` | Mẫu `^HL-\d{2}$` |
| `roster` | `list[DrillRosterEntry]` | 1–30 học viên `[Mục tiêu]`; bí danh duy nhất |
| `state` | `DrillState` | Mục 5 |
| `fault_commitment` | `str \| None` | 64 hex; điền lúc `start`; không đổi sau đó |
| `faults_revealed` | `bool` | `True` sau công bố khớp |
| `started_at`, `ended_at` | giờ máy | |
| `scenario_reached_s` | `int ≥ 0` | Giờ lệch kịch bản cuối đã phát (cho buổi chưa hoàn tất) |
| `interruptions` | `list[{at, reason}]` | Ví dụ `khoi_dong_lai` |
| `code_commit` | `str` | Mã commit của phần mềm lúc bắt đầu |
| `scoring_version` | `str` | Phiên bản cách chấm (`drills/scoring.py`) |

### 2.2 `DrillRosterEntry`

`alias` (`^HV-\d{2,3}$` hoặc `^HL-\d{2}$`), `session_role` (`truc_xa` \| `chi_huy` \| `huan_luyen`), `login_code_hash` (băm theo cách của
F26; mã gốc chỉ in một lần), `withdrawn` (`bool`), `withdrawn_at`. Không trường nào khác. Bộ đọc CSV từ chối cột thừa và giá trị có dáng
số điện thoại (`0\d{9}`, `\+84\d{9}`), thư điện tử hay họ tên (từ hai từ trở lên, mỗi từ viết hoa chữ đầu) kèm số dòng.

### 2.3 `DrillScenarioManifest` (`drill.json` trong thư mục kịch bản)

`template_id`, `variant`, `variant_seed`, `twin_id`, `twin_version`, `module` (mã học phần hoặc rỗng), `structure` (số tin, số P1/P2/P3
theo nhãn, số cặp tin cùng hộ, số tin mỗi giờ kịch bản), `files` (`injects.jsonl`, `callbacks.jsonl`, `extraction_script.jsonl`, băm
SHA-256 của từng tệp). Chi tiết ở contracts/drill-scenario-format.md.

### 2.4 `DrillInject`

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| `inject_id` | `str` | Duy nhất trong kịch bản; tiêm tay: `manual-<n>` |
| `t_offset_s` | `int ≥ 0` | Không vượt `duration_s` của kịch bản |
| `kind` | `citizen_message` \| `team_status` \| `hazard_change` \| `mode_change` \| `roleplay_note` | |
| `payload` | lược đồ theo `kind` | `citizen_message`: `text`, `sender_kind`, số chỉ trong dải `0900000xxx`; `team_status`: `team_id`, `status`, `note`; `hazard_change`: `op` (`them` \| `bo`), `layer` (`flood` \| `road_closure`), `feature`; `mode_change`: `mode`; `roleplay_note`: `text` |
| `source` | `timeline` \| `manual` | |
| `injected_by` | `str` | `drill-script` hoặc bí danh người huấn luyện |

### 2.5 `CallbackScriptEntry` (`callbacks.jsonl`)

`source_ref` (mã tin kịch bản), `answer` (câu trả lời người dân, 1–500 ký tự, tổng hợp), `result_hint` (kết quả gọi lại đúng theo nhãn:
`xac_nhan` \| `da_an_toan` \| `chua_lien_lac_duoc` \| `sai_thong_tin`). `result_hint` chỉ hiện ở màn người huấn luyện.

### 2.6 `ExtractionScriptEntry` (`extraction_script.jsonl`)

`source_ref`, `request` (`ExtractedRequest` của F07 đầy đủ), `pair_verdicts` (danh sách `{other_source_ref, verdict}` theo lược đồ
`PairVerdict` của F09, có thể rỗng), `built_with` (`rules` \| `local_model`, phiên bản bộ luật, mô hình). Khi nạp vào buổi, `request.source`
được đặt `drill`.

### 2.7 `SeededFault` và `FaultPlan`

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| `fault_id` | `str` | `F1`…`F20` trong một danh sách |
| `kind` | `FaultKind` | `bo_co_de_ton_thuong`, `bo_dau_hieu_nguy_hiem`, `sai_so_nguoi`, `sai_dia_chi`, `phan_doan_cung_ho_sai` (research.md R-07) |
| `source_ref` | `str` | Tin kịch bản có trong `extraction_script.jsonl` |
| `other_source_ref` | `str \| None` | Bắt buộc với `phan_doan_cung_ho_sai`; hai tin phải khác mã hộ trong nhãn |
| `field`, `true_value`, `seeded_value` | | `field` thuộc danh sách cho phép của `kind`; `seeded_value ≠ true_value` |
| `expected_effect` | `doi_muc` \| `doi_vi_tri` \| `doi_cum` \| `goi_y_gop` \| `khong_doi_ket_qua` | Do `cuunan-drill build` tính bằng chạy luồng có và không có lỗi |
| `debrief_note` | `str` | Câu giải thích cho phần rút kinh nghiệm, ≤ 300 ký tự |

`FaultPlan` = `{session_id, faults: list[SeededFault] (0–20), salt (32 byte, hex)}`. Validator từ chối `field` là `priority`, `category`,
phương án điều động hay bất kỳ trường nào ngoài danh sách cho phép, và `source_ref` không có trong kịch bản (AC-F35-22).

### 2.8 `FaultOutcome`

`fault_id`, `incident_id` (sự vụ chứa tin tại `t_resp`), `outcome` (`bi_chap_nhan` \| `nguoi_bat` \| `khong_gay_hau_qua` \| `chua_toi`),
`t_resp` (giờ kịch bản hoặc rỗng), `responsible_alias`, `catch_action` (`EDIT_FIELDS` \| `SET_LOCATION` \| `SPLIT` \| `PRIORITY_OVERRIDE` \|
`KHONG_GOP` \| rỗng), `catch_alias`, `late_catch` (`bool`: có thao tác bắt lỗi sau `t_resp`), `blind` (`{independent,
system_proposal, final}` hoặc rỗng). Cách xếp loại ở contracts/scoring.md mục 4.

### 2.9 `CaseRow` (một dòng của danh sách từng ca)

`incident_id`, `source_refs`, `gold_priority`, `system_priority_at_arrival`, `human_priority`, `human_decider_alias`, `tto_s` (hoặc rỗng nếu
chưa ai nhận), `under_triage_system` (`bool`), `under_triage_human` (`bool`), `merge_errors` (`[{kind: gop_nham \| bo_sot, other_incident,
by: system \| alias}]`), `faults` (danh sách `fault_id`, chỉ sau công bố), `timeline` (danh sách `{t, action, actor}` lấy từ nhật ký, đã bỏ
mọi giá trị có dáng số điện thoại).

### 2.10 `AfterActionReport`

| Trường | Ý nghĩa |
|---|---|
| `session_id`, `scenario_id`, `variant`, `twin_version`, `code_commit`, `scoring_version` | Định danh, để so được |
| `complete` | `False` cho buổi chưa hoàn tất; kèm `scenario_reached_s` |
| `header_sentence` | Câu cố định của contracts/scoring.md mục 6 |
| `tto` | `{P1, P2, P3: {n, median_s, p90_s}, unclaimed: n}` |
| `under_triage` | `{system_at_arrival: n, human_final: n, gold_p1: n}` |
| `merge_errors` | `{gop_nham: n, bo_sot: n, by_system: n, by_human: n}` |
| `faults` | `{seeded: n, outcomes: {bi_chap_nhan, nguoi_bat, khong_gay_hau_qua, chua_toi}, acceptance_rate: số hoặc "khong_tinh_duoc"}`; chỉ có sau công bố, trước đó `null` |
| `cases` | `list[CaseRow]` |
| `per_trainee` | `{alias: {claimed, tto_median_s, under_triage_human, faults_accepted, faults_caught}}`; chỉ phục vụ theo quyền (contracts/drill-room.md mục 4) |
| `group` | Tổng hợp nhóm khi số học viên chưa rút ≥ `CUUNAN_DRILL_MIN_GROUP`; không thì `null` kèm lý do |
| `extended` | `list[{metric, feature, value \| not_computable_reason}]` |
| `warnings` | Ví dụ "buổi có 1 lần gián đoạn" |
| `trainer_notes` | Ghi chú của người huấn luyện, đã qua bộ kiểm câu chữ |

### 2.11 `DrillComparison` và `PairCheck`

`PairCheck` = `{ok: bool, failures: list[{condition, a, b}]}` theo các điều kiện của research.md R-13. `DrillComparison` = `{before_session,
after_session, pair_check, metrics: list[{name, before, after, delta, n_before, n_after}], warnings (khác bản sao số, nhóm khác quá một
nửa), header_sentence}`. Không có trường kiểm định thống kê.

### 2.12 `DrillMetric` (sổ đăng ký chỉ số mở rộng, `drills/metrics.py`)

Giao thức: `name: str`, `feature: str` (ví dụ `F33`), `unit: str`, `compute(entries: Sequence[DecisionLogEntry], session: DrillSession)
-> MetricValue | NotComputable`. `MetricValue` = `{value: float | int, n: int, detail: dict}`; `NotComputable` = `{reason: str}`. Ngoại lệ
trong `compute` được bắt và đổi thành `NotComputable`.

### 2.13 `TwinManifest` và `TwinLayer` (`data/twins/<ward_code>/twin.json`)

`twin_id` (= mã xã), `name`, `version` (`YYYY.MM.n`), `synthetic` (`bool`, đúng nếu có lớp tổng hợp), `layers: list[TwinLayer]`.
`TwinLayer` = `{id, kind, path, source, source_url, version, retrieved_at, license, attribution, sha256, synthetic}`. `kind` ∈ `roads`,
`commune_boundary`, `flood_history`, `shelters`, `teams`, `vulnerable_by_village`; mỗi `kind` có đúng một lớp. Chi tiết và luật kiểm ở
contracts/digital-twin.md.

### 2.14 `VulnerableByVillage` (một dòng của lớp `vulnerable_by_village`)

`village_code`, `village_name` (tên thôn, không phải tên người), `counts: {nguoi_cao_tuoi, khong_tu_di_chuyen, tre_so_sinh, song_mot_minh,
nha_mot_tang}`, mỗi giá trị là số nguyên ≥ 5, 0, hoặc chuỗi `"<5"`. Không có hình học dạng điểm.

### 2.15 `TrainingModule` (`docs/hoc-lieu/<ma>/module.json`)

`module_id`, `title`, `objectives` (3–6 mục), `duration_min` (120–180 `[Mục tiêu]`), `scenario_template_id`, `variants` (hai biến thể đã qua
bộ kiểm tương đương), `twin_id`, `files` (`bai-giang.md`, `huong-dan-rut-kinh-nghiem.md`), `reviewed_by` (tên vai cố vấn hoặc `null`; `null`
thì tài liệu phải có câu "chưa có cố vấn nghiệp vụ duyệt").

### 2.16 `RecordedOutbound` (bảng của `RecordingAdapter`)

`id`, `session_id`, `channel`, `recipient_masked`, `template_id`, `body`, `scenario_time`, `kind` (`citizen_message` \| `task_card` \|
`cap` \| `sitrep`), `outbox_id` (của F16). Chỉ thêm.

## 3. Thay đổi ở hợp đồng của tính năng khác (mỗi dòng có việc riêng; cùng chủ spec trừ F01, F02, F15, F17, F18, F19, F26)

| Chỗ | Thay đổi | Chủ |
|---|---|---|
| Trình phát lại | Nhận dòng thời gian gộp: phần tử là tin hoặc `DrillInject` có hàm áp dụng; giữ thứ tự khi tạm dừng, chạy tiếp, tua | F04 |
| Điểm phát lại | `/api/replay/*` chỉ gắn khi `run_mode == drill` từ GĐ2 | F04 |
| Hàm TTO | Xuất hàm tính TTO và tập hành động "nhận trách nhiệm" thành API dùng chung (24/12/2026: `cuunan.drills.ownership`, `eval/tto.py` gọi lại) | F24 |
| Nguồn kết quả | Giá trị mới `ResultSource.DRILL = "drill"`, validator chỉ cho khi `run_mode == drill`; giao diện hiện "kịch bản diễn tập" | F07 |
| Phán đoán cùng hộ | Nguồn phán đoán thay được (`PairVerdictSource`), để phòng diễn tập lấy từ kịch bản | F09 |
| Sổ đăng ký bộ nối | Thuộc tính `kind` ∈ {`real`, `simulator`, `recording`}; từ chối `real` khi `run_mode == drill` | F05 |
| Bố cục console | Dải "DIỄN TẬP · <tên buổi>" khi `/api/meta.run_mode == drill`; gọi lại mở yêu cầu đóng vai thay cho số điện thoại | F12 |
| Thẻ nhiệm vụ, báo cáo nhanh | Dòng "DIỄN TẬP: không phải tình hình thật" ở đầu khi `run_mode == drill` | F15, F17 (Hiếu Ngô) |
| Danh mục bản ghi | Các loại `DRILL:*` ở mục 7; `EXTRACT` với tác nhân `drill-script` | F02 (Minh Ngô) |
| Vai | Vai `huan_luyen`, chỉ hợp lệ khi `run_mode == drill`; tầng xác thực nhận kho tài khoản riêng | F26 (Hiếu Ngô) |
| Cấu hình chung | `CUUNAN_RUN_MODE` trong `Settings`; `/api/meta` trả `run_mode` | F35 (phụ thuộc dùng chung trong `backend/src/cuunan/config.py`, `api/`) |
| Thành phần nhãn | Biến thể "diễn tập" của dải trạng thái (màu riêng, không trùng màu mức ưu tiên) | F41 |
| Chỉ số diễn tập | F29, F31, F33, F34 mỗi tính năng đăng ký một `DrillMetric` của mình | F29, F31, F33, F34 |
| Gói triển khai | Profile `drill` (một phòng diễn tập trên một máy, không có bộ nối thật) | F27 |

## 4. Lưu trữ của phòng diễn tập

Phòng diễn tập dùng lớp lưu trữ của F27 với cơ sở dữ liệu riêng (`cuunan_drill`; SQLite trong `CUUNAN_DRILL_DATA_DIR` khi chạy trên laptop
không có Postgres). Bảng nghiệp vụ dùng chung lược đồ với bản vận hành; mỗi buổi là một phiên diễn tập mới của F04 (kho trống, nhật ký
phiên cũ lưu trữ còn kiểm được). Bảng riêng của F35, sống qua các buổi:

| Bảng | Nội dung | Ai đọc |
|---|---|---|
| `drill_session` | 2.1 | `huan_luyen`; học viên đọc buổi của mình (không có `fault_commitment` chi tiết) |
| `drill_roster` | 2.2 | `huan_luyen` |
| `drill_fault_plan` | 2.7 kèm muối | Chỉ `huan_luyen`, chỉ sau `ket_thuc` hoặc `chua_hoan_tat` |
| `drill_inject_log` | Mọi `DrillInject` đã áp dụng | `huan_luyen` |
| `drill_recorded_outbound` | 2.16 | `huan_luyen`; học viên xem mục "đã ghi lại" của buổi |
| `drill_report` | 2.10 dạng JSON | Theo contracts/drill-room.md mục 4 |
| `drill_comparison` | 2.11 | `huan_luyen` |

## 5. Vòng đời buổi diễn tập

```text
soan ──start (huan_luyen; ghi cam kết)──▶ dang_chay ⇄ tam_dung   (pause, resume; khởi động lại máy → tam_dung, lý do khoi_dong_lai)
dang_chay | tam_dung ──end khi đã phát hết dòng thời gian──▶ ket_thuc
dang_chay | tam_dung ──end trước khi phát hết──▶ chua_hoan_tat
ket_thuc | chua_hoan_tat ──reveal (khớp cam kết)──▶ (giữ trạng thái, faults_revealed = True)
```

`seek` chỉ cho ở `dang_chay` hoặc `tam_dung` và chỉ tua tới (như F04). Chỉ một buổi `dang_chay` hoặc `tam_dung` trong một phòng diễn tập.
Buổi `chua_hoan_tat` không chọn được trong phép so.

## 6. Cách tính

Công thức của TTO, mức sau quyết định của người, lỗi gộp và xếp loại lỗi cài ở contracts/scoring.md. Mọi phép tính là hàm thuần trên
`(nhật ký của buổi, nhãn, FaultPlan đã công bố hoặc rỗng)`.

## 7. Bản ghi nhật ký mới (đề nghị chủ F02 thêm vào danh mục)

Mọi bản ghi dưới đây chỉ có trong nhật ký của phòng diễn tập.

| Hành động | Tác nhân | Payload (không dữ liệu cá nhân) |
|---|---|---|
| `DRILL:CREATED` | `human` | `session_id`, `scenario_id`, `variant`, `twin_id`, `twin_version`, `trainer_alias` |
| `DRILL:ROSTER_IMPORTED` | `human` | `session_id`, số học viên, danh sách bí danh và vai |
| `DRILL:STARTED` | `human` | `session_id`, `fault_commitment`, `code_commit`, `scoring_version` |
| `DRILL:PAUSED` | `human` hoặc `system` | `session_id`, giờ kịch bản, lý do (`nguoi_huan_luyen` \| `khoi_dong_lai`) |
| `DRILL:RESUMED` | `human` | `session_id`, giờ kịch bản |
| `DRILL:SEEKED` | `human` | `session_id`, từ, tới (giờ kịch bản), số phần tử đã tiêm ngay |
| `DRILL:INJECTED` | `human` | `session_id`, `inject_id`, `kind`, giờ kịch bản (nội dung tin đã che số) |
| `DRILL:CALLBACK_ROLEPLAY` | `human` | `session_id`, `incident_id`, bí danh học viên |
| `DRILL:ENDED` | `human` | `session_id`, trạng thái cuối, `scenario_reached_s` |
| `DRILL:FAULTS_REVEALED` | `human` | `session_id`, danh sách lỗi, muối, băm kiểm lại |
| `DRILL:REVEAL_REJECTED` | `human` | `session_id`, băm tính được, `fault_commitment` |
| `DRILL:REPORT_EXPORTED` | `human` | `session_id` hoặc mã phép so, băm gói xuất, kết quả bộ kiểm câu chữ |
| `DRILL:TRAINEE_WITHDRAWN` | `human` | `session_id`, bí danh |

Thao tác của học viên (duyệt, sửa, gộp, giao đội) dùng bản ghi sẵn có của F13, F14 trong nhật ký của phòng diễn tập. Sự kiện tiêm theo
dòng thời gian không ghi `DRILL:INJECTED`; chúng sinh bản ghi của tính năng sở hữu với tác nhân `drill-script`.

## 8. Cấu hình và tệp dữ liệu

| Biến | Mặc định | Dùng cho |
|---|---|---|
| `CUUNAN_RUN_MODE` | `ops` | `ops` hoặc `drill` |
| `CUUNAN_DRILL_PORT` | `8200` | Cổng của phòng diễn tập |
| `CUUNAN_DRILL_DATA_DIR` | `<state_dir>/drill` | Cơ sở dữ liệu và nhật ký của phòng diễn tập |
| `CUUNAN_DRILL_MIN_GROUP` | 3 [Mục tiêu] | Cỡ nhóm tối thiểu để hiện số tổng hợp nhóm |
| `CUUNAN_DRILL_SMALL_CELL` | 5 [Mục tiêu] | Ngưỡng che ô nhỏ của lớp nhóm dễ tổn thương |
| `CUUNAN_DRILL_MAX_TRAINEES` | 30 [Mục tiêu] | Số học viên tối đa một buổi |

| Tệp | Nội dung |
|---|---|
| `data/drill-templates/D<n>-…/template.json`, `phrases.jsonl` | Mẫu kịch bản và ngân hàng cách diễn đạt đã rà |
| `data/scenarios/D<n>-…-<A\|B>/` | Biến thể: tệp của F04 cộng `drill.json`, `injects.jsonl`, `callbacks.jsonl`, `extraction_script.jsonl` |
| `data/drills/fault-presets/*.json` | Danh sách lỗi soạn sẵn cho học phần (không phục vụ qua API) |
| `data/drills/wording-blocklist.txt` | Danh sách cụm cấm của bộ kiểm câu chữ |
| `data/drills/demo-identities.md` | Bí danh và mã đăng nhập demo HL-01, HV-01…HV-05, chỉ nhận ở phòng diễn tập (tới khi F26 có vai `huan_luyen`) |
| `data/twins/<ward_code>/twin.json` và các lớp | Bản sao số |
| `docs/hoc-lieu/<ma>/` | Học phần (2.15); `docs/hoc-lieu/mau-dong-y.md` mẫu văn bản đồng ý |
