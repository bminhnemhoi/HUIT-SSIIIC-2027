# Feature Specification: F19 — Chế độ vận hành ONLINE, DEGRADED, OFFLINE

**Feature Branch**: `spec/F19-operating-modes`

**Created**: 2026-12-10

**Status**: Draft, chờ @bminhnemhoi duyệt theo `docs/FEATURES.md` mục 5.4

**Giai đoạn**: GĐ0 (Vòng Loại 12/12/2026) cho công tắc tay; GĐ1 (08/01/2027) cho tự phát hiện bằng nhịp kiểm tra; nút biên cấp xã thuộc F34 (GĐ2+)

**Cỡ / phụ trách gợi ý**: M / Backend và điều phối, phối hợp Frontend và bản đồ (chưa giao người, chờ duyệt)

**Input**: User description: "F19 — Trạng thái chế độ toàn cục; công tắc tay ở GĐ0, tự phát hiện bằng nhịp kiểm tra ở GĐ1. Mỗi chế độ quy định mô hình (đám mây hay cục bộ), nguồn dữ liệu môi trường (trực tiếp hay lưu sẵn) và kênh còn dùng; thứ tự xuống cấp định sẵn; nhãn chế độ trên giao diện." Nguồn: `docs/FEATURES.md` mục F19; hiến pháp nguyên tắc VII và VIII; ADR-0006; `docs/kien-truc/README.md` mục 7.

## Hiện trạng trên nhánh `feat/khung-du-an` (commit `f79e2cc`)

Đã kiểm bằng cách đọc mã và chạy hệ thống ở chế độ OFFLINE ngày 10/12/2026: kiểm thử 229 bài qua, phát lại S1 chạy hết không lỗi.

| Đã có | Còn thiếu so với tiêu chí chấp nhận |
|---|---|
| Ba chế độ được định nghĩa; chế độ đọc từ cấu hình lúc khởi động, **mặc định OFFLINE** | **Không có công tắc lúc đang chạy.** Muốn đổi chế độ phải sửa cấu hình và khởi động lại |
| Giao diện hiện nhãn chế độ (OFFLINE) và dòng "Mô hình: không dùng mô hình, chỉ bộ quy tắc" ở thanh trạng thái | Không có điều khiển nào để đổi chế độ trên giao diện; không có bản ghi nhật ký khi chế độ đổi |
| Chế độ chỉ tác động ở hai chỗ: OFFLINE chặn mọi lời gọi mô hình đám mây (rơi về bộ quy tắc, ghi lý do); chỉ ONLINE mới được leo lên mô hình lớn khi độ tin cậy thấp | **DEGRADED chưa có hành vi riêng**: hiện chỉ là "không phải ONLINE". Bảng chế độ trong tài liệu kiến trúc (đám mây cho văn bản ngắn, phần còn lại cục bộ, dữ liệu lưu sẵn) chưa được hiện thực |
| Mọi kết quả trích xuất mang nhãn nguồn `live`, `cached` hoặc `rules` và nhãn này hiện ở dữ liệu sự vụ | **Chưa có bộ đệm kết quả mô hình dựng sẵn cho demo**: thư mục `data/cache` chưa tồn tại, nên OFFLINE hiện chỉ cho kết quả `rules`. Tạo bộ đệm cần chạy mô hình cục bộ qua lệnh phát lại với tùy chọn làm nóng bộ đệm |
| Chính sách POL-003 chặn số điện thoại và email chưa che trước khi gọi mô hình đám mây; kiểm thử "không gọi đám mây khi OFFLINE" đã có | Chưa có kiểm thử chạy cả kịch bản S1 với mạng bị chặn ở phía hệ thống; chưa đo tin chưa có trong bộ đệm được xử lý bằng mô hình cục bộ trong bao lâu |
| Phát lại S1 ở OFFLINE chạy hết, nhật ký hợp lệ | Máy phát triển chưa cài trình chạy mô hình cục bộ; mô hình cục bộ chính thức (theo ADR-0006) chưa được kéo về; thời gian 20 đến 40 giây mỗi tin trong ADR mới là ước tính chưa đo |

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Bàn trực chạy hết kịch bản khi rút mạng [GĐ0] (Ưu tiên story: Cao)

Trong buổi demo, mạng hội trường có thể chập chờn. Người điều khiển demo rút mạng và kịch bản vẫn chạy hết, trung thực về nguồn của từng kết quả.

**Why this priority**: Bất biến AG7 và nguyên tắc VII: lát cắt demo phải chạy đầu–cuối khi không có mạng. Đây là điểm thuyết phục nhất về tính sẵn sàng cho vùng lũ.

**Independent Test**: Bật OFFLINE, chặn mọi kết nối ra ngoài, phát S1, rồi duyệt từng kết quả để xem nhãn.

**Acceptance Scenarios**:

1. **Given** bật OFFLINE và rút mạng, **When** phát S1 đầu–cuối, **Then** lát cắt chạy hết không lỗi và mọi kết quả mô hình mang nhãn `cached`, `live` hoặc `rules`.
2. **Given** OFFLINE, **When** hệ thống chạy, **Then** không có kết nối nào tới dịch vụ ngoài mạng nội bộ được thiết lập (kiểm bằng cách chặn mạng và đếm lời gọi).
3. **Given** mạng bị rút giữa chừng khi đang chạy ONLINE, **When** một lời gọi mô hình đám mây thất bại, **Then** tin không bị mất, hệ thống rơi về mô hình cục bộ hoặc bộ quy tắc, nhãn nguồn phản ánh đúng đường đã dùng và việc rơi được ghi nhật ký.

---

### User Story 2 - Người có thẩm quyền đổi chế độ bằng công tắc tay [GĐ0] (Ưu tiên story: Cao)

Cán bộ trực hoặc người điều khiển demo đổi chế độ khi cần, thấy ngay kết quả trên giao diện, và việc đổi được ghi lại.

**Why this priority**: Đổi chế độ thay đổi dữ liệu có đi ra ngoài hay không (ONLINE cho phép gửi văn bản đã che lên đám mây), nên không thể để chỉ là một biến cấu hình sửa tay.

**Independent Test**: Đổi chế độ từ giao diện bằng các tài khoản vai trò khác nhau, kiểm tra quyền, nhãn trên giao diện và nhật ký.

**Acceptance Scenarios**:

1. **Given** hệ thống đang chạy ở một chế độ, **When** người có quyền đổi sang chế độ khác, **Then** nhãn chế độ trên mọi màn hình cập nhật ≤ 2 giây `[Mục tiêu]` và nhật ký có đúng một bản ghi gồm ai đổi, từ chế độ nào sang chế độ nào, lúc nào.
2. **Given** người không có quyền đổi chế độ, **When** cố đổi, **Then** bị từ chối, chế độ không đổi, nhật ký ghi lần thử. [NEEDS CLARIFICATION: xem Câu hỏi 1 về ai được đổi và theo hướng nào]
3. **Given** đổi sang OFFLINE khi đang có tin chờ gọi mô hình đám mây, **When** chế độ đổi, **Then** các tin đó không bị mất mà được xử lý bằng đường còn dùng được ở OFFLINE.
4. **Given** hai người đổi chế độ gần như cùng lúc, **When** cả hai lệnh tới, **Then** kết quả cuối cùng rõ ràng, cả hai lần đổi đều có bản ghi nhật ký.
5. **Given** khởi động lại hệ thống, **When** hệ thống lên, **Then** chế độ khởi đầu là chế độ cấu hình mặc định (OFFLINE), không phải chế độ cuối cùng trước khi tắt, và nhãn hiển thị đúng.

---

### User Story 3 - Tin chưa có trong bộ đệm vẫn xử lý được khi OFFLINE [GĐ0] (Ưu tiên story: Cao)

Giám khảo nhắn một tin mới chưa từng có trong bộ đệm khi đang OFFLINE. Hệ thống phải xử lý được bằng mô hình cục bộ và nói rõ đó là kết quả trực tiếp, chậm hơn.

**Why this priority**: Đây là khoảnh khắc "giám khảo nhắn một tin" của buổi demo; nếu hệ thống chỉ trả kết quả lưu sẵn thì mất tính thuyết phục.

**Independent Test**: Ở OFFLINE, gửi một tin chưa có trong bộ đệm trên máy demo, đo thời gian và kiểm tra nhãn.

**Acceptance Scenarios**:

1. **Given** OFFLINE và một tin chưa có trong bộ đệm, **When** tin đến, **Then** tin được trích xuất bằng mô hình cục bộ trong ≤ 60 giây `[Mục tiêu]`, giao diện hiện nhãn `live` cùng `OFFLINE` và tin hiển thị là đang xử lý trong lúc chờ.
2. **Given** mô hình cục bộ không khả dụng hoặc quá thời gian, **When** tin đến, **Then** hệ thống rơi về bộ quy tắc, nhãn là `rules`, tin vẫn vào hàng đợi và có ghi lý do.
3. **Given** một tin đã được xử lý bằng mô hình cục bộ, **When** cùng nội dung tới lần hai, **Then** kết quả lấy từ bộ đệm với nhãn `cached`.

---

### User Story 4 - Tự chuyển chế độ khi mất kết nối [GĐ1] (Ưu tiên story: Trung bình)

Ở Chung kết, hệ thống tự phát hiện mất mạng và hạ chế độ, không đợi người bấm, và không "nhấp nháy" khi mạng chập chờn.

**Why this priority**: Cần cho kịch bản diễn tập rút mạng ở Chung kết, nhưng không chặn demo 12/12.

**Independent Test**: Giả lập mất kết nối ra ngoài và theo dõi chế độ cùng nhật ký.

**Acceptance Scenarios**:

1. **Given** nhịp kiểm tra kết nối thất bại ba lần liên tiếp, **When** hệ thống phát hiện, **Then** tự chuyển sang DEGRADED hoặc OFFLINE và ghi nhật ký với lý do "tự phát hiện".
2. **Given** mạng chập chờn (lúc có lúc mất), **When** nhịp kiểm tra thay đổi liên tục, **Then** hệ thống không đổi chế độ liên tục; chỉ quay lại chế độ cao hơn sau một khoảng ổn định đã cấu hình và có người xác nhận.
3. **Given** hệ thống tự hạ chế độ, **When** bàn trực nhìn giao diện, **Then** thấy rõ chế độ hiện tại, lý do và thời điểm chuyển.

---

### User Story 5 - DEGRADED có hành vi rõ ràng [GĐ1] (Ưu tiên story: Trung bình)

Khi mạng yếu (chỉ có 4G), hệ thống dùng đám mây cho phần nhẹ và cục bộ cho phần còn lại, thay vì "tất cả hoặc không gì".

**Why this priority**: Phản ánh đúng thực tế vùng lũ; nhưng cần số đo để chọn ngưỡng.

**Independent Test**: Ở DEGRADED, gửi cả tin ngắn và tin dài, kiểm tra tin nào đi đường nào.

**Acceptance Scenarios**:

1. **Given** DEGRADED, **When** có tin ngắn và tin dài, **Then** mỗi tin đi đúng đường theo quy tắc đã định ở Câu hỏi 2 và nhãn nguồn phản ánh đúng.

---

### Edge Cases

- Cấu hình yêu cầu ONLINE nhưng không có khóa hay máy khách đám mây: hệ thống chạy như không có mô hình đám mây, nhãn chế độ nói rõ "ONLINE (không có mô hình đám mây)", không im lặng giả vờ ONLINE.
- Bộ đệm bị lỗi thời sau khi đổi lời nhắc hoặc mô hình: không dùng nhầm kết quả cũ; khóa bộ đệm đổi theo phiên bản (đã có theo ADR-0006).
- Chuyển OFFLINE đúng lúc quá tải: hệ thống được phép chậm hơn nhưng KHÔNG ĐƯỢC bỏ tin và KHÔNG ĐƯỢC tắt bất biến an toàn.
- Mô hình cục bộ chạy quá chậm trên máy yếu (demo): hệ thống hiển thị thời gian chờ ước tính thay vì treo giao diện.
- Văn bản có số điện thoại hoặc email lọt qua bước che ở ONLINE: Policy chặn lời gọi đám mây và tin rơi về bộ quy tắc (đã có POL-003); mọi chế độ đều giữ nguyên quy tắc này.
- Người dùng tưởng nhãn `cached` là kết quả trực tiếp: giao diện PHẢI phân biệt rõ `live`, `cached`, `rules` bằng chữ, không chỉ bằng màu.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Hệ thống PHẢI có một trạng thái chế độ vận hành toàn cục, một trong ONLINE, DEGRADED, OFFLINE, và mọi thành phần PHẢI đọc cùng một giá trị.
- **FR-002**: Mỗi chế độ PHẢI quy định rõ mô hình trích xuất được dùng, nguồn dữ liệu môi trường (trực tiếp hay lưu sẵn) và các kênh còn dùng, theo bảng "Hành vi theo chế độ"; thứ tự xuống cấp PHẢI định sẵn và theo kiến trúc.
- **FR-003**: Ở GĐ0, một người có thẩm quyền PHẢI đổi được chế độ bằng công tắc tay trên giao diện và qua giao diện lập trình, không cần khởi động lại.
- **FR-004**: Mỗi lần đổi chế độ (tay hay tự động) PHẢI sinh đúng một bản ghi nhật ký chứa chế độ cũ, chế độ mới, người hoặc tác nhân đổi và lý do; đổi chế độ được coi là hành động có hậu quả và PHẢI đi qua cổng chính sách. [NEEDS CLARIFICATION: xem Câu hỏi 1 về quyền theo hướng đổi]
- **FR-005**: Ở OFFLINE hệ thống KHÔNG ĐƯỢC thiết lập kết nối nào ra ngoài mạng nội bộ; PHẢI chạy trọn lát cắt S1 bằng mô hình cục bộ, bộ đệm và bộ quy tắc.
- **FR-006**: Mọi kết quả của mô hình PHẢI mang nhãn nguồn `live`, `cached` hoặc `rules` và mọi màn hình PHẢI hiện nhãn chế độ toàn cục; nhãn PHẢI bằng chữ, nhìn thấy được.
- **FR-007**: Chế độ KHÔNG ĐƯỢC làm tắt bất biến an toàn: phê duyệt của người, cổng chính sách, nhật ký chuỗi băm và việc không gửi dữ liệu cá nhân thô ra bên ngoài PHẢI đúng ở cả ba chế độ.
- **FR-008**: Khi lời gọi mô hình đám mây thất bại, hệ thống KHÔNG ĐƯỢC bỏ tin; PHẢI rơi về đường còn dùng được theo thứ tự định sẵn và ghi nhật ký lý do.
- **FR-009**: Khi chế độ đổi, các tin đã nhận nhưng chưa xử lý xong PHẢI được xử lý tiếp theo chế độ mới; tin đã xử lý không bị xử lý lại.
- **FR-010**: Khi khởi động, chế độ PHẢI là chế độ cấu hình mặc định; nhãn PHẢI phản ánh đúng chế độ hiệu lực, kể cả khi chế độ được yêu cầu không đạt được (ví dụ thiếu mô hình đám mây).
- **FR-011**: Ở GĐ1, hệ thống PHẢI tự phát hiện mất kết nối bằng nhịp kiểm tra và tự hạ chế độ sau ba lần thất bại liên tiếp; PHẢI có cơ chế chống đổi liên tục và việc quay lại chế độ cao hơn PHẢI do người xác nhận. [GĐ1]
- **FR-012**: Bộ đệm kết quả mô hình PHẢI có thể dựng sẵn từ một lần chạy có mô hình thật, lưu cùng bộ dữ liệu demo (chỉ chứa dữ liệu tổng hợp, không PII) và PHẢI mang nhãn rõ khi dùng.
- **FR-013**: Mọi chỉ tiêu số trong spec này gắn nhãn `[Mục tiêu]` cho tới khi đo trên máy demo và tập kiểm thử đóng băng (AG8).

### Hành vi theo chế độ

| Chế độ | Mô hình trích xuất | Dữ liệu môi trường | Kênh còn dùng | Nhãn trên giao diện |
|---|---|---|---|---|
| ONLINE | Mô hình đám mây nhỏ sau khi che PII; ca khó lên mô hình lớn; có mô hình cục bộ làm dự phòng | Trực tiếp hoặc lưu sẵn | Mọi kênh | ONLINE |
| DEGRADED | Theo Câu hỏi 2 (GĐ0: như ONLINE nhưng không leo lên mô hình lớn; GĐ1: đám mây cho tin ngắn, phần còn lại cục bộ) | Lưu sẵn | Bot nếu có, form cục bộ | DEGRADED |
| OFFLINE | Mô hình cục bộ, bộ đệm, bộ quy tắc; không gọi đám mây | Lưu sẵn | Form cục bộ, trình phát lại | OFFLINE |

Thứ tự hy sinh khi quá tải hoặc xuống cấp theo kiến trúc: tắt bước viết lý do dài; giảm tỷ lệ lên mô hình lớn; gộp lô trích xuất; dùng mô hình cục bộ cho phần vượt trần. Bất biến không bao giờ bị tắt.

### Vai trò của LLM

| Việc | LLM làm? | Ghi chú |
|---|---|---|
| Trích xuất trường có kiểu | Có, đường đi theo chế độ | Đầu ra qua kiểm tra cấu trúc và ngữ nghĩa (F03) |
| Quyết định đổi chế độ | Không | Người hoặc nhịp kiểm tra tất định |
| Chọn mô hình nhỏ hay lớn | Không | Ngưỡng tin cậy và chế độ do mã quyết định |

### Hành động có hậu quả

| Hành động | Loại `ProposedAction` | Người phê duyệt | Điểm dừng chờ người | Mã luật |
|---|---|---|---|---|
| Đổi chế độ bằng tay | Cần loại hành động mới trong hợp đồng (thay đổi hợp đồng, xem Assumptions) | Người có thẩm quyền theo Câu hỏi 1 | Người thao tác chính là bên quyết | Luật mới cần thêm (theo skill `them-luat-chinh-sach`) |
| Gọi mô hình đám mây (ONLINE, DEGRADED) | `GOI_LLM_DAM_MAY` | Tự động sau khi che PII | Không cần | POL-003 |
| Tự hạ chế độ (GĐ1) | Như trên | Tác nhân hệ thống, có nhật ký, người xác nhận khi quay lại | Có khi quay lại | Luật mới |

### Chuyển trạng thái mà tính năng chạm tới

Không chuyển trạng thái sự vụ nào. Tính năng quản lý một trạng thái toàn cục (chế độ vận hành) và ảnh hưởng tới đường xử lý của bước trích xuất.

### Trường dữ liệu cá nhân (PII)

| Trường | Có PII? | Nơi lưu và quy tắc |
|---|---|---|
| Chế độ hiện tại và lịch sử đổi | Không | Mã người đổi, thời điểm, lý do |
| Văn bản gửi mô hình đám mây | Có thể | Chỉ văn bản đã che SĐT và email; POL-003 chặn nếu còn |
| Bộ đệm kết quả mô hình | Không được chứa PII | Khóa theo băm của văn bản đã che; chỉ chứa dữ liệu tổng hợp trong repo |

### Key Entities *(include if feature involves data)*

- **Chế độ vận hành**: giá trị toàn cục (ONLINE, DEGRADED, OFFLINE), cùng thời điểm và nguyên nhân của lần đổi gần nhất.
- **Lần đổi chế độ**: bản ghi ai đổi, từ gì sang gì, vì sao, tay hay tự động.
- **Nhịp kiểm tra kết nối** (GĐ1): chuỗi kết quả kiểm tra liên tiếp dùng để quyết định hạ chế độ.
- **Bộ đệm kết quả mô hình**: kết quả trích xuất đã có, khóa theo phiên bản lời nhắc, mô hình và văn bản đã che.
- Hợp đồng dữ liệu liên quan: cấu hình; nhãn nguồn của `ExtractedRequest` và `TriageDecision`; `ProposedAction`; `PolicyVerdict`; `DecisionLogEntry`.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 100% kết quả mô hình trong lần phát S1 ở OFFLINE mang một trong ba nhãn nguồn, và kịch bản chạy hết không lỗi khi mạng bị chặn.
- **SC-002**: 0 kết nối ra ngoài mạng nội bộ ở OFFLINE trong lần chạy S1 với mạng bị chặn.
- **SC-003**: 100% lần đổi chế độ có đúng một bản ghi nhật ký và chuỗi băm còn hợp lệ.
- **SC-004**: Nhãn chế độ trên giao diện cập nhật ≤ 2 giây sau khi đổi `[Mục tiêu]`.
- **SC-005**: Tin chưa có trong bộ đệm ở OFFLINE được trích xuất bằng mô hình cục bộ ≤ 60 giây trên máy demo `[Mục tiêu]`, đo thật trước 12/12; nếu không đạt thì áp dụng Câu hỏi 3.
- **SC-006**: 0 tin bị mất khi đổi chế độ giữa lúc đang xử lý (bộ ca có ít nhất 20 tin chạy qua một lần đổi chế độ `[Mục tiêu]`).

## Câu hỏi cần làm rõ (tối đa 3, chờ người duyệt)

1. **Ai được đổi chế độ, theo hướng nào?** Hạ chế độ (về OFFLINE) là hướng an toàn vì chặn dữ liệu đi ra ngoài; nâng lên ONLINE làm mở đường gửi văn bản đã che lên đám mây. Chọn: **A** chỉ người chỉ huy hoặc quản trị đổi theo cả hai hướng; **B** cán bộ trực được hạ xuống OFFLINE, nhưng nâng lên ONLINE chỉ chỉ huy hoặc quản trị; **C** người điều khiển demo đổi tự do cả hai hướng ở GĐ0 vì chỉ dùng dữ liệu tổng hợp. Đề xuất: B, vì hạ là việc cần nhanh khi mất mạng, còn nâng là việc mở đường dữ liệu và cần có người chịu trách nhiệm.
2. **DEGRADED ở GĐ0 nghĩa là gì?** Mã hiện chỉ coi là "không phải ONLINE" (không leo lên mô hình lớn). Tài liệu kiến trúc mô tả khác: đám mây cho tin ngắn, phần còn lại cục bộ. Chọn: **A** GĐ0 giữ như mã hiện tại (đám mây nhỏ, không leo mô hình lớn, dữ liệu lưu sẵn), phân đường theo độ dài tin để GĐ1; **B** hiện thực ngay phân đường theo độ dài ở GĐ0. Đề xuất: A, vì chưa có số đo để chọn ngưỡng độ dài và 12/12 không cần.
3. **Nếu mô hình cục bộ chọn theo ADR-0006 không đạt ≤ 60 giây `[Mục tiêu]` mỗi tin trên máy demo thì sao?** Thời gian 20 đến 40 giây trong ADR là ước tính chưa đo. Chọn: **A** chấp nhận mô hình nhỏ hơn cho demo, ghi rõ trong báo cáo và nhãn; **B** giữ mô hình lớn hơn và nói rõ tốc độ khi trình diễn, chỉ chạy 1 đến 2 tin trực tiếp (đúng như ADR); **C** dùng bộ đệm cho mọi tin và bỏ tin trực tiếp. Đề xuất: B, đúng tinh thần ADR-0006 (chỉ 1 đến 2 tin chạy trực tiếp, còn lại dùng bộ đệm có nhãn).

## Assumptions

- Chế độ mặc định khi khởi động là OFFLINE (đúng cấu hình hiện có), vì đây là chế độ an toàn nhất về dữ liệu.
- Hợp đồng `ProposedAction` hiện chưa có loại hành động cho việc đổi chế độ; thêm loại mới là thay đổi hợp đồng dữ liệu và PHẢI cập nhật kiểm thử hợp đồng và mọi bên tiêu thụ trong cùng thay đổi (nguyên tắc II). Việc này làm ở plan, phối hợp F01 và F18.
- Dữ liệu môi trường (lớp ngập, mưa) ở GĐ0 đều là dữ liệu lưu sẵn, nên khác biệt giữa "trực tiếp" và "lưu sẵn" của nguồn môi trường chưa có tác động thực tế ở 12/12; nguồn trực tiếp thuộc F22 (GĐ1).
- Kênh nhắn tin thuộc F05 (Tiến đang soạn); spec này chỉ yêu cầu hệ thống biết kênh nào còn dùng theo chế độ.
- Việc dựng bộ đệm cho demo (FR-012) chạy một lần trên máy có mô hình cục bộ; cách chạy thuộc plan và tasks.
- Tiêu chí chấp nhận gốc của F19 trong `docs/FEATURES.md` được dùng nguyên; chỉ được bổ sung.

## Dependencies

F07 (trích xuất, bộ đệm và nhãn nguồn), F12 (giao diện bàn trực), F18 (Policy), F02 (nhật ký), F26 (vai trò để phân quyền đổi chế độ). Cung cấp nền cho F34 (nút biên).

## Bất biến và cổng hiến pháp liên quan

- Bất biến: AG6, AG7; liên quan AG3 (hành động có hậu quả), AG8 (không trình bày mục tiêu như kết quả).
- Cổng Constitution Check dự kiến cần trả lời ở plan: CC-01, CC-02 (hợp đồng mới), CC-05, CC-06, CC-07, CC-08, CC-09 (nếu thêm thư viện cho nhịp kiểm tra), CC-11, CC-12.
