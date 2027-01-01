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

## Quyết định 6 — Mục tiêu theo giờ tới nơi, phương án tất định (FR-002, SC-002; F23 T044)

Mục này viết ngày 24/12/2026, trước khi có mã và trước mọi số đo của cách mới. Commit chứa mục này cũng chứa bộ kịch bản
đo `eval/routing/kich-ban-gio-toi.yaml` và đứng trước commit chứa mã. Điều gì đổi sau đó thì ghi ở "Nhật ký" cuối mục.

**Vấn đề đã thấy** (F23 `research.md` mục R13, `eval/routing/BAO-CAO.md`):

- VROOM cho tổng thời gian đi đường nhỏ nhất. Người chờ thì cần đội tới sớm. Trên 40 kịch bản tổng hợp, thời gian tới nơi
  trung bình có trần của P1 là 32,3 phút với bộ giải và 33,0 phút với luật "đội gần nhất" trên cùng tuyến, nên bộ giải gần
  như không giúp gì cho P1. Ở 15 sự vụ, một đội không có lệnh nào tới được sớm hơn đội được giao.
- Cùng đầu vào, VROOM trả về một trong hai phương án có cùng tổng chi phí (F23 T044), trái FR-002.
- Xe dừng ở mép nước được tính như đã tới nơi, nên xe được giao P1 mà nó không tới được, còn ca nô đi P2 (kịch bản T07).
- Trong một chuyến nhiều điểm, P1 khẩn cấp nhất có thể bị ghé sau cùng.

**Quyết định: mục tiêu là một danh sách có thứ tự.** Giải P1 trước, giữ nguyên kết quả, rồi mới giải P2 trên phần còn lại của
mỗi đội. Trong mỗi bậc, so hai phương án theo từng dòng dưới đây, từ trên xuống; dòng dưới chỉ xét khi mọi dòng trên bằng nhau.

1. Số sự vụ không có lệnh nào: ít hơn thì tốt hơn.
2. Số sự vụ có lệnh nhưng lệnh không đưa đội tới tận nơi: xe chỉ tới mép nước, hoặc chính đội đó đã đi và báo không tiếp cận
   được.
3. Tổng U của các sự vụ ở dòng 1 và dòng 2. Phải để ai lại thì để người ít khẩn cấp hơn.
4. Số lệnh giao cho đội ngoài nhóm được ưu tiên (kỹ năng ưu tiên của AC-F14-14).
5. Số người chưa có chỗ trên chuyến đầu của đội chính.
6. Tổng của U nhân với thời gian tới nơi, tính bằng giây, trên mọi sự vụ có lệnh. Đây là dòng thay cho "tổng quãng đường".
7. Hòa ở mọi dòng trên thì chọn theo mã: xét sự vụ theo mã tăng dần, sự vụ được giao đội có mã nhỏ hơn thì đứng trước.

Dòng 7 làm cho hai phương án khác nhau không bao giờ bằng nhau, nên phương án tốt nhất chỉ có một.

**Vì sao xếp như vậy.**

- Dòng 1 đứng đầu vì SC-001 đòi số P1 có đội bằng số tối đa giao được. Phương án đã cân nhắc: gộp dòng 1 và 2 thành "số sự vụ
  không ai tới tận nơi". Cách đó có lúc bỏ hẳn một P1 đang có xe tới mép nước để cứu một P1 khác, trái chữ của SC-001. Hai
  cách chỉ khác nhau khi chỗ trên ca nô không đủ.
- Dòng 2 sửa ca T07: ca nô đi P1 trong vùng ngập, xe đi P2. Không có ca nô nào tới được thì xe vẫn đi tới mép.
- Dòng 4 và 5 đứng trên thời gian vì kỹ năng ưu tiên và sức chứa đang được bộ giải coi là điều kiện, không phải thứ đổi lấy
  vài phút.
- U là trọng số của dòng 6 vì ADR-0004 đã chọn U làm độ ưu tiên trong bậc. Không thêm hệ số nào phải chỉnh theo số đo.
- "Giờ tới muộn nhất" không vào danh sách. Dòng 6 tính bằng giây nhân U nên gần như không bao giờ hòa, và dòng sau nó không
  có dịp quyết. Giờ tới muộn vẫn được đo và báo (p95).
- Độ tin cậy không có trong dòng nào (FR-003).

**Điều giữ nguyên.** P1 trước P2 tuyệt đối; kết quả của P1 không đọc P2 nào. Sức chứa: một đội chỉ nhận thêm sự vụ khi còn đủ
chỗ; sự vụ đông hơn chỗ còn lại chỉ giao cho đội chưa có việc, là việc duy nhất của đội đó, kèm cảnh báo. Tối đa 3 điểm một
đội, đội đường bộ có tuyến tránh ngập 1 điểm. Kỹ năng bắt buộc, tầm với, vùng chặn, cách chọn đội hỗ trợ sau các lệnh chính.

**Một chỗ hở được sửa theo cùng thứ tự.** Khi một P1 còn thiếu chỗ, hiện nay mọi P2 đông hơn đội rảnh đều phải chờ, dù có đội
không giúp được P1 đó đang ngồi không. Cách mới: giao P2 vừa chỗ, chọn đội hỗ trợ cho P1, rồi đội nào vẫn rảnh mới nhận P2 đông
người. Đội hỗ trợ của P1 vì thế không đổi.

**Một chỗ hở để lại cho người quyết.** Một P1 đông hơn chỗ còn lại của mọi đội, trong khi một đội đã nhận P1 khác còn vài chỗ
trống: P1 đó nằm ở "thiếu đội" và các chỗ trống có thể chở một P2. Ghé đón một phần số người thì đổi luật sức chứa và làm mất
cảnh báo "P1 không đủ đội", nên không tự làm ở đây.

**Cách giải.**

- VROOM vẫn cho phương án khởi đầu của từng bậc; VROOM hỏng thì luật "đội gần nhất" cho phương án khởi đầu.
- Sau đó một bước tìm kiếm cục bộ (`backend/src/cuunan/dispatch/arrival.py`) sửa phương án: chuyển một sự vụ sang đội khác, đổi
  chỗ hai sự vụ, hoặc một chuỗi đổi chỗ qua vài đội. Thử theo thứ tự mã cố định, chỉ nhận bước làm phương án tốt hơn theo danh
  sách trên, dừng khi không còn bước nào. Không số ngẫu nhiên, không đọc đồng hồ; giới hạn bằng số bước.
- Trong một chuyến, thử mọi thứ tự ghé (tối đa 6) và lấy thứ tự tốt nhất.
- Vì chỉ nhận bước tốt hơn, phương án cuối không bao giờ kém phương án khởi đầu theo danh sách trên.

**Tất định.** Phương án phải là hàm của đầu vào, kể cả khi thứ tự dòng đầu vào bị xáo. Các bước, dừng ở bước đầu tiên đủ:

1. Xếp đầu vào theo mã, VROOM chạy một luồng, bước sửa chạy tới khi hết bước tốt hơn. Kiểm bằng 40 lần giải trên R14, R22, R25,
   R28, R34, trên bài toán rút ngẫu nhiên, và trên cỡ 200 sự vụ.
2. Nếu còn lệch: thêm vào chi phí của VROOM một số lẻ nhỏ cố định theo cặp điểm, để không còn hai phương án bằng nhau.
3. Nếu vẫn lệch: VROOM không được ảnh hưởng tới phương án cuối; dùng phương án khởi đầu tự dựng.

**Thời gian.** Chọn mức tìm của VROOM và giới hạn bước sao cho 200 sự vụ, 50 đội dưới 10 giây và còn dư; 60 sự vụ, 15 đội
dưới 1 giây [Mục tiêu], đo bằng `tests/test_dispatch_perf.py`, mã cũ và mã mới lần lượt trong cùng một buổi.

**Nguồn.** Phiên này không có mạng nên không mở được bài báo nào. Các tên dưới đây viết theo trí nhớ, **chưa kiểm chứng**, không
được trích vào báo cáo trước khi có người mở nguồn:

- bài toán định tuyến có sức chứa với tổng giờ tới nhỏ nhất (cumulative capacitated VRP) và bài toán người thợ sửa (minimum
  latency, travelling repairman);
- mục tiêu "tổng giờ tới" và "giờ tới muộn nhất" trong định tuyến cứu trợ (nhóm Campbell, khoảng 2008);
- chuỗi đổi chỗ nhiều tuyến (cyclic transfer, Thompson và Psaraftis, khoảng 1993) và cách cắt nhánh "tổng lợi từng phần phải
  dương" của Lin–Kernighan;
- tối ưu theo danh sách mục tiêu có thứ tự (lexicographic optimization).

Tài liệu API của VROOM đã được đối chiếu ngày 11/12/2026, ghi ở đầu `backend/src/cuunan/dispatch/solver.py`.

### Cách đo, chốt trước khi có số

**Dữ liệu.** `eval/routing/kich-ban-gio-toi.yaml`: 60 kịch bản tổng hợp (phiên bản `duong-ngap-2`, hạt giống 2026122402), cùng cách
sinh, cùng mạng đường và thư viện vùng chặn với F23 (R13), khác hạt giống. Trong lúc làm chỉ dùng bộ cũ
`eval/routing/kich-ban-duong-ngap.yaml`. Bộ mới chạy **một lần**, sau khi mã đã chốt và đẩy lên; ra số nào báo số đó.

**So ba cách** trên cùng tuyến tránh ngập, đo bằng cùng thước của R13 (`cuunan.replay.routing_compare.measure`):

- *cũ*: bộ giải ở commit b6561bab. Vì bộ này không tất định, giải 5 lần và lấy trung bình của mỗi sự vụ;
- *mới*: bộ giải sau khi sửa, giải 5 lần để kiểm không đổi;
- *gần nhất*: luật đội gần nhất trên tuyến tránh ngập (cách B của R13).

**Số chính.** Trung bình thời gian tới tận nơi của P1, trần 240 phút cho sự vụ chưa tới tận nơi, mới trừ cũ. Sự vụ không đội
nào tới tận nơi được thì bỏ ra ở cả hai bên, như R13. Khoảng tin cậy 95%: lấy mẫu lại 2.000 lần theo kịch bản.

**Số đi kèm, luôn báo cùng số chính:** cùng phép đó cho P2 và cho mọi sự vụ; p95 có trần; số sự vụ tới tận nơi, chỉ tới mép
nước và chưa giao đội; số sự vụ tới chậm hơn quá 0,5 phút so với cách cũ, trong đó bao nhiêu P1; thời gian lập phương án; mới trừ
gần nhất.

**Cách đọc, chốt trước.** Chỉ nói "nhanh hơn" khi khoảng tin cậy của số chính nằm hẳn dưới 0. Giữ mục tiêu mới khi số P1 tới tận
nơi không giảm và số chính nhỏ hơn 0. Nếu không, nói thẳng là mục tiêu mới không giúp, và chỉ giữ phần tất định. P2 chậm đi
không làm bỏ mục tiêu mới, vì P1 đứng trước P2, nhưng phải được báo ở cùng chỗ với số chính.

**Không trả lời được.** Đường thật, tốc độ thật, người chỉ huy có theo phương án hay không. Đây là dữ liệu tổng hợp; hiệu quả
ngoài thực địa vẫn là [Mục tiêu].

### Nhật ký

Từ đây trở xuống viết sau khi đã chốt phần trên.

**24/12/2026, trước khi chạy bộ kịch bản mới** (mã ở commit cdeb59f9; mọi số dưới đây là dữ liệu tổng hợp):

- *Tất định, dừng ở bước 2 của danh sách trên.* Bước 1 chưa đủ: VROOM một luồng, giải mỗi bậc 150 lần trên bộ kịch bản cũ, vẫn
  trả hai phương án ở R14 (5 trên 150 lần) và R28 (2 trên 150). Thêm phần lẻ cố định vào chi phí (`solver._costs`) thì 101 bậc,
  mỗi bậc 40 lần, không bậc nào đổi; ở cỡ 200 sự vụ, 50 đội, hai cảnh, 40 lần mỗi bậc, cũng không đổi.
- *Bước sửa ít phụ thuộc phương án khởi đầu.* Thay VROOM bằng luật đội gần nhất hoặc bằng phương án rỗng thì 52 trên 53 kịch bản
  cũ vẫn ra cùng một phương án (khác ở R05). Ở cỡ 200 và 50 thì phương án khởi đầu có ảnh hưởng, nên vẫn cần phần lẻ phá hòa.
- *Thêm một kiểu đổi so với thiết kế:* một đội bỏ một sự vụ để nhận hai sự vụ đang chưa có đội. Thiếu nó thì có bài toán nhỏ dừng
  ở phương án bỏ nhiều người hơn. Bước sửa không bảo đảm tối ưu: trên bài toán rút ngẫu nhiên tối đa 6 sự vụ, 4 đội, 9 trên 300
  bài lệch phương án tối ưu tính bằng vét cạn.
- *Ba lỗi của chính cách mới, thấy khi kiểm và đã sửa, mỗi lỗi có kiểm thử:* phần lẻ làm VROOM từ chối bài toán 200 sự vụ vì tổng
  chi phí vượt 32 bit; phương án dự phòng giao một đội hai việc, trái luật của `DispatchPlan`; phần lẻ của P1 tính trên cả điểm của
  P2 nên thêm P2 làm đổi đội của P1 (1 trên 1.460 bài ngẫu nhiên, sau khi sửa là 0 trên 3.160).
- *P1 chờ người xem lại:* lần giải để giữ đội chỉ cần các P1, vì kết quả của P1 không phụ thuộc P2.
- *Cái giá khi quá tải.* P1 được chia ra nhiều đội hơn để tới sớm, nên còn ít đội cho P2. Trên tám cảnh 200 sự vụ, 50 đội, bộ giải
  mới giao tổng cộng 1.073 lệnh, bộ giải cũ 1.096; mọi P1 đều có đội ở cả hai. Đúng thứ tự mục tiêu ở trên, nhưng người chỉ huy
  cần biết.

**24/12/2026, bộ kịch bản mới, chạy một lần** (mã ở commit bf707681, báo cáo đầy đủ ở `eval/routing/BAO-CAO-GIO-TOI.md`, dữ liệu
tổng hợp, 60 kịch bản, 149 P1 và 225 P2 tính vào số đo):

- *Số chính:* thời gian tới nơi trung bình có trần của P1 là 27,5 phút, bộ giải cũ 30,3 phút: mới trừ cũ -2,8 phút, khoảng tin
  cậy 95% từ -5,5 tới -0,7. Khoảng này nằm hẳn dưới 0, và số P1 tới tận nơi là 149, bộ giải cũ 148. Theo cách đọc đã chốt thì giữ
  mục tiêu mới, và được nói "P1 được tới sớm hơn" trên dữ liệu tổng hợp này.
- *Một phần số chính đến từ một sự vụ* chuyển từ mép nước sang tới tận nơi. Chỉ tính 148 P1 tới tận nơi ở cả hai bộ giải: -1,9
  phút (-3,9 tới -0,4).
- *So với luật đội gần nhất:* P1 -1,8 phút (-5,0 tới -0,2); p95 của P1 gần như bằng nhau, +0,3 phút (-14,1 tới +6,8).
- *P2:* trung bình -2,0 phút (-5,6 tới +1,8), p95 +5,4 phút (-45,7 tới +45,0). Chưa đủ để nói P2 nhanh lên hay chậm đi.
- *Ca chậm hơn quá 0,5 phút:* 28 sự vụ, trong đó 3 P1 (chậm nhất 20,3 phút, G50/sv-6). 41 sự vụ sớm hơn, trong đó 8 P1. Hai ca P2
  xấu nhất: G50/sv-9 mất đội, G25/sv-3 từ 24,4 lên 194,3 phút, vì đội gần nó được giao cho P1.
- *Tất định:* giải 5 lần, bộ giải mới không đổi phương án ở kịch bản nào; bộ giải cũ đổi ở 1 trên 60.

Bộ kịch bản này đã được xem, nên không dùng làm bộ chưa xem cho lần chỉnh sau.

**24/12/2026, sau lần chạy trên, khi chạy các kiểm thử còn lại.** Bộ giải không đổi; hai điều được sửa hoặc làm rõ:

- *Nhật ký ghi một lần chặn hai lần.* Bài toán nay được chụp hai lần (trước khi giải và lúc lưu), mỗi lần đều hỏi POL-010. Lần chụp
  trước không ghi nhật ký nữa.
- *Chỗ hở "P1 đông hơn chỗ còn lại" có thật trong S1.* Một P1 sáu người chưa có đội, trong khi ca nô tám chỗ đang chở hai P1 (bảy
  người) nhận thêm một P2 một người. Số P1 có đội không đổi so với bộ giải cũ (19 trên 22). Kiểm thử
  `test_e2e_slice.py::test_gd0_slice_no_p1_stuck` trước đây chỉ xét kỹ năng nên coi ca này là lỗi; bộ giải cũ qua được là do may:
  trên 600 bài ngẫu nhiên, phép xét đó báo 61 bài với bộ giải cũ và 58 bài với bộ giải mới, còn số bài mà bỏ P2 ra thì P1 đi được là
  0 ở cả hai. Kiểm thử nay xét thêm số chỗ và số điểm, vẫn đỏ khi giải P2 trước P1. **Việc cho người quyết:** khi còn P1 thiếu
  đội, có để đội đang chở P1 khác nhận thêm P2 vào chỗ trống không? Để trống thì đội xong sớm hơn cho P1 đang chờ, đổi lại ít P2 được
  đi hơn.

**24/12/2026, sau khi một phiên khác rà lại độc lập** (mã ở commit e518028b). Thứ tự mục tiêu không đổi. Người rà viết lại phép tính
tối ưu theo danh sách ở trên bằng cách khác (quy hoạch động trên tập con, tính thẳng từ sự vụ và đội) rồi so trên bài toán rút
ngẫu nhiên; bản gọn của phép tính đó nay là `backend/tests/test_dispatch_optimum.py`.

- *P1 không có đội dù có phương án phục vụ được nó.* Bước sửa ở commit 8ee7fc87 dừng ở những phương án như vậy. Trên bài chưa dùng
  để chỉnh:

  | Bài toán | Bậc | Số bài | Bản cũ: P1 hay P2 bị bỏ sót (dòng 1) | Bản cũ: lệch dòng 2 tới 6 | Bản mới: dòng 1 | Bản mới: dòng 2 tới 6 |
  |---|---|---|---|---|---|---|
  | Hỗn hợp, tối đa 10 sự vụ, 6 đội | P1 | 2.799 | 22 | 15 | 0 | 0 |
  | Hỗn hợp | P2 | 1.614 và 1.615 | 2 | 4 | 0 | 0 |
  | Chật chỗ, tối đa 7 P1, 3 P2, 4 đội | P1 | 2.000 | 20 | 36 | 0 | 2 |
  | Chật chỗ | P2 | 1.177 và 1.168 | 0 | 0 | 0 | 0 |

  [Đã đo: 24/12/2026, dữ liệu tổng hợp. Hỗn hợp: `_problem` của `tests/test_dispatch_arrival.py`, hạt 10000 tới 12999. Chật chỗ: cùng
  kiểu với `_tight` của `tests/test_dispatch_optimum.py`, có thêm kỹ năng, 2.000 bài, sinh bằng script tạm của người rà, không nằm
  trong kho.] Bậc P2 chỉ chấm được khi không P1 nào thiếu chỗ. Hai bài lệch của bản mới: một bài để lại người có U cao hơn 5 điểm so với
  tối ưu (dòng 3), một bài có tổng U nhân giờ tới cao hơn 16% (dòng 6).

  Ở cỡ 22 P1, 8 đội thì không tính được tối ưu; so với phương án tốt nhất đã thấy trên 30 bài chật chỗ, bản cũ để sót thêm 20 P1,
  bản mới 2. Sửa bằng ba việc: chuỗi dài hơn (`CHAIN` từ hai lên ba lần thế chỗ, chuỗi ngắn trước), dành hẳn một đội cho sự vụ chưa ai
  tới rồi sửa phần còn lại (`rescue`), và làm lại một lần từ phương án rỗng khi vẫn còn sự vụ chưa ai tới. Vẫn là tìm kiếm cục bộ:
  cỡ lớn không bảo đảm tối ưu.
- *Cái giá của trần, ở cỡ 200 sự vụ, 50 đội.* Trên bốn cảnh quá tải, mọi P1 đều có đội ở cả hai bản. So với bản cũ, số P2 phải
  chờ lệch từ -2 tới +1, tổng U của họ lệch từ -2% tới +3%, và tổng U nhân giờ tới của P1 lệch không quá 0,5%. `rescue` chỉ được
  dùng bốn phần năm phần việc, vì một bản nháp để nó dùng hết làm P2 ở vài cảnh tới muộn hơn khoảng 20%.
- *Không có trần thời gian thật.* Giới hạn theo số bước không chặn được số nhóm phải tính giá: 200 P1 đều trong tầm với của 50 đội
  mất tới 45,5 giây. Nay giới hạn theo số nhóm được tính giá (`MAX_WORK`; bậc P2 một nửa), không đọc đồng hồ, và hết phần việc thì
  vẫn giao mọi sự vụ còn đội nhận được. VROOM chạy ở mức 0. Số đo ở `plan.md`.
- *Một P1 chờ người xem lại giữ hai đội* khi có hai phương án mở cùng lúc: nay phương án sau dùng lại đội đã giữ.
- *Tuyến tới chỗ cũ.* Người trực sửa vị trí sự vụ trong lúc bộ định tuyến đang trả lời thì lệnh mang thời gian và hình học của chỗ
  cũ. Nay tuyến đó bị bỏ, cặp đó dùng ước lượng và được đếm ở `fallback_pairs`.
- *Phép so ở `eval/arrival_compare.py` bất lợi cho bộ giải cũ ở một dòng:* bộ giải cũ luôn chạy trước nên lần gọi đầu gánh cả việc
  nạp thư viện. "Lâu nhất 329 mili giây" trong `eval/routing/BAO-CAO-GIO-TOI.md` vì vậy không dùng để so hai bộ giải. Lệnh đo đã
  sửa; các số phút trong báo cáo không bị ảnh hưởng.
- *Bộ 60 kịch bản không chạy lại.* Số ở `BAO-CAO-GIO-TOI.md` là của mã ở commit bf707681, không phải của mã hiện tại. Trên 53 kịch bản
  phát triển, bước sửa mới đổi phương án ở 1 kịch bản (R05): tổng phút của P1 không đổi, của P2 giảm 22,3 phút.

**31/12/2026, phương án không còn theo mã ngẫu nhiên:**

- *Hai lần phát lại cho hai phương án khác nhau.* Sự vụ được xếp theo mã, mà mã sinh ngẫu nhiên mỗi lần phát lại. Trên S1 (bộ quy
  tắc, `CUUNAN_ROUTER=none`), đổi mã 12 lần ra bốn phương án: cùng 18 lệnh, tổng giờ tới từ 2.486 tới 2.900 phút, lệnh chậm nhất từ
  347,8 tới 526,6 phút. Nay xếp theo giờ báo, rồi tọa độ, mã chỉ phá hòa cuối: 12 lần ra một phương án, 2.305 phút, chậm nhất
  296,9 phút. Một kịch bản không chứng minh thứ tự mới tốt hơn nói chung; điều được sửa là tính lặp lại.
- *Dừng sớm một, hai bước khi quá tải.* Ở cảnh 60 sự vụ, 15 đội, 3 tới 4 trên 40 hạt giống còn bước chuyển đơn làm phương án tốt hơn,
  với cả thứ tự cũ lẫn mới. Nay có bước cuối (`polish`) với phần việc riêng bằng một phần mười; cả bốn hạt giống đó đều hết.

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
