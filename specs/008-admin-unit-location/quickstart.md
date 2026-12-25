# Kiểm chứng nhanh (Quickstart): F08 — Chuẩn hóa vị trí: đơn vị hành chính cũ sang mới

Chạy sau khi xong khối GĐ0 của `tasks.md`. Lệnh lấy từ `AGENTS.md` mục 8. Trên Windows đặt
`PYTHONIOENCODING=utf-8`. Mọi tin dưới đây là dữ liệu tổng hợp. Bước 4–5 chạy khi **đã rút mạng** (tắt Wi-Fi) để
kiểm AG7.

## 0. Chuẩn bị (một lần, cần mạng)

```bash
cd backend && uv sync
cd ../web && pnpm install
```

## 1. Kiểm thử có mục tiêu

```bash
cd backend
uv run pytest -q tests/test_geo.py tests/test_center_flow.py tests/test_dedup.py tests/test_api.py
```

Mong đợi: mọi ca qua, trong đó có `test_locate_old_admin_hamlet_dong_xuan`, `test_locate_district_only_has_no_commune`, `test_locate_link_gives_plus_code`,
`test_locate_gps_gives_full_plus_code`, `test_short_plus_code_far_from_commune_rejected`,
`test_locate_drops_out_of_area_coordinates`, `test_province_only_needs_info`, `test_citizen_reply_unblocks_need_info`,
`test_uncertainty_follows_coordinate_source`, `test_incident_view_has_precision_and_plus_code`,
`test_centroid_house_numbers_not_near`.

## 2. Toàn bộ kiểm thử và kiểu

```bash
uv run pytest -q
uv run ruff check --fix . && uv run ruff format .
uv run pyright src
```

Mong đợi: pytest qua, gồm thanh an toàn trên S1 (`test_s1_scenario_safety_bar`); pyright 0 lỗi.

## 3. Phát lại S1 (chỉ quy tắc)

```bash
uv run cuunan-replay --json
```

Mong đợi: `p1_recall` không giảm so với trước khi sửa; có `location_commune_accuracy` (ghi là số trên tập phát triển
S1, nhãn chưa rà, không đưa lên slide như kết quả).

## 4. Năm tin qua API khi không có mạng

```bash
uv run cuunan-api            # cửa sổ 1; API ở http://127.0.0.1:8000
```

Cửa sổ 2 (gửi từng tin, ghi lại `incident_id` trả về, rồi đọc sự vụ):

```bash
curl -s -X POST http://127.0.0.1:8000/api/messages -H "Content-Type: application/json" \
  -d '{"text": "nha toi o Phu Yen nuoc ngap toi co", "channel": "web"}'
curl -s http://127.0.0.1:8000/api/incidents/<incident_id>
curl -s http://127.0.0.1:8000/api/outbox
```

| Tin gửi | Mong đợi ở `GET /api/incidents/<incident_id>` |
|---|---|
| `nha o huyen Tay Hoa nuoc ngap toi co` | `state = NEED_INFO`, `location.resolution = khong_ro`, `location.commune_code = null` (AC-F08-06) |
| `nha toi o Phu Yen nuoc ngap toi co` | `state = NEED_INFO`, `location.resolution = khong_ro`, `location.commune_code = null`; hộp thư đi có `TIEP_NHAN` rồi `HOI_VI_TRI`, mỗi mẫu một lần (AC-F08-12) |
| `https://maps.google.com/?q=12.889,109.257 cuu voi nha em ngap` | `resolution = toa_do`, `plus_code = 7P4FV7Q4+HR`, `uncertainty_m = 50`, `precise = true` (AC-F08-03, AC-F08-18) |
| `cuu voi nuoc len toi noc, ghim 21.0285, 105.8542` | `state = NEED_INFO`, tọa độ giữ nguyên với `in_area = false`; gọi `POST /api/dispatch/propose` với tiêu đề `X-Actor-Id: truc-b`, `X-Actor-Role: truc_xa`: sự vụ không có trong kế hoạch (AC-F08-10; cần F01 T016, T018) |
| `nha o thon My Xuan xa Hoa Thinh so nha 12 nuoc len toi mai` | `resolution = so_nha`, `confidence ≤ 0.5`, `uncertainty_m = 7119` (cỡ Xã Hòa Thịnh), `plus_code = null`, `precise = false` (AC-F08-17) |
| `nha em 8X2V+QH Hoa Thinh nuoc ngap` | `resolution = xa`, không phải `toa_do` (AC-F08-09) |

## 5. Bàn trực

```bash
cd web && pnpm dev            # http://localhost:3000, API ở bước 4 vẫn chạy
```

Mong đợi: sự vụ "số nhà 12" có vòng cỡ cả xã, khoảng 7 km, quanh chấm (vòng do F12 vẽ theo
`uncertainty_m`; thiếu thì ghi lệch, không sửa ở F08); sự vụ từ đường link không có vòng
lớn; chi tiết sự vụ hiện Plus Code cạnh tên xã và dòng "Tên cũ người dân dùng" khi có. Trình duyệt không gửi yêu cầu nào ra ngoài
máy (tab Network).

```bash
pnpm lint && pnpm typecheck
```

## 6. Kiểm cấu trúc spec

```bash
python tools/check_specs.py --strict specs/008-admin-unit-location
```

Mong đợi: "check_specs: đã kiểm 1 thư mục spec …, 0 lỗi".
