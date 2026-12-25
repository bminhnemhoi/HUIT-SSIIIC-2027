# Hợp đồng dữ liệu: gói dữ liệu sa bàn

Gói do `data/tools/sandbox/build.py` sinh ra, dùng bởi máy chủ (lưới HAND) và trình duyệt (ô địa hình, ô HAND). Không chứa dữ
liệu cá nhân.

## 1. Tệp nguồn `data/sandbox/sources.toml`

```toml
allowed_licences = ["copernicus-dem-glo30", "public-domain"]   # Vai A duyệt danh sách này

[sources.glo30]
name = "Copernicus DEM GLO-30"
release = "2024_1"
licence = "copernicus-dem-glo30"
attribution = "<nguyên văn câu ghi nguồn, Vai A chép từ văn bản giấy phép (T001)>"
resolution_m = 30
vertical_error_cm = 150          # [Mục tiêu], Vai A chốt
tiles = ["N12_00_E108_00", "N12_00_E109_00", "N13_00_E108_00", "N13_00_E109_00"]
sha256 = { "N12_00_E108_00" = "<mã kiểm>", "N12_00_E109_00" = "<mã kiểm>", "N13_00_E108_00" = "<mã kiểm>", "N13_00_E109_00" = "<mã kiểm>" }

[build]
bbox = [108.6, 12.6, 109.5, 13.8]
buffer_km = 5                    # [Mục tiêu]
stream_threshold_km2 = 1.0       # [Mục tiêu]
cell_m = 200                     # trùng ô của F38
minzoom = 8
maxzoom = 12
tile_format = "png"              # chỉ định dạng không mất dữ liệu
```

Script dừng và không ghi tệp kết quả khi: `licence` của nguồn không nằm trong `allowed_licences`; `attribution` rỗng; mã kiểm
của ô nguồn không khớp; `tile_format` là định dạng có mất dữ liệu (AC-F40-29).

## 2. Tệp kết quả

| Tệp | Định dạng | Nội dung |
|---|---|---|
| `data/sandbox/build/manifest.json` | JSON theo `SandboxDataset` | Phiên bản, nguồn, giấy phép, câu ghi nguồn, độ phân giải, sai số, tham số dựng, mã kiểm từng tệp |
| `data/sandbox/build/hand_cm.npy` | Mảng numpy `int16`, hàng từ Bắc xuống Nam | HAND (cm); `-32768` = không có dữ liệu |
| `data/sandbox/build/hand_transform.json` | JSON | Hệ tọa độ (EPSG:32649), gốc, kích thước ô, số hàng, số cột |
| `data/sandbox/build/cells_hist.npz` | numpy nén | Với mỗi ô 200 m: `cell_id`, số ô có dữ liệu, biểu đồ tích lũy HAND theo bước 10 cm |
| `web/public/sandbox/terrain.pmtiles` | PMTiles, ô raster PNG mã hóa Terrarium, zoom 8–12 | Độ cao bề mặt (m) cho địa hình 3D và bóng đổ |
| `web/public/sandbox/hand.pmtiles` | PMTiles, ô raster PNG mã hóa Terrarium, zoom 8–12 | HAND (m) cho lớp mặt nước |
| `web/public/sandbox/manifest.json` | Bản sao rút gọn của `manifest.json` | Phiên bản, câu ghi nguồn, độ phân giải, sai số (cho dòng ghi nguồn khi chưa gọi API) |
| `data/sandbox/CHECKSUMS.txt` | Văn bản | Mã kiểm SHA-256 của mọi tệp kết quả; có trong Git để đối chiếu |

Mã hóa Terrarium: giá trị (m) = (R × 256 + G + B / 256) − 32768. Ô không có dữ liệu ghi giá trị lớn hơn mọi mực trên thang (ví
dụ 9.000 m) để lớp mặt nước không bao giờ tô.

## 3. Tính tái lập (AC-F40-28)

- Cùng tệp nguồn, cùng `sources.toml`, cùng phiên bản công cụ (ghi trong `manifest.json`) → cùng mã kiểm mọi tệp.
- Script cố định thứ tự ghi ô, tắt dấu thời gian trong siêu dữ liệu PNG và PMTiles, ghi `built_at` chỉ trong `manifest.json`
  và loại `built_at` khỏi phép băm của phiên bản.
- Kiểm thử chạy trên một mô hình độ cao tổng hợp 64 × 64 ô có sẵn trong kiểm thử, không cần tải gì.

## 4. Phân phối cho đội

Gói kết quả lớn nên không vào Git. Người dựng đầu tiên tải lên một bản phát hành của kho (tệp đính kèm) và ghi đường dẫn vào
`data/sandbox/README.md`; `data/tools/sandbox/fetch.py` tải về và đối chiếu `CHECKSUMS.txt` trước khi dùng. Laptop demo tải một
lần khi có mạng, sau đó chạy ngoại tuyến (AC-F40-03).
