# Mô hình dữ liệu (Phase 1): F08 — Chuẩn hóa vị trí: đơn vị hành chính cũ sang mới

**Đối chiếu mã**: commit `f79e2cc`, ngày 10/12/2026. GĐ0 không thêm hợp đồng và không đổi trường của hợp đồng nào;
bán kính bất định và cờ "chính xác" là giá trị tính. GĐ1 thêm một trường vào `Location` qua F01.

## 1. `Location` (có sẵn, `backend/src/cuunan/domain/models.py:80-110`)

| Trường | Kiểu | Ràng buộc | F08 điền thế nào |
|---|---|---|---|
| `raw_text` | `str` | ≤ 300 ký tự khi F08 dựng | gợi ý địa chỉ của bước trích xuất, không có thì toàn văn tin; ghim của cán bộ trực ghi chú thích |
| `lat`, `lon` | `float \| None` | đi cặp; trong khung lãnh thổ (`VN_LAT`, `VN_LON`); F01 thêm: trong vùng hoạt động khi có ngữ cảnh | tọa độ trong tin, Plus Code, ghim, hoặc tâm xã |
| `plus_code` | `str \| None` | GĐ0 thêm bất biến của F08: có tọa độ thì là mã đầy đủ 10 ký tự sinh từ `lat`, `lon` | T008 (R-01) |
| `commune_code` | `str \| None` | mã xã, phường mới (sau 1/7/2025) | bộ giải tên; GĐ1 thêm tra theo ranh giới cho tọa độ |
| `commune_name`, `province_name` | `str \| None` | tên mới đầy đủ ("Xã Hòa Thịnh", "Tỉnh Đắk Lắk") | bộ giải tên |
| `old_admin_text` | `str \| None` | chuỗi cũ đầy đủ "Xã …, Huyện …, Tỉnh …" khi giải từ tên cũ | bộ giải tên |
| `resolution` | `LocationResolution` | `toa_do` > `so_nha` > `thon_to` > `xa` > `khong_ro`; có tọa độ thì không là `khong_ro` | xem bảng 2 |
| `confidence` | `Score01` | 0–1 | xem bảng 2 |

Bất biến của bước định vị (GĐ0, khóa bằng kiểm thử T013):

- `resolution = toa_do` ⇔ tọa độ là điểm thật (tin, Plus Code, ghim).
- `resolution ∈ {so_nha, thon_to, xa}` ⇒ tọa độ là tâm xã (cũ hoặc mới) và `confidence ≤ 0,7`; nếu là `so_nha` hoặc
  `thon_to` thì `confidence ≤ 0,5` (`locate.py:61-72`).
- `resolution = khong_ro` ⇒ không có tọa độ, `confidence = 0`, và `commune_code`, `commune_name`, `province_name`,
  `old_admin_text` đều rỗng (T036, khóa bằng T035; mã hiện tại vi phạm: "nhà ở huyện Tây Hòa" mang 22255).

## 2. Bảng quyết định của `locate()` (sau GĐ0)

| Thứ tự | Điều kiện | `resolution` | `confidence` | `plus_code` | Ghi chú |
|---|---|---|---|---|---|
| 1 | Có cặp tọa độ hoặc đường link, trong vùng hoạt động | `toa_do` | 0,9 | mã đầy đủ từ tọa độ | GĐ1: thêm `commune_code` theo ranh giới |
| 1a | Có tọa độ nhưng ngoài vùng hoạt động | đi tiếp bước 2–4 | — | — | F01 T018: cờ `out_of_area` vào bản ghi `EXTRACT` |
| 2 | Có Plus Code đầy đủ, trong vùng | `toa_do` | 0,85 | mã đầy đủ | |
| 2a | Có mã ngắn, có xã tham chiếu, điểm khôi phục cách tâm xã không quá 3 lần bán kính cỡ xã (ít nhất 5 km, không quá 33 km) | `toa_do` | 0,85 | mã đầy đủ sau khôi phục | |
| 2b | Mã ngắn khôi phục xa hơn ngưỡng ở 2a, hoặc không có xã tham chiếu | đi tiếp bước 3–4 | — | — | R-02 |
| 3 | Không giải được xã, hoặc điểm bằng chứng < 1, hoặc chỉ có tên tỉnh | `khong_ro` | 0 | — | R-03; các trường xã rỗng (T036) |
| 4 | Có xã | `so_nha` / `thon_to` / `xa` theo từ khóa trong tin | `min(0,35 + 0,1 × điểm, 0,7)`, cấp thôn và số nhà tối đa 0,5 | — | tọa độ là tâm xã |

## 3. Bán kính bất định và cờ "chính xác" (hợp đồng C2; Vai A quyết 23/12/2026)

| Nguồn tọa độ | `uncertainty_m` | `precise` (điểm `toa_do`, bán kính ≤ 100 m) |
|---|---|---|
| Không có tọa độ | `null` | `false` |
| Cặp số, ghim GPS, link bản đồ trong tin | 50 | `true` |
| Plus Code | nửa đường chéo ô của mã, ít nhất 15 | `true` khi mã có từ 10 ký tự |
| Cán bộ trực ghim trên bản đồ | 30 | `true` |
| Vị trí thiết bị gửi | đúng giá trị thiết bị báo | `true` nếu ≤ 100 |
| Tâm xã, kể cả khi tin nêu số nhà hay thôn | bán kính tương đương của xã, √(diện tích / π) (`OperatingArea.radius_of`) | `false` |

`uncertainty_m` ghi vào `Location` lúc định vị, không suy lại từ `resolution`. Nơi cần biết điểm có đủ chính xác cho việc
của mình không thì hỏi `is_precise(loc, radius_m)` ở `geo/precision.py`: bước gộp hỏi theo 800 m (cùng số liên lạc: 100 m),
bằng chứng vùng ngập hỏi theo 100 m. Bản ghi cũ chưa có bán kính thì `uncertainty_m()` cho 100 m với `toa_do` và 3.000 m với
các nhãn khác (research.md R-04, R-07).

## 4. Khối `location` của dữ liệu sự vụ (`backend/src/cuunan/service/views.py:25-34`)

| Khóa | Có sẵn | Ý nghĩa |
|---|---|---|
| `lat`, `lon`, `resolution`, `confidence`, `commune`, `commune_code`, `province`, `old_admin` | có | như hiện nay |
| `plus_code` | mới (T017) | mã đầy đủ hoặc `null` |
| `uncertainty_m` | mới (T017) | số nguyên mét hoặc `null` (bảng 3) |
| `precise` | mới (T017) | `true` khi tọa độ đủ chính xác để so khoảng cách với bán kính gộp |

Web (`web/src/lib/api/types.ts`, `IncidentLocation`) thêm ba khóa (T018 của F08); `RESOLUTION_RADIUS_KM` bị bỏ khi F12 vẽ theo `uncertainty_m` (T036 của F12, GĐ1).

## 5. Bản ghi nhật ký F08 chạm tới (không thêm loại bản ghi)

| `action` | Ai ghi | Trường liên quan | Chủ thay đổi |
|---|---|---|---|
| `EXTRACT` | hệ thống hoặc mô hình | thêm `out_of_area: bool`, `out_of_area_km: int \| null`; không chép tọa độ | F01 (T018) |
| `SET_LOCATION` | người | sau F02 T027: `from`, `to`, `commune_code`, `loc_hash`; GĐ1 F08 thêm `commune_from` (xã trước khi ghim) | F02 (GĐ0), F08 (T028, GĐ1) |
| `OUTBOX` | hệ thống | `template_id = HOI_VI_TRI` | không đổi |
| chuyển trạng thái vào, ra `NEED_INFO` | hệ thống hoặc người | bản ghi chuyển của máy trạng thái | không đổi |

## 6. Tham số (hằng số trong mã, không có biến môi trường)

| Tham số | Giá trị | Nơi đặt |
|---|---|---|
| Tầm khôi phục Plus Code ngắn | 3 lần bán kính cỡ xã, trong khoảng 5–33 km | `backend/src/cuunan/geo/locate.py` |
| Bán kính GPS, cặp số, link bản đồ | 50 m | `backend/src/cuunan/geo/locate.py` |
| Bán kính ghim của cán bộ trực | 30 m | `backend/src/cuunan/service/center.py` |
| Ngưỡng "chính xác" | 100 m | `PRECISE_MAX_M` ở `backend/src/cuunan/domain/models.py` |

Các số này là số đặt tay; hiệu chuẩn ở T033.

## 7. Danh sách tên cũ giữ riêng (mới, GĐ1; `eval/geo/old_admin_names.csv`)

| Cột | Kiểu | Ràng buộc |
|---|---|---|
| `id` | chuỗi | duy nhất, dạng `OLD-001` |
| `text` | chuỗi | địa chỉ dùng tên cũ, viết mới, dữ liệu tổng hợp; không trùng biến thể của `admin_aliases.csv` hay tin của S1 sau khi gấp dấu |
| `expected_commune_code` | chuỗi | mã xã mới theo văn bản sắp xếp chính thức |
| `expected_commune_name` | chuỗi | tên xã mới |
| `form` | `co_dau` \| `khong_dau` \| `viet_tat` \| `ten_tron` | ≥ 30% dòng không phải `co_dau` [Mục tiêu] |
| `source_note` | chuỗi | điều, khoản của văn bản sắp xếp dùng để gán mã |
| `reviewer_1`, `reviewer_2` | chuỗi | vai người rà (không ghi tên trong repo công khai), hai người khác nhau |
| `note` | chuỗi | ghi chú bất đồng và cách giải quyết |

## 8. Lớp ranh giới xã (mới, GĐ1; `data/reference/communes.geojson`)

`FeatureCollection` gồm `Polygon` hoặc `MultiPolygon`; thuộc tính `commune_code`, `name`, `province_code`, `source`,
`license`, `retrieved_at`. Ràng buộc: số đối tượng bằng số xã, phường mới của tỉnh hoạt động; mỗi `commune_code` có
trong danh bạ địa danh; tâm xã của danh bạ nằm trong đa giác cùng mã (kiểm khi nạp, T027).

## 9. Trường độ chính xác thiết bị (GĐ1, đổi hợp đồng qua F01)

`Location.accuracy_m: int | None` (mới), 1–5000 m; chỉ có khi `resolution = toa_do` và nguồn là vị trí gửi từ thiết
bị (nút gửi vị trí của F05, F16). Validator: có `accuracy_m` thì phải có tọa độ. `uncertainty_m` lấy đúng giá trị
này thay cho 50 m mặc định.
