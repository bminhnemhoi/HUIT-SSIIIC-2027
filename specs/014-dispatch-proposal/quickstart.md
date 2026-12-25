# Quickstart: kiểm chứng F14 ở chế độ OFFLINE

**Đối chiếu mã**: commit `f79e2cc` | **Lệnh gốc**: `AGENTS.md` mục 8 | **Việc**: T042

Mọi dữ liệu dưới đây là dữ liệu tổng hợp. Trên Windows, đặt `PYTHONIOENCODING=utf-8` khi chạy script in tiếng Việt.
Bước 1–2 chạy được ngay khi đã cài phụ thuộc. Bước 3–7 cần API và bàn trực đang chạy. Kết quả mong đợi ghi theo
trạng thái SAU khi xong khối GĐ0 của tasks.md; trước đó, các kiểm thử mới phải đỏ.

## 1. Kiểm thử tự động (trong `backend/`)

```bash
uv sync
uv run pytest tests/test_dispatch.py tests/test_dispatch_area.py tests/test_dispatch_approval.py tests/test_center_flow.py tests/policy/test_pol_004_dispatch_approval.py tests/test_state_machine.py -q
uv run pytest -q
uv run ruff check --fix . && uv run ruff format .
uv run pyright src
```

Mong đợi:
- Mọi kiểm thử xanh.
- Có các kiểm thử mới: `test_many_p2_never_outweigh_one_p1`, `test_out_of_area_incident_never_assigned`,
  `test_team_stays_busy_until_its_last_task_is_done` và
  `test_unreachable_task_frees_the_team_only_when_nothing_else_is_assigned` (trong `test_team_busy.py`, T012),
  `test_blocked_approval_has_no_side_effect`.
- `pyright` báo 0 lỗi.

## 2. Kiểm cấu trúc spec (ở gốc repo)

```bash
PYTHONIOENCODING=utf-8 python tools/check_specs.py --strict specs/014-dispatch-proposal
```

Mong đợi: `0 lỗi`.

## 3. Chạy API và bàn trực ở OFFLINE

```bash
# cửa sổ 1, trong backend/
CUUNAN_MODE=OFFLINE uv run cuunan-api          # http://127.0.0.1:8000/health → "mode": "OFFLINE"
# cửa sổ 2, trong web/
pnpm install && pnpm dev                        # http://localhost:3000
```

## 4. Đề xuất phương án với tin thực địa và một tọa độ ngoài địa bàn

```bash
API=http://127.0.0.1:8000
curl -s -X POST $API/api/messages -H 'Content-Type: application/json' \
  -d '{"text":"nha ba ngoai em o thon My Xuan xa Hoa Thinh huyen Tay Hoa Phu Yen, nuoc len toi mai, ba 85 tuoi liet, ko lien lac dc","channel":"zalo","sender_kind":"nguoi_than"}'
# ghi lại incident_id trả về (gọi là A); gửi một tin kêu cứu thứ hai ở thôn khác (P1 hoặc P2, để vào phương án),
# ghi incident_id (gọi là B), rồi đặt vị trí Hà Nội cho B:
curl -s -X POST $API/api/messages -H 'Content-Type: application/json' \
  -d '{"text":"Cứu với, nước ngập tới mái nhà ở thôn Phú Thứ, xã Tây Hòa, có trẻ sơ sinh","channel":"web"}'
curl -s -X POST $API/api/incidents/B/location -H 'Content-Type: application/json' \
  -H 'X-Actor-Id: truc-xa-01' -H 'X-Actor-Role: truc_xa' \
  -d '{"lat":21.0285,"lon":105.8542,"note":"kiểm tra ngoài địa bàn"}'
curl -s -X POST $API/api/dispatch/propose -H 'X-Actor-Id: truc-xa-01' -H 'X-Actor-Role: truc_xa'
```

Mong đợi:
- Phương án ở `DE_XUAT`.
- Sự vụ A (P1) có lệnh.
- Sự vụ B nằm trong `unassigned`, và `unassigned_reasons` của B là `NGOAI_DIA_BAN`.
- Không sự vụ nào sang `ESCALATED` (`GET $API/api/incidents/B` vẫn ở hàng chờ).
- Màn "Điều động" của bàn trực hiện lý do "ngoài địa bàn, cần kiểm lại vị trí".

Lưu ý: khi kiểm tra vùng hoạt động của F01 (và thao tác ghim của F13) đã gộp, lệnh ghim Hà Nội ở trên bị từ
chối ngay với thông báo "ngoài địa bàn". Đó là hành vi đúng: sự vụ ngoài địa bàn không tới được bước điều động. Khi
đó lớp chặn của F14 chỉ kiểm được bằng kiểm thử tự động `test_out_of_area_incident_never_assigned` và
`test_beyond_reach_incident_never_assigned`; bước tay này chỉ còn xác nhận sự vụ A có lệnh.

## 5. Nhãn nguồn thời gian di chuyển

Mở màn "Điều động" ở http://localhost:3000. Mong đợi:
- Nhãn ghi "ước lượng theo đường chim bay, chưa tính đường ngập".
- Không còn chữ "ma trận tính sẵn".
- Mọi thời gian tới nơi ghi "ước tính".
- `GET $API/api/ledger` có bản ghi `PLAN:DE_XUAT` mang khóa `matrix` là ghi chú ước lượng.

## 6. Cổng duyệt: sai vai trò, đúng vai trò, gửi lặp

```bash
PLAN=<plan_id ở bước 4>
curl -s -o /dev/null -w '%{http_code}\n' -X POST $API/api/dispatch/$PLAN/decision -H 'Content-Type: application/json' \
  -H 'X-Actor-Id: truc-xa-01' -H 'X-Actor-Role: truc_xa' -d '{"approve":["A"],"note":""}'      # 403
curl -s -X POST $API/api/dispatch/$PLAN/decision -H 'Content-Type: application/json' \
  -H 'X-Actor-Id: chi-huy-01' -H 'X-Actor-Role: chi_huy' -d '{"approve":["A"],"note":"duyệt"}'   # DA_DUYET
curl -s -o /dev/null -w '%{http_code}\n' -X POST $API/api/dispatch/$PLAN/decision -H 'Content-Type: application/json' \
  -H 'X-Actor-Id: chi-huy-01' -H 'X-Actor-Role: chi_huy' -d '{"approve":["A"],"note":"duyệt"}'   # 409
curl -s $API/api/outbox
curl -s $API/api/ledger/verify
```

Mong đợi:
- Lần đầu trả 403, và sau đó sự vụ A vẫn `PROPOSED`.
- Lần hai trả `DA_DUYET`, có `approver_id` là `chi-huy-01`.
- Lần ba trả 409.
- Hộp thư đi có đúng một tin `DA_GIAO_DOI` cho A.
- Chuỗi băm của nhật ký hợp lệ.

## 7. Đội chỉ rảnh khi hết nhiệm vụ

Nếu phương án giao một đội cho hai sự vụ, báo "Đã đưa ra an toàn" cho sự vụ thứ nhất (màn đội hoặc
`POST $API/api/teams/{team_id}/status`), rồi đề xuất lại. Mong đợi: đội vẫn "đang làm nhiệm vụ" và không có trong
phương án mới. Ca này đã có kiểm thử tự động `test_team_busy.py::test_team_stays_busy_until_its_last_task_is_done`
(tên `test_team_with_open_task_not_reproposed` ở bản trước không có trên nhánh nào); bước tay chỉ để xem trên giao
diện.

## GĐ1 (sau 12/12)

```bash
uv run pytest tests/test_dispatch_edit.py tests/test_dispatch_skills.py tests/test_dispatch_matrix.py tests/test_dispatch_explain.py tests/test_dispatch_escalation.py tests/test_dispatch_handover.py -q
pnpm test:e2e                                   # trong web/, gồm web/e2e/dispatch.spec.ts
PROMPTFOO_PYTHON=backend/.venv/Scripts/python.exe npx promptfoo@0.127.0 eval -c eval/promptfooconfig.yaml
```

## Lần chạy kiểm chứng ngày 11/12/2026 (T042)

Cách chạy: nhánh `feat/f01-regression-locks` ở commit `b3096ef` (PR #91, chưa gộp; xếp chồng trên nhánh tích hợp), `CUUNAN_MODE=OFFLINE`, `UV_OFFLINE=1`, mọi yêu cầu HTTP ra ngoài bị chặn qua proxy `127.0.0.1:9`. Không rút cáp mạng thật. Thư mục trạng thái là thư mục tạm. Máy chủ chạy ở cổng 8765 (`CUUNAN_API_PORT`) vì cổng 8000 đang bận việc khác.

| Bước | Kết quả |
|---|---|
| 1 | Bộ lệnh đầu: 297 đạt, 2 xfail (chờ F09). Đã xanh: `test_many_p2_never_outweigh_one_p1`, `test_out_of_area_incident_never_assigned`, `test_beyond_reach_incident_never_assigned`, hai ca của `test_team_busy.py`, và ba khóa hành vi T016 (`9c9a283`): `test_blocked_approval_has_no_side_effect`, `test_plan_decided_twice_assigns_once`, `test_plan_records_estimated_travel_time_source`. Toàn bộ: 1.654 đạt, 0 hỏng; pyright `src` 0 lỗi |
| 2 | `check_specs --strict` không lỗi |
| 3 | `/health` trả `mode: OFFLINE`. Phần bàn trực (web) chưa thử |
| 4 | Sự vụ A (tin không dấu) là P1. Ghim Hà Nội cho B bị từ chối 409 "Vị trí ngoài địa bàn — cần xác minh…", đúng lưu ý ở bước 4, nên B ở lại trong địa bàn và cả A, B có lệnh; cả hai ở `PROPOSED`, không sự vụ nào sang `ESCALATED` |
| 5 | `PLAN:DE_XUAT` mang `matrix` = `uoc-luong-duong-chim-bay-x1.4 (chua co OSRM/vung ngap)`. Nhãn trên màn "Điều động" chưa thử (T017, Vai D) |
| 6 | `truc_xa`: 403, A vẫn `PROPOSED`. `chi_huy` lần một: `DA_DUYET`, `approver_id` `chi-huy-01`. Lần hai: 409 "kế hoạch không còn chờ duyệt". Hộp thư đi có đúng một `DA_GIAO_DOI` cho A. `ledger/verify`: hợp lệ |
| 7 | Không chạy tay; kiểm bằng `test_team_busy.py` ở bước 1 |

Còn mở: T014, T017 (màn "Điều động", Vai D); khai báo AI (T041).

## Lần chạy ngày 25/12/2026, phần màn hình (T019, T042)

Máy chủ thật ở `CUUNAN_MODE=OFFLINE`, không mô hình; bản dựng web chạy trong Chromium do Playwright điều khiển, mọi yêu cầu ra ngoài máy bị chặn. Không rút cáp mạng thật, chưa có người bấm tay.

| Bước | Kết quả |
|---|---|
| 3 | `/health` trả `mode: OFFLINE`; màn "Điều động" mở và đề xuất được |
| 4 | Sau khi phát S1: danh sách chưa có đội hiện mã phiếu kèm lý do bằng lời, cảnh báo P1 nêu đủ mã. Lý do "ngoài địa bàn" kiểm bằng cách đổi mã trên đường về, vì máy chủ từ chối ghim ngoài địa bàn từ đầu |
| 5 | Mọi thời gian ghi "ước tính"; mục "Cách tính thời gian" ghi đường chim bay × 1,4, chưa tính đường ngập; không còn "ma trận tính sẵn" |
| GĐ1 | Đổi đội rồi duyệt một trong hai lệnh; leo thang; chuyển giao 114: `web/e2e/dispatch.spec.ts`, bốn ca đạt. Lời diễn giải chưa hiện trên màn hình (T034) |
