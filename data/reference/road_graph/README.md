# Mạng đường cho bộ tìm đường cục bộ

Dữ liệu cho `CUUNAN_ROUTER=local` (F23, ADR-0010): xe tìm đường tránh vùng ngập ngay trong máy chủ, không cần mạng hay dịch vụ
nào. Lúc chạy chỉ `backend/src/cuunan/geo/road_router.py` đọc các tệp này, ở lần hỏi đầu tiên.

| Tệp | Phiên bản | Vùng (nam, tây, bắc, đông) | Nút | Đoạn | Dung lượng |
|---|---|---|---:|---:|---:|
| `dak-lak.npz` | `dak-lak-osm-2026-12-22` | 12,1; 107,4; 13,75; 109,5: trọn 102 xã của tỉnh, cộng lề để đi vòng | 240.416 | 288.476 | 2,0 MB |
| `mien-trung.npz` | `mien-trung-osm-2026-12-22` | 14,6; 107,2; 16,8; 109,1: căn cứ đội và tọa độ trong nhãn của kịch bản S3 | 271.317 | 334.081 | 2,0 MB |

## Nguồn và giấy phép

- Nguồn: OpenStreetMap, bản trích Việt Nam của Geofabrik (`vietnam-latest.osm.pbf`), dữ liệu ngày 22/12/2026, md5
  `aedfc6eebffdb9898b0316e0687ae9bf`. Cùng bản với `data/reference/thon.csv`.
- Ghi công: **© OpenStreetMap contributors**, <https://www.openstreetmap.org/copyright>.
- Giấy phép: **Open Database License (ODbL) 1.0**, <https://opendatacommons.org/licenses/odbl/1-0/>. Hai tệp là cơ sở dữ liệu
  dẫn xuất nên giữ nguyên ODbL; phần mã của đội không theo giấy phép này. Tệp OpenStreetMap gốc không nằm trong repo.
- Mỗi tệp mang sẵn phiên bản, ngày dữ liệu, giấy phép và dòng ghi công trong trường `meta`. Phiên bản đó đi vào nhãn nguồn của
  từng phương án (`tranh-ngap:local:dak-lak-osm-2026-12-22`).

## Dựng lại

```bash
cd backend
uv run --with osmium python ../data/tools/build_road_graph.py <vietnam-latest.osm.pbf> --date 2026-12-22 --index <tệp tạm>
uv run python ../data/tools/build_travel_times.py        # bảng data/reference/travel_time đi theo mạng đường mới
```

Mất khoảng năm phút, cần khoảng 0,8 GB đĩa tạm. Công cụ không gọi mạng. Cùng đầu vào thì ra đúng những số đó. Thêm địa bàn: thêm
một hộp vào `REGIONS` trong công cụ. Tổng dung lượng phải dưới 5 MB (`backend/tests/test_road_data.py`).

Rút gọn: bỏ đường mà cả xe và người đi bộ đều không vào được, gộp các đoạn cùng loại nối tiếp nhau, bỏ điểm uốn lệch dưới 5 m,
làm tròn tọa độ tới khoảng 1 m, chỉ giữ phần mạng liền nhau lớn nhất (bỏ 1.017 km và 1.082 km đường rời).

## Giới hạn

- **Tốc độ là giả định của đội**, chưa có số đo; bảng ở `SPEED_KMH` trong `road_router.py` (quốc lộ 40 km/h, đường liên thôn 20 km/h,
  đường đất nhân 0,7). Quãng đường và tuyến là dữ liệu thật; thời gian thì chưa phải số đo.
- Không xét cấm rẽ, tải trọng và bề rộng cầu, cổng chắn. Không biết cầu tràn hay đường hỏng cho tới khi người trực vẽ vùng chặn.
- OpenStreetMap thiếu đường ở vùng xa. Quãng từ đường tới nhà được tính như đi bộ theo đường thẳng, dài nhất 5 km, và có thể băng
  qua suối mà dữ liệu không có. Trong 102 tâm xã của tỉnh, trung vị cách đường 124 m nhưng 5 tâm xã cách hơn 2 km, trong đó một
  tâm xã cách 8 km: dữ liệu không trả lời được, nên cặp đó ước lượng theo đường chim bay và có nhãn.
- `mien-trung.npz` không phủ trọn tỉnh nào. Căn cứ hoặc nơi cần cứu ở ngoài các vùng này thì cặp đó ước lượng như trước và
  nhãn nói rõ: thiếu dữ liệu không có nghĩa là không tới được.
