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

## Chạy

```bash
cd backend

# Danh sách tên cũ: không cần mạng, vài giây
uv run python -m cuunan.geo.evaluate            # thêm --json để lấy đủ nguồn gốc của con số

# Tập địa chỉ thật: tải hai tệp nguồn ở bảng dưới, rồi dựng (khoảng một phút)
uv run --with osmium --with shapely python ../eval/geo/build_real_addresses.py <pbf> <vnm_admin2.geojson> <ra.jsonl>
uv run python ../eval/geo/real_addresses.py <ra.jsonl> --group phat-trien --errors
uv run --with shapely python ../eval/geo/point_rules.py <ra.jsonl> <vnm_admin2.geojson>
```

## Nguồn

| Dữ liệu | Bản dùng | Giấy phép | Mã băm |
|---|---|---|---|
| OpenStreetMap Việt Nam, [Geofabrik](https://download.geofabrik.de/asia/vietnam.html) | 22/12/2026 | ODbL 1.0, © OpenStreetMap contributors | md5 `aedfc6eebffdb9898b0316e0687ae9bf` |
| Ranh giới xã [COD-AB](https://data.humdata.org/dataset/cod-ab-vnm), gốc Cục Đo đạc, Bản đồ và Thông tin địa lý Việt Nam | 18/02/2026 | CC BY-IGO 3.0 | sha256 `230c68304457bfe014000aae4d1cc3279e42c1ae3399a7362c899c4b4805eb98` (`vnm_admin2.geojson`) |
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

## Giới hạn

- Danh sách tên cũ là câu tổng hợp. Cách viết là mới, nhưng tên xã thì không: danh bạ của bộ giải có đủ các tên này. Không câu nào
  chứa nguyên một biến thể của `data/reference/admin_aliases.csv`.
- Địa chỉ trên bản đồ do người vẽ ghi lúc bình thường, không phải tin nhắn lúc nguy cấp.
- Hai tập này chỉ đo tên xã. Chúng không nói gì về việc tìm ra căn nhà.
