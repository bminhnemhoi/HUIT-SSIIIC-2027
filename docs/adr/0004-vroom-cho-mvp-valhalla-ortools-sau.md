# ADR-0004: VROOM cho MVP; Valhalla và OR-Tools sau

- **Trạng thái:** Chấp nhận; có ghi chú triển khai ngày 16/12/2026 (F14 T044), chờ Vai A duyệt
- **Ngày:** 2026-12-09
- **Người quyết định:** Backend/điều phối; Frontend/bản đồ
- **Liên quan:** hiến pháp nguyên tắc IV, VII, IX; ADR-0003; đề án mục 5.6; báo cáo mục 7.4, 10.1

## Bối cảnh và vấn đề

Sau khi người trực duyệt ưu tiên, hệ thống phải đề xuất đội nào đi sự vụ nào, theo tuyến nào, có tính
mức ưu tiên, kỹ năng (ca nô, y tế), sức chứa và đường bị ngập. ADR-0003 quy định solver quyết, LLM chỉ dịch
chỉ thị và giải thích. Câu hỏi: solver và bộ định tuyến nào cho GĐ0 (ba ngày, chạy OFFLINE trên laptop) và
cho GĐ1 trở đi?

## Yếu tố quyết định

- Đề xuất cho tối đa 200 sự vụ và 50 đội trong ≤ 10 giây `[Mục tiêu]`.
- Hỗ trợ ưu tiên, kỹ năng, sức chứa, cửa sổ thời gian.
- Tránh đa giác ngập tùy ý (không chỉ loại đường định nghĩa lúc tiền xử lý).
- Chạy cục bộ, không cần dịch vụ đám mây; giấy phép dễ dãi.
- Có phương án cắt giảm nếu trễ.

## Các phương án đã xem xét

1. **LLM gợi ý đội** từ danh sách.
2. **Luật "đội gần nhất còn chỗ"** trên tuyến tính sẵn.
3. **VROOM qua pyvroom** trên ma trận thời gian OSRM tính sẵn.
4. **OR-Tools** ngay từ đầu.
5. **Bộ định tuyến tránh đa giác**: Valhalla `exclude_polygons`; GraphHopper `areas` trong custom model;
   openrouteservice `avoid_polygons`.

## Quyết định

- **GĐ0:** VROOM (pyvroom) trong `cuunan.dispatch`, `priority` = U (0–100), `skills`, `capacity`,
  `time_windows`, trên ma trận thời gian OSRM **tính sẵn** cho khu vực kịch bản, lưu trong `data/`. Tuyến
  tránh ngập của kịch bản được tính sẵn; hình học được kiểm bằng phép giao với đa giác ngập. Phương án cắt
  giảm định sẵn: luật "đội gần nhất còn chỗ" (phương án 2). Kết quả là `DispatchPlan` ở `DE_XUAT` và luôn qua
  `interrupt()`.
- **GĐ1:** Valhalla với `exclude_polygons` sinh ma trận và tuyến tránh ngập; VROOM giữ vai trò phân công với
  kỹ năng và sức chứa. Ca nô tính bằng đường chim bay hoặc lưới H3, không theo đồ thị đường bộ.
- **GĐ2+:** OR-Tools khi cần ràng buộc tùy biến (công bằng liên xã; tái tối ưu mà giữ lệnh đã giao); mục tiêu
  rủi ro đuôi (CVaR) và tái tối ưu cuốn chiếu ở nhánh nghiên cứu.
- **Không dùng** openrouteservice vì giấy phép GPL-3.0 (ADR-0007). GraphHopper (Apache-2.0) là phương án dự
  phòng cho Valhalla.

## Hệ quả

**Tích cực**

- Solver nhanh, tất định với cùng đầu vào, có sẵn các ràng buộc cần cho MVP.
- Không cần dịch vụ định tuyến chạy trong lúc demo GĐ0; mọi thứ cục bộ.
- Đường nâng cấp rõ: đổi nguồn ma trận (OSRM → Valhalla) mà không đổi mô hình phân công.

**Tiêu cực và rủi ro**

- OSRM chỉ loại được lớp đường định nghĩa lúc tiền xử lý, không loại được đa giác ngập tùy ý; GĐ0 phải tính
  sẵn tuyến cho kịch bản, nên tuyến chưa phản ứng với đa giác mới.
- `exclude_polygons` của Valhalla mới được xác nhận qua mã nguồn, chưa đối chiếu tài liệu; phải thử sớm ở GĐ1.
- Chưa có số đo độ phủ OSM cho đường bộ Việt Nam; demo chỉ dùng khu vực đã kiểm bằng mắt và trình bày thời
  gian di chuyển là ước tính.

## Xác nhận tuân thủ

- Kiểm thử: khi thiếu đội, mọi P1 được giao trước P2, P3; sự vụ không có đội nằm trong `unassigned`.
- Kiểm thử: tuyến trả về không giao với đa giác ngập của phiên bản `closures_snapshot`.
- Kiểm thử: không `Assignment` nào rời hệ thống khi chưa có `approver_id` (I1).
- GĐ1: báo cáo p95 thời gian tiếp cận so với luật "đội gần nhất".

## Ưu và nhược điểm của các phương án

| Phương án | Ưu | Nhược |
|---|---|---|
| 1. LLM gợi ý | Dễ nói chuyện | Bỏ sót ràng buộc; không tối ưu; trái ADR-0003 |
| 2. Đội gần nhất | Đơn giản, chạy chắc | Không tối ưu toàn cục; bỏ qua kỹ năng và sức chứa |
| 3. VROOM | Nhanh; ưu tiên, kỹ năng, sức chứa, cửa sổ thời gian; BSD-2 | Cần ma trận thời gian từ nguồn khác |
| 4. OR-Tools | Ràng buộc tùy biến mạnh; Apache-2.0 | Tốn công mô hình hóa hơn cho MVP |
| 5a. Valhalla | `exclude_polygons` khi gửi yêu cầu; MIT | Cần dựng đồ thị tỉnh; tài liệu chưa đối chiếu |
| 5b. GraphHopper | `areas` trong custom model; Apache-2.0 | Thêm một thành phần Java |
| 5c. openrouteservice | Có `avoid_polygons` | GPL-3.0, bị cấm trong sản phẩm |

## Ghi chú triển khai (16/12/2026, F14 T044, Vai A duyệt ngày 19/12/2026)

Phần "Quyết định" ở trên là ý định ngày 09/12. Mã đã đi khác ở ba điểm sau; ghi lại để lời trình bày không nói quá
những gì hệ thống làm.

1. **Ưu tiên theo bậc, không theo tổng điểm.** VROOM tối đa hóa TỔNG `priority` của các việc được giao, nên nếu giải
   chung một lần với `priority = U` thì hai P2 (U khoảng 60) thắng một P1 (100). Bộ giải vì vậy giải theo TẦNG:
   tầng P1 với mọi đội rảnh, rồi tầng P2 với phần còn lại của từng đội (điểm xuất phát, sức chứa, số việc và giờ
   rảnh nối tiếp từ tầng trên). `priority = U` chỉ còn có nghĩa TRONG một tầng. Thêm hay bớt P2 không bao giờ đổi
   việc P1 nào được giao, đội nào, hay ETA của nó (`backend/src/cuunan/dispatch/solver.py`, docstring đầu tệp;
   kiểm thử `test_dispatch.py::test_many_p2_never_outweigh_one_p1`,
   `test_p1_outcome_never_depends_on_which_p2_are_waiting`).
2. **GĐ0 không có ma trận OSRM tính sẵn và không có tuyến tránh ngập tính sẵn.** Thời gian di chuyển của GĐ0 là
   ước lượng: khoảng cách đường chim bay × 1,4 ÷ tốc độ giả định theo phương tiện, và phương án ghi đúng điều đó
   (`closures_snapshot = "uoc-luong-duong-chim-bay-x1.4 (chua co OSRM/vung ngap)"`, F23 T002 khóa câu chữ này).
   GĐ1 của F14 thêm trường `travel_time_source` và bảng thời gian theo đường tùy chọn (`dispatch/matrix.py`,
   nhãn `bang-theo-duong:<phiên bản>`, điểm ngoài bảng quay về ước lượng và nhãn nói rõ). Chưa có bảng thật của
   Đắk Lắk; phương án S1 vẫn dùng ước lượng.
3. **Tránh vùng ngập ở GĐ1 (F23) là bản gọn.** Cổng `geo/routing.Router` có bộ giả lập dạng lưới cho kiểm thử; bộ nối
   Valhalla (F23 T013) chưa có. Khi có bộ định tuyến, mỗi chặng căn cứ → sự vụ của đội đường bộ được định tuyến ngoài
   khóa kho và kiểm lại bằng phép giao với lớp chặn; mỗi đội đường bộ nhận một điểm mỗi phương án vì chặng nối tiếp
   chưa được định tuyến; ca nô giữ ước lượng, gồm hệ số 1,4 (Vai A quyết giữ ngày 31/12/2026); lớp chặn được ghi bằng
   `closures_snapshot = <layer_id>@<băm>`. Kỹ năng và phương tiện đi vào VROOM bằng `skills` theo bảng ánh xạ
   `data/reference/dispatch_skills.json` khi bảng đã được Vai A duyệt (F14 T025, T026).

Bổ sung ngày 24/12/2026, chưa có người duyệt: VROOM chỉ còn cho phương án khởi đầu của mỗi tầng. Phương án cuối do bước
sửa ở `backend/src/cuunan/dispatch/arrival.py` quyết, theo danh sách mục tiêu có thứ tự ở
`specs/014-dispatch-proposal/research.md` quyết định 6: ít sự vụ bị bỏ lại trước, giờ tới sớm sau.

## Bổ sung ngày 31/12/2026 (F23 T039), chờ Vai A duyệt

- Tuyến tránh ngập tính sẵn mà phần "Quyết định" hẹn cho GĐ0 đã dời sang GĐ1. Bộ tìm đường của GĐ1 không phải Valhalla mà là mã
  chạy trong máy chủ trên mạng đường OpenStreetMap dựng sẵn; lý do và số đo ở [ADR-0010](0010-bo-dinh-tuyen-trong-tien-trinh.md).
- `exclude_polygons` của Valhalla **chưa được thử với dịch vụ thật** (F23 T004, T013 chưa làm). Mọi số đo tránh vùng ngập hiện có là
  của bộ tìm đường ADR-0010.
- Mặc định `CUUNAN_ROUTER=none`: thời gian đội xe ở S1 đọc từ bảng tính sẵn theo đường, nơi khác là đường chim bay × 1,4; cả hai
  chưa tránh vùng ngập và màn hình nói rõ điều đó.
- Ca nô tính theo đường chim bay. Hệ số 1,4 giữ cho ca nô theo quyết định của Vai A ngày 31/12/2026 (F23 T020): ca nô cũng phải
  vòng qua nhà, cây và chỗ nước xiết.

## Bằng chứng và tham khảo

- [VROOM API.md](https://github.com/VROOM-Project/vroom/blob/master/docs/API.md);
  [VROOM-Project/vroom](https://github.com/VROOM-Project/vroom) (BSD-2);
  [pyvroom](https://github.com/VROOM-Project/pyvroom).
- [google/or-tools](https://github.com/google/or-tools) (Apache-2.0).
- [OSRM http.md](https://github.com/Project-OSRM/osrm-backend/blob/master/docs/http.md): chỉ loại được lớp
  đường định nghĩa lúc tiền xử lý.
- [Valhalla loki/worker.cc](https://github.com/valhalla/valhalla/blob/master/src/loki/worker.cc):
  `exclude_polygons`.
- [GraphHopper custom models](https://github.com/graphhopper/graphhopper/blob/master/docs/core/custom-models.md).
- [openrouteservice](https://github.com/GIScience/openrouteservice) (GPL-3.0).
- [uber/h3](https://github.com/uber/h3) (Apache-2.0).
- VRPCoder: chỉ kiểm giá trị hàm mục tiêu sẽ bỏ sót ràng buộc sai —
  [arXiv:2606.04816](https://arxiv.org/abs/2606.04816).
- Độ phủ đường OSM toàn cầu khoảng 83% [S] —
  [OSM Wiki](https://wiki.openstreetmap.org/wiki/Global_OSM_Road_Network_Coverage).
