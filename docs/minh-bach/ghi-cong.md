# Ghi công nguồn dữ liệu bên thứ ba

F28 T053, AC-F28-18. Claude soạn ngày 23/12/2026, đối chiếu lại với mã giao diện ngày 24/12/2026 (thêm các nguồn của hai
màn 3D). **Vai D (giao diện) và Vai A chưa rà.**

`backend/tests/test_transparency_pack.py` kiểm trang này ở mỗi yêu cầu gộp mã, theo hai chiều:

- `test_attribution_sources_listed`: với mỗi nguồn ghi "đang dùng", ít nhất một tệp ở cột "Nơi hiển thị" phải có thật và
  phải chứa đúng chuỗi ở cột "Chuỗi trong mã". Vì vậy trang này không thể nhận là có ghi công khi giao diện không hiện câu
  đó. Nguồn ghi "thiếu ghi công" là khoảng hở đã biết, kèm tính năng phải sửa.
- `test_every_source_on_screen_has_an_attribution_row`: nguồn được nhắc tên trong mã giao diện mà không có dòng ở đây,
  hoặc chỉ ghi "chưa dùng", thì kiểm thử đỏ. Tệp được dẫn mà không màn nào nhập cũng đỏ.

"Chưa đọc điều khoản" nghĩa là không tài liệu nào trong repo ghi rằng có người đã đọc văn bản gốc của nguồn đó.

## Bàn trực và các màn của xã

| Nguồn | Giấy phép | Câu ghi công | Nơi hiển thị | Chuỗi trong mã | Trạng thái |
|---|---|---|---|---|---|
| Nền bản đồ ngoại tuyến Protomaps, dữ liệu OpenStreetMap, cắt theo khung Đắk Lắk | ODbL 1.0 (dữ liệu OSM) | "Protomaps · © OpenStreetMap contributors", có liên kết tới trang bản quyền của OSM | Ô ghi công của bản đồ sự vụ: `web/src/components/map/basemap.ts` (hằng `BASEMAP_ATTRIBUTION`), `web/src/components/map/incident-map.tsx` (màn bàn trực đặt ô ở góc dưới trái). Chỉ hiện khi máy có tệp nền | `OpenStreetMap contributors` | đang dùng |
| Ranh 102 xã Đắk Lắk sau sáp nhập, từ OpenStreetMap | ODbL 1.0 | "© OpenStreetMap contributors" trên bản đồ sự vụ; "Ranh xã: © OpenStreetMap contributors (ODbL)" trên màn Tỉnh | `web/src/components/map/incident-map.tsx` (nguồn `communes`, hiện cả khi thiếu tệp nền), `web/src/components/atlas/province-view.tsx` | `OpenStreetMap contributors` | đang dùng |
| Điểm thôn, buôn, khu phố của OpenStreetMap (`data/reference/thon.csv`) | ODbL 1.0 | "© OpenStreetMap contributors" | Máy chủ dùng để đặt điểm cho tin nêu tên thôn; điểm đó hiện trên bản đồ sự vụ, nơi luôn có ô ghi công của OpenStreetMap: `web/src/components/map/incident-map.tsx` | `OpenStreetMap contributors` | đang dùng |
| Mạng đường và bảng thời gian đi của OpenStreetMap (`data/reference/road_graph/`, `data/reference/travel_time/travel_times.json`) | ODbL 1.0 | "© OpenStreetMap contributors" | Máy chủ dùng để tính phút tới nơi và tuyến tránh ngập; tuyến hiện trên bản đồ màn Điều động, nơi luôn có ô ghi công của OpenStreetMap: `web/src/components/map/incident-map.tsx` | `OpenStreetMap contributors` | đang dùng |
| Ranh 34 tỉnh và hai quần đảo: COD-AB Việt Nam của OCHA, nguồn Cục Thống kê, ranh giới từ 01/7/2025 | CC BY-IGO 3.0 | "Ranh tỉnh: OCHA, Cục Thống kê (CC BY-IGO 3.0)" | `web/src/components/map/incident-map.tsx`. Tệp `atlas-view.tsx` cũng có câu này nhưng không màn nào còn dùng tệp đó | `CC BY-IGO 3.0` | đang dùng |
| Độ cao Copernicus DEM GLO-30 (`web/public/dem/`), sa bàn 3D mở từ bản đồ sự vụ | Giấy phép của Copernicus WorldDEM-30, tóm tắt và hai câu bắt buộc ở `web/public/dem/NOTICE.md` | "Địa hình: dữ liệu độ cao Copernicus GLO-30 (30 m)" | `web/src/components/map3d/dem.ts` | `Copernicus GLO-30` | đang dùng |
| Độ cao Copernicus DEM GLO-30 của sa bàn nước dâng (F40), dựng tại máy vào `web/public/sandbox/` | Giấy phép của Copernicus WorldDEM-30; câu ghi nguồn và câu miễn trừ nguyên văn ở `data/sandbox/sources.toml` | "produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA; all rights reserved" | Ô ghi công của bản đồ và mục nguồn của bảng số ở màn `/sa-ban`, lấy từ bản kê của gói dữ liệu: `web/src/components/sandbox/sandbox-map.tsx`, `web/src/components/sandbox/numbers-panel.tsx`. Ranh xã trên màn này ghi "© OpenStreetMap contributors" | `dataset.attribution` | đang dùng |
| Đa giác xã COD-AB của OCHA, gốc Cục Đo đạc, Bản đồ và Thông tin địa lý Việt Nam, bản ngày 18/02/2026 (`data/reference/communes.geojson`, `communes-giap-ranh.geojson`) | CC BY-IGO 3.0 | "Ranh giới: OCHA, Cục Đo đạc, Bản đồ và Thông tin địa lý Việt Nam (CC BY-IGO 3.0)" | Lớp nguy cơ theo xã trên bản đồ bàn trực (F22): `web/src/lib/vocab-ban-do.ts`. Máy chủ cũng dùng để gán xã cho tọa độ (F08) | `CC BY-IGO 3.0` | đang dùng |
| Số công trình theo ô 200 m, từ Microsoft Building Footprints bản 23/02/2026 (`data/reference/nha-theo-o.csv`) | CDLA-Permissive-2.0 | "Số nhà: Microsoft Building Footprints (CDLA-Permissive-2.0)" | Dòng nguồn của lớp "nơi nên tìm trước" trên bản đồ bàn trực (F08 T048): `web/src/lib/vocab-ban-do.ts` | `Microsoft Building Footprints` | đang dùng |
| Lớp ngập vệ tinh Copernicus EMS EMSR848 AOI17 (`data/reference/flood_zones_emsr848.geojson`, chỉ từ ảnh Sentinel-1), làm bằng chứng và vùng chặn đường của S1 | Điều khoản Copernicus EMS bản sửa 07/06/2023, đọc 31/12/2026 (Claude đọc, Minh chưa rà): được sao chép, phân phối, sửa đổi; phải nêu nguồn. Trang câu ghi công mẫu trả lỗi 404 nên câu ghi công do đội soạn | "Ngập: Copernicus EMSR848" ở ô ghi công của bản đồ; câu đầy đủ "Copernicus Emergency Management Service (© Liên minh châu Âu, 2025), EMSR848 AOI17, đã cắt và đơn giản hóa" trong từng bằng chứng vùng ngập | `web/src/components/map/incident-layers.ts`, `web/src/components/map/incident-map.tsx` | `Copernicus EMSR848` | đang dùng từ 31/12/2026, chỉ ở S1. S5 và kiểm thử còn dùng lớp minh họa, ghi "Ngập: dữ liệu tổng hợp" |
| Mưa 6 giờ của 11 xã S1 (`data/reference/rainfall_s1.json`): Open-Meteo | CC BY 4.0, đọc 31/12/2026 (Claude đọc, Minh chưa rà) | "Weather data by Open-Meteo.com" kèm liên kết, trong từng bằng chứng mưa của sự vụ | `web/src/components/console/incident-detail.tsx` | `open-meteo.com` | đang dùng từ 31/12/2026, chỉ ở S1 |

## Trang Toàn quốc (`/ca-nuoc`)

| Nguồn | Giấy phép | Câu ghi công | Nơi hiển thị | Chuỗi trong mã | Trạng thái |
|---|---|---|---|---|---|
| Ảnh phong cảnh từng tỉnh, từ Wikimedia Commons (`web/src/components/vnmap/photos.json`) | Theo từng ảnh: CC0, phạm vi công cộng, CC BY 2.0 tới 4.0, CC BY-SA 2.0 tới 4.0 | "Ảnh: cảnh, tác giả, giấy phép", giấy phép là liên kết tới trang ảnh gốc | `web/src/components/vnmap/vietnam-map.tsx` (ngăn tỉnh) | `photo.license` | đang dùng |
| Ảnh bóng đổ địa hình: NASA GIBS, ASTER GDEM | Dữ liệu của NASA. Chưa đọc điều khoản | "Địa hình: NASA GIBS, ASTER GDEM" | `web/src/components/vnmap/dict.ts`, `web/src/components/vnmap/vietnam-map.tsx` | `NASA GIBS` | đang dùng |
| Thời tiết lúc này, qua `/weather-now`, và mưa 72 giờ ngày 21/11/2025 (`web/src/components/vnmap/data/rain72-2025-11-21.json`, lịch sử ERA5): Open-Meteo | CC BY 4.0, theo trang điều khoản của Open-Meteo (đọc 23/12/2026). API miễn phí chỉ cho dùng phi thương mại. Dữ liệu tái phân tích của Copernicus C3S theo giấy phép Copernicus (chưa đọc điều khoản) | "Weather data by Open-Meteo.com" kèm liên kết, cạnh ô thời tiết và ở cuối ngăn tỉnh | `web/src/components/vnmap/credits.tsx` | `Weather data by Open-Meteo.com` | đang dùng |
| Hình 34 tỉnh và hai quần đảo của trang Toàn quốc (`web/src/components/vnmap/vn-map-data.json`) | CC BY-IGO 3.0. Tệp không tự ghi nguồn; đối chiếu 30/12/2026 (Claude, Vai D chưa xác nhận): cả 8.283 đỉnh cách ranh giới COD-AB của OCHA trong `web/public/geo/vn-provinces.geojson` không quá 115 m, nên đây là cùng bộ đã bớt đỉnh | "Ranh tỉnh: OCHA, Cục Thống kê (CC BY-IGO 3.0), đã giản lược nét. Sơ đồ minh họa, không phải bản đồ chính thức." | `web/src/components/vnmap/credits.tsx` | `CC BY-IGO 3.0` | đang dùng |

## Màn Toàn cảnh 3D Đông Hòa (`/toan-canh`) và màn 3D cả nước (`/toan-canh/ca-nuoc`)

Nguồn, giấy phép và cách xử lý của từng tệp nằm ở `web/public/geo3d/NOTICE.md`; kiểm thử
`test_geo3d_notice_names_every_file` buộc mọi tệp trong thư mục đó có dòng.

| Nguồn | Giấy phép | Câu ghi công | Nơi hiển thị | Chuỗi trong mã | Trạng thái |
|---|---|---|---|---|---|
| Độ sâu ngập ngày 20, 22, 26/11/2025: Copernicus EMS, kích hoạt EMSR848, vùng AOI17 | Điều khoản Copernicus EMS bản sửa 07/06/2023, đọc 31/12/2026 (Claude đọc, Minh chưa rà): được sao chép, phân phối, sửa đổi; phải nêu nguồn. Ngày 22 và 26/11 lấy từ ảnh thương mại, xem "Việc còn mở" số 1 | "Copernicus EMS" ở ô ghi công; "Độ sâu do mô hình Copernicus EMSR848 tính, không phải đo tại chỗ" ở hộp Nguồn dữ liệu | `web/src/components/province3d/province-3d-view.tsx` | `Copernicus EMS` | đang dùng |
| Ảnh nền 10 m lưu sẵn: Sentinel-2 của Copernicus | Chưa đọc điều khoản. Repo không ghi tệp gốc tải ở đâu | "Sentinel-2" ở ô ghi công | `web/src/components/province3d/province-3d-view.tsx` | `Sentinel-2` | đang dùng |
| Độ cao Copernicus DEM GLO-30 của hai màn 3D | Như dòng GLO-30 ở bảng Bàn trực | "GLO-30" ở ô ghi công màn Đông Hòa; "Độ cao Copernicus 30 m" ở hộp Nguồn dữ liệu màn cả nước | `web/src/components/province3d/province-3d-view.tsx`, `web/src/components/nation3d/nation-view.tsx` | `GLO-30` | đang dùng |
| Nền nhà, đường, sông biển: Overture Maps (chủ đề buildings, transportation, base) và OpenStreetMap | ODbL 1.0 | "© OpenStreetMap, Overture" ở ô ghi công màn Đông Hòa; "theo Overture" ở hộp Nguồn dữ liệu và "© OpenStreetMap" ở ô ghi công màn cả nước | `web/src/components/province3d/province-3d-view.tsx`, `web/src/components/nation3d/nation-view.tsx` | `© OpenStreetMap` | đang dùng |
| Chiều cao tán cây: Meta và WRI | CC BY 4.0 | "Meta, WRI" ở ô ghi công màn Đông Hòa; "chiều cao cây Meta và WRI (ảnh gốc © 2016 Maxar)" ở hộp Nguồn dữ liệu màn cả nước | `web/src/components/province3d/province-3d-view.tsx`, `web/src/components/nation3d/nation-view.tsx` | `WRI` | đang dùng |
| Loại đất trên màn cả nước: ESA WorldCover 2021 | CC BY 4.0 | "Loại đất ESA WorldCover 2021" ở hộp Nguồn dữ liệu | `web/src/components/nation3d/nation-view.tsx` | `ESA WorldCover 2021` | đang dùng |
| Đất trồng trọt trên màn Đông Hòa (`dat-trong.png`): ESA WorldCover 2021 | CC BY 4.0 | "© ESA WorldCover project 2021 / Contains modified Copernicus Sentinel data (2021) processed by ESA WorldCover consortium". Màn này chưa nhắc tới WorldCover | chưa có | | thiếu ghi công; F28 T074 (Vai D) |
| Ảnh vệ tinh nét: Esri World Imagery, tải trực tuyến khi có khóa ArcGIS và có mạng, không lưu lại | Điều khoản của Esri, chưa đọc | "Powered by Esri \| Esri, Vantor, Earthstar Geographics" ở ô ghi công, chỉ hiện khi có lớp ảnh này | `web/src/components/province3d/map-style.ts` | `Powered by Esri` | đang dùng |
| Ngập nhìn từ vệ tinh: Copernicus GFM (lớp thiên tai) | Điều khoản CEMS bản 29/07/2026, tóm tắt ở `data/reference/hazard_snapshot/README.md`: được sao chép, phân phối, sửa đổi; phải ghi nguồn | "Vệ tinh Copernicus, chụp ngày" ở bảng thiên tai | `web/src/components/province3d/hazard-data.ts` | `Vệ tinh Copernicus` | đang dùng |
| Mưa và lưu lượng sông của lớp thiên tai: Open-Meteo | CC BY 4.0; API miễn phí chỉ cho dùng phi thương mại (đọc 23/12/2026) | Bảng thiên tai ghi "Open-Meteo dự báo" nhưng không có liên kết mà điều khoản yêu cầu | chưa có | | thiếu ghi công; F28 T074 (Vai D) thêm liên kết "Weather data by Open-Meteo.com" |
| Bão của lớp thiên tai: GDACS | Điều khoản 3/2025 không nêu giấy phép dùng lại: chưa xác nhận | "GDACS, lấy giờ, ngày" ở bảng thiên tai | `web/src/components/province3d/hazard-data.ts` | `GDACS, lấy` | đang dùng |
| Ranh 34 tỉnh và 3.321 xã của màn cả nước: kho `thanglequoc/vietnamese-provinces-database`, hình gốc từ sapnhap.bando.com.vn. Đã bỏ hai hình đảo Poulo Wai khỏi tỉnh An Giang ngày 26/12/2026 theo quyết định của trưởng nhóm ở #40; Hoàng Sa, Trường Sa giữ nguyên | Kho mã ghi MIT. Điều khoản của trang gốc: chưa đọc điều khoản | Hộp Nguồn dữ liệu chỉ ghi "Đang chờ duyệt, chưa phải bản đồ chính thức", không nêu nguồn | chưa có | | thiếu ghi công; F28 T074 (Vai D) |
| Điểm cứu hộ (y tế, cứu hỏa, bến thuyền, trường, chợ): OpenStreetMap và Overture Places | OpenStreetMap: ODbL 1.0. Overture Places: repo chưa ghi giấy phép, chưa đọc điều khoản | "OpenStreetMap và Overture, chưa kiểm tại chỗ" ở hộp Nguồn dữ liệu; nguồn của từng điểm ở thẻ điểm | `web/src/components/nation3d/nation-view.tsx`, `web/src/components/nation3d/points.ts` | `OpenStreetMap và Overture` | đang dùng |
| Ảnh 20 danh thắng, từ Wikimedia Commons (`web/public/geo3d/danh-thang/anh.json`) | Theo từng ảnh: CC0, phạm vi công cộng, CC BY 2.0 và 3.0, CC BY-SA 2.0 tới 4.0 | "Ảnh năm, tác giả, giấy phép", là liên kết tới trang ảnh gốc | `web/src/components/nation3d/sight-card.tsx` | `photo.giay_phep` | đang dùng |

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
  - Trang Toàn quốc vẽ hai quần đảo cùng tên và đơn vị quản lý từ dữ liệu riêng
    (`web/src/components/vnmap/vietnam-map.tsx`). Màn 3D cả nước mở ở khung thấy trọn hai quần đảo
    (`web/src/components/nation3d/nation-view.tsx`).
- **Nhãn tiếng Việt.** Nhãn địa danh của nền chọn tên tiếng Việt (`name:vi`) trước tên gốc
  (`web/src/components/map/basemap.ts`).

**Còn hở** (F12 T032, Vai D): `web/e2e/offline-map.spec.ts` còn hai ca được đánh dấu là chưa đạt.

- Khi phóng tới mức 9 ở Hoàng Sa hoặc Trường Sa, nhãn tiếng Việt vẫn hiện nhưng hình đảo đã mờ hết.
- Nền chi tiết trong khung Đắk Lắk vẫn còn lớp ranh giới, tên biển và tên đảo của nguồn. Khung này không chạm hai quần đảo.

Bản nháp spec ghi biện pháp là "khóa khung nhìn trong Đắk Lắk". Mã hiện tại cho lùi ra cả nước, nhưng ngoài Đắk Lắk
chỉ dùng ranh giới vẽ từ dữ liệu COD-AB như trên.

## Nguồn không cần câu ghi công trên giao diện

Phông chữ và sprite đã có dòng ở `docs/KHAI-BAO-SU-DUNG-AI.md` mục 4. Tài nguyên 3D có dòng ở `web/public/geo3d/NOTICE.md`.

- **Phông chữ:** Be Vietnam Pro (`@fontsource/be-vietnam-pro`) và Noto Sans của bộ glyph nền, cùng giấy phép OFL-1.1.
  OFL-1.1 yêu cầu giữ văn bản giấy phép kèm tệp phông, không yêu cầu câu ghi công trên màn hình.
- **Sprite của nền bản đồ:** giấy phép MIT.
- **Ảnh chất liệu và mô hình cây của Poly Haven:** CC0, không đòi ghi công.
- **Mẫu nhà, xe, xuồng, cầu, đồ vật 3D:** đội tự dựng bằng mã trong Blender.

## Việc còn mở

1. **Hai ngày ngập của EMSR848 lấy từ ảnh thương mại** (Vai A, F10 T029): `specs/010-evidence-credibility/research.md` mục
   R-05 ghi sản phẩm ngày 20/11 lấy từ ảnh mở Sentinel-1, còn ngày 22 và 26/11 lấy từ ảnh ICEYE và TerraSAR-X. Mặc định ở đó
   là chỉ dùng sản phẩm từ ảnh mở cho tới khi kiểm xong giấy phép. Màn Toàn cảnh 3D đang hiện cả ba ngày. Người quyết chọn
   một trong hai: đọc điều khoản và giữ, hoặc chỉ hiện ngày 20/11.
2. **Điều khoản chưa ai đọc** (Vai A). Người rà mở văn bản gốc, ghi ngày đọc và câu ghi công bắt buộc vào trang này:

   | Nguồn | Cần kiểm gì |
   |---|---|
   | Copernicus EMS EMSR848 | Đã đọc điều khoản chung 31/12/2026 (Claude). Còn phải kiểm: điều kiện riêng của hai sản phẩm từ ảnh thương mại (ngày 22 và 26/11); câu ghi công mẫu, vì trang của nơi cấp trả lỗi 404 |
   | Sentinel-2 (`base.webp`) | Tệp gốc tải ở đâu, chụp ngày nào; bản ghép đó có cấm thương mại không; câu ghi công có cần năm chụp không |
   | Esri World Imagery | Khóa đang dùng có được dùng cho cuộc thi và thí điểm không; câu ghi công |
   | NASA GIBS, ASTER GDEM | Câu ghi công và điều kiện dùng lại |
   | Dữ liệu ERA5 của Copernicus C3S (qua Open-Meteo) | Câu ghi công |
   | sapnhap.bando.com.vn | Có cho dùng lại hình ranh giới không |
   | Overture Places | Giấy phép của chủ đề này |
   | GDACS | Điều khoản không nêu giấy phép dùng lại: hỏi nguồn hoặc bỏ lớp bão |
3. **Trang Toàn quốc** (F28 T055): câu và liên kết của Open-Meteo, câu "đã cắt, thu nhỏ" của ảnh tỉnh và nguồn hình tỉnh đã lên giao diện
   ngày 31/12/2026. Còn một việc: người làm `web/src/components/vnmap/vn-map-data.json` (Vai D) xác nhận tệp lấy từ COD-AB của OCHA.
4. **Hai màn 3D** (F28 T074, Vai D). Bản sửa đã viết ở PR #299, nhắm vào nhánh 3D của Tiến, chờ Tiến duyệt:
   - Màn Đông Hòa: thêm câu của ESA WorldCover.
   - Bảng thiên tai của cả hai màn: thêm liên kết Open-Meteo và câu "Contains modified Copernicus Emergency Management Service
     information 2026".
   - Màn cả nước: nêu nguồn ranh giới tỉnh, xã.
   - Thẻ danh thắng: nói ảnh đã thu nhỏ và cắt.
   - Hai câu bắt buộc của GLO-30 mới có ở hai tệp NOTICE. Người rà đọc Điều 6 của giấy phép xem có phải hiện trên màn không.
5. **Tên cơ quan gốc của COD-AB** (Vai D): giao diện đang ghi "Cục Thống kê" theo bản tải trước. Trang của bộ dữ liệu ở bản
   ngày 18/02/2026 ghi nguồn là Cục Đo đạc, Bản đồ và Thông tin địa lý Việt Nam. Đổi câu khi thay bản ranh tỉnh.
