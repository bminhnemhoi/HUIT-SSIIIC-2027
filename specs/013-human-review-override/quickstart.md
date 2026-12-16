# Hướng dẫn kiểm chứng nhanh (Quickstart): F13 — Duyệt, sửa và ghi đè của con người

**Ngày**: 2026-12-10 | **Spec**: [spec.md](./spec.md) | **Lệnh gốc**: `AGENTS.md` mục 8

Mọi bước chạy OFFLINE (rút mạng trước khi chạy). Trên Windows, đặt `PYTHONIOENCODING=utf-8`. Cần máy đủ bộ nhớ cho
`uv sync` và Playwright; máy yếu chỉ chạy được bước 0.

## 0. Kiểm cấu trúc gói spec (chỉ cần Python chuẩn)

```bash
python tools/check_specs.py --strict specs/013-human-review-override
```

Kỳ vọng: 0 lỗi.

## 1. Kiểm thử máy chủ của F13 (GĐ0)

```bash
cd backend
uv sync
uv run pytest -q tests/test_human_review.py            # AC-F13-01, 03, 05, 06, 07, 11, 12, 14, 17
uv run pytest -q tests/test_center_flow.py tests/test_state_machine.py tests/policy/test_pol_001_p1_downgrade.py tests/policy/test_pol_005_no_auto_reject_life.py
uv run pytest -q tests/test_api.py -k "priority or identity"
uv run pytest -q                                         # toàn bộ, gồm thanh an toàn trên S1
```

Kỳ vọng: xanh, trừ các kiểm thử ghi "chờ F01", "chờ F02" nếu bản sửa của spec đó chưa vào nhánh (khi đó chúng được
đánh dấu xfail kèm lý do, không bị bỏ qua im lặng).

## 2. Phát lại S1 và đếm quyết định trái bất biến

```bash
cd backend
uv run cuunan-replay --json
```

Kỳ vọng trong kết quả và nhật ký: 0 sự vụ vào `REJECTED` do hệ thống (SC-002), 0 lần hệ thống hạ P1, 0 sự vụ P1 ở
`ESCALATED` không có thao tác của người (SC-003).

## 3. Kiểm qua API bằng ba vai trò

```bash
cd backend
uv run cuunan-api            # http://127.0.0.1:8000
```

Kho trong bộ nhớ của `cuunan-api` bắt đầu rỗng (`/health` báo `incidents: 0`), nên gửi trước một tin tổng hợp để có
sự vụ P1. Ở cửa sổ khác (thay `<ID>` bằng mã ở trường `incident_id` của kết quả, hoặc lấy từ `GET /api/incidents`):

```bash
# Tạo một sự vụ P1 tổng hợp (kho mới rỗng)
curl -s -X POST http://127.0.0.1:8000/api/messages \
  -H "Content-Type: application/json" \
  -d '{"text":"Cuu voi, ong em kho tho lam, nuoc dang len nhanh, nha o thon Phu Thu xa Tay Hoa","channel":"zalo","sender_kind":"nan_nhan"}'
# Hạ P1 với lý do toàn khoảng trắng → 403, "rules" có POL-001
curl -s -X POST http://127.0.0.1:8000/api/incidents/<ID>/priority \
  -H "X-Actor-Id: truc-xa-b" -H "X-Actor-Role: truc_xa" -H "Content-Type: application/json" \
  -d '{"priority":"P2","reason":"   "}'
# Hạ P1 với lý do không dấu → 200; nhật ký có một PRIORITY_OVERRIDE mang truc-xa-b
curl -s -X POST http://127.0.0.1:8000/api/incidents/<ID>/priority \
  -H "X-Actor-Id: truc-xa-b" -H "X-Actor-Role: truc_xa" -H "Content-Type: application/json" \
  -d '{"priority":"P2","reason":"goi lai roi, ca nha da sang nha hang xom 2 tang"}'
# Đội trưởng hạ P1 → 403 (sau khi F18 giới hạn vai trò)
curl -s -X POST http://127.0.0.1:8000/api/incidents/<ID>/priority \
  -H "X-Actor-Id: doi-truong-c" -H "X-Actor-Role: doi_truong" -H "Content-Type: application/json" \
  -d '{"priority":"P3","reason":"doi da toi noi"}'
```

## 4. Giao diện bàn trực

```bash
cd web
pnpm install && pnpm dev     # http://localhost:3000, cần API ở bước 3
pnpm test:e2e human-review   # AC-F13-05, 08, 09 (GĐ0); AC-F13-12, 16 (GĐ1)
```

`human-review.spec.ts` nằm trên nhánh PR #112 (`feat/f12-f13-gd1-web-api`, commit 959ccdb) cho tới khi gộp; bản
checkout từ main chỉ có `smoke.spec.ts`. Playwright tự bật `pnpm dev` ở cổng 3000 (dùng lại tiến trình đang chạy nếu
có), nên không cần mở thêm cửa sổ cho `pnpm dev`. Ca AC-F13-16 còn là `test.fail` (chờ T021, T022).

Kiểm tay: đổi vai trò demo sang đội trưởng thì thẻ "Đổi mức" và "Duyệt" biến mất; ô lý do có lời nhắc "Không ghi họ
tên, số điện thoại"; gõ lý do toàn khoảng trắng thì nút gửi bị tắt.

## 5. GĐ1

```bash
cd backend && uv run pytest -q tests/test_human_review.py -k "blind or kill_switch or resumes or escalated or edit_fields or split or merge or labels"
cd web && pnpm test:e2e blind-first kill-switch
```

Kiểm tay: bấm "Dừng tự động hóa" ở một trình duyệt, bàn trực thứ hai hiện "Tự động hóa: ĐÃ DỪNG"; tiêm tin
"cuu voi nuoc len toi noc roi, nha o thon Phu Hiep" qua trình phát lại, tin vào hàng chờ duyệt có cờ tính mạng, không
có mức đề xuất; đăng nhập vai cán bộ trực bấm "Bật lại" bị chặn. Trả một sự vụ `ESCALATED` về hàng chờ xã bằng vai
người chỉ huy; thử tách và gộp trên hai hộ tổng hợp.

## 6. Ghi kết quả

Sau mỗi lần chạy, cập nhật mục "Hiện trạng" của spec (commit, trạng thái từng AC, tên kiểm thử) và chạy lại bước 0.
