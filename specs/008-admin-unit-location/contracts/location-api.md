# Hợp đồng: F08 — Chuẩn hóa vị trí: đơn vị hành chính cũ sang mới

**Ngày**: 2026-12-10 | **Plan**: [../plan.md](../plan.md) | **Đối chiếu mã**: commit `f79e2cc`

F08 không thêm đầu nối HTTP mới. Hợp đồng gồm (1) hàm định vị mà bước trích xuất và lõi điều phối gọi, (2) khối
`location` trong dữ liệu sự vụ mà bàn trực đọc, (3) lệnh ghim vị trí sẵn có. Mọi ví dụ là dữ liệu tổng hợp.

## 1. Hàm trong `backend/src/cuunan/geo/`

```python
def locate(
    text: str,
    resolver: AdminResolver,
    hint: str | None = None,
    *,
    area: OperatingArea | None = None,   # F01 T018 thêm; None = chỉ kiểm khung lãnh thổ
    settings: Settings | None = None,    # T008: ngưỡng khôi phục Plus Code
) -> Location: ...
```

- Tất định, không gọi mạng, không ném lỗi kiểm tra ra ngoài: tọa độ ngoài vùng bị gạt trước khi dựng `Location`.
- Bảng quyết định: `data-model.md` mục 2.
- Hậu điều kiện (kiểm bằng T004, T005, T006, T013, T035): có tọa độ thì có `plus_code` đầy đủ; `resolution = toa_do`
  khi và chỉ khi tọa độ là điểm thật; `resolution = khong_ro` thì không có `commune_code`, `commune_name`,
  `province_name`, `old_admin_text` (T036).

```python
# backend/src/cuunan/geo/precision.py (mới, T016)
def uncertainty_m(loc: Location, *, commune_radius_m: Callable[[str | None], int | None] | None = None,
                  settings: Settings | None = None) -> int | None: ...
def is_precise(loc: Location, radius_m: float, **kw) -> bool: ...
```

| Đầu vào | `uncertainty_m` | `is_precise(…, 800)` |
|---|---|---|
| `Location(resolution=khong_ro)` | `None` | `False` |
| `Location(lat=13.0712, lon=109.2156, resolution=toa_do, …)` | `100` | `True` |
| `Location(lat=12.877373, lon=109.259364, resolution=so_nha, commune_code="22276", …)` | `≥ 3000` | `False` |

Người gọi: `service/views.py` (T017), `fusion/dedup.py` (T019), `reports/cap.py` (F17, PR #9, chỉ tham chiếu).

## 2. Khối `location` của dữ liệu sự vụ

Áp cho `GET /api/incidents`, `GET /api/incidents/{incident_id}` và sự kiện SSE `incident.upserted` (cùng
`incident_view()`). Ba khóa mới; các khóa cũ giữ nguyên tên và nghĩa.

```json
{
  "location": {
    "lat": 12.877373,
    "lon": 109.259364,
    "resolution": "so_nha",
    "confidence": 0.5,
    "commune": "Xã Hòa Thịnh",
    "commune_code": "22276",
    "province": "Tỉnh Đắk Lắk",
    "old_admin": "Xã Hòa Thịnh, Huyện Tây Hòa, Tỉnh Phú Yên",
    "plus_code": "7P4FV7G5+WP",
    "uncertainty_m": 3000,
    "precise": false
  }
}
```

(`plus_code` trong ví dụ là `pluscode.encode(12.877373, 109.259364)` tính bằng mã hiện có; vòng bất định 3000 m vì tọa độ là tâm xã cũ.)

| Khóa | Kiểu | Bất biến |
|---|---|---|
| `plus_code` | `string \| null` | có `lat` thì có mã 10 ký tự dạng `XXXXXXXX+XX` |
| `uncertainty_m` | `integer \| null` | `null` ⇔ `lat` là `null`; `> 0` khi có tọa độ |
| `precise` | `boolean` | `true` ⇒ `resolution = toa_do` |

Bàn trực: hiện `plus_code` ở chi tiết sự vụ (T018). Vòng bất định thuộc F12: GĐ0 vòng 3 km cho mọi tọa độ tâm xã
(T034 của F12), GĐ1 vẽ theo `uncertainty_m` khi `precise = false` (T036 của F12). Gom cụm chấm chồng, nền bản đồ,
khóa khung nhìn cũng thuộc F12.

## 3. `POST /api/incidents/{incident_id}/location` (có sẵn, `backend/src/cuunan/api/main.py:189-191`)

Thân `LocationIn` (`backend/src/cuunan/api/schemas.py:40-43`):

```json
{ "lat": 12.889, "lon": 109.257, "note": "ghim theo lời đội trưởng" }
```

| Trường hợp | Hiện nay | Sau GĐ0 | Sau GĐ1 |
|---|---|---|---|
| Ghim trong địa bàn, sự vụ ở `NEED_INFO` | 200; `toa_do`, độ tin cậy 0,95; sự vụ rời `NEED_INFO` | như cũ, thêm `plus_code`, `uncertainty_m = 100`, `precise = true` | thêm: xã tính lại theo ranh giới (T028) |
| Ghim ngoài vùng hoạt động | 200, nhận tọa độ | 409, thông điệp có "hỏi lại người dân" (F01 T017) | như GĐ0 |
| Thiếu danh tính | 401 | như cũ | như cũ |

Bản ghi nhật ký `SET_LOCATION`: không chép tọa độ thô sau F02 T027; GĐ1 thêm xã trước khi ghim (`data-model.md`
mục 5).

## 4. Phần đang làm — nhánh feat/goong-geo (chỉ liệt kê, không đặc tả lại)

`GET /api/geo/status`, `GET /api/geo/suggest`, `GET /api/geo/place`, `POST /api/incidents/{id}/location-candidates`
(cán bộ chọn ứng viên, hệ thống không tự áp), `set_location(..., source="goi_y_dia_chi")`, luật POL-007, lệnh
`cuunan-geo-check`. Khi nhánh gộp, các ứng viên được chọn đi qua cùng `Location` và cùng `uncertainty_m()` ở mục 1.
