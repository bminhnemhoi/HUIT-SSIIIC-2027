# Nguồn, giấy phép và giới hạn của dữ liệu hai màn 3D

Trang này đi kèm mọi tệp trong `web/public/geo3d/`: màn Toàn cảnh 3D Đông Hòa (`/toan-canh`) và phần danh thắng của màn
3D cả nước (`/toan-canh/ca-nuoc`). Soạn ngày 24/12/2026 từ mã dựng trong `data/tools/`; chưa người nào trong đội rà.

"Chưa đọc điều khoản" nghĩa là không tài liệu nào trong repo ghi rằng có người đã đọc văn bản gốc của nguồn. Người rà
phải mở văn bản gốc trước khi công bố hay thương mại hóa. Bảng ghi công chung của cả giao diện:
`docs/minh-bach/ghi-cong.md`.

## `dong-hoa/`

Dựng bằng `data/tools/build_toan_canh_3d.py`, `build_chi_tiet_3d.py`, `build_dat_trong_3d.py`, `build_bien_song_3d.py`,
`patch_dem_ria_3d.py`, `build_va_may_3d.py`.

| Tệp | Nguồn | Giấy phép và điều khoản | Đã sửa gì |
|---|---|---|---|
| `water.png` | Copernicus Emergency Management Service, kích hoạt EMSR848, vùng AOI17: độ sâu ngập ngày 20, 22 và 26/11/2025 | **Chưa đọc điều khoản.** Trang của kích hoạt không ghi giấy phép. Hai ngày 22 và 26/11 dựa trên ảnh thương mại (ICEYE, TerraSAR-X), xem dưới bảng | Mỗi lớp độ sâu đổi thành một số đại diện, làm mềm bậc thang, đưa về lưới khoảng 8 m |
| `ground.png`, `dem/` | Copernicus DEM GLO-30 | Theo `web/public/dem/NOTICE.md`: được sao chép, phân phối, chỉnh sửa; phải giữ hai câu tiếng Anh ở cuối mục này | Làm mềm, hạ nền dưới vùng ngập ngày 20/11 để mặt nước phẳng, cắt thành ô |
| `base.webp` | Ảnh vệ tinh Sentinel-2 của chương trình Copernicus | **Chưa đọc điều khoản.** Repo không ghi tệp gốc `s2.jpg` tải ở đâu, chụp ngày nào. Một số bản ghép Sentinel-2 của bên thứ ba cấm dùng thương mại, nên người dựng phải ghi rõ nơi tải | Làm mờ mép, nén WebP |
| `houses.bin` | Nền nhà: Overture Maps, chủ đề buildings. Mức ngập từng nhà: EMSR848 như `water.png`. Cao độ nền: GLO-30 | Overture: ODbL 1.0 | Thay mỗi nền nhà bằng hình chữ nhật nhỏ nhất. Chiều cao nhà là ước tính, không có số đo |
| `roads.geojson`, `net.json` | Đường: Overture Maps, chủ đề transportation. Độ sâu ngập trên đường: EMSR848 | Overture: ODbL 1.0 | Giữ một số cấp đường, giản lược, chia nút và đoạn |
| `bien-song.png` | Overture Maps, chủ đề base | ODbL 1.0 | Vẽ thành ảnh mặt nạ biển, sông, hồ |
| `bien-xa.png` | Như `bien-song.png` | ODbL 1.0 | Chỉ có biển, thô hơn, rộng khoảng 140 km để nhìn xa thấy đúng đường bờ |
| `va-may.webp` | Copernicus Sentinel-2 L2A, ảnh năm 2023 đến 2026. Câu ghi công: "Contains modified Copernicus Sentinel data 2023-2026" | **Chưa đọc điều khoản** | Ghép nhiều ngày để bỏ mây, chỉnh màu theo ảnh nền, chỉ giữ mảng rừng, nén WebP (`build_va_may_3d.py`) |
| `ward.geojson` | Ranh phường Đông Hòa, rút từ `web/public/geo/dak-lak-communes.geojson` (OpenStreetMap) | ODbL 1.0, © OpenStreetMap contributors | Giản lược |
| `trees.bin` | Bản đồ chiều cao tán cây của Meta và WRI | CC BY 4.0. Màn cả nước ghi thêm "ảnh gốc © 2016 Maxar" | Tìm đỉnh tán trên lưới khoảng 1 m. Dáng cây là minh họa |
| `dat-trong.png` | ESA WorldCover 10 m 2021 v200, lớp đất trồng trọt | CC BY 4.0. Câu ghi công: "© ESA WorldCover project 2021 / Contains modified Copernicus Sentinel data (2021) processed by ESA WorldCover consortium" | Cắt theo khung, đưa về mặt nạ đen trắng |
| `meta.json` | Số tính ra từ các tệp trên: khung, số nhà, hai tuyến đường mẫu | Theo các nguồn trên | |

**Hai ngày ngập lấy từ ảnh thương mại.** Theo `specs/010-evidence-credibility/research.md` mục R-05, sản phẩm ngày
20/11/2025 của EMSR848 lấy từ ảnh mở Sentinel-1. Hai sản phẩm theo dõi ngày 22/11 và 26/11 lấy từ ảnh thương mại. Mục đó
chọn mặc định chỉ dùng sản phẩm từ ảnh mở cho tới khi Vai A kiểm giấy phép (F10 T029). Màn 3D đang hiện cả ba ngày, nên
việc này phải có người quyết.

Hai câu bắt buộc của Copernicus DEM GLO-30, chép từ `web/public/dem/NOTICE.md`:

> produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA; all rights reserved

> The organisations in charge of the Copernicus programme by law or by delegation do not incur any liability for any use of the Copernicus WorldDEM-30.

**Giới hạn.** Độ sâu ngập là kết quả mô hình của EMSR848, không phải số đo tại chỗ. GLO-30 là mô hình bề mặt 30 m, gồm cả
tán cây và mái nhà. Nước lên thêm là phép giả định trên nền đó, không phải dự báo. Nhà của Overture gồm cả kho và chuồng,
không phải số hộ. WorldCover chỉ biết đất trồng trọt, không biết trồng cây gì.

## `danh-thang/`

Dựng bằng `data/tools/blender_danh_thang/`, `data/tools/vn3d/danh_thang_web.py`, `data/tools/anh_danh_thang.py`.

| Tệp | Nguồn | Giấy phép và điều khoản | Đã sửa gì |
|---|---|---|---|
| `*.bin` | Mẫu 3D tự dựng bằng mã trong Blender. Vị trí và nền công trình: OpenStreetMap, Overture Maps. Số đo chiều cao: Wikipedia tiếng Việt, xem ngày 23/12/2026. Nguồn từng nơi: `data/reference/danh-thang.json` | OpenStreetMap và Overture: ODbL 1.0. Wikipedia: CC BY-SA 4.0, chỉ lấy số đo | Chi tiết mặt đứng là minh họa theo ảnh, không phải bản đo đạc |
| `bang.json` | Rút từ `data/reference/danh-thang.json` | Như trên | |
| `anh/`, `anh.json` | 20 ảnh chụp từ Wikimedia Commons | Theo từng ảnh, ghi trong `anh.json`: CC0 (3), phạm vi công cộng (1), CC BY 2.0 (3), CC BY 3.0 (3), CC BY-SA 2.0 (2), CC BY-SA 3.0 (4), CC BY-SA 4.0 (4) | Thu nhỏ còn tối đa 500 px, nén WebP. Thẻ ảnh trên màn hình cắt theo khung 3:2 |

## `vat-lieu/`

| Tệp | Nguồn | Giấy phép | Đã sửa gì |
|---|---|---|---|
| `be-mat.webp`, `be-mat-n.webp` | Ảnh chất liệu của Poly Haven: `clay_roof_tiles_02`, `corrugated_iron_02`, `painted_plaster_wall`, `leafy_grass`, `brown_mud_dry`, `asphalt_02`, `concrete_floor_worn_001`, `brown_mud_leaves_01` | CC0 | Thu về 512 px, chia cho màu trung bình (`data/tools/build_vat_lieu_3d.py`) |
| `cay.webp`, `cay-n.webp` | Ba mô hình cây của Poly Haven, chụp từ 64 hướng. Cây dừa tự dựng bằng mã | CC0 | `data/tools/blender_cay_3d.py`, `build_vat_lieu_3d.py`. Repo không ghi tên ba mô hình cây trên Poly Haven |
| `mat-dat.webp` | Ảnh chất liệu Poly Haven của Rob Tuytel: `aerial_grass_rock`, `coast_sand_01`, `dirt_aerial_02`, `aerial_beach_02`. Tán lúa tự dựng bằng mã | CC0 | `data/tools/build_mat_dat_3d.py` |
| `nha.bin`, `nha-xa.bin`, `nha-vung.bin` | Mẫu nhà tự dựng bằng mã trong Blender, không lấy mô hình ngoài | Của đội | Kiểu nhà là minh họa |
| `cuu-ho.bin`, `cau.bin` | Xuồng, xe, cầu, cột điện tự dựng bằng mã trong Blender | Của đội | Không theo kiểu xe hay hãng nào |
| `do-vat.bin` | Đồ vật nhỏ trên mặt đất tự dựng bằng mã trong Blender | Của đội | |
| `nha-cao.bin` | Mặt tiền và mái nhà cao tầng tự dựng bằng mã trong Blender | Của đội | Kiểu nhà là minh họa (`blender_nha_cao_3d.py`) |
| `tang-da.bin` | Ba mẫu tảng đá tự dựng bằng mã trong Blender | Của đội | Đá là minh họa (`blender_da_3d.py`) |
| `da.webp`, `da-n.webp` | Ảnh chất liệu của Poly Haven: `rock_face_03`, `rock_boulder_dry`, `aerial_rocks_02`, `aerial_grass_rock` | CC0 | Thu về 512 px, chia cho màu trung bình (`build_da_3d.py`) |
| `mau-nuoc.webp` | ESA WorldCover 2021 v200, bản ghép Sentinel-2 RGBNIR cả năm. Điểm nước lấy theo hình sông hồ của Overture Maps | CC BY 4.0, chứa dữ liệu Copernicus Sentinel 2021 đã chỉnh sửa. Overture: ODbL 1.0 | Lấy màu trung bình theo vùng, mỗi điểm khoảng 1,8 km (`data/tools/vn3d/mau_nuoc.py`) |

## Nguồn hai màn 3D dùng nhưng không nằm trong thư mục này

- **Ảnh vệ tinh Esri World Imagery**: tải trực tuyến khi máy có khóa ArcGIS và có mạng, không lưu lại. Chưa đọc điều khoản.
- **Bộ ô 3D cả nước** (nhà, đường, nước, địa hình, ranh giới xã, loại đất, điểm cứu hộ): nằm ngoài repo, dựng bằng
  `data/tools/vn3d/`. Nguồn: Overture Maps, OpenStreetMap, Copernicus DEM GLO-30, ESA WorldCover, Meta và WRI, và kho
  `thanglequoc/vietnamese-provinces-database` (đã bỏ hai hình đảo Poulo Wai khỏi tỉnh An Giang, theo #40). Mặt biển: ETOPO 2022 và
  độ đục Kd490 của NOAA. Vá mây: Copernicus Sentinel-2 2023-2026. Từng nguồn có dòng ở `docs/minh-bach/ghi-cong.md`.
- **Lớp thiên tai** (ngập GFM, mưa, sông, bão): `data/reference/hazard_snapshot/README.md`.
