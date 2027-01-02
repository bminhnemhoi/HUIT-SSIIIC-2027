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
python roads.py nuoc       # bỏ tuyến phà vẽ như đường, dựng cầu chỗ đường qua sông; chạy lại stage thì phải chạy lại bước này
python houses.py stage              # khoảng 1 phút mỗi tệp; đưa số tệp để chia hai luồng: houses.py stage 369 371
python houses.py tiles              # các lệnh dưới nhận thêm [vùng] [thư mục ra], ví dụ: 66 .../out/dak-lak
python roads.py tiles
python water.py tiles
python terrain.py
python build_communes.py
python finalize.py                  # communes.json, check-points.csv, manifest.json
python check.py                     # kiểm, khoảng 20 giây
```

Vùng là `ca-nuoc` (mặc định) hoặc mã tỉnh nối bằng dấu phẩy. Trên Windows đặt `PYTHONIOENCODING=utf-8`. Định dạng ô nhà: đầu tệp `houses.py`, cũng ghi trong siêu dữ liệu `houses-2.pmtiles`. `tiles` bỏ các căn máy dò nhầm trên mặt sân, hồ bơi, đường băng theo OpenStreetMap (`san_bai.py`), nên cần có `src/osm` và `be-mat.pmtiles` trước.

## Vách đá vôi và địa hình ngoài biên giới (`vach-3.pmtiles`, `vien.pmtiles`)

```bash
python vien.py                      # địa hình phía Lào, Trung Quốc, z5-z12, khoảng 75 giây (cần fetch_dem.py đã tải khung common.RIM)
python da_voi.py                    # vùng đá vôi: ranh giới OSM có nguồn xác nhận, chỗ có hố trũng kín trong số đo 30 m
python vach.py                      # làm dốc vách trong vùng đó, z13-z14, khoảng 5 phút, hai tiến trình (VACH_PROCS=1 để bớt bộ nhớ)
python check_vach.py 0 10           # kiểm phần 0 trong 10 phần, mỗi phần khoảng 15 giây; chạy đủ 0..9
```

Vách là minh họa: `terrain.pmtiles` giữ nguyên số đo. Ngoài vùng đá vôi, và ngay tại nhà, đường, độ cao trùng số đo.

## Bề mặt đất và cây (`be-mat.pmtiles`)

```bash
python fetch_be_mat.py              # khoảng 65 GB vào src/cay và src/loai-dat, chạy lại thì tải tiếp
python be_mat.py stage              # 3 tiến trình, mỗi tiến trình dưới 0,4 GB; chạy song song với lệnh tải được, đứt thì chạy lại
python be_mat.py tiles              # out/be-mat.pmtiles và out/manifest-be-mat.json
python check_be_mat.py              # kiểm, dưới một phút
```

Thêm mã ô z9 (quadkey) sau `stage` hoặc `tiles` để làm một vùng; khi đó `tiles` ghi ra `be-mat-thu.pmtiles` và lệnh kiểm nhận thêm `be-mat-thu`. Ô z14, PNG RGB không mất dữ liệu: R loại đất, G chiều cao cây (0,2 m), B tỉ lệ có cây; chi tiết ở đầu tệp `be_mat.py`.

- Đọc từng điểm: không nội suy kênh R, và tắt chuyển đổi màu cùng nhân alpha khi giải mã PNG.
- **`B = 0` không chắc là không có cây.** Nguồn chiều cao cây thủng theo dải ảnh vệ tinh và theo mây, nhất là vùng núi phía Bắc, và ghi số 0 thay vì mã trống. Nơi `R` là 1 hoặc 10 mà cả vùng `B = 0` thì trồng cây minh họa theo `R`. Manifest ghi tỉ lệ theo từng ô z9 (`tree_cover_without_canopy_z9`) và các ô hoàn toàn không có tệp nguồn (`no_canopy_z9`).
- Nguồn cây được suy luận theo mảnh 1024 điểm (khoảng 1,2 km) nên có sẵn đường nối mờ ở mép và giữa ô; giữ nguyên, không làm trơn.
- Loại đất là của năm 2021. Ngày chụp ảnh dùng cho chiều cao cây khác nhau theo nơi, nguồn ghi trong tệp GeoJSON riêng (chưa tải).

## Điểm cứu hộ, ảnh thật, kiểm 1:1

Cần có `src/stage` và `houses-2.pmtiles`, `roads-2.pmtiles` từ các bước trên.

```bash
python diem.py tai                  # Overture Places, OSM (Geofabrik; Hoàng Sa và Trường Sa qua Overpass); có rồi thì bỏ qua
python diem.py do                   # đo tỉ lệ điểm Overture đúng chỗ, trước và sau khi soát
python diem.py                      # diem-2.pmtiles, diem.json (khoảng 30 giây)
python anh_that.py                  # anh-that.json: siêu dữ liệu ảnh Wikimedia Commons, Panoramax; gọi lần lượt, có đệm
python anh_that.py do-phu           # độ phủ ảnh tại 40 điểm -> src/anh/do-phu.json
python check_dung_1_1.py            # do-dung.json; lần đầu đọc cột nguồn của Overture trên S3 nên lâu
python check_diem.py                # kiểm điểm và ảnh, khoảng 10 giây
```

- `diem`: chỉ là công trình có trong nguồn mở. Không được gọi là điểm sơ tán hay nơi an toàn; thiếu điểm không có nghĩa là ngoài thực tế không có. Tên có thể là tên xã cũ trước 1/7/2025.
- `anh-that`: lọc theo chữ, chưa ai xem từng ảnh. Khi hiện phải kèm tác giả, giấy phép và liên kết trang gốc.
- `do-dung`: lệch so với OpenStreetMap, không phải so với thực địa.

## Mặt biển (`bien.pmtiles`)

Cần có `src/stage/water.parquet`, `src/osm`, `src/loai-dat` từ các bước trên. Bản đồ dùng tệp này để tự vẽ biển thay ảnh chụp.

```bash
python bien.py tai                  # ETOPO 2022, Kd490 của NOAA, Natural Earth, rạn ở Hoàng Sa và Trường Sa; khoảng 0,7 GB
python bien.py nen                  # lưới thô, đa giác bãi và kè: khoảng một phút
python bien.py goc 0 2              # các ô gốc z9; chạy song song với "goc 1 2", mỗi tiến trình dưới 1,5 GB, đứt thì chạy lại
python bien.py ghep                 # out/bien.pmtiles và out/manifest-bien.json
```

- Đầm, phá ven biển (`lagoon`) vẽ như biển nông, đục, còn lờ mờ thấy ảnh chụp. Bãi triều Cần Giờ OpenStreetMap ghi là đất, lấy theo lớp nước của WorldCover.
- Dựng lại mà giữ bản cũ: đặt `BIEN_GOC=goc-2` (chép các ô không đổi sang trước khi `ghep`).
- Cách ghi số vào điểm ảnh: đầu tệp `bien.py`. Đọc ô phải tắt chuyển đổi màu và nhân alpha.
- Độ sâu (lưới khoảng 450 m) và độ đục (lưới 4 km, trung vị nhiều tháng) chỉ để tô màu. **Không dùng cho hàng hải hay tính ngập.**
- Bãi cát: đa giác bãi trong OSM, cộng loại đất trống của ESA WorldCover sát bờ biển hở; riêng Hạ Long và Bái Tử Long chỉ nhận bãi trong OSM vì nơi đó nhiều đất lấn biển.
