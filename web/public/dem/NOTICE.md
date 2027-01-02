# Dữ liệu độ cao cho sa bàn 3D

`s1-glo30.bin` và `s1-glo30.json` là bản cắt và làm trơn của **Copernicus DEM GLO-30** (WorldDEM-30), một mô hình bề mặt số 30 m.

> produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA; all rights reserved

> The organisations in charge of the Copernicus programme by law or by delegation do not incur any liability for any use of the Copernicus WorldDEM-30.

- Giấy phép: [Licence for the use of Copernicus WorldDEM-30](https://documentation.dataspace.copernicus.eu/APIs/SentinelHub/Data/DEM/resources/license/License-COPDEM-30.pdf). Miễn phí, cho phép sao chép, phân phối và chỉnh sửa; bắt buộc giữ hai câu trên (Điều 6) và không tạo cảm giác được Copernicus hay ESA bảo trợ.
- Nguồn tải: kho AWS Open Data `s3://copernicus-dem-30m` (ô `N12_00_E109_00` và `N13_00_E109_00`); mã băm của hai ô gốc nằm trong `s1-glo30.json`.
- Chỉnh sửa: ghép hai ô, làm trơn trung vị 3×3, cắt 10 cửa sổ quanh các vùng ngập tham chiếu (hộp bao + 0,005°), lưu số nguyên 16 bit đơn vị decimét. Dựng lại bằng `python -I web/scripts/build-dem.py` (kết quả giống từng byte).
- Giới hạn: đây là mô hình BỀ MẶT (gồm cả tán cây và mái nhà), 30 m một điểm, chỉ dùng để minh họa xu hướng dốc quanh điểm nhấn, không phải số đo địa hình hay dự báo ngập.
