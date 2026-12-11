# Mô hình dữ liệu (Phase 1): F37 — Vòng học có quản trị

**Ngày**: 2026-12-10 | **Chủ spec**: Tiến (theo #2) | **Spec**: [spec.md](./spec.md)

Mã mới nằm ở `backend/src/cuunan/learning/`. Bộ chiếu nhãn chạy trong tiến trình `cuunan-api`; cổng, chạy bóng, dựng tập và báo cáo chạy
bằng lệnh `cuunan-learning` (contracts/learning-cli.md). Huấn luyện nằm ở dự án riêng `tools/training/` (research.md R-10). Mọi hợp đồng
kế thừa `Strict` (`extra="forbid"`, đóng băng) như hợp đồng miền.

## 1. Hợp đồng đã có mà F37 dùng

| Hợp đồng | Của | F37 dùng thế nào |
|---|---|---|
| `DecisionLogEntry` | F02 | Nguồn của bộ chiếu nhãn; F37 thêm trường `release_id` và các bản ghi ở mục 7 |
| `OverrideLabel` | F13 | Mở rộng thành nhãn vận hành (mục 2.1); trạng thái ban đầu giữ `NHAN_VAN_HANH_CHUA_RA` |
| `ExtractedRequest`, `TriageDecision` | F01 | Giá trị máy của nhãn; đầu ra của chạy bóng có cùng lược đồ |
| `LlmFields` | F07 (`extraction/llm.py:39`) | Mục tiêu học của tập huấn luyện; thành phần `prompt` của bản phát hành băm lược đồ này |
| `ProposedAction`, `PolicyVerdict` | F01, F18 | Bật và quay về bản phát hành |
| `CallbackResult` | F01 (`domain/enums.py:99`) | Giá trị người của nhãn `KET_QUA_GOI_LAI` |
| Sổ đóng băng `eval/FROZEN.md`, `data/scenarios/frozen.json` | F24, F04 | Chỉ mục loại trừ theo tin (research.md R-08) |
| Bản tóm tắt lượt chạy `eval/run_summary.py`, `eval/stats.py`, `eval/tto.py` | F24 | Số đo của cổng và báo cáo công bằng |

## 2. Hợp đồng mới (`backend/src/cuunan/learning/models.py`)

### 2.1 `OperationalLabel` (mở rộng `OverrideLabel` của F13)

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| `label_id` | `str` | `lbl-<ledger_seq>-<field>`; duy nhất |
| `kind` | `LabelKind` | `DOI_MUC`, `BAC_BO`, `SUA_TRUONG`, `TACH`, `GOP` (F13); `KET_QUA_GOI_LAI`, `KET_QUA_THUC_DIA` (mới) |
| `incident_id`, `ledger_seq` | `str`, `int` | trỏ về bản ghi nhật ký gốc; `(ledger_seq, field)` duy nhất |
| `field` | `str` | tên trường với `SUA_TRUONG`; `_` với loại khác |
| `system_value`, `human_value` | `str` | JSON chuẩn hóa của giá trị; khác nhau (bản ghi bằng nhau bị bỏ, research.md R-04) |
| `reason_masked` | `str` | đã che; không chứa chuỗi có dáng số điện thoại (F13) |
| `message_ids` | `tuple[str, ...]` | mã tin gắn với sự vụ lúc ghi; dùng để dựng tập, không chứa văn bản |
| `actor_id` | `str` | mã, không họ tên |
| `origin_at` | `datetime` | giờ gốc của thao tác (giờ trên nút khi `source = nut_bien`) |
| `rules_version`, `model_version` | `str` | (F13) |
| `release_id` | `str \| None` | bản đang chạy lúc quyết định; `None` khi là bản khởi đầu |
| `source` | `Literal["van_hanh", "che_do_bong", "phat_lai", "nut_bien"]` | |
| `node_id` | `str \| None` | bắt buộc khi `source = nut_bien` |
| `legal_basis` | `str` | cơ sở của việc xử lý gốc |
| `allowed_purposes` | `frozenset[Literal["danh_gia", "huan_luyen"]]` | luôn có `danh_gia`; `huan_luyen` theo research.md R-09 |
| `batch_id` | `str \| None` | gán khi đóng lô |
| `status` | `LabelStatus` | vòng đời ở mục 5.1 |

### 2.2 `LabelBatch` và `BatchSampleItem`

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| `batch_id` | `str` | `lo-<năm>W<tuần>-<mã xã>` |
| `iso_week`, `commune_code` | `str`, `str` | mã xã mới |
| `label_count` | `int` | ≥ 1 |
| `editor_ids` | `frozenset[str]` | mọi `actor_id` của nhãn trong lô |
| `sample_seed` | `int` | research.md R-07 |
| `sample_size` | `int` | `max(20, ceil(0,1 × n))`, ≤ n |
| `reviewer_id` | `str \| None` | vai `kiem_nhan`; không thuộc `editor_ids` |
| `wrong_rate` | `float \| None` | `sai / (đúng + sai)` |
| `status` | `Literal["CHO_RA", "DANG_RA", "CAN_RUT_THEM", "DAT", "BI_LOAI"]` | mục 5.2 |

`BatchSampleItem`: `batch_id`, `label_id`, `verdict` (`dung`, `sai`, `khong_ro`, hoặc `None` khi chưa chấm), `note_masked`, `reviewer_id`, `at`.

### 2.3 `TrainingDataset`

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| `dataset_id` | `str` | `ds-<sha256[:12]>` |
| `sha256` | `str` | băm của tệp JSONL đã sắp xếp theo `label_id` |
| `purpose` | `Literal["huan_luyen", "danh_gia"]` | `huan_luyen` cần cơ sở pháp lý cho nhãn từ dữ liệu thật |
| `batches` | `tuple[tuple[str, str], ...]` | `(batch_id, sha256 của danh sách nhãn trong lô)` |
| `masker_version` | `str` | phiên bản bộ che |
| `counts_by_kind`, `counts_by_source` | `dict[str, int]` | |
| `excluded` | `dict[ExclusionReason, int]` | lý do ở research.md R-08 |
| `scan` | `ScanResult` | `{shape_hits: int, exact_hits: int, by_type: dict[str, int]}`; cả hai bằng 0 mới có tập |
| `legal_basis_ref` | `str \| None` | mã dòng DPIA khi `purpose = huan_luyen` |
| `built_by`, `built_at` | `str`, `datetime` | `ky_su_ai` |
| `params` | `dict[str, str]` | tham số dựng (khoảng tuần, xã, loại nhãn); cùng kho, cùng tham số cho cùng `sha256` |

Một dòng của tệp JSONL: `{"label_ids": [...], "messages": [{"role": "system", "content": <lời nhắc>}, {"role": "user", "content": <văn
bản đã che>}, {"role": "assistant", "content": <JSON của LlmFields>}]}`. Không có mức ưu tiên hay mã đội.

### 2.4 `TrainingRun`

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| `run_id` | `str` | |
| `dataset_sha256` | `str` | trỏ tới một `TrainingDataset` có `purpose = huan_luyen` |
| `base_model` | `{name, sha256, license}` | `license` ∈ danh sách cho phép (`Apache-2.0`, `MIT`, …) |
| `code_commit` | `str` | commit của `tools/training/` |
| `params` | `dict[str, str \| int \| float]` | hạng LoRA, alpha, tốc độ học, số vòng, độ dài chuỗi |
| `seed`, `deterministic` | `int`, `bool` | |
| `hardware` | `{gpu, driver, cuda}` | |
| `network_probe` | `Literal["chan"]` | lượt chỉ được ghi khi kiểm mạng thấy bị chặn |
| `started_at`, `ended_at` | `datetime` | |
| `output` | `{gguf_sha256, quant, llama_cpp_version}` | |

### 2.5 `ModelRelease`, `ReleaseComponent`, `ReleaseManifest`

`ReleaseComponent`: `kind` (`llm_local`, `llm_cloud`, `prompt`, `triage_params`, `fusion_params`, `asr`, `vision`), `name`, `sha256`,
`license` (SPDX), `path` (tương đối trong thư mục bản), `opaque` (`True` chỉ với `llm_cloud`), `training_run_id` (`str | None`).

`ReleaseManifest`: `components` (sắp xếp theo `kind`, `name`), `ruleset_version`, `policy_version`; băm SHA-256 của JSON chuẩn hóa (research.md
R-02) là `sha256` của bản. `ruleset_version`, `policy_version` nằm ngoài phần được băm.

| Trường của `ModelRelease` | Kiểu | Ràng buộc |
|---|---|---|
| `release_id` | `str` | `rel-YYYYMMDD-<sha256[:8]>` |
| `sha256` | `str` | băm bảng kê; duy nhất |
| `manifest` | `ReleaseManifest` | |
| `proposed_by`, `proposed_at` | `str`, `datetime` | `ky_su_ai` |
| `change_class` | `Literal["LON", "NHO"] \| None` | do cổng xếp (research.md R-13); người đề nghị không gửi |
| `base_release_id` | `str \| None` | bản đang chạy lúc đăng ký, dùng để so |
| `status` | `ReleaseStatus` | mục 5.3 |
| `revoked_reason` | `str \| None` | bắt buộc khi `THU_HOI_AN_TOAN` |

`ReleaseComponents` (chỉ trong bộ nhớ, không lưu): bộ thành phần đã nạp mà `ReleaseResolver.current()` trả: `release_id`, `llm_model`
(tên trong Ollama), `cloud_models`, `prompt_text`, `prompt_version`, `triage_weights`, `p2_min_u`, `wait_saturate_min`, `fusion_key_weights`,
`fusion_penalties`, `dedup_radius_m`, `dedup_window_min`, `dedup_text_threshold`. Bản khởi đầu lấy đúng các hằng số hiện có (mục 6).

### 2.6 `GateRun` và `GateStep`

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| `gate_id` | `str` | |
| `release_sha256`, `baseline_release_id` | `str`, `str \| None` | |
| `steps` | `tuple[GateStep, ...]` | đúng 8 bước, đúng thứ tự research.md R-11 |
| `verdict` | `Literal["DAT", "DO"]` | `DAT` khi mọi bước trừ `phan_loai` là `dat` |
| `started_at`, `ended_at`, `run_by` | | |

`GateStep`: `name` (`giay_phep`, `hoi_quy`, `bat_bien`, `red_team`, `pass5`, `p1_dong_bang`, `phan_loai`, `the_mo_hinh`), `result` (`dat`, `do`,
`bo_qua_can_mang`, `chua_chay`), `metrics` (`dict[str, float | int | str]`), `artifact_path`, `artifact_sha256`, `details` (với
`p1_dong_bang`: danh sách `{case_id, run, candidate_priority, differing_fields}`).

### 2.7 `ShadowRun` và `ShadowResult`

| Trường của `ShadowRun` | Kiểu | Ràng buộc |
|---|---|---|
| `shadow_id` | `str` | |
| `candidate_release_id`, `active_release_id` | `str`, `str` | |
| `started_at`, `ended_at` | `datetime`, `datetime \| None` | |
| `message_count` | `int` | chỉ tin thật (không `phat_lai`, không diễn tập) |
| `pauses` | `tuple[{from, to, reason}, ...]` | `tai_cao`, `loi_ung_vien`, `nguoi_dung` |
| `status` | `Literal["DANG_CHAY", "TAM_DUNG", "DU", "CHUA_DU", "DUNG"]` | mục 5.4 |
| `report_path`, `report_sha256` | | báo cáo bóng (AC-F37-24) |

`ShadowResult`: `shadow_id`, `message_id`, `real_incident_id`, `extracted` (`LlmFields` hay `None` khi rơi về quy tắc), `source`, `candidate_priority`,
`latency_ms`, `error`. Không có văn bản tin.

### 2.8 `ReleaseApproval`

`release_id`, `approver_id`, `approver_name` (tên hiện trong nhật ký theo spec), `decision` (`duyet`, `tu_choi`), `reason`, `at`. Ràng buộc:
`approver_id ≠ proposed_by`; `duyet` chỉ khi kết quả cổng mới nhất cho `sha256` là `DAT` và lượt bóng `DU` với thay đổi lớn.

### 2.9 `ReleaseActivation`

`activation_id`, `release_id`, `site` (`server` hay mã nút), `kind` (`bat`, `quay_ve`), `from_release_id`, `actor_id`, `reason`, `phase`
(`started`, `completed`, `failed`), `started_at`, `completed_at`.

### 2.10 `DriftReport`

`day`, `commune_code`, `release_id`, `metrics` (danh sách `{name, value, baseline, n, alert}`; `name` ∈ `psi:<trường>`, `rules_fallback_rate`,
`escalation_rate`, `human_review_rate`, `override_rate`), `alerts` (tên số đo vượt ngưỡng).

### 2.11 `FairnessReport` và `FairnessCell`

`period_start`, `period_end`, `release_id`, `in_flood_season` (`bool`), `cells`. `FairnessCell`: `pair` (`dau`, `mien`, `khoang_cach`,
`nguoi_bao`), `group` (`khong_dau`, `co_dau`, `bac`, `trung`, `nam`, `xa_gan`, `xa_xa`, `bao_ho`, `tu_bao`), `n_incidents`, `undertriage_rate`,
`undertriage_ci`, `tto_median_s`, `tto_ci`, `insufficient` (`n < 20`), `flag_gap` (khoảng tin cậy hai nhóm không chồng nhau).

## 3. Thay đổi ở hợp đồng của tính năng khác (mỗi dòng có việc riêng; cùng chủ spec trừ các dòng ghi chủ khác)

| Chỗ | Thay đổi | Chủ |
|---|---|---|
| `OverrideLabel` | các trường (tùy chọn) và loại ở mục 2.1 | F13 (Tiến) |
| `ProposedAction.action` | thêm `BAT_BAN_PHAT_HANH`, `QUAY_VE_BAN_PHAT_HANH`, payload `{release_id, site, reason}` | F01 (Minh Ngô) |
| `DecisionLogEntry` | thêm `release_id: str \| None`; các bản ghi ở mục 7 | F02 (Minh Ngô) |
| Luật chính sách | luật phát hành mô hình mới (số do chủ F18 cấp), research.md R-15 | F18 (Minh Ngô) |
| Bảng quyền | vai `hoi_dong_mo_hinh`, `ky_su_ai`, `kiem_nhan`; thao tác `learning.*` (contracts/learning-api.md mục 1) | F26 (Hiếu Ngô) |
| Trích xuất | `ExtractionService` lấy lời nhắc, mô hình từ `ReleaseResolver`; ghi `release_id` | F07 (Luân) |
| Gộp trùng | `KEY_WEIGHTS`, mức phạt đọc từ `ReleaseComponents` | F09 (Luân) |
| Xếp mức | `WEIGHTS`, `P2_MIN_U`, `WAIT_SATURATE_MIN` đọc từ `ReleaseComponents`; sàn P1 và luật tính mạng giữ trong mã | F11 (Minh Ngô) |
| Bộ chạy đánh giá | `eval/e2e_runner.py`, `eval/provider.py` nhận `CUUNAN_RELEASE_OVERRIDE` | F24 (Luân) |
| Gói minh bạch | dòng DPIA `cai_thien_mo_hinh`; `transparency_pack.py check --model-card <tệp>` | F28 (Luân) |
| Vết | thuộc tính `release_id` trên vết của mỗi tin | F25 (Hiếu Nguyễn) |
| Nút biên | kênh tải xuống bản phát hành (mới, AC-F34-30); lệnh `cuunan-edge release rollback` chỉ `chi_huy` của xã; sự kiện `release.rolled_back`; bản ghi `MODEL:NODE_APPLIED` | F34 (Hiếu Ngô) |
| Diễn tập | không chạy bộ chiếu; chỉ dùng bản `DA_DUYET`, `DANG_CHAY`, `DA_THAY` | F35 (Luân) |
| Bàn trực | thanh trên hiện mã bản đang chạy, "chưa có bản phát hành đã duyệt" | F12 (Tiến) |
| CSDL, CI | tệp di chuyển cho mục 4; CI chạy `tools/check_licenses.py` trên khóa của `tools/training/` | F27 (Hiếu Nguyễn) |

## 4. Bảng Postgres (F27 bật Postgres từ GĐ2)

| Bảng | Cột chính | Ghi chú |
|---|---|---|
| `learning_label` | các trường của 2.1 | Duy nhất `(ledger_seq, field)`; chỉ mục `(status, batch_id)`, `(commune_code, origin_at)` |
| `learning_label_cursor` | `id = 1`, `last_seq`, `updated_at` | Một dòng; cập nhật trong cùng giao dịch với nhãn |
| `learning_batch` | các trường của 2.2 | |
| `learning_batch_sample` | các trường của `BatchSampleItem` | Khóa `(batch_id, label_id)` |
| `learning_dataset` | các trường của 2.3 | Duy nhất `sha256` |
| `learning_training_run` | các trường của 2.4 | |
| `model_release` | các trường của 2.5 trừ thành phần | Duy nhất `sha256` |
| `model_release_component` | `release_id` + các trường của `ReleaseComponent` | Khóa `(release_id, kind, name)` |
| `model_release_active` | `site`, `release_id`, `version`, `activated_at` | Khóa `site`; `version` tăng mỗi lần đổi (bộ phân giải đọc) |
| `model_gate_run` | các trường của 2.6 trừ bước | |
| `model_gate_step` | `gate_id` + các trường của `GateStep` | Khóa `(gate_id, name)` |
| `model_shadow_run` | các trường của 2.7 | Chỉ một lượt `DANG_CHAY` hay `TAM_DUNG` mỗi bản ứng viên |
| `model_shadow_result` | các trường của `ShadowResult` | Khóa `(shadow_id, message_id)`; xóa theo hạn lưu của F28 |
| `model_release_approval` | các trường của 2.8 | Duy nhất `(release_id, approver_id)` |
| `model_release_activation` | các trường của 2.9 | Trigger chặn `DELETE` |
| `learning_drift_report` | `day`, `commune_code`, `release_id`, `metrics` (JSONB) | Khóa `(day, commune_code)` |
| `learning_fairness_report` | `period_start`, `period_end`, `release_id`, `cells` (JSONB) | |

## 5. Vòng đời

### 5.1 Nhãn

```text
(bộ chiếu) → NHAN_VAN_HANH_CHUA_RA ──(lô DAT, nhãn không bị chấm sai)──► DA_RA_DAT
                     │                 ──(nhãn bị chấm sai trong mẫu)──────► DA_RA_SAI
                     │                 ──(lô BI_LOAI)───────────────────────► LO_BI_LOAI
                     └──(phản đối, yêu cầu xóa)──► BI_LOAI_TRU      (mọi trạng thái)──(hết hạn lưu)──► DA_XOA
Chỉ DA_RA_DAT có huan_luyen trong allowed_purposes mới vào tập huấn luyện. DA_RA_SAI, LO_BI_LOAI vẫn vào tập đánh giá kèm cờ.
DA_XOA: xóa system_value, human_value, reason_masked, message_ids; giữ label_id, kind, ledger_seq.
```

### 5.2 Lô nhãn

```text
(đóng tuần) → CHO_RA ──(giao người rà)──► DANG_RA ──(chấm xong, sai ≤ 5%)──► DAT
                                              │──(chấm xong, sai > 5%)──► BI_LOAI
                                              └──(khong_ro > 30%)──► CAN_RUT_THEM ──(rút thêm)──► DANG_RA
```

### 5.3 Bản phát hành

```text
(đăng ký) → UNG_VIEN ──(chạy cổng)──► DANG_QUA_CONG ──(DO)──► CONG_DO ──(sửa = đăng ký bản mới)
                                           │──(DAT, NHO)──► CHO_DUYET
                                           └──(DAT, LON)──► DANG_CHAY_BONG ──(DU)──► CHO_DUYET
                                                                   └──(CHUA_DU, P1 bị hạ)──► BI_TU_CHOI
CHO_DUYET ──(đủ người duyệt)──► DA_DUYET ──(bật)──► DANG_CHAY ──(bật bản khác)──► DA_THAY ──(quay về)──► DANG_CHAY
CHO_DUYET ──(một người từ chối)──► BI_TU_CHOI
DA_DUYET, DANG_CHAY, DA_THAY ──(hội đồng thu hồi)──► THU_HOI_AN_TOAN (kết thúc; nếu đang chạy thì phải quay về trước)
```

### 5.4 Lượt chạy bóng

```text
(bắt đầu) → DANG_CHAY ⇄ TAM_DUNG (tải cao, lỗi ứng viên)
DANG_CHAY ──(≥ 7 ngày và ≥ 200 tin)──► DU
DANG_CHAY, TAM_DUNG ──(28 ngày chưa đủ)──► CHUA_DU
DANG_CHAY, TAM_DUNG ──(người dừng)──► DUNG
```

## 6. Bản khởi đầu (thành phần lấy từ mã hiện có)

| Thành phần | Giá trị hiện tại | Chỗ trong mã |
|---|---|---|
| `llm_local` | `qwen3:1.7b` (máy dev) khi `llm_provider = ollama`; mặc định `none` thì không có | `backend/src/cuunan/config.py:46,48` |
| `llm_cloud` | `claude-haiku-5-5`, `claude-opus-5-5` khi `llm_provider = anthropic` | `backend/src/cuunan/config.py:49-50` |
| `prompt` | `extract-v2`, lời nhắc hệ thống, lược đồ `LlmFields` | `backend/src/cuunan/extraction/llm.py:21,39` |
| `triage_params` | `WEIGHTS`, `P2_MIN_U = 40.0`, `WAIT_SATURATE_MIN = 360.0`, `mcda-v2` | `backend/src/cuunan/triage/scoring.py:39-50` |
| `fusion_params` | `GROUP_MISMATCH_PENALTY = 0.4`, `COUNT_MISMATCH_PENALTY = 0.2`, `KEY_WEIGHTS`; `dedup_radius_m = 800`, `dedup_window_min = 1440`, `dedup_text_threshold = 0.55` | `backend/src/cuunan/fusion/dedup.py:48-51`, `backend/src/cuunan/config.py:62-64` |

Bản khởi đầu chỉ chứa thành phần mô hình của nhà cung cấp đang cấu hình (research.md R-03), như `ExtractionService` hiện chỉ dùng một nhà cung cấp:
`llm_provider = ollama` cho `llm_local`, `anthropic` cho `llm_cloud`, `none` cho không thành phần mô hình nào (chỉ quy tắc). Bản khởi đầu
không có `release_id` (ghi `None`) và luôn có sẵn khi bảng `model_release_active` rỗng (AC-F37-28).

## 7. Bản ghi nhật ký mới (đề nghị chủ F02 thêm vào danh mục)

| Hành động | Tác nhân | Payload (không văn bản tin, không số liên lạc, không họ tên) | Khi nào |
|---|---|---|---|
| `LABEL:BATCH_CLOSED` | `system` / `learning` | `batch_id`, `label_count`, `sample_size`, `sample_seed` | đóng lô cuối tuần |
| `LABEL:BATCH_AUDITED` | `kiem_nhan` | `batch_id`, `wrong_rate`, `status` | chấm xong lô |
| `LABEL:EXCLUDED` | `system` / `learning` | `label_ids`, `reason` | phản đối, yêu cầu xóa |
| `DATASET:BUILT` | `ky_su_ai` | `dataset_id`, `sha256`, `purpose`, `counts`, `excluded` | dựng tập |
| `DATASET:REFUSED` | `ky_su_ai` | `reason` (`quet_thay_pii`, `chua_co_co_so_phap_ly`), số đếm | bộ quét hay cơ sở pháp lý chặn |
| `TRAINING:RECORDED` | `ky_su_ai` | `run_id`, `dataset_sha256`, `base_model.sha256`, `output.gguf_sha256` | nạp hồ sơ huấn luyện |
| `MODEL:CANDIDATE_REGISTERED` | `ky_su_ai` | `release_id`, `sha256`, `components[kind, name, sha256]` | đăng ký |
| `MODEL:CANDIDATE_REFUSED` | `ky_su_ai` | `reason` (`giay_phep`, `sai_ma_bam`, `thieu_ho_so`) | đăng ký bị từ chối |
| `MODEL:GATE_RESULT` | `ky_su_ai` | `gate_id`, `release_id`, `verdict`, `[step, result]`, `change_class` | xong cổng |
| `MODEL:SHADOW_STARTED`, `MODEL:SHADOW_ENDED` | `ky_su_ai` | `shadow_id`, `release_id`, `status`, `message_count` | chạy bóng |
| `MODEL:RELEASE_APPROVED`, `MODEL:RELEASE_REJECTED` | `hoi_dong_mo_hinh` | `release_id`, `approver_id`, `reason` | duyệt |
| `MODEL:ACTIVATED` | `hoi_dong_mo_hinh` | `release_id`, `sha256`, `site`, `from_release_id`, `phase` | bật |
| `MODEL:ROLLED_BACK` | `hoi_dong_mo_hinh`, `chi_huy` | `release_id`, `sha256`, `site`, `from_release_id`, `reason`, `phase` | quay về |
| `MODEL:NODE_APPLIED` | `system` (nút) | `node_id`, `release_id`, `sha256` | nút áp dụng một bản (bật theo `release.activated`, hoặc áp dụng `release.revoked`); đi lên bằng cùng đường với `MODEL:ROLLED_BACK` |
| `MODEL:REVOKED` | `hoi_dong_mo_hinh` | `release_id`, `reason` | thu hồi vì an toàn |
| `DRIFT:ALERT` | `system` / `learning` | `day`, `commune_code`, `metric`, `value`, `baseline` | vượt ngưỡng |
| `DRIFT:CONFIG_SET` | `quan_tri` | `key`, `from`, `to`, `approved_by` | đổi ngưỡng, lịch mùa lũ |
| `FAIRNESS:REPORT_BUILT` | `system` / `learning` | `period`, `release_id`, `flags` | dựng báo cáo tuần |

## 8. Cấu hình và tệp dữ liệu

| Khóa (`CUUNAN_` …) | Mặc định | Ghi chú |
|---|---|---|
| `LEARNING_ENABLED` | `false` | bật bộ chiếu nhãn và tác vụ hằng ngày; `false` ở `run_mode = drill` bất kể giá trị |
| `LEARNING_DIR` | `<state_dir>/learning` | tập, hồ sơ, kết quả cổng; ngoài kho Git |
| `RELEASE_DIR` | `<state_dir>/releases` | thư mục bản, ghi một lần |
| `RELEASE_OVERRIDE` | rỗng | chỉ cho tiến trình con của cổng và bộ chạy đánh giá; từ chối ở `run_mode = ops` |
| `RELEASE_SIGNING_KEY_FILE` | rỗng | khóa Ed25519 ký gói cho nút; rỗng thì không phát hành tới nút |
| `LEARNING_LEGAL_BASIS` | rỗng | mã dòng DPIA cho mục đích huấn luyện (research.md R-09) |
| `LEARNING_SAMPLE_RATE`, `LEARNING_SAMPLE_MIN`, `LEARNING_MAX_WRONG_RATE` | `0.1`, `20`, `0.05` | `[Mục tiêu]` |
| `SHADOW_MIN_DAYS`, `SHADOW_MIN_MESSAGES`, `SHADOW_MAX_DAYS`, `SHADOW_MAX_P95_RATIO` | `7`, `200`, `28`, `1.1` | `[Mục tiêu]` |
| `DRIFT_PSI_ALERT`, `DRIFT_MIN_DAILY` | `0.2`, `50` | `[Mục tiêu]` |
| `FAIRNESS_MIN_CELL`, `FAIRNESS_FAR_MINUTES` | `20`, `60` | `[Mục tiêu]` |
| `FLOOD_SEASON_MONTHS` | `9,10,11,12` | theo tỉnh, Vai A xác nhận |
| `MODEL_COUNCIL` | rỗng | danh sách mã người của hội đồng; F26 cấp vai, khóa này chỉ để kiểm chéo |

| Tệp | Nội dung |
|---|---|
| `backend/src/cuunan/learning/params/bootstrap.json` | thành phần của bản khởi đầu (mục 6), sinh từ hằng số, kiểm thử so khớp |
| `data/reference/tinh-mien.csv` | mã tỉnh → miền (Bắc, Trung, Nam) cho báo cáo công bằng |
| `tools/training/` | dự án huấn luyện riêng: `pyproject.toml`, `uv.lock`, `preflight.py`, `train.py`, `export_gguf.py`, `README.md` |
| `eval/learning/ung-vien-cai-loi/` | bộ ứng viên cài lỗi cho kiểm thử cổng (lời nhắc và tham số; không trọng số) |
