# ADR-0010: Tìm đường ngay trong máy chủ, trên mạng đường OpenStreetMap dựng sẵn

- **Trạng thái:** Đề xuất, chờ Vai A duyệt
- **Ngày:** 2026-12-31
- **Người quyết định:** Trưởng nhóm; Backend/điều phối; Frontend/bản đồ (chờ duyệt trong pull request)
- **Liên quan:** hiến pháp nguyên tắc IV, VII, IX; ADR-0004, ADR-0006, ADR-0007; F23 (T004, T005, T013), F14 T028

## Bối cảnh và vấn đề

F23 đã có đủ phần tránh vùng ngập: lớp chặn đường, cổng `Router`, bước kiểm lại mọi tuyến bằng phép giao, nhãn nguồn và đường
lùi về ước lượng. Chỉ thiếu bộ tìm đường thật. ADR-0004 chọn Valhalla cho giai đoạn này. Valhalla chạy thành một dịch vụ riêng
trong Docker, còn Chung kết 08/01/2027 chạy thẳng bằng `uv` và `pnpm` trên một laptop, không có Docker và không có mạng. Vì
vậy đến 30/12 phương án điều động vẫn dùng đường chim bay × 1,4, và một xe có thể được giao đi xuyên qua vùng ngập với lời
cảnh báo thay cho đường vòng.

Câu hỏi: lấy tuyến đường thật ở đâu khi chỉ có Python và một laptop?

## Yếu tố quyết định

- Chạy ngoại tuyến, không Docker, không dịch vụ thêm; bộ nhớ thêm dưới vài trăm MB.
- Tránh đa giác tùy ý lúc hỏi, vì người trực vẽ vùng chặn ngay trong ca trực.
- Đề xuất cho S1 vẫn dưới 10 giây `[Mục tiêu]`, kể cả khi vùng chặn vừa đổi.
- Cùng đầu vào thì cùng tuyến; thiếu dữ liệu thì nói rõ, không đoán.
- Không thêm phụ thuộc sản phẩm; dữ liệu và mã có giấy phép hợp ADR-0007.

## Các phương án đã xem xét

1. **Valhalla trong Docker** như ADR-0004.
2. **pyvalhalla**: gói Python có sẵn phần lõi Valhalla, không cần Docker.
3. **Bảng thời gian tính sẵn** cho kịch bản, không có bộ tìm đường lúc chạy.
4. **Tự tìm đường trong tiến trình**: Dijkstra trên mạng đường OpenStreetMap đã rút gọn, bằng `numpy` và `shapely` đã có.

## Quyết định

Chọn **phương án 4** cho Chung kết. Giữ chỗ cho Valhalla ở giai đoạn thí điểm.

- `backend/src/cuunan/geo/road_router.py` theo đúng cổng `cuunan.geo.routing.Router`; bật bằng `CUUNAN_ROUTER=local`. Giá trị mặc
  định trong mã vẫn là `none`.
- Mạng đường là tệp dựng một lần bằng `data/tools/build_road_graph.py`, lưu ở `data/reference/road_graph/`, giữ ODbL 1.0. Thêm một
  vùng là thêm một tệp.
- Một lần tìm từ căn cứ ra tới mọi nút, giữ lại cho các sự vụ sau. Vùng chặn cắt đường theo hình thật của từng đoạn.
- Điểm không nằm trên đường nối vào chỗ gần nhất còn tới được, chỉ khi chỗ đó không xa hơn con đường khô gần nhất quá 300 m và
  không quá 5 km. Làng có đường mà bị nước cô lập thì báo không tới được, không cho đội "đi bộ" sang từ bờ bên kia.
- Mọi tuyến vẫn qua bước kiểm lại của F23 (`ClosureLayer.crosses`): bộ tìm đường sai thì tuyến bị loại, không ai đi theo nó.
- Bảng `data/reference/travel_time/` (F14 T028) dựng từ chính mạng đường này, dùng khi không bật bộ tìm đường. Có cả hai thì tuyến
  tránh ngập được dùng, bảng bị bỏ qua. Từng lệnh ghi nguồn của riêng nó: tuyến tránh ngập, bảng lưu sẵn, hay ước lượng.

**Chưa bật cho Chung kết.** `infra/offline/demo.env` để `CUUNAN_ROUTER=none`, chờ Vai A quyết (xem số đo bên dưới).

Valhalla thay vào được qua cổng `Router` mà không đổi bộ giải. Nên chuyển khi có một trong các nhu cầu: cả nước thay cho hai
vùng; cấm rẽ, tải trọng và chiều cao; tốc độ theo giờ.

## Số đo trên S1 ngày 31/12/2026

Đường là dữ liệu thật; đội, tin và 10 vùng ngập là dữ liệu tổng hợp; tốc độ là giả định. Máy đang chạy việc khác lúc đo. Bốn dòng
đầu lấy từ `eval/road_estimate_compare.py` (3 căn cứ đội xe × 42 tọa độ trong nhãn = 126 cặp); các dòng sau từ những lần phát lại S1.

| Đo | Kết quả |
|---|---|
| Quãng đường thật chia đường chim bay | trung vị 1,4; phân vị 90 là 1,9. Hệ số 1,4 đang dùng là hợp lý |
| Thời gian: ước lượng cũ và theo đường | trung vị 105 và 84 phút. Ước lượng thấp hơn quá 30% ở 2/126 cặp, cao hơn quá 30% ở 53/126 |
| Nhà khô có tuyến ngắn nhất cắt vùng ngập | 10/12 cặp; cả 10 có đường vòng, dài thêm trung vị 18 phút |
| Nhà trong vùng ngập | 102/114 cặp tới được mép nước, 12 cặp không tới được |
| Một lần đề xuất (59 sự vụ) | 4,1 giây gồm cả nạp tệp; 1,0 giây khi không tìm đường |
| Hỏi lại toàn bộ tuyến khi vừa vẽ thêm một vùng chặn | 1,6–1,8 giây |
| Bộ nhớ và dung lượng tệp | thêm khoảng 260 MB; hai tệp 4,1 MB |
| P1 có đội trong phương án | **15, giảm từ 18**; P1 chưa có đội tăng từ 2 lên 5 |

P1 giảm **không phải vì đường**. Khi có tuyến tránh ngập, F23 chỉ cho mỗi đội xe nhận một điểm trong một phương án, vì chặng từ
sự vụ này sang sự vụ kia chưa được tìm đường. Bỏ thử giới hạn đó thì số P1 có đội trở lại 18. Nên làm trước khi bật: tìm đường cả cho
chặng nối tiếp (khoảng 0,35 giây mỗi điểm xuất phát thêm), hoặc Vai A chấp nhận mỗi lần đề xuất chỉ giao xe một điểm.

Khi chưa bật, bảng tính sẵn đã cho thời gian theo đường thật: phương án S1 vẫn giao đúng những việc đó cho đúng những đội đó, còn giờ
tới của bốn lệnh xe đổi từ 121–348 phút (ước lượng) thành 108–217 phút (theo đường). Thời gian này chưa tránh vùng ngập và màn hình
nói rõ điều đó.

## Hệ quả

**Tích cực**

- Có tuyến đường thật và đường vòng tránh ngập trên laptop, không thêm dịch vụ hay phụ thuộc nào.
- Cả bộ tìm đường là một tệp Python đọc được, kiểm bằng mạng vẽ tay và bằng dữ liệu thật.
- Người trực vẽ vùng chặn thì lần đề xuất sau tính lại ngay.

**Tiêu cực và rủi ro**

- Tốc độ theo loại đường là **giả định của đội**, chưa đo. Đổi bảng tốc độ là đổi giờ tới nơi và có thể đổi đội được chọn.
- Không biết cấm rẽ, tải trọng cầu, đường hẹp, cầu tràn hay đường hỏng mà chưa ai vẽ vùng chặn.
- OpenStreetMap thiếu đường ở vùng xa; quãng cuối không có đường được tính như đi bộ thẳng, có thể băng qua suối không có trong
  dữ liệu.
- Mã tự viết phải tự giữ. Phạm vi cố ý nhỏ: chỉ tìm đường ngắn nhất theo thời gian, không chỉ dẫn rẽ.
- Mỗi vùng phải dựng tệp riêng. Căn cứ ngoài vùng thì ước lượng như trước và nhãn nói rõ.

## Xác nhận tuân thủ

- `backend/tests/test_road_router.py`: tránh vùng chặn theo hình thật, một chiều, tốc độ, lỗi có kiểu, tất định.
- `backend/tests/test_local_router_wiring.py`: nhãn nguồn, `closures_snapshot`, `/health`, thiếu tệp thì ước lượng.
- `backend/tests/test_road_data.py`: tệp thật phủ mọi căn cứ và tọa độ trong nhãn S1, S3; tuyến của S1 không cắt vùng ngập.
- `eval/road_estimate_compare.py`: so ước lượng cũ với đường thật và đo tốc độ, chạy lại được.

## Ưu và nhược điểm của các phương án

| Phương án | Ưu | Nhược |
|---|---|---|
| 1. Valhalla trong Docker | Đầy đủ tính năng, nhanh, MIT | Cần Docker trên máy thi; chưa dựng thử; chưa đo bộ nhớ |
| 2. pyvalhalla | Không cần Docker | Thêm phụ thuộc nhị phân ngay trước ngày đóng băng mã; dữ liệu ô phải dựng và mang theo; đội chưa thử |
| 3. Chỉ bảng tính sẵn | Đơn giản nhất | Không tránh được vùng người trực vừa vẽ; chỉ đúng với tọa độ có trong bảng |
| 4. Tự tìm trong tiến trình | Không thêm gì để cài; tránh đa giác tùy ý; tất định | Tự giữ mã; ít tính năng; chậm hơn Valhalla |
