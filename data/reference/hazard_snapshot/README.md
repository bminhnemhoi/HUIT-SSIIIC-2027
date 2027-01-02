# Bản chụp thiên tai cho chế độ OFFLINE

Số liệu THẬT tải ngày 22/12/2026, riêng lớp ngập chụp lại ngày 23/12/2026 (giờ tải nằm ở `fetched_at` trong từng tệp), không phải dữ liệu tổng hợp, không có dữ liệu
cá nhân. API `GET /api/hazards` dùng các tệp này khi không gọi được mạng và luôn dán nhãn `cached`. Chụp lại:
`cd backend && uv run python -m cuunan.hazard.snapshot`.

Tên tệp là `<lớp>_<khung>.json`; khung là `ca-nuoc` hoặc tây_nam_đông_bắc. Khung `109.00_12.75_109.50_13.25` phủ Đông Hòa.

Các khung cạnh 0,25 độ (chỉ lớp `flood`, 20 m, tải ngày 24/12/2026) phủ Hà Nội, Huế, Trừ Văn Thố và Cần Thơ, để màn 3D cả nước
vẽ mép nước mịn khi phóng gần mà không cần mạng. Nơi khác khi OFFLINE dùng bản cả nước 160 m; web làm mềm mép ô khi vẽ, số
liệu không đổi. Các tệp này là một lượt tải khung 0,5 độ rồi cắt bốn.

| Lớp | Nguồn | Giấy phép | Là gì, không là gì |
|---|---|---|---|
| `flood` | Copernicus GFM v4.1.1 qua STAC `https://stac.eodc.eu/api/v1`, collection `GFM` | [Điều khoản CEMS](https://global-flood.emergency.copernicus.eu/terms-of-service/) (bản 29/07/2026): được sao chép, phân phối, sửa đổi; phải ghi nguồn | Vùng nước ngập radar nhìn thấy. Không có độ sâu. Ngoài `coverage` là chưa biết |
| `rain` | [Open-Meteo Forecast](https://open-meteo.com/en/docs) | Dữ liệu [CC BY 4.0](https://open-meteo.com/en/licence); API miễn phí [chỉ cho phi thương mại](https://open-meteo.com/en/terms) | Mưa của mô hình dự báo, không phải trạm đo |
| `river` | [Open-Meteo Flood](https://open-meteo.com/en/docs/flood-api), mô hình GloFAS v4 | Như trên, cộng điều khoản CEMS cho GloFAS | Lưu lượng mô hình trong ô khoảng 5 km, không phải mực nước đo |
| `storm` | [GDACS](https://www.gdacs.org), sự kiện TC | [Điều khoản 3/2025](https://www.gdacs.org/documents/2025/GDACS_Terms_of_use_Mar_25.pdf) không nêu giấy phép dùng lại: **chưa xác nhận** | Bão còn hiệu lực gần Việt Nam lúc tải |

Contains modified Copernicus Emergency Management Service information 2026. Weather data by [Open-Meteo.com](https://open-meteo.com/).

Đã xử lý:

- **Ngập, khung nhỏ:** điểm ảnh 20 m, trừ `reference_water_mask` và `exclusion_mask`, mỗi điểm lấy lượt chụp mới nhất trong 12 ngày.
- **Ngập, cả nước:** dùng bản thu nhỏ 160 m có sẵn trong tệp nguồn, nên vệt ngập nhỏ có thể mất. Nước thường xuyên đã được
  sản phẩm trừ sẵn.
- **`coverage`:** vẽ theo ô 200 m (cả nước 1,6 km); ô được tính là đã quan sát khi vệ tinh nhìn rõ ít nhất 80% diện tích.
- **Sông, khung nhỏ:** chỉ giữ ô có dòng từ 5 m³/s. **Sông, cả nước:** 14 điểm chọn trước gần đô thị ven sông.
