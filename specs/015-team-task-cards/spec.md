# Feature Specification: F15 — Thẻ nhiệm vụ cho đội cứu hộ

**Feature Branch**: `spec/F15-team-task-cards`

**Created**: 2026-12-10

**Status**: Draft, chờ @bminhnemhoi duyệt theo `docs/FEATURES.md` mục 5.4

**Giai đoạn**: GĐ0 (Vòng Loại 12/12/2026, mô phỏng trên giao diện hiện trường); GĐ1 (08/01/2027, bốn nút qua kênh nhắn tin thật); GĐ2+ là ứng dụng hiện trường (F29)

**Cỡ / phụ trách gợi ý**: S / Backend và điều phối (chưa giao người, chờ duyệt)

**Input**: User description: "F15 — Thẻ nhiệm vụ cho đội cứu hộ: sau khi chỉ huy duyệt và Policy cho phép, đội nhận một thẻ gồm tọa độ, Plus Code, địa chỉ mới và cũ, số người, nhóm dễ tổn thương, nguy hiểm đã biết, phương tiện, tuyến, số liên lạc chỉ cho đội được giao. Bốn nút Nhận, Đã tới, Đã đưa ra an toàn, Không tiếp cận được cập nhật trạng thái." Nguồn: `docs/FEATURES.md` mục F15; hiến pháp nguyên tắc I, V, VIII, XII; mô tả PR #5 mục "Chưa làm".

## Hiện trạng trên nhánh `feat/khung-du-an` (commit `f79e2cc`)

Đã kiểm bằng cách đọc mã và chạy luồng giao đội qua giao diện lập trình ngày 10/12/2026: đề xuất phương án, từ chối khi cán bộ trực tự duyệt, chỉ huy duyệt.

| Đã có | Còn thiếu so với tiêu chí chấp nhận |
|---|---|
| Sau khi chỉ huy duyệt, sự vụ sang `ASSIGNED`, đội chuyển sang "đang làm nhiệm vụ", người dân nhận tin báo đội đã được phân công | **Chưa có "thẻ nhiệm vụ" như một đối tượng riêng gửi cho đội.** Đội chưa nhận được tọa độ, Plus Code, địa chỉ cũ và mới, nhóm dễ tổn thương, tuyến hay liên lạc |
| Ba nút cập nhật của đội: Nhận → `EN_ROUTE`; Đã đưa ra an toàn → `RESOLVED`; Không tiếp cận được → `BLOCKED` rồi về `TRIAGED` để phân công lại. Mỗi thao tác có bản ghi nhật ký; chỉ đội trưởng hoặc chỉ huy được bấm | **Chưa có nút và sự kiện "Đã tới"** |
| Kiểm tra sự vụ có đúng đang giao cho đội được nêu | **Chưa kiểm người bấm có thuộc đúng đội đó.** Mọi tài khoản đội trưởng đều cập nhật được nhiệm vụ của mọi đội |
| Plus Code đọc được khi người dân gửi mã vào; có sẵn hàm mã hóa tọa độ thành Plus Code; trường `plus_code` có trong `Location` | Hàm mã hóa chưa được dùng để đưa Plus Code lên thẻ; dữ liệu sự vụ trả về cho giao diện chưa có Plus Code |
| Số điện thoại nằm ở kho riêng, mọi nơi chỉ thấy `contact_ref`; giao diện chỉ biết "có liên lạc hay không" | Chưa có đường cho **đội được giao** xem số liên lạc; chưa có kiểm thử khẳng định đội khác không thấy |
| Trang "Hiện trường" trên giao diện web có nút Nhận, báo an toàn, không tiếp cận được | Chưa có khóa idempotency khi gửi thẻ; chưa gửi qua kênh nhắn tin (phụ thuộc F05) |

**Phát hiện chéo cho F16 (Tiến).** Mẫu tin gửi người dân lúc giao đội đang hứa "dự kiến tới trong khoảng N phút" ngay khi đội được phân công, trước khi đội bấm Nhận. Hiến pháp nguyên tắc XII quy định tin gửi người dân "không hứa giờ đến khi đội chưa lên đường". F15 quy định thời điểm (FR-010); nội dung mẫu thuộc F16.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Đội nhận đủ thông tin cần thiết trên một thẻ [GĐ0] (Ưu tiên story: Cao)

Đội trưởng cần mở một thẻ và biết ngay đi đâu, gặp ai, mang gì, cẩn thận điều gì, mà không phải hỏi lại bàn trực.

**Why this priority**: Đây là đoạn cuối của lát cắt dọc: duyệt xong mà đội không nhận được thông tin thì cả chuỗi không có giá trị thực địa.

**Independent Test**: Duyệt một phương án có hai đội, mở danh sách nhiệm vụ của từng đội, kiểm tra từng thẻ có đủ trường bắt buộc.

**Acceptance Scenarios**:

1. **Given** lệnh điều động đã được chỉ huy duyệt và Policy cho phép, **When** hệ thống gửi, **Then** đội nhận đúng một thẻ (có khóa idempotency) chứa đủ trường bắt buộc ở bảng "Trường của thẻ".
2. **Given** phương án chưa được duyệt hoặc Policy chặn, **When** có yêu cầu gửi thẻ, **Then** không thẻ nào được tạo và nhật ký ghi việc bị chặn.
3. **Given** bước gửi bị chạy lại (khởi động lại, thử lại), **When** lệnh giống hệt đến lần hai, **Then** đội vẫn chỉ có một thẻ cho sự vụ đó.
4. **Given** sự vụ được cập nhật sau khi thẻ đã gửi (đổi vị trí, thêm người dễ tổn thương), **When** cập nhật xảy ra, **Then** đội thấy thẻ được cập nhật và biết nội dung nào vừa đổi.

---

### User Story 2 - Bốn nút cập nhật trạng thái hiện trường [GĐ0] (Ưu tiên story: Cao)

Đội trưởng báo tiến độ chỉ bằng bốn nút, đủ cho bàn trực theo dõi mà không cần gọi điện.

**Why this priority**: Bàn trực chỉ chốt được "đã có người nhận trách nhiệm" (chỉ số TTO) khi đội báo lại. Ở 12/12 các nút được mô phỏng trên giao diện hiện trường.

**Independent Test**: Với một sự vụ đã giao, bấm lần lượt từng nút bằng tài khoản đội trưởng của đúng đội và kiểm tra trạng thái sự vụ cùng nhật ký.

**Acceptance Scenarios**:

1. **Given** đội bấm "Nhận", **When** hệ thống nhận, **Then** sự vụ chuyển `ASSIGNED → EN_ROUTE`.
2. **Given** đội bấm "Đã tới", **When** hệ thống nhận, **Then** hệ thống ghi thời điểm đội tới nơi vào sự vụ và nhật ký, và bàn trực nhìn thấy mốc này. [NEEDS CLARIFICATION: xem Câu hỏi 1 về việc "Đã tới" có phải là trạng thái mới]
3. **Given** đội bấm "Đã đưa ra an toàn", **When** hệ thống nhận, **Then** sự vụ chuyển sang `RESOLVED` và đội trở lại trạng thái sẵn sàng.
4. **Given** đội bấm "Không tiếp cận được" kèm ghi chú, **When** hệ thống nhận, **Then** sự vụ chuyển `BLOCKED` rồi quay về hàng chờ để phân công lại, đội trở lại sẵn sàng, và bàn trực thấy lý do.
5. **Given** đội bấm nút khi sự vụ không ở trạng thái cho phép nút đó (ví dụ bấm "Đã tới" khi chưa "Nhận"), **When** hệ thống nhận, **Then** thao tác bị từ chối kèm thông báo tiếng Việt dễ hiểu và dữ liệu không đổi.

---

### User Story 3 - Chỉ đội được giao mới thấy liên lạc của người dân [GĐ0] (Ưu tiên story: Cao)

Số điện thoại và địa chỉ nhà của người dân là dữ liệu nhạy cảm. Chỉ đội được giao mới được thấy chúng.

**Why this priority**: Nguyên tắc VIII và AG6; sai ở đây là rò rỉ dữ liệu cá nhân của người đang gặp nguy.

**Independent Test**: Giao một sự vụ cho đội A, đăng nhập bằng tài khoản đội B và gọi danh sách nhiệm vụ; kiểm tra không có số liên lạc của sự vụ đó.

**Acceptance Scenarios**:

1. **Given** thẻ giao cho đội A, **When** đội B xem danh sách nhiệm vụ, **Then** đội B không thấy số liên lạc của sự vụ đó.
2. **Given** đội trưởng của đội B, **When** cố bấm "Nhận" cho nhiệm vụ của đội A, **Then** bị từ chối và nhật ký ghi lần thử.
3. **Given** sự vụ đã chuyển sang đội khác (phân công lại), **When** đội cũ mở lại thẻ, **Then** đội cũ không còn thấy số liên lạc.
4. **Given** bất kỳ thao tác nào của F15, **When** xem nhật ký quyết định, **Then** nhật ký không chứa số điện thoại hay địa chỉ thô, chỉ mã tham chiếu.

---

### User Story 4 - Người dân không bị hứa giờ khi đội chưa lên đường [GĐ0] (Ưu tiên story: Trung bình)

Người dân mắc kẹt chờ cứu hộ dễ tuyệt vọng hoặc liều lĩnh nếu bị hứa giờ rồi không có đội đến.

**Why this priority**: Hiến pháp nguyên tắc XII. Chỉ thay đổi thời điểm gửi tin, không cần cơ chế mới.

**Independent Test**: Duyệt giao đội rồi đọc tin gửi người dân trong hộp thư gửi đi; sau đó bấm "Nhận" và đọc tin tiếp theo.

**Acceptance Scenarios**:

1. **Given** chỉ huy vừa duyệt giao đội, **When** hệ thống gửi tin cho người dân, **Then** tin xác nhận đã phân công nhưng không nêu thời gian đến.
2. **Given** đội vừa bấm "Nhận", **When** hệ thống gửi tin tiếp theo, **Then** tin báo đội đang trên đường, có nhãn "tin tự động".

---

### User Story 5 - Thẻ gửi qua kênh nhắn tin thật [GĐ1] (Ưu tiên story: Trung bình)

Ở Chung kết, đội nhận thẻ và bấm bốn nút ngay trong ứng dụng nhắn tin quen dùng, không cần mở giao diện web.

**Why this priority**: Phụ thuộc F05 (kênh nhắn tin) nên chưa thể bắt buộc ở 12/12.

**Independent Test**: Gửi thẻ tới một tài khoản thử và bấm từng nút từ ứng dụng nhắn tin.

**Acceptance Scenarios**:

1. **Given** kênh nhắn tin của đội đã được liên kết, **When** thẻ được gửi, **Then** đội nhận thẻ trong ứng dụng nhắn tin và bốn nút cập nhật cùng trạng thái như trên giao diện hiện trường.
2. **Given** kênh nhắn tin không khả dụng, **When** gửi thẻ, **Then** thẻ vẫn xem được ở giao diện hiện trường và bàn trực được báo là đội chưa nhận qua kênh nhắn tin.

---

### Edge Cases

- Hai đội cùng bấm "Nhận" cho một sự vụ do phân công lại chồng nhau: chỉ đội đang được giao có hiệu lực; đội kia nhận thông báo "nhiệm vụ đã giao đội khác".
- Chỉ huy hủy hoặc đổi phương án sau khi thẻ đã gửi: thẻ cũ bị thu hồi, đội cũ nhận thông báo; thẻ mới chỉ gửi sau khi phương án mới được duyệt.
- Đội mất kết nối lúc bấm nút: ở GĐ0 thao tác thất bại thì báo lỗi rõ ràng, không im lặng; hàng đợi thao tác ngoại tuyến thuộc F29.
- Sự vụ không có tọa độ nhưng có địa chỉ chữ: thẻ hiển thị địa chỉ chữ, ghi rõ "chưa có tọa độ" thay vì để trống hoặc đoán.
- Sự vụ chỉ có Plus Code rút gọn: thẻ hiển thị mã đầy đủ đã khôi phục theo địa bàn, kèm tọa độ.
- Đội trưởng bấm nút hai lần liên tiếp (chạm đúp): chỉ ghi một lần.
- Phương tiện đề xuất (ca nô, đường bộ, đi bộ) không phù hợp với đội được giao: lỗi phát hiện ở bước điều động (F14), không thuộc spec này.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Chỉ sau khi lệnh giao đội được người chỉ huy duyệt và Policy trả `CHO_PHEP`, hệ thống mới được tạo thẻ nhiệm vụ cho đội; khi chưa duyệt hoặc bị chặn, KHÔNG ĐƯỢC tạo thẻ.
- **FR-002**: Mỗi cặp (sự vụ, đội) PHẢI có tối đa một thẻ hiệu lực; gửi lại cùng lệnh PHẢI không tạo thẻ thứ hai (khóa idempotency).
- **FR-003**: Thẻ PHẢI chứa đủ các trường ở bảng "Trường của thẻ"; trường nào chưa có dữ liệu PHẢI hiện rõ là "chưa có", không để trống.
- **FR-004**: Đội PHẢI có bốn thao tác: Nhận, Đã tới, Đã đưa ra an toàn, Không tiếp cận được. Mỗi thao tác PHẢI đi qua hàm chuyển trạng thái trung tâm khi có đổi trạng thái, và PHẢI ghi đúng một bản ghi nhật ký.
- **FR-005**: Thao tác chỉ hợp lệ khi người bấm là **đội trưởng của đúng đội đang được giao sự vụ** hoặc là người chỉ huy; thao tác của đội trưởng đội khác PHẢI bị từ chối và được ghi nhật ký.
- **FR-006**: Số liên lạc của người dân PHẢI chỉ hiện cho bàn trực và đội đang được giao sự vụ; KHÔNG ĐƯỢC xuất hiện cho đội khác, trong nhật ký hay trong dữ liệu gửi ra dịch vụ ngoài. [NEEDS CLARIFICATION: xem Câu hỏi 2 về việc hiện số đầy đủ hay chỉ nút gọi]
- **FR-007**: Khi sự vụ chuyển sang đội khác, đội cũ PHẢI mất quyền xem liên lạc và thao tác với sự vụ đó.
- **FR-008**: Thẻ PHẢI được cập nhật khi dữ liệu sự vụ thay đổi quan trọng (vị trí, số người, nhóm dễ tổn thương) và đội PHẢI thấy được phần thay đổi.
- **FR-009**: Thông báo lỗi hiển thị cho đội PHẢI bằng tiếng Việt có dấu, câu ngắn, nêu rõ việc cần làm.
- **FR-010**: Tin gửi người dân khi giao đội KHÔNG ĐƯỢC nêu giờ đến; chỉ sau khi đội bấm "Nhận" mới được gửi tin "đội đang trên đường". Mọi tin dùng mẫu đã duyệt và có nhãn "tin tự động".
- **FR-011**: Tính năng PHẢI chạy được ở chế độ OFFLINE: thẻ lắp từ dữ liệu đã có, không gọi mô hình ngôn ngữ và không cần mạng ngoài mạng nội bộ của bàn trực.
- **FR-012**: Ở GĐ0 bốn thao tác PHẢI dùng được trên giao diện hiện trường; ở GĐ1 PHẢI dùng được qua kênh nhắn tin thật mà vẫn cùng một bộ quy tắc ở FR-004 và FR-005.

### Trường của thẻ

| Trường | Nguồn | Ghi chú |
|---|---|---|
| Mã phiếu của sự vụ | Sự vụ | Người dân dùng cùng mã để tra cứu |
| Mức ưu tiên và lý do ngắn | `TriageDecision` | Đội thấy vì sao nhiệm vụ này gấp |
| Tọa độ | `Location` | Hoặc "chưa có tọa độ" |
| Plus Code đầy đủ | `Location` | Sinh từ tọa độ khi chưa có |
| Địa chỉ mới (sau 01/07/2025) và địa chỉ cũ người dân dùng | `Location` | Hiện cả hai khi có |
| Số người, nhóm dễ tổn thương | `VerifiedIncident` | Ví dụ người nằm liệt, trẻ sơ sinh |
| Nguy hiểm đã biết | `VerifiedIncident` và sổ bằng chứng | Ví dụ nước đang dâng, nằm trong vùng ngập |
| Phương tiện đề xuất | `Assignment` | Đường bộ, ca nô, đi bộ |
| Tuyến và thời gian đến ước tính | `Assignment` | Chỉ cho đội; không gửi người dân |
| Liên lạc của người báo | Kho dữ liệu cá nhân | Chỉ đội được giao; xem FR-006 |
| Người duyệt và thời điểm duyệt | `DispatchPlan` | Để đội biết lệnh từ đâu |

### Vai trò của LLM

| Việc | LLM làm? | Ghi chú |
|---|---|---|
| Lắp thẻ từ các trường đã có | Không | Mẫu cố định, dữ liệu từ kho |
| Viết lời nhắn hay hướng dẫn tự do cho đội | Không | Tránh nội dung không kiểm soát được |
| Chọn đội, chọn tuyến | Không | Solver quyết (F14) |

### Hành động có hậu quả

| Hành động | Loại `ProposedAction` | Người phê duyệt | Điểm dừng chờ người | Mã luật |
|---|---|---|---|---|
| Gửi thẻ giao việc cho đội | `GIAO_NHIEM_VU` | Người chỉ huy | Có, ở luồng điều động (F03, F14) | POL-004 |
| Gửi tin cho người dân khi giao đội và khi đội lên đường | `GUI_TIN_DAN` | Mẫu đã duyệt sẵn | Không cần | POL-002 |
| Đội cập nhật trạng thái sự vụ | `DAT_TRANG_THAI` | Chính đội trưởng là người quyết, có tên trong nhật ký | Không cần | Không có luật riêng ở GĐ0 |

### Chuyển trạng thái mà tính năng chạm tới

`ASSIGNED → EN_ROUTE`; `EN_ROUTE → RESOLVED`; `EN_ROUTE → BLOCKED → TRIAGED`. Chuyển `PROPOSED → ASSIGNED` thuộc F14. Nếu Câu hỏi 1 chọn phương án B, thêm một trạng thái "đã tới" và phải sửa F01.

### Hành vi theo chế độ

| Chế độ | Hành vi của tính năng |
|---|---|
| ONLINE | Thẻ xem được ở giao diện hiện trường; từ GĐ1 gửi thêm qua kênh nhắn tin |
| DEGRADED | Như ONLINE; kênh nhắn tin có thể chậm, thẻ vẫn xem được ở giao diện hiện trường |
| OFFLINE | Giao diện hiện trường trong mạng nội bộ của bàn trực; mọi thao tác vẫn ghi nhật ký tại chỗ |

### Trường dữ liệu cá nhân (PII)

| Trường | Có PII? | Nơi lưu và quy tắc |
|---|---|---|
| Số điện thoại người báo | Có | Kho riêng; chỉ bàn trực và đội đang được giao thấy; nhật ký chỉ chứa `contact_ref` |
| Địa chỉ nhà, tọa độ | Có | Chỉ hiện trên thẻ của đội đang được giao và bàn trực |
| Nhóm dễ tổn thương (tình trạng sức khỏe) | Có, nhạy cảm | Như trên |
| Thao tác của đội | Không | Mã tài khoản, loại thao tác, thời điểm |

### Key Entities *(include if feature involves data)*

- **Thẻ nhiệm vụ**: bản tóm tắt gửi cho một đội về một sự vụ, có trạng thái hiệu lực hoặc đã thu hồi. Liên quan: `Assignment`, `DispatchPlan`, `VerifiedIncident`.
- **Thao tác đội**: một lần đội bấm một trong bốn nút; gồm tài khoản, thời điểm, ghi chú.
- **Mốc "đã tới"**: thời điểm đội đến nơi, dùng cho báo cáo và đo thời gian xử lý (xem Câu hỏi 1).
- Hợp đồng dữ liệu liên quan: `Assignment`, `ProposedAction`, `PolicyVerdict`, `DecisionLogEntry`, `CitizenMessage`.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 100% lệnh giao đội đã duyệt sinh đúng một thẻ cho đúng đội; 0 thẻ sinh ra khi chưa duyệt hoặc bị chặn.
- **SC-002**: 100% thẻ trong kịch bản S1 có đủ các trường bắt buộc, trừ những trường mà dữ liệu thật sự chưa có và được ghi rõ "chưa có".
- **SC-003**: 0 trường hợp đội khác thấy số liên lạc trong bộ kiểm thử phân quyền gồm ít nhất 3 đội và 5 sự vụ `[Mục tiêu]`.
- **SC-004**: 100% thao tác của người không thuộc đội được giao bị từ chối và được ghi nhật ký trong bộ kiểm thử.
- **SC-005**: Từ lúc đội bấm nút đến lúc bàn trực thấy trạng thái mới ≤ 2 giây `[Mục tiêu]`.
- **SC-006**: 0 tin gửi người dân nêu giờ đến trước khi đội bấm "Nhận".

## Câu hỏi cần làm rõ (tối đa 3, chờ người duyệt)

1. **"Đã tới" là trạng thái hay chỉ là mốc thời gian?** Máy trạng thái hiện có 16 trạng thái và không có "đã tới". Chọn: **A** ghi thành mốc thời gian trên sự vụ và trong nhật ký, không đổi trạng thái; **B** thêm trạng thái mới giữa `EN_ROUTE` và `RESOLVED`, phải sửa F01 và mọi chỗ dùng bảng chuyển. Đề xuất: A, vì không đụng hợp đồng đã có kiểm thử và vẫn đủ để đo thời gian tiếp cận.
2. **Đội được giao thấy số liên lạc đầy đủ hay chỉ có nút gọi?** Chọn: **A** hiện số đầy đủ cho đội được giao khi sự vụ ở `ASSIGNED` hoặc `EN_ROUTE`; **B** chỉ hiện nút gọi qua bàn trực, không lộ số. Đề xuất: A cho 12/12 và bổ sung ghi nhận mỗi lần xem số ở GĐ1 (F26), vì đội ngoài hiện trường nhiều khi mất kết nối với bàn trực.

## Assumptions

- Ở GĐ0 đội trưởng đăng nhập bằng tài khoản demo gắn với một đội cố định; đăng nhập thật thuộc F26.
- Kênh nhắn tin thuộc F05 (đang do Tiến soạn); spec này chỉ yêu cầu thẻ xem được ở giao diện hiện trường cho 12/12.
- Quy tắc chọn đội và tuyến thuộc F14; F15 chỉ nhận kết quả đã duyệt.
- Tuyến ở GĐ0 là đường dẫn hoặc ảnh tĩnh tính sẵn; tuyến tránh vùng ngập thuộc F23.
- Mẫu tin gửi người dân thuộc F16; F15 chỉ quy định thời điểm gửi (FR-010).
- Tiêu chí chấp nhận gốc của F15 trong `docs/FEATURES.md` được dùng nguyên; chỉ được bổ sung.

## Dependencies

F14 (phương án và phê duyệt), F18 (Policy), F05 (kênh nhắn tin, cho GĐ1), F26 (danh tính đội trưởng thật). Liên quan F16 (mẫu tin người dân).

## Bất biến và cổng hiến pháp liên quan

- Bất biến: I1; AG3, AG6; liên quan I7 (mỗi thao tác một bản ghi).
- Cổng Constitution Check dự kiến cần trả lời ở plan: CC-01, CC-03, CC-05, CC-06, CC-07, CC-08, CC-11, CC-12. Các cổng còn lại đánh `KHÔNG ÁP DỤNG` kèm lý do.
