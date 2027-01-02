# Hợp đồng: F08 — Chuẩn hóa vị trí: đơn vị hành chính cũ sang mới

**Ngày**: 2026-12-10 | **Plan**: [../plan.md](../plan.md) | **Đối chiếu mã**: commit `f79e2cc`; mục 1–3 viết lại theo C2 ngày
23/12/2026 (Vai A quyết; Claude, Minh chưa rà câu chữ)

F08 thêm một đầu nối HTTP, chỉ đọc (mục 5). Hợp đồng còn gồm (1) hàm định vị mà bước trích xuất và lõi điều phối gọi, (2) khối
`location` trong dữ liệu sự vụ mà bàn trực đọc, (3) lệnh ghim vị trí sẵn có. Mọi ví dụ là dữ liệu tổng hợp.

## 1. Hàm trong `backend/src/cuunan/geo/`

```python
def locate(
    text: str,
    resolver: AdminResolver,
    hint: str | None = None,
    *,
    reported: ReportedLocation | None = None,   # vị trí gửi kèm tin (thiết bị, ghim)
) -> Location: ...
```

- Tất định, không gọi mạng, không ném lỗi kiểm tra ra ngoài. Tọa độ ngoài địa bàn được giữ kèm `in_area = false` (D7 của
  F01) và không dùng được cho việc gì.
- Bảng quyết định: `data-model.md` mục 2.
- Hậu điều kiện (kiểm bằng T004, T005, T006, T013, T035): tọa độ là điểm thật thì có `plus_code` đầy đủ; tọa độ là tâm xã
  thì `plus_code = null`, vì đọc mã đó cho đội là chỉ đường tới tâm xã; có tọa độ thì có `uncertainty_m`;
  `resolution = khong_ro` thì không có `commune_code`, `commune_name`, `province_name`, `old_admin_text` (T036).

```python
# backend/src/cuunan/geo/precision.py (T016)
PRECISE_MAX_M = 100.0
def uncertainty_m(loc: Location) -> float | None: ...  # Location.uncertainty_m nếu có, không thì số dự phòng ở bảng
def is_precise(loc: Location, radius_m: float) -> bool: ...
```

| Đầu vào | `uncertainty_m` | `is_precise(…, 800)` |
|---|---|---|
| Không có tọa độ | `None` | `False` |
| "nha o 13.0712, 109.2156" | `50.0` | `True` |
| Thiết bị báo sai số 3.000 m | `3000.0` | `False` |
| "so nha 12 xa Hoa Thinh" (tọa độ là tâm xã) | `7119.0` | `False` |
| Sự vụ mở từ sổ hộ, tọa độ thật của căn nhà | `30.0` | `True` |

Người gọi: `fusion/dedup.py` (T019), `fusion/evidence.py` (F10). `service/views.py` tính cờ `precise`;
`reports/cap.py` dùng `uncertainty_m` làm bán kính vùng tròn.

## 2. Khối `location` của dữ liệu sự vụ

Áp cho `GET /api/incidents`, `GET /api/incidents/{incident_id}` và sự kiện SSE `incident.upserted` (cùng
`incident_view()`). Năm khóa mới; các khóa cũ giữ nguyên tên và nghĩa.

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
    "plus_code": null,
    "uncertainty_m": 7119.0,
    "in_area": true,
    "precise": false,
    "doubt_vi": null
  }
}
```

(Tọa độ là tâm xã nên không có `plus_code`, và bán kính là cỡ của cả xã.)

| Khóa | Kiểu | Bất biến |
|---|---|---|
| `plus_code` | `string \| null` | mã đầy đủ khi tọa độ là một điểm được chỉ ra (trong tin, từ thiết bị, người trực ghim hay chọn gợi ý): 10 ký tự khi sinh từ tọa độ, hoặc đúng độ dài người gửi đã cho; `null` khi `locate()` lấy tâm xã |
| `uncertainty_m` | `number \| null` | mét, `null` khi không có tọa độ |
| `in_area` | `boolean \| null` | `false`: tọa độ ngoài địa bàn, chờ người trực xác minh; `null` khi không có tọa độ |
| `precise` | `boolean` | `true` ⇒ `resolution = toa_do` và `uncertainty_m` ≤ 100 |
| `doubt_vi` | `string \| null` | câu báo người trực khi vị trí còn điều chưa chắc (`data-model.md` mục 10); hiện nguyên văn cạnh vị trí, không cắt |

Bàn trực: hiện `plus_code` ở chi tiết sự vụ (T018) và vẽ vòng theo `uncertainty_m` (F12, `web/src/components/map/geo.ts`).
Gom cụm chấm chồng, nền bản đồ, khóa khung nhìn cũng thuộc F12.

## 3. `POST /api/incidents/{incident_id}/location` (có sẵn, `backend/src/cuunan/api/main.py:189-191`)

Thân `LocationIn` (`backend/src/cuunan/api/schemas.py:40-43`):

```json
{ "lat": 12.889, "lon": 109.257, "note": "ghim theo lời đội trưởng" }
```

| Trường hợp | Hiện nay | Sau GĐ0 | Sau GĐ1 |
|---|---|---|---|
| Ghim trong địa bàn, sự vụ ở `NEED_INFO` | 200; `toa_do`, độ tin cậy 0,95; sự vụ rời `NEED_INFO` | như cũ, thêm `plus_code`, `uncertainty_m = 30`, `precise = true` | thêm: xã tính lại theo ranh giới (T028) |
| Ghim ngoài vùng hoạt động | 200, nhận tọa độ | 409, thông điệp có "hỏi lại người dân" (F01 T017) | như GĐ0; thông điệp nêu tên xã của tỉnh bên |
| Thiếu danh tính | 401 | như cũ | như cũ |

Bản ghi nhật ký `SET_LOCATION`: không chép tọa độ thô sau F02 T027; từ T028 có mã xã trước khi ghim ở `commune_from`
(`data-model.md` mục 5). Ghim sang xã khác thì sự vụ chuyển sang hàng đợi của xã đó; cán bộ chỉ phụ trách xã cũ không còn
thấy nó (F26).

## 4. Phần đang làm — nhánh feat/goong-geo (chỉ liệt kê, không đặc tả lại)

`GET /api/geo/status`, `GET /api/geo/suggest`, `GET /api/geo/place`, `POST /api/incidents/{id}/location-candidates`
(cán bộ chọn ứng viên, hệ thống không tự áp), `set_location(..., source="goi_y_dia_chi")`, luật POL-007, lệnh
`cuunan-geo-check`. Nhánh đã gộp ngày 18/12/2026 (PR #162); ứng viên được chọn đi qua cùng `Location` và mang `uncertainty_m` theo cấp của
ứng viên.

## 5. `GET /api/incidents/{incident_id}/search-area` (T046)

Chỉ đọc, quyền `incident.read`, không ghi nhật ký. Không giúp được thì `available = false` kèm `why_not_vi`, các khóa khác là `null`
hoặc rỗng. Ví dụ với tin tổng hợp "xã Hòa Thịnh, tỉnh Đắk Lắk" (lược bớt):

```json
{
  "available": true,
  "clue": "xa_moi",
  "clue_vi": "Tin chỉ nêu tên xã mới: tính từ tâm xã.",
  "ask_vi": "Hỏi tên thôn và tên xã cũ, hoặc nhờ gửi vị trí trên điện thoại.",
  "note_vi": "Gợi ý theo số nhà nhìn từ vệ tinh, không phải vị trí đã xác minh. …",
  "first_km2": 4.7,
  "next_km2": 8.6,
  "places": [
    { "name_vi": "Quanh khu Mỹ Điền", "lat": 12.9, "lon": 109.2, "plus_code": "…", "houses": 174, "area_km2": 0.3, "share": 0.03 }
  ],
  "geojson": { "type": "FeatureCollection", "features": ["…"] }
}
```

- `geojson` có hai đối tượng, `properties.part` là `tim_truoc` và `tim_tiep`; các ô liền nhau trên một hàng đã gộp thành hình chữ nhật.
- `share` là phần trọng số của nơi đó trên cả vùng, không phải xác suất. Không hiện nó như xác suất.
- Nơi hiện vùng này phải hiện nguyên văn `note_vi` và nguồn "Số nhà: Microsoft Building Footprints (CDLA-Permissive-2.0)".
