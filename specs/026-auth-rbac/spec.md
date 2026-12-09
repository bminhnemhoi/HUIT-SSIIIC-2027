# Feature Specification: F26 — Xác thực và phân quyền theo vai trò

**Feature Branch**: `spec/F26-auth-rbac`

**Created**: 2026-12-10

**Status**: Draft, chờ @bminhnemhoi duyệt theo `docs/FEATURES.md` mục 5.4

**Giai đoạn**: GĐ0 (Vòng Loại 12/12/2026) là tài khoản demo cố định và quyền theo vai trò ở phía máy chủ; GĐ1 (08/01/2027) là đăng nhập cơ bản, phạm vi theo xã và xác thực lại khi duyệt điều động; GĐ2+ (hệ thống định danh, xác thực nhiều yếu tố, vai trò theo Nghị định 200/2025, kiểm toán mọi lần đọc dữ liệu cá nhân) nằm ngoài spec này

**Cỡ / phụ trách gợi ý**: M / Backend và điều phối (chưa giao người, chờ duyệt)

**Input**: User description: "F26 — Xác thực và phân quyền theo vai trò. GĐ0: tài khoản demo cố định với vai trò trực xã, chỉ huy, đội trưởng, quản trị (không dùng cho dữ liệu thật). GĐ1: đăng nhập cơ bản, phân quyền theo vai trò và phạm vi xã, xác thực lại khi phê duyệt điều động. Mọi thao tác ghi mang mã người dùng, không phải `system`." Nguồn: `docs/FEATURES.md` mục F26; hiến pháp nguyên tắc I, V, VIII; bất biến I1, I3, I6, AG4.

## Hiện trạng trên nhánh `feat/khung-du-an` (commit `f79e2cc`)

Đã kiểm bằng cách đọc mã, đọc các kiểm thử phân quyền hiện có và gọi thử các điểm vào qua giao diện lập trình ngày 10/12/2026.

| Đã có | Còn thiếu so với tiêu chí chấp nhận |
|---|---|
| Danh tính demo gồm hai giá trị gửi kèm mỗi yêu cầu (mã người, vai trò); máy chủ từ chối thao tác ghi khi thiếu danh tính (401) và khi vai trò không hợp lệ (400) | **Danh tính do chính người gọi tự khai, không có mật khẩu hay xác thực nào.** Bất kỳ ai gọi được vào máy chủ đều có thể tự xưng là người chỉ huy và duyệt điều động. Bản demo ghi rõ đây không phải xác thực, nhưng chưa có gì ngăn việc dùng nhầm cho dữ liệu thật |
| Tiêu chí 1 đã có kiểm thử: cán bộ trực duyệt điều động bị 403, chỉ huy duyệt được; người bấm "đề xuất điều động" được ghi vào nhật ký dưới dạng `human:<mã>:<vai trò>` | **Chỉ hai thao tác kiểm vai trò cụ thể:** duyệt điều động (chỉ chỉ huy) và cập nhật đội (đội trưởng hoặc chỉ huy). Các thao tác còn lại (duyệt sự vụ cần xem, hạ mức P1, bác bỏ, xếp mức, gọi lại, đặt vị trí, đề xuất điều động) chấp nhận **mọi vai trò hợp lệ, kể cả đội trưởng và quản trị**; chính sách chỉ đòi "là người, có vai trò, có lý do". Chưa có bảng ma trận "vai trò × thao tác" được kiểm tự động |
| Các thao tác ghi cần chức năng (duyệt, xếp mức, gọi lại, đặt vị trí, đề xuất và duyệt điều động, cập nhật đội) đều đòi danh tính; ba vai trò demo có trên giao diện (trực xã, chỉ huy, đội trưởng) | **Các điểm vào chỉ đọc và vài điểm vận hành không đòi danh tính:** danh sách và chi tiết sự vụ (có vị trí và nhật ký), toàn bộ nhật ký, hộp thư đi, sitrep, tệp CAP, danh sách đội, luồng sự kiện, trạng thái phát lại; **bắt đầu và dừng phát lại kịch bản cũng không đòi danh tính** |
| Vai trò `quan_tri` có trong danh sách vai trò | **`quan_tri` không có quyền nào riêng:** không điểm vào nào kiểm vai trò này và giao diện không cho chọn nó |
| Tiêu chí 3 đúng ở những chỗ đã kiểm: thao tác của người ghi mã người dùng | Chưa có kiểm thử khẳng định **mọi** bản ghi do thao tác của người đều mang mã người, không phải `system` |
| Danh tính demo được giao diện lưu ở bộ nhớ trình duyệt và có chú thích "Danh tính demo, GĐ1 thay bằng đăng nhập" | Tiêu chí 2 (chỉ huy xã A không mở được sự vụ xã B) **chưa thể làm**: người dùng chưa có thuộc tính "xã phụ trách" và sự vụ chưa được lọc theo phạm vi. Chưa có xác thực lại khi duyệt điều động |

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Chỉ đúng vai trò mới làm được việc có hậu quả [GĐ0] (Ưu tiên story: Cao)

Cán bộ trực không thể tự duyệt điều động; đội trưởng chỉ cập nhật việc của đội mình; người chỉ huy duyệt. Quy tắc này phải đúng ở máy chủ, không dựa vào việc giao diện ẩn nút.

**Why this priority**: Nguyên tắc I và V: phê duyệt của người có thẩm quyền là chốt chặn an toàn của cả hệ thống (I1, I3, I6).

**Independent Test**: Gọi từng thao tác ghi bằng từng vai trò theo bảng ma trận và so kết quả mong đợi, trực tiếp vào máy chủ, bỏ qua giao diện.

**Acceptance Scenarios**:

1. **Given** người dùng vai trò trực xã, **When** gọi thao tác phê duyệt điều động, **Then** máy chủ trả 403 và không có chuyển trạng thái nào. (Đã có kiểm thử; giữ nguyên.)
2. **Given** bảng ma trận "vai trò × thao tác" do spec này định, **When** chạy bộ kiểm thử, **Then** mọi ô của bảng được kiểm: ô cho phép thì thành công, ô không cho phép thì bị từ chối kèm bản ghi nhật ký lần thử.
3. **Given** một thao tác bị từ chối vì thiếu quyền, **When** xem thông báo, **Then** thông báo bằng tiếng Việt có dấu, nói rõ cần vai trò nào, không lộ chi tiết nội bộ.
4. **Given** người gọi chỉ đổi giá trị vai trò trong yêu cầu thành "chỉ huy", **When** chạy ở chế độ có xác thực (GĐ1), **Then** bị từ chối vì vai trò lấy từ tài khoản đã đăng nhập, không từ giá trị người gọi khai.

---

### User Story 2 - Mọi thao tác ghi mang mã người, không phải `system` [GĐ0] (Ưu tiên story: Cao)

Khi cần truy trách nhiệm, nhật ký phải nói rõ ai đã làm gì.

**Why this priority**: Tiêu chí chấp nhận gốc và nguyên tắc truy vết (AG4): mọi phê duyệt và ghi đè phải gắn với người.

**Independent Test**: Chạy luồng S1 có người can thiệp, rồi quét toàn bộ nhật ký: mọi bản ghi do thao tác của người phải mang mã người dùng.

**Acceptance Scenarios**:

1. **Given** mọi thao tác ghi do người thực hiện, **When** lưu nhật ký, **Then** trường tác nhân mang mã người dùng, không phải `system`.
2. **Given** hệ thống tự thực hiện bước (chấm mức, gộp trùng), **When** lưu nhật ký, **Then** tác nhân là `system` hoặc `model` đúng loại, không giả làm người.
3. **Given** quét toàn bộ nhật ký của S1, **When** kiểm tra, **Then** 0 bản ghi của thao tác người mang tác nhân `system`.

---

### User Story 3 - Dữ liệu sự vụ và báo cáo chỉ dành cho người có danh tính [GĐ0] (Ưu tiên story: Trung bình)

Danh sách sự vụ có vị trí chi tiết, nhật ký, hộp thư đi và báo cáo là dữ liệu nội bộ; chỉ người có danh tính hợp lệ mới đọc được.

**Why this priority**: Nguyên tắc VIII. Ở GĐ0 dữ liệu là tổng hợp nên rủi ro thấp, nhưng thói quen đúng cần có từ đầu để GĐ1 không phải sửa từng điểm vào.

**Independent Test**: Gọi từng điểm vào chỉ đọc không kèm danh tính và kiểm tra kết quả.

**Acceptance Scenarios**:

1. **Given** yêu cầu không có danh tính, **When** gọi danh sách sự vụ, chi tiết sự vụ, nhật ký, hộp thư đi, báo cáo, danh sách đội hoặc luồng sự kiện, **Then** bị từ chối 401. [NEEDS CLARIFICATION: xem Câu hỏi 1]
2. **Given** điểm vào dành cho người dân (nhận tin, tra cứu theo mã phiếu) và kiểm tra tình trạng máy chủ, **When** gọi không kèm danh tính, **Then** vẫn dùng được, vì người dân không có tài khoản; tra cứu theo mã phiếu không trả dữ liệu cá nhân.
3. **Given** việc bắt đầu hoặc dừng phát lại kịch bản (thao tác vận hành), **When** gọi không kèm danh tính hoặc bằng vai trò không phải quản trị, **Then** bị từ chối.
4. **Given** vai trò đội trưởng, **When** xem danh sách sự vụ, **Then** chỉ thấy sự vụ được giao cho đội của mình và chỉ thấy số liên lạc của những sự vụ đó (khớp F15).

---

### User Story 4 - Vai trò `quan_tri` có việc rõ ràng, tách khỏi quyền chỉ huy [GĐ0] (Ưu tiên story: Trung bình)

Quản trị viên lo vận hành hệ thống (chế độ, phát lại, tài khoản) nhưng không được tự duyệt điều động.

**Why this priority**: Tách nhiệm vụ: người quản trị kỹ thuật không phải người chịu trách nhiệm quyết định cứu nạn.

**Independent Test**: Dùng tài khoản quản trị thử duyệt điều động (bị từ chối) và đổi chế độ hoặc phát lại (được phép theo quyết định của Câu hỏi 2).

**Acceptance Scenarios**:

1. **Given** tài khoản quản trị hoặc đội trưởng, **When** cố duyệt điều động, hạ mức P1 hoặc bác bỏ sự vụ, **Then** bị từ chối. (Hiện hạ P1 và bác bỏ đang được phép cho mọi vai trò hợp lệ.)
2. **Given** tài khoản quản trị, **When** thao tác vận hành đã được giao (theo Câu hỏi 2), **Then** thành công và có bản ghi nhật ký mang mã người dùng. [NEEDS CLARIFICATION: xem Câu hỏi 2]
3. **Given** giao diện ở GĐ0, **When** chọn vai trò demo, **Then** có tài khoản quản trị để chọn, ghi rõ "danh tính demo".

---

### User Story 5 - Đăng nhập cơ bản và phạm vi theo xã [GĐ1] (Ưu tiên story: Trung bình)

Ở Chung kết, người dùng đăng nhập và chỉ thấy, chỉ làm việc trong xã mình phụ trách.

**Why this priority**: Cần cho hồ sơ triển khai thí điểm và tiêu chí khả thi, nhưng chỉ làm sau khi 12/12 qua.

**Independent Test**: Đăng nhập bằng hai tài khoản chỉ huy của hai xã khác nhau và mở sự vụ của nhau.

**Acceptance Scenarios**:

1. **Given** người dùng vai trò chỉ huy của xã A ở GĐ1, **When** mở sự vụ của xã B, **Then** bị từ chối.
2. **Given** người chỉ huy sắp duyệt điều động, **When** bấm duyệt, **Then** hệ thống yêu cầu xác thực lại (nhập lại mật khẩu hoặc mã xác nhận) trước khi hiệu lực, và nhật ký ghi việc xác thực lại.
3. **Given** phiên đăng nhập hết hạn giữa chừng, **When** người dùng thao tác, **Then** nhận thông báo yêu cầu đăng nhập lại, không mất dữ liệu đang nhập, không thao tác nào được ghi dưới danh tính cũ.
4. **Given** đăng nhập sai nhiều lần liên tiếp, **When** vượt ngưỡng cấu hình, **Then** tài khoản bị khóa tạm thời và nhật ký ghi sự kiện.

---

### Edge Cases

- Tài khoản demo bị dùng ở môi trường có dữ liệu thật: hệ thống PHẢI từ chối khởi động hoặc hiện cảnh báo nổi bật khi cấu hình vận hành thật mà vẫn bật tài khoản demo (xem FR-009).
- Người dùng có hai vai trò (ví dụ vừa trực xã vừa chỉ huy): phải chọn rõ vai trò hiệu lực cho từng phiên; bản ghi nhật ký ghi vai trò đang dùng, không ghi cả hai.
- Đội trưởng được thay giữa nhiệm vụ: quyền của người cũ mất ngay, nhiệm vụ đang chạy không bị gián đoạn, người mới thấy thẻ (liên hệ F15).
- Yêu cầu tới từ nguồn không rõ (hệ thống tự gọi nội bộ): tác nhân PHẢI là `system` và không bao giờ được mang vai trò của người.
- Luồng sự kiện đang mở khi người dùng hết quyền hoặc hết phiên: luồng PHẢI đóng.
- Người dân gửi nhiều tin liên tiếp để dò điểm vào: giới hạn tần suất thuộc F05, không thuộc spec này.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Mọi quyết định phân quyền PHẢI nằm ở máy chủ; việc giao diện ẩn hay vô hiệu nút KHÔNG ĐƯỢC coi là kiểm soát quyền.
- **FR-002**: Spec này PHẢI chốt một bảng ma trận "vai trò × thao tác" (bốn vai trò: trực xã, chỉ huy, đội trưởng, quản trị) và mọi ô PHẢI được kiểm tự động; ma trận ban đầu ở bảng "Ma trận quyền đề xuất" bên dưới và chờ người duyệt.
- **FR-003**: Phê duyệt điều động chỉ dành cho vai trò chỉ huy (I1, POL-004); hạ mức P1 và bác bỏ sự vụ chỉ dành cho người thuộc vai trò được ma trận cho phép và PHẢI kèm lý do (I3, I6, AG4). Vai trò khác bị từ chối và nhật ký ghi lần thử.
- **FR-004**: Mọi thao tác ghi do người PHẢI lưu nhật ký với tác nhân là mã người dùng; bản ghi của thao tác người KHÔNG ĐƯỢC mang tác nhân `system`.
- **FR-005**: Các bước do hệ thống hoặc mô hình thực hiện PHẢI mang tác nhân đúng loại (`system`, `model`) và KHÔNG ĐƯỢC mang vai trò của người.
- **FR-006**: Mọi điểm vào đọc dữ liệu sự vụ, nhật ký, hộp thư đi, báo cáo, danh sách đội và luồng sự kiện PHẢI đòi danh tính, trừ các điểm dành cho người dân và kiểm tra tình trạng máy chủ; danh sách điểm vào công khai PHẢI được liệt kê rõ và có kiểm thử khẳng định nó không trả dữ liệu cá nhân. [NEEDS CLARIFICATION: xem Câu hỏi 1]
- **FR-007**: Thao tác vận hành (bắt đầu hoặc dừng phát lại kịch bản, đổi chế độ vận hành ở F19) PHẢI đòi danh tính và vai trò được giao; chưa đổi cho đến khi Câu hỏi 2 được trả lời.
- **FR-008**: Vai trò `quan_tri` PHẢI có tập quyền riêng, không bao gồm duyệt điều động, hạ mức P1 hay bác bỏ sự vụ.
- **FR-009**: Tài khoản demo PHẢI được đánh dấu rõ là "demo, không dùng cho dữ liệu thật" trên giao diện và trong nhật ký; hệ thống PHẢI không cho dùng tài khoản demo khi cấu hình đặt là vận hành thật.
- **FR-010**: Thông báo từ chối quyền PHẢI bằng tiếng Việt có dấu, nêu vai trò cần có, không lộ chi tiết nội bộ hay dữ liệu của người khác.
- **FR-011**: Ở GĐ1 vai trò hiệu lực PHẢI lấy từ tài khoản đã đăng nhập, KHÔNG ĐƯỢC lấy từ giá trị người gọi tự khai. [GĐ1]
- **FR-012**: Ở GĐ1 mỗi người dùng PHẢI gắn với một hoặc nhiều xã phụ trách và mọi điểm vào dữ liệu sự vụ PHẢI lọc theo phạm vi này; truy cập ngoài phạm vi PHẢI bị từ chối. [GĐ1]
- **FR-013**: Ở GĐ1 phê duyệt điều động PHẢI yêu cầu xác thực lại ngay trước khi có hiệu lực và nhật ký PHẢI ghi lần xác thực lại. [GĐ1]
- **FR-014**: Ở GĐ1 phiên đăng nhập PHẢI có thời hạn, có cơ chế khóa tạm sau nhiều lần đăng nhập sai và mật khẩu PHẢI được lưu dưới dạng băm một chiều có muối. [GĐ1]
- **FR-015**: Mọi chỉ tiêu số trong spec này gắn nhãn `[Mục tiêu]` cho tới khi đo (AG8).

### Ma trận quyền đề xuất (chờ người duyệt)

Ký hiệu: ✔ cho phép, ✘ từ chối, ◐ chỉ phần của mình (đội mình, hoặc xã mình ở GĐ1).

| Thao tác | Trực xã | Chỉ huy | Đội trưởng | Quản trị |
|---|---|---|---|---|
| Nhận tin, tra cứu theo mã phiếu (người dân) | Công khai | Công khai | Công khai | Công khai |
| Xem danh sách và chi tiết sự vụ | ✔ | ✔ | ◐ (sự vụ của đội mình) | ✔ |
| Duyệt sự vụ cần xem, gồm hạ mức P1 và bác bỏ (đều phải có lý do), gọi lại người dân, đặt vị trí thủ công | ✔ | ✔ | ✘ | ✘ |
| Đề xuất phương án điều động | ✔ | ✔ | ✘ | ✘ |
| Duyệt hoặc từ chối phương án điều động | ✘ | ✔ | ✘ | ✘ |
| Cập nhật trạng thái nhiệm vụ của đội | ✘ | ✔ | ◐ | ✘ |
| Xem nhật ký, hộp thư đi | ✔ | ✔ | ✘ | ✔ |
| Tạo nháp báo cáo (F17) | ✔ | ✔ | ✘ | ✔ |
| Duyệt và xuất báo cáo ra ngoài (F17) | ✘ | ✔ | ✘ | ✘ |
| Đổi chế độ vận hành (F19) | Theo Câu hỏi 1 của F19 | | | |
| Bắt đầu và dừng phát lại kịch bản | ✘ | ✘ | ✘ | ✔ |

Ghi chú: bảng này là đề xuất để người duyệt chốt. Dòng "duyệt sự vụ cần xem" là việc của bàn trực xã trong thực tế, nên đề xuất giữ cho trực xã và chỉ huy; so với hiện trạng thì thu hẹp (loại đội trưởng và quản trị). Chính sách POL-001 và POL-005 vẫn giữ nguyên ("là người, có vai trò, có lý do"); bảng quyền là lớp kiểm vai trò đặt **trước** chính sách, không thay chính sách. Nếu người duyệt muốn hạ P1 chỉ dành cho chỉ huy thì phải nêu rõ để sửa bảng.

### Vai trò của LLM

| Việc | LLM làm? | Ghi chú |
|---|---|---|
| Xác định danh tính, vai trò, quyền | Không | Mã tất định ở máy chủ |
| Quyết định cho phép hay từ chối | Không | Bảng quyền và cổng chính sách |
| Đọc nội dung nhật ký xác thực | Không | Không đưa thông tin xác thực vào bất kỳ lời nhắc nào |

### Hành động có hậu quả

| Hành động | Loại `ProposedAction` | Người phê duyệt | Điểm dừng chờ người | Mã luật |
|---|---|---|---|---|
| Duyệt điều động (cần vai trò chỉ huy, GĐ1 thêm xác thực lại) | `GIAO_NHIEM_VU` | Người chỉ huy | Có | POL-004 |
| Hạ mức P1 | `DOI_MUC_UU_TIEN` | Người thuộc vai trò được ma trận cho phép, có lý do | Không riêng | POL-001 |
| Bác bỏ sự vụ | `DAT_TRANG_THAI` | Chỉ con người | Có, luồng duyệt | POL-005 |
| Xuất báo cáo ra ngoài | `XUAT_BAO_CAO` | Người chỉ huy | Có | POL-006 |
| Cấp hoặc đổi tài khoản và vai trò (GĐ1) | Cần loại hành động mới nếu phát sinh | Quản trị theo Câu hỏi 2 | Theo plan | Luật mới nếu cần |

### Chuyển trạng thái mà tính năng chạm tới

Không thêm chuyển trạng thái mới. Tính năng ràng buộc **ai** được thực hiện các chuyển trạng thái hiện có: `PROPOSED → ASSIGNED` (chỉ huy), `REVIEW → REJECTED` và hạ P1 (người), các chuyển do đội cập nhật (đội trưởng của đúng đội hoặc chỉ huy).

### Hành vi theo chế độ

| Chế độ | Hành vi của tính năng |
|---|---|
| ONLINE | Phân quyền như nhau; GĐ1 đăng nhập cục bộ, không phụ thuộc dịch vụ ngoài |
| DEGRADED | Như ONLINE |
| OFFLINE | Phải đăng nhập được khi không có mạng ngoài: tài khoản lưu cục bộ, không dùng dịch vụ định danh đám mây |

### Trường dữ liệu cá nhân (PII)

| Trường | Có PII? | Nơi lưu và quy tắc |
|---|---|---|
| Mã người dùng, vai trò, xã phụ trách | Có (thông tin cán bộ) | Lưu cục bộ; nhật ký chỉ ghi mã người dùng và vai trò |
| Mật khẩu (GĐ1) | Nhạy cảm | Chỉ lưu dạng băm một chiều có muối; KHÔNG BAO GIỜ vào nhật ký, lời nhắc hay bản xuất |
| Dữ liệu cá nhân của người dân | Có | Chỉ hiện theo ma trận quyền; đội trưởng chỉ thấy của sự vụ đội mình (F15) |

### Key Entities *(include if feature involves data)*

- **Người dùng**: mã, tên hiển thị, vai trò, xã phụ trách (GĐ1), đội (nếu là đội trưởng), cờ "tài khoản demo".
- **Phiên**: danh tính đã xác thực, vai trò hiệu lực, thời hạn (GĐ1).
- **Ma trận quyền**: ánh xạ từ vai trò và thao tác sang cho phép hoặc từ chối; nguồn duy nhất để kiểm thử.
- **Lần xác thực lại** (GĐ1): bản ghi gắn với một lần duyệt điều động.
- Hợp đồng dữ liệu liên quan: tác nhân và vai trò trong `DecisionLogEntry` và `ProposedAction`.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 100% ô của ma trận quyền được kiểm tự động, cả ô cho phép và ô từ chối.
- **SC-002**: 0 chuyển trạng thái xảy ra khi người gọi không có vai trò phù hợp trong bộ ca kiểm thử.
- **SC-003**: 0 bản ghi nhật ký của thao tác người mang tác nhân `system` trong lần chạy S1 có người can thiệp.
- **SC-004**: 0 điểm vào dữ liệu nội bộ trả dữ liệu khi không có danh tính, trừ danh sách công khai đã chốt.
- **SC-005**: 0 lần người dùng ở GĐ1 đọc được sự vụ ngoài xã phụ trách trong bộ ca kiểm thử có ít nhất 2 xã `[Mục tiêu]`.
- **SC-006**: 100% lần từ chối quyền có bản ghi nhật ký gồm mã người, vai trò và thao tác.

## Câu hỏi cần làm rõ (tối đa 3, chờ người duyệt)

1. **GĐ0 có bắt các điểm vào chỉ đọc phải có danh tính demo không?** Hiện danh sách sự vụ, nhật ký, hộp thư đi, báo cáo và luồng sự kiện đều đọc được không cần danh tính. Chọn: **A** bắt phải có danh tính demo (rẻ, cùng cơ chế với thao tác ghi, tạo thói quen đúng); **B** giữ đọc tự do ở GĐ0 vì dữ liệu tổng hợp, chỉ ghi chú trên giao diện, và làm ở GĐ1. Đề xuất: A, vì giao diện demo sẽ phải gửi danh tính ở mọi yêu cầu và việc sửa muộn đụng nhiều chỗ hơn; điểm công khai chỉ gồm nhận tin, tra cứu theo mã phiếu và kiểm tra tình trạng.
2. **Quản trị được làm gì?** Đề xuất ở ma trận: quản trị xem nhật ký, hộp thư đi, tạo nháp báo cáo, bắt đầu và dừng phát lại, và (nếu F19 chốt) đổi chế độ; không duyệt điều động, không hạ P1, không bác bỏ. Chọn: **A** đúng như đề xuất; **B** quản trị chỉ làm việc kỹ thuật (phát lại, chế độ), không xem dữ liệu sự vụ. Đề xuất: B nếu muốn tách quyền chặt nhất, nhưng A đơn giản hơn cho demo; cần người duyệt chọn vì ảnh hưởng nguyên tắc VIII.
3. **Tài khoản GĐ1 lưu ở đâu và ai cấp?** Chưa có kho tài khoản. Chọn: **A** tệp cấu hình cục bộ do quản trị nạp, đủ cho thí điểm một xã; **B** bảng tài khoản trong kho dữ liệu chính, có màn hình quản trị. Đề xuất: A cho GĐ1 (đơn giản, chạy OFFLINE), B khi vào GĐ2+. Không chặn 12/12, nên chưa gắn dấu bắt buộc.

## Assumptions

- Ở GĐ0, "xác thực" nghĩa là danh tính demo cố định nhưng **phân quyền ở máy chủ là thật**; mục tiêu là chứng minh quy tắc quyền đúng, không phải chứng minh đăng nhập an toàn.
- Dữ liệu ở GĐ0 là tổng hợp; mọi tài khoản demo bị cấm dùng với dữ liệu thật (FR-009).
- Hệ thống định danh đầy đủ, xác thực nhiều yếu tố và vai trò theo Nghị định 200/2025 thuộc GĐ2+; ở GĐ1 chỉ yêu cầu đăng nhập cơ bản chạy được khi không có mạng.
- Phạm vi theo xã dựa vào danh sách xã và tên địa bàn sẵn có; không cần thêm bản đồ hành chính mới.
- Giới hạn tần suất cổng người dân thuộc F05; kiểm toán mọi lần đọc dữ liệu cá nhân thuộc GĐ2+.
- Tiêu chí chấp nhận gốc của F26 trong `docs/FEATURES.md` được dùng nguyên; chỉ được bổ sung.

## Dependencies

F12 (giao diện bàn trực, nơi chọn danh tính demo), F13 (phê duyệt điều động). Cung cấp nền cho F15 (đội trưởng đúng đội), F17 (người duyệt báo cáo), F19 (người đổi chế độ).

## Bất biến và cổng hiến pháp liên quan

- Bất biến: I1, I3, I6; AG4; liên quan AG3 (hành động có hậu quả cần phê duyệt đúng người).
- Cổng Constitution Check dự kiến cần trả lời ở plan: CC-01, CC-05, CC-06, CC-07, CC-08, CC-09 (nếu thêm thư viện băm mật khẩu hay phiên), CC-11, CC-12.
