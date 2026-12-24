# F17 — Báo cáo tình hình và xuất CAP 1.2

**Mã tính năng**: F17
**Mô-đun**: M6
**Giai đoạn**: GĐ0 + GĐ1
**Cỡ**: M
**Vai phụ trách**: Vai B (Backend và điều phối)
**Nhánh spec**: `spec/F17-sitrep-cap-export`
**Thư mục**: `specs/017-sitrep-cap-export/`
**Ngày tạo**: 10/12/2026
**Trạng thái**: Nháp
**Người soạn**: Hiếu Yuto (@yuutosolonely), chủ spec theo #13 mục 10; bản nháp do trợ lý AI soạn, PR #9
**Đầu vào**: `docs/FEATURES.md` mục 3, F17; hiến pháp `.specify/memory/constitution.md` (nguyên tắc I, IV, V, VII, VIII); mô tả PR #5 mục "Chưa làm"

## Tóm tắt

Người chỉ huy có bản báo cáo nhanh tình hình cứu nạn bằng tiếng Việt, mọi con số lấy thẳng từ kho (không do mô hình đếm), và bản tin CAP 1.2 theo chuẩn OASIS để trao đổi với cấp trên. Hệ thống chỉ soạn bản nháp; xuất ra ngoài chỉ sau khi người chỉ huy ký duyệt một bản cụ thể, và bản xuất không chứa dữ liệu cá nhân. GĐ0 dùng mẫu điền số và CAP trạng thái `Exercise`; GĐ1 đối chiếu mẫu báo cáo thật và cho phép văn do mô hình viết lại, có nhãn.

## Clarifications

### Phiên 2026-12-10

Hai câu dưới đây là giả định mặc định chốt khi lập plan, theo chỉ định của Tiến ở #2 (làm plan ngay, chỗ spec cần sửa
thì sửa trong cùng PR). Tiến hoặc Minh đổi được bằng góp ý trên PR #9; đổi thì sửa research.md mục R1 và các việc liên
quan trong tasks.md.

- H: Vùng trong CAP là `circle` hay `polygon`? → Đ: Mỗi vùng có cả hai: một `polygon` 32 đỉnh ngoại tiếp vòng bất định
  và `circle` giữ đúng bán kính bất định. Căn cứ: CAP 1.2 cho một `area` chứa nhiều `polygon` và `circle`, vùng là hợp
  của chúng; tiêu chí gốc `area/polygon` được giữ nguyên, không phải nới; bán kính vẫn thể hiện độ bất định của vị trí
  theo hàm bán kính bất định của F08. Không đưa lớp vùng ngập minh họa vào bản xuất ra ngoài.
- H: Mẫu báo cáo nhanh nào? → Đ: GĐ0 dùng mẫu của đội (mục 1 đến 8 hiện có). GĐ1 đối chiếu với mẫu thật khi xin được qua
  phỏng vấn người thực hành (issue #3); chưa có mẫu thật trước 07/01 thì AC-F17-13 giữ "Chưa" kèm lý do. Căn cứ: đội chưa
  có mẫu chính thức của Ban Chỉ huy Phòng thủ dân sự; không tự dựng một mẫu rồi gọi là mẫu chính thức.
- H: Báo cáo nhanh có dòng "DIỄN TẬP" khi chạy ở phòng diễn tập của F35 (GĐ2+) không? → Đ: Có. Khi `run_mode == drill`,
  dòng đầu tiên của báo cáo nhanh (trên màn hình, bản in và tệp xuất) là "DIỄN TẬP: không phải tình hình thật", và bản
  tin CAP luôn là `Exercise` (FR-008 đã có). Dòng đặt ở bước lập báo cáo chung, nên F35 không cần tự thêm ở bước xuất
  riêng. Căn cứ: Tiến hỏi ở PR #39 (F35, câu Q8).

## Kịch bản người dùng và kiểm thử (User Scenarios & Testing) *(bắt buộc)*

### User Story 1 — Sitrep đúng số liệu, bàn trực tạo được ngay [GĐ0] (Ưu tiên story: Cao)

**Vai trò người dùng**: cán bộ trực bàn xã (`truc_xa`); người chỉ huy (`chi_huy`)

Người chỉ huy cần một bản báo cáo nhanh đúng từng con số để báo cáo lên trên. Cán bộ trực tạo bản nháp bất cứ lúc nào mà không phải đếm tay.

**Vì sao ưu tiên này**: Tiết kiệm công sức lớn nhất cho bàn trực và là bằng chứng "số liệu không do mô hình đếm" (AG2) trước ban giám khảo.

**Kiểm thử độc lập**: Dựng kho với số sự vụ đã biết, tạo sitrep và so từng con số với truy vấn trực tiếp vào kho.

**Kịch bản chấp nhận**:

1. **AC-F17-01** — (tiêu chí gốc 1 của F17) **Given** kho có 12 sự vụ P1 đang mở, trong đó 3 chưa có đội, **When** tạo sitrep, **Then** mọi con số trong sitrep khớp kết quả truy vấn kho (kiểm tự động).
2. **AC-F17-04** — **Given** kho trống, **When** tạo sitrep, **Then** sitrep vẫn hợp lệ, mọi số bằng 0 và không có câu nào bị cắt hay lỗi.
3. **AC-F17-05** — **Given** kho thay đổi giữa hai lần tạo, **When** tạo lại, **Then** số liệu phản ánh kho tại thời điểm tạo và có ghi thời điểm.
4. **AC-F17-06** — **Given** sitrep có phần văn do mô hình viết lại (nếu bật), **When** so với bảng số đã tính, **Then** mọi con số trong văn bản trùng bảng số và bản có nhãn rõ "văn do mô hình viết".

---

### User Story 2 — Chỉ huy ký duyệt trước khi xuất ra ngoài [GĐ0] (Ưu tiên story: Cao)

**Vai trò người dùng**: người chỉ huy (`chi_huy`)

Báo cáo lên cấp trên mang trách nhiệm pháp lý của Ban Chỉ huy. Hệ thống chỉ soạn bản nháp; người chỉ huy xem, duyệt, rồi mới xuất ra ngoài.

**Vì sao ưu tiên này**: Nguyên tắc I và V của hiến pháp: xuất báo cáo hay bản tin CAP ra ngoài là hành động có hậu quả và phải có người phê duyệt.

**Kiểm thử độc lập**: Tạo bản nháp bằng tài khoản cán bộ trực, thử xuất ra ngoài (bị chặn), rồi duyệt bằng tài khoản chỉ huy và xuất lại.

**Kịch bản chấp nhận**:

1. **AC-F17-02** — (tiêu chí gốc 2 của F17) **Given** sitrep đã duyệt, **When** xuất CAP, **Then** tệp hợp lệ với lược đồ chính thức CAP 1.2, có `language = vi-VN` và `area/polygon` (mỗi vùng kèm `circle` giữ bán kính bất định; làm rõ 1).
2. **AC-F17-03** — (tiêu chí gốc 3 của F17) **Given** chưa có phê duyệt, **When** yêu cầu xuất ra ngoài, **Then** Policy trả `HOI_NGUOI`.
3. **AC-F17-07** — **Given** chưa có phê duyệt, **When** yêu cầu xuất ra ngoài, **Then** không có tệp nào được tạo ra cho bên ngoài và nhật ký ghi lần thử.
4. **AC-F17-08** — **Given** cán bộ trực (không phải chỉ huy), **When** bấm duyệt, **Then** bị từ chối và nhật ký ghi việc bị chặn.
5. **AC-F17-09** — **Given** chỉ huy đã duyệt một bản, **When** số liệu thay đổi và có người yêu cầu xuất lại, **Then** phải duyệt lại bản mới; bản đã duyệt cũ chỉ xuất được đúng nội dung đã duyệt, không lấy số mới.
6. **AC-F17-10** — **Given** chỉ huy duyệt, **When** xem nhật ký, **Then** có đúng một bản ghi ghi rõ ai duyệt, bản nào, lúc nào, kèm dấu vết nội dung đã duyệt.

---

### User Story 3 — Bản xuất ra ngoài không làm lộ dữ liệu cá nhân [GĐ0] (Ưu tiên story: Cao)

**Vai trò người dùng**: người chỉ huy (`chi_huy`); cấp trên nhận báo cáo

Báo cáo gửi cấp trên hay đối tác không được chứa họ tên, số điện thoại hay nguyên văn tin của người dân.

**Vì sao ưu tiên này**: Nguyên tắc VIII; một bản CAP rò rỉ dữ liệu cá nhân là sự cố nghiêm trọng hơn một bản sai số liệu.

**Kiểm thử độc lập**: Chạy kịch bản S1 rồi quét cả sitrep và CAP tìm số điện thoại, họ tên và đoạn văn tin gốc.

**Kịch bản chấp nhận**:

1. **AC-F17-11** — **Given** kho có sự vụ có số điện thoại và họ tên người báo, **When** xuất sitrep và CAP, **Then** không xuất hiện số điện thoại, họ tên hay nguyên văn tin gốc trong bản xuất.
2. **AC-F17-12** — **Given** CAP của sự vụ có tọa độ chính xác, **When** xuất, **Then** vùng địa lý chỉ dùng độ chính xác đã có ở bước xác định vị trí (hiện tại là bán kính theo mức phân giải), và phạm vi là hạn chế, không phải cảnh báo công cộng.

---

### User Story 4 — Văn bản theo mẫu báo cáo nhanh của Ban Chỉ huy [GĐ1] (Ưu tiên story: Trung bình)

**Vai trò người dùng**: người chỉ huy (`chi_huy`)

Ở Chung kết, sitrep theo đúng khuôn mẫu mà Ban Chỉ huy phòng thủ dân sự dùng, để người dùng thật nhận ra ngay.

**Vì sao ưu tiên này**: Làm tăng giá trị ứng dụng ở tiêu chí khả thi, nhưng cần có mẫu thật từ người thực hành.

**Kiểm thử độc lập**: So sitrep với mẫu thật do cán bộ cung cấp, từng mục một.

**Kịch bản chấp nhận**:

1. **AC-F17-13** — **Given** mẫu báo cáo nhanh thật đã được cung cấp, **When** tạo sitrep, **Then** các mục và thứ tự khớp mẫu, các mục hệ thống không có dữ liệu được ghi rõ "chưa có". Chưa có mẫu thật trước 07/01 thì giữ "Chưa" (làm rõ 2).

---

### User Story 5 — Văn do mô hình viết lại, số vẫn do kho [GĐ1] (Ưu tiên story: Thấp)

**Vai trò người dùng**: người chỉ huy (`chi_huy`)

Khi có mạng, mô hình ngôn ngữ làm câu chữ mượt hơn nhưng không được đụng tới con số.

**Vì sao ưu tiên này**: Chỉ là phần trình bày; không cần cho 12/12.

**Kiểm thử độc lập**: Chạy kiểm thử khẳng định đổi văn bản do mô hình viết không làm đổi bảng số.

**Kịch bản chấp nhận**:

1. **AC-F17-14** — **Given** chế độ OFFLINE hoặc mô hình lỗi, **When** tạo sitrep, **Then** dùng mẫu điền số, không lỗi, nhãn nguồn là mẫu.
2. **AC-F17-15** — **Given** mô hình viết ra một con số khác bảng số, **When** kiểm tra, **Then** văn bản bị loại và dùng mẫu điền số.

---

### User Story 6 — Mã băm gốc của nhật ký in trên báo cáo [GĐ1] (Ưu tiên story: Trung bình)

**Vai trò người dùng**: người chỉ huy (`chi_huy`); người kiểm toán

Báo cáo (kể cả bản in giấy) mang mã băm gốc của nhật ký quyết định tại thời điểm tạo, để người nhận đối chiếu rằng nhật ký phía sau báo cáo chưa bị sửa.

**Vì sao ưu tiên này**: Mục này nằm trong kế hoạch chung (đề xuất của Tiến ở #2 mục A3, đã ghi vào #13 mục 10 cho F02 và F17). Là phần "hệ thống chứng minh" của nguyên tắc "AI đề xuất, người chỉ huy quyết định, hệ thống chứng minh".

**Kiểm thử độc lập**: Tạo báo cáo, lấy mã băm in trên báo cáo, đối chiếu với mã băm đầu của nhật ký cùng thời điểm; sửa một bản ghi nhật ký rồi kiểm tra đối chiếu báo đỏ.

**Kịch bản chấp nhận**:

1. **AC-F17-16** — **Given** nhật ký quyết định hợp lệ, **When** tạo sitrep, **Then** báo cáo in neo nhật ký (số thứ tự và mã băm của bản ghi cuối, theo F02) và thời điểm lấy neo, và neo này trùng bản ghi cuối của nhật ký tại thời điểm đó.
2. **AC-F17-17** — **Given** một bản ghi nhật ký đã bị sửa sau khi báo cáo được tạo, **When** đối chiếu mã băm in trên báo cáo với nhật ký, **Then** việc đối chiếu báo không khớp và cho biết bản ghi đầu tiên bị lệch.

---

### Trường hợp biên (Edge Cases)

- Sự vụ không có tọa độ: vẫn tính trong sitrep (mục "thiếu vị trí") nhưng không có `area` trong CAP.
- Không có sự vụ P1 hoặc P2 nào mở: CAP vẫn hợp lệ hoặc hệ thống từ chối xuất kèm lý do rõ ràng; không xuất tệp rỗng gây hiểu nhầm là "hết nguy hiểm".
- Dữ liệu là tổng hợp (demo): trạng thái CAP luôn là `Exercise`; chỉ đặt `Actual` khi vận hành thật với dữ liệu thật, có chỉ huy duyệt (POL-006).
- Sự vụ P1 ở `ESCALATED`: vẫn tính là "P1 chưa có đội", đếm cùng một tập với bàn trực (F12); dòng "đã đề nghị cấp trên hỗ trợ" là một phần của số đó.
- Báo cáo lập trong lúc phát lại kịch bản: ghi nguồn là kịch bản tổng hợp và CAP giữ `Exercise` (F04).
- Báo cáo lập ở phòng diễn tập của F35 (GĐ2+): dòng đầu "DIỄN TẬP: không phải tình hình thật" và CAP giữ `Exercise` (FR-016).
- Hai người cùng bấm duyệt một bản: chỉ một bản ghi duyệt có hiệu lực, người sau nhận thông báo "đã được duyệt".
- Chỉ huy duyệt rồi dữ liệu kho đổi trước khi xuất: bản xuất đúng với bản đã duyệt (FR-005).
- Văn bản có ký tự tiếng Việt, dấu và ký hiệu đặc biệt: tệp CAP vẫn hợp lệ, hiển thị đúng.
- Sự vụ có tên xã cũ (trước 1/7/2025) và mới: sitrep dùng tên mới, có chú thích tên cũ khi có.

## Yêu cầu (Requirements) *(bắt buộc)*

### Yêu cầu chức năng (Functional Requirements)

- **FR-001**: Mọi con số trong sitrep PHẢI lấy từ kho dữ liệu; KHÔNG ĐƯỢC để mô hình ngôn ngữ đếm hay ước lượng (AG2). Mọi con số trong sitrep PHẢI có thể đối chiếu với một truy vấn kho. (AC-F17-01, AC-F17-04)
- **FR-002**: Hệ thống PHẢI có hợp đồng dữ liệu `SitRep` (bảng số, văn bản, thời điểm, nguồn của văn bản) và `CAPAlert`, định nghĩa cùng bộ hợp đồng miền.
- **FR-003**: Việc xuất sitrep hoặc CAP ra ngoài PHẢI được biểu diễn thành `ProposedAction` loại `XUAT_BAO_CAO`, đi qua Policy Guardian và áp POL-006; hai chế độ "nội bộ" và "ra ngoài" PHẢI phân biệt rõ trong dữ liệu. (AC-F17-03)
- **FR-004**: Xuất ra ngoài (mọi `audience` khác `noi_bo`) PHẢI cần chỉ huy ký duyệt một bản **cụ thể**; không có duyệt thì Policy PHẢI trả `HOI_NGUOI` và KHÔNG ĐƯỢC tạo tệp cho bên ngoài. (AC-F17-03, AC-F17-07, AC-F17-08)
- **FR-005**: Bản đã duyệt PHẢI cố định: nội dung xuất ra đúng bằng nội dung đã duyệt (nhận biết bằng dấu vết nội dung); số liệu đổi thì PHẢI duyệt lại. (AC-F17-09)
- **FR-006**: Mỗi lần duyệt và mỗi lần xuất ra ngoài PHẢI có đúng một bản ghi nhật ký, chứa người duyệt, thời điểm, định danh và dấu vết nội dung của bản. (AC-F17-10)
- **FR-007**: Tệp CAP PHẢI hợp lệ theo lược đồ chính thức CAP 1.2 của OASIS và PHẢI được kiểm bằng kiểm thử tự động trên mọi tệp sinh ra trong kịch bản S1; tệp có `language = vi-VN` và `area` cho từng sự vụ đưa vào (mỗi vùng có `polygon` và `circle`, làm rõ 1). (AC-F17-02)
- **FR-008**: Trạng thái CAP PHẢI là `Exercise` khi dữ liệu là tổng hợp; chỉ được là `Actual` khi cấu hình vận hành thật và có chỉ huy duyệt.
- **FR-009**: `msgType` PHẢI phản ánh đúng vòng đời: bản đầu tiên là thông báo mới, các bản sau là cập nhật có tham chiếu tới bản trước. Người gửi (`sender`) và định danh PHẢI cấu hình được, KHÔNG ĐƯỢC dùng địa chỉ mẫu. Theo CAP 1.2: bản đầu `msgType = Alert`; bản sau `Update` có `references` dạng "sender,identifier,sent" của bản trước.
- **FR-010**: Bản xuất ra ngoài KHÔNG ĐƯỢC chứa họ tên, số điện thoại hay nguyên văn tin gốc; phạm vi CAP PHẢI là hạn chế. (AC-F17-11, AC-F17-12)
- **FR-011**: Nếu có văn do mô hình viết, bản đó PHẢI mang nhãn nguồn; mọi con số trong văn PHẢI trùng bảng số; khi lệch hoặc mô hình lỗi PHẢI dùng mẫu điền số. Ở OFFLINE PHẢI dùng mẫu điền số. (AC-F17-06, AC-F17-14, AC-F17-15)
- **FR-012**: Giao diện PHẢI ghi rõ bản đang xem là "nháp nội bộ" hay "đã duyệt" và PHẢI có nhãn chế độ vận hành; mọi thông báo bằng tiếng Việt có dấu.
- **FR-013**: Hai điểm xuất báo cáo PHẢI đòi danh tính và vai trò (F26); bản nháp nội bộ chỉ cho cán bộ trực, chỉ huy và quản trị xem.
- **FR-015**: Báo cáo PHẢI in mã băm gốc của nhật ký quyết định và thời điểm lấy mã; việc đối chiếu với nhật ký PHẢI phát hiện được bản ghi bị sửa. [GĐ1] (AC-F17-16, AC-F17-17)
- **FR-014**: Mọi chỉ tiêu số trong spec này gắn nhãn `[Mục tiêu]` cho tới khi đo trên tập kiểm thử đóng băng (AG8).
- **FR-016**: Khi chạy ở phòng diễn tập (F35) hoặc số liệu là dữ liệu thử (dữ liệu tổng hợp hay đang phát lại, cùng điều kiện giữ CAP ở `Exercise`; bổ sung 24/12/2026, Claude, Minh chưa rà), báo cáo nhanh PHẢI có dòng đầu "DIỄN TẬP: không phải tình hình thật" trên màn hình, bản in và tệp xuất, và CAP PHẢI là `Exercise`; vận hành thật KHÔNG ĐƯỢC có dòng này. [GĐ2+]

### Thực thể chính (Key Entities)

- **Báo cáo tình hình (`SitRep`)**: bảng số, văn bản, thời điểm tạo, nguồn văn bản (mẫu hoặc mô hình), trạng thái nháp, đã duyệt hoặc đã xuất, dấu vết nội dung.
- **Cảnh báo CAP (`CAPAlert`)**: nội dung CAP 1.2 sinh từ một bản đã duyệt, kèm trạng thái `Exercise` hoặc `Actual`.
- **Bản ghi duyệt**: ai duyệt bản nào lúc nào; gắn với `DecisionLogEntry`.
- **Neo nhật ký in trên báo cáo**: số thứ tự và mã băm của bản ghi cuối của nhật ký tại thời điểm tạo báo cáo (dạng neo của F02), kèm thời điểm; dùng để đối chiếu nhật ký chưa bị sửa.

## Hợp đồng dữ liệu vào/ra

| Hướng | Hợp đồng | Trường dùng tới | Validator ngữ nghĩa cần có |
|---|---|---|---|
| Vào | `Incident` | trạng thái, mức, xã, số người, nhóm dễ tổn thương, mã phiếu, vị trí | chỉ đọc, không sửa sự vụ |
| Vào | `Team` | trạng thái đội | chỉ đọc |
| Ra | `SitRep` (mới) | bảng số, văn bản, thời điểm, nguồn văn bản, dấu vết nội dung | mọi con số trong văn trùng bảng số |
| Ra | `CAPAlert` (mới) | nội dung CAP, trạng thái, bản đã duyệt nguồn | hợp lệ theo lược đồ CAP 1.2; không có dữ liệu cá nhân |
| Ra | `ProposedAction` | loại `XUAT_BAO_CAO`, đối tượng nội bộ hay bên ngoài, tác nhân, vai trò | ra ngoài phải có bản đã duyệt |
| Ra | `PolicyVerdict` | POL-006, kết luận | chưa duyệt thì không có tệp ra ngoài |
| Vào | `DecisionLogEntry` | mã băm đầu của nhật ký | chuỗi băm còn hợp lệ khi lấy mã |
| Ra | `DecisionLogEntry` | người duyệt, định danh bản, dấu vết nội dung | một bản ghi cho mỗi lần duyệt và mỗi lần xuất |

## Trạng thái nghiệp vụ chạm tới

Tính năng không đổi trạng thái sự vụ.

Tính năng chỉ đọc kho và ghi nhật ký; trạng thái của một bản báo cáo là "nháp" → "đã duyệt" → "đã xuất".

## Bất biến liên quan

| Mã | Tính năng giữ bất biến thế nào | Kịch bản chứng minh |
|---|---|---|
| AG2 | Số liệu không do mô hình đếm; mô hình chỉ viết văn từ bảng số đã tính | AC-F17-01, AC-F17-15 |
| AG3 | Xuất ra ngoài là tác dụng phụ, chỉ chạy sau khi chỉ huy duyệt và qua Policy | AC-F17-03, AC-F17-07 |
| AG6 | Bản xuất không chứa dữ liệu cá nhân | AC-F17-11 |
| I7 | Mỗi lần duyệt và xuất có đúng một bản ghi nhật ký | AC-F17-10 |

## Vai trò của LLM

- **LLM làm**: có thể viết lại văn sitrep từ bảng số đã tính, chỉ ở ONLINE hoặc DEGRADED, có nhãn "văn do mô hình viết".
- **LLM không làm**: không đếm hay tổng hợp số liệu (nguyên tắc IV); không quyết định có xuất ra ngoài hay không (chỉ người chỉ huy); không sinh nội dung CAP (mã tất định từ dữ liệu có kiểu).
- **Khi LLM hỏng hoặc vắng**: dùng mẫu điền số tất định; đây là mặc định ở GĐ0 và ở OFFLINE.

## Hành động có hậu quả và người phê duyệt

| Hành động | Vai trò phê duyệt | Điểm dừng chờ duyệt | Mã luật chính sách | Bản ghi nhật ký |
|---|---|---|---|---|
| Tạo bản nháp nội bộ (`XUAT_BAO_CAO`, đối tượng nội bộ) | Không cần | Không | POL-006 cho phép | người tạo, thời điểm |
| Ký duyệt bản báo cáo (`XUAT_BAO_CAO`) | `chi_huy` | Có | POL-006 | người duyệt, định danh bản, dấu vết nội dung |
| Xuất sitrep hoặc CAP ra ngoài (`XUAT_BAO_CAO`, đối tượng bên ngoài) | `chi_huy`, bản đã duyệt | Có | POL-006 | người xuất, bản đã duyệt |

## Hành vi theo chế độ vận hành

| Chế độ | Hành vi | Nhãn hiển thị |
|---|---|---|
| ONLINE | Sitrep dùng mẫu hoặc văn do mô hình viết (có nhãn); CAP như nhau ở mọi chế độ | nguồn văn: mẫu hoặc mô hình; nhãn ONLINE |
| DEGRADED | Như ONLINE nhưng văn do mô hình viết chỉ khi mô hình khả dụng; nếu không dùng mẫu | nguồn văn; nhãn DEGRADED |
| OFFLINE | Chỉ mẫu điền số; toàn bộ tính năng chạy không cần mạng | nguồn văn: mẫu; nhãn OFFLINE trên bản báo cáo |

## Dữ liệu cá nhân

| Trường | Là dữ liệu cá nhân? | Nơi lưu | Ai được xem | Có đi ra ngoài hệ thống? |
|---|---|---|---|---|
| Bảng số tổng hợp | Không | Bản báo cáo | bàn trực, chỉ huy, cấp trên | Có, sau khi chỉ huy duyệt |
| Mã phiếu, xã, số người, tọa độ ở độ chính xác của vị trí | Có thể nhận diện hộ | Bản CAP | chỉ huy, cấp trên | Có, chỉ khi chỉ huy duyệt, phạm vi hạn chế |
| Họ tên, số điện thoại, nguyên văn tin | Có | Kho dữ liệu cá nhân, tham chiếu bằng `contact_ref` | bàn trực | Không bao giờ đưa vào sitrep hoặc CAP |
| Bản ghi duyệt | Không có dữ liệu cá nhân thô | Nhật ký | chỉ huy, kiểm toán | Không |

## Tiêu chí thành công (Success Criteria) *(bắt buộc)*

### Kết quả đo được (Measurable Outcomes)

- **SC-001**: 100% con số trong sitrep khớp truy vấn kho ở mọi kịch bản kiểm thử, kể cả kho trống và kho 12 P1 trong đó 3 chưa có đội. [Mục tiêu]
- **SC-002**: 100% tệp CAP sinh ra từ kịch bản S1 qua kiểm tra lược đồ CAP 1.2. [Mục tiêu]
- **SC-003**: 0 tệp xuất ra ngoài được tạo khi chưa có chỉ huy duyệt trong bộ ca kiểm thử (ít nhất: chưa duyệt, người duyệt sai vai trò, bản đã đổi sau khi duyệt). [Mục tiêu]
- **SC-004**: 0 số điện thoại, họ tên hoặc nguyên văn tin xuất hiện trong sitrep và CAP của S1 khi quét tự động. [Mục tiêu]
- **SC-005**: Tạo sitrep trên kho 200 sự vụ ≤ 3 giây. [Mục tiêu]
- **SC-006**: 100% lần duyệt và xuất ra ngoài có đúng một bản ghi nhật ký và chuỗi băm còn hợp lệ. [Mục tiêu]

## Phụ thuộc

- F11 — Xếp mức ưu tiên (nguồn số liệu)
- F18 — Policy Guardian, luật POL-006
- F03 — Điểm dừng chờ người cho bước duyệt
- F26 — Danh tính và vai trò
- F02 — Nhật ký chuỗi băm (neo nhật ký in trên báo cáo: F02-T032, F02-T039)
- F08 — Hàm bán kính bất định cho vùng CAP (F08-T016)
- F04 — Nhãn kịch bản tổng hợp khi phát lại
- F12 — Đếm "P1 chưa có đội" cùng tập với bàn trực
- F19 — Nhãn chế độ vận hành
- Cung cấp nền cho F36

## Ngoài phạm vi

- Gửi trực tiếp cho 112, 113 hoặc cấp tỉnh; EDXL; ký số (F36, GĐ2+).
- Tự phát cảnh báo đại chúng: hệ thống chỉ soạn bản tin để người có thẩm quyền phát.
- Quy tắc xếp mức, gộp trùng và điều động (F09, F11, F14); sitrep chỉ đọc kết quả.

## Giả định (Assumptions)

- Ở GĐ0 "xuất ra ngoài" nghĩa là chỉ huy duyệt rồi tải tệp (sitrep, CAP); chưa gửi tới hệ thống nào. Gửi cho 112/113 hoặc cấp tỉnh thuộc F36.
- Phụ thuộc bên ngoài (112, 113, cấp tỉnh) phải có bản giả lập đi kèm; giao diện ghi rõ "mô phỏng" khi dùng bản giả lập, để không ai hiểu là đã nối với 113 thật (luật chung của kế hoạch, #2 mục A5).
- Danh tính và vai trò ở GĐ0 là tài khoản demo (F26); spec này chỉ yêu cầu hai điểm xuất đòi danh tính.
- Lược đồ chính thức CAP 1.2 của OASIS được dùng làm chuẩn kiểm tra; cách tích hợp kiểm tra thuộc plan.
- Số "đang chờ cứu (đã biết số)" chỉ cộng những sự vụ có ghi số người; sitrep nêu rõ giới hạn này.
- Tiêu chí chấp nhận gốc của F17 trong `docs/FEATURES.md` được dùng nguyên (AC-F17-01 đến AC-F17-03); chỉ được bổ sung (AC-F17-16 và AC-F17-17 theo kế hoạch chung #13); chỗ lệch được nêu thành câu hỏi, không tự nới.
- Ở GĐ0, việc nối luật xuất báo cáo vào điểm xuất CAP (đòi danh tính, chỉ người chỉ huy) do F18 làm (F18-T022, F18-T024, F18-T025); F17 dẫn mã việc này, không làm lại. Duyệt một bản cụ thể có dấu vết nội dung là việc GĐ1 của F17.
- Bán kính vùng CAP lấy từ hàm bán kính bất định của F08 (F08-T016); mã ứng viên nằm trên nhánh sửa lỗi GĐ0 của Minh (README của bộ spec mục 4.2).

## Hiện trạng (đối chiếu mã ngày 10/12/2026, commit f79e2cc)

Đối chiếu bằng cách đọc mã, chạy lại kiểm thử báo cáo và gọi thử hai điểm xuất báo cáo trên `feat/khung-du-an`. Cột "Việc còn lại" trỏ tới mã việc trong `tasks.md`.

| AC-ID | Trạng thái | Bằng chứng (tệp:dòng, tên kiểm thử) | Việc còn lại |
|---|---|---|---|
| AC-F17-01 | Đạt | Cập nhật 25/12 (Claude, Minh chưa rà): `backend/tests/test_sitrep_numbers.py::test_every_number_matches_store`, `backend/tests/test_sitrep_numbers.py::test_p1_unassigned_includes_escalated` | — |
| AC-F17-02 | Đạt | Cập nhật 25/12 (Claude, Minh chưa rà): `backend/tests/test_cap_schema.py::test_every_s1_cap_valid_against_oasis_xsd`, `backend/tests/test_cap_structure.py::test_cap_required_elements_in_order`, `backend/tests/test_cap_structure.py::test_area_has_polygon_and_circle` | — |
| AC-F17-03 | Đạt | `backend/tests/test_api.py::test_cap_export_is_for_the_commander_only` (chưa có bản duyệt thì `GET /api/reports/cap` trả 403 `HOI_NGUOI` qua POL-006); `backend/tests/test_report_approval.py::test_external_export_needs_approved_version` | — |
| AC-F17-04 | Đạt | Cập nhật 25/12 (Claude, Minh chưa rà): `backend/tests/test_sitrep_numbers.py::test_empty_store_numbers_zero`, `backend/tests/test_sitrep_numbers.py::test_empty_store_text_complete` | — |
| AC-F17-05 | Đạt | Cập nhật 25/12 (Claude, Minh chưa rà): `backend/tests/test_sitrep_numbers.py::test_numbers_at_creation_time` | — |
| AC-F17-06 | Đạt | Cập nhật 25/12 (Claude, Minh chưa rà): `backend/tests/test_sitrep_rewrite.py::test_rewrite_labelled` (với mô hình giả lập) | — |
| AC-F17-07 | Đạt | `backend/tests/test_api.py::test_cap_export_is_for_the_commander_only` (không có tệp, nhật ký có `POLICY:HOI_NGUOI` cho từng lần thử); `backend/tests/test_report_approval.py::test_external_export_needs_approved_version` | — |
| AC-F17-08 | Đạt | `backend/tests/test_api.py::test_cap_export_is_for_the_commander_only` (cán bộ trực, đội trưởng nhận 403); `backend/tests/test_report_approval.py::test_operator_cannot_approve` (bấm duyệt bị chặn, nhật ký có `AUTH:TU_CHOI`) | — |
| AC-F17-09 | Đạt | Cập nhật 25/12 (Claude, Minh chưa rà): `backend/tests/test_report_approval.py::test_changed_numbers_need_reapproval` | — |
| AC-F17-10 | Đạt | Cập nhật 25/12 (Claude, Minh chưa rà): `backend/tests/test_report_approval.py::test_one_ledger_entry_per_approval` | — |
| AC-F17-11 | Đạt | `backend/tests/test_report_privacy.py::test_no_personal_data_in_sitrep_or_cap` (sau S1: không số điện thoại, họ tên, nguyên văn tin, mã phiếu); `backend/tests/test_cap_structure.py::test_cap_never_carries_a_ticket_code` | — |
| AC-F17-12 | Một phần | `backend/src/cuunan/reports/cap.py:18,52` (bán kính theo mức phân giải, phạm vi hạn chế) | T018, T020 (GĐ0, cần F08-T016) |
| AC-F17-13 | Chưa | — | T022, T023, T024 (GĐ1, cần mẫu thật) |
| AC-F17-14 | Đạt | Cập nhật 25/12 (Claude, Minh chưa rà): `backend/tests/test_sitrep_rewrite.py::test_offline_uses_template` | — |
| AC-F17-15 | Đạt | Cập nhật 25/12 (Claude, Minh chưa rà): `backend/tests/test_sitrep_rewrite.py::test_wrong_number_rejected` | — |
| AC-F17-16 | Một phần | `backend/src/cuunan/ledger/ledger.py:58` (có mã băm đầu); `backend/src/cuunan/api/main.py:237` (chỉ trả mã này ở điểm kiểm chứng nhật ký) | T027, T028 (GĐ1, cùng F02-T032, F02-T039) |
| AC-F17-17 | Đạt | Cập nhật 25/12 (Claude, Minh chưa rà): `backend/tests/test_report_anchor.py::test_tampered_ledger_reports_first_bad_entry` | — |

### Đối chiếu chi tiết

| Đã có | Còn thiếu so với tiêu chí chấp nhận |
|---|---|
| Sitrep tiếng Việt do mẫu tất định sinh ra từ một bảng số tính trực tiếp từ kho (không do mô hình đếm). Có tổng tin, sự vụ mở, mức ưu tiên, P1 chưa có đội và thời gian chờ lâu nhất, người đang chờ, nhóm dễ tổn thương, số đội đang bận, phân theo xã | Kiểm thử hiện chỉ xác nhận một con số (số P1) và có tiêu đề; **chưa có kiểm thử tự động khớp mọi con số trong sitrep với truy vấn kho** (tiêu chí 1) |
| Xuất CAP 1.2 với `status = Exercise`, `language = vi-VN`, `scope = Restricted`, một `area` cho mỗi sự vụ P1 và P2 đang mở có tọa độ | **Chưa kiểm hợp lệ theo lược đồ OASIS** (tiêu chí 2); vùng được mô tả bằng `circle` chứ tiêu chí gốc ghi `polygon` (làm rõ 1); `msgType` luôn là `Update` kể cả bản đầu; người gửi đang là địa chỉ mẫu `example.com` (`backend/src/cuunan/api/main.py:263`) |
| Chính sách POL-006 đã viết và có kiểm thử riêng: gửi ra ngoài cần chỉ huy ký duyệt, bản nháp nội bộ thì được | **Hai điểm xuất báo cáo không đòi danh tính, không gọi POL-006 và không có bước ký duyệt** (tiêu chí 3). Ai cũng tải được sitrep và CAP; nút "Tải CAP 1.2" trên giao diện tải thẳng |
| Dòng cuối sitrep ghi "bản nháp cần Chỉ huy ký duyệt trước khi gửi" | Dòng này chỉ là chữ; không có gì bắt buộc việc đó |
| Chạy được hoàn toàn không cần mạng và không cần mô hình ngôn ngữ | Chưa có hợp đồng dữ liệu `SitRep` và `CAPAlert` (FEATURES ghi rõ sẽ thêm ở F17); báo cáo đang là từ điển không có kiểu |
