# Ghi công nguồn dữ liệu bên thứ ba

F28 T053, AC-F28-18. Claude soạn ngày 23/12/2026 bằng cách đối chiếu mã trên `feat/khung-du-an` (sau `cca2176`).
**Vai D (giao diện) và Vai A chưa rà.**

`backend/tests/test_transparency_pack.py::test_attribution_sources_listed` kiểm trang này ở mỗi yêu cầu gộp mã.
Với mỗi nguồn ghi "đang dùng", ít nhất một tệp ở cột "Nơi hiển thị" phải có thật và phải chứa đúng chuỗi ở cột "Chuỗi
trong mã". Vì vậy trang này không thể nhận là có ghi công khi giao diện không hiện câu đó. Nguồn ghi "thiếu ghi công"
là khoảng hở đã biết, kèm tính năng phải sửa.

## Nguồn trên bàn trực và trang Toàn quốc

| Nguồn | Giấy phép | Câu ghi công | Nơi hiển thị | Chuỗi trong mã | Trạng thái |
|---|---|---|---|---|---|
| Nền bản đồ ngoại tuyến Protomaps, dữ liệu OpenStreetMap, cắt theo khung Đắk Lắk | ODbL 1.0 (dữ liệu OSM) | "Protomaps · © OpenStreetMap contributors", có liên kết tới trang bản quyền của OSM | Ô ghi công của bản đồ sự vụ: `web/src/components/map/basemap.ts` (hằng `BASEMAP_ATTRIBUTION`), `web/src/components/map/incident-map.tsx` (màn bàn trực đặt ô ở góc dưới trái). Chỉ hiện khi máy có tệp nền | `OpenStreetMap contributors` | đang dùng |
| Ranh 102 xã Đắk Lắk sau sáp nhập, từ OpenStreetMap | ODbL 1.0 | "© OpenStreetMap contributors" trên bản đồ sự vụ; "Ranh xã: © OpenStreetMap contributors (ODbL)" trên màn atlas tỉnh | `web/src/components/map/incident-map.tsx` (nguồn `communes`, hiện cả khi thiếu tệp nền), `web/src/components/atlas/province-view.tsx` | `OpenStreetMap contributors` | đang dùng |
| Ranh 34 tỉnh và hai quần đảo: COD-AB Việt Nam của OCHA, nguồn Cục Thống kê, ranh giới từ 01/7/2025 | CC BY-IGO 3.0 | "Ranh tỉnh: OCHA, Cục Thống kê (CC BY-IGO 3.0)" trên bản đồ sự vụ; "Ranh giới: OCHA, Cục Thống kê Việt Nam (CC BY-IGO 3.0)" trên màn atlas | `web/src/components/map/incident-map.tsx`, `web/src/components/atlas/atlas-view.tsx` | `CC BY-IGO 3.0` | đang dùng |
| Ảnh phong cảnh từng tỉnh, từ Wikimedia Commons (`web/src/components/vnmap/photos.json`) | Theo từng ảnh: CC0, phạm vi công cộng, CC BY 2.0 tới 4.0, CC BY-SA 2.0 tới 4.0 | "Ảnh: cảnh, tác giả, giấy phép", giấy phép là liên kết tới trang ảnh gốc | `web/src/components/vnmap/vietnam-map.tsx` (ngăn tỉnh) | `photo.license` | đang dùng |
| Ảnh bóng đổ địa hình: NASA GIBS, ASTER GDEM | Dữ liệu của NASA. Điều kiện dùng chưa đối chiếu với văn bản gốc | "Địa hình: NASA GIBS, ASTER GDEM" | `web/src/components/vnmap/dict.ts`, `web/src/components/vnmap/vietnam-map.tsx` | `NASA GIBS` | đang dùng |
| Thời tiết lúc này, qua `/weather-now`, và mưa 72 giờ ngày 21/11/2025 (`web/src/components/vnmap/data/rain72-2025-11-21.json`, lịch sử ERA5): Open-Meteo | CC BY 4.0, theo trang điều khoản của Open-Meteo (đọc 23/12/2026). Dữ liệu tái phân tích của Copernicus C3S theo giấy phép Copernicus (chưa đọc) | Open-Meteo yêu cầu liên kết cạnh mọi chỗ hiển thị dữ liệu, gợi ý câu "Weather data by Open-Meteo.com". Giao diện chưa có câu này | chưa có | | thiếu ghi công; F28 T055 (trang Toàn quốc của F41, Vai D) thêm câu và liên kết cạnh lớp thời tiết và cột mưa |
| Lớp ngập vệ tinh Copernicus EMS EMSR848 | Theo chính sách dữ liệu của Copernicus EMS (chưa đọc văn bản) | Sẽ theo yêu cầu của nguồn khi đưa vào | chưa có | | chưa dùng; F10 thay 10 đa giác ngập minh họa của `data/reference/flood_zones.geojson`. Lớp hiện tại là dữ liệu tổng hợp và ghi "Ngập: dữ liệu tổng hợp" |
| Đa giác xã COD-AB của OCHA, gốc Cục Đo đạc, Bản đồ và Thông tin địa lý Việt Nam, bản ngày 18/02/2026 (`data/reference/communes.geojson`, `communes-giap-ranh.geojson`) | CC BY-IGO 3.0 | "Ranh giới: OCHA, Cục Đo đạc, Bản đồ và Thông tin địa lý Việt Nam (CC BY-IGO 3.0)" | Máy chủ dùng từ 23/12/2026 để gán xã cho tọa độ (F08), chưa vẽ lên bản đồ. `GET /api/reference/commune-risk` (F22) trả các đa giác này, nên màn nào vẽ lớp nguy cơ theo xã phải hiện câu ghi công | `CC BY-IGO 3.0` | chưa dùng trên giao diện; F22 T005 (Vai D) vẽ lớp này |
| Số công trình theo ô 200 m, từ Microsoft Building Footprints bản 23/02/2026 (`data/reference/nha-theo-o.csv`) | CDLA-Permissive-2.0 | "Số nhà: Microsoft Building Footprints (CDLA-Permissive-2.0)" | Máy chủ dùng từ 24/12/2026 ở `GET /api/incidents/{incident_id}/search-area`, chưa vẽ lên bản đồ | `Microsoft Building Footprints` | chưa dùng trên giao diện; F08 T048 (Vai D) vẽ lớp này |

## Rủi ro chủ quyền

**Rủi ro.** Nền bản đồ dựng từ dữ liệu mở cộng đồng có thể mang tên gọi hoặc đường ranh giới không đúng chủ quyền của
Việt Nam đối với quần đảo Hoàng Sa và quần đảo Trường Sa, nếu bản đồ hiện tới vùng biển đó.

**Biện pháp hiện có trong mã** (F12, F41):

- **Nền chi tiết chỉ trong Đắk Lắk.**
  - Nền OSM được cắt đúng khung `MAP_MAX_BOUNDS`: tỉnh Đắk Lắk sau sáp nhập, cộng lề khoảng 0,3°
    (`web/src/lib/config.ts`). `web/scripts/fetch-tiles.mjs` dùng cùng khung này.
  - Khung không chạm hai quần đảo, nên nền không bao giờ mang nhãn của bên khác ở đó.
  - Kiểm thử "không bao giờ chạm Hoàng Sa, Trường Sa (cách ít nhất 1° kinh)" ở `web/test/basemap.test.mjs` giữ điều
    này.
- **Tầm cả nước chỉ dùng ranh giới của ta.**
  - Khi lùi ra tầm cả nước (`VN_VIEW_BOUNDS`), bản đồ chỉ vẽ ranh 34 tỉnh và hai quần đảo của COD-AB, không dùng nền
    nước ngoài.
  - Hai nhãn tiếng Việt "Quần đảo Hoàng Sa" và "Quần đảo Trường Sa" được vẽ bằng mã
    (`web/src/components/map/incident-map.tsx`).
  - Màn atlas và trang Toàn quốc cũng vẽ hai quần đảo từ dữ liệu riêng (`web/src/components/atlas/atlas-view.tsx`).
- **Nhãn tiếng Việt.** Nhãn địa danh của nền chọn tên tiếng Việt (`name:vi`) trước tên gốc
  (`web/src/components/map/basemap.ts`).

Bản nháp spec ghi biện pháp là "khóa khung nhìn trong Đắk Lắk". Mã hiện tại cho lùi ra cả nước, nhưng ngoài Đắk Lắk
chỉ dùng ranh giới vẽ từ dữ liệu COD-AB như trên.

## Nguồn không cần câu ghi công trên giao diện

Các nguồn dưới đây đã có dòng ở `docs/KHAI-BAO-SU-DUNG-AI.md` mục 4.

- **Phông chữ:** Be Vietnam Pro (`@fontsource/be-vietnam-pro`) và Noto Sans của bộ glyph nền, cùng giấy phép OFL-1.1.
  OFL-1.1 yêu cầu giữ văn bản giấy phép kèm tệp phông, không yêu cầu câu ghi công trên màn hình.
- **Sprite của nền bản đồ:** giấy phép MIT.

## Việc còn mở

0. **Tên cơ quan gốc của COD-AB** (Vai D): giao diện đang ghi "Cục Thống kê" theo bản tải trước. Trang của bộ dữ liệu ở bản
   ngày 18/02/2026 ghi nguồn là Cục Đo đạc, Bản đồ và Thông tin địa lý Việt Nam. Đổi câu khi thay bản ranh tỉnh.
1. **Ghi công Open-Meteo trên trang Toàn quốc** (F28 T055, Vai D): thêm "Weather data by Open-Meteo.com" kèm liên kết cạnh
   lớp thời tiết và cột mưa. Khi xong, đổi dòng trên thành "đang dùng" kèm tệp và chuỗi trong mã.
2. **Ghi việc đã sửa ảnh** (F28 T055, Vai D):
   - CC BY và CC BY-SA đòi ghi rõ nếu ảnh đã bị sửa. Câu ghi công ảnh tỉnh hiện chưa nói ảnh đã được cắt theo hình
     tỉnh và thu nhỏ.
   - `photos.json` đã có sẵn trường `edit` để hiện việc này.
3. **Hình tỉnh của trang Toàn quốc** (F28 T055, Vai D): `web/src/components/vnmap/vn-map-data.json` chưa ghi nguồn hình
   tỉnh, cả trong tệp lẫn trên trang. Cần chủ trang xác nhận nguồn, có thể cùng COD-AB của OCHA, rồi thêm câu ghi công.
4. **Văn bản điều kiện dùng chưa đọc** (Vai A): NASA GIBS và ASTER GDEM; giấy phép Copernicus cho dữ liệu ERA5 và cho
   Copernicus EMS.
