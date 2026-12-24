# Hợp đồng dòng lệnh: `cuunan-replay` và bảng chỉ số

**Tính năng**: F04 | **Đối chiếu mã**: commit `f79e2cc` (`backend/src/cuunan/replay/cli.py`,
`backend/src/cuunan/replay/evaluate.py:114-138`)

## Lệnh

```bash
uv run cuunan-replay [--scenario <mã>] [--limit N] [--provider none|ollama|…] [--speed X] [--queue] [--json]
```

- Phát kịch bản bằng `run_sync` (không chờ theo nhịp), rồi chấm và in bảng chỉ số.
- `--speed X` (F04 T048, thêm 17/12): phát theo nhịp kịch bản ở tốc độ `X` (> 0, ví dụ 600) bằng luồng phát của
  diễn tập, chờ phát hết rồi chấm. Dùng để đo AC-F04-25 khi mô hình chạy trực tiếp chậm hơn nhịp tin.
- Mã thoát: `0` khi không có lỗi tiêm; `1` khi có ít nhất một lỗi tiêm (`replay_errors` khác rỗng); `2` khi không
  thấy kịch bản, hoặc khi tập giữ riêng khác hay chưa có trong sổ `eval/FROZEN.md` (T033: dừng trước khi phát, không in số
  nào). Sau T014: lời từ chối kho đã dùng không xảy ra vì mỗi lần chạy lệnh là một trung tâm mới.
- `--warm-cache` (F07 T047): bắt buộc có `--provider` khác `none` (mã thoát `2`); sau khi phát, còn tin nào không có kết quả của
  mô hình thì báo số tin và mã thoát `1`, để biết bộ đệm cho demo offline chưa đủ.

## Bảng chỉ số (`--json`)

Khóa hiện có (giữ nguyên tên vì CI và slide đang đọc): `messages`, `incidents_system`, `incidents_gold`,
`p1_recall`, `p1_precision`, `p1_missed`, `incident_p1_recall`, `incident_p1_precision`, `incident_p1_missed`,
`urgency_accuracy`, `abstained_rate`, `dedup_pairwise` (`precision`, `recall`, `f1`),
`duplicate_handling` (số tin trùng đã gộp, chỉ gắn cờ, trôi mất; số cờ và cờ sai), `location_commune_accuracy`,
`location_resolved_rate`, `vulnerable_micro`, `stale_flag_recall`, `extraction_sources`, `escalation_rate` (F07 T042),
`needs_review_rate`, `ledger_entries`,
`ledger_valid`; CLI thêm `replay_errors`, `llm_provider`, `llm_cache_entries`.

Khóa mới: xem `data-model.md` mục 5. GĐ0 bắt buộc có `scenario`, `dataset_role`, `label_review_status`, `warning`
(T019). Ví dụ phần đầu của bảng chỉ số S1 sau T019:

```json
{"scenario": "S1-dong-dak-lak-2025-11", "dataset_role": "phat_trien",
 "label_review_status": "CHUA_RA_SOAT",
 "warning": "Số trên tập phát triển, nhãn chưa rà; không dùng làm kết quả",
 "messages": 77, "...": "..."}
```

Khóa GĐ1 đã có (PR #115, chưa gộp; F24 đọc được):

- `scoring`: `"at_arrival"` khi lệnh có ảnh chụp mức sau từng tin (`cuunan-replay` luôn có), `"final_state"` khi gọi
  `evaluate(center, scenario)` không kèm ảnh chụp. Khi `at_arrival`, các khóa mức ở gốc bảng (`p1_recall`,
  `p1_precision`, `p1_missed`, `p1_undertriage_rate`, `urgency_accuracy`, `abstained_rate`,
  `true_downgraded_as_suspect`) chấm theo mức của sự vụ ngay sau từng tin; `final_state` là cùng các khóa đó chấm
  theo trạng thái cuối. `incident_p1_*` luôn theo trạng thái cuối.
- `p1_undertriage_rate`: tin nhãn P1 mà hệ thống không xếp P1 (kể cả chuyển người duyệt) trên số tin nhãn P1.
- `field_f1`: `vulnerable`, `hazards` (micro-F1 theo nhãn); `people_count`, `water_trend`, `reporter_is_victim`,
  `ward_code` (kiểu điền khe: sai giá trị tính cả FP và FN; `khong_ro` coi như không điền); `null` khi không có gì
  để chấm.
- `true_downgraded_as_suspect`: `{count, msg_ids}`, ca thật xếp thấp hơn nhãn (nhãn P1 mà không P1; nhãn P2 mà P3)
  trong khi tin là chia sẻ lại, báo đã an toàn, hoặc sự vụ có độ tin cậy dưới 0,25. Mục tiêu 0 là `[Mục tiêu]`.
- `frozen_hash_ok` (T033, thêm 24/12): `true` khi tập giữ riêng khớp sổ đóng băng, `null` với tập khác. Hàm chấm ném
  `FrozenMismatchError` khi lệch, nên không bao giờ có bảng chỉ số với giá trị `false`.
- `unlabeled_msg_ids`, `not_injected_msg_ids`: mã tin kịch bản thiếu nhãn; mã có trong tin hay nhãn mà không được
  tiêm (kể cả do `--limit`).
- `replay_lag` (chỉ khi có `--speed`, thêm 17/12): `{speed, max_lag_s, late_count, late_threshold_s}`. `max_lag_s` là
  độ trễ lớn nhất so với lịch, tính bằng giây thực. `late_count` là số tin trễ quá `late_threshold_s` = 1 giây
  `[Mục tiêu]` (AC-F04-25). Không có `--speed` thì không có khóa này, vì lượt phát ngay không có lịch để so.

Quy tắc trình bày: mọi con số trích từ bảng chỉ số có `dataset_role = phat_trien` phải đi kèm câu `warning` trên
slide và trong báo cáo (AC-F04-12, SC-004).

## Bên dùng

- CI: `.github/workflows/ci.yml` chạy `cuunan-replay --provider none --json` và lưu `replay-s1.json`.
- F24 (GĐ1): đọc bảng chỉ số và sổ đóng băng; TTO, baseline người, pass^5 do F24 thêm.
