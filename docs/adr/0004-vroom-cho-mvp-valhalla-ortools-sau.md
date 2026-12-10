# ADR-0004: VROOM cho MVP; Valhalla và OR-Tools sau

- **Trạng thái:** Chấp nhận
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
