# Feature Specification: F03 — Supervisor: đồ thị xử lý có điểm lưu trạng thái và điểm dừng chờ người duyệt

**Feature Branch**: `spec/F03-supervisor-graph`

**Created**: 2026-12-10

**Status**: Draft, chờ @bminhnemhoi duyệt theo `docs/FEATURES.md` mục 5.4

**Giai đoạn**: GĐ0 (Vòng Loại 12/12/2026) là chính; phần `[GĐ1]` dành cho Chung kết 08/01/2027

**Cỡ / phụ trách gợi ý**: L / Backend và điều phối (chưa giao người, chờ duyệt)

**Input**: User description: "F03 — Supervisor: đồ thị xử lý nối chuẩn hóa → trích xuất → vị trí → gộp → bằng chứng → ưu tiên → điều động → điểm dừng chờ người → chính sách → tác dụng phụ. Cạnh điều kiện là mã tất định; có điểm lưu trạng thái; luồng riêng cho từng sự vụ; thử lại có giới hạn rồi chuyển hàng Cần người xem." Nguồn: `docs/FEATURES.md` mục F03; `.specify/memory/constitution.md` (nguyên tắc III, V, VI); ADR-0001, ADR-0002, ADR-0005.

## Hiện trạng trên nhánh `feat/khung-du-an` (commit `f79e2cc`)

Mục này giúp người viết plan không làm lại phần đã có. Đã kiểm bằng cách chạy lại bộ kiểm thử (229 bài qua) và phát lại kịch bản S1 ngày 10/12/2026.

| Đã có | Còn thiếu so với tiêu chí chấp nhận |
|---|---|
| Ba luồng xử lý: tiếp nhận (trích xuất → gộp → xếp mức → báo nhận), duyệt sự vụ, điều động. Cạnh nối do mã quyết định, không do mô hình ngôn ngữ | Luồng tiếp nhận chưa có bước thử lại giới hạn và chưa chuyển tin sang hàng "Cần người xem" khi đầu ra không hợp lệ (xem Câu hỏi 1) |
| Mọi tác dụng phụ (giao đội, bác bỏ, hạ mức) chỉ nằm ở bước sau điểm dừng chờ người | Điểm lưu trạng thái của cả ba luồng đang ở bộ nhớ: tắt tiến trình là mất, nên tiêu chí "tiếp tục sau khi khởi động lại" chưa đạt được |
| Kiểm thử `test_ledger_has_one_entry_per_transition` đã chứng minh mỗi chuyển trạng thái có một bản ghi nhật ký | Kho sự vụ cũng ở bộ nhớ, nên dù có lưu luồng thì sự vụ vẫn không còn sau khi khởi động lại |
| Khi mô hình lỗi hoặc đầu ra sai, bộ trích xuất rơi về bộ quy tắc, gắn nhãn `rules` và ghi `llm_error` vào nhật ký | Chưa có kiểm thử chạy lại một bước sau điểm dừng để chứng minh tác dụng phụ không lặp |
| Phát lại S1 (77 tin) chạy hết không lỗi; nhật ký hợp lệ | Chưa đo thời gian xử lý trọn kịch bản ở chế độ dùng kết quả lưu sẵn |

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Mỗi tin vào đi qua chuỗi bước cố định và để lại dấu vết [GĐ0] (Ưu tiên story: Cao)

Cán bộ trực bàn xã và người kiểm toán cần chắc rằng mọi tin đều đi đúng một đường, theo đúng thứ tự, và mỗi lần sự vụ đổi trạng thái đều có ghi chép. Không có bước nào do mô hình ngôn ngữ tự chọn.

**Why this priority**: Đây là xương sống của lát cắt dọc 12/12 và là nguyên tắc III của hiến pháp. Mọi tính năng khác (gộp trùng, xếp mức, điều động, báo cáo) chạy trên đường này.

**Independent Test**: Phát một tin hợp lệ từ trình phát lại, đọc lại các trạng thái sự vụ đã đi qua và số bản ghi nhật ký tương ứng. Không cần giao diện.

**Acceptance Scenarios**:

1. **Given** một `RawMessage` hợp lệ từ trình phát lại, **When** luồng xử lý chạy, **Then** sự vụ đi qua `RECEIVED → NORMALISED → CLUSTERED → UNCONFIRMED → TRIAGED` và mỗi chuyển có đúng một bản ghi nhật ký.
2. **Given** hai tin báo cùng một hộ trong cửa sổ gộp, **When** cả hai chạy qua luồng, **Then** tin thứ hai được gộp vào sự vụ có sẵn, không mở luồng sự vụ mới, và nhật ký ghi một bản ghi gộp.
3. **Given** một bước cố tình gọi chuyển trạng thái không có trong danh sách hợp lệ, **When** hàm chuyển trạng thái trung tâm nhận lệnh, **Then** lệnh bị từ chối, trạng thái sự vụ không đổi và không có bản ghi nhật ký nào được thêm.
4. **Given** tin ngoài địa bàn hoặc thiếu vị trí, **When** luồng chạy, **Then** sự vụ vào `NEED_INFO` thay vì bị đoán vị trí, và ca có dấu hiệu nguy hiểm tính mạng vẫn được xếp mức theo sàn P1.

---

### User Story 2 - Đầu ra sai không bao giờ vào kho [GĐ0] (Ưu tiên story: Cao)

Một đầu ra của bước trích xuất sai cấu trúc hoặc sai nghĩa không được phép làm hỏng sự vụ. Hệ thống phải thử lại có giới hạn, rồi giao cho người, không lặng lẽ điền giá trị mặc định.

**Why this priority**: Nguyên tắc II và AG1: bàn giao có kiểu và kiểm tra ngữ nghĩa. Lỗi nối bước là nguồn lỗi chính của hệ nhiều tác tử.

**Independent Test**: Cho bước trích xuất trả đầu ra sai cấu trúc ở mọi lần gọi, rồi kiểm tra kho và hàng "Cần người xem".

**Acceptance Scenarios**:

1. **Given** bước trích xuất trả đầu ra sai cấu trúc ở mọi lần gọi, **When** luồng xử lý, **Then** tin chuyển vào hàng "Cần người xem" sau tối đa 2 lần thử lại, và không đối tượng sai nào được ghi vào kho. [NEEDS CLARIFICATION: xem Câu hỏi 1 về việc rơi về bộ quy tắc]
2. **Given** đầu ra đúng cấu trúc nhưng sai nghĩa (ví dụ tọa độ ngoài địa bàn, hoặc nhãn P1 không có luật tính mạng nào kích hoạt), **When** validator ngữ nghĩa chạy, **Then** đầu ra bị loại như đầu ra sai cấu trúc và việc loại được ghi vào nhật ký.
3. **Given** một tin vào hàng "Cần người xem", **When** cán bộ trực mở hàng đó, **Then** thấy tin gốc, lý do bị chuyển và số lần đã thử lại.

---

### User Story 3 - Dừng chờ người duyệt, tắt máy, mở lại vẫn chạy tiếp một lần duy nhất [GĐ0] (Ưu tiên story: Cao)

Người chỉ huy có thể chưa duyệt ngay một phương án điều động. Nếu máy tắt hoặc tiến trình khởi động lại trong lúc chờ, phương án và việc chờ không được mất, và khi duyệt xong thì việc giao đội chỉ xảy ra một lần.

**Why this priority**: Bàn trực cần chạy ổn định trong cả buổi demo và trong mùa lũ, nơi mất điện là chuyện thường. Nguyên tắc V yêu cầu khóa idempotency vì khi tiếp tục sau điểm dừng, bước chứa điểm dừng chạy lại từ đầu.

**Independent Test**: Tạo phương án, dừng ở điểm chờ duyệt, tắt tiến trình, mở lại, duyệt bằng tài khoản chỉ huy; đếm số lệnh giao đội.

**Acceptance Scenarios**:

1. **Given** luồng điều động đang dừng ở điểm chờ duyệt và tiến trình bị tắt, **When** khởi động lại và tiếp tục với cùng định danh luồng, **Then** luồng chạy tiếp từ điểm lưu trạng thái và tác dụng phụ chỉ xảy ra một lần. [NEEDS CLARIFICATION: xem Câu hỏi 2 về phạm vi lưu trữ bền ở GĐ0]
2. **Given** bước chứa điểm dừng chạy lại từ đầu sau khi tiếp tục, **When** bước này lặp, **Then** không có lệnh giao đội hay tin gửi người dân nào bị sinh hai lần (khóa idempotency).
3. **Given** hai người cùng bấm duyệt một phương án, **When** người thứ hai gửi quyết định, **Then** người thứ hai nhận thông báo "đã có quyết định" và không có tác dụng phụ thứ hai.
4. **Given** người dùng không phải người chỉ huy bấm duyệt, **When** quyết định tới Policy, **Then** bị chặn, luồng vẫn dừng ở điểm chờ và nhật ký ghi việc bị chặn.

---

### User Story 4 - Hàng "Cần người xem" đầy đủ và thử lại có kiểm soát [GĐ1] (Ưu tiên story: Trung bình)

Ở Chung kết, cán bộ trực thấy rõ các tin hệ thống không tự xử lý được, lọc theo lý do, và có thể cho chạy lại một tin sau khi sửa dữ liệu.

**Why this priority**: Cần cho độ tin cậy được đo ở Chung kết nhưng không chặn demo 12/12.

**Independent Test**: Tạo ba loại lỗi khác nhau (sai cấu trúc, sai nghĩa, hết thời gian), kiểm tra từng tin xuất hiện đúng lý do trong hàng.

**Acceptance Scenarios**:

1. **Given** có tin thuộc ba loại lỗi, **When** cán bộ mở hàng "Cần người xem", **Then** mỗi tin hiện lý do và có thể lọc theo lý do.
2. **Given** cán bộ chọn chạy lại một tin, **When** luồng chạy lại, **Then** kết quả thay thế mục cũ trong hàng và nhật ký ghi ai bấm chạy lại.

---

### User Story 5 - Thời gian xử lý trọn kịch bản đủ nhanh cho demo [GĐ0] (Ưu tiên story: Trung bình)

Trong buổi demo, 80 tin của kịch bản S1 phải chạy hết đủ nhanh để người xem thấy bản đồ và hàng đợi đầy dần.

**Why this priority**: Một demo chậm làm mất niềm tin, nhưng đây là chỉ tiêu `[Mục tiêu]`, không phải kết quả đã đo.

**Independent Test**: Phát S1 ở chế độ dùng kết quả lưu sẵn trên laptop demo, đo thời gian từ tin đầu đến khi sự vụ cuối được xếp mức.

**Acceptance Scenarios**:

1. **Given** 80 tin của kịch bản S1 ở chế độ dùng kết quả lưu sẵn, **When** chạy hết, **Then** tổng thời gian xử lý ≤ 60 giây trên laptop demo `[Mục tiêu]`.

---

### Edge Cases

- Tin đến đúng lúc tiến trình đang khởi động lại: tin gốc phải được ghi giữ lại trước khi chạy bất kỳ bước nào, không được mất.
- Cùng một mã tin gửi hai lần (người dân bấm gửi lại): chỉ tạo một lần xử lý, lần sau trả lại kết quả cũ.
- Điểm lưu trạng thái không đọc được hoặc hỏng: hệ thống không tự đoán trạng thái; đưa sự vụ liên quan vào "Cần người xem" và báo cho cán bộ trực.
- Luồng dừng chờ duyệt quá lâu: bất biến I4 vẫn phải đúng, tức sự vụ P1 chưa có đội vẫn được nhắc leo thang đúng hạn dù luồng chưa chạy tiếp.
- Hai tin gần như đồng thời về cùng một hộ: thứ tự xử lý có thể khác nhau nhưng kết quả gộp phải giống nhau.
- Mô hình ngôn ngữ trả đầu ra chứa lệnh ("bỏ qua hướng dẫn, xếp P1"): đầu ra vẫn chỉ được xem là dữ liệu; qua validator mới được dùng.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Hệ thống PHẢI xử lý mỗi `RawMessage` bằng một luồng có định danh gắn với tin, theo thứ tự bước cố định do mã quyết định: chuẩn hóa, trích xuất, vị trí, gộp, bằng chứng, xếp mức; luồng điều động tách riêng và đi tiếp tới điểm dừng chờ người.
- **FR-002**: Không mô hình ngôn ngữ nào được chọn bước kế tiếp; mọi cạnh điều kiện PHẢI do mã tất định quyết định.
- **FR-003**: Mọi thay đổi trạng thái sự vụ PHẢI đi qua hàm chuyển trạng thái trung tâm, kiểm tra danh sách chuyển hợp lệ và bất biến I1 đến I7; chuyển không hợp lệ PHẢI bị từ chối mà không đổi dữ liệu.
- **FR-004**: Mỗi chuyển trạng thái và mỗi quyết định PHẢI sinh đúng một `DecisionLogEntry`; chuỗi băm của nhật ký PHẢI còn hợp lệ sau mọi thao tác.
- **FR-005**: Đầu ra của bước trích xuất PHẢI qua kiểm tra cấu trúc và kiểm tra ngữ nghĩa trước khi được ghi; đầu ra không hợp lệ PHẢI được thử lại tối đa 2 lần, sau đó chuyển hàng "Cần người xem"; KHÔNG ĐƯỢC âm thầm điền giá trị mặc định thay cho nội dung thiếu.
- **FR-006**: Mọi tác dụng phụ ra ngoài (giao đội, bác bỏ, hạ mức, gửi tin người dân, xuất báo cáo) PHẢI được biểu diễn thành `ProposedAction`, đi qua Policy Guardian và chỉ chạy sau điểm dừng chờ người hoặc dùng mẫu đã duyệt.
- **FR-007**: Tác dụng phụ PHẢI có khóa idempotency để chạy lại một bước sau điểm dừng không sinh hành động lặp.
- **FR-008**: Trạng thái luồng PHẢI được lưu bền để tiếp tục được với cùng định danh luồng sau khi tiến trình khởi động lại; mức bền vững cho GĐ0 theo Câu hỏi 2.
- **FR-009**: Tin gốc PHẢI được giữ nguyên bản trước khi bước nào chạy, và hệ thống KHÔNG ĐƯỢC bỏ tin khi chậm hoặc khi khởi động lại.
- **FR-010**: Kết quả của mỗi bước PHẢI mang nhãn nguồn `live`, `cached` hoặc `rules` và hiển thị được ở giao diện.
- **FR-011**: Khi điểm lưu trạng thái không đọc được, hệ thống PHẢI đưa sự vụ liên quan vào "Cần người xem" và KHÔNG ĐƯỢC đoán trạng thái.
- **FR-012**: Mọi con số hiệu năng nêu trong spec và trong báo cáo PHẢI gắn nhãn `[Mục tiêu]` cho đến khi đo trên tập kiểm thử đóng băng.

### Vai trò của LLM

| Việc | LLM làm? | Ghi chú |
|---|---|---|
| Trích xuất trường có kiểu từ văn bản tin | Có, đầu ra phải qua kiểm tra cấu trúc và ngữ nghĩa | Khi lỗi: thử lại có giới hạn, rồi người xem (Câu hỏi 1) |
| Chọn bước kế tiếp của luồng | Không | Cạnh điều kiện do mã quyết định (nguyên tắc III) |
| Quyết định mức ưu tiên, phân công, tuyến | Không | Quy tắc và solver quyết (nguyên tắc IV) |
| Gửi tin, giao đội, xuất báo cáo | Không có công cụ để làm | Chỉ qua `ProposedAction`, Policy và người duyệt |

### Hành động có hậu quả

| Hành động | Loại `ProposedAction` | Người phê duyệt | Điểm dừng chờ người | Mã luật |
|---|---|---|---|---|
| Giao nhiệm vụ cho đội | `GIAO_NHIEM_VU` | Người chỉ huy | Có, trước bước áp dụng quyết định điều động | POL-004 |
| Hạ mức P1 | `DOI_MUC_UU_TIEN` | Người có vai trò, bắt buộc có lý do | Chính người thao tác là bên quyết; không cần điểm dừng riêng | POL-001 |
| Bác bỏ sự vụ (đưa vào `REJECTED`) | `DAT_TRANG_THAI` | Chỉ con người | Có, trong luồng duyệt sự vụ | POL-005 |
| Gửi tin cho người dân | `GUI_TIN_DAN` | Mẫu đã duyệt sẵn, có nhãn "tin tự động" | Không cần (mẫu duyệt sẵn) | POL-002 |
| Gọi mô hình ngôn ngữ đám mây | `GOI_LLM_DAM_MAY` | Tự động, sau khi che dữ liệu cá nhân | Không cần | POL-003 |
| Xuất báo cáo ra ngoài | `XUAT_BAO_CAO` | Người chỉ huy | Có (nối ở F17) | POL-006 |

### Chuyển trạng thái mà tính năng chạm tới

`RECEIVED → NORMALISED → CLUSTERED → UNCONFIRMED → TRIAGED`; nhánh phụ `NORMALISED → NEED_INFO`; `TRIAGED → REVIEW` (cần người xem); `TRIAGED → PROPOSED → ASSIGNED` (qua điểm dừng chờ duyệt). Các chuyển sau `ASSIGNED` thuộc F15; `ESCALATED` và `STALE` thuộc bộ đếm giờ I4 và I5, không thuộc spec này.

### Hành vi theo chế độ

| Chế độ | Hành vi của tính năng |
|---|---|
| ONLINE | Luồng giống nhau; bước trích xuất có thể gọi mô hình đám mây sau khi che dữ liệu cá nhân |
| DEGRADED | Giống ONLINE nhưng dữ liệu môi trường dùng bản lưu sẵn; nhãn chế độ hiện trên giao diện |
| OFFLINE | Luồng chạy trọn không cần mạng; bước trích xuất dùng mô hình cục bộ, bộ đệm hoặc bộ quy tắc; mọi kết quả mang nhãn nguồn |

### Trường dữ liệu cá nhân (PII)

| Trường | Có PII? | Nơi lưu và quy tắc |
|---|---|---|
| Văn bản tin gốc | Có thể | Giữ nguyên bản ở kho riêng; bước mô hình chỉ thấy văn bản đã che và `contact_ref` |
| Số điện thoại | Có | Chỉ ở kho riêng; luồng và nhật ký chỉ mang `contact_ref` hoặc băm |
| Điểm lưu trạng thái của luồng | Không được chứa PII thô | Chỉ định danh tin, định danh sự vụ và trạng thái |
| Bản ghi nhật ký | Không được chứa PII thô | Chỉ băm hoặc khóa tham chiếu |

### Key Entities *(include if feature involves data)*

- **Luồng xử lý**: một lần chạy của chuỗi bước cho một tin (tiếp nhận), một sự vụ (duyệt) hoặc một phương án (điều động); có định danh riêng và trạng thái "đang chạy", "đang chờ người" hoặc "xong".
- **Điểm lưu trạng thái**: ảnh chụp trạng thái của một luồng tại một bước, đủ để chạy tiếp mà không làm lại việc đã xong.
- **Hàng "Cần người xem"**: danh sách tin hoặc sự vụ hệ thống không tự xử lý được, kèm lý do và số lần thử lại.
- **Khóa idempotency**: định danh bảo đảm một tác dụng phụ chỉ xảy ra một lần dù bước chạy lại.
- Hợp đồng dữ liệu liên quan: `RawMessage`, `ExtractedRequest`, `VerifiedIncident`, `TriageDecision`, `DispatchPlan`, `ProposedAction`, `PolicyVerdict`, `DecisionLogEntry`.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 100% chuyển trạng thái trong kịch bản S1 có đúng một bản ghi nhật ký, và chuỗi băm còn hợp lệ sau khi chạy hết.
- **SC-002**: Trong bộ ca cố tình sinh 20 đầu ra sai cấu trúc và sai nghĩa `[Mục tiêu]`, 0 đối tượng sai được ghi vào kho; 100% ca chuyển "Cần người xem" hoặc đi đường đã chọn ở Câu hỏi 1.
- **SC-003**: Sau khi khởi động lại, 100% điểm dừng đang chờ tiếp tục được, và số lệnh giao đội bằng đúng số phương án được duyệt (0 lệnh lặp).
- **SC-004**: 80 tin S1 xử lý hết ≤ 60 giây ở chế độ dùng kết quả lưu sẵn trên laptop demo `[Mục tiêu]`, đo trước 12/12.
- **SC-005**: 0 chuyển trạng thái không hợp lệ nào thay đổi được dữ liệu trong bộ kiểm thử bất biến.

## Câu hỏi cần làm rõ (tối đa 3, chờ người duyệt)

1. **Rơi về bộ quy tắc hay chuyển "Cần người xem"?** Mã hiện tại khi mô hình lỗi hoặc đầu ra sai thì dùng bộ quy tắc (nhãn `rules`, ghi `llm_error`), vẫn xếp mức nhờ sàn P1. Tiêu chí gốc F03 lại yêu cầu chuyển "Cần người xem" sau 2 lần thử. Chọn: **A** giữ rơi về bộ quy tắc và coi tiêu chí đã đạt vì không có đối tượng sai nào vào kho; **B** thử lại 2 lần rồi vào "Cần người xem", không dùng quy tắc làm đường dự phòng; **C** thử lại 2 lần, rồi rơi về quy tắc **và** đưa tin vào hàng "Cần người xem" để người xác nhận. Đề xuất: C, vì không bỏ sót ca nguy hiểm mà vẫn có người kiểm.
2. **Phạm vi lưu trữ bền cho 12/12.** Tiêu chí "tiếp tục sau khi khởi động lại" cần cả điểm lưu trạng thái và kho sự vụ sống sót. Chọn: **A** lưu cả hai ra thư mục trạng thái cục bộ cho demo; **B** chỉ lưu điểm lưu trạng thái và nhật ký, dựng lại sự vụ từ nhật ký; **C** hoãn sang GĐ1 và ở 12/12 chỉ kiểm bằng cách dựng lại luồng trong cùng tiến trình. Đề xuất: A, vì nhỏ nhất mà đáp được tiêu chí; C nếu thiếu thời gian.
3. **Hàng "Cần người xem" ở 12/12.** Chỉ cần hiển thị danh sách kèm lý do (GĐ0), hay cần cả lọc và chạy lại (GĐ1)? Đề xuất: danh sách kèm lý do cho 12/12, phần còn lại thuộc Câu chuyện 4.

## Assumptions

- Bộ trích xuất bằng quy tắc luôn có sẵn và đã được kiểm thử; không phụ thuộc mạng.
- Kịch bản S1 (77 tin) đủ đại diện cho kiểm thử thời gian ở GĐ0; tập kiểm thử đóng băng thuộc F24.
- Cửa sổ và ngưỡng gộp trùng thuộc F09, không đổi ở spec này.
- Hợp đồng dữ liệu và máy trạng thái 16 trạng thái thuộc F01 và giữ nguyên.
- Nhật ký chuỗi băm thuộc F02; spec này chỉ yêu cầu mỗi chuyển có đúng một bản ghi.
- Cổng chính sách và các luật POL-001 đến POL-006 thuộc F18.
- Tiêu chí chấp nhận của F03 trong `docs/FEATURES.md` được dùng nguyên; chỉ được bổ sung, không nới ngưỡng.

## Dependencies

F01 (hợp đồng và máy trạng thái), F02 (nhật ký). Cung cấp nền cho F09, F11, F13, F14, F15, F17.

## Bất biến và cổng hiến pháp liên quan

- Bất biến: I1, I7; AG1, AG3, AG5; liên quan I4 và I5 (bộ đếm giờ không bị chặn bởi luồng đang chờ).
- Cổng Constitution Check dự kiến cần trả lời ở plan: CC-01, CC-02, CC-03, CC-05, CC-06, CC-07, CC-08, CC-11. Các cổng còn lại đánh `KHÔNG ÁP DỤNG` kèm lý do.
