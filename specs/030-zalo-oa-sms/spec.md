# F30 — Zalo OA, mẫu tin chủ động, Mini App, SMS hai chiều

<!--
  Spec của F30 theo mẫu dự án (.specify/templates/overrides/spec-template.md).
  Quy ước: docs/FEATURES.md mục 5. Tự kiểm: python tools/check_specs.py --strict specs/030-zalo-oa-sms
  Spec không chứa tên công nghệ; công nghệ và đường dẫn mã nằm ở plan.md (trừ mục "Hiện trạng").
-->

**Mã tính năng**: F30
**Mô-đun**: M1 (Cổng Công dân)
**Giai đoạn**: GĐ2+
**Cỡ**: M
**Vai phụ trách**: Vai B (bộ nối nhận và gửi, bộ chọn tuyến gửi, hàng gửi theo hạn mức); phối hợp Vai D (ứng dụng nhỏ ghim vị trí, khung kênh trên bàn trực), Vai E (bộ kiểm thử hợp đồng, bản giả lập, kiểm tải 2.000 tin), Vai A (tài khoản chính thức, nộp duyệt mẫu tin, hợp đồng với nhà cung cấp và thỏa thuận xử lý dữ liệu)
**Nhánh spec**: `spec/F30-zalo-oa-sms`
**Thư mục**: `specs/030-zalo-oa-sms/`
**Ngày tạo**: 2026-12-11
**Trạng thái**: Nháp
**Chủ spec**: Tiến (theo #2)
**Đầu vào**: `docs/FEATURES.md` mục 3 (F30); đề án `docs/DE-AN-SAN-PHAM.md` mục 3.3 (M1) và rủi ro R4; hiến pháp `.specify/memory/constitution.md` (nguyên tắc I, II, V, VI, VII, VIII); luật kết nối kèm bản giả lập ở `docs/tong-the/02-kien-truc.md` mục 8 và câu hỏi Q2 ở `docs/tong-the/07-cau-hoi-mo.md` (PR #22); spec F05 (PR #23) cho cổng tiếp nhận và bộ nối kênh; spec F16 (PR #24) cho bộ mẫu tin, hàng tin ra và giao diện gửi mẫu tin của nhà cung cấp; spec F18 (PR #19) cho luật chính sách; spec F29 (PR #34) cho SMS trạng thái của đội; spec F32 (PR #26) cho điểm danh an toàn

## Tóm tắt

Ở GĐ1, cổng tiếp nhận của F05 nhận tin qua bot nhắn tin, form web và SMS giả lập; F16 gửi tin theo mẫu qua hàng tin ra, còn
mẫu tin của nhà cung cấp chỉ có bản giả lập. F30 **cắm các kênh thật** mà người dân đã quen dùng:

- **Zalo Official Account**: nhận tin qua webhook có kiểm chữ ký và chống phát lại; trả lời miễn phí trong cửa sổ 48 giờ kể từ
  lần người dân nhắn cuối.
- **Tin chủ động ngoài cửa sổ** chỉ dùng **mẫu ZBS đã được duyệt**. Danh mục mẫu có phiên bản và trạng thái duyệt, gắn với đúng
  phiên bản câu chữ đã duyệt của F16, nộp duyệt trước mùa bão. Mẫu chưa duyệt, mẫu bị thu hồi hay ngoài khung giờ nhà cung cấp cho
  phép thì tin **rơi về SMS hoặc gọi lại**, không chờ.
- **Mini App ghim vị trí**: mã vị trí dùng một lần, giải ở máy chủ; màn hình nói rõ mục đích trước khi xin quyền; ghim vào phiếu cũ
  cần đường dẫn do hệ thống cấp cho đúng người báo.
- **SMS hai chiều**: `CUU <số người> <địa chỉ>` (và mọi tin tự do) thành tin gốc kênh SMS, trả mã phiếu. Cùng một số nhận cả SMS
  trạng thái của đội (F29) và câu trả lời điểm danh (F32).
- Mỗi kênh có **bản giả lập** ghi "mô phỏng" và **một bộ kiểm thử hợp đồng** chung; bật kênh thật chỉ khi bản thật qua cùng bộ kiểm
  thử.
- **Giới hạn tốc độ của nhà cung cấp** xử lý bằng hàng gửi có hạn mức và thử lại, P1 trước, không bỏ tin.
- **Kêu cứu không bao giờ cần định danh** trên mọi kênh.

F30 không đổi luồng xử lý tin (F05, F03), không đổi câu chữ mẫu (F16) và không tự cho phép tin nào (F18).

## Clarifications

### Phiên 2026-12-11

- H: Trong cửa sổ 48 giờ, trả lời người dân bằng gì? → Đ: Bằng tin tư vấn của tài khoản chính thức, câu chữ lấy nguyên từ mẫu đã
  duyệt của F16, kèm dòng "tin tự động". Không tốn phí mẫu, không cần mẫu của nhà cung cấp.
- H: Ngoài cửa sổ 48 giờ thì sao? → Đ: Chỉ mẫu ZBS ở trạng thái "đã duyệt", câu chữ khớp từng chữ với phiên bản F16 mà mẫu ZBS
  gắn vào. Không có mẫu đã duyệt hoặc ngoài khung giờ nhà cung cấp cho phép thì tin đi bằng SMS ngay nếu có số; SMS lỗi hẳn thì vào
  danh sách gọi lại trên bàn trực. Không có số điện thoại thì không có SMS hay gọi lại: tin hiện trên bàn trực với nhãn "chờ khung
  giờ" và được gửi đầu tiên khi khung giờ mở. Có số thì không tin nào chờ tới sáng.
- H: Ai nộp và theo dõi duyệt mẫu ZBS? → Đ: Vai A nộp với nhà cung cấp sau khi câu chữ đã được duyệt ở F16; quản trị cập nhật trạng
  thái "đã nộp"; trạng thái "đã duyệt", "bị từ chối", "bị thu hồi" lấy từ nhà cung cấp. Danh mục có phiên bản; đổi câu chữ ở F16
  thì mẫu ZBS cũ không còn dùng được cho phiên bản mới cho tới khi nộp lại.
- H: Mini App ghim vị trí gắn vị trí vào phiếu nào? → Đ: Mở từ nút trong tin trả lời thì đường dẫn mang một mã ghim do hệ thống cấp
  cho đúng người báo của phiếu đó, dùng một lần, hết hạn sau 24 giờ `[Mục tiêu]`. Mở thẳng không có mã ghim thì là một yêu cầu
  mới có vị trí. Không đăng nhập, không bắt buộc số điện thoại.
- H: SMS hai chiều có cú pháp bắt buộc không? → Đ: Không. `CUU <số người> <địa chỉ>` là cú pháp gợi ý để trích xuất dễ hơn; tin tự
  do vẫn vào cổng tiếp nhận và có mã phiếu. Tin `TT` từ số đã đăng ký cho một đội do F29 đọc trước; mọi tin khác vào cổng.
- H: Khi nhà cung cấp báo quá giới hạn tốc độ, xếp lại theo gì? → Đ: Theo mức ưu tiên hiện tại của sự vụ (P1 trước), rồi theo thời
  điểm vào hàng. Tin lỗi thời (đã có tin mới hơn cho cùng người báo và cùng sự vụ) không gửi nữa.
- H: Khi chưa có tài khoản thật thì demo thế nào? → Đ: Ba bản giả lập (tài khoản chính thức, ứng dụng nhỏ, SMS hai chiều) chạy cùng
  luồng đầu–cuối và cùng bộ kiểm thử hợp đồng; mọi màn hình liên quan ghi "mô phỏng".

## Kịch bản người dùng và kiểm thử (User Scenarios & Testing) *(bắt buộc)*

Mọi story đều ở GĐ2+ (GĐ2: có tài khoản chính thức đã xác thực và mẫu tin được duyệt, câu hỏi Q2). Ngày 12/12 và Chung kết dùng
bot nhắn tin, form web và SMS giả lập của F05.

### User Story 1 — Nhận tin từ tài khoản chính thức an toàn, không trùng [GĐ2+] (Ưu tiên story: Cao)

**Vai trò người dùng**: người dân, người thân báo hộ, cán bộ trực

Bà Lan nhắn cho tài khoản chính thức của xã: "nha toi o thon 2 nuoc len toi mai, 3 nguoi ko ra duoc". Nhà cung cấp chuyển tin tới
hệ thống. Trong vài giây bà nhận tin "Đã nhận yêu cầu cứu hộ của bạn. Mã theo dõi: 7K3P…" kèm dòng "tin tự động"; bàn trực thấy sự
vụ mới mang nhãn kênh. Mạng chập chờn làm nhà cung cấp gửi lại tin ba lần; bàn trực vẫn chỉ thấy một tin, một mã phiếu.

**Vì sao ưu tiên này**: đây là kênh người dân dùng nhiều nhất; tin giả mạo lọt vào làm điều đội tới nhà không có người, tin trùng làm
nhiễu hàng đợi giữa lúc tràn.

**Kiểm thử độc lập (Independent Test)**: gửi sự kiện tới điểm nhận qua bản giả lập: hợp lệ, chữ ký sai, gửi lại, mốc thời gian lệch,
vị trí, ảnh, tin thoại; đếm tin gốc, mã phiếu và đọc nhật ký.

**Kịch bản chấp nhận (Acceptance Scenarios)**:

1. **AC-F30-01** (tiêu chí 1 của danh mục) — **Given** một webhook có chữ ký sai, **When** gửi tới điểm nhận Zalo OA, **Then** yêu
   cầu bị từ chối, không tin gốc nào được tạo, và nhật ký có một dòng an ninh.
2. **AC-F30-02** (tiêu chí 2 của danh mục) — **Given** nhà cung cấp gửi lại cùng một tin 3 lần với cùng mã tin, **When** nhận,
   **Then** chỉ có một tin gốc và một mã phiếu.
3. **AC-F30-07** — **Given** một tin hợp lệ từ người dân, **When** nhận, **Then** một tin gốc kênh tài khoản chính thức được tạo,
   cửa sổ trả lời của người đó được cập nhật, và người dân nhận biên nhận có mã phiếu bằng tin trong cửa sổ, kèm dòng "tin tự động".
4. **AC-F30-08** — **Given** bước xử lý tin chậm hoặc lỗi, **When** nhà cung cấp gửi sự kiện, **Then** điểm nhận trả lời nhà cung
   cấp trong ≤ 2 giây `[Mục tiêu]` sau khi đã lưu tin, và tin không mất dù bước xử lý lỗi.
5. **AC-F30-09** — **Given** người dân gửi vị trí ghim, ảnh hoặc tin thoại, **When** nhận, **Then** vị trí thành vị trí do người
   báo ghim, ảnh và tin thoại thành tệp đính kèm của tin gốc, theo cùng bảng ánh xạ của cổng tiếp nhận.
6. **AC-F30-10** — **Given** một sự kiện có chữ ký đúng nhưng mốc thời gian cũ hơn 5 phút hoặc ở tương lai hơn 5 phút `[Mục tiêu]`,
   **When** nhận, **Then** sự kiện bị từ chối như chữ ký sai, và nhật ký có một dòng an ninh.

---

### User Story 2 — Tin chủ động ngoài cửa sổ chỉ dùng mẫu đã duyệt [GĐ2+] (Ưu tiên story: Cao)

**Vai trò người dùng**: người dân, cán bộ trực, quản trị, Vai A

Ba ngày sau, đội cứu hộ tới nhà bà Lan. Bà không nhắn gì từ hôm đầu nên cửa sổ trả lời đã đóng. Hệ thống gửi "đội cứu hộ đang trên
đường tới" bằng mẫu ZBS đã duyệt. Đêm đó, một sự vụ khác chuyển trạng thái lúc 2 giờ sáng, ngoài khung giờ nhà cung cấp cho gửi
mẫu: tin đi bằng SMS ngay, không chờ tới sáng.

**Vì sao ưu tiên này**: tin chủ động là cách duy nhất báo "đội đang tới" cho người đã ngừng nhắn; mẫu chưa duyệt bị nhà cung cấp chặn
hoặc phạt, còn tin chờ tới sáng thì vô nghĩa trong lũ.

**Kiểm thử độc lập (Independent Test)**: với đồng hồ giả và danh mục mẫu giả lập, gửi tin trạng thái trong và ngoài cửa sổ, trong và
ngoài khung giờ, với mẫu đã duyệt, chưa duyệt, lệch phiên bản, bị thu hồi; đọc tuyến gửi và nhật ký.

**Kịch bản chấp nhận (Acceptance Scenarios)**:

1. **AC-F30-03** (tiêu chí 3 của danh mục) — **Given** cần báo trạng thái cho người dân ngoài cửa sổ 48 giờ, **When** gửi, **Then**
   chỉ dùng mẫu ZBS ở trạng thái "đã duyệt"; mẫu chưa duyệt bị luật chặn và tin được chuyển sang SMS hoặc gọi lại.
2. **AC-F30-11** — **Given** người dân còn trong cửa sổ 48 giờ, **When** gửi tin trạng thái, **Then** tin đi bằng tin trong cửa sổ
   với câu chữ của mẫu đã duyệt, không dùng mẫu ZBS.
3. **AC-F30-12** — **Given** ngoài khung giờ nhà cung cấp cho gửi mẫu, **When** cần gửi tin chủ động, **Then** tin đi bằng SMS ngay
   nếu có số; không có số thì tin hiện trên bàn trực với nhãn "chờ khung giờ" và được gửi trước mọi tin khác khi khung giờ mở;
   nhật ký ghi tuyến đã chọn và lý do.
4. **AC-F30-13** — **Given** mẫu ZBS gắn với một phiên bản câu chữ, **When** câu chữ gửi đi khác phiên bản đó hoặc mẫu ở F16 đã lên
   phiên bản mới, **Then** luật chặn tuyến ZBS và tin rơi về SMS hoặc gọi lại.
5. **AC-F30-14** — **Given** nhà cung cấp báo một mẫu bị từ chối hoặc bị thu hồi, **When** hệ thống nhận báo, **Then** trạng thái mẫu
   đổi trong danh mục, tin sau đó không dùng mẫu này, và bàn trực hiện cảnh báo kèm tên mẫu.

---

### User Story 3 — Ghim vị trí qua ứng dụng nhỏ [GĐ2+] (Ưu tiên story: Trung bình)

**Vai trò người dùng**: người dân, người thân báo hộ

Tin trả lời cho bà Lan có nút "Ghim vị trí". Bà bấm, ứng dụng nhỏ mở ra, dòng đầu ghi "Xã cần vị trí để đội cứu hộ tìm đúng nhà
bạn. Vị trí chỉ dùng cho việc cứu hộ." Bà bấm cho phép; vị trí gắn vào đúng phiếu 7K3P. Con trai bà ở thành phố mở thẳng ứng dụng,
chọn "báo cho người khác" và gửi một yêu cầu mới có vị trí, không cần đăng nhập.

**Vì sao ưu tiên này**: vị trí sai hoặc thiếu là lý do chính làm đội cứu hộ mất thời gian; nhưng người dân đã có kênh nhắn tin và
form web, nên ứng dụng nhỏ là kênh bổ sung.

**Kiểm thử độc lập (Independent Test)**: chạy ứng dụng nhỏ ở chế độ mô phỏng với bộ giải mã vị trí giả lập; ghim với mã ghim hợp lệ,
dùng lại, quá hạn, từ chối quyền, mở thẳng; kiểm sự vụ và nhật ký.

**Kịch bản chấp nhận (Acceptance Scenarios)**:

1. **AC-F30-15** — **Given** người báo mở ứng dụng nhỏ từ nút trong tin trả lời, **When** cho phép lấy vị trí, **Then** mã vị trí
   được giải ở máy chủ, vị trí gắn vào sự vụ của đúng phiếu đó như vị trí do người báo ghim, và mã ghim không dùng lại được.
2. **AC-F30-16** — **Given** mã vị trí quá hạn hoặc nhà cung cấp không giải được, **When** gửi lên, **Then** không vị trí nào được
   gắn, ứng dụng hỏi lại bằng câu tiếng Việt, và người dùng vẫn gửi được tin không có vị trí.
3. **AC-F30-17** — **Given** ứng dụng nhỏ mở lần đầu, **When** cần vị trí, **Then** màn hình nói rõ mục đích trước khi xin quyền; người
   dùng từ chối thì vẫn gửi được yêu cầu bằng mô tả địa chỉ.
4. **AC-F30-18** — **Given** người dùng mở thẳng ứng dụng nhỏ, không có mã ghim, **When** gửi kêu cứu (cho mình hoặc cho người khác),
   **Then** một tin gốc mới được tạo kèm vị trí nếu có và mã phiếu được trả, không cần đăng nhập hay số điện thoại.

---

### User Story 4 — SMS hai chiều [GĐ2+] (Ưu tiên story: Cao)

**Vai trò người dùng**: người dân (máy phím bấm hoặc không có dữ liệu di động), cán bộ trực

Ông Ba dùng máy phím bấm, nhắn `CUU 3 thon 2 xa Hoa Thinh` tới số của xã. Chưa tới một phút ông nhận SMS không dấu: mã phiếu và
"khan cap goi 112". Hàng xóm ông nhắn tự do "cuu voi nuoc ngap nha toi" cũng nhận mã phiếu.

**Vì sao ưu tiên này**: SMS chạy trên mọi máy và còn khi dữ liệu di động mất; người cao tuổi ở vùng lũ thường chỉ có máy phím bấm.

**Kiểm thử độc lập (Independent Test)**: qua bản giả lập SMS hai chiều, gửi tin đúng cú pháp, tin tự do, tin gửi lại cùng mã; đo thời
gian tới mã phiếu và kiểm tin trả lời.

**Kịch bản chấp nhận (Acceptance Scenarios)**:

1. **AC-F30-04** (tiêu chí 4 của danh mục) — **Given** tin SMS `CUU 3 thon 2 xa X`, **When** nhận, **Then** một tin gốc kênh SMS
   được tạo và người gửi nhận mã phiếu trong ≤ 60 giây `[Mục tiêu]`.
2. **AC-F30-19** — **Given** SMS không theo cú pháp gợi ý, **When** nhận, **Then** tin vẫn vào cổng tiếp nhận như mọi tin và người gửi
   nhận mã phiếu; không tin nào bị bỏ vì sai cú pháp.
3. **AC-F30-20** — **Given** nhà cung cấp SMS gửi lại cùng một tin với cùng mã tin, **When** nhận, **Then** chỉ có một tin gốc và một
   mã phiếu.
4. **AC-F30-21** — **Given** bất kỳ tin trả lời nào qua SMS, **When** gửi, **Then** tin là chữ không dấu, tối đa 160 ký tự, có mã
   phiếu và "112", theo bộ mẫu SMS đã duyệt.

---

### User Story 5 — Bản giả lập và một bộ kiểm thử hợp đồng [GĐ2+] (Ưu tiên story: Cao)

**Vai trò người dùng**: cán bộ trực, kỹ thuật viên, ban giám khảo xem demo

Chưa có tài khoản chính thức, đội vẫn chạy trọn luồng: tin vào từ ba kênh giả lập, biên nhận, tin trạng thái, ghim vị trí. Mọi
màn hình ghi "mô phỏng". Khi có tài khoản, kỹ thuật viên chạy cùng bộ kiểm thử với bản thật trên môi trường thử của nhà cung cấp;
bản thật chỉ được bật khi mọi ca đạt.

**Vì sao ưu tiên này**: theo luật kết nối kèm bản giả lập, làm xong mọi việc thì sản phẩm chạy đủ luồng; giai đoạn sau chỉ còn cắm kết
nối thật.

**Kiểm thử độc lập (Independent Test)**: chạy bộ kiểm thử hợp đồng với ba bản giả lập; chặn mạng ra ngoài trong kiểm thử; mở bàn trực
và hộp thư đi kiểm nhãn.

**Kịch bản chấp nhận (Acceptance Scenarios)**:

1. **AC-F30-05** (tiêu chí 5 của danh mục) — **Given** chưa có tài khoản OA thật, **When** chạy luồng đầu–cuối, **Then** bản giả lập
   của cả ba kênh chạy đủ, mọi màn hình liên quan ghi "mô phỏng", và cùng một bộ kiểm thử hợp đồng chạy được với bản giả lập.
2. **AC-F30-22** — **Given** một bộ nối thật, **When** bật kênh, **Then** kênh chỉ bật được khi lần chạy bộ kiểm thử hợp đồng gần nhất
   với bản thật đạt mọi ca; nếu không thì bật bị từ chối kèm danh sách ca chưa đạt.
3. **AC-F30-23** — **Given** bản giả lập đang chạy, **When** gửi và nhận tin, **Then** không có lời gọi mạng nào ra ngoài máy, và tin
   ra của bản giả lập mang nhãn "mô phỏng" trong hộp thư đi (nhãn ở dữ liệu và trên màn hình, không chèn vào chữ của SMS: mặc định
   chọn ngày 24/12, chờ Vai A quyết).

---

### User Story 6 — Không bỏ tin khi nhà cung cấp giới hạn tốc độ [GĐ2+] (Ưu tiên story: Cao)

**Vai trò người dùng**: cán bộ trực, người dân

Lũ lên lúc nửa đêm, 2.000 tin phản hồi cần gửi trong vài phút. Nhà cung cấp trả lỗi quá giới hạn. Hàng gửi giảm tốc theo hạn mức
của gói, đưa tin của sự vụ P1 lên trước, bỏ qua tin đã lỗi thời. Bàn trực thấy độ dài hàng và thời gian chờ ước tính.

**Vì sao ưu tiên này**: bỏ tin là để người kẹt không biết đội đang tới; gửi theo thứ tự vào hàng thì người nguy hiểm nhất phải chờ.

**Kiểm thử độc lập (Independent Test)**: bản giả lập trả lỗi giới hạn tốc độ theo lịch; đẩy 2.000 tin có mức ưu tiên khác nhau; đếm tin
đã gửi, thứ tự gửi và tin bị thay.

**Kịch bản chấp nhận (Acceptance Scenarios)**:

1. **AC-F30-06** (tiêu chí 6 của danh mục) — **Given** nhà cung cấp trả lỗi quá giới hạn tốc độ trong một đợt 2.000 tin phản hồi,
   **When** gửi, **Then** không tin nào bị bỏ; tin được gửi lại theo thứ tự mức ưu tiên của sự vụ, P1 trước.
2. **AC-F30-24** — **Given** một tin chưa gửi của một người báo và một sự vụ, **When** có tin mới hơn cho cùng người báo và cùng sự vụ
   vào hàng, **Then** tin cũ được đánh dấu "đã thay" và không gửi nữa; nhật ký ghi việc thay.
3. **AC-F30-25** — **Given** hạn mức của gói tài khoản đã cấu hình, **When** hàng gửi chạy, **Then** số yêu cầu mỗi phút không vượt hạn
   mức, và bàn trực thấy độ dài hàng cùng thời gian chờ ước tính theo kênh.

---

### User Story 7 — Sức khỏe kênh và chuyển kênh dự phòng [GĐ2+] (Ưu tiên story: Trung bình)

**Vai trò người dùng**: cán bộ trực, quản trị

Khóa truy cập của tài khoản chính thức hết hạn lúc 3 giờ sáng và làm mới lỗi. Bàn trực hiện "Kênh Zalo OA mất kết nối từ 03:02";
tin vẫn nằm trong hàng; tin của sự vụ P1 tự rơi về SMS. Sáng ra quản trị xoay khóa bí mật mới; tin ký bằng khóa cũ trong lúc chuyển
giao vẫn được nhận.

**Vì sao ưu tiên này**: kênh của nhà cung cấp có thể hỏng vì lý do ngoài hệ thống (khóa, chính sách, giá); người trực phải biết ngay và
tin quan trọng phải có đường khác.

**Kiểm thử độc lập (Independent Test)**: bản giả lập báo khóa hết hạn và làm mới lỗi; xoay khóa trong lúc đang nhận; tắt một kênh bằng
cấu hình; kiểm nhãn trên bàn trực, tuyến gửi và luồng đầu–cuối.

**Kịch bản chấp nhận (Acceptance Scenarios)**:

1. **AC-F30-26** — **Given** khóa truy cập của kênh hết hạn và làm mới lỗi, **When** hàng gửi chạy, **Then** kênh hiện "mất kết nối"
   kèm giờ trên bàn trực, tin không bị bỏ, và tin của sự vụ P1 rơi về SMS sau ≤ 5 phút `[Mục tiêu]`.
2. **AC-F30-27** — **Given** quản trị xoay khóa bí mật của kênh, **When** nhà cung cấp còn gửi sự kiện ký bằng khóa cũ trong thời gian
   chuyển giao đã cấu hình, **Then** sự kiện vẫn được nhận; khóa bí mật không xuất hiện trong nhật ký, tin lỗi hay giao diện.
3. **AC-F30-28** — **Given** quản trị tắt một kênh bằng cấu hình (ví dụ nhà cung cấp đổi chính sách), **When** chạy luồng đầu–cuối,
   **Then** các kênh còn lại chạy đủ, tin cần gửi qua kênh đã tắt đi theo tuyến dự phòng, và không cần sửa mã.

---

### Trường hợp biên (Edge Cases)

- **Người dân nhắn cả qua tài khoản chính thức lẫn SMS cho cùng một việc**: hai tin gốc ở hai kênh; gộp trùng là việc của F09, F30
  không tự gộp.
- **Tin `TT` từ số đã đăng ký cho một đội**: F29 đọc trước; tin `CUU` hay tin tự do từ chính số đó vẫn vào cổng tiếp nhận.
- **Người dân trả lời ngắn qua SMS** ("1" cho tin điểm danh, "AN TOAN", "CON"): cổng tiếp nhận đưa câu trả lời về đúng sự vụ hoặc
  đợt điểm danh theo câu hỏi gần nhất (F16, F32), không tạo mã phiếu mới; F30 không tự đọc câu trả lời.
- **SMS dài bị nhà cung cấp chia nhiều phần**: bộ nối ghép lại theo mã ghép của nhà cung cấp trước khi đưa vào cổng; phần thiếu quá 2
  phút thì đưa phần đã có vào cổng, không chờ mãi.
- **Người dân chặn tài khoản chính thức hoặc bỏ theo dõi**: tin trong cửa sổ và mẫu ZBS gửi lỗi hẳn; tin rơi về SMS nếu có số, không
  thì vào danh sách gọi lại.
- **Mã ghim bị chia sẻ cho người khác**: dùng một lần nên chỉ lần ghim đầu được gắn; lần sau thành yêu cầu mới có vị trí, bàn trực
  thấy cả hai.
- **Nhà cung cấp gửi sự kiện không thuộc loại đã biết** (bày tỏ cảm xúc, theo dõi, bỏ theo dõi): ghi một dòng thống kê, không tạo tin
  gốc, trả lời nhà cung cấp bình thường.
- **Chế độ phát lại hay diễn tập**: tin ra không bao giờ tới bộ nối thật; chỉ bản giả lập nhận.
- **Đổi câu chữ một mẫu ở F16 giữa mùa bão**: mẫu ZBS gắn phiên bản cũ ngừng dùng ngay cho tin mới; tin rơi về SMS tới khi mẫu mới
  được duyệt.

## Yêu cầu (Requirements) *(bắt buộc)*

### Yêu cầu chức năng (Functional Requirements)

- **FR-001** [GĐ2+]: Điểm nhận của tài khoản chính thức PHẢI kiểm chữ ký và mốc thời gian của mọi sự kiện, từ chối sự kiện không hợp
  lệ và ghi một dòng an ninh (AC-F30-01, AC-F30-10).
- **FR-002** [GĐ2+]: Mỗi mã tin của nhà cung cấp, ở mọi kênh, PHẢI tạo đúng một tin gốc và một mã phiếu (AC-F30-02, AC-F30-20).
- **FR-003** [GĐ2+]: Điểm nhận PHẢI lưu tin trước khi trả lời nhà cung cấp, trả lời trong ngưỡng, và không làm mất tin khi bước xử lý
  lỗi (AC-F30-07, AC-F30-08).
- **FR-004** [GĐ2+]: Vị trí, ảnh, tin thoại từ các kênh thật PHẢI theo bảng ánh xạ của cổng tiếp nhận (AC-F30-09).
- **FR-005** [GĐ2+]: Bộ chọn tuyến gửi PHẢI dùng tin trong cửa sổ khi còn cửa sổ, chỉ dùng mẫu ZBS đã duyệt khớp phiên bản khi ngoài
  cửa sổ và trong khung giờ, và rơi về SMS hoặc gọi lại trong mọi trường hợp còn lại; nhật ký PHẢI ghi tuyến và lý do (AC-F30-03,
  AC-F30-11, AC-F30-12, AC-F30-13); tin không có đường gửi PHẢI hiện trên bàn trực, không bị bỏ.
- **FR-006** [GĐ2+]: Danh mục mẫu ZBS PHẢI có phiên bản, trạng thái duyệt và liên kết tới phiên bản câu chữ của F16; báo từ chối hay
  thu hồi của nhà cung cấp PHẢI đổi trạng thái và hiện cảnh báo (AC-F30-13, AC-F30-14).
- **FR-007** [GĐ2+]: Ứng dụng nhỏ PHẢI nói rõ mục đích trước khi xin vị trí, giải mã vị trí ở máy chủ, chỉ gắn vào phiếu cũ khi có mã
  ghim hợp lệ dùng một lần, và cho gửi kêu cứu không cần đăng nhập hay vị trí (AC-F30-15, AC-F30-16, AC-F30-17, AC-F30-18).
- **FR-008** [GĐ2+]: Mọi SMS tới (trừ tin trạng thái của đội) PHẢI vào cổng tiếp nhận; tin không phải câu trả lời ngắn cho câu hỏi
  gần nhất (F16, F32) PHẢI nhận mã phiếu; tin trả lời SMS PHẢI không dấu, ≤ 160 ký tự, có mã phiếu và "112" (AC-F30-04, AC-F30-19,
  AC-F30-21).
- **FR-009** [GĐ2+]: Mỗi kênh PHẢI có bản giả lập không gọi mạng, mang nhãn "mô phỏng", qua cùng bộ kiểm thử hợp đồng với bản thật;
  bản thật chỉ bật khi đạt mọi ca (AC-F30-05, AC-F30-22, AC-F30-23).
- **FR-010** [GĐ2+]: Hàng gửi PHẢI tôn trọng hạn mức đã cấu hình, xếp lại theo mức ưu tiên của sự vụ khi bị giới hạn, không bỏ tin,
  và bỏ tin lỗi thời có ghi nhật ký (AC-F30-06, AC-F30-24, AC-F30-25).
- **FR-011** [GĐ2+]: Bàn trực PHẢI thấy sức khỏe từng kênh; tin của sự vụ P1 PHẢI rơi về SMS khi kênh chính mất kết nối quá ngưỡng;
  tắt kênh bằng cấu hình KHÔNG ĐƯỢC cần sửa mã (AC-F30-26, AC-F30-28).
- **FR-012** [GĐ2+]: Khóa bí mật của kênh KHÔNG ĐƯỢC xuất hiện trong nhật ký, tin lỗi hay giao diện; xoay khóa KHÔNG ĐƯỢC làm mất sự
  kiện trong thời gian chuyển giao (AC-F30-27).

### Thực thể chính (Key Entities)

- **Sự kiện kênh (`InboundEvent`) (mới)**: kênh, mã tin của nhà cung cấp, loại (văn bản, vị trí, ảnh, tin thoại, khác), mốc thời gian
  của nhà cung cấp, khóa liên lạc đã băm, kết quả kiểm (hợp lệ, chữ ký sai, lệch giờ, trùng).
- **Cửa sổ trả lời (`ConversationWindow`) (mới)**: khóa liên lạc, kênh, lần người dân nhắn cuối, cửa sổ đóng lúc.
- **Mẫu ZBS (`ZbsTemplate`) (mới)**: mã mẫu của F16, phiên bản câu chữ của F16, mã mẫu bên nhà cung cấp, tham số, trạng thái (nháp,
  đã nộp, đã duyệt, bị từ chối, bị thu hồi, ngừng dùng), ngày nộp, ngày duyệt, lý do từ chối.
- **Mã ghim (`PinLink`) (mới)**: mã, phiếu, khóa liên lạc của người báo, hạn, đã dùng lúc.
- **Sức khỏe kênh (`ChannelHealth`) (mới)**: kênh, bật hay tắt, thật hay mô phỏng, trạng thái (bình thường, chậm, mất kết nối), lỗi cuối,
  khóa truy cập hết hạn lúc, lần chạy bộ kiểm thử hợp đồng gần nhất và kết quả.
- **Quyết định tuyến gửi (`SendRoute`) (mới)**: tin, tuyến (trong cửa sổ, mẫu ZBS, SMS, gọi lại, chờ khung giờ), lý do, mẫu và
  phiên bản dùng.

## Hợp đồng dữ liệu vào/ra

| Hướng | Hợp đồng | Trường dùng | Kiểm tra ngữ nghĩa |
|---|---|---|---|
| Vào | Sự kiện của nhà cung cấp (mới) | chữ ký, mốc thời gian, mã tin, loại, nội dung | Chữ ký và mốc thời gian hợp lệ trước mọi xử lý |
| Ra | Mục nhận của cổng tiếp nhận (của F05) | kênh, khóa idempotency, văn bản, vị trí ghim, tệp đính kèm | Khóa idempotency là mã tin của nhà cung cấp |
| Ra | `RawMessage` (qua cổng của F05) | kênh, văn bản đã che số, thời điểm | Một mã tin của nhà cung cấp một tin gốc |
| Vào | `CitizenMessage`, mục hàng tin ra (của F16) | mã mẫu, phiên bản mẫu, khóa liên lạc, kênh, mức ưu tiên của sự vụ | Mẫu có phiên bản đã duyệt ở F16 |
| Vào, ra | `ProposedAction`, `PolicyVerdict` | `GUI_TIN_DAN` kèm tuyến, mẫu ZBS, phiên bản | Tuyến ZBS chỉ được phép với mẫu đã duyệt khớp phiên bản |
| Ra | `InboundEvent`, `ConversationWindow`, `ZbsTemplate`, `PinLink`, `ChannelHealth`, `SendRoute` (mới) | như mục Thực thể chính | Không chứa số điện thoại hay mã người dùng thô |
| Ra | `DecisionLogEntry` | `CHANNEL:*`, `ZBS:*`, `PIN:USED` (mới) | Không số thô, không khóa bí mật |

## Trạng thái nghiệp vụ chạm tới

F30 không thêm, không đổi trạng thái sự vụ nào. Tin vào đi qua cổng tiếp nhận của F05 như mọi kênh; tin ra do F16 tạo theo chuyển
trạng thái. Mẫu ZBS có vòng đời riêng (nháp → đã nộp → đã duyệt hoặc bị từ chối; đã duyệt → bị thu hồi hoặc ngừng dùng); xem
data-model.md.

## Bất biến liên quan

| Mã | Cách F30 giữ | Kịch bản kiểm |
|---|---|---|
| AG3 | Tin chủ động chỉ dùng mẫu đã duyệt ở F16 và mẫu ZBS đã duyệt khớp phiên bản, qua luật chính sách trước khi vào hàng gửi | AC-F30-03, AC-F30-13 |
| AG6 | Số điện thoại và mã người dùng chỉ ở kho liên lạc, nhật ký chỉ có băm; chỉ tới nhà cung cấp trong nước để gửi tin theo thỏa thuận xử lý dữ liệu; khóa bí mật không lộ | AC-F30-01, AC-F30-27 |
| AG7 | Khi OFFLINE, kênh ngoài dừng, tin ra nằm ở hàng "chờ gửi"; bản giả lập chạy không cần mạng | AC-F30-05, AC-F30-23 |
| AG8 | Bản giả lập ghi "mô phỏng"; ngưỡng thời gian, hạn mức gắn nhãn mục tiêu | AC-F30-05, AC-F30-08 |

## Vai trò của LLM

- **LLM làm gì**: không gì trong F30. Văn bản tin vào được F06, F07 xử lý sau cổng như mọi kênh.
- **LLM KHÔNG làm gì**: không chọn tuyến gửi, không viết câu chữ tin ra, không đọc cú pháp SMS, không giải vị trí.
- **Khi LLM lỗi hoặc chậm**: F30 không bị ảnh hưởng; tin vẫn được lưu và có biên nhận vì bước nhận tách khỏi bước xử lý.

## Hành động có hậu quả và người phê duyệt

| Hành động | Ai đề xuất | Ai phê duyệt | Luật chính sách | Ghi nhật ký |
|---|---|---|---|---|
| Gửi tin trạng thái qua tin trong cửa sổ, mẫu ZBS hay SMS | hệ thống (theo F16) | Không cần thêm: mẫu đã duyệt sẵn | POL-002 và luật tuyến ZBS mới (số do chủ F18 cấp) | `OUTBOX`, `CHANNEL:ROUTE` |
| Nộp một mẫu ZBS cho nhà cung cấp | Vai A | Vai A (câu chữ đã duyệt ở F16) | — | `ZBS:TEMPLATE_SUBMITTED` |
| Bật, tắt một kênh; đổi bản giả lập sang bản thật | `quan_tri` | Chính người đổi, chỉ khi bộ kiểm thử hợp đồng đạt | — | `CHANNEL:TOGGLED` |
| Xoay khóa bí mật của kênh | `quan_tri` | Chính người xoay | — | `CHANNEL:SECRET_ROTATED` (không có khóa) |

## Hành vi theo chế độ vận hành

| Chế độ | Hành vi |
|---|---|
| ONLINE | Các kênh thật nhận và gửi; hàng gửi theo hạn mức. |
| DEGRADED | Hàng gửi ưu tiên tin của sự vụ P1; tin trong cửa sổ và SMS trước mẫu ZBS khi băng thông thấp; bàn trực hiện độ dài hàng. |
| OFFLINE | Kênh ngoài dừng nhận và gửi; tin ra ở trạng thái "chờ gửi" và hiện trên bàn trực; SMS qua bộ phát cục bộ của nút biên xã (F34) nếu có; bản giả lập vẫn chạy khi diễn tập. |

## Dữ liệu cá nhân

| Trường | Có phải dữ liệu cá nhân? | Lưu ở đâu | Ai được xem | Gửi ra nước ngoài? |
|---|---|---|---|---|
| Số điện thoại người gửi SMS | Có | Kho liên lạc của F05 (băm trong nhật ký) | Bộ nối gửi; cán bộ trực khi gọi lại | Không; chỉ tới nhà cung cấp SMS trong nước |
| Mã người dùng của tài khoản chính thức | Có | Kho liên lạc | Bộ nối gửi | Không; chỉ tới nhà cung cấp trong nước |
| Vị trí ghim | Có | Sự vụ | `truc_xa`, `chi_huy`, đội được giao | Không |
| Nội dung tin, ảnh, tin thoại | Có thể | Kho tin gốc, kho tệp | `truc_xa`, `chi_huy` | Không |
| Khóa bí mật của kênh | Không (bí mật vận hành) | Biến môi trường hoặc kho bí mật | Không ai qua giao diện | Không |

## Tiêu chí thành công (Success Criteria) *(bắt buộc)*

### Kết quả đo được (Measurable Outcomes)

- **SC-001**: Trong kiểm tải 2.000 tin có lỗi giới hạn tốc độ theo lịch, 0 tin bị bỏ và mọi tin của sự vụ P1 gửi xong trước tin của
  mức thấp hơn vào hàng cùng lúc [Mục tiêu].
- **SC-002**: Mã phiếu tới người gửi SMS trong ≤ 60 giây ở phân vị 95 trên bản giả lập có độ trễ mạng mô phỏng [Mục tiêu].
- **SC-003**: Điểm nhận trả lời nhà cung cấp trong ≤ 2 giây ở phân vị 95 với 100 sự kiện mỗi giây [Mục tiêu].
- **SC-004**: 0 tin chủ động đi bằng mẫu chưa duyệt hoặc lệch phiên bản trên mọi kiểm thử và phát lại [Mục tiêu].
- **SC-005**: Bộ kiểm thử hợp đồng đạt 100% ca với cả ba bản giả lập; với bản thật, kết quả ghi kèm mã commit trước khi bật [Mục tiêu].
- **SC-006**: Trong thí điểm, tỉ lệ tin trạng thái tới được người dân (đã gửi thành công trên tổng) đo theo từng tuyến, ghi kèm mã
  commit [Mục tiêu].

## Phụ thuộc

- F05 — Cổng tiếp nhận đa kênh: hàm nhận tin, khóa idempotency, bảng ánh xạ cập nhật sang tin, giao diện bộ nối kiểu kéo, bản giả
  lập SMS (PR #23).
- F16 — Phản hồi người dân: bộ mẫu có phiên bản, hàng tin ra có thử lại và rơi về SMS, giao diện gửi mẫu tin của nhà cung cấp mà F30
  cài bản thật (PR #24).
- F18 — Lá chắn chính sách: POL-002 và luật tuyến ZBS mới (PR #19).
- F02 — Nhật ký quyết định: thêm các bản ghi `CHANNEL:*`, `ZBS:*`, `PIN:USED` (PR #18).
- F12 — Bàn trực: khung sức khỏe kênh, độ dài hàng gửi, danh sách gọi lại, danh mục mẫu ZBS (PR #20).
- F26 — Xác thực và phân quyền: vai `quan_tri` cho bật tắt kênh và xoay khóa (PR #11).
- F19 — Chế độ vận hành: dừng kênh ngoài khi OFFLINE (PR #10).
- F29 — Ứng dụng hiện trường ngoại tuyến: SMS trạng thái của đội đọc trước trên cùng bộ nối SMS (PR #34).
- F32 — Điểm danh an toàn: gửi và nhận câu trả lời qua các kênh thật của F30 (PR #26).
- F34 — Nút biên cấp xã: bộ phát SMS cục bộ khi xã OFFLINE (GĐ2+).
- F28 — Tuân thủ pháp lý: thỏa thuận xử lý dữ liệu với nhà cung cấp kênh.
- Spec do người khác giữ (chỉ tham chiếu, không đặc tả lại ở đây; theo #2): F02, F18 — PR #18, #19 (Minh Ngô); F19, F26 — PR #10,
  #11 (Hiếu Ngô).

## Ngoài phạm vi

- Voicebot nhận cuộc gọi tràn: F31.
- Kết nối tổng đài 113: F36.
- Phát cảnh báo đại chúng cho cả vùng: F30 chỉ gửi tin cho người đã báo hoặc đã đồng ý; điểm danh theo vùng là F32.
- Tin tiếp thị, quảng bá, khảo sát.
- Định danh qua tài khoản định danh điện tử quốc gia: tương lai, không bao giờ là điều kiện kêu cứu.
- Bot nhắn tin chạy long polling của GĐ1: thuộc F05.

## Giả định (Assumptions)

- Tài khoản chính thức dùng gói có hạn mức khoảng 2.000 yêu cầu mỗi phút; gói thấp hơn (khoảng 100 yêu cầu mỗi phút) vẫn chạy nhưng
  hàng gửi chậm hơn; số lấy từ đề án mục 3.3, Vai A xác nhận khi mua gói.
- Tin chủ động qua mẫu ZBS chỉ được gửi từ 6 đến 22 giờ; giá khoảng 200 đồng mỗi tin; SMS khoảng 650–900 đồng mỗi tin. Các số này lấy
  từ đề án và tài liệu của đơn vị tích hợp, Vai A đối chiếu với nhà cung cấp trước GĐ2.
- Mã vị trí của ứng dụng nhỏ dùng một lần, sống khoảng 2 phút, giải ở máy chủ (đề án mục 3.3).
- Nhà cung cấp SMS hai chiều có đầu số nhận tin và báo tin tới qua webhook có mã tin.
- Tên sản phẩm đổi theo PR sửa hiến pháp; F30 không tự đổi.

## Hiện trạng (đối chiếu mã ngày 11/12/2026, commit dace1a6)

| AC-ID | Trạng thái | Bằng chứng (tệp:dòng, tên kiểm thử) | Việc còn lại |
|---|---|---|---|
| AC-F30-01 | Chưa | Chưa có điểm nhận webhook; tin chỉ vào qua `POST /api/messages` `backend/src/cuunan/api/main.py:138-143` | T010, T016 |
| AC-F30-02 | Chưa | `ingest` chưa có khóa idempotency `backend/src/cuunan/service/center.py:203` (F05 thêm ở GĐ0) | T011, T016 |
| AC-F30-03 | Chưa | Bộ mẫu chỉ có câu chữ, không có mẫu của nhà cung cấp `backend/src/cuunan/comms/templates.py:16-23` | T020, T028, T029 |
| AC-F30-04 | Một phần | `backend/tests/test_sms_twoway.py::test_cuu_creates_sms_message_and_ticket` trên cổng giả lập, đồng hồ giả; chưa có nhà cung cấp SMS thật | T047 |
| AC-F30-05 | Chưa | — | T005, T019, T051, T056 |
| AC-F30-06 | Đạt | `backend/tests/test_send_queue.py::test_rate_limited_burst_no_drop_p1_first`; máy chủ dùng cùng hàng gửi: `backend/tests/test_send_queue.py::test_server_sends_replies_of_p1_incidents_first` | — |
| AC-F30-07 | Chưa | — | T012, T017 |
| AC-F30-08 | Chưa | — | T013, T018, T076 |
| AC-F30-09 | Chưa | — | T014, T016 |
| AC-F30-10 | Chưa | — | T015, T016 |
| AC-F30-11 | Chưa | — | T021, T028 |
| AC-F30-12 | Chưa | — | T022, T028 |
| AC-F30-13 | Chưa | POL-002 chỉ kiểm mã mẫu có trong bộ mẫu và dòng "tin tự động" `backend/src/cuunan/policy/rules/pol_002_citizen_template.py:13-28` | T023, T029 |
| AC-F30-14 | Chưa | — | T024, T025, T031, T032 |
| AC-F30-15 | Chưa | — | T033, T037, T041 |
| AC-F30-16 | Chưa | — | T034, T036, T038 |
| AC-F30-17 | Chưa | — | T036, T039 |
| AC-F30-18 | Chưa | Form web không cần đăng nhập đã có `web/src/app/(public)/gui-yeu-cau` | T035, T038 |
| AC-F30-19 | Một phần | `backend/tests/test_sms_twoway.py::test_free_text_sms_still_intaken` trên cổng giả lập; chưa có bộ đọc `TT` của F29 trên số chung | T047, T048 |
| AC-F30-20 | Một phần | `backend/tests/test_sms_twoway.py::test_sms_redelivery_one_message` trên cổng giả lập | T047 |
| AC-F30-21 | Đạt | `backend/tests/test_sms_twoway.py::test_sms_reply_unaccented_160` (mọi mẫu); `backend/tests/test_sms_twoway.py::test_a_bad_sms_never_reaches_the_provider` | — |
| AC-F30-22 | Chưa | — | T052, T054 |
| AC-F30-23 | Một phần | `backend/tests/test_channel_contract.py::test_simulators_no_network_and_labelled` (không mạng, nhãn trong dữ liệu); bàn trực chưa hiện nhãn ở hộp thư đi | T056 |
| AC-F30-24 | Đạt | `backend/tests/test_send_queue.py::test_superseded_message_not_sent`; nhật ký: `backend/tests/test_send_queue.py::test_replacing_is_written_to_the_ledger_without_personal_data` | — |
| AC-F30-25 | Một phần | `backend/tests/test_send_queue.py::test_quota_respected_and_eta` (hạn mức và công thức chờ); bàn trực chưa hiện | T061, T064 |
| AC-F30-26 | Chưa | — | T065, T068, T069, T072 |
| AC-F30-27 | Chưa | — | T066, T070 |
| AC-F30-28 | Chưa | — | T067, T071 |

Ghi chú đối chiếu:

- Đọc mã ở `backend/` và `web/` của commit dace1a6 (nhánh `docs/tong-the`). Chưa có thư mục `backend/src/cuunan/intake/`; bộ nối kênh,
  hàng tin ra bền và giao diện gửi mẫu tin của nhà cung cấp đều do F05, F16 tạo ở GĐ1. Tin ra hiện qua `_send`
  (`backend/src/cuunan/service/center.py:377-408`), kiểm POL-002 rồi thêm vào hộp thư đi trong bộ nhớ; `GET /api/outbox`
  (`backend/src/cuunan/api/main.py:242`) cho bàn trực xem.
- Kiểm thử hiện có liên quan: `backend/tests/test_api.py`, `backend/tests/policy/` (POL-002).
