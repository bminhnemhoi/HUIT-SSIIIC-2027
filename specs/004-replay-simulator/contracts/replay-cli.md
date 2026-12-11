# Hợp đồng dòng lệnh: `cuunan-replay` và bảng chỉ số

**Tính năng**: F04 | **Đối chiếu mã**: commit `f79e2cc` (`backend/src/cuunan/replay/cli.py`,
`backend/src/cuunan/replay/evaluate.py:114-138`)

## Lệnh

```bash
uv run cuunan-replay [--scenario <mã>] [--limit N] [--provider none|ollama|…] [--queue] [--json]
```

- Phát kịch bản bằng `run_sync` (không chờ theo nhịp), rồi chấm và in bảng chỉ số.
- Mã thoát: `0` khi không có lỗi tiêm; `1` khi có ít nhất một lỗi tiêm (`replay_errors` khác rỗng); `2` khi không
  thấy kịch bản. Sau T014: lời từ chối kho đã dùng không xảy ra vì mỗi lần chạy lệnh là một trung tâm mới.
- `--warm-cache` đang khai mà không dùng; làm nóng bộ đệm bằng `--provider ollama` (xem `research.md` R8).

## Bảng chỉ số (`--json`)

Khóa hiện có (giữ nguyên tên vì CI và slide đang đọc): `messages`, `incidents_system`, `incidents_gold`,
`p1_recall`, `p1_precision`, `p1_missed`, `incident_p1_recall`, `incident_p1_precision`, `incident_p1_missed`,
`urgency_accuracy`, `abstained_rate`, `dedup_pairwise` (`precision`, `recall`, `f1`), `location_commune_accuracy`,
`location_resolved_rate`, `vulnerable_micro`, `stale_flag_recall`, `extraction_sources`, `ledger_entries`,
`ledger_valid`; CLI thêm `replay_errors`, `llm_provider`, `llm_cache_entries`.

Khóa mới: xem `data-model.md` mục 5. GĐ0 bắt buộc có `scenario`, `dataset_role`, `label_review_status`, `warning`
(T019). Ví dụ phần đầu của bảng chỉ số S1 sau T019:

```json
{"scenario": "S1-dong-dak-lak-2025-11", "dataset_role": "phat_trien",
 "label_review_status": "CHUA_RA_SOAT",
 "warning": "Số trên tập phát triển, nhãn chưa rà; không dùng làm kết quả",
 "messages": 77, "...": "..."}
```

Quy tắc trình bày: mọi con số trích từ bảng chỉ số có `dataset_role = phat_trien` phải đi kèm câu `warning` trên
slide và trong báo cáo (AC-F04-12, SC-004).

## Bên dùng

- CI: `.github/workflows/ci.yml` chạy `cuunan-replay --provider none --json` và lưu `replay-s1.json`.
- F24 (GĐ1): đọc bảng chỉ số và sổ đóng băng; TTO, baseline người, pass^5 do F24 thêm.
