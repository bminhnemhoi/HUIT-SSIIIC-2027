# Feature Specification: F17 — Báo cáo tình hình và xuất CAP 1.2

**Feature Branch**: `spec/F17-sitrep-cap-export`

**Created**: 2026-12-10

**Status**: Draft, chờ @bminhnemhoi duyệt theo `docs/FEATURES.md` mục 5.4

**Giai đoạn**: GĐ0 (Vòng Loại 12/12/2026) là chính; phần `[GĐ1]` dành cho Chung kết 08/01/2027; EDXL, ký số và kết nối 112/113 thuộc F36 (GĐ2+)

**Cỡ / phụ trách gợi ý**: M / Backend và điều phối (chưa giao người, chờ duyệt)

**Input**: User description: "F17 — Báo cáo tình hình (sitrep) tiếng Việt theo mẫu báo cáo nhanh; số liệu truy vấn từ kho; mô hình ngôn ngữ chỉ viết văn từ số đã tính, OFFLINE dùng mẫu điền số. Xuất CAP 1.2 hợp lệ theo lược đồ OASIS, trạng thái Exercise khi demo. Chỉ xuất ra ngoài sau khi người chỉ huy duyệt." Nguồn: `docs/FEATURES.md` mục F17; hiến pháp nguyên tắc I, IV, V, VII, VIII; mô tả PR #5 mục "Chưa làm".

## Hiện trạng trên nhánh `feat/khung-du-an` (commit `f79e2cc`)

Đã kiểm bằng cách đọc mã, chạy lại kiểm thử báo cáo và gọi thử hai điểm xuất báo cáo ngày 10/12/2026.

| Đã có | Còn thiếu so với tiêu chí chấp nhận |
|---|---|
| Sitrep tiếng Việt do mẫu tất định sinh ra từ một bảng số tính trực tiếp từ kho (không do mô hình đếm). Có tổng tin, sự vụ mở, mức ưu tiên, P1 chưa có đội và thời gian chờ lâu nhất, người đang chờ, nhóm dễ tổn thương, số đội đang bận, phân theo xã | Kiểm thử hiện chỉ xác nhận một con số (số P1) và có tiêu đề; **chưa có kiểm thử tự động khớp mọi con số trong sitrep với truy vấn kho** (tiêu chí 1) |
| Xuất CAP 1.2 với `status = Exercise`, `language = vi-VN`, `scope = Restricted`, một `area` cho mỗi sự vụ P1 và P2 đang mở có tọa độ | **Chưa kiểm hợp lệ theo lược đồ OASIS** (tiêu chí 2); vùng được mô tả bằng `circle` chứ tiêu chí gốc ghi `polygon` (Câu hỏi 1); `msgType` luôn là `Update` kể cả bản đầu; người gửi đang là địa chỉ mẫu `example.com` |
| Chính sách POL-006 đã viết và có kiểm thử riêng: gửi ra ngoài cần chỉ huy ký duyệt, bản nháp nội bộ thì được | **Hai điểm xuất báo cáo không đòi danh tính, không gọi POL-006 và không có bước ký duyệt** (tiêu chí 3). Ai cũng tải được sitrep và CAP; nút "Tải CAP 1.2" trên giao diện tải thẳng |
| Dòng cuối sitrep ghi "bản nháp cần Chỉ huy ký duyệt trước khi gửi" | Dòng này chỉ là chữ; không có gì bắt buộc việc đó |
| Chạy được hoàn toàn không cần mạng và không cần mô hình ngôn ngữ | Chưa có hợp đồng dữ liệu `SitRep` và `CAPAlert` (FEATURES ghi rõ sẽ thêm ở F17); báo cáo đang là từ điển không có kiểu |

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Sitrep đúng số liệu, bàn trực tạo được ngay [GĐ0] (Ưu tiên story: Cao)

Người chỉ huy cần một bản báo cáo nhanh đúng từng con số để báo cáo lên trên. Cán bộ trực tạo bản nháp bất cứ lúc nào mà không phải đếm tay.

**Why this priority**: Tiết kiệm công sức lớn nhất cho bàn trực và là bằng chứng "số liệu không do mô hình đếm" (AG2) trước ban giám khảo.

**Independent Test**: Dựng kho với số sự vụ đã biết, tạo sitrep và so từng con số với truy vấn trực tiếp vào kho.

**Acceptance Scenarios**:

1. **Given** kho có 12 sự vụ P1 đang mở, trong đó 3 chưa có đội, **When** tạo sitrep, **Then** mọi con số trong sitrep khớp kết quả truy vấn kho (kiểm tự động, so từng trường).
2. **Given** kho trống, **When** tạo sitrep, **Then** sitrep vẫn hợp lệ, mọi số bằng 0 và không có câu nào bị cắt hay lỗi.
3. **Given** kho thay đổi giữa hai lần tạo, **When** tạo lại, **Then** số liệu phản ánh kho tại thời điểm tạo và có ghi thời điểm.
4. **Given** sitrep có phần văn do mô hình viết lại (nếu bật), **When** so với bảng số đã tính, **Then** mọi con số trong văn bản trùng bảng số và bản có nhãn rõ "văn do mô hình viết".

---

### User Story 2 - Chỉ huy ký duyệt trước khi xuất ra ngoài [GĐ0] (Ưu tiên story: Cao)

Báo cáo lên cấp trên mang trách nhiệm pháp lý của Ban Chỉ huy. Hệ thống chỉ soạn bản nháp; người chỉ huy xem, duyệt, rồi mới xuất ra ngoài.

**Why this priority**: Nguyên tắc I và V của hiến pháp: xuất báo cáo hay bản tin CAP ra ngoài là hành động có hậu quả và phải có người phê duyệt.

**Independent Test**: Tạo bản nháp bằng tài khoản cán bộ trực, thử xuất ra ngoài (bị chặn), rồi duyệt bằng tài khoản chỉ huy và xuất lại.

**Acceptance Scenarios**:

1. **Given** sitrep đã được chỉ huy duyệt, **When** xuất CAP, **Then** tệp XML hợp lệ với lược đồ CAP 1.2 của OASIS, có `language = vi-VN` và có vùng địa lý (`area`) cho các sự vụ đưa vào.
2. **Given** chưa có phê duyệt, **When** yêu cầu xuất ra ngoài, **Then** Policy trả `HOI_NGUOI`, không có tệp nào được tạo ra cho bên ngoài và nhật ký ghi lần thử.
3. **Given** cán bộ trực (không phải chỉ huy), **When** bấm duyệt, **Then** bị từ chối và nhật ký ghi việc bị chặn.
4. **Given** chỉ huy đã duyệt một bản, **When** số liệu thay đổi và có người yêu cầu xuất lại, **Then** phải duyệt lại bản mới; bản đã duyệt cũ chỉ xuất được đúng nội dung đã duyệt, không lấy số mới.
5. **Given** chỉ huy duyệt, **When** xem nhật ký, **Then** có đúng một bản ghi ghi rõ ai duyệt, bản nào, lúc nào, kèm dấu vết nội dung đã duyệt.

---

### User Story 3 - Bản xuất ra ngoài không làm lộ dữ liệu cá nhân [GĐ0] (Ưu tiên story: Cao)

Báo cáo gửi cấp trên hay đối tác không được chứa họ tên, số điện thoại hay nguyên văn tin của người dân.

**Why this priority**: Nguyên tắc VIII; một bản CAP rò rỉ dữ liệu cá nhân là sự cố nghiêm trọng hơn một bản sai số liệu.

**Independent Test**: Chạy kịch bản S1 rồi quét cả sitrep và CAP tìm số điện thoại, họ tên và đoạn văn tin gốc.

**Acceptance Scenarios**:

1. **Given** kho có sự vụ có số điện thoại và họ tên người báo, **When** xuất sitrep và CAP, **Then** không xuất hiện số điện thoại, họ tên hay nguyên văn tin gốc trong bản xuất.
2. **Given** CAP của sự vụ có tọa độ chính xác, **When** xuất, **Then** vùng địa lý chỉ dùng độ chính xác đã có ở bước xác định vị trí (hiện tại là bán kính theo mức phân giải), và phạm vi là hạn chế, không phải cảnh báo công cộng.

---

### User Story 4 - Văn bản theo mẫu báo cáo nhanh của Ban Chỉ huy [GĐ1] (Ưu tiên story: Trung bình)

Ở Chung kết, sitrep theo đúng khuôn mẫu mà Ban Chỉ huy phòng thủ dân sự dùng, để người dùng thật nhận ra ngay.

**Why this priority**: Làm tăng giá trị ứng dụng ở tiêu chí khả thi, nhưng cần có mẫu thật từ người thực hành.

**Independent Test**: So sitrep với mẫu thật do cán bộ cung cấp, từng mục một.

**Acceptance Scenarios**:

1. **Given** mẫu báo cáo nhanh thật đã được cung cấp, **When** tạo sitrep, **Then** các mục và thứ tự khớp mẫu, các mục hệ thống không có dữ liệu được ghi rõ "chưa có". [NEEDS CLARIFICATION: xem Câu hỏi 2 về nguồn của mẫu thật]

---

### User Story 5 - Văn do mô hình viết lại, số vẫn do kho [GĐ1] (Ưu tiên story: Thấp)

Khi có mạng, mô hình ngôn ngữ làm câu chữ mượt hơn nhưng không được đụng tới con số.

**Why this priority**: Chỉ là phần trình bày; không cần cho 12/12.

**Independent Test**: Chạy kiểm thử khẳng định đổi văn bản do mô hình viết không làm đổi bảng số.

**Acceptance Scenarios**:

1. **Given** chế độ OFFLINE hoặc mô hình lỗi, **When** tạo sitrep, **Then** dùng mẫu điền số, không lỗi, nhãn nguồn là mẫu.
2. **Given** mô hình viết ra một con số khác bảng số, **When** kiểm tra, **Then** văn bản bị loại và dùng mẫu điền số.

---

### Edge Cases

- Sự vụ không có tọa độ: vẫn tính trong sitrep (mục "thiếu vị trí") nhưng không có `area` trong CAP.
- Không có sự vụ P1 hoặc P2 nào mở: CAP vẫn hợp lệ hoặc hệ thống từ chối xuất kèm lý do rõ ràng; không xuất tệp rỗng gây hiểu nhầm là "hết nguy hiểm".
- Dữ liệu là tổng hợp (demo): trạng thái CAP luôn là `Exercise`; chỉ đặt `Actual` khi vận hành thật với dữ liệu thật, có chỉ huy duyệt (POL-006).
- Hai người cùng bấm duyệt một bản: chỉ một bản ghi duyệt có hiệu lực, người sau nhận thông báo "đã được duyệt".
- Chỉ huy duyệt rồi dữ liệu kho đổi trước khi xuất: bản xuất đúng với bản đã duyệt (FR-005).
- Văn bản có ký tự tiếng Việt, dấu và ký hiệu đặc biệt: tệp XML vẫn hợp lệ, hiển thị đúng.
- Sự vụ có tên xã cũ và mới: sitrep dùng tên mới, có chú thích tên cũ khi có.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Mọi con số trong sitrep PHẢI lấy từ kho dữ liệu; KHÔNG ĐƯỢC để mô hình ngôn ngữ đếm hay ước lượng (AG2). Mọi con số trong sitrep PHẢI có thể đối chiếu với một truy vấn kho.
- **FR-002**: Hệ thống PHẢI có hợp đồng dữ liệu `SitRep` (bảng số, văn bản, thời điểm, nguồn của văn bản) và `CAPAlert`, định nghĩa cùng bộ hợp đồng miền.
- **FR-003**: Việc xuất sitrep hoặc CAP ra ngoài PHẢI được biểu diễn thành `ProposedAction` loại `XUAT_BAO_CAO`, đi qua Policy Guardian và áp POL-006; hai chế độ "nội bộ" và "ra ngoài" PHẢI phân biệt rõ trong dữ liệu.
- **FR-004**: Xuất ra ngoài PHẢI cần chỉ huy ký duyệt một bản **cụ thể**; không có duyệt thì Policy PHẢI trả `HOI_NGUOI` và KHÔNG ĐƯỢC tạo tệp cho bên ngoài.
- **FR-005**: Bản đã duyệt PHẢI cố định: nội dung xuất ra đúng bằng nội dung đã duyệt (nhận biết bằng dấu vết nội dung); số liệu đổi thì PHẢI duyệt lại.
- **FR-006**: Mỗi lần duyệt và mỗi lần xuất ra ngoài PHẢI có đúng một bản ghi nhật ký, chứa người duyệt, thời điểm, định danh và dấu vết nội dung của bản.
- **FR-007**: Tệp CAP PHẢI hợp lệ theo lược đồ chính thức CAP 1.2 của OASIS và PHẢI được kiểm bằng kiểm thử tự động trên mọi tệp sinh ra trong kịch bản S1; tệp có `language = vi-VN` và `area` cho từng sự vụ đưa vào (kiểu vùng theo Câu hỏi 1). [NEEDS CLARIFICATION: xem Câu hỏi 1 về `circle` hay `polygon`]
- **FR-008**: Trạng thái CAP PHẢI là `Exercise` khi dữ liệu là tổng hợp; chỉ được là `Actual` khi cấu hình vận hành thật và có chỉ huy duyệt.
- **FR-009**: `msgType` PHẢI phản ánh đúng vòng đời: bản đầu tiên là thông báo mới, các bản sau là cập nhật có tham chiếu tới bản trước. Người gửi (`sender`) và định danh PHẢI cấu hình được, KHÔNG ĐƯỢC dùng địa chỉ mẫu. (Cần đối chiếu với đặc tả OASIS khi viết plan.)
- **FR-010**: Bản xuất ra ngoài KHÔNG ĐƯỢC chứa họ tên, số điện thoại hay nguyên văn tin gốc; phạm vi CAP PHẢI là hạn chế.
- **FR-011**: Nếu có văn do mô hình viết, bản đó PHẢI mang nhãn nguồn; mọi con số trong văn PHẢI trùng bảng số; khi lệch hoặc mô hình lỗi PHẢI dùng mẫu điền số. Ở OFFLINE PHẢI dùng mẫu điền số.
- **FR-012**: Giao diện PHẢI ghi rõ bản đang xem là "nháp nội bộ" hay "đã duyệt" và PHẢI có nhãn chế độ vận hành; mọi thông báo bằng tiếng Việt có dấu.
- **FR-013**: Hai điểm xuất báo cáo PHẢI đòi danh tính và vai trò (F26); bản nháp nội bộ chỉ cho cán bộ trực, chỉ huy và quản trị xem.
- **FR-014**: Mọi chỉ tiêu số trong spec này gắn nhãn `[Mục tiêu]` cho tới khi đo trên tập kiểm thử đóng băng (AG8).

### Vai trò của LLM

| Việc | LLM làm? | Ghi chú |
|---|---|---|
| Đếm, tổng hợp số liệu | Không | Truy vấn kho (nguyên tắc IV) |
| Viết văn sitrep từ bảng số đã tính | Có thể, ở ONLINE hoặc DEGRADED, có nhãn | Mọi số phải trùng bảng; khác thì bị loại |
| Điền mẫu sitrep | Không | Mẫu tất định; mặc định ở GĐ0 và ở OFFLINE |
| Quyết định có xuất ra ngoài hay không | Không | Chỉ người chỉ huy |
| Sinh XML CAP | Không | Mã tất định từ dữ liệu có kiểu |

### Hành động có hậu quả

| Hành động | Loại `ProposedAction` | Người phê duyệt | Điểm dừng chờ người | Mã luật |
|---|---|---|---|---|
| Tạo bản nháp nội bộ | `XUAT_BAO_CAO` (đối tượng nội bộ) | Không cần | Không | POL-006 cho phép |
| Ký duyệt bản báo cáo | `XUAT_BAO_CAO` | Người chỉ huy | Có | POL-006 |
| Xuất sitrep hoặc CAP ra ngoài | `XUAT_BAO_CAO` (đối tượng bên ngoài) | Người chỉ huy, bản đã duyệt | Có | POL-006 |

### Chuyển trạng thái mà tính năng chạm tới

Không chuyển trạng thái sự vụ nào. Tính năng chỉ đọc kho và ghi nhật ký; trạng thái của một bản báo cáo là "nháp" → "đã duyệt" → "đã xuất".

### Hành vi theo chế độ

| Chế độ | Hành vi của tính năng |
|---|---|
| ONLINE | Sitrep dùng mẫu hoặc văn do mô hình viết (có nhãn); CAP như nhau ở mọi chế độ |
| DEGRADED | Như ONLINE nhưng văn do mô hình viết chỉ khi mô hình khả dụng; nếu không dùng mẫu |
| OFFLINE | Chỉ mẫu điền số; toàn bộ tính năng chạy không cần mạng; nhãn chế độ hiện trên bản báo cáo |

### Trường dữ liệu cá nhân (PII)

| Trường | Có PII? | Nơi lưu và quy tắc |
|---|---|---|
| Bảng số tổng hợp | Không | Tổng hợp theo xã, mức ưu tiên, nhóm dễ tổn thương |
| Mã phiếu, xã, số người, tọa độ ở độ chính xác của vị trí | Có thể nhận diện hộ | Chỉ đi ra ngoài khi chỉ huy duyệt, phạm vi hạn chế |
| Họ tên, số điện thoại, nguyên văn tin | Có | Không bao giờ đưa vào sitrep hoặc CAP |
| Bản ghi duyệt | Không PII thô | Mã người duyệt, thời điểm, dấu vết nội dung |

### Key Entities *(include if feature involves data)*

- **Báo cáo tình hình (`SitRep`)**: bảng số, văn bản, thời điểm tạo, nguồn văn bản (mẫu hoặc mô hình), trạng thái nháp, đã duyệt hoặc đã xuất, dấu vết nội dung.
- **Cảnh báo CAP (`CAPAlert`)**: nội dung CAP 1.2 sinh từ một bản đã duyệt, kèm trạng thái `Exercise` hoặc `Actual`.
- **Bản ghi duyệt**: ai duyệt bản nào lúc nào; gắn với `DecisionLogEntry`.
- Hợp đồng dữ liệu liên quan: `SitRep`, `CAPAlert`, `ProposedAction`, `PolicyVerdict`, `DecisionLogEntry`.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 100% con số trong sitrep khớp truy vấn kho ở mọi kịch bản kiểm thử, kể cả kho trống và kho 12 P1 trong đó 3 chưa có đội.
- **SC-002**: 100% tệp CAP sinh ra từ kịch bản S1 qua kiểm tra lược đồ CAP 1.2.
- **SC-003**: 0 tệp xuất ra ngoài được tạo khi chưa có chỉ huy duyệt trong bộ ca kiểm thử (ít nhất: chưa duyệt, người duyệt sai vai trò, bản đã đổi sau khi duyệt).
- **SC-004**: 0 số điện thoại, họ tên hoặc nguyên văn tin xuất hiện trong sitrep và CAP của S1 khi quét tự động.
- **SC-005**: Tạo sitrep trên kho 200 sự vụ ≤ 3 giây `[Mục tiêu]`.
- **SC-006**: 100% lần duyệt và xuất ra ngoài có đúng một bản ghi nhật ký và chuỗi băm còn hợp lệ.

## Câu hỏi cần làm rõ (tối đa 3, chờ người duyệt)

1. **Vùng trong CAP: `circle` hay `polygon`?** Tiêu chí gốc F17 ghi `area/polygon`. Mã hiện dùng `circle` với bán kính theo độ chính xác vị trí, và đó cũng là kiểu hợp lệ của CAP. Chọn: **A** giữ `circle` cho điểm sự vụ (thể hiện đúng độ bất định của vị trí) và thêm `polygon` cho vùng ngập khi có; **B** chỉ `polygon`, xấp xỉ vòng tròn bằng đa giác; **C** giữ như hiện tại và sửa tiêu chí gốc thành "circle hoặc polygon". Đề xuất: A, vì giữ đúng nghĩa độ bất định. Chọn A hoặc C nghĩa là nới tiêu chí gốc, nên cần người duyệt đồng ý và ghi lý do.
2. **Mẫu báo cáo nhanh nào?** Tiêu chí ghi "theo mẫu báo cáo nhanh" nhưng đội chưa có mẫu chính thức của Ban Chỉ huy PTDS. Đề xuất: GĐ0 dùng mẫu của đội (bản hiện có); GĐ1 đối chiếu khi xin được mẫu thật từ người thực hành (liên quan nhiệm vụ phỏng vấn ở issue #3).

## Assumptions

- Ở GĐ0 "xuất ra ngoài" nghĩa là chỉ huy duyệt rồi tải tệp (sitrep, CAP); chưa gửi tới hệ thống nào. Gửi cho 112/113 hoặc cấp tỉnh thuộc F36.
- Danh tính và vai trò ở GĐ0 là tài khoản demo (F26); spec này chỉ yêu cầu hai điểm xuất đòi danh tính.
- Lược đồ chính thức CAP 1.2 của OASIS được dùng làm chuẩn kiểm tra; cách tích hợp kiểm tra thuộc plan.
- Quy tắc xếp mức, gộp trùng và điều động không đổi; sitrep chỉ đọc kết quả của chúng.
- Số "đang chờ cứu (đã biết số)" chỉ cộng những sự vụ có ghi số người; sitrep nêu rõ giới hạn này.
- Tiêu chí chấp nhận gốc của F17 trong `docs/FEATURES.md` được dùng nguyên; chỗ lệch được nêu thành câu hỏi, không tự nới.

## Dependencies

F11 (xếp mức, nguồn số liệu), F18 (Policy, POL-006), F03 (điểm dừng chờ người cho bước duyệt), F26 (danh tính). Cung cấp nền cho F36.

## Bất biến và cổng hiến pháp liên quan

- Bất biến: AG2 (số liệu không do mô hình đếm), AG3, AG6; liên quan I7.
- Cổng Constitution Check dự kiến cần trả lời ở plan: CC-01, CC-02, CC-04, CC-05, CC-06, CC-07, CC-08, CC-09 (nếu thêm thư viện kiểm tra lược đồ), CC-11, CC-12.
