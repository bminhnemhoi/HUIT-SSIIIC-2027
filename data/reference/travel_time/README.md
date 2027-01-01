# Bảng thời gian đi theo đường cho S1

`travel_times.json`, phiên bản `s1-dak-lak-osm-2026-12-22`: số giây giữa mọi cặp trong 93 điểm, cho đội đi đường bộ và đội đi bộ (F14 T028).
Các điểm gồm căn cứ mọi đội trong `data/reference/teams.json`, mọi tọa độ trong nhãn của kịch bản S1, và tâm của 11 xã có trong nhãn
(cả tâm xã cũ): tin chỉ nêu tên xã được hệ thống đặt ở tâm xã chứ không ở tọa độ trong nhãn.
`backend/src/cuunan/dispatch/matrix.py` đọc bảng.

**Khi nào được dùng:** lúc không bật bộ tìm đường (`CUUNAN_ROUTER=none`). Có tuyến tránh ngập thì bảng bị bỏ qua, vì bảng
**chưa tránh vùng ngập**; phương án dùng bảng luôn ghi "chưa tránh vùng ngập". Bảng chỉ đúng với tọa độ có trong bảng (sai lệch tối
đa 50 m); điểm khác vẫn ước lượng, và nhãn nguồn đếm số điểm đó. Ca nô không có trong bảng vì không đi đường bộ. Kịch bản có thư mục
tham chiếu riêng (S3) không mượn bảng này.

`off_road_m` của mỗi điểm là số mét từ con đường xe chạy gần nhất tới điểm đó. Số giây đã gồm quãng này, tính như đi bộ. 23 trong 93
điểm cách đường hơn 500 m, xa nhất 4,4 km; lệnh của đội đi xe tới các điểm đó ghi "xe không vào tới nơi" trên màn Điều động.

## Nguồn và giấy phép

- Tính từ `data/reference/road_graph/dak-lak.npz`: OpenStreetMap, dữ liệu ngày 22/12/2026, **© OpenStreetMap contributors**, Open
  Database License (ODbL) 1.0. Bảng là dữ liệu dẫn xuất nên giữ ODbL.
- Căn cứ đội và tọa độ sự vụ là **dữ liệu tổng hợp** của đội. Tốc độ theo loại đường là **giả định** (xem README của mạng đường).

## Dựng lại

```bash
cd backend && uv run python ../data/tools/build_travel_times.py
```

Chạy lại mỗi khi đổi mạng đường, `teams.json`, nhãn S1 hoặc bảng tốc độ. Công cụ dừng và nêu tên cặp nếu có cặp không có đường.
`backend/tests/test_road_data.py` kiểm bảng phủ đủ điểm và khớp mạng đường.
