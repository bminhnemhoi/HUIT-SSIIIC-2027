# Mô hình dữ liệu (Phase 1): F08 — Chuẩn hóa vị trí: đơn vị hành chính cũ sang mới

**Đối chiếu mã**: commit `f79e2cc`, ngày 10/12/2026. GĐ0 không thêm hợp đồng và không đổi trường của hợp đồng nào;
bán kính bất định và cờ "chính xác" là giá trị tính. GĐ1 thêm hai trường vào `Location` qua F01: `accuracy_m` (mục 9), `doubt_vi` (mục 10).

## 1. `Location` (có sẵn, `backend/src/cuunan/domain/models.py:80-110`)

| Trường | Kiểu | Ràng buộc | F08 điền thế nào |
|---|---|---|---|
| `raw_text` | `str` | ≤ 300 ký tự khi F08 dựng | gợi ý địa chỉ của bước trích xuất, không có thì toàn văn tin; ghim của cán bộ trực ghi chú thích |
| `lat`, `lon` | `float \| None` | đi cặp; trong khung lãnh thổ (`VN_LAT`, `VN_LON`); F01 thêm: trong vùng hoạt động khi có ngữ cảnh | tọa độ trong tin, Plus Code, ghim, hoặc tâm xã |
| `plus_code` | `str \| None` | GĐ0 thêm bất biến của F08: có tọa độ thì là mã đầy đủ 10 ký tự sinh từ `lat`, `lon` | T008 (R-01) |
| `commune_code` | `str \| None` | mã xã, phường mới (sau 1/7/2025) | bộ giải tên; có tọa độ thì theo quy tắc ở mục 8 |
| `commune_name`, `province_name` | `str \| None` | tên mới đầy đủ ("Xã Hòa Thịnh", "Tỉnh Đắk Lắk") | bộ giải tên |
| `old_admin_text` | `str \| None` | chuỗi cũ đầy đủ "Xã …, Huyện …, Tỉnh …" khi giải từ tên cũ | bộ giải tên |
| `resolution` | `LocationResolution` | `toa_do` > `so_nha` > `thon_to` > `xa` > `khong_ro`; có tọa độ thì không là `khong_ro` | xem bảng 2 |
| `confidence` | `Score01` | 0–1 | xem bảng 2 |
| `doubt_vi` | `str \| None` | ≤ 300 ký tự; chỉ tên xã và khoảng cách làm tròn, không có tọa độ | mục 10 |

Bất biến của bước định vị (GĐ0, khóa bằng kiểm thử T013):

- `resolution = toa_do` ⇔ tọa độ là điểm thật (tin, Plus Code, ghim).
- `resolution ∈ {so_nha, thon_to, xa}` ⇒ tọa độ là tâm xã (cũ hoặc mới) và `confidence ≤ 0,7`; nếu là `so_nha` hoặc
  `thon_to` thì `confidence ≤ 0,5` (`locate.py:61-72`).
- `resolution = khong_ro` ⇒ không có tọa độ, `confidence = 0`, và `commune_code`, `commune_name`, `province_name`,
  `old_admin_text` đều rỗng (T036, khóa bằng T035; mã hiện tại vi phạm: "nhà ở huyện Tây Hòa" mang 22255).

## 2. Bảng quyết định của `locate()` (sau GĐ0)

| Thứ tự | Điều kiện | `resolution` | `confidence` | `plus_code` | Ghi chú |
|---|---|---|---|---|---|
| 1 | Có cặp tọa độ hoặc đường link, trong vùng hoạt động | `toa_do` | 0,9; mâu thuẫn với xã nêu trong tin: 0,5 | mã đầy đủ từ tọa độ | xã theo mục 8, câu báo theo mục 10 |
| 1a | Có tọa độ nhưng ngoài vùng hoạt động | đi tiếp bước 2–4 | — | — | F01 T018: cờ `out_of_area` vào bản ghi `EXTRACT` |
| 2 | Có Plus Code đầy đủ, trong vùng | `toa_do` | 0,85 | mã đầy đủ | |
| 2a | Có mã ngắn, có xã tham chiếu, điểm khôi phục cách tâm xã không quá 3 lần bán kính cỡ xã (ít nhất 5 km, không quá 33 km) | `toa_do` | 0,85 | mã đầy đủ sau khôi phục | |
| 2b | Mã ngắn khôi phục xa hơn ngưỡng ở 2a, hoặc không có xã tham chiếu | đi tiếp bước 3–4 | — | — | R-02 |
| 2c | Vị trí thiết bị gửi kèm tin, không trái với xã nêu trong tin | `toa_do` | 0,9 | mã đầy đủ từ tọa độ | xã theo mục 8. Trái với xã nêu trong tin thì đi tiếp bước 4, độ tin cậy tối đa 0,3 |
| 3 | Không giải được xã, hoặc điểm bằng chứng < 1, hoặc chỉ có tên tỉnh | `khong_ro` | 0 | — | R-03; các trường xã rỗng (T036) |
| 3b | Có xã, và danh bạ có đúng một thôn có tên trùng tên trong tin | `thon_to` | `min(0,35 + 0,1 × điểm, 0,7)`; xã cũ đã bị chia tối đa 0,5 | — | tọa độ là điểm thôn; xã là phần chứa thôn (mục 11) |
| 4 | Có xã | `so_nha` / `thon_to` / `xa` theo từ khóa trong tin | `min(0,35 + 0,1 × điểm, 0,7)`, cấp thôn và số nhà tối đa 0,5; xã cũ đã bị chia tối đa 0,5 | — | tọa độ là tâm xã |

## 3. Bán kính bất định và cờ "chính xác" (hợp đồng C2; Vai A quyết 23/12/2026)

| Nguồn tọa độ | `uncertainty_m` | `precise` (điểm `toa_do`, bán kính ≤ 100 m) |
|---|---|---|
| Không có tọa độ | `null` | `false` |
| Cặp số, ghim GPS, link bản đồ trong tin | 50 | `true` |
| Plus Code | nửa đường chéo ô của mã, ít nhất 15 | `true` khi mã có từ 10 ký tự |
| Cán bộ trực ghim trên bản đồ | 30 | `true` |
| Vị trí thiết bị gửi | đúng giá trị thiết bị báo | `true` nếu ≤ 100 |
| Điểm của thôn có tên trong danh bạ | 2.000 | `false` |
| Tâm xã, kể cả khi tin nêu số nhà hay thôn mà danh bạ không có | bán kính tương đương của xã, √(diện tích / π) (`OperatingArea.radius_of`) | `false` |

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
| `doubt_vi` | mới (23/12/2026) | câu báo người trực, hoặc `null` (mục 10) |
| `hamlet`, `commune_centre`, `place_note_vi` | mới (25/12/2026) | tên thôn tin nêu; tọa độ chỉ là tâm xã; câu nói điểm là gì (mục 11) |

Web (`web/src/lib/api/types.ts`, `IncidentLocation`) thêm ba khóa (T018 của F08); `RESOLUTION_RADIUS_KM` bị bỏ khi F12 vẽ theo `uncertainty_m` (T036 của F12, GĐ1).

## 5. Bản ghi nhật ký F08 chạm tới (không thêm loại bản ghi)

| `action` | Ai ghi | Trường liên quan | Chủ thay đổi |
|---|---|---|---|
| `EXTRACT` | hệ thống hoặc mô hình | thêm `out_of_area: bool`, `out_of_area_km: int \| null`; không chép tọa độ. `location_doubt: true` khi vị trí mang câu báo (mục 10), không có khóa này khi không có câu báo | F01 (T018), F08 |
| `SET_LOCATION` | người | sau F02 T027: `from`, `to`, `commune_code`, `loc_hash`; từ 23/12/2026 thêm `commune_from` (mã xã trước khi ghim) | F02 (GĐ0), F08 (T028) |
| `OUTBOX` | hệ thống | `template_id = HOI_VI_TRI` | không đổi |
| chuyển trạng thái vào, ra `NEED_INFO` | hệ thống hoặc người | bản ghi chuyển của máy trạng thái | không đổi |

## 6. Tham số (hằng số trong mã, không có biến môi trường)

| Tham số | Giá trị | Nơi đặt |
|---|---|---|
| Tầm khôi phục Plus Code ngắn | 3 lần bán kính cỡ xã, trong khoảng 5–33 km | `backend/src/cuunan/geo/locate.py` |
| Bán kính GPS, cặp số, link bản đồ | 50 m | `backend/src/cuunan/geo/locate.py` |
| Bán kính ghim của cán bộ trực | 30 m | `backend/src/cuunan/service/center.py` |
| Ngưỡng "chính xác" | 100 m | `PRECISE_MAX_M` ở `backend/src/cuunan/domain/models.py` |
| Tọa độ trái với xã nêu trong tin | cách xã đó trên 2 km và ngoài vòng bất định | `CONFLICT_M` ở `backend/src/cuunan/geo/locate.py` |
| Tọa độ tự nó cho biết xã | vòng bất định tối đa 1 km | `POINT_NAMES_COMMUNE_M` ở `backend/src/cuunan/geo/locate.py` |
| Dải sát ranh giới tỉnh còn tính là trong địa bàn | 300 m | `EDGE_SLACK_M` ở `backend/src/cuunan/geo/boundaries.py` |
| Hai tin khác mã xã vẫn có thể là một sự vụ | điểm chính xác cách tâm xã kia không quá 3 lần bán kính xã | `COMMUNE_REACH` ở `backend/src/cuunan/fusion/dedup.py` |

Bốn số đầu là số đặt tay. Bốn số sau chọn theo số đo trên địa chỉ thật và ranh giới chính thức (research.md R-06, chạy lại
bằng `eval/geo/point_rules.py`), trừ dải 300 m là sai số đơn giản hóa ranh giới cộng sai số GPS.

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

## 8. Lớp ranh giới xã (T026, T027; nguồn và số đo ở research.md R-06)

Hai tệp `FeatureCollection` do `data/tools/build_communes.py` dựng:

- `data/reference/communes.geojson`: 102 xã, phường của tỉnh hoạt động;
- `data/reference/communes-giap-ranh.geojson`: 47 xã của tỉnh bên nằm quanh địa bàn, để biết một điểm ở tỉnh khác hay ngoài
  biển.

Mỗi đối tượng có `commune_code`, `name`, `province`, `province_code`, `area_km2`. Nguồn, giấy phép, ngày của nguồn, ngày tải,
mã băm tệp gốc và dung sai đơn giản hóa ghi một lần ở đầu tệp. Ràng buộc: mã xã trùng khít danh bạ địa danh
(`operating_area` từ chối bản đồ thiếu hoặc thừa xã); tâm xã của danh bạ nằm trong đa giác cùng mã.

**Xã của một tọa độ** (`locate()` và ghim của cán bộ trực):

| Tình huống | `commune_code` |
|---|---|
| Vòng bất định còn chạm xã nêu trong tin | xã nêu trong tin |
| Không chạm, bán kính ≤ 1 km | xã có ranh giới chứa điểm; sát ranh tỉnh dưới 300 m thì xã gần nhất của tỉnh |
| Không chạm, bán kính trên 1 km | xã nêu trong tin nếu có, không thì rỗng |
| Ngoài khơi, ngoài địa bàn | xã nêu trong tin nếu có, không thì rỗng |

**Vùng hoạt động** (F01) là hợp các đa giác xã, cộng 300 m sát ranh và mặt biển trong khung bao cũ (thuyền ngoài khơi vẫn thuộc
địa bàn). Đất của tỉnh bên là ngoài địa bàn. Thiếu tệp ranh giới thì trở lại khung bao như trước.

## 9. Trường độ chính xác thiết bị (GĐ1, đổi hợp đồng qua F01)

`Location.accuracy_m: int | None` (mới), 1–5000 m; chỉ có khi `resolution = toa_do` và nguồn là vị trí gửi từ thiết
bị (nút gửi vị trí của F05, F16). Validator: có `accuracy_m` thì phải có tọa độ. `uncertainty_m` lấy đúng giá trị
này thay cho 50 m mặc định.

## 10. `Location.doubt_vi`: điều chưa chắc về vị trí (mới, 23/12/2026; chủ F01 chưa rà)

Một câu tiếng Việt cho người trực, sinh bằng quy tắc. Sáu tình huống:

| Tình huống | Vị trí được giữ | Câu báo |
|---|---|---|
| Tọa độ, link, Plus Code đầy đủ hoặc ghim cách xã nêu trong tin quá 2 km (và quá vòng bất định của nó) | tọa độ, `confidence` 0,5 | "Tin nêu Xã A nhưng tọa độ gửi kèm ở Xã B, cách khoảng N km: gọi lại xác minh trước khi điều đội." |
| Máy gửi tin ở xa xã nêu trong tin như trên | xã nêu trong tin, `confidence` ≤ 0,3 | "Máy gửi tin ở Xã B, cách Xã A (xã nêu trong tin) khoảng N km: tạm lấy xã trong tin, gọi lại để hỏi chỗ cần cứu." |
| Plus Code ngắn chỉ ra chỗ ngoài tầm xã | xã nêu trong tin, `confidence` ≤ 0,3 | "Mã Plus Code trong tin chỉ ra chỗ ngoài tầm Xã A: không dùng mã, gọi lại hỏi vị trí." |
| Xã cũ nêu trong tin đã bị chia cho nhiều xã mới, và không có tọa độ | xã đang chứa tâm xã cũ, `confidence` ≤ 0,5 | "Xã Hòa Trị cũ nay chia cho Xã Phú Hòa 2 và Phường Tuy Hòa: hỏi tên thôn để biết xã nào." |
| Tin nêu hai xã khác tên | xã của người gặp nạn, `confidence` ≤ 0,5 | "Tin nêu Xã A và Xã B: tạm lấy Xã A, gọi lại để hỏi chỗ cần cứu." |
| Tên xã có ở hai nửa của tỉnh, mà nơi được chọn chỉ hơn nhờ địa bàn ưu tiên (`area_hint_old_provinces`), và không có tọa độ | nơi thuộc địa bàn ưu tiên, `confidence` ≤ 0,5 | "Hai nơi cùng tên: Xã Hòa Thắng, Huyện Phú Hòa cũ, nay là Xã Phú Hòa 1; và Xã Hòa Thắng, Thành phố Buôn Ma Thuột cũ, nay là Phường Tân Lập. Đang lấy nơi đầu theo địa bàn trực: hỏi huyện cũ." |

Vị trí mang câu báo thì: hiện cho cán bộ của mọi xã (F26 R7, vì chưa biết là xã nào); không chặn gộp trùng vì khác xã (F09);
câu báo là một dòng của lý do xếp mức, nên đi theo thẻ nhiệm vụ của đội (`TaskCard.rationale_vi`). Người trực ghim lại thì
câu báo mất.

## 11. Danh bạ thôn (T039, T040; số đo ở research.md R-11)

`data/reference/thon.csv`, do `data/tools/build_hamlets.py` dựng. Dòng đầu ghi nguồn, giấy phép, ngày và mã băm của bản trích
OpenStreetMap.

| Cột | Ý nghĩa |
|---|---|
| `commune_code` | mã xã mới có ranh giới chứa điểm |
| `name` | tên thôn như trên bản đồ; tên khác của cùng một nơi là một dòng riêng |
| `lat`, `lon` | điểm của thôn |
| `osm_id` | mã đối tượng để tra ngược |

Không có thôn chỉ có số, không có điểm mang đúng tên xã cũ hay mới. Thiếu tệp hay tệp hỏng thì định vị như khi chưa có danh bạ.

## 12. Số nhà theo ô (T044, T045; số đo ở research.md R-12)

`data/reference/nha-theo-o.csv`, do `data/tools/build_house_counts.py` dựng từ dấu chân công trình của Microsoft. Dòng đầu ghi
nguồn, giấy phép và ngày của dữ liệu.

| Cột | Ý nghĩa |
|---|---|
| `commune_code` | mã xã mới có ranh giới chứa công trình |
| `row` | hàng của ô 200 m, cùng lưới với `backend/src/cuunan/geo/grid.py` |
| `cells` | các ô có công trình trên hàng đó, mỗi ô là `bước:số công trình`; bước là số cột tính từ ô trước |

Có 1.082.809 công trình ở 105.166 ô, đủ 102 xã. Công trình gồm cả nhà kho, trường học, chuồng trại. Thiếu tệp hay tệp hỏng thì không có
vùng nên tìm trước, mọi thứ khác chạy như cũ.

## 11. `Location.hamlet_vi`, `Location.commune_centre`: tọa độ là gì (mới, 25/12/2026; chủ F01 chưa rà)

`resolution` nói tin nêu tới đâu. Tin ghi "thôn 2 xã Hòa Thịnh" có `resolution = thon_to` nhưng danh bạ không đặt điểm cho thôn đánh số
(AC-F08-29), nên tọa độ là tâm xã, sai số cỡ cả xã.

| Trường | Kiểu | Ý nghĩa |
|---|---|---|
| `hamlet_vi` | `str \| None`, ≤ 80 ký tự | thôn, khu phố người gửi nêu, viết thường từ chỉ loại ("thôn 2"); nêu nhiều thì cách nhau bằng dấu phẩy. Trong API: chỉ có ở phiếu chi tiết của bàn trực, và ở sự vụ đã giao đội; chỗ khác là `null`. Xóa cùng nội dung tin (F28) |
| `commune_centre` | `bool`, mặc định `False` | tọa độ chỉ là tâm xã |

`geo/place_note.py::place_note_vi` sinh câu cho người đọc, chỉ khi bán kính từ 250 m:

- Tâm xã: "Điểm này là tâm xã Hòa Thịnh, sai số khoảng 7 km, không phải chỗ người gặp nạn. Tin nêu: thôn 2."
- Điểm của thôn: "Điểm này là vị trí thôn Mỹ Điền trên bản đồ, sai số khoảng 2 km."
