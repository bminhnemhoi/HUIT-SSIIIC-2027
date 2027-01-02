# Datasheet: Dữ liệu tham chiếu (`data/reference/`) — [Tên dự án]

Tài liệu mô tả đầy đủ các tệp tham chiếu tĩnh trong `data/reference/` theo yêu cầu gói minh bạch F28 (`T051`, `AC-F28-17`). Mọi dữ liệu người/đội/địa chỉ ở đây đều là **dữ liệu tổng hợp** phục vụ phát triển và demo OFFLINE. Hai tệp ranh giới xã (`communes*.geojson`) là dữ liệu địa lý công khai có thật.

---

## `admin_aliases.csv`

- **Mục đích**: Bảng bí danh địa danh giúp bước định vị (F08) ánh xạ nhanh tên đơn vị hành chính cũ (trước sáp nhập 01/07/2025), tên viết tắt và biến thể không dấu sang mã xã mới và tọa độ tâm xã.
- **Nguồn và mẫu hình**: Tham chiếu danh mục đơn vị hành chính từ gói `vietnamadminunits` (MIT) và `thanglequoc/vietnamese-provinces-database` (MIT); các biến thể gõ thực địa do đội biên soạn (ví dụ biến thể không dấu và tên cũ: `"xa Hoa Thinh huyen Tay Hoa tinh Phu Yen"`, `"Hoa Thinh, Tay Hoa, PY"` → `Xã Hòa Thịnh, Tỉnh Đắk Lắk`, `ward_code = 22276`).
- **Cách sinh**: Sinh và đối chiếu tự động qua công cụ chuẩn bị dữ liệu trong `data/tools/build_s1.py` (kiểm cột `pkg_parse_ok`).
- **Tổng hợp hay thật**: Bảng bí danh tổng hợp trên danh mục đơn vị hành chính công khai; không chứa địa chỉ nhà riêng hay tọa độ cá nhân.
- **Quy ước dữ liệu cá nhân**: Không chứa dữ liệu cá nhân (không số điện thoại, không họ tên).
- **Trạng thái rà nhãn**: Đã rà tự động khớp `vietnamadminunits`; rà thủ công theo phạm vi tỉnh demo Đắk Lắk.
- **Vai trò trong đánh giá**: `phat-trien` — dữ liệu tham chiếu cố định cho bước vị trí F08 và các kịch bản phát triển.
- **Giấy phép**: CC BY 4.0 (biên soạn của đội), kế thừa dữ liệu hành chính MIT từ `vietnamadminunits`.
- **Giới hạn**: Tọa độ chỉ là tâm xã (không phải cấp thôn/số nhà); chủ yếu bao phủ các xã trọng điểm của kịch bản demo và có thể đổi nếu nâng cấp phiên bản `vietnamadminunits`.

---

## `channel_sim.json`

- **Mục đích**: Kịch bản SMS hai chiều cho lệnh `python -m cuunan.intake.channels.sms_sim --demo` (F30 `T050`): một tin nhà mạng giao lại ba lần, một tin dài bị cắt ba phần, một câu trả lời "AN TOAN" bảy giờ sau.
- **Nguồn và mẫu hình**: Do đội viết theo cách nhắn không dấu thường gặp; không lấy từ tin thật.
- **Cách sinh**: Viết tay trong kho mã nguồn (Claude soạn ngày 24/12/2026, chờ đội rà).
- **Tổng hợp hay thật**: Dữ liệu tổng hợp (`synthetic: true`); lệnh từ chối tệp không có cờ này.
- **Quy ước dữ liệu cá nhân**: Không tên người; số điện thoại chỉ dạng `0900000xxx`, cổng giả lập từ chối số khác.
- **Trạng thái rà nhãn**: Không có nhãn phân loại.
- **Vai trò trong đánh giá**: `phat-trien`: chỉ để demo và kiểm thử, không dùng làm số đo đánh giá.
- **Giấy phép**: CC BY 4.0 (dữ liệu tổng hợp của đội).
- **Giới hạn**: Ba tin, một xã; độ trễ 5 giây mỗi chiều là giả định, không phải số đo của nhà mạng.

---

## `checkin_sim_replies.json`

- **Mục đích**: Cung cấp tập câu trả lời tự do tổng hợp cho bộ giả lập đợt điểm danh an toàn (F32 `T002`) khi chạy demo ngoại tuyến.
- **Nguồn và mẫu hình**: Do đội biên soạn mô phỏng lời nhắn tự do không khớp phím chọn `1`, `2`, `3` để kiểm đường chuyển tiếp vào cổng tiếp nhận như tin mới.
- **Cách sinh**: Viết tay trong kho mã nguồn, không rút từ người dùng thật.
- **Tổng hợp hay thật**: Dữ liệu tổng hợp (`synthetic: true`).
- **Quy ước dữ liệu cá nhân**: Không chứa số điện thoại, không tên người, không địa chỉ thật.
- **Trạng thái rà nhãn**: Đã rà thủ công khi gộp F32 (không phải tập có nhãn phân loại).
- **Vai trò trong đánh giá**: `phat-trien` — chỉ dùng cho giả lập kiểm thử và demo F32, không dùng làm số đo đánh giá.
- **Giấy phép**: CC BY 4.0 (dữ liệu tổng hợp của đội).
- **Giới hạn**: Số lượng mẫu ít, chỉ đại diện một số câu trả lời tự do cơ bản.

---

## `commune_exposure_s1.csv`

- **Mục đích**: Mức phơi nhiễm `e` của 11 xã S1, đầu vào của công cụ tính sẵn lớp nguy cơ theo xã (F22 `T012`, `T013`).
- **Nguồn và mẫu hình**: Do AI đặt theo vị trí của xã so với sông Đà Rằng và vùng trũng ven biển (F22 research R-05). Không dùng `flood_zones.geojson` và không dùng số tin của S1, để lớp nguy cơ không tự xác nhận dữ liệu đã dựng.
- **Cách sinh**: Viết tay; cột `basis` ghi lý do của từng mức.
- **Tổng hợp hay thật**: Tổng hợp (`synthetic = 1` ở mọi dòng). Là giả định, không phải số đo.
- **Quy ước dữ liệu cá nhân**: Không chứa dữ liệu cá nhân.
- **Trạng thái rà nhãn**: Chưa có người rà mức. `backend/tests/test_commune_risk.py` kiểm đủ 11 xã, mã xã thuộc tỉnh, `e` trong [0, 1].
- **Vai trò trong đánh giá**: `phat-trien` — chỉ dùng để dựng lớp nguy cơ thử, không dùng làm kết quả.
- **Giấy phép**: CC BY 4.0 (dữ liệu tổng hợp của đội).
- **Giới hạn**: Một mức cho cả xã, không phân biệt thôn cao hay thấp. Thay bằng tỷ lệ diện tích xã trong vùng ngập lịch sử khi có dữ liệu ngập thật.

---

## `commune_risk_s1_tong_hop.json`

- **Mục đích**: Lớp nguy cơ đã tính (`kind = da_tinh`) để thử công thức, bước xếp mức và bản đồ trong lúc chờ nguồn mưa thật được duyệt (F22 `T013`, `T020`).
- **Nguồn và mẫu hình**: Tính từ `rainfall_s1_tong_hop.json` và `commune_exposure_s1.csv`; tâm xã từ `communes.geojson` và `admin_aliases.csv`.
- **Cách sinh**: `python data/tools/build_commune_risk.py --rain data/reference/rainfall_s1_tong_hop.json`. Chạy lại thì ra đúng tệp đó.
- **Tổng hợp hay thật**: Dữ liệu tổng hợp. Phiên bản bắt đầu bằng `tong-hop-`, câu ghi công nói rõ không phải số đo hay dự báo.
- **Quy ước dữ liệu cá nhân**: Không chứa dữ liệu cá nhân.
- **Trạng thái rà nhãn**: Không có nhãn. `backend/tests/test_commune_risk.py` kiểm tệp khớp công cụ và qua hợp đồng của bộ nạp.
- **Vai trò trong đánh giá**: `phat-trien` — số đo với lớp này chỉ cho thấy cách công thức chạy, không nói gì về dự báo.
- **Giấy phép**: CC BY 4.0 cho số của đội; tâm xã theo COD-AB, CC BY 3.0 IGO.
- **Giới hạn**: Chỉ 11 xã của S1 có số, 91 xã còn lại ghi "chưa có dữ liệu". Hệ thống không tự nạp tệp này: phải đặt `CUUNAN_COMMUNE_RISK_FILE`.

---

## `commune_risk_static.json`

- **Mục đích**: Lớp nguy cơ cấp xã minh họa tĩnh (`kind = minh_hoa`) hiển thị trên bàn trực ở GĐ0/GĐ1 trước khi có dữ liệu quan trắc mưa/ngập thời gian thực (F22).
- **Nguồn và mẫu hình**: Dựng quanh tâm các xã trong kịch bản S1 dựa trên mã xã của `vietnamadminunits`.
- **Cách sinh**: Tạo tĩnh bởi đội từ danh sách xã của S1, ghi rõ phiên bản, hạn hiệu lực và nhãn `"Dữ liệu tổng hợp cho demo, không phải dự báo"`.
- **Tổng hợp hay thật**: Dữ liệu tổng hợp (`source = tổng hợp của đội`), không phải dự báo khí tượng thủy văn thật.
- **Quy ước dữ liệu cá nhân**: Không chứa dữ liệu cá nhân.
- **Trạng thái rà nhãn**: Đã rà cấu trúc qua kiểm thử F22; không phải nhãn sự vụ thật.
- **Vai trò trong đánh giá**: `phat-trien` — lớp minh họa cho demo OFFLINE và kiểm thử tích hợp F22.
- **Giấy phép**: CC BY 4.0.
- **Giới hạn**: Chỉ mang tính minh họa cho 11 xã S1, không dùng cho quyết định ứng phó thiên tai thật.

---

## `closures/vung-chan-tong-hop.geojson`

- **Mục đích**: Vùng ngập và đoạn đường đứt riêng cho phép so sánh định tuyến (F23 T036). Tách khỏi `flood_zones.geojson` của S1 để bằng chứng không tự xác nhận chính nó (issue #13 mục 6.3).
- **Nguồn và mẫu hình**: Do đội thiết kế trên một mạng đường giả: ba khúc sông tràn bờ, mỗi khúc phủ một cầu; năm cánh đồng ngập; sáu đoạn đường đứt; bốn vùng dựng riêng cho kịch bản dựng tay.
- **Cách sinh**: `data/tools/build_routing_scenarios.py` (tất định, hạt giống 20261224), cùng lúc với mạng đường và kịch bản ở `eval/routing/`.
- **Tổng hợp hay thật**: Dữ liệu tổng hợp (`synthetic: true`), không phải vùng ngập thật dù tọa độ nằm trong tỉnh.
- **Quy ước dữ liệu cá nhân**: Không chứa dữ liệu cá nhân.
- **Trạng thái rà nhãn**: Không có nhãn. `backend/tests/test_routing_report.py` kiểm tệp sinh lại đúng từng byte và mọi vùng ghi nguồn `synthetic`.
- **Vai trò trong đánh giá**: `phat-trien` — chỉ dùng cho `cuunan-routing-compare`; sản phẩm không đọc tệp này.
- **Giấy phép**: CC BY 4.0 (dữ liệu tổng hợp của đội).
- **Giới hạn**: Hình dạng đơn giản, không có độ sâu, không đổi theo giờ. Không dùng để nói về vùng ngập thật.

---

## `communes-giap-ranh.geojson`

- **Mục đích**: Ranh giới 47 xã của tỉnh khác nằm quanh địa bàn, để biết một tọa độ thuộc tỉnh bên hay ở ngoài biển (F08 FR-016): 3.299 km² đất tỉnh bên nằm lọt trong khung bao cũ của địa bàn.
- **Nguồn và mẫu hình**: Cùng nguồn, cùng ngày với `communes.geojson`: Gia Lai 20 xã, Lâm Đồng 14, Khánh Hòa 13.
- **Cách sinh**: `data/tools/build_communes.py`, đơn giản hóa 200 m; chỉ lấy xã đất liền chạm khung bao của địa bàn. Bộ gốc xếp hai quần đảo Hoàng Sa, Trường Sa ngoài các tỉnh của Việt Nam, nên công cụ không chép phần đó.
- **Tổng hợp hay thật**: Dữ liệu địa lý công khai có thật, đã đơn giản hóa.
- **Quy ước dữ liệu cá nhân**: Không chứa dữ liệu cá nhân.
- **Trạng thái rà nhãn**: Không có nhãn; `backend/tests/test_geo_boundaries.py` kiểm nguồn ghi ở đầu tệp và 13 xã từng bị nhận nhầm.
- **Vai trò trong đánh giá**: `phat-trien` — dữ liệu tham chiếu cố định của bước định vị.
- **Giấy phép**: CC BY-IGO 3.0 (`CC-BY-3.0-IGO`), ghi công OCHA và Cục Đo đạc, Bản đồ và Thông tin địa lý Việt Nam.
- **Giới hạn**: Dung sai 200 m, chỉ để phân biệt trong và ngoài địa bàn; không dùng làm ranh giới pháp lý hay để vẽ bản đồ.

---

## `communes.geojson`

- **Mục đích**: Ranh giới 102 xã, phường của Đắk Lắk sau sắp xếp: gán xã cho tọa độ, xét địa bàn, tính cỡ xã (F08 T026–T028); đa giác của lớp nguy cơ theo xã (F22).
- **Nguồn và mẫu hình**: Bộ `cod-ab-vnm` của OCHA trên Humanitarian Data Exchange, gốc của Cục Đo đạc, Bản đồ và Thông tin địa lý Việt Nam (Bộ Nông nghiệp và Môi trường), bản ngày 18/02/2026, tải ngày 23/12/2026; mã băm tệp gốc ghi ở đầu tệp.
- **Cách sinh**: `data/tools/build_communes.py` (tất định): khớp từng xã với danh bạ `vietnamadminunits`, đơn giản hóa 60 m sao cho hai xã cạnh nhau vẫn chung một đường ranh, dừng nếu thiếu, thừa hay lệch mã.
- **Tổng hợp hay thật**: Dữ liệu địa lý công khai có thật, đã đơn giản hóa: 0,13% trong 1.081.648 công trình của tỉnh đổi xã so với bản gốc.
- **Quy ước dữ liệu cá nhân**: Không chứa dữ liệu cá nhân.
- **Trạng thái rà nhãn**: Không có nhãn; `backend/tests/test_geo_boundaries.py` kiểm 102 mã trùng danh bạ và tâm xã nằm trong đa giác cùng mã.
- **Vai trò trong đánh giá**: `phat-trien` — dữ liệu tham chiếu cố định của bước định vị.
- **Giấy phép**: CC BY-IGO 3.0 (`CC-BY-3.0-IGO`), ghi công OCHA và Cục Đo đạc, Bản đồ và Thông tin địa lý Việt Nam.
- **Giới hạn**: Sát ranh dưới 60 m có thể sai xã; không dùng làm ranh giới pháp lý. Xã đổi ranh sau 18/02/2026 thì phải dựng lại.

---

## `danh-thang.json`

- **Mục đích**: Vị trí, hướng, kích thước và nguồn của 39 danh thắng, công trình có mẫu 3D trên màn bản đồ 3D cả nước.
- **Nguồn và mẫu hình**: Vị trí và nền công trình từ OpenStreetMap; chiều cao theo nguồn ghi trong trường `nguon` của từng nơi.
- **Cách sinh**: Tổng hợp bằng `data/tools/blender_danh_thang/vi_tri.py`, kiểm bằng `data/tools/check_mau_3d.py`.
- **Tổng hợp hay thật**: Vị trí thật. Chi tiết mặt đứng của mẫu 3D là minh họa dựng theo ảnh; nơi nào có số ước tính thì ghi ở `uoc_tinh`, `muc_uoc_tinh`.
- **Quy ước dữ liệu cá nhân**: Không chứa dữ liệu cá nhân.
- **Trạng thái rà nhãn**: Đã kiểm nền mẫu 3D so với nền công trình trên bản đồ; chưa có người thứ hai rà.
- **Vai trò trong đánh giá**: Không dùng trong đánh giá, chỉ để hiển thị.
- **Giấy phép**: ODbL 1.0 (© OpenStreetMap contributors) cho phần lấy từ OpenStreetMap.
- **Giới hạn**: Chiều cao Tòa Thánh Tây Ninh, tháp Bái Đính và cột cờ Cà Mau còn khác nhau giữa các nguồn, chờ người chốt.

---

## `dispatch_skills.json`

- **Mục đích**: Bảng ánh xạ loại hiểm họa / nhóm dễ tổn thương sang kỹ năng đội cứu hộ yêu cầu của bước điều phối (F14 `T025`).
- **Nguồn và mẫu hình**: Biên soạn theo tên kỹ năng trong `data/reference/teams.json` và yêu cầu nghiệp vụ phòng thủ dân sự cấp xã.
- **Cách sinh**: Tạo và duyệt thủ công (`approved_by: vai_a`, ngày `2026-12-19`).
- **Tổng hợp hay thật**: Bảng quy tắc cấu hình tổng hợp của đội, gắn với tập đội cứu hộ tổng hợp.
- **Quy ước dữ liệu cá nhân**: Không chứa dữ liệu cá nhân.
- **Trạng thái rà nhãn**: Đã rà và được Vai A duyệt ngày 19/12/2026.
- **Vai trò trong đánh giá**: `phat-trien` — cấu hình nghiệp vụ cố định cho bộ giải điều động F14.
- **Giấy phép**: CC BY 4.0.
- **Giới hạn**: Tập kỹ năng tối giản cho demo; triển khai thực tế cần đối chiếu lại với phương tiện thực địa của địa phương.

---

## `flood_zones.geojson`

- **Mục đích**: Cung cấp các đa giác vùng ngập minh họa hiển thị trên bản đồ bàn trực và kiểm luồng bằng chứng vùng ngập (F10, F12).
- **Nguồn và mẫu hình**: Đa giác tổng hợp đặt quanh chính các tâm xã trong kịch bản S1 (`source = minh_hoa_tong_hop`), **tự sinh bằng chứng vùng ngập cho 44/59 sự vụ của S1**. Từ 31/12/2026, phát lại S1 dùng ảnh vệ tinh thật `flood_zones_emsr848.geojson`; tệp này còn dùng cho S5, cho kiểm thử và khi không khai lớp nào.
- **Cách sinh**: Sinh bởi `data/tools/build_s1.py` với hạt giống cố định.
- **Tổng hợp hay thật**: Dữ liệu tổng hợp minh họa, không phải quan trắc thủy văn hay ảnh vệ tinh thật.
- **Quy ước dữ liệu cá nhân**: Không chứa dữ liệu cá nhân (chỉ gồm đa giác vùng cấp xã).
- **Trạng thái rà nhãn**: Không áp dụng nhãn sự vụ; đã gắn nhãn `minh_hoa_tong_hop` để hệ thống không cộng điểm tin cậy từ lớp tổng hợp này.
- **Vai trò trong đánh giá**: `phat-trien` — chỉ dùng minh họa demo và kiểm thử F10/F23; không dùng để chứng minh năng lực kiểm chứng bằng chứng thật.
- **Giấy phép**: CC BY 4.0 (đa giác tổng hợp của đội).
- **Giới hạn**: Vì đặt quanh chính tâm xã nơi các sự vụ S1 bám vào nên sẽ tự sinh bằng chứng cho phần lớn sự vụ S1 nếu không lọc theo nguồn; bắt buộc thay bằng lớp quan trắc/vệ tinh thật khi vận hành.

---

## `flood_zones_emsr848.geojson`

Phần chữ do Claude soạn ngày 31/12/2026, Minh chưa rà. Vai A quyết ngày 31/12/2026: dùng lớp này ở Chung kết, được tính làm bằng chứng và dùng để tránh đường ngập.

- **Mục đích**: Vùng nước quan sát được trên ảnh vệ tinh ở đồng bằng Tuy Hòa. Kịch bản S1 dùng làm bằng chứng vùng ngập, làm vùng chặn đường khi tính tuyến và làm lớp ngập trên bản đồ (F10 `T030`, `T035`; F23).
- **Nguồn và mẫu hình**: Copernicus Emergency Management Service, kích hoạt EMSR848, vùng AOI17 Tuy Hòa, lớp `observedEventA` của sản phẩm phân định ngập đầu tiên (https://mapping.emergency.copernicus.eu/activations/EMSR848/). Ảnh radar Sentinel-1 chụp 22:36 ngày 20/11/2025 giờ UTC, tức 05:36 ngày 21/11/2025 giờ Việt Nam. Không dùng hai sản phẩm theo dõi MONIT01 (ICEYE) và MONIT02 (TerraSAR-X) vì là ảnh thương mại, không dùng lớp mô hình `modelledEventA` và `floodDepthA` vì không phải quan sát.
- **Cách sinh**: `cd backend && uv run python ../data/tools/build_flood_layer.py <AOI17_DEL_PRODUCT.zip>`. Cùng gói thì ra cùng tệp từng byte; mã băm của gói nằm ở `source_sha256`. Công cụ cắt theo khung S1 (kinh độ 108,6 đến 109,6; vĩ độ 12,6 đến 13,9) và vùng quan sát của sản phẩm, đơn giản hóa với sai số đặt 20 m, bỏ lỗ dưới 2 500 m² (đơn vị nhỏ nhất nơi cấp vẽ). Kết quả: 584 vùng, 26 861 đỉnh (gốc 87 160), 800 KB (143 KB khi nén). Đường bờ lệch nhiều nhất 37,6 m, nhỏ hơn sai số vị trí 40 m nơi cấp công bố; diện tích 226,15 km² so với 226,06 km² gốc, phần không trùng nhau 4,74%. Sáu vùng còn trên 500 đỉnh, lớn nhất 4 161: đó là vùng nước liền một khối của đồng bằng, không cắt nhỏ vì sẽ có đường nối giả trên bản đồ.
- **Tổng hợp hay thật**: Dữ liệu thật, quan trắc từ ảnh vệ tinh (`source_type = quan_trac`).
- **Quy ước dữ liệu cá nhân**: Không có dữ liệu cá nhân, chỉ có đường bờ vùng nước.
- **Trạng thái rà nhãn**: Không có nhãn sự vụ. Đa giác do nơi cấp vẽ bán tự động, đội không sửa hình ngoài bước cắt và đơn giản hóa.
- **Vai trò trong đánh giá**: `phat-trien`. Chỉ kịch bản S1 dùng, qua `suggested_env` của `scenario.json`. S3 và S5 không dùng, tập giữ riêng cũng không.
- **Giấy phép**: Theo điều khoản của Copernicus Emergency Management Service (https://mapping.emergency.copernicus.eu/terms-and-conditions/, bản sửa 07/06/2023, đọc ngày 31/12/2026): được miễn phí sao chép, phân phối, truyền đạt, chỉnh sửa và kết hợp với dữ liệu khác; khi phân phối phải cho biết nguồn; dữ liệu chỉ để tham khảo. Trang câu ghi công mẫu trả lỗi 404, nên câu ghi công trong tệp do đội soạn: "Copernicus Emergency Management Service (© Liên minh châu Âu, 2025), EMSR848 AOI17, đã cắt và đơn giản hóa". Siêu dữ liệu đi kèm gói lại ghi điều kiện dùng là chưa rõ ("conditions to access and use unknown").
- **Giới hạn**:
  - Một ảnh duy nhất, chụp 24 phút trước khi S1 kết thúc, và sản phẩm chỉ có sau đó nhiều giờ. Trong đợt lũ thật không ai có lớp này lúc nhận tin: dùng nó khi phát lại S1 là nhìn lại sau sự việc. Vì vậy bằng chứng luôn ghi ảnh chụp trước hay sau tin bao nhiêu giờ, và ảnh chụp cách tin quá 48 giờ thì không dùng [Mục tiêu].
  - Vùng phủ chỉ gồm đồng bằng Tuy Hòa. 8 trong 48 sự vụ S1 có vị trí nằm ngoài ảnh: hệ thống ghi "Không có ảnh vệ tinh ở vị trí này", không ghi là không ngập.
  - Ảnh radar hay sót nước trong khu dân cư và dưới tán cây (nơi cấp ghi trên bản đồ), nước cũng có thể đã rút trước giờ chụp. Điểm khô trên ảnh vẫn có thể đang ngập.
  - Không có độ sâu. Không trừ thêm sông hồ: gói không có lớp thủy văn, và nơi cấp ghi vùng ngập đã loại nước thường ngày.

---

## `handover_targets.json`

- **Mục đích**: Danh mục đầu mối chuyển giao ngoài phạm vi xử lý của xã (113, 114, 115, UBND xã demo) phục vụ luồng chuyển tuyến đúng nơi (F14 `T038`).
- **Nguồn và mẫu hình**: Căn cứ đề án (issue #13 mục 6.5) và đầu số khẩn cấp quốc gia công khai; số liên hệ UBND xã là số tổng hợp cho demo.
- **Cách sinh**: Biên soạn và duyệt thủ công (`approved_by: vai_a`, ngày `2026-12-19`).
- **Tổng hợp hay thật**: Đầu số 113/114/115 là đầu số khẩn cấp công khai; số cấp xã đi kèm là số tổng hợp cho demo.
- **Quy ước dữ liệu cá nhân**: Không chứa số điện thoại cá nhân thật; số minh họa tuân thủ quy ước số tổng hợp của dự án.
- **Trạng thái rà nhãn**: Đã rà và được Vai A duyệt ngày 19/12/2026.
- **Vai trò trong đánh giá**: `phat-trien` — cấu hình đầu mối chuyển tuyến cố định cho kiểm thử và demo.
- **Giấy phép**: CC BY 4.0.
- **Giới hạn**: Khi triển khai thực tế tại địa phương cần thay số đầu mối cấp xã bằng số trực ban chính thức của Ban Chỉ huy PTDS xã.

---

## `llm_pricing.json`

- **Mục đích**: Bảng đơn giá token theo ngày (USD / 1 triệu token) dùng cho F25 và `eval/metrics.py` tính chi phí đo thật khi chạy mô hình đám mây.
- **Nguồn và mẫu hình**: Ghi nhận mức giá tham khảo công bố công khai của nhà cung cấp tại ngày `2026-12-11` (`version: pricing-2026.12.11`).
- **Cách sinh**: Biên soạn thủ công dạng JSON có phiên bản và ngày hiệu lực.
- **Tổng hợp hay thật**: Bảng tham chiếu giá công khai (không có dữ liệu người dùng).
- **Quy ước dữ liệu cá nhân**: Không chứa dữ liệu cá nhân.
- **Trạng thái rà nhãn**: Đã rà qua kiểm thử chi phí F25 (`test_obs_*`, `test_eval_metrics.py`).
- **Vai trò trong đánh giá**: `phat-trien` — bảng quy đổi dùng chung cho báo cáo chi phí của F24/F25.
- **Giấy phép**: CC BY 4.0.
- **Giới hạn**: Giá API đám mây có thể thay đổi theo thời điểm; mô hình cục bộ (Ollama) luôn ghi `0 đồng` kèm thời gian máy.

---

## `mau-tin-nguoi-dan.toml`

- **Mục đích**: Bộ mẫu tin gửi người dân (F16 US7, `data-model.md` mục 2.4): câu có dấu, bản SMS không dấu, khe, trạng thái được gửi, phiên bản, người duyệt và ngày duyệt của từng mẫu. Cổng POL-002 chỉ cho gửi mẫu đã có người duyệt và đúng phiên bản đã duyệt.
- **Nguồn và mẫu hình**: Câu chữ do đội soạn trong spec F05, F08, F16; Vai A duyệt ngày 19/12/2026. Bản SMS sinh bằng cách bỏ dấu đúng câu đã duyệt (`ascii_fold`), kết bằng "Tin tu dong. Khan cap goi 112.".
- **Cách sinh**: Viết tay trong kho mã nguồn; bộ nạp `load_catalogue` (`backend/src/cuunan/comms/templates.py`) kiểm khe, luật giờ đến chỉ ở `EN_ROUTE`, bản SMS khớp câu có dấu và vừa 160 ký tự với giá trị khe dài nhất.
- **Tổng hợp hay thật**: Không phải dữ liệu đo; là câu chữ vận hành của hệ thống.
- **Quy ước dữ liệu cá nhân**: Không chứa dữ liệu cá nhân; mã phiếu chỉ là khe `{ticket}` điền lúc gửi.
- **Trạng thái rà nhãn**: Không có nhãn; 12 mẫu đã có người duyệt (`approved_by = "vai_a"`, `approved_on = 2026-12-19`, bản 1).
- **Vai trò trong đánh giá**: `phat-trien` — dùng khi chạy sản phẩm và kiểm thử, không dùng làm số đo đánh giá.
- **Giấy phép**: CC BY 4.0 (biên soạn của đội).
- **Giới hạn**: Chỉ tiếng Việt; từ khóa trả lời theo phương ngữ (F16 Q5) chưa có. Đổi câu thì phải tăng `version` và để trống người duyệt cho tới khi Vai A duyệt lại.

---

## `national_forbidden_fields.txt`

- **Mục đích**: Tên trường cấm của bản tổng quan gửi ra khỏi tỉnh (F33 T005, research R-14); mỗi dòng một khóa, dòng bắt đầu bằng `#` là chú thích.
- **Nguồn và mẫu hình**: Bảy nhóm của R-14 (số điện thoại, tên người, địa chỉ, tọa độ, mã sự vụ, mã phiếu, văn bản tin), khóa lấy theo tên trường trong mã của dự án.
- **Cách sinh**: Viết tay.
- **Tổng hợp hay thật**: Không phải dữ liệu, chỉ là danh sách tên trường.
- **Quy ước dữ liệu cá nhân**: Không chứa dữ liệu cá nhân.
- **Trạng thái rà nhãn**: Chưa có người rà.
- **Vai trò trong đánh giá**: Không dùng. `backend/tests/test_province_overview.py` lấy nó kiểm bản tổng quan theo xã.
- **Giấy phép**: CC BY 4.0 (biên soạn của đội).
- **Giới hạn**: Chỉ bắt được tên trường, không bắt được giá trị; bước quét giá trị và luật xuất chưa có (F33 T100).

---

## `nha-theo-o.csv` và `nha-theo-o.LICENSE.txt`

- **Mục đích**: Số công trình ở mỗi ô 200 m: tin chỉ nêu xã thì chỉ ra nơi có nhà nên tìm trước (F08 T044, T045).
- **Nguồn và mẫu hình**: Microsoft Building Footprints, bản ngày 23/02/2026, rút từ ảnh vệ tinh; ranh giới xã COD-AB. Nguồn và ngày ghi ở dòng đầu tệp.
- **Cách sinh**: `data/tools/build_house_counts.py` (tất định): đếm tâm công trình theo ô và theo xã chứa nó.
- **Tổng hợp hay thật**: Dữ liệu địa lý công khai có thật: 1.082.809 công trình ở 105.166 ô, đủ 102 xã.
- **Quy ước dữ liệu cá nhân**: Không chứa dữ liệu cá nhân; chỉ có số đếm theo ô, không có hình hay vị trí từng nhà.
- **Trạng thái rà nhãn**: Chưa có người địa phương rà. `backend/tests/test_search_area.py` kiểm đủ xã và ô nằm trong xã của nó.
- **Vai trò trong đánh giá**: `phat-trien` — dữ liệu tham chiếu cố định; số đo trên địa chỉ thật ở `eval/geo/README.md`.
- **Giấy phép**: CDLA-Permissive-2.0, nguyên văn ở `nha-theo-o.LICENSE.txt` cạnh tệp này; phân phối tệp số nhà thì phải kèm bản đó. Trưởng nhóm duyệt ngày 24/12/2026 và ghi vào ADR-0007.
- **Giới hạn**: Có cả nhà kho, trường học, chuồng trại; thiếu nhà bị cây che. Trên địa chỉ thật ở xã rộng, 7% tới 10% (tỉnh phát triển) và 22% tới 23% (tỉnh giữ riêng) nằm ở ô không có công trình nào trên ảnh.

## `rainfall_s1.json`

Phần chữ do Claude soạn ngày 31/12/2026, Minh chưa rà. Vai A quyết nguồn này ngày 31/12/2026 (F10 `T029`).

- **Mục đích**: Lượng mưa 6 giờ theo xã trong ba ngày 19 đến 21/11/2025, làm bằng chứng loại `mua` cho kịch bản S1 (F10 `T032`, AC-F10-15).
- **Nguồn và mẫu hình**: Open-Meteo, dữ liệu lịch sử theo giờ (https://archive-api.open-meteo.com/v1/archive), lấy tại tâm 11 xã của S1. Đây là phân tích lại của mô hình thời tiết theo ô lưới (ECMWF IFS, ERA5, ERA5-Land), không phải số đo của trạm mưa.
- **Cách sinh**: `cd backend && uv run python ../data/tools/cache_rainfall.py`, chạy một lần khi có mạng ngày 31/12/2026. Yêu cầu gửi đi chỉ có tọa độ tâm xã và khoảng ngày. Mỗi khoảng 6 giờ là tổng sáu giá trị theo giờ; thiếu một giờ thì công cụ báo lỗi và không ghi tệp.
- **Tổng hợp hay thật**: Số thật của nguồn (`synthetic: false`), nhưng là số mô hình.
- **Quy ước dữ liệu cá nhân**: Không có dữ liệu cá nhân. Tọa độ là tâm xã, không phải vị trí của hộ hay sự vụ.
- **Trạng thái rà nhãn**: Không có nhãn. `backend/tests/test_cache_rainfall.py` kiểm cách cộng giờ và nội dung tệp.
- **Vai trò trong đánh giá**: `phat-trien`. Chỉ kịch bản S1 dùng, qua `suggested_env` của `scenario.json`.
- **Giấy phép**: CC BY 4.0 (https://open-meteo.com/en/licence, đọc ngày 31/12/2026). Câu ghi công "Weather data by Open-Meteo.com" kèm liên kết https://open-meteo.com/, và nói rõ đã cộng thành từng 6 giờ; Open-Meteo yêu cầu có liên kết ở nơi hiện số. Số liệu được dùng lại theo giấy phép đó; điều kiện của gói API miễn phí lúc tải ghi ở `docs/KHAI-BAO-SU-DUNG-AI.md` mục 4.
- **Giới hạn**: Ô lưới rộng nhiều km nên mưa đỉnh ở vùng núi thường bị làm nhẹ: khoảng lớn nhất là 61,1 mm (Hòa Thịnh, 00:00 đến 06:00 ngày 20/11). Với ngưỡng 50 mm trong 6 giờ [Mục tiêu] chỉ Hòa Thịnh và Hòa Mỹ có bằng chứng mưa. Mưa dưới ngưỡng không có nghĩa là mưa nhỏ, và số này không dùng để nói về lượng mưa thật của trận lũ.

---

## `rainfall_s1_tong_hop.json`

- **Mục đích**: Bảng mưa 6 giờ theo xã để thử công cụ tính sẵn lớp nguy cơ (F22 `T013`) khi chưa có bảng mưa thật (F10 `T032`).
- **Nguồn và mẫu hình**: Số tròn do đội đặt tay cho sáu khung 6 giờ, từ 18:00 ngày 19/11/2025 tới 06:00 ngày 21/11/2025, chọn để công thức đi qua cả ba khoảng: dưới 25 mm, 25 đến 50 mm, từ 50 mm.
- **Cách sinh**: Viết tay, theo dạng tệp mưa của F10 (`backend/src/cuunan/fusion/rain.py`).
- **Tổng hợp hay thật**: Dữ liệu tổng hợp (`synthetic: true`). Không lấy từ trạm đo hay mô hình thời tiết nào.
- **Quy ước dữ liệu cá nhân**: Không chứa dữ liệu cá nhân.
- **Trạng thái rà nhãn**: Không có nhãn. `backend/tests/test_commune_risk.py` kiểm tệp đọc được bằng bộ nạp của F10 và luôn bị coi là số tổng hợp.
- **Vai trò trong đánh giá**: `phat-trien` — chỉ là đầu vào của công cụ. Hệ thống không đọc tệp này lúc chạy.
- **Giấy phép**: CC BY 4.0 (dữ liệu tổng hợp của đội).
- **Giới hạn**: Không dùng để nói về lượng mưa của trận lũ 11/2025. Bảng mưa của ba ngày đó là `rainfall_s1.json`.

---

## `road_graph/*.npz`

- **Mục đích**: Mạng đường cho bộ tìm đường cục bộ (F23, ADR-0010): tuyến xe tránh vùng ngập, không cần mạng.
- **Nguồn và mẫu hình**: OpenStreetMap, bản trích Việt Nam của Geofabrik ngày 22/12/2026, md5 `aedfc6eebffdb9898b0316e0687ae9bf`.
- **Cách sinh**: `data/tools/build_road_graph.py` (tất định); cách rút gọn và lệnh dựng ở `road_graph/README.md`.
- **Tổng hợp hay thật**: Dữ liệu địa lý công khai có thật. Tốc độ theo loại đường không nằm trong tệp mà là giả định của đội trong mã.
- **Quy ước dữ liệu cá nhân**: Không chứa dữ liệu cá nhân; chỉ có hình, loại và chiều của đường.
- **Trạng thái rà nhãn**: Không có nhãn. Chưa có người địa phương rà đường. `backend/tests/test_road_data.py` kiểm mọi căn cứ đội xe tới được mọi điểm trong nhãn S1, S3, trừ một điểm vùng núi không có đường.
- **Vai trò trong đánh giá**: `phat-trien` — dữ liệu tham chiếu cố định; so với cách ước lượng cũ bằng `eval/road_estimate_compare.py`.
- **Giấy phép**: ODbL 1.0, © OpenStreetMap contributors. Hai tệp là cơ sở dữ liệu dẫn xuất nên giữ nguyên ODbL.
- **Giới hạn**: Không có cấm rẽ, tải trọng cầu, cầu tràn hay đường hỏng; thiếu đường ở vùng xa; `mien-trung.npz` chỉ phủ vùng của S3.

---

## `sitrep_template.json`

- **Mục đích**: Mẫu báo cáo nhanh (F17) xếp theo năm nội dung mà điểm b khoản 2 Điều 8 Thông tư 59/2026/TT-BNNMT đòi ở báo cáo nhanh hằng ngày. Mặc định hệ thống dùng mẫu tám mục của đội; đặt `CUUNAN_SITREP_TEMPLATE` để dùng tệp này.
- **Nguồn và mẫu hình**: Thông tư 59/2026/TT-BNNMT ngày 27/11/2026, hiệu lực 11/01/2027 (<https://datafiles.chinhphu.vn/cpp/files/vbpq/2026/11/59-bnnmt.signed.pdf>, đọc ngày 31/12/2026).
- **Cách sinh**: Viết tay trong kho mã nguồn (Claude soạn ngày 31/12/2026, chờ đội rà).
- **Tổng hợp hay thật**: Tên năm nội dung theo văn bản thật; câu chữ là của đội. Chưa đối chiếu với bản một xã đang dùng (F17 `T023`).
- **Quy ước dữ liệu cá nhân**: Không chứa dữ liệu cá nhân.
- **Trạng thái rà nhãn**: Không có nhãn phân loại; câu chữ chưa được Vai A duyệt.
- **Vai trò trong đánh giá**: Không dùng trong đánh giá.
- **Giấy phép**: CC BY 4.0 (câu chữ của đội); văn bản quy phạm pháp luật không thuộc đối tượng bảo hộ quyền tác giả.
- **Giới hạn**: Hệ thống không thống kê thiệt hại, sơ tán và hàng cứu trợ nên các phần đó ghi "chưa có, cán bộ điền".

---

## `teams.json`

- **Mục đích**: Danh sách các đội cứu hộ tổng hợp (sức chứa, kỹ năng, loại phương tiện, tọa độ căn cứ) cho bộ giải điều động VROOM (F14) và mô phỏng S1.
- **Nguồn và mẫu hình**: Mô phỏng các nhóm lực lượng phổ biến (dân quân, tình nguyện, biên phòng, quân đội, chữ thập đỏ) đặt tại tâm xã theo `vietnamadminunits`.
- **Cách sinh**: Sinh tất định bởi `data/tools/build_s1.py` với `seed = 20251119`.
- **Tổng hợp hay thật**: Dữ liệu tổng hợp (`synthetic: true`), không đại diện đơn vị hay trụ sở thật.
- **Quy ước dữ liệu cá nhân**: Không chứa họ tên, số điện thoại cá nhân hay địa chỉ thật.
- **Trạng thái rà nhãn**: Đã kiểm tra cấu trúc và đồng bộ tên kỹ năng với `dispatch_skills.json`.
- **Vai trò trong đánh giá**: `phat-trien` — danh sách lực lượng cố định cho demo S1 và kiểm thử điều phối.
- **Giấy phép**: CC BY 4.0.
- **Giới hạn**: Tọa độ căn cứ là tâm đơn vị hành chính nên khoảng cách di chuyển chỉ mang tính ước lượng minh họa.

---

## `thon.csv`

- **Mục đích**: Điểm của thôn, buôn, khu phố có tên trong tỉnh: tin nêu "thôn X, xã Y" thì đặt điểm ở thôn thay cho tâm xã (F08 T039, T040).
- **Nguồn và mẫu hình**: OpenStreetMap, bản trích Việt Nam của Geofabrik ngày 22/12/2026; mã băm ghi ở dòng đầu tệp.
- **Cách sinh**: `data/tools/build_hamlets.py` (tất định): lấy điểm dân cư trong tỉnh, gán xã theo `communes.geojson`, bỏ 965 điểm chỉ có số, 31 điểm mang đúng tên xã cũ hay mới và 17 tên đơn vị hành chính bắt đầu bằng "Buôn".
- **Tổng hợp hay thật**: Dữ liệu địa lý công khai có thật: 1.200 tên ở 94 trên 102 xã.
- **Quy ước dữ liệu cá nhân**: Không chứa dữ liệu cá nhân; chỉ có tên nơi và tọa độ của nơi đó.
- **Trạng thái rà nhãn**: Chưa có người địa phương rà. `backend/tests/test_geo_hamlets.py` kiểm mọi điểm nằm trong xã của nó.
- **Vai trò trong đánh giá**: `phat-trien` — dữ liệu tham chiếu cố định của bước định vị; số đo trên địa chỉ thật ở `eval/geo/README.md`.
- **Giấy phép**: ODbL 1.0, © OpenStreetMap contributors. Tệp này là cơ sở dữ liệu dẫn xuất nên giữ nguyên ODbL.
- **Giới hạn**: Thiếu khoảng một nửa số thôn; 8 xã không có thôn nào. Năm 2026 tỉnh sắp xếp lại thôn, tên mới có thể chưa có trên bản đồ.

---

## `travel_time/travel_times.json`

- **Mục đích**: Thời gian đi theo đường cho kịch bản S1 khi không bật bộ tìm đường (F14 T028).
- **Nguồn và mẫu hình**: Tính từ `road_graph/dak-lak.npz`; điểm lấy từ `teams.json`, nhãn S1 và danh bạ xã (tâm xã mới và cũ của 11 xã trong nhãn).
- **Cách sinh**: `data/tools/build_travel_times.py` (tất định).
- **Tổng hợp hay thật**: Đường có thật; căn cứ đội và tọa độ sự vụ là dữ liệu tổng hợp; tốc độ là giả định của đội, chưa đo.
- **Quy ước dữ liệu cá nhân**: Không chứa dữ liệu cá nhân; tên điểm là mã đội và mã tin tổng hợp.
- **Trạng thái rà nhãn**: Không có nhãn riêng; `backend/tests/test_road_data.py` kiểm bảng phủ đủ điểm, khớp mạng đường, và phủ mọi sự vụ khi phát lại S1.
- **Vai trò trong đánh giá**: `phat-trien` — chỉ dùng cho S1; kịch bản có thư mục tham chiếu riêng không đọc bảng này.
- **Giấy phép**: ODbL 1.0, © OpenStreetMap contributors (dữ liệu dẫn xuất).
- **Giới hạn**: Chưa tránh vùng ngập; chỉ đúng với tọa độ có trong bảng; không có ca nô.
