# F03 — Supervisor: đồ thị xử lý có điểm lưu trạng thái và điểm dừng chờ người duyệt

**Mã tính năng**: F03
**Mô-đun**: M2
**Giai đoạn**: GĐ0 + GĐ1
**Cỡ**: L
**Vai phụ trách**: Vai B (Backend và điều phối)
**Nhánh spec**: `spec/F03-supervisor-graph`
**Thư mục**: `specs/003-supervisor-graph/`
**Ngày tạo**: 10/12/2026
**Trạng thái**: Nháp
**Người soạn**: Hiếu Yuto (@yuutosolonely), chủ spec theo #13 mục 10; bản nháp do trợ lý AI soạn, PR #7
**Đầu vào**: `docs/FEATURES.md` mục 3, F03; hiến pháp `.specify/memory/constitution.md` (nguyên tắc III, V, VI); ADR-0001, ADR-0002, ADR-0005

## Tóm tắt

Mọi tin kêu cứu đi qua một chuỗi bước cố định do mã quyết định: chuẩn hóa, trích xuất, vị trí, gộp, bằng chứng, xếp mức; luồng điều động tách riêng và dừng chờ người chỉ huy duyệt trước khi có tác dụng phụ. Mỗi chuyển trạng thái có đúng một bản ghi nhật ký, đầu ra sai không bao giờ vào kho, và luồng đang chờ duyệt chạy tiếp đúng một lần sau khi khởi động lại. Đây là xương sống của lát cắt dọc 12/12 (GĐ0); hàng "Cần người xem" đầy đủ thuộc GĐ1.

## Clarifications

### Phiên 2026-12-10

Ba câu dưới đây là giả định mặc định chốt khi lập plan, theo chỉ định của Tiến ở #2 (làm plan ngay, chỗ spec cần sửa
thì sửa trong cùng PR). Tiến hoặc Minh đổi được bằng góp ý trên PR #7; đổi thì sửa research.md mục R1 và các việc liên
quan trong tasks.md.

- H: Rơi về bộ quy tắc hay chuyển "Cần người xem"? → Đ: Phương án C. GĐ0 giữ như mã hiện tại: mô hình lỗi hoặc đầu ra
  sai thì dùng bộ quy tắc, nhãn `rules`, lỗi ghi vào bản ghi trích xuất. GĐ1: thử lại tối đa 2 lần; vẫn sai thì dùng kết
  quả bộ quy tắc **và** đưa tin vào hàng "Cần người xem" kèm lý do và số lần đã thử. Sự vụ chưa là P1 chuyển `TRIAGED →
  REVIEW`; sự vụ P1 giữ chỗ ở hàng P1 kèm ghi chú. Căn cứ: F07 đã chốt phương án C theo câu hỏi này (spec F07 mục
  Clarifications, F07-T041); không bỏ sót ca nguy hiểm mà vẫn có người kiểm.
- H: Phạm vi lưu trữ bền cho 12/12? → Đ: 12/12 theo phương án C: không đổi mã trước giờ đóng băng; kiểm tiếp tục sau điểm
  dừng trong cùng tiến trình. GĐ1 theo phương án A: điểm lưu trạng thái của cả ba luồng và kho tin, sự vụ, phương án lưu
  vào thư mục trạng thái cục bộ, theo ADR-0005. Căn cứ: ADR-0005 đã chọn cách lưu cho demo và GĐ1, gồm cả điểm lưu
  trạng thái của đồ thị (gói đã có trong phụ thuộc); README của bộ spec mục 4.1 không có việc F03 trước giờ đóng băng.
- H: Hàng "Cần người xem" ở 12/12? → Đ: 12/12 dùng hàng duyệt đã có (sự vụ ở `REVIEW`, F13). Danh sách tin kèm lý do và
  số lần thử là GĐ1, đi cùng phần thử lại ở câu 1; lọc và chạy lại thuộc User Story 4.

## Kịch bản người dùng và kiểm thử (User Scenarios & Testing) *(bắt buộc)*

### User Story 1 — Mỗi tin vào đi qua chuỗi bước cố định và để lại dấu vết [GĐ0] (Ưu tiên story: Cao)

**Vai trò người dùng**: cán bộ trực bàn xã (`truc_xa`); người kiểm toán đọc nhật ký

Cán bộ trực bàn xã và người kiểm toán cần chắc rằng mọi tin đều đi đúng một đường, theo đúng thứ tự, và mỗi lần sự vụ đổi trạng thái đều có ghi chép. Không có bước nào do mô hình ngôn ngữ tự chọn.

**Vì sao ưu tiên này**: Đây là xương sống của lát cắt dọc 12/12 và là nguyên tắc III của hiến pháp. Mọi tính năng khác (gộp trùng, xếp mức, điều động, báo cáo) chạy trên đường này.

**Kiểm thử độc lập**: Phát một tin hợp lệ từ trình phát lại, đọc lại các trạng thái sự vụ đã đi qua và số bản ghi nhật ký tương ứng. Không cần giao diện.

**Kịch bản chấp nhận**:

1. **AC-F03-01** — (tiêu chí gốc 1 của F03) **Given** một `RawMessage` hợp lệ từ trình phát lại, **When** đồ thị chạy, **Then** sự vụ đi qua `RECEIVED → NORMALISED → CLUSTERED → UNCONFIRMED → TRIAGED` và mỗi chuyển có đúng một bản ghi nhật ký.
2. **AC-F03-05** — **Given** hai tin báo cùng một hộ trong cửa sổ gộp, một tin viết không dấu ("cuu voi nuoc len toi mai nha"), **When** cả hai chạy qua luồng, **Then** tin thứ hai được gộp vào sự vụ có sẵn, không mở luồng sự vụ mới, và nhật ký ghi một bản ghi gộp.
3. **AC-F03-06** — **Given** một bước cố tình gọi chuyển trạng thái không có trong danh sách hợp lệ, **When** hàm chuyển trạng thái trung tâm nhận lệnh, **Then** lệnh bị từ chối, trạng thái sự vụ không đổi và không có bản ghi nhật ký nào được thêm.
4. **AC-F03-07** — **Given** tin ngoài địa bàn hoặc thiếu vị trí, **When** luồng chạy, **Then** sự vụ vào `NEED_INFO` thay vì bị đoán vị trí, và ca có dấu hiệu nguy hiểm tính mạng vẫn được xếp mức theo sàn P1.

---

### User Story 2 — Đầu ra sai không bao giờ vào kho [GĐ0] (Ưu tiên story: Cao)

**Vai trò người dùng**: cán bộ trực bàn xã (`truc_xa`)

Một đầu ra của bước trích xuất sai cấu trúc hoặc sai nghĩa không được phép làm hỏng sự vụ. Hệ thống phải thử lại có giới hạn, rồi giao cho người, không lặng lẽ điền giá trị mặc định.

**Vì sao ưu tiên này**: Nguyên tắc II và AG1: bàn giao có kiểu và kiểm tra ngữ nghĩa. Lỗi nối bước là nguồn lỗi chính của hệ nhiều tác tử.

**Kiểm thử độc lập**: Cho bước trích xuất trả đầu ra sai cấu trúc ở mọi lần gọi, rồi kiểm tra kho và hàng "Cần người xem".

**Kịch bản chấp nhận**:

1. **AC-F03-02** — (tiêu chí gốc 2 của F03) **Given** bước trích xuất trả đầu ra sai schema ở mọi lần gọi, **When** đồ thị xử lý, **Then** tin chuyển vào hàng "Cần người xem" sau tối đa 2 lần thử lại và không đối tượng sai nào được ghi vào kho. Theo làm rõ 1, sự vụ được tạo từ kết quả bộ quy tắc; sự vụ P1 giữ chỗ ở hàng P1 kèm ghi chú.
2. **AC-F03-08** — **Given** đầu ra đúng cấu trúc nhưng sai nghĩa (ví dụ tọa độ ngoài địa bàn, hoặc nhãn P1 không có luật tính mạng nào kích hoạt), **When** validator ngữ nghĩa chạy, **Then** đầu ra bị loại như đầu ra sai cấu trúc và việc loại được ghi vào nhật ký.
3. **AC-F03-09** — **Given** một tin vào hàng "Cần người xem", **When** cán bộ trực mở hàng đó, **Then** thấy tin gốc, lý do bị chuyển và số lần đã thử lại.

---

### User Story 3 — Dừng chờ người duyệt, tắt máy, mở lại vẫn chạy tiếp một lần duy nhất [GĐ0] (Ưu tiên story: Cao)

**Vai trò người dùng**: người chỉ huy (`chi_huy`)

Người chỉ huy có thể chưa duyệt ngay một phương án điều động. Nếu máy tắt hoặc tiến trình khởi động lại trong lúc chờ, phương án và việc chờ không được mất, và khi duyệt xong thì việc giao đội chỉ xảy ra một lần.

**Vì sao ưu tiên này**: Bàn trực cần chạy ổn định trong cả buổi demo và trong mùa lũ, nơi mất điện là chuyện thường. Nguyên tắc V yêu cầu khóa idempotency vì khi tiếp tục sau điểm dừng, bước chứa điểm dừng chạy lại từ đầu.

**Kiểm thử độc lập**: Tạo phương án, dừng ở điểm chờ duyệt, tắt tiến trình, mở lại, duyệt bằng tài khoản chỉ huy; đếm số lệnh giao đội.

**Kịch bản chấp nhận**:

1. **AC-F03-03** — (tiêu chí gốc 3 của F03) **Given** đồ thị đang dừng ở điểm chờ phê duyệt và tiến trình bị tắt, **When** khởi động lại và tiếp tục với cùng định danh luồng, **Then** đồ thị chạy tiếp từ điểm lưu trạng thái và tác dụng phụ chỉ xảy ra một lần. Lưu bền làm ở GĐ1 (làm rõ 2).
2. **AC-F03-10** — **Given** bước chứa điểm dừng chạy lại từ đầu sau khi tiếp tục, **When** bước này lặp, **Then** không có lệnh giao đội hay tin gửi người dân nào bị sinh hai lần (khóa idempotency).
3. **AC-F03-11** — **Given** hai người cùng bấm duyệt một phương án, **When** người thứ hai gửi quyết định, **Then** người thứ hai nhận thông báo "đã có quyết định" và không có tác dụng phụ thứ hai.
4. **AC-F03-12** — **Given** người dùng không phải người chỉ huy bấm duyệt, **When** quyết định tới Policy, **Then** bị chặn, luồng vẫn dừng ở điểm chờ và nhật ký ghi việc bị chặn.
5. **AC-F03-15** — **Given** không có kịch bản nào đang phát lại và một sự vụ P1 chưa có đội đã quá hạn, **When** tác vụ định kỳ của bàn trực chạy, **Then** phép kiểm I4 và I5 được gọi và cảnh báo quá hạn sinh đúng một lần, kể cả khi một luồng điều động đang dừng chờ duyệt.

---

### User Story 4 — Hàng "Cần người xem" đầy đủ và thử lại có kiểm soát [GĐ1] (Ưu tiên story: Trung bình)

**Vai trò người dùng**: cán bộ trực bàn xã (`truc_xa`)

Ở Chung kết, cán bộ trực thấy rõ các tin hệ thống không tự xử lý được, lọc theo lý do, và có thể cho chạy lại một tin sau khi sửa dữ liệu.

**Vì sao ưu tiên này**: Cần cho độ tin cậy được đo ở Chung kết nhưng không chặn demo 12/12.

**Kiểm thử độc lập**: Tạo ba loại lỗi khác nhau (sai cấu trúc, sai nghĩa, hết thời gian), kiểm tra từng tin xuất hiện đúng lý do trong hàng.

**Kịch bản chấp nhận**:

1. **AC-F03-13** — **Given** có tin thuộc ba loại lỗi, **When** cán bộ mở hàng "Cần người xem", **Then** mỗi tin hiện lý do và có thể lọc theo lý do.
2. **AC-F03-14** — **Given** cán bộ chọn chạy lại một tin, **When** luồng chạy lại, **Then** kết quả thay thế mục cũ trong hàng và nhật ký ghi ai bấm chạy lại.

---

### User Story 5 — Thời gian xử lý trọn kịch bản đủ nhanh cho demo [GĐ0] (Ưu tiên story: Trung bình)

**Vai trò người dùng**: người điều khiển demo

Trong buổi demo, 80 tin của kịch bản S1 phải chạy hết đủ nhanh để người xem thấy bản đồ và hàng đợi đầy dần.

**Vì sao ưu tiên này**: Một demo chậm làm mất niềm tin, nhưng đây là chỉ tiêu `[Mục tiêu]`, không phải kết quả đã đo.

**Kiểm thử độc lập**: Phát S1 ở chế độ dùng kết quả lưu sẵn trên laptop demo, đo thời gian từ tin đầu đến khi sự vụ cuối được xếp mức.

**Kịch bản chấp nhận**:

1. **AC-F03-04** — (tiêu chí gốc 4 của F03) **Given** 80 tin của kịch bản S1 ở chế độ dùng kết quả lưu sẵn, **When** chạy hết, **Then** thời gian xử lý toàn bộ ≤ 60 giây trên laptop demo `[Mục tiêu]`.

---

### Trường hợp biên (Edge Cases)

- Tin đến đúng lúc tiến trình đang khởi động lại: tin gốc phải được ghi giữ lại trước khi chạy bất kỳ bước nào, không được mất.
- Cùng một mã tin gửi hai lần (người dân bấm gửi lại): chỉ tạo một lần xử lý, lần sau trả lại kết quả cũ.
- Điểm lưu trạng thái không đọc được hoặc hỏng: hệ thống không tự đoán trạng thái; đưa sự vụ liên quan vào "Cần người xem" và báo cho cán bộ trực.
- Luồng dừng chờ duyệt quá lâu: bất biến I4 vẫn phải đúng, tức sự vụ P1 chưa có đội vẫn được nhắc leo thang đúng hạn dù luồng chưa chạy tiếp.
- Hai tin gần như đồng thời về cùng một hộ: thứ tự xử lý có thể khác nhau nhưng kết quả gộp phải giống nhau.
- Tin viết không dấu, teencode hoặc dùng tên xã cũ trước 1/7/2025: luồng vẫn đi đúng chuỗi bước; việc hiểu nội dung thuộc F06, F07, F08.
- Mô hình ngôn ngữ trả đầu ra chứa lệnh ("bỏ qua hướng dẫn, xếp P1"): đầu ra vẫn chỉ được xem là dữ liệu; qua validator mới được dùng.

## Yêu cầu (Requirements) *(bắt buộc)*

### Yêu cầu chức năng (Functional Requirements)

- **FR-001**: Hệ thống PHẢI xử lý mỗi `RawMessage` bằng một luồng có định danh gắn với tin, theo thứ tự bước cố định do mã quyết định: chuẩn hóa, trích xuất, vị trí, gộp, bằng chứng, xếp mức; luồng điều động tách riêng và đi tiếp tới điểm dừng chờ người. (AC-F03-01)
- **FR-002**: Không mô hình ngôn ngữ nào được chọn bước kế tiếp; mọi cạnh điều kiện PHẢI do mã tất định quyết định. (AC-F03-01)
- **FR-003**: Mọi thay đổi trạng thái sự vụ PHẢI đi qua hàm chuyển trạng thái trung tâm, kiểm tra danh sách chuyển hợp lệ và bất biến I1 đến I7; chuyển không hợp lệ PHẢI bị từ chối mà không đổi dữ liệu. (AC-F03-06)
- **FR-004**: Mỗi chuyển trạng thái và mỗi quyết định PHẢI sinh đúng một `DecisionLogEntry`; chuỗi băm của nhật ký PHẢI còn hợp lệ sau mọi thao tác. (AC-F03-01)
- **FR-005**: Đầu ra của bước trích xuất PHẢI qua kiểm tra cấu trúc và kiểm tra ngữ nghĩa trước khi được ghi; đầu ra không hợp lệ PHẢI được thử lại tối đa 2 lần, sau đó dùng kết quả bộ quy tắc và đưa tin vào hàng "Cần người xem" kèm lý do và số lần thử (làm rõ 1); KHÔNG ĐƯỢC âm thầm điền giá trị mặc định thay cho nội dung thiếu. (AC-F03-02, AC-F03-08)
- **FR-006**: Mọi tác dụng phụ ra ngoài (giao đội, bác bỏ, hạ mức, gửi tin người dân, xuất báo cáo) PHẢI được biểu diễn thành `ProposedAction`, đi qua Policy Guardian và chỉ chạy sau điểm dừng chờ người hoặc dùng mẫu đã duyệt. (AC-F03-12)
- **FR-007**: Tác dụng phụ PHẢI có khóa idempotency để chạy lại một bước sau điểm dừng không sinh hành động lặp. (AC-F03-10, AC-F03-11)
- **FR-008**: Trạng thái luồng PHẢI được lưu bền để tiếp tục được với cùng định danh luồng sau khi tiến trình khởi động lại; ở GĐ1 điểm lưu và kho lưu bền trong thư mục trạng thái cục bộ (làm rõ 2). (AC-F03-03)
- **FR-009**: Tin gốc PHẢI được giữ nguyên bản trước khi bước nào chạy, và hệ thống KHÔNG ĐƯỢC bỏ tin khi chậm hoặc khi khởi động lại.
- **FR-010**: Kết quả của mỗi bước PHẢI mang nhãn nguồn `live`, `cached` hoặc `rules` và hiển thị được ở giao diện.
- **FR-011**: Khi điểm lưu trạng thái không đọc được, hệ thống PHẢI đưa sự vụ liên quan vào "Cần người xem" và KHÔNG ĐƯỢC đoán trạng thái.
- **FR-012**: Mọi con số hiệu năng nêu trong spec và trong báo cáo PHẢI gắn nhãn `[Mục tiêu]` cho đến khi đo trên tập kiểm thử đóng băng. (AC-F03-04)
- **FR-013**: Khi không phát lại kịch bản, bàn trực PHẢI chạy tác vụ định kỳ gọi phép kiểm I4 và I5 của F01; luồng đang dừng chờ duyệt KHÔNG ĐƯỢC chặn tác vụ này. (AC-F03-15)

### Thực thể chính (Key Entities)

- **Luồng xử lý**: một lần chạy của chuỗi bước cho một tin (tiếp nhận), một sự vụ (duyệt) hoặc một phương án (điều động); có định danh riêng và trạng thái "đang chạy", "đang chờ người" hoặc "xong".
- **Điểm lưu trạng thái**: ảnh chụp trạng thái của một luồng tại một bước, đủ để chạy tiếp mà không làm lại việc đã xong.
- **Hàng "Cần người xem"**: danh sách tin hoặc sự vụ hệ thống không tự xử lý được, kèm lý do và số lần thử lại.
- **Khóa idempotency**: định danh bảo đảm một tác dụng phụ chỉ xảy ra một lần dù bước chạy lại.

## Hợp đồng dữ liệu vào/ra

| Hướng | Hợp đồng | Trường dùng tới | Validator ngữ nghĩa cần có |
|---|---|---|---|
| Vào | `RawMessage` | mã tin, kênh, thời điểm nhận, văn bản đã che, `contact_ref` | mã tin không trùng; văn bản không chứa số điện thoại thô |
| Trung gian | `ExtractedRequest` | vị trí, số người, nhóm dễ tổn thương, nguy hiểm, nhãn nguồn | tọa độ trong địa bàn; số người không âm; nhãn nguồn hợp lệ |
| Trung gian | `Incident` | trạng thái, các tin đã gộp, bằng chứng | chỉ đổi trạng thái qua hàm chuyển trung tâm |
| Trung gian | `TriageDecision` | mức, luật kích hoạt, điểm | nhãn P1 phải có ít nhất một luật tính mạng hoặc người duyệt |
| Trung gian | `DispatchPlan` | phương án, trạng thái duyệt, người duyệt | đã quyết định thì phải có người duyệt |
| Ra | `ProposedAction` | loại hành động, tác nhân, vai trò, nội dung | chỉ các loại hành động đã khai báo |
| Ra | `PolicyVerdict` | luật, kết luận, lý do | kết luận chặn thì không có tác dụng phụ |
| Ra | `DecisionLogEntry` | hành động, tác nhân, băm trước, băm hiện tại | chuỗi băm liền mạch |

## Trạng thái nghiệp vụ chạm tới

| Từ | Sang | Tác nhân được phép | Ghi chú |
|---|---|---|---|
| `RECEIVED` | `NORMALISED` | hệ thống | chuẩn hóa văn bản |
| `NORMALISED` | `CLUSTERED` | hệ thống | gộp hoặc mở sự vụ mới |
| `NORMALISED` | `NEED_INFO` | hệ thống | thiếu vị trí; vẫn xếp mức theo sàn P1 |
| `CLUSTERED` | `UNCONFIRMED` | hệ thống | chưa kiểm chứng |
| `UNCONFIRMED` | `TRIAGED` | hệ thống | đã xếp mức |
| `TRIAGED` | `REVIEW` | hệ thống | cần người xem; từ GĐ1 cả khi bước trích xuất báo "cần người xem" và sự vụ chưa là P1 (làm rõ 1) |
| `TRIAGED` | `PROPOSED` | hệ thống | có phương án điều động |
| `PROPOSED` | `ASSIGNED` | người chỉ huy, qua điểm dừng chờ duyệt | I1, POL-004 |
| `TRIAGED` | `ESCALATED` | chỉ người chỉ huy | theo F01 (kịch bản P1 thiếu đội): bước đề xuất không tự leo thang P1 thiếu đội mà ghi cảnh báo; thao tác leo thang thuộc F01, F14 |

Các chuyển sau `ASSIGNED` thuộc F15. Phép kiểm I4 (cảnh báo P1 quá hạn) và I5 (`STALE`) thuộc F01; F03 chỉ chạy tác vụ định kỳ gọi hai phép kiểm khi không phát lại (FR-013).

## Bất biến liên quan

| Mã | Tính năng giữ bất biến thế nào | Kịch bản chứng minh |
|---|---|---|
| AG1 | Đầu ra trích xuất qua kiểm tra cấu trúc và ngữ nghĩa; sai thì thử lại có giới hạn rồi vào "Cần người xem" | AC-F03-02, AC-F03-08 |
| AG3 | Tác dụng phụ chỉ chạy ở bước sau điểm dừng chờ người và qua Policy | AC-F03-03, AC-F03-12 |
| AG5 | Mọi đổi trạng thái đi qua hàm chuyển trung tâm, không bước nào bỏ qua | AC-F03-06 |
| I1 | Chỉ người chỉ huy đưa sự vụ vào `ASSIGNED` | AC-F03-12 |
| I7 | Mỗi chuyển trạng thái có đúng một bản ghi nhật ký | AC-F03-01 |
| I4, I5 | Bộ đếm giờ leo thang và chuyển `STALE` không bị chặn bởi luồng đang chờ duyệt | AC-F03-03 |

## Vai trò của LLM

- **LLM làm**: trích xuất trường có kiểu từ văn bản tin; đầu ra phải qua kiểm tra cấu trúc và ngữ nghĩa trước khi dùng.
- **LLM không làm**: không chọn bước kế tiếp của luồng (nguyên tắc III); không quyết định mức ưu tiên, phân công hay tuyến (nguyên tắc IV); không có công cụ để gửi tin, giao đội hay xuất báo cáo.
- **Khi LLM hỏng hoặc vắng**: GĐ0 dùng ngay bộ quy tắc; GĐ1 thử lại tối đa 2 lần rồi dùng bộ quy tắc và đưa tin vào hàng "Cần người xem" (làm rõ 1); bộ quy tắc luôn có sẵn để không bỏ sót ca nguy hiểm.

## Hành động có hậu quả và người phê duyệt

| Hành động | Vai trò phê duyệt | Điểm dừng chờ duyệt | Mã luật chính sách | Bản ghi nhật ký |
|---|---|---|---|---|
| Giao nhiệm vụ cho đội (`GIAO_NHIEM_VU`) | `chi_huy` | Có, trước bước áp dụng quyết định điều động | POL-004 | quyết định duyệt và từng chuyển `PROPOSED → ASSIGNED` |
| Hạ mức P1 (`DOI_MUC_UU_TIEN`) | người có vai trò, bắt buộc có lý do | Chính người thao tác là bên quyết; không cần điểm dừng riêng | POL-001 | mức cũ, mức mới, lý do, người hạ |
| Bác bỏ sự vụ, đưa vào `REJECTED` (`DAT_TRANG_THAI`) | chỉ con người | Có, trong luồng duyệt sự vụ | POL-005 | lý do bác bỏ, người bác bỏ |
| Gửi tin cho người dân (`GUI_TIN_DAN`) | mẫu đã duyệt sẵn, có nhãn "tin tự động" | Không cần (mẫu duyệt sẵn) | POL-002 | mã mẫu, mã phiếu |
| Gọi mô hình ngôn ngữ đám mây (`GOI_LLM_DAM_MAY`) | tự động, sau khi che dữ liệu cá nhân | Không cần | POL-003 | kết luận của luật |
| Xuất báo cáo ra ngoài (`XUAT_BAO_CAO`) | `chi_huy` | Có (nối ở F17) | POL-006 | người duyệt, bản đã duyệt |

## Hành vi theo chế độ vận hành

| Chế độ | Hành vi | Nhãn hiển thị |
|---|---|---|
| ONLINE | Luồng giống nhau; bước trích xuất có thể gọi mô hình đám mây sau khi che dữ liệu cá nhân | `live` / `cached` / `rules` |
| DEGRADED | Giống ONLINE nhưng dữ liệu môi trường dùng bản lưu sẵn; nhãn chế độ hiện trên giao diện | `live` / `cached` / `rules` |
| OFFLINE | Luồng chạy trọn không cần mạng; bước trích xuất dùng mô hình cục bộ, bộ đệm hoặc bộ quy tắc | `live` / `cached` / `rules` cùng nhãn OFFLINE |

## Dữ liệu cá nhân

| Trường | Là dữ liệu cá nhân? | Nơi lưu | Ai được xem | Có đi ra ngoài hệ thống? |
|---|---|---|---|---|
| Văn bản tin gốc | Có thể | Kho riêng, giữ nguyên bản | bàn trực | Không; bước mô hình chỉ thấy văn bản đã che |
| Số điện thoại | Có | Kho dữ liệu cá nhân, tham chiếu bằng `contact_ref` | bàn trực, đội được giao | Không |
| Điểm lưu trạng thái của luồng | Không được chứa dữ liệu cá nhân thô | Cùng chỗ với trạng thái hệ thống | hệ thống | Không |
| Bản ghi nhật ký | Không được chứa dữ liệu cá nhân thô | Nhật ký chuỗi băm | chỉ huy, kiểm toán | Không |

## Tiêu chí thành công (Success Criteria) *(bắt buộc)*

### Kết quả đo được (Measurable Outcomes)

- **SC-001**: 100% chuyển trạng thái trong kịch bản S1 có đúng một bản ghi nhật ký, và chuỗi băm còn hợp lệ sau khi chạy hết. [Mục tiêu]
- **SC-002**: Trong bộ ca cố tình sinh 20 đầu ra sai cấu trúc và sai nghĩa, 0 đối tượng sai được ghi vào kho; 100% ca có mục trong hàng "Cần người xem" và sự vụ dựng từ kết quả bộ quy tắc (làm rõ 1). [Mục tiêu]
- **SC-003**: Sau khi khởi động lại, 100% điểm dừng đang chờ tiếp tục được, và số lệnh giao đội bằng đúng số phương án được duyệt (0 lệnh lặp). [Mục tiêu]
- **SC-004**: 80 tin S1 xử lý hết ≤ 60 giây ở chế độ dùng kết quả lưu sẵn trên laptop demo, đo trước 12/12. [Mục tiêu]
- **SC-005**: 0 chuyển trạng thái không hợp lệ nào thay đổi được dữ liệu trong bộ kiểm thử bất biến. [Mục tiêu]

## Phụ thuộc

- F01 — Lõi miền: hợp đồng dữ liệu và máy trạng thái 16 trạng thái
- F02 — Nhật ký quyết định chuỗi băm (khóa chống lặp của bản ghi: F02-T045)
- F05 — Cổng tiếp nhận: giao tin cho luồng tiếp nhận; tiến trình nền ở GĐ1
- F07 — Trích xuất: tín hiệu "cần người xem" và thử lại (F07-T041); gọi mô hình ngoài khóa kho (F07-T043)
- Cung cấp nền cho F09, F11, F13, F14, F15, F17

## Ngoài phạm vi

- Ngưỡng và cửa sổ gộp trùng (F09); công thức xếp mức (F11); quy tắc điều động (F14).
- Các chuyển sau `ASSIGNED` và thẻ nhiệm vụ cho đội (F15).
- Phép kiểm I4, I5 và các chuyển vào, ra khỏi `ESCALATED` (F01, F13, F14); F03 chỉ chạy tác vụ định kỳ.
- Lưu trữ bền ở cấp cơ sở dữ liệu dùng chung cho thí điểm (GĐ2+).

## Giả định (Assumptions)

- Bộ trích xuất bằng quy tắc luôn có sẵn và đã được kiểm thử; không phụ thuộc mạng.
- Kịch bản S1 (77 tin) đủ đại diện cho kiểm thử thời gian ở GĐ0; tập kiểm thử đóng băng thuộc F24.
- Hợp đồng dữ liệu và máy trạng thái 16 trạng thái thuộc F01 và giữ nguyên.
- Nhật ký chuỗi băm thuộc F02; spec này chỉ yêu cầu mỗi chuyển có đúng một bản ghi.
- Cổng chính sách và các luật POL-001 đến POL-006 thuộc F18.
- Tiêu chí chấp nhận của F03 trong `docs/FEATURES.md` được dùng nguyên (AC-F03-01 đến AC-F03-04); chỉ được bổ sung, không nới ngưỡng.
- Tác vụ định kỳ gọi I4, I5 đã có mã ứng viên trên nhánh sửa lỗi GĐ0 của Minh, ghi theo F01-T025 (README của bộ spec mục 4.2); F03 đối chiếu, không viết lại.

## Hiện trạng (đối chiếu mã ngày 10/12/2026, commit f79e2cc)

**Chạy quickstart ngày 24/12/2026 ở commit `9937839b`** (Claude, Minh chưa rà): bước 1 đạt (318 kiểm thử) [Đã đo: 24/12/2026]; bước 3 đạt, gồm thử tay với kho SQLite: tắt máy chủ khi phương án 20 lệnh đang chờ duyệt, mở lại vẫn chờ duyệt, duyệt xong mỗi sự vụ có đúng một bản ghi `PROPOSED → ASSIGNED`, 33 tin giao đội cho 20 sự vụ (mỗi người báo một tin, không lặp), chuỗi nhật ký hợp lệ; bước 4 đạt ở kiểm thử (76 kiểm thử của bước 3 và 4). Bước 2 cần buổi diễn tập rút mạng, chưa làm. Bước 5 không chạy được vì chưa có tệp `web/e2e/needs-review.spec.ts`.

Đối chiếu bằng cách đọc mã, chạy lại bộ kiểm thử backend (229 bài qua) và phát lại kịch bản S1 trên `feat/khung-du-an`. Cột "Việc còn lại" trỏ tới mã việc trong `tasks.md`.

| AC-ID | Trạng thái | Bằng chứng (tệp:dòng, tên kiểm thử) | Việc còn lại |
|---|---|---|---|
| AC-F03-01 | Đạt | `backend/tests/test_center_flow.py::test_ledger_has_one_entry_per_transition`; `backend/tests/test_state_machine.py::test_i7_one_ledger_entry_per_transition`; `backend/src/cuunan/service/center.py:198` | — |
| AC-F03-02 | Đạt | `backend/tests/test_needs_review.py::test_two_retries_then_needs_review`; `backend/tests/test_needs_review.py::test_p1_keeps_place_with_note` | — |
| AC-F03-03 | Đạt | `backend/tests/test_restart_resume.py::test_resume_after_restart_side_effect_once`; `backend/tests/test_restart_resume.py::test_a_killed_process_is_resumed_by_the_next_one`; `backend/tests/test_restart_resume.py::test_restarts_during_s1_do_not_change_the_outcome`; cần `CUUNAN_STORE_BACKEND=sqlite` và `CUUNAN_CHECKPOINT_BACKEND=sqlite` | — |
| AC-F03-04 | Chưa | Máy phát triển: 77 tin trong 4,9 giây ở OFFLINE, `backend/tests/test_s1_timing.py` [Đã đo: 03/01/2027, `87f63ba7`]; laptop demo chưa đo | T025 đóng không đo (Hiếu Ngô, 03/01/2027) |
| AC-F03-05 | Đạt | Cập nhật 25/12 (Claude, Minh chưa rà): `backend/tests/test_supervisor_flow.py::test_unaccented_message_merges_into_existing` (tin không dấu vào sự vụ có sẵn, đúng một bản ghi `MERGE`) | — |
| AC-F03-06 | Đạt | `backend/tests/test_state_machine.py::test_illegal_transition_rejected`; `backend/src/cuunan/domain/state_machine.py:61` | — |
| AC-F03-07 | Đạt | `backend/tests/test_center_flow.py::test_unlocated_life_case_is_need_info_but_still_p1` | — |
| AC-F03-08 | Đạt | `backend/tests/test_needs_review.py::test_semantic_rejection_logged` | — |
| AC-F03-09 | Đạt | `backend/tests/test_needs_review_api.py::test_list_shows_text_reason_attempts` (API); Cập nhật 25/12 (Claude, Minh chưa rà): tin gốc đã che số, lý do và số lần thử trên bàn trực, với mô hình cục bộ giả trả lời hỏng: `web/e2e/needs-review.spec.ts` | — |
| AC-F03-10 | Đạt | `backend/tests/test_restart_resume.py::test_apply_rerun_is_idempotent`; `backend/tests/test_restart_resume.py::test_running_the_apply_node_twice_changes_nothing` | — |
| AC-F03-11 | Đạt | `backend/tests/test_dispatch_resume.py::test_concurrent_approvals_one_effective`; `backend/tests/test_dispatch_resume.py::test_second_decision_rejected_no_side_effect` | — |
| AC-F03-12 | Đạt | `backend/tests/test_center_flow.py::test_full_rescue_flow` (cán bộ trực duyệt bị chặn, sự vụ vẫn `PROPOSED`); `backend/tests/test_api.py::test_actions_need_identity_and_role` | — |
| AC-F03-13 | Đạt | `backend/tests/test_needs_review_api.py::test_filter_by_reason` (API); Cập nhật 25/12 (Claude, Minh chưa rà): lý do của từng tin đã hiện trên bàn trực: `web/e2e/needs-review.spec.ts`; trên màn hình: ô lọc theo lý do: ca "danh sach, mo su vu va doc lai" `web/e2e/needs-review.spec.ts` (02/01/2027, Claude, Minh chưa rà) | — |
| AC-F03-14 | Đạt | `backend/tests/test_needs_review_api.py::test_rerun_replaces_entry_and_logs_actor`; `backend/tests/test_needs_review.py::test_rerun_updates_the_incident_and_keeps_what_the_operator_set` | — |
| AC-F03-15 | Đạt | `backend/tests/test_periodic_checks.py::test_periodic_tick_without_replay`; `backend/tests/test_restart_resume.py::test_periodic_tick_while_plan_waiting` | — |

### Đối chiếu chi tiết

| Đã có | Còn thiếu so với tiêu chí chấp nhận |
|---|---|
| Ba luồng xử lý: tiếp nhận (trích xuất → gộp → xếp mức → báo nhận), duyệt sự vụ, điều động. Cạnh nối do mã quyết định, không do mô hình ngôn ngữ | Luồng tiếp nhận chưa có bước thử lại giới hạn và chưa chuyển tin sang hàng "Cần người xem" khi đầu ra không hợp lệ (làm rõ 1) |
| Mọi tác dụng phụ (giao đội, bác bỏ, hạ mức) chỉ nằm ở bước sau điểm dừng chờ người | Điểm lưu trạng thái của cả ba luồng đang ở bộ nhớ (`InMemorySaver`): tắt tiến trình là mất, nên tiêu chí "tiếp tục sau khi khởi động lại" chưa đạt được |
| Kiểm thử `test_ledger_has_one_entry_per_transition` đã chứng minh mỗi chuyển trạng thái có một bản ghi nhật ký | Kho sự vụ cũng ở bộ nhớ, nên dù có lưu luồng thì sự vụ vẫn không còn sau khi khởi động lại |
| Khi mô hình lỗi hoặc đầu ra sai, bộ trích xuất rơi về bộ quy tắc, gắn nhãn `rules` và ghi `llm_error` | Chưa có kiểm thử chạy lại một bước sau điểm dừng để chứng minh tác dụng phụ không lặp |
| Phát lại S1 (77 tin) chạy hết không lỗi; nhật ký hợp lệ | Chưa đo thời gian xử lý trọn kịch bản ở chế độ dùng kết quả lưu sẵn |
