# Hướng dẫn nhanh (Quickstart): kiểm chứng F10 ở chế độ OFFLINE

**Ngày**: 2026-12-10 | **Chủ spec**: Tiến (theo #2) — bản nháp do Minh chuẩn bị để Tiến dùng hoặc sửa

Mọi lệnh lấy từ `AGENTS.md` mục 8. Không cần mạng, không cần mô hình ngôn ngữ (`CUUNAN_LLM_PROVIDER=none` là mặc định).
Trên Windows, đặt `PYTHONIOENCODING=utf-8` trước khi chạy lệnh in tiếng Việt.

## 1. Cài và chạy kiểm thử (trong `backend/`)

```bash
uv sync
uv run pytest -q tests/test_evidence.py tests/test_center_flow.py tests/test_api.py tests/test_triage.py tests/test_state_machine.py tests/test_dedup.py
uv run pytest -q                          # toàn bộ, gồm thanh an toàn trên S1 và bộ ca eval/
uv run ruff check --fix . && uv run ruff format .
uv run pyright src                        # phải 0 lỗi
```

Mong đợi sau khi xong các task GĐ0:

- `tests/test_evidence.py`: `test_verification_status_uses_latest_informative_callback`,
  `test_synthetic_flood_zone_labelled_and_not_counted`, `test_unreachable_after_confirmed_keeps_credibility`,
  `test_reshare_not_counted_as_independent_source` đều xanh.
- `tests/test_api.py`: `test_queue_marks_unverified_life_case`, `test_verification_mark_after_confirmed_callback` xanh.
- `tests/test_center_flow.py`: `test_callback_before_triage_confirms`,
  `test_callback_on_triaged_marks_verified_without_transition` xanh; `test_full_rescue_flow` và
  `test_callback_confirms_then_safe_resolves` vẫn xanh.
- `tests/test_triage.py::test_life_case_stays_p1_for_any_credibility` xanh.
- `tests/test_replay.py::test_s1_no_credit_from_synthetic_flood_layer` và `test_s1_scenario_safety_bar` xanh.

## 2. Phát lại S1 và đo trước, sau (trong `backend/`)

```bash
uv run cuunan-replay --json               # phát lại S1, in chỉ số (chỉ quy tắc, không LLM)
```

Ghi số sự vụ có bằng chứng vùng ngập, số sự vụ có khớp hiểm họa lớn hơn 0, p1_recall và các sự vụ đổi mức vào bảng R-07
của `research.md`: T001 ghi trước khi sửa, T047 ghi sau khi sửa. S1 là tập phát triển; số này để kiểm hồi quy, không
trình bày như kết quả.

## 3. Kiểm cấu trúc spec (ở gốc repo)

```bash
python tools/check_specs.py --strict specs/010-evidence-credibility
```

Mong đợi: `0 lỗi, 0 cảnh báo`.

## 4. Xem trên bàn trực (ở OFFLINE)

```bash
uv run cuunan-api                         # trong backend/: API ở http://127.0.0.1:8000 (/docs, /health)
pnpm install && pnpm dev                  # trong web/: http://localhost:3000
```

Kiểm tay (thay cho kiểm thử đầu cuối, vì `web/e2e/evidence.spec.ts` để GĐ1):

1. Phát S1 trên bàn trực. Chọn ca pin yếu ("Cuu voi. 2 me con dang ngoi tren mai nha… Dt con 5% pin"). Hàng đợi hiện
   P1 kèm chip "chưa xác minh". Trạng thái xử lý vẫn hiện riêng.
2. Mở chi tiết. Sổ bằng chứng có mục vùng ngập với nguồn "lớp ngập tổng hợp, minh họa — không phải ranh ngập thật",
   không hiện trọng số. C không còn phần 0,20 của vùng ngập: ca có vị trí, một nguồn, chưa gọi lại, không mâu thuẫn có
   C = 0,35 (nền 0,20 + nhất quán 0,15). Các thành phần của C xem ở bản ghi `TRIAGE` của nhật ký (`credibility_parts`).
3. Ghi gọi lại "còn nguy hiểm". Chip đổi sang "đã xác minh bằng gọi lại", C tăng 0,30 (hoặc chạm 1), trạng thái không
   báo lỗi. Lời nhắc cạnh ô ghi không còn câu "chuyển sự vụ sang Đã xác minh".
4. Ghi tiếp "chưa liên lạc được". C và chip không đổi.
5. Rút cáp mạng hoặc tắt Wi-Fi rồi lặp lại bước 1–4. Kết quả phải giống hệt.

`GET http://127.0.0.1:8000/api/incidents` có `verification`, `verification_vi` ở mỗi sự vụ;
`GET http://127.0.0.1:8000/health` cho biết lớp ngập đang nạp (`flood_layer`).

## 5. Kiểm thử đầu cuối (GĐ1, trong `web/`)

```bash
pnpm lint && pnpm typecheck && pnpm build
pnpm test:e2e                             # gồm web/e2e/evidence.spec.ts sau T050
```
