# Đo bước định vị (F08)

Câu hỏi: tin nhắn dùng tên xã cũ, hoặc kèm một tọa độ, có ra đúng xã hiện nay không?

Mọi đáp án ở đây lấy từ văn bản hay ranh giới chính thức, không lấy từ thư viện địa chỉ mà bộ giải dùng.
`eval/old_addresses.py` thì có dùng thư viện đó, nên chỉ cho biết bộ giải khớp với thư viện tới đâu.

| Tệp | Vai trò |
|---|---|
| `old_admin_names.csv` | 120 câu tổng hợp có tên xã cũ của Đắk Lắk và Phú Yên, kèm mã xã đúng. **Giữ riêng** |
| `nghi-quyet-1660-dieu-1.txt` | 96 khoản sắp xếp của Điều 1 Nghị quyết 1660/NQ-UBTVQH15: xã mới, các đơn vị cũ |
| `build_real_addresses.py` | Dựng tập địa chỉ thật từ OpenStreetMap; đáp án là xã có ranh giới chứa điểm đó |
| `real_addresses.py` | Đo tên xã trên tập địa chỉ thật |
| `point_rules.py` | Đo các quy tắc dùng cho tọa độ (F08 research R-06) |
| `hamlet_points.py` | Đo điểm thôn có gần nhà hơn tâm xã không (F08 research R-11) |
| `search_order.py` | Đo số km² phải tìm tới khi gặp nhà, theo số nhà và từ tâm xã ra ngoài (F08 research R-12) |

## Chạy

```bash
cd backend

# Danh sách tên cũ: không cần mạng, vài giây
uv run python -m cuunan.geo.evaluate            # thêm --json để lấy đủ nguồn gốc của con số

# Tập địa chỉ thật: tải hai tệp nguồn ở bảng dưới, rồi dựng (khoảng một phút)
uv run --with osmium --with shapely python ../eval/geo/build_real_addresses.py <pbf> <vnm_admin2.geojson> <ra.jsonl>
uv run python ../eval/geo/real_addresses.py <ra.jsonl> --group phat-trien --errors
uv run --with shapely python ../eval/geo/point_rules.py <ra.jsonl> <vnm_admin2.geojson>

# Tên thôn: đọc thẳng tệp bản đồ, khoảng hai phút
uv run --with osmium --with shapely python ../eval/geo/hamlet_points.py <pbf> <vnm_admin2.geojson> --numbered

# Tìm ở đâu trước: đếm công trình theo ô của cả nước (cột i, j, count) từ các mảnh của Microsoft, rồi đo khoảng hai phút
uv run python ../data/tools/build_national_house_counts.py <thư mục mảnh> <thư mục ô>
uv run --with shapely --with numpy python ../eval/geo/search_order.py <ra.jsonl> <vnm_admin2.geojson> <thư mục ô>
```

## Nguồn

| Dữ liệu | Bản dùng | Giấy phép | Mã băm |
|---|---|---|---|
| OpenStreetMap Việt Nam, [Geofabrik](https://download.geofabrik.de/asia/vietnam.html) | 22/12/2026 | ODbL 1.0, © OpenStreetMap contributors | md5 `aedfc6eebffdb9898b0316e0687ae9bf` |
| Ranh giới xã [COD-AB](https://data.humdata.org/dataset/cod-ab-vnm), gốc Cục Đo đạc, Bản đồ và Thông tin địa lý Việt Nam | 18/02/2026 | CC BY-IGO 3.0 | sha256 `230c68304457bfe014000aae4d1cc3279e42c1ae3399a7362c899c4b4805eb98` (`vnm_admin2.geojson`) |
| Công trình trên ảnh vệ tinh, [Microsoft Building Footprints](https://github.com/microsoft/GlobalMLBuildingFootprints), 26 ô bản đồ, **không phủ hết Việt Nam** (xem Giới hạn) | 23/02/2026 | CDLA-Permissive-2.0 | không ghi |
| Nghị quyết 1660/NQ-UBTVQH15 ngày 16/6/2025 | chép từ [hoatieu.vn](https://hoatieu.vn/phap-luat/nghi-quyet-1660-nq-ubtvqh15-2025-233546) ngày 23/12/2026, **chưa đối chiếu bản công báo** | văn bản pháp luật | trong repo |

Tập địa chỉ thật là dữ liệu dẫn xuất của OpenStreetMap nên không để trong repo. Công cụ chỉ giữ tên xã, huyện, tỉnh và tọa độ;
tên cửa hàng, tên người, số nhà, tên đường bị bỏ ngay khi đọc.

## Danh sách tên cũ được soạn thế nào

- 120 câu do một phiên Claude riêng viết. Phiên đó chỉ được đọc nghị quyết, không được đọc mã, quy tắc hay kết quả của bộ giải.
- Mã xã đúng do chương trình ghép: số khoản của nghị quyết ra tên xã mới, tên xã mới ra mã trong tệp ranh giới.
  `test_expected_communes_follow_the_resolution` kiểm lại từng dòng.
- 45 câu có dấu, 35 câu không dấu, 20 câu viết tắt, 20 câu chỉ có tên trơn. 10 câu nêu xã cũ bị chia cho hai xã mới; loại này chỉ
  tính đúng khi câu báo người trực nêu đủ cả hai.
- **Chưa có người thứ hai rà mã đúng** (F08 T022). Lệnh đo in ra điều này kèm mỗi con số.

## Dữ liệu phát triển và dữ liệu giữ riêng

Quy tắc chỉ được chỉnh trên địa chỉ của 10 tỉnh: Đắk Lắk, Khánh Hòa, Gia Lai, Lâm Đồng, Đồng Nai, Nghệ An, Thanh Hóa, Hồ Chí Minh,
Cần Thơ, Tây Ninh. Các tỉnh khác là nhóm giữ riêng; công cụ chỉ in số tổng của nhóm này. Mỗi lần mở dữ liệu giữ riêng ghi một dòng:

| Ngày | Dữ liệu | Mã | Kết quả |
|---|---|---|---|
| 23/12/2026 | Địa chỉ thật, cách chia ban đầu (4.604 tên) | trước khi sửa | đúng 84,4%, sai 9,9%, không gắn xã 5,7% |
| 23/12/2026 | Địa chỉ thật, cách chia hiện nay (2.672 tên) | trước khi sửa | đúng 87,1%, sai 10,2%, không gắn xã 2,7% |
| 23/12/2026 | Địa chỉ thật, cách chia hiện nay | bản sửa đầu tiên | đúng 88,0%, sai 7,7%, không gắn xã 4,3% |
| 23/12/2026 | Danh sách tên cũ (120 câu) | lần chạy đầu, trước `67a098ba` | **đúng 115 (95,8%)**, sai 1, không gắn xã 4 |
| 24/12/2026 | Địa chỉ thật, cách chia hiện nay | `67a098ba`, lần cuối | **đúng 88,4%, có báo 4,5%, sai mà không báo 2,4%, không gắn xã 4,8%** |
| 24/12/2026 | Địa chỉ có tên thôn, tỉnh giữ riêng, mở một lần sau khi chốt quy tắc và bán kính | `a4aba093` | **điểm thôn cách nhà 424 m, tâm xã 1.625 m; gần hơn ở 88% số thôn** |
| 24/12/2026 | Thứ tự tìm, tỉnh giữ riêng, mở sau khi chốt công thức | `e5fb4ffd` | **tên xã mới 6,6 so với 20,4 km²; tên xã cũ 2,6 so với 4,0 km²; tên thôn không hơn vòng tròn, đã bỏ** |
| 24/12/2026 | Thứ tự tìm, chạy lại để in thêm một dòng; công thức không đổi | `d19702b9` | các số như trên |

Trước khi chọn quy tắc cho thôn, số gộp của cả nước (2.080 lượt nêu thôn, chưa tách tên và số) đã được xem một lần, nên nhóm giữ
riêng của phép đo này cũng không hoàn toàn "chưa thấy".

Sau khi xem năm câu hỏng của lần chạy đầu để sửa, danh sách tên cũ **không còn là dữ liệu giữ riêng** cho các bản sau. Con số báo
cáo là 95,8%, đo trước khi sửa; các số sau đó chỉ dùng để chống hồi quy.

## Kết quả

**Danh sách tên cũ, lần chạy đầu** [Đã đo: 23/12/2026, 120 câu, sha256 `9f94df7b…6fcc`, vietnamadminunits 1.0.4, chưa có người rà thứ hai]

| Kiểu gõ | Số câu | Đúng xã | Sai xã | Không gắn xã |
|---|---|---|---|---|
| Có dấu | 45 | 44 | 0 | 1 |
| Không dấu | 35 | 33 | 1 | 1 |
| Viết tắt | 20 | 18 | 0 | 2 |
| Tên trơn | 20 | 20 | 0 | 0 |
| **Tổng** | **120** | **115 (95,8%)** | **1** | **4** |

Khoảng tin cậy Wilson 95% của tỉ lệ đúng: 90,6% tới 98,2%. Mốc 95% của SC-001 nằm trong khoảng này, nên với 120 câu chưa thể nói
chắc là tỉ lệ thật vượt 95%. Bốn câu không gắn xã đều gõ tên Ê Đê liền chữ hay thiếu dấu nháy ("Cư Mgar", "Eakar"). Câu sai gọi
Buôn Ma Thuột là "Ban Me Thuot". `geo/spelling.py` sửa cả hai loại cho mọi tên trong tỉnh; danh sách nay đúng 120/120, con số này chỉ
để chống hồi quy.

**Địa chỉ thật, các tỉnh giữ riêng** [Đã đo: 24/12/2026, `67a098ba`, 25.005 địa chỉ, 2.672 tên đơn vị, mỗi tên tính một lần]

| | Trước khi sửa (`144e7d9c`) | Bản cuối | Khoảng tin cậy 95% | Gõ không dấu |
|---|---|---|---|---|
| Đúng xã | 87,1% | 88,4% | 87,2–89,6% | 88,3% |
| Trả một phần của xã bị chia, câu báo có nêu xã đúng | 0 | 4,5% | 3,7–5,3% | 4,4% |
| **Sai xã mà không báo** | **10,2%** | **2,4%** | 1,8–3,0% | 3,6% |
| Không gắn xã, chờ hỏi lại | 2,7% | 4,8% | 4,0–5,6% | 3,7% |

Phần lợi chính không nằm ở tỉ lệ đúng mà ở chỗ sai trong im lặng giảm hơn bốn lần: khi chưa chắc, hệ thống nói ra để người trực
hỏi. Trước lần đo cuối này nhóm giữ riêng đã bị mở ba lần (bảng trên), nên nó không còn hoàn toàn "chưa thấy".

**Địa chỉ thật, tỉnh phát triển**: bảng ở F08 `research.md` R-10. Đây là số thăm dò, không phải kết quả giữ riêng.

**Tên thôn, các tỉnh giữ riêng** [Đã đo: 24/12/2026, `a4aba093`, 400 địa chỉ, 72 thôn có tên, mỗi thôn tính một lần]

| | Điểm thôn | Tâm xã |
|---|---|---|
| Cách nhà, trung vị | **424 m** | 1.625 m |
| Cách nhà, p90 | 1.014 m | 5.450 m |
| Nhà nằm trong vòng 2.000 m | 96% số thôn | không đo |

Điểm thôn gần nhà hơn ở 88% số thôn (Wilson 95%: 78% tới 93%). Thôn chỉ có số không được dùng: ở tỉnh phát triển, điểm của chúng chỉ
gần hơn ở 46% số thôn (123 thôn). Nhóm giữ riêng chỉ có 5 thôn đánh số, cả 5 đều gần hơn, nhưng quá ít để kết luận.

**Tìm ở đâu trước, các tỉnh giữ riêng** [Đã đo: 24/12/2026, `e5fb4ffd`, xã bán kính trên 3 km, mỗi tên tính một lần]

| | Tên xã mới (218 tên) | Tên xã cũ (643 tên) |
|---|---|---|
| Tìm từ tâm xã ra ngoài tới khi gặp nhà, trung vị (p90) | 20,4 km² (56,8) | 4,0 km² (19,4) |
| Tìm theo số nhà, trung vị (p90) | **6,6 km²** (30,1) | **2,6 km²** (16,5) |
| Tìm ít hơn ở | 72% số tên | 57% số tên |
| Phần tìm trước | 3,7 km², chứa 39% nhà | 2,1 km², chứa 46% nhà |
| Cả phần tìm tiếp | 11,9 km², chứa 68% nhà | 9,0 km², chứa 71% nhà |

Công thức nhắm 50% và 90%, ở tỉnh phát triển đạt 48–52% và 84–86%, ở tỉnh giữ riêng thấp hơn hẳn. Một lý do là ở đó 22% tới 23% địa chỉ nằm ở ô không có công trình nào trên ảnh, so với 7% tới 10% ở tỉnh phát triển. Vì vậy giao diện chỉ được nói "khoảng
3 trong 10 nhà nằm ngoài", không được gọi các phần này là xác suất.

## Giới hạn

- Danh sách tên cũ là câu tổng hợp. Cách viết là mới, nhưng tên xã thì không: danh bạ của bộ giải có đủ các tên này. Không câu nào
  chứa nguyên một biến thể của `data/reference/admin_aliases.csv`.
- Địa chỉ trên bản đồ do người vẽ ghi lúc bình thường, không phải tin nhắn lúc nguy cấp.
- Các tập này đo tên xã và tên thôn. Phần "tìm ở đâu trước" đo diện tích phải đi qua, không đo thời gian.
- Bộ đếm công trình của phần "tìm ở đâu trước" chỉ có 26 ô bản đồ; xã nằm ngoài thì bị bỏ qua. Trong 102 xã của Đắk Lắk chỉ 23 xã có
  mọi ô có nhà nằm trong 26 ô bản đồ đó, nên số đo nói rất ít về chính tỉnh hoạt động.
- Địa chỉ và điểm thôn cùng do người vẽ OpenStreetMap ghi, nên có thể khớp nhau hơn ngoài đời.
