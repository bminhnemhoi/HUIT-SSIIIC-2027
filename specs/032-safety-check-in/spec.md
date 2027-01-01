# F32 — Điểm danh an toàn do người kích hoạt

<!--
  Spec của F32 theo mẫu dự án (.specify/templates/overrides/spec-template.md).
  Quy ước: docs/FEATURES.md mục 5. Tự kiểm: python tools/check_specs.py --strict specs/032-safety-check-in
  Spec không chứa tên công nghệ; công nghệ và đường dẫn mã nằm ở plan.md (trừ mục "Hiện trạng").
-->

**Mã tính năng**: F32
**Mô-đun**: M1 (Cổng công dân)
**Giai đoạn**: GĐ1
**Cỡ**: M
**Vai phụ trách**: Vai B (đợt điểm danh, định tuyến câu trả lời, nối sổ hộ); phối hợp Vai D (khung điểm danh trên bàn trực), Vai E (bộ giả lập trả lời, kiểm thử), Vai A (duyệt mẫu tin, thời hạn)
**Nhánh spec**: `spec/F32-safety-check-in`
**Thư mục**: `specs/032-safety-check-in/`
**Ngày tạo**: 2026-12-10
**Trạng thái**: Nháp
**Chủ spec**: Tiến (theo #2)
**Đầu vào**: `docs/FEATURES.md` mục 3 (F32, kéo lên GĐ1 theo #2); hiến pháp `.specify/memory/constitution.md` (nguyên tắc I, III, V, VI, VII, VIII); bản idea thống nhất #13; spec F38 (PR #25) cho sổ trạng thái hộ; spec F16 (PR #24) cho hàng đợi tin ra và định tuyến câu trả lời; spec F05 (PR #23) cho cổng tiếp nhận và bộ nối kênh; spec F18 (PR #19) cho luật chặn; tài liệu tổng thể `docs/tong-the/` (PR #22)

## Tóm tắt

Khi nước lên, xã cần biết nhanh hộ nào ổn, hộ nào đã đi sơ tán, hộ nào cần giúp, mà không đợi từng người tự nhắn. F32 cho
**người chỉ huy** mở một **đợt điểm danh** cho một vùng (đa giác trên bản đồ hoặc danh sách thôn): hệ thống gửi một tin hỏi
theo mẫu đã duyệt tới liên hệ đã đăng ký của từng hộ trong vùng; người dân trả lời **1 Ổn**, **2 Cần giúp** hoặc **3 Đã sơ
tán**.

- "Cần giúp" thành **một tin gốc gắn với hộ** đi vào cổng tiếp nhận như mọi tin, được gộp trùng, xếp ưu tiên bằng quy tắc và
  chờ người duyệt như mọi sự vụ.
- "Ổn" và "Đã sơ tán" ghi vào **sổ trạng thái hộ** của F38, có nguồn "người dân trả lời" và hạn hiệu lực.
- **Im lặng không ghi gì**: hộ không trả lời giữ nguyên trạng thái, nên hộ "chưa rõ" vẫn nằm trong hàng rà soát của F38.
- **Không bao giờ tự kích hoạt**: không cảnh báo, sự vụ hay luồng tự động nào mở được một đợt; mọi đợt đã gửi đều có người
  duyệt vai `chi_huy` trong nhật ký.

F32 không phải kênh phát cảnh báo cho toàn dân: tin chỉ hỏi tình trạng, đi tới liên hệ đã đăng ký trong sổ hộ, không chứa
lệnh sơ tán. Ở GĐ1 mọi liên hệ là tổng hợp và mọi kênh là bản giả lập có nhãn "mô phỏng"; kênh thật thuộc F30.

## Clarifications

### Phiên 2026-12-10

- H: Ai được mở đợt điểm danh? → Đ: Cán bộ trực hoặc người chỉ huy soạn bản nháp; **chỉ người chỉ huy** duyệt để gửi. Hệ
  thống không tự soạn nháp, kể cả khi có cảnh báo đỏ (gợi ý mở đợt theo cảnh báo để GĐ2+).
- H: Hộ không trả lời thì sao? → Đ: F32 không ghi trạng thái nào cho hộ im lặng. Bản tổng kết đợt ghi "không trả lời" và lý
  do của dòng rà soát F38 thêm "không trả lời điểm danh lúc HH:MM"; trạng thái hộ vẫn theo F38.
- H: Một liên hệ đăng ký cho nhiều hộ (ví dụ số của tổ trưởng)? → Đ: Không gửi tin điểm danh tới liên hệ dùng chung, vì một
  câu "Ổn" không biết thuộc hộ nào. Bản xem trước liệt kê các hộ này ở mục "liên hệ dùng chung — gọi xác minh"; các hộ vẫn ở
  hàng rà soát.
- H: Hộ đang có sự vụ mở có nhận tin điểm danh không? → Đ: Không. Hộ đó đã có mã phiếu và tin trạng thái của F16; hỏi thêm
  "bạn ổn không" dễ gây rối. Bản xem trước ghi số hộ bị loại vì lý do này.
- H: Câu trả lời ngắn thuộc về câu hỏi nào khi liên hệ có nhiều câu hỏi đang mở? → Đ: Câu hỏi gần nhất đã gửi cho liên hệ đó
  trong cửa sổ hiệu lực. Câu trả lời không khớp từ khóa nào (kể cả câu dài) luôn đi vào cổng tiếp nhận như một tin mới.
- H: Thời hạn trả lời tính từ khi nào? → Đ: Từ lúc tin đầu tiên của đợt được giao thành công, không phải lúc duyệt. Ở chế độ
  mất mạng, tin chưa giao thì đợt ghi "chưa gửi" và đồng hồ chưa chạy.

## Kịch bản người dùng và kiểm thử (User Scenarios & Testing) *(bắt buộc)*

Mọi story đều ở GĐ1 (Chung kết 08/01/2027). Ngày 12/12 không có phần nào của F32.

### User Story 1 — Người chỉ huy kích hoạt, không bao giờ tự động [GĐ1] (Ưu tiên story: Cao)

**Vai trò người dùng**: người chỉ huy, cán bộ trực

Đêm 19/11, nước sông lên nhanh ở ba thôn ven sông. Cán bộ trực khoanh vùng ba thôn trên bản đồ, chọn mẫu "điểm danh — mưa
lũ", hạn 60 phút. Bản xem trước cho biết 182 hộ trong vùng, 150 hộ có liên hệ riêng, 9 hộ dùng chung liên hệ, 17 hộ không có
liên hệ, 6 hộ đang có sự vụ mở. Người chỉ huy đọc lại và bấm "Duyệt và gửi".

**Vì sao ưu tiên này**: một tin gửi hàng loạt sai lúc, sai vùng gây hoảng loạn và tắc tổng đài; quyết định này phải là của
người có thẩm quyền và phải chứng minh được.

**Kiểm thử độc lập (Independent Test)**: chạy đồng hồ giả qua một cảnh báo mưa lớn và mười sự vụ mới không có người kích hoạt;
không có đợt nào; rồi soạn và duyệt một đợt bằng hai vai khác nhau, đọc nhật ký.

**Kịch bản chấp nhận (Acceptance Scenarios)**:

1. **AC-F32-01** (tiêu chí 1 của danh mục) — **Given** không có người kích hoạt, **When** có cảnh báo mưa lớn hoặc sự vụ mới, **Then** không đợt điểm
   danh nào được gửi, và mọi đợt điểm danh đã gửi đều có `approver_id` vai trò `chi_huy` trong nhật ký.
2. **AC-F32-05** — **Given** cán bộ trực đã soạn một đợt nháp, **When** chính cán bộ trực bấm "Duyệt và gửi", **Then** thao
   tác bị từ chối với thông báo tiếng Việt, không tin nào vào hàng đợi; **When** người chỉ huy duyệt, **Then** đợt chuyển
   sang "đã duyệt" và có một bản ghi `CHECKIN:APPROVED` mang mã người duyệt, vai, số hộ nhận tin, phiên bản mẫu.
3. **AC-F32-06** — **Given** một vùng có hộ đủ năm loại (liên hệ riêng, liên hệ dùng chung, không có liên hệ, đang có sự vụ
   mở, đang trong một đợt khác chưa đóng), **When** mở bản xem trước, **Then** bản xem trước hiện đúng số hộ mỗi loại, nội
   dung tin đầy đủ cả bản SMS, thời hạn, và chỉ hộ có liên hệ riêng nằm trong danh sách nhận tin.

---

### User Story 2 — Đúng một tin cho mỗi hộ, qua mẫu đã duyệt và luật chặn [GĐ1] (Ưu tiên story: Cao)

**Vai trò người dùng**: người dân, người chỉ huy

Người chỉ huy bấm gửi; 150 tin đi ra qua bộ nối giả lập, mỗi tin mang dòng "tin tự động". Tiến trình gửi khởi động lại giữa
chừng; không hộ nào nhận hai tin.

**Vì sao ưu tiên này**: nhận hai tin hoặc tin không rõ nguồn làm người dân nghi lừa đảo và không trả lời nữa.

**Kiểm thử độc lập (Independent Test)**: một đợt 200 hộ mô phỏng; dừng tiến trình gửi giữa chừng rồi chạy lại; đếm tin theo
liên hệ và đọc kết quả luật chặn của từng tin.

**Kịch bản chấp nhận (Acceptance Scenarios)**:

1. **AC-F32-02** (tiêu chí 2 của danh mục) — **Given** một đợt điểm danh cho 200 hộ mô phỏng, **When** gửi, **Then** mỗi hộ nhận đúng một tin theo mẫu
   đã duyệt có nhãn tin tự động và mọi tin đều đi qua luật chặn.
2. **AC-F32-07** — **Given** ba hộ cùng đăng ký một liên hệ, **When** đợt được gửi, **Then** liên hệ đó không nhận tin điểm
   danh nào, ba hộ có mặt ở mục "liên hệ dùng chung" của bản tổng kết, và trạng thái của ba hộ trong sổ hộ không đổi.
3. **AC-F32-08** — **Given** một hộ có sự vụ đang mở và một hộ đang nằm trong một đợt khác chưa đóng, **When** đợt mới được
   gửi, **Then** hai hộ đó không nhận tin của đợt mới.
4. **AC-F32-09** — **Given** một đợt mở trong lúc phát lại kịch bản hoặc diễn tập, **When** gửi, **Then** không tin nào tới
   bộ nối kênh thật; mọi tin hiện trên bàn trực với nhãn "mô phỏng".
5. **AC-F32-10** — **Given** mẫu tin điểm danh thiếu người duyệt trong bộ mẫu, **When** người chỉ huy bấm gửi, **Then** cổng
   chính sách trả "hỏi người", không tin nào vào hàng đợi và bàn trực báo "mẫu tin chưa được duyệt"; **Given** người soạn cố
   điền loại sự kiện ngoài danh sách đã duyệt, **When** lưu nháp, **Then** bị từ chối.

---

### User Story 3 — "Cần giúp" thành tin gốc gắn với hộ [GĐ1] (Ưu tiên story: Cao)

**Vai trò người dùng**: người dân, cán bộ trực

Bà Năm ở thôn 2 sống một mình, nằm liệt. Con gái bà giữ số đăng ký và trả lời "2". Trong vài giây, bàn trực có một sự vụ
mới ở đúng nhà bà, mức P1, lý do "mất liên lạc với người khó tự sơ tán trong vùng nước".

**Vì sao ưu tiên này**: đây là lý do điểm danh tồn tại; một câu "Cần giúp" bị lạc hay bị xếp thấp là mất người.

**Kiểm thử độc lập (Independent Test)**: gửi câu trả lời "2" từ liên hệ của một hộ có cờ người không tự di chuyển được; đo
thời gian tới khi tin có trong kho và đọc sự vụ được tạo.

**Kịch bản chấp nhận (Acceptance Scenarios)**:

1. **AC-F32-03** (tiêu chí 3 của danh mục) — **Given** một hộ trả lời "Cần giúp", **When** hệ thống nhận, **Then** một tin gốc gắn với hộ đó vào hàng
   đợi trong ≤ 5 giây `[Mục tiêu]`.
2. **AC-F32-11** — **Given** câu trả lời "2" không nêu vị trí từ liên hệ của một hộ có tọa độ nhà và cờ người không tự di
   chuyển được, nằm trong vùng ngập, **When** tin được xử lý xong, **Then** sự vụ có vị trí của nhà với nguồn "sổ hộ", có
   cờ người yếu thế của hộ, được bộ quy tắc xếp P1 kèm mã luật trong lý do, được gắn với hộ, và hộ sang "cần hỗ trợ".
3. **AC-F32-12** — **Given** một hộ trả lời bằng câu không khớp từ khóa nào ("nuoc vo nha roi, ong ba toi khong di duoc"),
   **When** hệ thống nhận, **Then** câu đó đi vào cổng tiếp nhận như một tin mới với gợi ý của hộ, sổ hộ không bị F32 đổi, và
   bản tổng kết ghi hộ ở mục "trả lời khác".
4. **AC-F32-13** — **Given** người thân ở xa đã báo một sự vụ về đúng hộ đó trước, **When** hộ trả lời "Cần giúp" từ liên hệ
   đăng ký, **Then** tin mới được gộp vào sự vụ đã có hoặc đưa người chọn theo quy tắc gộp trùng hiện hành, không tạo sự vụ
   thứ hai một cách lặng lẽ.

---

### User Story 4 — "Ổn" và "Đã sơ tán" cập nhật sổ hộ [GĐ1] (Ưu tiên story: Cao)

**Vai trò người dùng**: người dân, cán bộ trực

Trong 20 phút, 84 hộ trả lời "1", 21 hộ trả lời "3". Ô độ phủ của F38 tăng từ 0/182 lên 105/182; các hộ đó rời hàng rà soát.

**Vì sao ưu tiên này**: đây là cách nhanh nhất để thu hẹp hàng rà soát, để đội cứu hộ chỉ phải đi tới những nhà còn chưa rõ.

**Kiểm thử độc lập (Independent Test)**: trả lời "1", "3", rồi "1" lần hai từ ba liên hệ; đọc sổ hộ và nhật ký.

**Kịch bản chấp nhận (Acceptance Scenarios)**:

1. **AC-F32-14** — **Given** một hộ trong đợt trả lời "Ổn", **When** hệ thống nhận, **Then** sổ hộ có sự kiện "ở lại, an
   toàn" nguồn "người dân trả lời" với hạn hiệu lực của F38, và nhật ký có một bản ghi `CHECKIN:REPLY` không chứa nguyên văn
   câu trả lời.
2. **AC-F32-15** — **Given** một hộ trả lời "Đã sơ tán", **When** hệ thống nhận, **Then** sổ hộ có sự kiện "đã sơ tán" nguồn
   "người dân trả lời", không có hạn trong đợt.
3. **AC-F32-16** — **Given** một hộ có sự vụ được mở sau khi đợt đã gửi, **When** hộ trả lời "Ổn", **Then** trạng thái "cần hỗ
   trợ" của hộ được giữ, sự vụ có thêm bằng chứng "người dân báo ổn qua điểm danh" và vào hàng chờ duyệt, không sự vụ nào
   bị đóng tự động.
4. **AC-F32-17** — **Given** một hộ trả lời "1" rồi mười phút sau trả lời "2", **When** hệ thống nhận cả hai, **Then** câu sau
   được áp dụng (tin gốc "Cần giúp" vào hàng đợi), cả hai câu có bản ghi, và bản tổng kết tính hộ ở "Cần giúp".

---

### User Story 5 — Im lặng không phải an toàn khi hết hạn [GĐ1] (Ưu tiên story: Cao)

**Vai trò người dùng**: cán bộ trực, người chỉ huy

Hết 60 phút, 28 hộ chưa trả lời. Bàn trực không coi họ là ổn: các hộ "chưa rõ" vẫn trong hàng rà soát, dòng nào cũng ghi
"không trả lời điểm danh lúc 22:40".

**Vì sao ưu tiên này**: người không trả lời thường là người mất sóng, hết pin hoặc không cầm máy được, đúng nhóm F38 sinh ra
để bảo vệ.

**Kiểm thử độc lập (Independent Test)**: đợt 10 hộ, 6 trả lời; tua đồng hồ quá hạn; đọc sổ hộ, hàng rà soát và bản tổng kết.

**Kịch bản chấp nhận (Acceptance Scenarios)**:

1. **AC-F32-04** (tiêu chí 4 của danh mục) — **Given** một hộ không trả lời sau thời hạn đặt trước, **When** hết hạn, **Then** hộ ở trạng thái "chưa
   rõ" và có mặt trong hàng rà soát; không hộ nào bị coi là an toàn vì im lặng.
2. **AC-F32-18** — **Given** một hộ "đã sơ tán" từ điểm sơ tán trước khi đợt mở và không trả lời đợt, **When** hết hạn,
   **Then** sổ hộ của hộ đó không có sự kiện mới nào do F32 ghi; bản tổng kết ghi hộ ở "không trả lời".
3. **AC-F32-19** — **Given** chế độ OFFLINE và bộ nối kênh thật, **When** người chỉ huy duyệt một đợt, **Then** tin nằm ở
   trạng thái chờ gửi, đợt hiện "chưa gửi", đồng hồ thời hạn chưa chạy; **When** có mạng lại và tin đầu tiên được giao, **Then**
   thời hạn bắt đầu từ lúc đó.

---

### User Story 6 — Theo dõi và đóng đợt trên bàn trực [GĐ1] (Ưu tiên story: Trung bình)

**Vai trò người dùng**: cán bộ trực, người chỉ huy

Cán bộ trực theo dõi khung "Điểm danh" bên cạnh hàng đợi: số đã gửi, chưa gửi được, Ổn, Cần giúp, Đã sơ tán, chưa trả lời,
và độ phủ trước và sau. Nước rút, người chỉ huy đóng đợt sớm.

**Vì sao ưu tiên này**: cán bộ cần biết đợt có đang chạy không và phải là người dừng nó.

**Kiểm thử độc lập (Independent Test)**: chạy một đợt với bộ giả lập trả lời; đọc khung điểm danh, đóng sớm, hủy một đợt chưa
gửi, rồi đọc nhật ký.

**Kịch bản chấp nhận (Acceptance Scenarios)**:

1. **AC-F32-20** — **Given** một đợt đang chờ trả lời, **When** có câu trả lời mới, **Then** khung điểm danh cập nhật sáu số
   đếm trong ≤ 2 giây `[Mục tiêu]` và tổng sáu số bằng số hộ nhận tin.
2. **AC-F32-21** — **Given** một đợt đã duyệt nhưng chưa có tin nào giao, **When** người chỉ huy hủy, **Then** mọi tin chờ gửi
   của đợt bị hủy, không tin nào đi ra, có bản ghi `CHECKIN:CANCELLED`; cán bộ trực không hủy hay đóng được đợt.
3. **AC-F32-22** — **Given** một đợt đã đóng, **When** mở bản tổng kết, **Then** thấy số hộ theo từng kết quả, danh sách hộ
   "Cần giúp" kèm sự vụ, danh sách hộ không trả lời, mã băm của bản ghi duyệt và bản ghi đóng; bản tổng kết không có tên
   người hay số điện thoại.

---

### User Story 7 — Bộ giả lập trả lời cho diễn tập và Chung kết [GĐ1] (Ưu tiên story: Trung bình)

**Vai trò người dùng**: cán bộ trực, nhóm phát triển

Trên sân khấu Chung kết, không có 182 điện thoại thật. Bộ giả lập trả lời thay các hộ mô phỏng theo một tỉ lệ đặt sẵn, có
độ trễ, đi đúng đường của câu trả lời thật, và mọi thứ nó tạo ra đều mang nhãn "mô phỏng".

**Vì sao ưu tiên này**: luật dự án đòi mọi kết nối ra ngoài có bản giả lập để sản phẩm chạy đủ luồng khi chưa có đối tác.

**Kiểm thử độc lập (Independent Test)**: chạy bộ giả lập hai lần cùng hạt giống trên cùng đợt; so kết quả; thử bật bộ giả lập
khi kênh là kênh thật.

**Kịch bản chấp nhận (Acceptance Scenarios)**:

1. **AC-F32-23** — **Given** một đợt trên kênh giả lập và một hạt giống, **When** chạy bộ giả lập hai lần, **Then** hai lần
   cho cùng tập câu trả lời, cùng thứ tự, mọi câu trả lời đi qua cổng tiếp nhận và mang nhãn "mô phỏng".
2. **AC-F32-24** — **Given** một đợt có ít nhất một hộ trên kênh thật, **When** bật bộ giả lập trả lời, **Then** bị từ chối và
   không câu trả lời giả nào được tạo.

---

### Trường hợp biên (Edge Cases)

- **Trả lời sau khi đợt đóng**: trong 24 giờ sau khi đóng `[Mục tiêu]`, "Ổn" và "Đã sơ tán" vẫn được ghi vào sổ hộ kèm nhãn
  "trả lời muộn"; "Cần giúp" luôn vào cổng tiếp nhận dù đợt đã đóng bao lâu.
- **Liên hệ có cả câu hỏi của F16 và câu hỏi điểm danh**: câu trả lời ngắn thuộc câu hỏi gần nhất trong cửa sổ hiệu lực; không
  bao giờ đóng sự vụ khi không chắc câu trả lời thuộc về đâu.
- **Hai đợt chồng vùng**: hộ đang trong một đợt chưa đóng không vào đợt mới (AC-F32-08); bản xem trước ghi số hộ bị loại.
- **Vùng không có hộ nào có liên hệ riêng**: không cho duyệt; bản xem trước đề nghị dùng hàng rà soát của F38.
- **Bộ nối báo lỗi hẳn cho một tin**: theo hàng đợi tin ra của F16 (thử lại, rơi về SMS, "chưa gửi được"); hộ đó tính ở "chưa
  gửi được", không ở "không trả lời".
- **Câu trả lời chỉ có số ngoài 1–3** ("4", "15%"): không phải câu trả lời điểm danh; đi theo định tuyến của F16 hoặc vào cổng
  như tin mới.
- **Phát lại kịch bản tua nhanh**: thời hạn tính theo đồng hồ hệ thống (giờ kịch bản).
- **Sổ hộ trống**: không mở được đợt; khung điểm danh ghi "Chưa có sổ hộ".
- **Người chỉ huy đổi vùng sau khi duyệt**: không được; phải hủy đợt (nếu chưa giao tin nào) hoặc đóng rồi mở đợt mới.

## Yêu cầu (Requirements) *(bắt buộc)*

### Yêu cầu chức năng (Functional Requirements)

- **FR-001** [GĐ1]: Hệ thống KHÔNG ĐƯỢC tự soạn hay tự gửi đợt điểm danh; chỉ người có vai `chi_huy` được duyệt gửi
  (AC-F32-01, AC-F32-05).
- **FR-002** [GĐ1]: Bản xem trước PHẢI tính số hộ trong vùng theo năm loại và chỉ đưa hộ có liên hệ riêng, không có sự vụ mở,
  không thuộc đợt khác chưa đóng vào danh sách nhận tin (AC-F32-06, AC-F32-07, AC-F32-08).
- **FR-003** [GĐ1]: Mỗi hộ trong danh sách nhận tin PHẢI nhận đúng một tin theo mẫu đã duyệt, có nhãn tin tự động, qua luật
  chặn, kể cả khi tiến trình gửi khởi động lại (AC-F32-02).
- **FR-004** [GĐ1]: Tin của đợt mở khi phát lại hoặc diễn tập KHÔNG ĐƯỢC tới bộ nối kênh thật (AC-F32-09).
- **FR-005** [GĐ1]: Mẫu tin thiếu người duyệt PHẢI bị chặn ở bước hỏi người; loại sự kiện trong tin PHẢI thuộc danh sách đã
  duyệt (AC-F32-10).
- **FR-006** [GĐ1]: "Cần giúp" PHẢI thành một tin gốc vào cổng tiếp nhận, gắn với hộ, mang dữ kiện của hộ làm gợi ý có nguồn
  "sổ hộ" cho các trường người dân chưa nêu, rồi đi qua gộp trùng, xếp ưu tiên bằng quy tắc và duyệt như mọi tin
  (AC-F32-03, AC-F32-11, AC-F32-13).
- **FR-007** [GĐ1]: Câu trả lời không khớp từ khóa PHẢI đi vào cổng tiếp nhận như tin mới; F32 không đổi sổ hộ vì câu đó
  (AC-F32-12).
- **FR-008** [GĐ1]: "Ổn" PHẢI ghi "ở lại, an toàn" có hạn; "Đã sơ tán" PHẢI ghi "đã sơ tán"; cả hai mang nguồn "người dân trả
  lời"; hộ có sự vụ mở giữ "cần hỗ trợ" và sự vụ nhận bằng chứng để người duyệt (AC-F32-14, AC-F32-15, AC-F32-16).
- **FR-009** [GĐ1]: Câu trả lời sau thay câu trước trong cùng đợt; mọi câu đều có bản ghi (AC-F32-17).
- **FR-010** [GĐ1]: F32 KHÔNG ĐƯỢC ghi trạng thái nào cho hộ không trả lời (AC-F32-04, AC-F32-18).
- **FR-011** [GĐ1]: Thời hạn PHẢI bắt đầu từ lúc tin đầu tiên được giao (AC-F32-19).
- **FR-012** [GĐ1]: Bàn trực PHẢI hiện sáu số đếm của đợt; chỉ người chỉ huy được hủy hoặc đóng sớm (AC-F32-20, AC-F32-21).
- **FR-013** [GĐ1]: Bản tổng kết PHẢI có số đếm, danh sách theo kết quả, mã băm duyệt và đóng; KHÔNG ĐƯỢC có tên hay số điện
  thoại (AC-F32-22).
- **FR-014** [GĐ1]: Bộ giả lập trả lời PHẢI tất định theo hạt giống, đi qua cổng tiếp nhận, mang nhãn "mô phỏng", và bị từ chối
  khi đợt có kênh thật (AC-F32-23, AC-F32-24).

### Thực thể chính (Key Entities)

- **Đợt điểm danh (`CheckInRound`) (mới)**: mã đợt, vùng (đa giác hoặc danh sách thôn), mẫu và phiên bản, loại sự kiện, thời
  hạn, người soạn, người duyệt, trạng thái đợt, thời điểm giao tin đầu tiên, các số đếm.
- **Người nhận của đợt (`CheckInTarget`) (mới)**: mã đợt, mã hộ, khóa liên lạc, trạng thái gửi, kết quả (chưa trả lời, Ổn, Cần
  giúp, Đã sơ tán, trả lời khác), thời điểm trả lời, mã tin gốc nếu có.
- **Câu trả lời điểm danh (`CheckInReply`) (mới)**: mã đợt, mã hộ, kết quả, kênh, thời điểm, có muộn hay không; không chứa nguyên
  văn.
- **Bản xem trước (`CheckInPreview`) (mới)**: số hộ theo năm loại, nội dung tin hai dạng, thời hạn.

## Hợp đồng dữ liệu vào/ra

| Hướng | Hợp đồng | Trường dùng | Kiểm tra ngữ nghĩa |
|---|---|---|---|
| Vào | `Household` (mới) của F38 | mã hộ, vị trí, cờ, khóa liên lạc | Chỉ hộ trong vùng; khóa liên lạc dùng chung bị loại |
| Vào | `RawMessage` | câu trả lời của người dân qua cổng | Đi qua cổng như mọi tin |
| Ra | `CheckInRound`, `CheckInTarget`, `CheckInReply` (mới) | như mục Thực thể chính | Vai người duyệt là `chi_huy`; một người nhận cho mỗi hộ mỗi đợt |
| Ra | `CitizenMessage` | tin điểm danh theo mẫu | Mẫu đã duyệt, có nhãn tin tự động |
| Ra | `ProposedAction` | gửi tin người dân, loại "điểm danh", kèm mã đợt và người duyệt | Qua luật chặn trước khi vào hàng đợi |
| Ra | `PolicyVerdict` | kết quả luật cho từng tin | Không "cho phép" khi thiếu người duyệt `chi_huy` |
| Ra | `HouseholdStatus` (mới) của F38 | "ở lại, an toàn", "đã sơ tán", nguồn "người dân trả lời" | Không ghi cho hộ im lặng |
| Ra | `DecisionLogEntry` | `CHECKIN:DRAFT`, `CHECKIN:APPROVED`, `CHECKIN:SENT`, `CHECKIN:REPLY`, `CHECKIN:CLOSED`, `CHECKIN:CANCELLED` (mới) | Không tên, không số thô, không nguyên văn câu trả lời |

## Trạng thái nghiệp vụ chạm tới

| Từ | Sang | Ai được làm | Ghi chú |
|---|---|---|---|
| (sự vụ mới từ "Cần giúp") | `RECEIVED` → … | hệ thống, sau khi tin vào cổng | Như mọi tin (AC-F32-11) |

F32 không thêm trạng thái sự vụ. Đợt điểm danh có vòng đời riêng: nháp → đã duyệt → đang chờ trả lời → đã đóng; nháp hoặc đã
duyệt chưa giao tin có thể sang đã hủy (data-model.md).

## Bất biến liên quan

| Mã | Cách F32 giữ | Kịch bản kiểm |
|---|---|---|
| AG2 | Sự vụ từ "Cần giúp" được xếp bằng quy tắc của F11 | AC-F32-11 |
| AG3 | Tin chỉ đi sau khi người chỉ huy duyệt, theo mẫu đã duyệt, qua luật chặn | AC-F32-01, AC-F32-02, AC-F32-10 |
| AG6 | Chỉ khóa liên lạc trong đợt, hàng đợi, nhật ký; số thật chỉ bộ nối kênh dùng lúc gửi | AC-F32-22 |
| AG7 | Soạn, duyệt, nhận trả lời từ bộ giả lập chạy trên máy cục bộ; kênh thật chờ mạng | AC-F32-19 |
| AG8 | Thời hạn, độ trễ, tỉ lệ của bộ giả lập gắn nhãn mục tiêu hoặc "mô phỏng" | AC-F32-23 |
| I7 | Sự vụ từ "Cần giúp" đi qua hàm chuyển trung tâm | AC-F32-11 |

## Vai trò của LLM

- **LLM làm gì**: không gì trong F32. Nhận dạng câu trả lời bằng quy tắc. Câu "Cần giúp" và câu trả lời khác đi vào cổng, ở đó
  bước trích xuất của F07 có thể dùng mô hình như với mọi tin.
- **LLM KHÔNG làm gì**: không chọn vùng, không soạn tin, không quyết hộ nào ổn.
- **Khi LLM lỗi hoặc chậm**: F32 không bị ảnh hưởng; tin "Cần giúp" vẫn vào hàng đợi trong thời hạn của cổng và có dữ kiện sổ
  hộ làm gợi ý.

## Hành động có hậu quả và người phê duyệt

| Hành động | Ai đề xuất | Ai phê duyệt | Luật chính sách | Ghi nhật ký |
|---|---|---|---|---|
| Gửi đợt điểm danh | `truc_xa` hoặc `chi_huy` (soạn nháp) | `chi_huy` | POL-002 (mẫu đã duyệt); luật mới "điểm danh cần người chỉ huy" (số lấy ở `docs/POLICY.md` khi gộp) | `CHECKIN:APPROVED`, `CHECKIN:SENT`, `OUTBOX` cho từng tin |
| Hủy đợt chưa giao tin | `chi_huy` | `chi_huy` | — | `CHECKIN:CANCELLED` |
| Đóng đợt sớm | `chi_huy` | `chi_huy` | — | `CHECKIN:CLOSED` |
| Ghi trạng thái hộ từ câu trả lời | hệ thống, từ câu trả lời của người dân | Không cần (người dân tự báo); hộ có sự vụ mở thì người duyệt qua hàng chờ | — | `CHECKIN:REPLY`, `HOUSEHOLD:STATUS` |
| Bật bộ giả lập trả lời | `truc_xa`, `chi_huy` | Chính người bật | Chặn khi có kênh thật | `CHECKIN:SIMULATOR` |

## Hành vi theo chế độ vận hành

| Chế độ | Hành vi |
|---|---|
| ONLINE | Đầy đủ. |
| DEGRADED | Như ONLINE; tin đi theo hàng đợi tin ra có thử lại của F16. |
| OFFLINE | Soạn, xem trước, duyệt chạy trên máy cục bộ; kênh thật chờ mạng và đợt ghi "chưa gửi"; bộ nối và bộ giả lập trả lời chạy trên máy nên diễn tập vẫn đủ luồng. |

## Dữ liệu cá nhân

| Trường | Có phải dữ liệu cá nhân? | Lưu ở đâu | Ai được xem | Gửi ra nước ngoài? |
|---|---|---|---|---|
| Khóa liên lạc của hộ | Có thể (trỏ tới số thật trong kho riêng của F05) | Đợt điểm danh, hàng đợi tin ra | Hệ thống | Không |
| Số điện thoại thật | Có | Chỉ trong kho liên lạc của F05; bộ nối kênh đọc lúc gửi | Bộ nối kênh | Không |
| Nguyên văn câu trả lời | Có thể | Kho tin của cổng (đã che), như mọi tin | `truc_xa`, `chi_huy` | Không (trừ khi bước trích xuất gọi mô hình đám mây sau khi che, theo POL-003) |
| Kết quả trả lời của hộ | Có (tình trạng của một hộ) | Đợt điểm danh, sổ hộ | `truc_xa`, `chi_huy` | Không |

## Tiêu chí thành công (Success Criteria) *(bắt buộc)*

### Kết quả đo được (Measurable Outcomes)

- **SC-001**: Trên mọi kiểm thử và phát lại, 0 đợt điểm danh được gửi mà thiếu người duyệt vai `chi_huy` trong nhật ký
  [Mục tiêu].
- **SC-002**: Đợt 200 hộ mô phỏng có khởi động lại tiến trình gửi: 100% hộ nhận đúng một tin, 0 tin trùng [Mục tiêu].
- **SC-003**: "Cần giúp" vào hàng đợi trong ≤ 5 giây ở phân vị 95 trên laptop demo [Mục tiêu].
- **SC-004**: 0 hộ được tính là an toàn vì không trả lời [Mục tiêu].
- **SC-005**: Trong phát lại S1 có sổ hộ và bộ giả lập trả lời, độ phủ của F38 tăng rõ sau 20 phút điểm danh; số trước và
  sau được ghi kèm mã commit [Mục tiêu].
- **SC-006**: Bản xem trước cho 2.000 hộ tính xong trong ≤ 1 giây trên laptop demo [Mục tiêu].

## Phụ thuộc

- F05 — Cổng tiếp nhận: hàm nhận tin, bộ nối kênh có bản giả lập, kho liên lạc, gợi ý vị trí theo nguồn (PR #23, nhánh
  `spec/F05-multichannel-intake`).
- F16 — Phản hồi người dân: hàng đợi tin ra có khóa chống gửi trùng, định tuyến câu trả lời ngắn, bộ mẫu tin có người duyệt,
  chặn tin phát lại ra kênh thật (PR #24, nhánh `spec/F16-citizen-feedback`).
- F18 — Lá chắn chính sách: luật mới "điểm danh cần người chỉ huy" (PR #19, nhánh `spec/F18-policy-guardian`).
- F38 — Người không lên tiếng: sổ hộ, ghi trạng thái, hàng rà soát (PR #25, nhánh `spec/F38-silent-households`).
- F11 — Xếp ưu tiên; F09 — Gộp trùng; F12 — Bàn trực (khung điểm danh, PR #20).
- F02 — Nhật ký quyết định: thêm các bản ghi `CHECKIN:*` (PR #18, nhánh `spec/F02-decision-ledger`).
- F26 — Phân quyền theo vai (PR #11, nhánh `spec/F26-auth-rbac`).
- F30 — Kênh thật (tin mẫu duyệt trước của ứng dụng nhắn tin, SMS hai chiều): GĐ2+.
- Spec do người khác giữ (chỉ tham chiếu, không đặc tả lại ở đây; theo #2): F26 — PR #11 (nhánh `spec/F26-auth-rbac`).

## Ngoài phạm vi

- Gợi ý mở đợt theo cảnh báo khí tượng: GĐ2+, và vẫn chỉ là gợi ý cho người chỉ huy.
- Phát cảnh báo hay lệnh sơ tán cho toàn dân: sản phẩm không làm (`docs/tong-the/01-tam-nhin.md`).
- Gửi qua kênh thật, mẫu tin duyệt trước với nhà cung cấp: F30.
- Gọi điện điểm danh tự động: F31.
- Đăng ký liên hệ của hộ thật, tổ trưởng điểm danh thay: sau Chung kết (F38, `docs/tong-the/05-lo-trinh.md`).

## Giả định (Assumptions)

- Thời hạn mặc định 60 phút, chọn được 30, 60 hoặc 120 phút; cửa sổ nhận trả lời muộn 24 giờ; Vai A chốt sau khi hỏi cán bộ
  xã.
- Từ khóa nhận dạng (bỏ dấu, viết thường): "1", "on", "ok", "van on" là Ổn; "2", "can giup", "cuu", "giup" là Cần giúp; "3",
  "da so tan", "so tan roi" là Đã sơ tán. Câu dài hơn 40 ký tự không bao giờ là câu trả lời điểm danh. Danh sách do Vai A
  duyệt cùng bộ mẫu.
- Loại sự kiện trong tin chọn từ danh sách đã duyệt: mưa lũ, bão, sạt lở, triều cường, ngập.
- Tỉ lệ mặc định của bộ giả lập trả lời là giả định để diễn tập, không phải số liệu thật, và gắn nhãn "mô phỏng".
- Tên sản phẩm đổi theo PR sửa hiến pháp; F32 không tự đổi.

## Hiện trạng (đối chiếu mã ngày 18/12/2026, commit 8b91df3)

| AC-ID | Trạng thái | Bằng chứng (tệp:dòng, tên kiểm thử) | Việc còn lại |
|---|---|---|---|
| AC-F32-01 | Đạt | `backend/tests/test_checkin_rounds.py::test_no_round_without_commander`, `backend/tests/test_checkin_rounds.py::test_only_http_drafts_rounds`, `backend/tests/policy/test_pol_012_checkin_approval.py::test_checkin_needs_commander` | — |
| AC-F32-02 | Đạt | `backend/tests/test_checkin_rounds.py::test_each_contact_gets_one_message` (200 hộ, dừng sau 80 tin, tắt ngang rồi chạy lại) | — |
| AC-F32-03 | Đạt | `backend/tests/test_checkin_replies.py::test_need_help_becomes_linked_message`; p95 đo ở research.md mục Số đo | — |
| AC-F32-04 | Đạt | `backend/tests/test_checkin_rounds.py::test_silence_is_not_safety` | — |
| AC-F32-05 | Đạt | `backend/tests/test_checkin_rounds.py::test_only_commander_approves`, `backend/tests/test_checkin_api.py::test_checkin_http_flow` (403 qua HTTP) | — |
| AC-F32-06 | Đạt | Máy chủ: `backend/tests/test_checkin_rounds.py::test_preview_counts_five_kinds`, `backend/tests/test_checkin_rounds.py::test_preview_polygon_area` và giao diện `web/e2e/checkin.spec.ts` (máy chủ giả, chạy trong CI). | — |
| AC-F32-07 | Đạt | `backend/tests/test_checkin_rounds.py::test_shared_contact_skipped` | — |
| AC-F32-08 | Đạt | `backend/tests/test_checkin_rounds.py::test_open_incident_and_other_round_skipped` | — |
| AC-F32-09 | Đạt | `backend/tests/test_checkin_rounds.py::test_replay_never_reaches_real_connector`, `backend/tests/test_checkin_rounds.py::test_exercise_never_reaches_real_connector` | — |
| AC-F32-10 | Đạt | `backend/tests/test_checkin_rounds.py::test_unapproved_template_blocks_round`, `backend/tests/test_checkin_rounds.py::test_draft_rejects_unknown_kind_and_empty_registry`, `backend/tests/test_checkin_models.py::test_shipped_template_approved_by_vai_a` (Vai A duyệt câu chữ 19/12/2026) | — |
| AC-F32-11 | Đạt | `backend/tests/test_checkin_replies.py::test_need_help_uses_household_facts` | — |
| AC-F32-12 | Đạt | `backend/tests/test_checkin_replies.py::test_free_text_reply_goes_to_intake` | — |
| AC-F32-13 | Đạt | `backend/tests/test_checkin_replies.py::test_need_help_merges_with_relative_report` (cờ `CUNG_HO`) | — |
| AC-F32-14 | Đạt | `backend/tests/test_checkin_replies.py::test_ok_reply_records_safe_stay` | — |
| AC-F32-15 | Đạt | `backend/tests/test_checkin_replies.py::test_evacuated_reply_records_evacuated` | — |
| AC-F32-16 | Đạt | `backend/tests/test_checkin_replies.py::test_ok_reply_with_open_incident_goes_to_review` | — |
| AC-F32-17 | Đạt | `backend/tests/test_checkin_replies.py::test_later_reply_wins` | — |
| AC-F32-18 | Đạt | `backend/tests/test_checkin_rounds.py::test_evacuated_silent_household_unchanged` | — |
| AC-F32-19 | Đạt | `backend/tests/test_checkin_rounds.py::test_offline_deadline_waits_for_delivery` | — |
| AC-F32-20 | Đạt | Máy chủ: sự kiện SSE `checkin` và số đếm (`backend/tests/test_checkin_rounds.py::test_summary_after_close`). Giao diện `web/e2e/checkin.spec.ts` (máy chủ giả, chạy trong CI) và `web/e2e/checkin-live.spec.ts` (máy chủ thật ở OFFLINE, bộ giả lập trả lời). | — |
| AC-F32-21 | Đạt | `backend/tests/test_checkin_rounds.py::test_cancel_and_close_rules`, `backend/tests/test_checkin_api.py::test_checkin_http_errors` | — |
| AC-F32-22 | Đạt | Máy chủ: `backend/tests/test_checkin_rounds.py::test_summary_after_close` (số, danh sách, mã băm, không khóa liên lạc hay số điện thoại). Giao diện `web/e2e/checkin.spec.ts` (máy chủ giả, chạy trong CI) và `web/e2e/checkin-live.spec.ts` (máy chủ thật ở OFFLINE, bộ giả lập trả lời). | — |
| AC-F32-23 | Đạt | `backend/tests/test_checkin_simulator.py::test_simulator_is_deterministic`, `backend/tests/test_checkin_simulator.py::test_simulator_http` | — |
| AC-F32-24 | Đạt | `backend/tests/test_checkin_simulator.py::test_simulator_refuses_real_channel` | — |

Ghi chú đối chiếu:

- Đối chiếu 18/12/2026 (Claude, Minh chưa rà) trên commit 8b91df3 của nhánh `feat/f32-diem-danh`: phần máy chủ của mọi
  story đã có ở `backend/src/cuunan/checkin/`, `backend/src/cuunan/api/checkins.py` và luật POL-012
  (`backend/src/cuunan/policy/rules/pol_012_checkin_approval.py`). Ba AC còn "Một phần" vì thiếu giao diện (T044, T045, T040).
  Mẫu `DIEM_DANH` được Vai A duyệt nguyên văn ngày 19/12/2026 cùng ngưỡng và từ khóa (T001, Q2, Q3).
  Kiểm thử cố định mẫu đã duyệt bằng đồ gá `checkin_template`.
- Lần đối chiếu trước (10/12/2026, commit 3b461f6): chưa có mã nào về điểm danh hay sổ hộ; mọi AC là "Chưa".
- `ProposedAction` hiện có hành động `GUI_TIN_DAN` (`backend/src/cuunan/domain/models.py:295-310`); F32 dùng lại hành động này
  với loại "điểm danh" trong payload, không thêm hành động mới vào hợp đồng của F01.
