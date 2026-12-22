# Bộ ô 3D cả nước

Dữ liệu nằm ngoài repo: `C:/Users/Towfienes/kairos-geo/` (đổi bằng biến `KAIROS_GEO`), nguồn ở `src/`, kết quả ở `out/`. Chạy trong thư mục này, theo thứ tự:

```bash
uv venv --python 3.12 $KAIROS_GEO/.venv
uv pip install --python $KAIROS_GEO/.venv/Scripts/python.exe duckdb numpy scipy shapely rasterio pillow mapbox-vector-tile pmtiles geopandas pyarrow
python fetch_overture.py            # nhà, đường, nước (khoảng 50 phút, chạy lại thì tiếp chỗ dở)
python fetch_dem.py                 # GLO-30
python communes.py                  # tỉnh, xã (tự tải)
python water.py stage               # phải trước houses.py stage (cần bờ biển)
python roads.py stage
python houses.py stage              # khoảng 1 phút mỗi tệp; đưa số tệp để chia hai luồng: houses.py stage 369 371
python houses.py tiles              # các lệnh dưới nhận thêm [vùng] [thư mục ra], ví dụ: 66 .../out/dak-lak
python roads.py tiles
python water.py tiles
python terrain.py
python build_communes.py
python finalize.py                  # communes.json, check-points.csv, manifest.json
python check.py                     # kiểm, khoảng 20 giây
```

Vùng là `ca-nuoc` (mặc định) hoặc mã tỉnh nối bằng dấu phẩy. Trên Windows đặt `PYTHONIOENCODING=utf-8`. Định dạng ô nhà: đầu tệp `houses.py`, cũng ghi trong siêu dữ liệu `houses.pmtiles`.

## Điểm cứu hộ, ảnh thật, kiểm 1:1

Cần có `src/stage` và `houses.pmtiles`, `roads.pmtiles` từ các bước trên.

```bash
python diem.py tai                  # Overture Places, OSM (Geofabrik; Hoàng Sa và Trường Sa qua Overpass); có rồi thì bỏ qua
python diem.py                      # diem.pmtiles, diem.json (khoảng 30 giây)
python anh_that.py                  # anh-that.json: siêu dữ liệu ảnh Wikimedia Commons, Panoramax; gọi lần lượt, có đệm
python anh_that.py do-phu           # độ phủ ảnh tại 40 điểm -> src/anh/do-phu.json
python check_dung_1_1.py            # do-dung.json; lần đầu đọc cột nguồn của Overture trên S3 nên lâu
python check_diem.py                # kiểm điểm và ảnh, khoảng 10 giây
```

- `diem`: chỉ là công trình có trong nguồn mở. Không được gọi là điểm sơ tán hay nơi an toàn; thiếu điểm không có nghĩa là ngoài thực tế không có. Tên có thể là tên xã cũ trước 1/7/2025.
- `anh-that`: lọc theo chữ, chưa ai xem từng ảnh. Khi hiện phải kèm tác giả, giấy phép và liên kết trang gốc.
- `do-dung`: lệch so với OpenStreetMap, không phải so với thực địa.
