# Nghiên cứu (Phase 0): F14 — Đề xuất điều động và cổng phê duyệt

**Ngày**: 2026-12-10 | **Đối chiếu mã**: commit `f79e2cc` | **Plan**: [plan.md](./plan.md)

Mỗi quyết định ghi theo dạng Quyết định / Lý do / Phương án đã cân nhắc. Các con số chưa đo có nhãn `[Mục tiêu]`.
Người cài đặt PHẢI tra tài liệu hiện hành của pyvroom và LangGraph bằng context7 trước khi sửa mã (CLAUDE.md). Các
khẳng định về hàm mục tiêu của bộ giải dưới đây cần được kiểm lại như thế, và kiểm thử của T006 là phép thử cuối.

## Quyết định 1 — Thứ tự bậc P1 > P2 trong bộ giải (AC-F14-01, AC-F14-05, AC-F14-07)

**Quyết định**:
- **Điểm theo bậc.** Mọi P1 nhận điểm ưu tiên 100. Các P2 chia chung một ngân sách ≤ 99 theo U:
  `p_i = floor(99 · U_i / ΣU_P2)`. Tổng điểm của mọi tập P2 vì thế luôn nhỏ hơn điểm của một P1.
- **Kiểm lại sau khi giải.** Đếm số P1 được giao, rồi giải thêm một lần chỉ với các P1. Nếu lần giải đầy đủ giao ít P1
  hơn, dùng phương án hai pha: lấy lời giải chỉ-P1 rồi giải các P2 trên đội còn lại.
- **Dự phòng tham lam.** Luật tham lam (`_solve_greedy`) duyệt P1 trước P2; trong cùng bậc, U giảm dần.

**Lý do**:
- Mã hiện tại (`solver.py:46-48`) cho P2 điểm U tới 99. Bộ giải tối đa tổng điểm ưu tiên của các việc được phục vụ,
  nên hai P2 có U = 60 (tổng 120) thắng một P1 (100). Đó là điều tiêu chí 1 của danh mục cấm.
- Điểm ưu tiên của bộ giải là số nguyên trong khoảng 0–100. Vì vậy chỉ có thể tạo thứ tự bậc bằng ngân sách, không
  thể cho P1 một điểm "vô cùng".
- Bước kiểm lại là lưới an toàn khi ngữ nghĩa hàm mục tiêu đổi theo phiên bản, hay khi làm tròn cho ra ca biên.

**Phương án đã cân nhắc**:
- Giữ `priority = U` (đúng chữ của danh mục và ADR-0004) và chỉ nâng điểm P1. Bị loại: nhiều P2 vẫn cộng vượt.
- Luôn giải hai pha (P1 trước, rồi P2). Đơn giản và chắc chắn, nhưng bỏ cơ hội ghép một P1 với P2 gần đó trên cùng
  tuyến ca nô. Giữ làm phương án dự phòng trong bước kiểm lại.
- Mục tiêu từ vựng bằng OR-Tools. Bị loại cho GĐ0 và GĐ1 vì là phụ thuộc mới và cần thời gian kiểm; ADR-0004 để
  dành cho GĐ2+.

**Hệ quả**:
- Ở quy mô 200 sự vụ, nhiều P2 có điểm 0 hoặc 1, nên thứ tự U giữa các P2 gần như mất. Điều này chấp nhận được, vì
  an toàn chỉ cần thứ tự bậc. T043 đo lại ngày 24/12/2026: bộ giải nay giải theo từng bậc nên U không bị nén; trên bốn cảnh
  200 sự vụ, 50 đội, mọi P1 đều có đội, U trung bình của P2 được giao là 45,1 đến 48,2, của P2 thiếu đội là 28,2 đến 35,3.
- T044 ghi chú vào ADR-0004 rằng "priority = U" đã đổi thành "điểm theo bậc".

## Quyết định 2 — Chặn ngoài địa bàn và ngoài tầm với (AC-F14-06)

**Quyết định**:
- **Ngoài địa bàn.** Trước khi dựng bài toán, `eligible()` gạt sự vụ có tọa độ ngoài vùng hoạt động của F01. Vùng là
  `OperatingArea` của F01 (`geo/area.py`, có từ PR #46): hợp khung bao các huyện cũ của tỉnh trong
  `operating_provinces`, không biên đệm (D7 ở specs/README.md mục 8.1).
- **Ngoài tầm với.** Cặp đội–sự vụ có khoảng cách đường chim bay vượt `dispatch_max_km` (mặc định 80 km `[Mục tiêu]`)
  bị cấm. Nếu không đội nào còn hợp lệ, sự vụ nằm trong danh sách chưa có đội.
- **Mã lý do.** `NGOAI_DIA_BAN`, `NGOAI_TAM_VOI`, `THIEU_DOI`; GĐ1 thêm `THIEU_KY_NANG`.

**Lý do**:
- `Location` chỉ kiểm khung lãnh thổ Việt Nam (`models.py:47-48`), nên tọa độ Hà Nội lọt qua.
- Ngưỡng tầm với chặn được kể cả khi phần vùng hoạt động của F01 chưa gộp. Tính ngày 10/12 trên dữ liệu tổng hợp:
  - căn cứ đội gần Hà Nội nhất cách 916 km đường chim bay;
  - mọi tọa độ trong nhãn S1 cách mọi căn cứ đội ≤ 60,8 km;
  - căn cứ gần nhất của mỗi tọa độ S1 cách ≤ 16,8 km.
  Ngưỡng 80 km vì thế không chặn nhầm ca nào của S1.
- Hiến pháp nguyên tắc II: tọa độ ngoài địa bàn thì hỏi lại, không tự đoán. Sự vụ vẫn ở hàng chờ có cảnh báo; không
  bỏ tin.

**Phương án đã cân nhắc**:
- Chỉ dựa vào bước định vị (F08). Bị loại: tọa độ còn đến từ GPS thiết bị hoặc do người nhập tay.
- Chặn ngay ở validator `Location`. Đó là việc của F01; điều động vẫn cần lớp tầm với riêng cho đội xã.
- Đặt cấm cặp đội–sự vụ bằng ma trận thời gian "vô cùng". Bị loại vì khó đọc và không sinh được lý do.

## Quyết định 3 — Sức chứa: cảnh báo ở GĐ0, tách lệnh ở GĐ1 (AC-F14-10, AC-F14-15)

**Quyết định**:
- **GĐ0.**
  - Tải đưa vào bộ giải vẫn là `min(số người, sức chứa đội lớn nhất)`, để bài toán khả thi.
  - Đội lớn đã nhận việc khác mà còn đội nhỏ rảnh thì mỗi tầng giải thêm một lượt: đội chưa có việc nào nhận một sự vụ
    đông hơn sức chứa của nó, kèm cảnh báo, trước khi xét tầng dưới. Khi còn P1 đông hơn đội đã nhận nó thì P2 không
    có lượt này: đội rảnh để dành hỗ trợ P1 (GĐ1).
  - Lệnh ghi `people_total` (số người thật). Khi số đó vượt sức chứa của đội nhận lệnh, lệnh ghi thêm
    `capacity_warning`.
  - Giao diện hiện cảnh báo trước khi duyệt.
- **GĐ1.**
  - Sau khi mọi P1 đã có đội, sự vụ vượt sức chứa được tách thành các việc con, mỗi việc không vượt sức chứa.
  - Phần còn thiếu ghi vào lý do.
  - Cách tách do Vai A duyệt ngày 18/12/2026 (T027, "lệnh chính + đội hỗ trợ"):
    - Một lệnh chính chạy máy trạng thái: `assigned_team_id`, thẻ nhiệm vụ, nút Nhận và Đã an toàn của đội chính.
    - Đội thêm là đội hỗ trợ, nằm ở danh sách riêng `support_assignments`. Mỗi lệnh, chính hay hỗ trợ, ghi
      `people_carried`.
    - Đội hỗ trợ chỉ lấy từ đội rảnh chưa có lệnh nào trong phương án, phải được phép nhận sự vụ (tầm với, vùng ngập,
      kỹ năng), chưa từng báo không tới được sự vụ đó, và không nằm trong tầm với của một P1 còn thiếu đội.
    - Thứ tự xét: sự vụ theo bậc rồi U; đội theo thời gian tới sớm nhất. Dừng khi đủ chỗ hoặc hết đội. Còn thiếu thì
      lệnh chính ghi "còn thiếu N người: … người, K đội chở …".
    - Đội hỗ trợ được giữ khi phương án chờ duyệt, bận cùng lệnh chính, và rảnh lại khi lệnh chính kết thúc hoặc sự vụ
      về hàng chờ.
    - Đội hỗ trợ không bấm được nút tiến độ của lệnh chính. GĐ1 chưa có thẻ riêng cho đội hỗ trợ; thẻ của đội chính
      ghi các đội hỗ trợ và số người mỗi đội chở.
    - Đổi đội cho sự vụ đã tách bị từ chối ở GĐ1.

**Lý do**: cắt im lặng làm người chỉ huy tưởng một chuyến là đủ cho 60 người (AG8). Tách lệnh đụng tới thứ tự bậc và
nhật ký, nên không kịp kiểm kỹ trước giờ đóng băng mã.

**Phương án đã cân nhắc**:
- Để nguyên số người. Bị loại: bộ giải sẽ không giao được sự vụ, và P1 đông người thành "chưa có đội" dù có đội.
- Chia số người cho số đội ngay từ GĐ0. Bị loại: có thể lấy đội của P1 khác.

## Quyết định 4 — Khi nào đội rảnh lại (AC-F14-09)

**Quyết định**: `team_update` chỉ đặt đội về `SAN_SANG` khi không còn sự vụ nào có `assigned_team_id` là đội đó và ở
`ASSIGNED` hoặc `EN_ROUTE`. `plan_dispatch` cũng chỉ lấy đội `SAN_SANG`, như hiện có.

**Lý do**: bộ giải cho một đội tới 3 điểm dừng (`solver.py:90`), nhưng `center.py:751-752` trả đội về sẵn sàng ngay
sau việc đầu tiên.

**Phương án đã cân nhắc**: đặt `max_tasks=1`. Đơn giản, nhưng bỏ chuyến ghép các hộ gần nhau của ca nô; nếu T012 bị
cắt thì đây là phương án khẩn.

## Quyết định 5 — Nguồn thời gian di chuyển (AC-F14-12, AC-F14-16)

**Quyết định**:
- **GĐ0.**
  - Giữ ước lượng đường chim bay × 1,4 ÷ tốc độ phương tiện.
  - `closures_snapshot` vẫn mang ghi chú nguồn (`MATRIX_NOTE`), và ghi chú này đã vào nhật ký dưới khóa `matrix`.
  - Giao diện đổi nhãn thành "ước lượng theo đường chim bay, chưa tính đường ngập".
- **GĐ1.**
  - Thêm trường `travel_time_source` (tên nguồn và phiên bản).
  - Thêm bảng thời gian theo đường cho khu vực S1, dựng một lần ngoài sản phẩm bằng công cụ định tuyến mã mở trên dữ
    liệu đường mở, lưu ở `data/reference/travel_time/` cùng phiên bản và giấy phép dữ liệu.
  - Điểm thiếu trong bảng thì quay về ước lượng, có nhãn.
- **Ma trận thời gian trực tuyến cho đội đường bộ**: đang làm — nhánh feat/goong-geo. Chỉ chạy ở ONLINE, mặc định tắt,
  cần hợp đồng xử lý dữ liệu khi dùng dữ liệu thật. F14 chỉ đọc tên nguồn nó trả về.

**Lý do**:
- ADR-0004 mô tả "ma trận tính sẵn" cho GĐ0, nhưng mã chưa có. Nói thật trên giao diện rẻ hơn và an toàn hơn dựng
  vội một bảng chưa kiểm.
- Tránh đường ngập là việc của F23 ở GĐ1. `closures_snapshot` để dành cho phiên bản lớp ngập đó.

**Phương án đã cân nhắc**:
- Dựng bảng theo đường ngay ở GĐ0. Bị loại: không đủ giờ, chưa có dữ liệu đường đã cắt cho khu vực, và rủi ro làm hỏng
  demo.
- Gọi dịch vụ trực tuyến ở GĐ0. Bị loại: demo chạy OFFLINE (AG7), và phần đó đang làm ở nhánh khác.

## Câu hỏi mở (chỉ đội quyết được; mỗi câu có giả định mặc định)

1. Ai làm lệnh trả sự vụ từ `ESCALATED` về hàng chờ xã. Đã chốt khi tích hợp ngày 10/12: F01 làm thao tác và điểm
   cuối (F01 T036–T038), F13 làm nút "Trả về hàng chờ xã" và kiểm theo AC của mình (F13 T040–T042); F14 chỉ làm nút
   leo thang và xét lại sự vụ ở lần đề xuất kế tiếp. (Tên cảnh báo thiếu đội đã thống
   nhất: F01 và F03 cùng dùng `ALERT:P1_KHONG_DU_DOI`.)
2. Chuyển AC-F14-03 (đổi đội trước khi duyệt) sang GĐ1. Mặc định: chấp nhận, vì phạm vi GĐ0 của danh mục là "bộ giải và
   điểm dừng chờ duyệt", và nút duyệt từng lệnh đã có.
3. Ngưỡng tầm với `dispatch_max_km`. Mặc định: 80 km `[Mục tiêu]`, cấu hình được.
4. Bảng ánh xạ kỹ năng và bảng chuyển đúng nơi (115, 114, 113, UBND xã) cần Vai A duyệt. Mặc định: không dùng cho tới
   khi được duyệt. **Vai A duyệt cả hai bảng ngày 19/12/2026** (`approved_by` vai_a): bộ giải và thẻ chuyển giao dùng
   từ phiên bản `skills-2026.12.19` và `handover-2026.12.19`.
5. Sổ trạng thái hộ và hàng rà soát của issue #13 mục 6.1 (đang chờ quyết). Mặc định: không đưa vào phương án điều
   động, là hàng riêng.
6. Ma trận thời gian trực tuyến với dữ liệu thật cần hợp đồng xử lý dữ liệu. Mặc định: tắt; demo chỉ dùng dữ liệu tổng
   hợp.
