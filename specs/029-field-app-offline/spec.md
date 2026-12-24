# F29 — Ứng dụng hiện trường ngoại tuyến

<!--
  Spec của F29 theo mẫu dự án (.specify/templates/overrides/spec-template.md).
  Quy ước: docs/FEATURES.md mục 5. Tự kiểm: python tools/check_specs.py --strict specs/029-field-app-offline
  Spec không chứa tên công nghệ; công nghệ và đường dẫn mã nằm ở plan.md (trừ mục "Hiện trạng").
-->

**Mã tính năng**: F29
**Mô-đun**: M4 (Ứng dụng hiện trường)
**Giai đoạn**: GĐ2+
**Cỡ**: L
**Vai phụ trách**: Vai D (ứng dụng trên điện thoại, lưu trên máy, đồng bộ phía máy); phối hợp Vai B (nhận và hợp nhất thao tác, hàng xung đột), Vai E (kiểm thử mất mạng, bộ giả lập SMS), Vai A (thời hạn lưu vệt GPS, đồng ý của đội)
**Nhánh spec**: `spec/F29-field-app-offline`
**Thư mục**: `specs/029-field-app-offline/`
**Ngày tạo**: 2026-12-11
**Trạng thái**: Nháp
**Chủ spec**: Tiến (theo #2)
**Đầu vào**: `docs/FEATURES.md` mục 3 (F29); đề án `docs/DE-AN-SAN-PHAM.md` mục 3.3 (M4) và mục 4.4 (quy tắc đồng bộ và xung đột); hiến pháp `.specify/memory/constitution.md` (nguyên tắc I, III, V, VI, VII); spec F15 (PR #8) cho thẻ nhiệm vụ và bốn nút; spec F10 (PR #20) cho sổ bằng chứng; spec F19 (PR #10) cho chế độ vận hành; spec F26 (PR #11) cho phân quyền; tài liệu tổng thể `docs/tong-the/` (PR #22), nhất là mục 8 của `02-kien-truc.md` (kết nối kèm bản giả lập)

## Tóm tắt

Ở GĐ0 và GĐ1, đội cứu hộ nhận thẻ nhiệm vụ và bấm bốn nút trên trang "Hiện trường" hoặc qua kênh nhắn tin (F15). Cả hai cách
đều cần mạng đúng lúc bấm: trong vùng lũ, sóng chập chờn, bấm "Đã đưa ra an toàn" khi mất sóng thì thao tác báo lỗi và đội phải
nhớ bấm lại. F29 làm **ứng dụng hiện trường chạy được khi mất mạng**:

- **Không mất thao tác**: thẻ nhiệm vụ lưu trên máy; bốn nút luôn bấm được; thao tác xếp hàng trên máy, mỗi thao tác có mã riêng,
  gửi lên khi có mạng và được ghi nhận **đúng một lần**, đúng thứ tự đội đã bấm.
- **Xung đột đưa cho người**: thao tác mâu thuẫn với trạng thái trên máy chủ (sự vụ đã giao đội khác, đã hủy giao trong lúc đội
  mất mạng) không được áp tự động; cán bộ trực thấy cả hai phía và quyết. Đúng quy tắc của đề án mục 4.4: hệ thống không tự
  chọn bên thắng.
- **Kiểm tra an toàn đội**: khi đang làm nhiệm vụ, ứng dụng ghi vệt vị trí theo chu kỳ; đội im lặng quá thời gian định trước thì
  bàn trực được nhắc **gọi kiểm tra**, không đổi gì tự động.
- **Ảnh bằng chứng** kèm thời gian và tọa độ vào sổ bằng chứng của sự vụ.
- **SMS dự phòng** khi không có dữ liệu di động nhưng còn sóng thoại.
- **Dữ liệu người dân trên máy đội** chỉ có khi đội được giao và bị xóa khi sự vụ đóng hoặc đội bị bỏ giao.

F29 không thay F15: thẻ, bốn nút, luật "chỉ đội được giao thấy liên lạc" và mốc "Đã tới" vẫn là của F15. F29 thêm lớp lưu trên
máy, hàng thao tác, hợp nhất, vệt vị trí, ảnh và SMS. Kênh SMS thật và ứng dụng nhỏ trong ứng dụng nhắn tin là bộ nối kèm bản
giả lập có nhãn "mô phỏng" (luật ở `docs/tong-the/02-kien-truc.md` mục 8).

## Clarifications

### Phiên 2026-12-11

- H: Ứng dụng cài được trên trình duyệt hay ứng dụng nhỏ trong ứng dụng nhắn tin? → Đ: Ứng dụng web cài được là đường chính: chạy
  được khi mất mạng ngay từ lúc mở máy, không chờ nhà cung cấp duyệt, cài từ trình duyệt. Ứng dụng nhỏ trong ứng dụng nhắn tin là
  **bộ nối thay thế** dùng cùng hợp đồng thao tác (User Story 7), chỉ làm khi F30 có tài khoản chính thức.
- H: Thao tác bấm lúc mất mạng được tính theo giờ nào? → Đ: Giữ **hai mốc**: giờ đội bấm (theo đồng hồ máy, kèm độ lệch đồng hồ đo
  lúc đồng bộ) và giờ máy chủ nhận. Chỉ số thời gian tiếp cận dùng giờ đội bấm đã hiệu chỉnh độ lệch; nhật ký ghi cả hai.
- H: Khi nào là xung đột cần người? → Đ: Khi thao tác không hợp lệ với trạng thái hiện tại trên máy chủ **và** kết quả không trùng
  với điều đã xảy ra: đội không còn được giao, sự vụ đã đóng vì lý do khác, đã hủy giao. Thao tác hợp lệ theo thứ tự thì áp dù
  muộn. Thao tác trùng kết quả đã có (ví dụ "Đã đưa ra an toàn" tới khi sự vụ đã đóng vì chính đội đó báo qua SMS) chỉ ghi thêm
  làm bằng chứng, không tạo mục xung đột.
- H: Ai xử lý xung đột? → Đ: Cán bộ trực (`truc_xa`) hoặc người chỉ huy, trên bàn trực. Ba cách: áp thao tác của đội (đi qua hàm
  chuyển trạng thái trung tâm như mọi thao tác), bỏ qua kèm lý do, hoặc ghi làm bằng chứng. Mọi cách đều có bản ghi nhật ký.
- H: Vệt vị trí ghi khi nào, giữ bao lâu? → Đ: Chỉ khi đội đang có nhiệm vụ ở trạng thái đang tới hoặc đã tới, và thành viên đã bật
  "chia sẻ vị trí khi làm nhiệm vụ" (đồng ý của thành viên đội, tắt được). Chu kỳ mặc định 2 phút; giữ tới hết đợt ứng phó cộng
  30 ngày rồi xóa `[Mục tiêu]`, Vai A chốt.
- H: Cảnh báo "đội im lặng" làm gì? → Đ: Chỉ hiện một dòng nhắc trên bàn trực "đội X im lặng 30 phút — gọi kiểm tra", kèm vị trí
  cuối và giờ. Không đổi trạng thái sự vụ, không gỡ đội, không gửi tin cho người dân. Cán bộ trực bấm "đã gọi" kèm kết quả.
- H: SMS trạng thái theo cú pháp nào? → Đ: `TT <mã phiếu> <số nút>`: 1 Nhận, 2 Đã tới, 3 Đã đưa ra an toàn, 4 Không tiếp cận được
  (kèm ghi chú tùy chọn). Chỉ nhận từ số đã đăng ký cho đội được giao; sai cú pháp thì trả lời hướng dẫn, không đổi gì.
- H: Trợ lý đồng hành của F42 (GĐ4) muốn máy của đội làm máy trung chuyển phong bì tin của người dân; F29 có nhận không? → Đ: Nhận
  một phần, và nói rõ phần chưa làm được. (1) Phía máy chủ: yêu cầu đồng bộ của máy đội có thể kèm danh sách phong bì; máy chủ
  chuyển cho bộ nhận phong bì của F42 với mã người mang là mã `FieldDevice` đã ký yêu cầu. Phong bì không phải thao tác của F29:
  không có số thứ tự, không vào hàng thao tác, không qua bảng phân loại xung đột; chống trùng theo mã phong bì là việc của F42.
  (2) Phía máy: ứng dụng hiện trường là ứng dụng web cài được (R-01); trình duyệt không làm được vai quảng bá và nhận kết nối
  không dây tầm gần mà vai trung chuyển của F42 cần, nên F29 hiện chưa nhận được phong bì từ máy khác. GĐ4 chọn một trong hai
  hướng, F29 không làm trước: (a) thành viên đội cài thêm ứng dụng đồng hành gốc của F42 làm máy mang, hoặc (b) F29 mở lại quyết
  định R-01 để có vỏ gốc. (3) Dù chọn hướng nào, phong bì đã niêm phong nên máy mang không đọc được; dữ liệu mang tối đa 20 MB,
  nhường chỗ cho thao tác trạng thái khi hết dung lượng, và bị xóa cùng lúc với khóa khi máy bị thu hồi hay đăng xuất
  (AC-F29-19, AC-F29-20). Thiết kế và việc thuộc F42 (F42-T112); kiểm thử cũ của F29 phải vẫn xanh. Căn cứ: Tiến hỏi ở PR #52
  (F42, câu Q12); R-01, R-06, R-10.

## Kịch bản người dùng và kiểm thử (User Scenarios & Testing) *(bắt buộc)*

Mọi story đều ở GĐ2+ (thí điểm cùng đội cứu hộ tình nguyện ở GĐ2). Ngày 12/12 và Chung kết không có phần nào của F29; F15 lo thẻ
và bốn nút cần mạng.

### User Story 1 — Thao tác của đội không mất khi mất sóng [GĐ2+] (Ưu tiên story: Cao)

**Vai trò người dùng**: đội trưởng (`doi_truong`)

Ca nô của đội 3 vào xóm ven sông, sóng mất hẳn. Đội tới nơi, đưa ba người lên ca nô, bấm "Đã tới" rồi "Đã đưa ra an toàn". Ứng
dụng hiện hai thao tác với nhãn "chờ đồng bộ". Ra tới đường lớn, điện thoại có sóng: hai thao tác tự gửi lên; bàn trực thấy sự vụ
đã đóng, mốc tới nơi đúng giờ đội bấm.

**Vì sao ưu tiên này**: thao tác bị mất là sự vụ "treo": bàn trực tưởng đội chưa tới, có thể điều thêm đội tới một nhà đã không
còn người; người dân không nhận được tin.

**Kiểm thử độc lập (Independent Test)**: chạy ứng dụng trong trình duyệt điều khiển được, cắt mạng, bấm hai nút, khởi động lại
trình duyệt, bật mạng; đếm thao tác trên máy chủ và đọc nhật ký.

**Kịch bản chấp nhận (Acceptance Scenarios)**:

1. **AC-F29-01** (tiêu chí 1 của danh mục) — **Given** điện thoại của đội mất mạng, **When** đội bấm "Đã tới" rồi "Đã đưa ra an
   toàn", **Then** hai thao tác được lưu trên máy theo đúng thứ tự, hiện nhãn "chờ đồng bộ", và khi có mạng lại mỗi thao tác được
   ghi nhận đúng một lần.
2. **AC-F29-07** — **Given** một thao tác đã gửi lên nhưng máy không nhận được xác nhận (mạng rớt giữa chừng), **When** ứng dụng
   gửi lại cùng thao tác 3 lần, **Then** máy chủ ghi nhận một lần, trả cùng kết quả cho cả ba lần, và nhật ký có đúng một bản ghi
   cho thao tác đó.
3. **AC-F29-08** — **Given** đội bấm thao tác lúc mất mạng với đồng hồ máy lệch 7 phút so với máy chủ, **When** đồng bộ, **Then**
   sự vụ mang mốc giờ bấm đã hiệu chỉnh độ lệch, nhật ký ghi cả giờ bấm theo máy, độ lệch đo được và giờ máy chủ nhận.
4. **AC-F29-09** — **Given** ứng dụng bị đóng hẳn hoặc máy khởi động lại khi còn thao tác chờ, **When** mở lại ứng dụng mà vẫn mất
   mạng, **Then** thẻ nhiệm vụ và các thao tác chờ còn nguyên, và đội vẫn bấm tiếp được.

---

### User Story 2 — Xung đột được đưa cho người, không tự chọn bên thắng [GĐ2+] (Ưu tiên story: Cao)

**Vai trò người dùng**: cán bộ trực, người chỉ huy, đội trưởng

Đội 3 mất sóng 50 phút. Trong lúc đó bàn trực không liên lạc được, người chỉ huy giao lại sự vụ cho đội 5. Đội 3 vẫn tới nơi và
bấm "Đã đưa ra an toàn". Khi đồng bộ, thao tác không được áp; bàn trực hiện một mục xung đột: "Đội 3 báo đã đưa ra an toàn lúc
21:42; sự vụ đang giao đội 5 từ 21:20". Cán bộ trực gọi đội 5, xác nhận rồi bấm "áp thao tác của đội 3".

**Vì sao ưu tiên này**: tự chọn bên thắng có thể đóng sai một sự vụ còn người kẹt, hoặc giữ một sự vụ đã xong làm tốn một ca nô.

**Kiểm thử độc lập (Independent Test)**: tạo sự vụ giao đội A, cho máy của đội A mất mạng, giao lại cho đội B, cho đội A bấm "Đã đưa
ra an toàn", bật mạng; kiểm trạng thái sự vụ không đổi, có một mục xung đột, xử lý từng cách và đọc nhật ký.

**Kịch bản chấp nhận (Acceptance Scenarios)**:

1. **AC-F29-02** (tiêu chí 2 của danh mục) — **Given** sự vụ đã được cán bộ trực giao cho đội khác trong lúc đội mất mạng,
   **When** thao tác của đội gửi lên, **Then** thao tác không được áp tự động; một mục xung đột hiện cho cán bộ trực kèm cả hai
   phía, và nhật ký ghi cách xử lý.
2. **AC-F29-10** — **Given** một mục xung đột, **When** cán bộ trực chọn "áp thao tác của đội", **Then** thao tác đi qua hàm chuyển
   trạng thái trung tâm như mọi thao tác, bị từ chối nếu không còn hợp lệ, và mục xung đột ghi người xử lý, lựa chọn, lý do.
3. **AC-F29-11** — **Given** thao tác của đội trùng với kết quả đã có (sự vụ đã đóng do chính đội đó báo qua SMS), **When** đồng
   bộ, **Then** không có mục xung đột; thao tác được ghi làm bằng chứng của sự vụ.
4. **AC-F29-12** — **Given** đội trưởng mở ứng dụng sau khi đồng bộ, **When** thao tác của đội đang chờ người xử lý xung đột,
   **Then** thẻ hiện "đang chờ bàn trực xác nhận", không hiện "đã xong", và đội không bấm tiếp được thao tác nào cho sự vụ đó.

---

### User Story 3 — Kiểm tra an toàn đội bằng vệt vị trí [GĐ2+] (Ưu tiên story: Cao)

**Vai trò người dùng**: cán bộ trực, đội trưởng, thành viên đội

Đội 2 nhận nhiệm vụ lúc 22:05, bật chia sẻ vị trí khi làm nhiệm vụ. Bàn trực thấy vệt di chuyển của ca nô. Tới 22:40 không có vị
trí hay thao tác nào mới; bàn trực hiện dòng nhắc "Đội 2 im lặng 30 phút, vị trí cuối 22:10 cách sự vụ 300 m — gọi kiểm tra".
Cán bộ trực gọi được, đội báo ca nô chết máy, đang chèo vào.

**Vì sao ưu tiên này**: đội cứu hộ cũng gặp nguy; một đội im lặng giữa dòng nước có thể là ca cần cứu kế tiếp.

**Kiểm thử độc lập (Independent Test)**: đồng hồ giả; một đội có nhiệm vụ gửi vị trí rồi im; kiểm dòng nhắc xuất hiện đúng lúc,
không trạng thái nào đổi; tắt chia sẻ vị trí thì không có vệt mới.

**Kịch bản chấp nhận (Acceptance Scenarios)**:

1. **AC-F29-03** (tiêu chí 3 của danh mục) — **Given** một đội đang làm nhiệm vụ không gửi vị trí hay trạng thái trong 30 phút
   `[Mục tiêu]`, **When** hết thời gian, **Then** bàn trực hiện cảnh báo "đội im lặng" để người trực gọi kiểm tra, và trạng thái sự
   vụ không tự đổi.
2. **AC-F29-13** — **Given** thành viên đội chưa bật hoặc đã tắt "chia sẻ vị trí khi làm nhiệm vụ", **When** đội làm nhiệm vụ,
   **Then** không điểm vị trí nào được ghi, và cảnh báo im lặng chỉ dựa trên thao tác.
3. **AC-F29-14** — **Given** đội không có nhiệm vụ đang tới hoặc đã tới, **When** ứng dụng chạy, **Then** không điểm vị trí nào
   được ghi hay gửi.
4. **AC-F29-15** — **Given** một dòng nhắc "đội im lặng", **When** cán bộ trực bấm "đã gọi" kèm kết quả, **Then** dòng nhắc đóng,
   nhật ký ghi người gọi, kết quả, thời điểm, và dòng nhắc chỉ xuất hiện lại sau một khoảng im lặng mới.

---

### User Story 4 — Ảnh bằng chứng từ hiện trường [GĐ2+] (Ưu tiên story: Trung bình)

**Vai trò người dùng**: đội trưởng, cán bộ trực

Tới nơi, đội chụp ảnh mực nước ở cửa nhà và ảnh nhóm người đã lên ca nô. Ảnh lưu trên máy, gửi lên khi có sóng; bàn trực thấy ảnh
trong sổ bằng chứng của sự vụ kèm giờ, tọa độ, tên đội.

**Vì sao ưu tiên này**: ảnh hiện trường giúp bàn trực xác nhận tình hình và là bằng chứng khi báo cáo, nhưng không quan trọng bằng
việc thao tác không mất.

**Kiểm thử độc lập (Independent Test)**: chụp ảnh khi mất mạng, bật mạng; kiểm ảnh vào đúng sự vụ, có siêu dữ liệu, kích thước
sau nén, và không lời gọi nào ra ngoài.

**Kịch bản chấp nhận (Acceptance Scenarios)**:

1. **AC-F29-04** (tiêu chí 4 của danh mục) — **Given** ảnh bằng chứng chụp tại hiện trường, **When** gửi lên, **Then** ảnh vào sổ
   bằng chứng của sự vụ kèm thời gian, tọa độ và tên đội, và không ảnh nào được gửi ra API nước ngoài.
2. **AC-F29-16** — **Given** đội chụp 10 ảnh lúc mất mạng, **When** đồng bộ, **Then** thao tác trạng thái được gửi trước ảnh, ảnh
   gửi sau theo thứ tự chụp, và mỗi ảnh được ghi nhận đúng một lần.
3. **AC-F29-17** — **Given** ảnh vượt giới hạn kích thước sau nén, hoặc sự vụ đã chuyển cho đội khác, **When** gửi lên, **Then** máy
   chủ từ chối kèm lý do tiếng Việt, ảnh ở lại máy với nhãn "chưa gửi được", và đội xóa được.

---

### User Story 5 — Dữ liệu người dân chỉ ở trên máy đội khi cần [GĐ2+] (Ưu tiên story: Cao)

**Vai trò người dùng**: đội trưởng, người chỉ huy, quản trị

Ứng dụng lưu thẻ nhiệm vụ trên máy để dùng khi mất mạng, gồm cả số liên lạc tại chỗ. Khi sự vụ đóng, khi đội bị bỏ giao, hoặc khi
máy bị báo mất, số liên lạc và địa chỉ chi tiết phải biến khỏi máy.

**Vì sao ưu tiên này**: điện thoại của đội dễ rơi, dễ mất trong lũ; dữ liệu cá nhân của người gặp nạn không được nằm lại trên máy
lâu hơn mức cần.

**Kiểm thử độc lập (Independent Test)**: lưu thẻ trên máy, đóng sự vụ trên máy chủ, đồng bộ; đọc kho lưu của trình duyệt tìm số liên
lạc; báo mất máy rồi thử dùng phiên cũ.

**Kịch bản chấp nhận (Acceptance Scenarios)**:

1. **AC-F29-05** (tiêu chí 5 của danh mục) — **Given** sự vụ đã đóng, **When** ứng dụng đồng bộ, **Then** số liên lạc và địa chỉ chi
   tiết của người dân bị xóa khỏi máy của đội.
2. **AC-F29-18** — **Given** sự vụ được giao lại cho đội khác, **When** máy của đội cũ đồng bộ, **Then** số liên lạc và địa chỉ chi
   tiết bị xóa khỏi máy cũ, thẻ chỉ còn mã phiếu và dòng "đã giao đội khác".
3. **AC-F29-19** — **Given** người chỉ huy hoặc quản trị báo mất một máy, **When** máy đó hoặc phiên cũ gửi bất kỳ yêu cầu nào,
   **Then** yêu cầu bị từ chối, máy (nếu còn kết nối) xóa toàn bộ dữ liệu nhiệm vụ đã lưu, và nhật ký ghi việc thu hồi.
4. **AC-F29-20** — **Given** dữ liệu nhiệm vụ lưu trên máy, **When** đọc kho lưu của trình duyệt bằng công cụ khác, **Then** số liên
   lạc và địa chỉ chi tiết không ở dạng đọc được.

---

### User Story 6 — Gửi trạng thái bằng SMS khi không có dữ liệu di động [GĐ2+] (Ưu tiên story: Trung bình)

**Vai trò người dùng**: đội trưởng, cán bộ trực

Trong vùng chỉ còn sóng thoại, đội trưởng nhắn `TT 7K3P 3` tới số của xã. Sự vụ mang mã phiếu 7K3P chuyển sang "đã đưa ra an toàn"
như khi bấm nút, có nhãn kênh SMS.

**Vì sao ưu tiên này**: SMS thường còn khi dữ liệu di động đã mất; là đường cuối để trạng thái không bị treo.

**Kiểm thử độc lập (Independent Test)**: qua bộ giả lập SMS, gửi tin đúng cú pháp từ số đã đăng ký, sai cú pháp, và từ số lạ; kiểm
trạng thái, câu trả lời và nhật ký.

**Kịch bản chấp nhận (Acceptance Scenarios)**:

1. **AC-F29-06** (tiêu chí 6 của danh mục) — **Given** không có dữ liệu di động nhưng còn sóng thoại, **When** đội gửi SMS cú pháp
   trạng thái, **Then** trạng thái được cập nhật như khi bấm nút và mang nhãn kênh SMS; với bộ nối giả lập, màn hình ghi "mô
   phỏng".
2. **AC-F29-21** — **Given** SMS sai cú pháp hoặc số nút ngoài 1–4, **When** nhận, **Then** không gì thay đổi và người gửi nhận một
   tin hướng dẫn cú pháp.
3. **AC-F29-22** — **Given** SMS đúng cú pháp nhưng từ số không đăng ký cho đội được giao sự vụ đó, **When** nhận, **Then** trạng thái
   sự vụ không đổi, người gửi không nhận được thông tin nào về sự vụ, nhật ký ghi một dòng an ninh không chứa số thô, và nếu số gửi
   chưa đăng ký cho đội nào thì tin đi tiếp vào cổng tiếp nhận như mọi tin của người dân.
4. **AC-F29-23** — **Given** đội đã gửi cùng trạng thái qua SMS rồi sau đó ứng dụng đồng bộ thao tác giống hệt, **When** máy chủ nhận
   cả hai, **Then** sự vụ chỉ đổi một lần và thao tác sau được ghi làm bằng chứng.

---

### User Story 7 — Cài và chạy như một ứng dụng, có bộ nối thay thế [GĐ2+] (Ưu tiên story: Trung bình)

**Vai trò người dùng**: đội trưởng, kỹ thuật viên của xã

Trước mùa lũ, kỹ thuật viên hướng dẫn đội mở trang của xã, bấm "Cài ứng dụng". Từ đó biểu tượng nằm trên màn hình chính; mở lên
khi máy bay chế độ máy bay vẫn thấy thẻ đã lưu và bấm được nút.

**Vì sao ưu tiên này**: đội tình nguyện không cài được ứng dụng từ cửa hàng theo quy trình của cơ quan; ứng dụng phải chạy được
ngay từ trình duyệt và không phụ thuộc một nhà cung cấp.

**Kiểm thử độc lập (Independent Test)**: cài ứng dụng trên trình duyệt di động mô phỏng; tắt mạng; mở lạnh; kiểm màn hình chính và
thẻ đã lưu; chạy bộ kiểm thử hợp đồng thao tác với cả ứng dụng web và bộ nối thay thế giả lập.

**Kịch bản chấp nhận (Acceptance Scenarios)**:

1. **AC-F29-24** — **Given** ứng dụng đã cài và đã mở ít nhất một lần khi có mạng, **When** mở lạnh lúc không có mạng, **Then** màn
   hình chính, thẻ đã lưu và bốn nút hiện trong ≤ 3 giây trên điện thoại tầm trung `[Mục tiêu]`, kèm nhãn chế độ "mất mạng".
2. **AC-F29-25** — **Given** bộ nối thay thế (ứng dụng nhỏ trong ứng dụng nhắn tin) ở bản giả lập, **When** chạy cùng bộ kiểm thử
   hợp đồng thao tác, **Then** mọi ca đạt như ứng dụng web, và màn hình của bộ nối ghi "mô phỏng".
3. **AC-F29-26** — **Given** có phiên bản ứng dụng mới, **When** đội đang có thao tác chờ đồng bộ, **Then** bản mới chỉ được dùng sau
   khi hàng thao tác đã gửi hết hoặc được chuyển nguyên vẹn sang bản mới.

---

### Trường hợp biên (Edge Cases)

- **Hai thành viên cùng đội bấm trên hai máy**: thao tác của cả hai đều có mã riêng; thao tác hợp lệ đầu tiên theo giờ bấm đã hiệu
  chỉnh được áp, thao tác còn lại trùng kết quả thì ghi làm bằng chứng, khác kết quả thì thành mục xung đột.
- **Thao tác vượt bước** ("Đã đưa ra an toàn" khi máy chủ chưa nhận "Nhận" vì "Nhận" còn trong hàng): hàng thao tác gửi theo thứ
  tự bấm, nên "Nhận" luôn tới trước; nếu "Nhận" bị từ chối thì các thao tác sau của cùng sự vụ dừng lại và thành mục xung đột.
- **Đồng hồ máy lệch quá 12 giờ hoặc chạy lùi**: không dùng giờ máy cho chỉ số; ghi giờ máy chủ nhận và gắn cờ "đồng hồ máy không
  tin được" trong nhật ký.
- **Mất mạng nhiều giờ, hàng thao tác dài**: không giới hạn số thao tác trạng thái; ảnh bị giới hạn theo dung lượng trống của máy,
  ứng dụng báo khi gần đầy.
- **Đội bị đổi đội trưởng giữa ca**: thao tác chờ của người cũ vẫn gửi bằng danh tính đã ký lúc bấm; máy chủ kiểm quyền theo thời
  điểm bấm.
- **Máy chủ đang ở chế độ OFFLINE của nút biên xã (F34)**: ứng dụng đồng bộ với nút biên của xã như với máy chủ; quy tắc xung đột
  giống hệt.
- **Tin kêu cứu tình cờ mở đầu bằng "TT"** (ví dụ "TT nha toi ngap" từ số người dân): số chưa đăng ký cho đội nào nên tin không
  bao giờ được đọc như SMS trạng thái; tin đi vào cổng tiếp nhận như mọi tin kêu cứu.
- **Phát lại kịch bản hoặc diễn tập**: thao tác từ đội mô phỏng mang nhãn "mô phỏng" và không tới bộ nối SMS thật.

## Yêu cầu (Requirements) *(bắt buộc)*

### Yêu cầu chức năng (Functional Requirements)

- **FR-001** [GĐ2+]: Ứng dụng PHẢI lưu thẻ nhiệm vụ trên máy và cho bấm bốn nút khi mất mạng; mỗi thao tác PHẢI có mã riêng, giờ
  bấm theo máy và được giữ qua khởi động lại (AC-F29-01, AC-F29-09).
- **FR-002** [GĐ2+]: Máy chủ PHẢI ghi nhận mỗi mã thao tác đúng một lần và trả cùng kết quả cho mọi lần gửi lại (AC-F29-07,
  AC-F29-23).
- **FR-003** [GĐ2+]: Máy chủ PHẢI đo độ lệch đồng hồ của máy lúc đồng bộ và ghi cả giờ bấm, độ lệch, giờ nhận (AC-F29-08).
- **FR-004** [GĐ2+]: Thao tác không hợp lệ với trạng thái hiện tại và khác kết quả đã có PHẢI thành mục xung đột, KHÔNG ĐƯỢC áp tự
  động; thao tác trùng kết quả PHẢI được ghi làm bằng chứng (AC-F29-02, AC-F29-11).
- **FR-005** [GĐ2+]: Xử lý xung đột PHẢI do `truc_xa` hoặc `chi_huy`, theo ba cách áp, bỏ qua, ghi làm bằng chứng; "áp" PHẢI đi qua hàm
  chuyển trạng thái trung tâm (AC-F29-10, AC-F29-12).
- **FR-006** [GĐ2+]: Vệt vị trí CHỈ được ghi khi thành viên đã bật chia sẻ và đội có nhiệm vụ đang tới hoặc đã tới (AC-F29-13,
  AC-F29-14).
- **FR-007** [GĐ2+]: Bàn trực PHẢI nhắc "đội im lặng" khi quá ngưỡng, không đổi trạng thái nào; đóng nhắc PHẢI ghi người gọi và kết
  quả (AC-F29-03, AC-F29-15).
- **FR-008** [GĐ2+]: Ảnh PHẢI vào sổ bằng chứng của đúng sự vụ kèm giờ, tọa độ, đội; thao tác trạng thái PHẢI được gửi trước ảnh; ảnh
  KHÔNG ĐƯỢC gửi ra API nước ngoài (AC-F29-04, AC-F29-16, AC-F29-17).
- **FR-009** [GĐ2+]: Số liên lạc và địa chỉ chi tiết trên máy PHẢI bị xóa khi sự vụ đóng, khi đội bị bỏ giao, khi máy bị thu hồi, và
  PHẢI được lưu ở dạng không đọc được bằng công cụ khác (AC-F29-05, AC-F29-18, AC-F29-19, AC-F29-20).
- **FR-010** [GĐ2+]: SMS cú pháp trạng thái từ số đã đăng ký cho đội được giao PHẢI có tác dụng như bấm nút; sai cú pháp hoặc số lạ
  KHÔNG ĐƯỢC đổi trạng thái sự vụ; tin từ số chưa đăng ký PHẢI đi tiếp vào cổng tiếp nhận như tin người dân (AC-F29-06,
  AC-F29-21, AC-F29-22).
- **FR-011** [GĐ2+]: Ứng dụng PHẢI cài được từ trình duyệt và mở lạnh được khi mất mạng; bộ nối thay thế PHẢI qua cùng bộ kiểm thử
  hợp đồng; nâng cấp KHÔNG ĐƯỢC làm mất thao tác chờ (AC-F29-24, AC-F29-25, AC-F29-26).

### Thực thể chính (Key Entities)

- **Thao tác hiện trường (`FieldAction`) (mới)**: mã thao tác, mã sự vụ, mã đội, người bấm, loại (Nhận, Đã tới, Đã đưa ra an toàn,
  Không tiếp cận được), ghi chú, giờ bấm theo máy, kênh (ứng dụng, SMS, bộ nối thay thế), giờ máy chủ nhận, độ lệch đồng hồ, kết
  quả (đã áp, trùng kết quả, xung đột, bị từ chối).
- **Mục xung đột (`FieldConflict`) (mới)**: mã mục, thao tác của đội, trạng thái máy chủ lúc nhận (trạng thái sự vụ, đội đang được
  giao), cách xử lý, người xử lý, lý do, thời điểm.
- **Điểm vị trí của đội (`TeamTrackPoint`) (mới)**: mã đội, mã thành viên, mã sự vụ, tọa độ, độ chính xác, giờ đo.
- **Nhắc đội im lặng (`TeamSilenceAlert`) (mới)**: mã đội, mã sự vụ, mốc cuối cùng nghe được, vị trí cuối, ngưỡng, người gọi, kết quả.
- **Máy đã đăng ký (`FieldDevice`) (mới)**: mã máy, đội, thành viên, khóa thiết bị, trạng thái (hoạt động, đã thu hồi), lần đồng bộ cuối.

## Hợp đồng dữ liệu vào/ra

| Hướng | Hợp đồng | Trường dùng | Kiểm tra ngữ nghĩa |
|---|---|---|---|
| Vào | Thẻ nhiệm vụ (mới) của F15 | mã sự vụ, mã phiếu, vị trí, số người, nhóm dễ tổn thương, khóa liên lạc | Chỉ đội đang được giao nhận thẻ đủ trường |
| Vào | `Assignment` | đội được giao, thời điểm giao | Đội trên thao tác trùng đội đang được giao, nếu không thì xung đột |
| Vào | `Incident` | trạng thái, đội đang được giao | Thao tác phải hợp lệ với trạng thái hiện tại |
| Ra | `FieldAction`, `FieldConflict`, `TeamTrackPoint`, `TeamSilenceAlert`, `FieldDevice` (mới) | như mục Thực thể chính | Một mã thao tác ghi nhận một lần |
| Ra | `EvidenceItem` | loại `doi_hien_truong` hoặc `anh`, nguồn "đội X", thời điểm | Gắn đúng sự vụ của đội được giao |
| Ra | `DecisionLogEntry` | `FIELD:ACTION`, `FIELD:CONFLICT`, `FIELD:CONFLICT_RESOLVED`, `TEAM:SILENT`, `TEAM:SILENT_CHECKED`, `FIELD:DEVICE_REVOKED` (mới) | Không số liên lạc, không địa chỉ chi tiết, không tọa độ của thành viên đội |

## Trạng thái nghiệp vụ chạm tới

| Từ | Sang | Ai được làm | Ghi chú |
|---|---|---|---|
| `ASSIGNED` | `EN_ROUTE` | `doi_truong` qua thao tác "Nhận" (áp khi đồng bộ) | Như F15; đi qua hàm chuyển trung tâm |
| `EN_ROUTE` | `RESOLVED` | `doi_truong` qua "Đã đưa ra an toàn" | Như F15 |
| `EN_ROUTE` | `BLOCKED` → `TRIAGED` | `doi_truong` qua "Không tiếp cận được" | Như F15; đội trở về sẵn sàng |
| (theo thao tác) | (theo thao tác) | `truc_xa`, `chi_huy` qua "áp thao tác của đội" khi xử lý xung đột | Bị từ chối nếu không còn hợp lệ (AC-F29-10) |

F29 không thêm trạng thái sự vụ. "Đã tới" là mốc thời gian của F15, không phải trạng thái.

## Bất biến liên quan

| Mã | Cách F29 giữ | Kịch bản kiểm |
|---|---|---|
| AG3 | Tin cho người dân sau thao tác của đội vẫn do F15 và F16 gửi theo mẫu đã duyệt, qua luật chặn; F29 không gửi tin nào | AC-F29-01, AC-F29-06 |
| AG5 | Mọi thao tác (kể cả áp khi xử lý xung đột, kể cả từ SMS) đi qua hàm chuyển trạng thái trung tâm | AC-F29-02, AC-F29-10 |
| AG6 | Ảnh, vệt vị trí, số liên lạc không ra API nước ngoài; nhật ký không có số thô hay tọa độ của thành viên đội | AC-F29-04, AC-F29-22 |
| AG7 | Ứng dụng chạy và lưu thao tác khi mất mạng; nhãn chế độ hiện rõ | AC-F29-01, AC-F29-24 |
| AG8 | Ngưỡng im lặng, thời gian mở lạnh gắn nhãn mục tiêu; bộ nối giả lập ghi "mô phỏng" | AC-F29-03, AC-F29-25 |
| I7 | Không thao tác nào đổi trạng thái ngoài hàm chuyển trung tâm | AC-F29-10 |

## Vai trò của LLM

- **LLM làm gì**: không gì trong F29. Ảnh hiện trường có thể được mô tả bởi F21 (chạy cục bộ) như mọi ảnh.
- **LLM KHÔNG làm gì**: không quyết thao tác nào thắng khi xung đột, không đọc SMS trạng thái (đọc bằng cú pháp cố định), không tóm tắt
  vệt vị trí.
- **Khi LLM lỗi hoặc chậm**: F29 không bị ảnh hưởng.

## Hành động có hậu quả và người phê duyệt

| Hành động | Ai đề xuất | Ai phê duyệt | Luật chính sách | Ghi nhật ký |
|---|---|---|---|---|
| Áp thao tác của đội khi đồng bộ (không xung đột) | `doi_truong` (lúc bấm) | Không cần thêm: đội được giao có quyền theo F15 | Kiểm quyền theo F26 tại giờ bấm | `FIELD:ACTION` |
| Xử lý mục xung đột | hệ thống tạo mục | `truc_xa` hoặc `chi_huy` | — | `FIELD:CONFLICT_RESOLVED` |
| Thu hồi một máy | `chi_huy`, `quan_tri` | Chính người thu hồi | — | `FIELD:DEVICE_REVOKED` |
| Đóng nhắc "đội im lặng" | `truc_xa`, `chi_huy` | Chính người đóng | — | `TEAM:SILENT_CHECKED` |

## Hành vi theo chế độ vận hành

| Chế độ | Hành vi |
|---|---|
| ONLINE | Thao tác gửi ngay; ảnh gửi nền; vệt vị trí gửi theo chu kỳ. |
| DEGRADED | Thao tác trạng thái ưu tiên trước; ảnh và vệt vị trí gửi gom khi băng thông cho phép. |
| OFFLINE | Phía máy đội: mọi thao tác xếp hàng, nhãn "mất mạng"; phía xã: ứng dụng đồng bộ với nút biên của xã (F34) nếu có; SMS qua modem cục bộ là bộ nối kèm bản giả lập. |

## Dữ liệu cá nhân

| Trường | Có phải dữ liệu cá nhân? | Lưu ở đâu | Ai được xem | Gửi ra nước ngoài? |
|---|---|---|---|---|
| Số liên lạc tại chỗ của người dân | Có | Máy của đội được giao (dạng không đọc được), kho liên lạc của F05 | Đội được giao | Không |
| Địa chỉ chi tiết | Có | Như trên | Đội được giao | Không |
| Vệt vị trí thành viên đội | Có (vị trí là dữ liệu nhạy cảm) | Máy chủ của xã, có hạn lưu | `truc_xa`, `chi_huy` | Không |
| Ảnh hiện trường | Có thể (mặt người, nhà) | Kho bằng chứng | `truc_xa`, `chi_huy`, đội được giao | Không |
| Số điện thoại đăng ký của đội | Có | Kho liên lạc | Bộ nối SMS | Không |

## Tiêu chí thành công (Success Criteria) *(bắt buộc)*

### Kết quả đo được (Measurable Outcomes)

- **SC-001**: Trong bộ kiểm thử mất mạng 200 thao tác ngẫu nhiên có cắt mạng và khởi động lại, 0 thao tác mất và 0 thao tác bị ghi
  nhận hai lần [Mục tiêu].
- **SC-002**: 0 thao tác xung đột bị áp tự động trên mọi kiểm thử và phát lại [Mục tiêu].
- **SC-003**: Thao tác chờ được gửi hết trong ≤ 10 giây sau khi có mạng ở phân vị 95, với hàng 50 thao tác [Mục tiêu].
- **SC-004**: Mở lạnh khi mất mạng ≤ 3 giây trên điện thoại tầm trung [Mục tiêu].
- **SC-005**: Sau khi sự vụ đóng và máy đồng bộ, 0 số liên lạc đọc được còn trên máy, kiểm bằng quét kho lưu [Mục tiêu].
- **SC-006**: Trong diễn tập thí điểm, tỉ lệ sự vụ "treo" (đội đã xong nhưng hệ thống chưa biết sau 30 phút) giảm so với bản cần mạng
  của F15; số trước và sau ghi kèm mã commit [Mục tiêu].

## Phụ thuộc

- F15 — Thẻ nhiệm vụ cho đội: thẻ, bốn nút, mốc "Đã tới", luật "chỉ đội được giao thấy liên lạc", đánh dấu "đã kiểm tra" (PR #8,
  nhánh `spec/F15-team-task-cards`).
- F10 — Sổ bằng chứng và điểm tin cậy: nhận ảnh và báo cáo của đội làm bằng chứng (PR #20).
- F19 — Chế độ vận hành: nhãn và chuyển chế độ (PR #10, nhánh `spec/F19-operating-modes`).
- F26 — Xác thực và phân quyền theo vai: vai `doi_truong`, phạm vi đội, khóa thiết bị, thu hồi (PR #11, nhánh `spec/F26-auth-rbac`).
- F05 — Cổng tiếp nhận: bộ nối SMS kèm bản giả lập, kho liên lạc (PR #23).
- F02 — Nhật ký quyết định: thêm các bản ghi `FIELD:*`, `TEAM:SILENT*` (PR #18).
- F12 — Bàn trực: dòng nhắc "đội im lặng", hàng xung đột hiện trường, vệt vị trí trên bản đồ (PR #20).
- F34 — Nút biên cấp xã: ứng dụng đồng bộ với nút biên khi xã OFFLINE (GĐ2+).
- F30 — Kênh thật cho ứng dụng nhỏ trong ứng dụng nhắn tin (GĐ2+).
- Spec do người khác giữ (chỉ tham chiếu, không đặc tả lại ở đây; theo #2): F15 — PR #8, F19 — PR #10, F26 — PR #11 (Hiếu Ngô).

## Ngoài phạm vi

- Mạng lưới vô tuyến tầm xa giữa đội và nút biên: nghiên cứu sau khi kiểm hợp quy tần số (đề án M4).
- Thiết bị vệ tinh cho đội: thuộc hạ tầng của nút biên và đội chủ lực, không phải ứng dụng.
- Điều khiển hay nhận ảnh từ thiết bị bay: tương lai (đề án M4).
- Định tuyến trên ứng dụng: tuyến tránh ngập là của F23; F29 chỉ hiện tuyến đã có trên thẻ.
- Ứng dụng tải từ cửa hàng ứng dụng.

## Giả định (Assumptions)

- Ngưỡng im lặng mặc định 30 phút, chỉnh theo đội; chu kỳ vị trí 2 phút; Vai A chốt sau khi hỏi đội cứu hộ thí điểm.
- Giới hạn ảnh sau nén 1 MB mỗi ảnh, cạnh dài 1.600 điểm ảnh; tối đa 20 ảnh chờ mỗi sự vụ.
- Điện thoại của đội là máy Android tầm trung có trình duyệt hiện đại; máy quá cũ dùng SMS (User Story 6).
- Độ lệch đồng hồ đo bằng mốc giờ máy gửi kèm lần đồng bộ so với giờ máy chủ, sai số vài giây là chấp nhận được.
- Tên sản phẩm đổi theo PR sửa hiến pháp; F29 không tự đổi.

## Hiện trạng (đối chiếu mã ngày 11/12/2026, commit dace1a6)

| AC-ID | Trạng thái | Bằng chứng (tệp:dòng, tên kiểm thử) | Việc còn lại |
|---|---|---|---|
| AC-F29-01 | Chưa | Ba nút cần mạng đã có `backend/src/cuunan/service/center.py:726-754`, `web/src/components/console/field-view.tsx:99-114`; lỗi mạng chỉ báo, không xếp hàng | T010, T014, T017 |
| AC-F29-02 | Một phần | Lần bấm của đội đã bị rút lệnh không được áp, được giữ lại và báo bàn trực: `backend/tests/test_recall_and_silence.py::test_a_late_report_does_not_touch_the_new_team`, `backend/tests/test_team_scope_buttons.py::test_the_recalled_team_is_told_and_its_press_is_kept`; chưa có mục xung đột để cán bộ trực chọn cách xử lý | T020, T024 |
| AC-F29-03 | Một phần | Có ở bàn trực, chưa cần ứng dụng: chưa bấm "Nhận" 10 phút hoặc không có tin 30 phút [Mục tiêu] thì một lần báo, không đổi trạng thái: `backend/tests/test_recall_and_silence.py::test_a_team_on_the_way_is_alerted_after_silence_since_its_last_news`, `backend/tests/test_recall_and_silence.py::test_a_team_that_does_not_accept_raises_one_alert_and_changes_nothing`; chưa tính vị trí và SMS của đội | T028, T033 |
| AC-F29-04 | Chưa | Loại bằng chứng `doi_hien_truong` và `anh` đã có `backend/src/cuunan/domain/enums.py:94-95` | T036, T039 |
| AC-F29-05 | Chưa | — | T042, T045 |
| AC-F29-06 | Chưa | — | T049, T052 |
| AC-F29-07 | Một phần | Máy chủ trả lại kết quả và không ghi thêm nhật ký khi nhận lại cùng `client_action_id`, kể cả sau khi khởi động lại: `backend/tests/test_recall_and_silence.py::test_a_resent_press_gets_the_same_answer_after_a_restart`; chưa có hàng đợi trên máy đội | T011, T015 |
| AC-F29-08 | Chưa | — | T012, T015 |
| AC-F29-09 | Chưa | — | T013, T017 |
| AC-F29-10 | Chưa | — | T021, T025 |
| AC-F29-11 | Chưa | — | T022, T024 |
| AC-F29-12 | Chưa | — | T023, T026 |
| AC-F29-13 | Chưa | — | T029, T032, T034 |
| AC-F29-14 | Chưa | — | T029, T032 |
| AC-F29-15 | Một phần | Máy chủ ghi kết quả gọi đội và báo lại sau khoảng im lặng mới: `backend/tests/test_recall_and_silence.py::test_the_desk_records_that_it_called_the_team`; chưa có nút trên web | T030, T033, T035 |
| AC-F29-16 | Chưa | — | T037, T040 |
| AC-F29-17 | Chưa | — | T038, T039 |
| AC-F29-18 | Chưa | Đội cũ bị gỡ giao khi "Không tiếp cận được" `backend/src/cuunan/service/center.py:747-750`, nhưng chưa có dữ liệu trên máy để xóa | T042, T043, T045 |
| AC-F29-19 | Chưa | — | T044, T046 |
| AC-F29-20 | Chưa | — | T043, T047 |
| AC-F29-21 | Chưa | — | T050, T052 |
| AC-F29-22 | Chưa | Tin ra hiện đi qua `self.policy.check` ở `backend/src/cuunan/service/center.py:387-397`, nhưng chưa có luật cho tin trả lời đội | T050, T052, T067, T068 |
| AC-F29-23 | Chưa | — | T051, T015 |
| AC-F29-24 | Chưa | — | T055, T058 |
| AC-F29-25 | Chưa | — | T056, T059 |
| AC-F29-26 | Chưa | — | T057, T060 |

Ghi chú đối chiếu:

- Đọc mã ở `backend/` và `web/` của commit dace1a6 (nhánh `docs/tong-the`). Đội cập nhật qua `POST /api/teams/{team_id}/status`
  (`backend/src/cuunan/api/main.py:220-222`) với ba giá trị `nhan`, `da_an_toan`, `khong_tiep_can`
  (`backend/src/cuunan/api/schemas.py:46-49`); chưa có "Đã tới" (F15 thêm). Kiểm thử hiện có:
  `backend/tests/test_center_flow.py::test_full_rescue_flow`, `backend/tests/test_api.py::test_team_status_requires_team_lead_or_commander`.
- `web/` chưa có tệp kê khai ứng dụng, chưa có tiến trình chạy nền để lưu khi mất mạng; trang "Hiện trường" hiện trong nhóm màn của
  bàn trực (`web/src/app/(console)/doi/page.tsx`).
