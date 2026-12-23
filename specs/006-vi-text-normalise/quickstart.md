# Hướng dẫn nhanh (Quickstart): kiểm chứng F06 ở chế độ OFFLINE

**Ngày**: 2026-12-10 | **Chủ spec**: Tiến (theo #2) — bản nháp do Minh chuẩn bị để Tiến dùng hoặc sửa

Mọi lệnh lấy từ `AGENTS.md` mục 8 (chỉ thu hẹp `pytest` về các tệp của F06). Không cần mạng, không cần mô hình ngôn ngữ:
mặc định `mode=OFFLINE`, `llm_provider=none`. Trên Windows đặt `PYTHONIOENCODING=utf-8` trước khi chạy lệnh in tiếng Việt.

## 1. Cài và chạy kiểm thử (trong `backend/`)

```bash
uv sync
uv run pytest -q tests/test_normalize.py tests/test_rules_extractor.py tests/test_eval_cases.py tests/test_dedup.py tests/test_center_flow.py
uv run pytest -q                          # toàn bộ, gồm thanh an toàn trên S1 và bộ ca eval/
uv run ruff check --fix . && uv run ruff format .
uv run pyright src                        # phải 0 lỗi
```

Mong đợi sau khi xong các việc GĐ0 (T002–T010):

- `test_feature_example_sentence`, `test_age_and_month_abbreviations`, `test_units_after_numbers_are_not_teencode`,
  `test_offline_normalise_each_message_under_50ms` (trong `tests/test_normalize.py`) xanh.
- `test_elderly_from_age_abbreviation`, `test_newborn_from_month_abbreviation`, `test_compound_number_words_count` (trong
  `tests/test_rules_extractor.py`) xanh.
- Kiểm thử đã có vẫn xanh: `test_teencode_expansion`, `test_phone_redaction_formats`,
  `test_numbers_that_are_not_phones_are_kept`, `test_diacritics_do_not_change_findings`, `test_people_count`, toàn bộ
  `tests/test_eval_cases.py`, `tests/test_dedup.py`, `test_raw_phone_never_stored_outside_vault`.

## 2. Phát lại S1 và so số trước, sau (trong `backend/`)

```bash
uv run cuunan-replay --json > ../specs/006-vi-text-normalise/replay-truoc.json     # T001, trên commit trước khi sửa
# … làm T008, T009 …
uv run cuunan-replay --json > ../specs/006-vi-text-normalise/replay-sau.json       # T037
```

Ghi bốn số `p1_recall`, `incident_p1_recall`, `vulnerable_micro.f1`, `dedup_pairwise.f1` của hai lần vào bảng R-08 của
`research.md`, rồi xóa hai tệp JSON (không commit). Mong đợi: bốn số không đổi, vì S1 không có tin chứa "80t", chữ đơn tách sau
số hay số ghép bằng chữ (chỉ có "1m6" ở S1-0009, phải giữ nguyên kết quả; số có dấu chấm ở S1-0047 bị che trước). Số nào giảm thì dừng, tìm nguyên nhân trước khi gộp.

## 3. Thử tay một tin (khi API đang chạy, trong `backend/`)

```bash
uv run cuunan-api
```

Ở một cửa sổ khác:

```bash
curl -s -X POST http://127.0.0.1:8000/api/messages -H "Content-Type: application/json" \
  --data '{"text": "nha co ong 80t, nuoc dang len nhanh, o thon 2 xa hoa thinh", "channel": "web"}'
```

Mong đợi sau GĐ0: sự vụ có nhóm người già, nguy hiểm nước dâng, xu hướng nước đang lên, và mức P1 với luật
`R_TINH_MANG_NGUOI_GIA_NUOC_LEN` (luật của F11). Trước GĐ0: không có nhóm người già nên luật đó không áp dụng.

## 4. Đo tập 50 cặp (GĐ1, sau T022–T024, trong `backend/`)

```bash
uv run python -m cuunan.nlp.evaluate ../eval/normalise/cap-chuan-hoa.yaml --readme ../eval/normalise/README.md --json
```

Mong đợi: in `word_accuracy`, `set_sha256`, `normaliser_version`, `failures`; nếu tập bị sửa sau khi đóng băng thì lệnh
dừng với lỗi "tập đã đổi sau khi đóng băng".

## 5. Kiểm cấu trúc spec (ở gốc repo)

```bash
python tools/check_specs.py --strict specs/006-vi-text-normalise
```

Mong đợi: "check_specs: đã kiểm 1 thư mục spec, không có lỗi." và mã thoát 0.

## Lần chạy kiểm chứng ngày 23/12/2026 (T037)

Mã ở commit `6815f6e`, `CUUNAN_MODE=OFFLINE`, chỉ quy tắc, trên máy phát triển (không rút cáp mạng).

| Bước | Kết quả |
|---|---|
| 1 | Bộ lệnh đầu của F06 và F11 chạy chung: 921 đạt, 4 xfail, 0 hỏng |
| 2 | Phát lại S1: bốn số ở bảng R-08 của research.md, không số nào giảm so với `f79e2cc` |
| 3 | Tin "nha co ong 80t, …" ra P1 với luật `R_TINH_MANG_NGUOI_GIA_NUOC_LEN` |
