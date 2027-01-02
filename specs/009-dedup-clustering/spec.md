# F09 — Gộp trùng và gộp cụm sự vụ

<!--
  Spec của F09 theo mẫu dự án (.specify/templates/overrides/spec-template.md).
  Quy ước: docs/FEATURES.md mục 5. Tự kiểm: python tools/check_specs.py --strict specs/009-dedup-clustering
  Spec không chứa tên công nghệ; công nghệ và đường dẫn mã nằm ở plan.md (trừ mục "Hiện trạng").
-->

**Mã tính năng**: F09
**Mô-đun**: M2 (Lõi Trí tuệ đa tác tử)
**Giai đoạn**: GĐ0 + GĐ1
**Cỡ**: M
**Vai phụ trách**: Vai C (AI/NLP và đánh giá); phối hợp Vai B (lõi điều phối, lệnh tách và gộp tay), Vai D (nhãn "có thể trùng", nút tách trên bàn trực), Vai E (kiểm thử phát lại, nhãn cụm), Vai A (khai báo, chốt câu hỏi mở)
**Nhánh spec**: `docs/speckit-specs`
**Chủ spec**: Tiến (theo #2) — bản nháp do Minh chuẩn bị để Tiến dùng hoặc sửa
**Thư mục**: `specs/009-dedup-clustering/`
**Ngày tạo**: 2026-12-10
**Trạng thái**: Nháp
**Đầu vào**: `docs/FEATURES.md` mục 1, 2 và 3 (F09); idea thống nhất ở issue #13 mục 6.1, 6.2, 8, 9, 10; hiến pháp `.specify/memory/constitution.md` (nguyên tắc I, II, III, IV, VI, VII, VIII); `docs/kien-truc/README.md` mục 3, 6, 8; ADR-0001, ADR-0003, ADR-0006, ADR-0008; báo cáo dự án mục 3.3, 5.3, 8.2, 9.7, 10.1; `data/scenarios/S1-dong-dak-lak-2025-11/datasheet.md` mục 6

## Tóm tắt

Trong lũ, một hộ thường được hai ba người thân ở xa báo, mỗi người một số điện thoại và một chi tiết.
Không gộp thì đội chạy hai lần và hàng đợi phình ra; gộp nhầm thì một hộ "biến mất" khỏi hàng đợi. F09 gom
các tin gốc về cùng một hộ hoặc một điểm nguy hiểm thành một sự vụ bằng điểm gộp công khai có lý do đọc được,
giữ tin gốc tách khỏi sự vụ để mọi lần gộp đều tách lại được, và nghiêng về phía không gộp khi có dấu hiệu là
hai hộ khác nhau.

Ở GĐ0 (Vòng Loại 12/12/2026), tính năng chạy bằng quy tắc và độ giống văn bản với ngưỡng đặt tay. Nó phải sửa
lỗi gộp nhầm hai hộ cùng thôn đã thấy khi đối chiếu mã, chỉ tự gộp tin cùng số điện thoại khi cùng hộ hoặc vị
trí gần (issue #13 mục 6.2), không tự gộp cặp ở vùng biên mà gắn cờ "có thể trùng" cho cán bộ trực, và cho cán
bộ trực tách một tin khỏi cụm. Ở GĐ1 (Chung kết 08/01/2027), cán bộ trực gộp tay được hai sự vụ; chất lượng gộp
được đo trên kịch bản giữ riêng có nhãn cụm (mục tiêu precision ≥ 0,95, recall ≥ 0,80); so khớp theo nghĩa và
phân xử cặp biên bằng mô hình ngôn ngữ được thêm vào.

Mức đo trên S1 trước khi sửa là precision gộp theo cặp 0,958, recall 0,59, F1 0,73 [Đã đo: phát lại S1 bằng bộ
quy tắc trong phiên đối chiếu độc lập ngày 10/12/2026; S1 là tập phát triển, nhãn chưa có người rà, nên không
công bố như kết quả].

## Clarifications

### Phiên 2026-12-10

- H: "Cặp ở vùng biên" là gì, và ở GĐ0 hành vi có khác nhau giữa ONLINE, DEGRADED và OFFLINE không? → Đ: Cặp ở vùng biên là cặp có điểm gộp nằm giữa ngưỡng gắn cờ và ngưỡng gộp (cả hai đặt tay, công khai). Thêm vào đó là cặp đủ điểm gộp nhưng có mâu thuẫn mềm: hai tin nêu hai người khác nhau cùng thôn, hoặc cùng số liên lạc nhưng khác hộ. Cặp ở vùng biên không bao giờ được tự gộp bằng quy tắc; hai sự vụ được để riêng và gắn cờ "có thể trùng". Ở GĐ0 không có bước phân xử bằng mô hình ngôn ngữ ở chế độ nào, nên ba chế độ hành xử giống nhau và đều thỏa AC-F09-04. Từ GĐ1, chỉ ONLINE và DEGRADED được gọi bước phân xử (AC-F09-22); OFFLINE giữ hành vi GĐ0. Căn cứ: `docs/FEATURES.md` F09 ("LLM chỉ phân xử cặp ở vùng biên; ở OFFLINE thì không gộp cặp biên"); hiến pháp nguyên tắc IV và VII.
- H: Luật "chỉ tự gộp khi trùng số điện thoại và cùng hộ hoặc vị trí gần" xử lý thế nào khi tin sau của cùng số không nêu vị trí hay khóa hộ nào, ví dụ "nuoc len toi co roi"? → Đ: Số liên lạc chung tự nó không phải lý do gộp. Tin cùng số chỉ được tự gộp khi có bằng chứng dương là cùng hộ hoặc gần nhau: (a) chung ít nhất một khóa hộ và không có mâu thuẫn hộ hay vị trí; hoặc (b) hai tọa độ chính xác nằm trong bán kính gộp. Cùng số mà có mâu thuẫn (khác xã, khác thôn, khác người được nêu, hai tọa độ chính xác xa hơn bán kính), hoặc không mâu thuẫn nhưng cũng không có bằng chứng dương, thì không tự gộp và gắn cờ "cùng số liên lạc nhưng khác hộ". Ngoại lệ duy nhất là tin cập nhật: tin không nêu khóa hộ nào, vị trí không mâu thuẫn (không có xã, hoặc cùng xã), và số đó đang có đúng một sự vụ còn mở; khi đó tin được gộp vì là tin cập nhật của cùng người báo. Nếu số đó có từ hai sự vụ còn mở trở lên thì không gộp và gắn cờ tới mọi sự vụ ứng viên để cán bộ trực chọn. Căn cứ: issue #13 mục 6.2 (tình nguyện viên và người thân thường dùng một số báo cho nhiều nhà) và mục 6.1 ("nếu không chắc thì để người chọn, hệ thống không tự ghép"). Cách hiểu này nằm trong danh sách chờ trưởng nhóm xác nhận.
- H: Ở AC-F09-03, "nhật ký có một bản ghi" đếm những gì, khi tin bị tách còn mở một sự vụ mới với nhiều lần chuyển trạng thái? → Đ: Là đúng một bản ghi quyết định "tách" do người thực hiện, nêu tin, sự vụ gốc, sự vụ mới và lý do. Mỗi lần chuyển trạng thái của sự vụ mới có bản ghi riêng theo I7 và không tính vào "một bản ghi" đó. "Lịch sử gộp được giữ" nghĩa là bản ghi gộp cũ vẫn nằm nguyên trong nhật ký chỉ ghi thêm và vẫn xem được ở chi tiết sự vụ gốc. Căn cứ: `docs/kien-truc/README.md` mục 6 (I7); ADR-0008.

## Kịch bản người dùng và kiểm thử (User Scenarios & Testing) *(bắt buộc)*

AC-F09-01 … AC-F09-04 là nguyên văn tiêu chí 1–4 của F09 ở `docs/FEATURES.md` mục 3. AC-F09-05 trở đi là kịch
bản bổ sung từ phạm vi GĐ0 và GĐ1 của danh mục, từ issue #13 mục 6.2 và từ các lỗi đã thấy khi đối chiếu mã.
Mọi tin ví dụ là dữ liệu tổng hợp.

### User Story 1 — Gộp các tin về cùng một hộ thành một sự vụ [GĐ0] (Ưu tiên story: Cao)

**Vai trò người dùng**: người dân và người thân báo hộ (gửi tin); cán bộ trực bàn xã (`truc_xa`) xem sự vụ đã
gộp và lý do gộp

Ba người thân ở Sài Gòn, Hà Nội và Đà Nẵng cùng nhắn về nhà bà ngoại ở thôn Mỹ Xuân, mỗi người một kênh; có
người viết không dấu và dùng tên huyện cũ. Cán bộ trực chỉ thấy một sự vụ "đã gộp 3 tin" có lý do gộp đọc được;
số người và nhóm dễ tổn thương là phần hợp của cả ba tin.

**Vì sao ưu tiên này**: gộp trùng là một trong năm thứ không bao giờ cắt khỏi GĐ0 (`docs/FEATURES.md` mục 2).
Không gộp thì đội chạy hai lần đúng lúc thiếu đội nhất.

**Kiểm thử độc lập**: đưa ba tin vào lõi điều phối, đọc sự vụ, danh sách tin gốc và nhật ký; không cần giao
diện.

**Kịch bản chấp nhận**:

1. **AC-F09-01** (tiêu chí 1 của danh mục) — **Given** ba người thân dùng ba số khác nhau báo cùng một hộ trong 2 giờ, **When** gộp,
   **Then** hệ thống tạo một sự vụ gồm ba tin gốc.
2. **AC-F09-05** — **Given** tin có dấu "Cứu với nước lên tới mái rồi, nhà ở thôn Mỹ Xuân xã Hòa Thịnh huyện Tây
   Hòa Phú Yên, có bà 85 tuổi nằm liệt" và 20 phút sau tin không dấu dùng tên huyện, tỉnh trước ngày 1/7/2025
   "Nha ba ngoai em o thon My Xuan, Hoa Thinh, Tay Hoa dang ket tren mai, ba 85 tuoi liet. Em o Sai Gon ko lien
   lac dc", **When** gộp, **Then** tin thứ hai vào cùng sự vụ với tin đầu và lý do gộp nêu khóa hộ chung "thôn
   Mỹ Xuân".
3. **AC-F09-06** — **Given** sự vụ đã bị cán bộ trực bác bỏ (`REJECTED`), **When** một tin mới cùng hộ, không nói
   "đã an toàn", được gộp vào, **Then** sự vụ chuyển `REJECTED → TRIAGED` qua máy trạng thái với đúng một bản ghi
   chuyển trạng thái, và nhật ký có một bản ghi gộp nêu tin, điểm và lý do.
4. **AC-F09-07** — **Given** sự vụ đang P1 do hệ thống xếp (luật tính mạng đã kích hoạt) có người già nằm liệt,
   **When** gộp vào một tin không dấu cùng hộ "nuoc dang rut roi nhung van con ket tren mai", **Then** sự vụ vẫn
   P1 cho tới khi một người đổi mức có lý do; nhóm dễ tổn thương và loại nguy hiểm của sự vụ chỉ được thêm, không
   bị xóa khi gộp, và số người lấy giá trị lớn hơn.

---

### User Story 2 — Không gộp nhầm hai hộ khác nhau [GĐ0] (Ưu tiên story: Cao)

**Vai trò người dùng**: cán bộ trực bàn xã (`truc_xa`); gián tiếp người chỉ huy (`chi_huy`) và đội cứu hộ, vì
gộp nhầm làm một hộ không bao giờ được điều đội

Hai hộ cạnh nhau ở thôn Mỹ Xuân cùng bị ngập, và người thân của mỗi hộ viết những câu gần như giống nhau ("nước
lên tới nóc rồi, 4 người"). Hệ thống phải giữ hai sự vụ riêng; nếu nghi là trùng thì gắn cờ cho người xem chứ
không tự gộp.

**Vì sao ưu tiên này**: phiên đối chiếu độc lập ngày 10/12 đã tái hiện lỗi gộp nhầm "Nhà ông T." với "Nhà anh
K." cùng thôn, và hai tin ở hai thôn khác nhau của cùng xã. Báo cáo mục 9.7 xếp gộp nhầm hai hộ là rủi ro "một
hộ biến mất khỏi hàng đợi", nên precision gộp được ưu tiên hơn recall.

**Kiểm thử độc lập**: chấm từng cặp tin bằng bộ gộp; phát lại S1 bằng bộ quy tắc và đọc chỉ số gộp theo cặp.

**Kịch bản chấp nhận**:

1. **AC-F09-02** (tiêu chí 2 của danh mục) — **Given** hai hộ khác nhau cùng thôn, **When** gộp, **Then** không gộp; trên tập có nhãn của
   GĐ1, precision gộp ≥ 0,95 và recall gộp ≥ 0,80 [Mục tiêu].
2. **AC-F09-08** — **Given** tin "Nhà ông T. ở thôn Mỹ Xuân, Hòa Thịnh nước lên tới nóc rồi, có 4 người" và 30
   phút sau, từ một số khác, tin "Nhà anh K. thôn Mỹ Xuân Hòa Thịnh nước lên tới nóc rồi, 4 người", **When** gộp,
   **Then** hai tin thành hai sự vụ riêng, không có bản ghi gộp nào, và sự vụ sau mang cờ "có thể trùng" trỏ tới
   sự vụ trước với lý do nêu hai người khác nhau (ông T., anh K.).
3. **AC-F09-09** — **Given** hai tin cùng xã Hòa Thịnh nhưng nêu hai thôn khác tên (thôn Phú Thứ và thôn Phước
   Mỹ), cùng số người và câu chữ gần giống nhau, **When** gộp, **Then** hai tin thành hai sự vụ riêng và không gắn
   cờ "có thể trùng" (hai thôn khác tên là hai nơi); còn tin viết "thon My Xuan, Hoa Thinh" và tin viết "thôn Mỹ
   Xuân xã Hòa Thịnh" vẫn được coi là cùng thôn.
4. **AC-F09-24** — **Given** hai số khác nhau gửi hai tin giống hệt chữ mà chữ đó do máy hay nút bấm viết ("Mắc kẹt,
   không ra được" từ nút của biểu mẫu, "[Tin thoại không tải được]" từ kênh nhắn tin), hoặc cùng một câu tự viết với
   hai thôn khác nhau ở ô địa chỉ, **When** gộp, **Then** hai tin thành hai sự vụ riêng; một số báo hai nhà ở hai
   thôn qua ô địa chỉ thì có thêm cờ "có thể trùng".
5. **AC-F09-25** — **Given** hai số khác nhau báo hai nhà trong cùng một thôn (hoặc cùng gần một cái chợ), nhà nào
   cũng có người già, nhưng kể hai chuyện khác nhau, **When** gộp, **Then** hai tin thành hai sự vụ riêng kèm cờ "có
   thể trùng"; chưa rõ hai tin cùng nơi mà chỉ chung "gần cầu" hay "mẹ con" cũng vậy; còn hai người kể về cùng một
   người trong thôn đó ("mẹ già nằm một chỗ") thì vẫn gộp. Cặp chỉ chung xã và cùng có trẻ em hay người già thì không gắn cờ.
6. **AC-F09-26** — **Given** hai tin cùng thôn hay cùng đường, câu chữ gần như nhau, **When** hai tin nêu hai số nhà (hẻm,
   lô, phòng) khác nhau hoặc hai người khác nhau, kể cả tên trùng từ thường ("ông Ba", "anh Minh") và chữ thường ("ông tư"),
   **Then** hai tin thành hai sự vụ kèm cờ có lý do "khác số nhà" hay "khác người được nêu", không ghi tên người; một số điện
   thoại báo nhà số 6 rồi nhà số 14 cũng vậy; còn tin nói rõ là sửa địa chỉ thì vẫn cập nhật sự vụ cũ. Hai số khác nhau chỉ
   chung thôn và cùng tả cảnh ngập thì gắn cờ, dù câu chữ giống nhau tới đâu.
7. **AC-F09-10** — **Given** phát lại toàn bộ kịch bản S1 (tập phát triển, nhãn chưa rà) bằng bộ quy tắc, **When**
   đo gộp theo cặp, **Then** precision gộp không thấp hơn 0,958 (mức đo trước khi sửa), bốn tin "giống nhưng
   không được gộp" S1-0053, S1-0064, S1-0072, S1-0074 không bị gộp vào sự vụ của hộ khác, và số sự vụ mang cờ "có
   thể trùng" không quá 15% số sự vụ [Mục tiêu].

---

### User Story 3 — Cùng một số liên lạc chưa chắc là cùng một hộ [GĐ0] (Ưu tiên story: Cao)

**Vai trò người dùng**: tình nguyện viên hoặc người thân dùng một số điện thoại báo cho nhiều nhà; cán bộ trực
bàn xã (`truc_xa`)

Một tình nguyện viên dùng điện thoại của mình nhắn lần lượt cho ba hộ trong xóm. Hệ thống không được coi mọi tin
từ số đó là một hộ. Nhưng khi chính nạn nhân nhắn thêm "nước lên tới cổ rồi" mà không ghi địa chỉ, tin đó phải
vào đúng sự vụ của họ.

**Vì sao ưu tiên này**: issue #13 mục 6.2 và mục 10 giao riêng cho F09 luật "chỉ tự gộp khi trùng số điện thoại
và cùng hộ hoặc vị trí gần". Mã hiện tại coi cùng số là gộp chắc chắn, nên ba hộ của một tình nguyện viên bị nhập
làm một.

**Kiểm thử độc lập**: chấm các tin của cùng một số liên lạc khi số đó có một, rồi hai sự vụ đang mở; không cần
giao diện.

**Kịch bản chấp nhận**:

1. **AC-F09-11** — **Given** một số liên lạc đã báo "nhà bà H. thôn Mỹ Xuân, Hòa Thịnh" và 40 phút sau chính số đó
   báo "nhà ông T. thôn Phước Mỹ, Hòa Thịnh có 3 người kẹt", **When** gộp, **Then** tin sau không được tự gộp: hệ
   thống tạo sự vụ mới mang cờ "có thể trùng" với lý do "cùng số liên lạc nhưng khác hộ". Cũng vậy khi tin trước
   chỉ nêu "nhà bà H., Hòa Thịnh" và tin sau của cùng số chỉ nêu "thôn Phước Mỹ, Hòa Thịnh có 3 người kẹt": không
   mâu thuẫn nhưng không chung khóa hộ nào, nên không có bằng chứng là cùng hộ.
2. **AC-F09-12** — **Given** một số liên lạc đang có đúng một sự vụ còn mở, **When** chính số đó gửi tin cập nhật
   không nêu vị trí "nuoc len toi co roi, cuu voi", **Then** tin được gộp vào sự vụ đó với lý do "cùng số liên
   lạc, tin cập nhật".
3. **AC-F09-13** — **Given** một số liên lạc đang có hai sự vụ còn mở ở hai hộ khác nhau, **When** chính số đó gửi
   tin không nêu vị trí hay khóa hộ "nuoc len nua roi ko ai toi", **Then** tin không được tự gộp vào sự vụ nào; sự
   vụ mới mang cờ "có thể trùng" trỏ tới cả hai sự vụ để cán bộ trực chọn.

---

### User Story 4 — Cặp ở vùng biên: không tự gộp, gắn cờ cho cán bộ trực [GĐ0] (Ưu tiên story: Cao)

**Vai trò người dùng**: cán bộ trực bàn xã (`truc_xa`)

Khi hệ thống không chắc hai tin có cùng một hộ hay không, nó để hai sự vụ riêng và gắn cờ "có thể trùng" hai
chiều kèm điểm và lý do. Cán bộ trực gọi lại để xác minh, hoặc gộp tay (GĐ1).

**Vì sao ưu tiên này**: đây là tiêu chí 4 của danh mục và là cơ chế chung cho story 2 và 3. Mọi trường hợp "nghi
trùng nhưng có dấu hiệu khác hộ" đều đi vào cờ thay vì tự gộp.

**Kiểm thử độc lập**: đặt chế độ OFFLINE, đưa vào một cặp có điểm nằm trong vùng biên, đọc hai sự vụ, cờ và nhật
ký; mở bàn trực để thấy nhãn.

**Kịch bản chấp nhận**:

1. **AC-F09-04** (tiêu chí 4 của danh mục) — **Given** chế độ OFFLINE và một cặp ở vùng biên, **When** xử lý, **Then** không gộp và gắn cờ
   "có thể trùng" cho cán bộ trực.
2. **AC-F09-14** — **Given** sự vụ mang cờ "có thể trùng", **When** cán bộ trực xem hàng đợi và mở chi tiết,
   **Then** thấy nhãn "có thể trùng" kèm mã phiếu của sự vụ kia, điểm và lý do; cờ không đổi mức ưu tiên, trạng
   thái hay đội được giao của sự vụ nào, và mỗi cờ có đúng một bản ghi nhật ký.

---

### User Story 5 — Tách một tin khỏi cụm [GĐ0] (Ưu tiên story: Cao)

**Vai trò người dùng**: cán bộ trực bàn xã (`truc_xa`), người chỉ huy (`chi_huy`); gián tiếp người báo tin bị
tách (nhận mã phiếu mới)

Khi gọi lại, cán bộ trực phát hiện một tin trong cụm thật ra là của hộ bên cạnh. Họ bấm "Tách khỏi sự vụ" và ghi
lý do. Tin đó thành sự vụ mới, có mã phiếu mới và được xếp mức riêng; sự vụ gốc giữ nguyên mức P1 nếu đang là P1.

**Vì sao ưu tiên này**: quy tắc nào cũng có lúc gộp nhầm. Nút tách cụm là biện pháp giảm rủi ro "gộp nhầm hai
hộ" ở báo cáo mục 9.7, và theo issue #13 mục 3 đây là việc của cán bộ trực xã ngay từ GĐ0.

**Kiểm thử độc lập**: gộp hai tin, gọi lệnh tách bằng danh tính cán bộ trực, đọc hai sự vụ, hộp thư đi và nhật
ký; thử lại bằng danh tính đội trưởng.

**Kịch bản chấp nhận**:

1. **AC-F09-03** (tiêu chí 3 của danh mục) — **Given** cán bộ trực bấm "Tách cụm" một tin, **When** xác nhận, **Then** tin sang sự vụ mới,
   lịch sử gộp được giữ và nhật ký có một bản ghi.
2. **AC-F09-15** — **Given** sự vụ P1 gồm hai tin, trong đó tin mang dấu hiệu nguy hiểm tính mạng là tin bị tách,
   **When** cán bộ trực tách tin đó kèm lý do, **Then** sự vụ gốc vẫn giữ P1 cho tới khi một người đổi mức có lý
   do; sự vụ mới được xếp mức riêng theo luật và có mã phiếu mới; người báo tin bị tách (nếu có liên lạc) nhận
   tin "đã nhận yêu cầu" theo mẫu đã duyệt với mã mới.
3. **AC-F09-16** — **Given** tin X đã bị tách khỏi sự vụ A, **When** một tin mới đến chỉ giống X (cùng khóa hộ của
   X), **Then** tin mới được gộp vào sự vụ mới của X chứ không vào A, và A với sự vụ của X không bị gắn cờ "có thể
   trùng" với nhau nữa.
4. **AC-F09-17** — **Given** người dùng vai trò đội trưởng (`doi_truong`) hoặc yêu cầu không có danh tính, **When**
   gửi lệnh tách cụm, **Then** bị từ chối và không có gì thay đổi; lệnh tách thiếu lý do, lệnh tách tin khỏi sự vụ
   chỉ có một tin, và lệnh tách lặp lại cùng một tin cũng bị từ chối.

---

### User Story 6 — Gộp tay hai sự vụ [GĐ1] (Ưu tiên story: Trung bình)

**Vai trò người dùng**: cán bộ trực bàn xã (`truc_xa`), người chỉ huy (`chi_huy`)

Sau khi gọi lại, cán bộ trực xác nhận hai sự vụ mang cờ "có thể trùng" là một hộ. Họ bấm "Gộp vào sự vụ này" và
ghi lý do; các tin dồn về một sự vụ, mã phiếu cũ vẫn tra cứu được.

**Vì sao ưu tiên này**: hoàn thiện vòng "gộp và tách đảo ngược được" của danh mục. Ở GĐ0, cờ "có thể trùng" đã
giữ an toàn (không gộp khi nghi ngờ), nên gộp tay chủ yếu giảm việc chạy trùng của đội.

**Kiểm thử độc lập**: tạo hai sự vụ có cờ, gọi lệnh gộp tay, đọc sự vụ giữ lại, sự vụ bị gộp, tra cứu mã phiếu cũ
và nhật ký; tách lại để thấy đảo ngược được.

**Kịch bản chấp nhận**:

1. **AC-F09-18** — **Given** hai sự vụ đang chờ điều động, một sự vụ mang cờ "có thể trùng" trỏ tới sự vụ kia,
   **When** cán bộ trực chọn "Gộp vào sự vụ này" kèm lý do, **Then** các tin của sự vụ bị gộp chuyển sang sự vụ
   giữ lại; mức của sự vụ giữ lại không thấp hơn mức cao nhất của hai sự vụ; sự vụ bị gộp được chính người đó đóng
   qua máy trạng thái với lý do "đã gộp vào" kèm mã phiếu giữ lại; tra cứu mã phiếu cũ trả trạng thái của sự vụ
   giữ lại; nhật ký có một bản ghi gộp tay; và lệnh tách đảo ngược được lần gộp này.

---

### User Story 7 — Đo chất lượng gộp trên kịch bản giữ riêng [GĐ1] (Ưu tiên story: Cao)

**Vai trò người dùng**: người đánh giá và người gán nhãn (nội bộ); người chỉ huy và giám khảo đọc số đo

Đội đo precision và recall gộp trên một kịch bản chưa từng dùng để chỉnh luật, có nhãn cụm do hai người rà, rồi
so với hai cách làm cơ sở. Số nào chưa đo trên kịch bản này thì vẫn là mục tiêu.

**Vì sao ưu tiên này**: theo AG8 và báo cáo mục 8.2, số trên S1 không được trình bày như kết quả. Chung kết cần
số đo thật để bảo vệ luận điểm "gộp trùng có kiểm chứng".

**Kiểm thử độc lập**: chạy đánh giá trên kịch bản giữ riêng và đọc báo cáo; chạy bộ cặp có dấu và không dấu.

**Kịch bản chấp nhận**:

1. **AC-F09-19** — **Given** kịch bản giữ riêng (không dùng để chỉnh luật) có nhãn cụm do hai người rà độc lập và
   hệ số đồng thuận được báo cáo, **When** chạy đánh giá, **Then** báo cáo có precision, recall, F1 gộp theo cặp,
   tỉ lệ giảm hàng đợi (số tin trên số sự vụ), số cờ "có thể trùng", và so với hai cách làm cơ sở "không gộp" và
   "chỉ gộp khi trùng số"; số đo ghi nhãn đã đo kèm nguồn, còn ngưỡng ≥ 0,95 và ≥ 0,80 giữ nhãn [Mục tiêu] tới
   khi đạt.
2. **AC-F09-20** — **Given** 20 cặp tin, mỗi tin có hai bản có dấu và không dấu (kèm teencode như "ko", "dc",
   "j"), **When** gộp, **Then** quyết định gộp, cờ và điểm của bản không dấu giống hệt bản có dấu [Mục tiêu].

---

### User Story 8 — So khớp theo nghĩa và phân xử cặp vùng biên [GĐ1] (Ưu tiên story: Trung bình)

**Vai trò người dùng**: cán bộ trực bàn xã (`truc_xa`); người đánh giá

Hai người thân mô tả cùng một nhà bằng chữ khác nhau ("ngập tới nóc" và "nước ngập hết mái"). So khớp theo nghĩa
chạy ngay trên máy của xã giúp không bỏ sót cặp này. Khi có mạng, mô hình ngôn ngữ đọc cặp ở vùng biên và chỉ được
gộp khi trích được chứng cứ từ cả hai tin.

**Vì sao ưu tiên này**: recall 0,59 trên S1 thấp hơn nhiều so với mục tiêu 0,80; nhưng nâng recall không được đánh
đổi precision, nên phần này đi sau story 2 và story 7.

**Kiểm thử độc lập**: chạy bộ gộp với bộ so khớp theo nghĩa giả lập, và với bộ phân xử giả lập trả kết luận đúng,
sai cấu trúc, hoặc không trả lời.

**Kịch bản chấp nhận**:

1. **AC-F09-21** — **Given** hai tin cùng hộ viết khác chữ ("nước ngập tới nóc rồi" và "ngập hết mái, cả nhà leo
   lên nóc"), không chung khóa hộ nào ngoài xã, **When** so khớp theo nghĩa chạy cục bộ, **Then** cặp đạt ít nhất
   vùng biên (được gắn cờ hoặc được gộp), không bị bỏ qua; trên kịch bản giữ riêng, recall gộp cao hơn khi chỉ so
   từ ngữ [Mục tiêu].
2. **AC-F09-22** — **Given** một cặp ở vùng biên không có mâu thuẫn chặn cứng, ở chế độ ONLINE, **When** mô hình
   ngôn ngữ phân xử, **Then** đầu ra phải đúng cấu trúc và trích nguyên văn đoạn chứng cứ từ cả hai tin; kết luận
   "cùng hộ" hợp lệ chỉ được ghi vào lý do của cờ "có thể trùng" như một gợi ý, người trực quyết gộp hay không, và
   nhật ký không có bản ghi gộp nào mang tác nhân mô hình (Vai A quyết ngày 23/12/2026, F09 research Q2); đầu ra sai
   cấu trúc, trích dẫn không có trong tin, kết luận "không chắc" hoặc quá thời hạn thì giữ cờ "có thể trùng" kèm lý
   do; ở OFFLINE không gọi mô hình.
3. **AC-F09-23** — **Given** 2.000 sự vụ đang mở ở nhiều xã, **When** một tin mới đến, **Then** bộ gộp chỉ so với
   sự vụ cùng khối (cùng xã hoặc trong bán kính, trong cửa sổ thời gian; riêng cùng số liên lạc thì so mọi sự vụ
   đang mở của số đó) và trả kết quả trong ≤ 50 ms [Mục tiêu].

---

### Trường hợp biên (Edge Cases)

- Tin không dấu, teencode ("ko", "dc", "nha ba ngoai"), tên huyện hoặc tỉnh trước ngày 1/7/2025 ("Tay Hoa, Phu
  Yen"): so khớp dùng chữ đã bỏ dấu và khóa hộ không phụ thuộc chữ hoa, không phạt người viết không dấu
  (AC-F09-05, AC-F09-20).
- Tin chỉ có "thôn 3" mà không có xã (S1-0064, S1-0074): nhiều xã có thôn 3, nên tin không được tự gộp vào sự vụ
  "thôn 3" của một xã cụ thể; nếu điểm vào vùng biên thì được gắn cờ. Từ 24/12 đây là một luật trong mã, không còn
  nhờ điểm tình cờ thấp hơn ngưỡng.
- Một tin nói về hai hộ (S1-0020: nhà người báo và nhà bác bên cạnh): GĐ0 giữ một sự vụ. Cán bộ trực nhập tin thứ
  hai cho hộ bên cạnh qua biểu mẫu; tin đó không bị gộp ngược vì nêu người khác. Tách một tin thành nhiều sự vụ
  nằm ngoài phạm vi.
- Tin chia sẻ lại một bài cũ ("share mạnh"): được gộp vào sự vụ cùng sự việc nếu khớp, nhưng giữ dấu "chia sẻ
  lại" để F10 không tính là nguồn độc lập.
- Tin mới không nói đã an toàn gộp vào sự vụ `REJECTED` hoặc `STALE`: sự vụ được mở lại (I6). Sự vụ `RESOLVED`
  không còn là ứng viên gộp, nên tin mới về hộ đã được cứu tạo sự vụ mới.
- Tách một tin khỏi sự vụ đang trong quá trình điều động (`PROPOSED`, `ASSIGNED`, `EN_ROUTE`, `BLOCKED`,
  `ESCALATED`): sự vụ gốc giữ trạng thái, đội và vị trí; bàn trực được báo "vị trí sự vụ gốc giữ nguyên vì đang
  điều động"; sự vụ mới vào hàng đợi như một tin mới.
- Hai cán bộ trực cùng tách một tin: lệnh thứ hai bị từ chối vì tin không còn ở sự vụ đó, và không có tin "đã nhận
  yêu cầu" thứ hai.
- Tin báo cả nhóm hộ (danh sách sơ tán, "khoảng 20 hộ") và tin của một hộ: bị trừ điểm, không gộp vào nhau.
- Số người lệch nhiều (2 người và 9 người): bị trừ điểm.
- Tin từ một số khác đến sau cửa sổ gộp (24 giờ) nhưng trong cửa sổ cờ (7 ngày): không bao giờ tự gộp, chỉ gắn cờ kèm
  khoảng cách thời gian, để người trực nhận ra bài cũ đăng lại. Sau cửa sổ cờ: không so với sự vụ cũ.
- Khởi động lại tiến trình: khi dùng kho trong bộ nhớ, hồ sơ so khớp và cờ bị mất; khi dùng kho lưu bền, cờ được giữ và
  hồ sơ so khớp được dựng lại từ các tin.
- GĐ1, mất mạng giữa lúc phân xử cặp biên hoặc mô hình trả sai cấu trúc: giữ cờ, không gộp, không chặn tin.

## Yêu cầu (Requirements) *(bắt buộc)*

### Yêu cầu chức năng (Functional Requirements)

- **FR-001**: Hệ thống PHẢI gộp tin mới vào sự vụ đang mở khi điểm gộp đạt ngưỡng gộp và không có mâu thuẫn khóa
  hộ, và PHẢI giữ tin gốc trong danh sách tin của sự vụ (AC-F09-01, AC-F09-05).
- **FR-002**: Điểm gộp PHẢI tính từ tín hiệu không phụ thuộc văn phong hay dấu: vị trí (cùng xã; khoảng cách khi
  cả hai có tọa độ chính xác), khóa hộ có loại (thôn, số nhà, người được nêu, mốc gần nhà, tuổi, quan hệ), độ giống văn
  bản đã bỏ dấu, số người, nhóm dễ tổn thương. Trọng số và ngưỡng PHẢI công khai, đặt tay ở GĐ0 (AC-F09-05,
  AC-F09-20). Độ giống văn bản chỉ tính lời của người gửi, không tính nhãn máy ghi và câu do nút bấm viết; khóa hộ
  đọc cả ô địa chỉ của biểu mẫu. Đủ điểm mà không có khóa nào hẹp hơn thôn hay mốc thì phải có thêm điều riêng của hộ mới
  gộp, không thì gắn cờ; độ giống văn bản tự nó không đủ (AC-F09-24, AC-F09-25, AC-F09-26).
- **FR-003**: Hệ thống KHÔNG ĐƯỢC gộp hai tin thuộc hai xã khác nhau đã giải được, hai tin có tọa độ chính xác xa
  hơn bán kính gộp, hoặc hai tin nêu hai thôn khác nhau. Tên thôn viết dài ngắn khác nhau nhưng trùng phần đầu
  được coi là cùng thôn (AC-F09-09). Câu trả lời điểm danh mang sẵn mã hộ: KHÔNG ĐƯỢC gộp vào sự vụ chỉ có câu trả lời
  của hộ khác, dù hai câu giống hệt nhau (`backend/tests/test_checkin_replies.py`).
- **FR-004**: Khi hai tin nêu hai người khác nhau trong cùng thôn (ví dụ "ông T." và "anh K."), hoặc hai số nhà khác nhau, hệ
  thống KHÔNG ĐƯỢC tự gộp; cặp được đưa về vùng biên (AC-F09-02, AC-F09-08, AC-F09-26). Hai tên ở cùng một số nhà không phải
  mâu thuẫn.
- **FR-005**: Số liên lạc chung KHÔNG ĐƯỢC tự nó là lý do gộp. Tin cùng số chỉ được tự gộp khi chung khóa hộ mà
  không mâu thuẫn hộ hay vị trí, hoặc khi hai tọa độ chính xác nằm trong bán kính gộp (issue #13 mục 6.2). Ngoại lệ:
  tin cập nhật không nêu khóa hộ, vị trí không mâu thuẫn, được gộp khi số đó có đúng một sự vụ còn mở. Các trường
  hợp còn lại được gắn cờ "cùng số liên lạc nhưng khác hộ" (AC-F09-11, AC-F09-12, AC-F09-13).
- **FR-006**: Cặp ở vùng biên KHÔNG ĐƯỢC tự gộp bằng quy tắc ở mọi chế độ, và không được gộp bằng bất kỳ cách nào ở
  OFFLINE. Hệ thống PHẢI để sự vụ riêng và gắn cờ "có thể trùng" hai chiều, kèm điểm, lý do và mã phiếu của sự vụ
  kia (AC-F09-04, AC-F09-14).
- **FR-007**: Cờ "có thể trùng" KHÔNG ĐƯỢC đổi mức ưu tiên, trạng thái hay đội được giao của sự vụ nào; mỗi cờ sinh
  đúng một bản ghi nhật ký (AC-F09-14).
- **FR-008**: Mỗi lần tự gộp PHẢI sinh đúng một bản ghi gộp nêu tin, sự vụ, điểm và lý do (AC-F09-06). Từ GĐ1, bản
  ghi PHẢI nêu thêm các trường bị tin mới làm đổi (AC-F09-06). Gộp tự động chỉ do quy tắc; mô hình ngôn ngữ không
  bao giờ gộp (AC-F09-22).
- **FR-009**: Gộp KHÔNG ĐƯỢC làm mất tín hiệu an toàn: nhóm dễ tổn thương và loại nguy hiểm chỉ được thêm; số người
  lấy giá trị lớn hơn; vị trí lấy bản chính xác hơn; mức P1 không bị hạ vì gộp (AC-F09-07).
- **FR-010**: Gộp một tin không nói "đã an toàn" vào sự vụ `REJECTED` hoặc `STALE` PHẢI mở lại sự vụ sang `TRIAGED`
  qua máy trạng thái (I6) (AC-F09-06).
- **FR-011**: Tin gốc PHẢI được lưu tách khỏi sự vụ; tại mỗi thời điểm, mỗi tin thuộc đúng một sự vụ (AC-F09-03).
- **FR-012**: Cán bộ trực và người chỉ huy PHẢI tách được một tin khỏi sự vụ có từ hai tin trở lên, bắt buộc ghi lý
  do. Tin bị tách mở sự vụ mới qua máy trạng thái như một tin mới và có mã phiếu mới. Hệ thống sinh đúng một bản
  ghi tách và giữ nguyên bản ghi gộp cũ (AC-F09-03, AC-F09-17).
- **FR-013**: Sau khi tách, sự vụ gốc được tính lại từ các tin còn lại nhưng KHÔNG ĐƯỢC tự hạ P1. Sự vụ gốc đang
  trong quá trình điều động giữ nguyên vị trí, và bàn trực được báo (AC-F09-15).
- **FR-014**: Sau khi tách, hồ sơ so khớp của sự vụ gốc KHÔNG ĐƯỢC còn đặc điểm riêng của tin đã tách, và cặp đã tách
  không bị gắn cờ "có thể trùng" lại (AC-F09-16).
- **FR-015**: Người báo tin bị tách PHẢI nhận mã phiếu mới bằng mẫu tin đã duyệt, qua luật chính sách về tin gửi
  người dân (AC-F09-15).
- **FR-016**: Lệnh tách và lệnh gộp tay chỉ được nhận từ người có vai trò cán bộ trực hoặc người chỉ huy. Yêu cầu
  không danh tính, vai trò khác, thiếu lý do hoặc lặp lại PHẢI bị từ chối mà không đổi gì (AC-F09-17).
- **FR-017**: (GĐ1) Cán bộ trực và người chỉ huy PHẢI gộp tay được hai sự vụ: giữ mức cao nhất, đóng sự vụ bị gộp
  qua máy trạng thái do chính người đó, mã phiếu cũ vẫn tra cứu được, và tách lại được (AC-F09-18).
- **FR-018**: (GĐ1) Hệ thống PHẢI báo cáo chất lượng gộp trên kịch bản giữ riêng, so với hai cách làm cơ sở, và kiểm
  tính công bằng giữa tin có dấu và không dấu (AC-F09-19, AC-F09-20).
- **FR-019**: (GĐ1) So khớp theo nghĩa PHẢI chạy cục bộ, có bộ đệm và tắt được; khi vắng thì quay về so từ ngữ mà
  không chặn tin (AC-F09-21).
- **FR-020**: (GĐ1) Phân xử cặp vùng biên bằng mô hình ngôn ngữ chỉ chạy ở ONLINE và DEGRADED. Đầu ra phải qua kiểm
  cấu trúc và kiểm trích dẫn; kết luận chỉ là gợi ý ghi vào lý do cờ, mô hình không bao giờ gộp; cặp bị chặn cứng
  không được gửi tới mô hình; lỗi thì giữ cờ (AC-F09-22).
- **FR-021**: (GĐ1) Bộ gộp chỉ so tin mới với sự vụ cùng khối không gian và thời gian, trừ sự vụ cùng số liên lạc
  (AC-F09-23).
- **FR-022**: Gộp, gắn cờ và tách KHÔNG ĐƯỢC loại, bác bỏ hay đóng sự vụ có dấu hiệu nguy hiểm tính mạng; chỉ người
  mới đóng được sự vụ bị gộp tay (AC-F09-15, AC-F09-18).
- **FR-023**: (GĐ1) Bản ghi gộp và bản ghi cờ trong nhật ký chỉ giữ loại lý do (`cung_thon`, `gan_nhau`), không
  giữ tên thôn, mốc, tuổi hay số người, cũng không giữ mã băm của chúng (sửa 24/12/2026: tên thôn trong một xã chỉ vài
  chục nên mã băm dò lại được); lý do đọc được chỉ hiện trên bàn trực (AC-F09-06, AC-F09-14).

### Thực thể chính (Key Entities)

- **Tin gốc** (`RawMessage` và `ExtractedRequest` của nó): một lần nhắn của một người; giữ nguyên, không bao giờ bị
  sửa khi gộp hay tách; thuộc đúng một sự vụ tại một thời điểm.
- **Sự vụ** (`VerifiedIncident`, trong mã là `Incident`): một hộ hoặc một điểm nguy hiểm; gồm danh sách tin gốc,
  các trường tổng hợp (vị trí tốt nhất, số người lớn nhất, hợp nhóm dễ tổn thương và loại nguy hiểm), danh sách cờ
  "có thể trùng", và sự vụ gốc nếu sinh ra từ lệnh tách.
- **Cờ "có thể trùng"** (`DuplicateCandidate`, mới): liên kết hai chiều giữa hai sự vụ, gồm điểm, lý do, loại (vùng
  biên, khác người được nêu, cùng số nhưng khác hộ) và thời điểm.
- **Bản ghi gộp, cờ, tách, gộp tay** (`DecisionLogEntry`): quyết định của hệ thống hoặc của người, chỉ ghi thêm.
- **Kết luận phân xử** (`PairVerdict`, mới, GĐ1): đầu ra có kiểu của mô hình cho một cặp ở vùng biên.

## Hợp đồng dữ liệu vào/ra

| Hướng | Hợp đồng | Trường dùng tới | Validator ngữ nghĩa cần có |
|---|---|---|---|
| Vào | `RawMessage` | `msg_id`, `text` (đã che số điện thoại), `received_at`, `contact_ref` | Đã có: múi giờ bắt buộc; số điện thoại chỉ nằm ở kho dữ liệu cá nhân |
| Vào | `ExtractedRequest` | `report_id`, `contact_ref`, `location`, `received_at`, `people_count`, `vulnerable`, `hazards`, `water_trend`, `reporter_is_victim`, `says_already_safe`, `is_reshare`, `sender_kind`, `source` | Đã có (F07, F08): tọa độ ngoài địa bàn thì hỏi lại; không rõ vị trí thì `missing_fields` có `location` |
| Vào | `Location` | `commune_code`, `resolution`, `lat`, `lon`, `confidence` | Đã có (F01, F08) |
| Vào, ra | `VerifiedIncident` (`Incident`) | `report_ids`, `requests`, `location`, `people_count`, `vulnerable`, `hazards`, `water_trend`, `independent_sources`, `last_update_at`, `last_confirmed_at`, `state`, `ticket_code`, `triage` | `report_ids` không rỗng; một tin chỉ thuộc một sự vụ; lệnh tách không được để sự vụ rỗng |
| Ra | `DuplicateCandidate` (mới) | `incident_id`, `score`, `reasons`, `kind`, `flagged_at` | Mới: không trỏ tới chính sự vụ; điểm trong 0–1; lý do không rỗng; mỗi cặp chỉ một cờ |
| Ra | Trường mới của `Incident` (mới) | `possible_duplicates`, `split_from` | Mới: `split_from` khác chính nó và là sự vụ có thật |
| Ra | `DecisionLogEntry` | `action` là `MERGE`, `DEDUP_FLAG` (mới), `SPLIT` (mới), `MANUAL_MERGE` (mới, GĐ1); `actor_kind`, `actor_id`, `incident_id`, `payload` | Đã có: chuỗi băm. Mới: bản ghi tách có lý do và vai trò người tách |
| Ra | `CitizenMessage` | mẫu "đã nhận yêu cầu", `ticket_code` mới | Đã có: chỉ mẫu đã duyệt, có nhãn tin tự động |
| Ra | `ProposedAction` | `action` là `GUI_TIN_DAN` cho tin báo mã phiếu mới | Đã có (F18) |
| Vào (GĐ1) | `PairVerdict` (mới) | `same_household` (có, không, không chắc), `quotes_a`, `quotes_b`, `model_version`, `source` | Mới: trích dẫn phải là đoạn nguyên văn của từng tin; thiếu trích dẫn thì coi là "không chắc" |

## Trạng thái nghiệp vụ chạm tới

| Từ | Sang | Tác nhân được phép | Ghi chú |
|---|---|---|---|
| `RECEIVED` (tạo mới) | `NORMALISED` | hệ thống | Sự vụ mới từ tin không khớp sự vụ nào, hoặc từ tin bị tách |
| `NORMALISED` | `CLUSTERED` | hệ thống | Tin có vị trí dùng được |
| `NORMALISED` | `NEED_INFO` | hệ thống | Tin không có vị trí (ví dụ AC-F09-13) |
| `CLUSTERED` | `UNCONFIRMED` | hệ thống | Sự vụ mới, chưa xác minh |
| `NEED_INFO` | `NORMALISED` | hệ thống | Tin gộp vào bổ sung vị trí; đi tiếp `CLUSTERED`, `UNCONFIRMED` |
| `REJECTED` | `TRIAGED` | hệ thống | I6: tin mới cùng hộ không nói đã an toàn (AC-F09-06) |
| `STALE` | `TRIAGED` | hệ thống | Tin mới báo còn nguy hiểm |
| `TRIAGED` | `REVIEW` | người: `truc_xa`, `chi_huy` | GĐ1 gộp tay: đưa sự vụ bị gộp ra khỏi hàng chờ điều động (chờ chủ F01 xác nhận) |
| `REVIEW` | `REJECTED` | người: `truc_xa`, `chi_huy` | GĐ1 gộp tay: đóng sự vụ bị gộp với lý do "đã gộp vào"; mở lại được theo I6 |

Gộp tin vào sự vụ, gắn cờ và tách KHÔNG đổi trạng thái của sự vụ gốc. Mọi chuyển ở bảng trên đi qua hàm chuyển
trạng thái trung tâm và sinh đúng một bản ghi (I7).

## Bất biến liên quan

| Mã | Tính năng giữ bất biến thế nào | Kịch bản chứng minh |
|---|---|---|
| AG2 | Quyết định gộp, cờ và tách do quy tắc hoặc do người; mô hình ngôn ngữ chỉ gợi ý cho cặp vùng biên (GĐ1), không gộp, không đụng tới mức ưu tiên hay phân công | AC-F09-04, AC-F09-22 |
| I6 | Tin mới mâu thuẫn gộp vào sự vụ `REJECTED` mở lại sự vụ; chỉ người đóng được sự vụ bị gộp tay | AC-F09-06, AC-F09-18 |
| I7 | Mỗi chuyển trạng thái do gộp, tách, gộp tay sinh đúng một bản ghi; mỗi quyết định gộp, cờ, tách, gộp tay sinh đúng một bản ghi quyết định; chuỗi băm không đứt | AC-F09-03, AC-F09-06, AC-F09-14 |
| I3 | Gộp và tách không hạ P1 và không loại sự vụ có dấu hiệu tính mạng | AC-F09-07, AC-F09-15 |
| AG1 | Đầu ra phân xử của mô hình phải qua kiểm cấu trúc và kiểm trích dẫn trước khi dùng | AC-F09-22 |
| AG4 | Chỉ người hạ được P1, kể cả sau khi tin mang dấu hiệu tính mạng bị tách ra khỏi sự vụ | AC-F09-15 |
| AG5 | Sự vụ mới từ lệnh tách và sự vụ bị gộp tay đều đi qua máy trạng thái | AC-F09-03, AC-F09-18 |
| AG6 | Bộ gộp chỉ thấy số liên lạc đã băm; tin gửi đi phân xử ở đám mây phải đã che dữ liệu cá nhân | AC-F09-12, AC-F09-22 |
| AG7 | GĐ0 chạy hoàn toàn bằng quy tắc khi không có mạng; GĐ1 so khớp theo nghĩa chạy cục bộ; quyết định gộp mang nhãn nguồn | AC-F09-04, AC-F09-21 |
| AG8 | Số trên S1 là số của tập phát triển; ngưỡng precision, recall giữ nhãn mục tiêu tới khi đo trên kịch bản giữ riêng | AC-F09-10, AC-F09-19 |

## Vai trò của LLM

- **LLM làm**: không có ở GĐ0. Từ GĐ1, chỉ phân xử cặp ở vùng biên ở ONLINE và DEGRADED: đọc hai tin đã che dữ liệu
  cá nhân, trả kết luận có kiểu "cùng hộ", "không cùng hộ" hoặc "không chắc", kèm đoạn trích nguyên văn từ cả hai
  tin làm chứng cứ.
- **LLM không làm**: không quyết định mức ưu tiên, không phân công, không gộp cặp bị chặn cứng (khác xã, khác thôn,
  tọa độ chính xác xa nhau), không gộp tay hai sự vụ, không tách, không gửi tin, không đếm số tin hay số nguồn.
- **Khi LLM hỏng hoặc vắng**: đầu ra sai cấu trúc, trích dẫn không có trong tin, kết luận "không chắc", quá thời
  hạn, hoặc đang ở OFFLINE thì cặp giữ cờ "có thể trùng" như GĐ0; tin không bị chặn hay phải chờ.

## Hành động có hậu quả và người phê duyệt

| Hành động | Vai trò phê duyệt | Điểm dừng chờ duyệt | Mã luật chính sách | Bản ghi nhật ký |
|---|---|---|---|---|
| Tự gộp tin vào sự vụ (nội bộ, đảo ngược được bằng lệnh tách) | Không duyệt trước; cán bộ trực xem lý do và tách khi sai | Không: chỉ gộp khi đủ điểm và không mâu thuẫn; nghi ngờ thì gắn cờ | Không áp luật; không đổi mức hay trạng thái (trừ mở lại theo I6) | `MERGE`: tin, sự vụ, điểm, lý do |
| Gắn cờ "có thể trùng" | Không cần | Không | Không áp luật | `DEDUP_FLAG`: hai sự vụ, điểm, loại, lý do |
| Tách một tin khỏi sự vụ | `truc_xa` hoặc `chi_huy` tự thực hiện, bắt buộc lý do | Lệnh của người là điểm duyệt | Kiểm vai trò ở lõi; mức của sự vụ gốc không đổi (POL-001 vẫn chặn hệ thống hạ P1) | `SPLIT`: tin, sự vụ gốc, sự vụ mới, mã phiếu mới, lý do, vai trò |
| Gửi mã phiếu mới cho người báo tin bị tách | Mẫu tin "đã nhận yêu cầu" đã duyệt sẵn | Không thêm điểm dừng vì dùng mẫu đã duyệt | POL-002 | `OUTBOX` (F16) |
| Gộp tay hai sự vụ (GĐ1) | `truc_xa` hoặc `chi_huy`, bắt buộc lý do | Lệnh của người là điểm duyệt | POL-005 (hệ thống không tự đóng sự vụ; người đóng được) | `MANUAL_MERGE` và các bản ghi chuyển trạng thái của sự vụ bị gộp |
| Gửi cặp vùng biên cho mô hình đám mây phân xử (GĐ1) | Không cần người; chỉ ở ONLINE, sau khi che dữ liệu cá nhân | Không | POL-003 | Bản ghi phân xử: cặp, kết luận, phiên bản mô hình, nguồn |

## Hành vi theo chế độ vận hành

| Chế độ | Hành vi | Nhãn hiển thị |
|---|---|---|
| ONLINE | GĐ0: như OFFLINE. GĐ1: thêm so khớp theo nghĩa cục bộ; cặp vùng biên không bị chặn cứng được gửi phân xử (mô hình cục bộ trước; mô hình đám mây chỉ khi đã che dữ liệu cá nhân và POL-003 cho phép); lỗi thì giữ cờ | Lý do gộp mang `rules`, `live` hoặc `cached`; chip chế độ `ONLINE` |
| DEGRADED | GĐ0: như OFFLINE. GĐ1: chỉ phân xử bằng mô hình cục bộ nếu trả lời kịp thời hạn, không gọi đám mây; quá hạn thì giữ cờ | `rules` hoặc `live` (cục bộ); chip `DEGRADED` |
| OFFLINE | Quy tắc và độ giống văn bản (GĐ1 thêm so khớp theo nghĩa cục bộ có bộ đệm); cặp vùng biên không bao giờ được gộp, luôn gắn cờ "có thể trùng"; lệnh tách và gộp tay của người chạy bình thường | `rules` (hoặc `cached` cho vector đã tính sẵn); chip `OFFLINE` |

## Dữ liệu cá nhân

| Trường | Là dữ liệu cá nhân? | Nơi lưu | Ai được xem | Có đi ra ngoài hệ thống? |
|---|---|---|---|---|
| Số liên lạc | Có | Kho dữ liệu cá nhân; bộ gộp chỉ thấy khóa băm `contact_ref` | Bàn trực và đội được giao (số gốc) | Không |
| Văn bản tin (đã che số điện thoại) | Có (có thể chứa tên, địa chỉ, sức khỏe) | Kho tin gốc | Bàn trực xã | GĐ1: chỉ khi phân xử bằng mô hình đám mây ở ONLINE, sau khi che thêm và POL-003 cho phép; mặc định dùng mô hình cục bộ |
| Khóa hộ (tên thôn, chữ cái đầu tên "bà H.", tuổi, mốc gần nhà) | Có (định danh gián tiếp) | Bộ nhớ của bộ gộp; lý do gộp, lý do cờ | Bàn trực xã | Không. Từ 24/12/2026 nhật ký chỉ giữ loại lý do (FR-023) |
| Lý do tách hoặc gộp tay do người gõ | Có thể | Nhật ký quyết định | Bàn trực, người chỉ huy, kiểm toán | Không |
| Vector so khớp theo nghĩa (GĐ1) | Có (dẫn xuất từ văn bản) | Kho tin gốc | Không hiển thị | Không: tính cục bộ |

## Tiêu chí thành công (Success Criteria) *(bắt buộc)*

### Kết quả đo được (Measurable Outcomes)

- **SC-001**: Trên kịch bản giữ riêng có nhãn cụm, precision gộp theo cặp ≥ 0,95 [Mục tiêu]. Chưa đạt: S2 0,917, S4 0,556 [Đã đo: một lần, 02/01/2027, research.md R9; nhãn do AI gán, chưa có người thứ hai rà].
- **SC-002**: Trên cùng kịch bản, recall gộp theo cặp ≥ 0,80 [Mục tiêu]. Chưa đạt: S2 0,458, S4 0,077 [Đã đo: như SC-001]. Mức đo trên S1 trước khi sửa là 0,59
  [Đã đo: phát lại S1 bằng bộ quy tắc, phiên đối chiếu độc lập 10/12/2026, tập phát triển].
- **SC-003**: Sau các sửa đổi GĐ0, precision gộp trên S1 không thấp hơn 0,958 [Đã đo: cùng nguồn với SC-002] và
  bốn tin "giống nhưng không được gộp" của S1 không bị gộp nhầm [Mục tiêu].
- **SC-004**: Không sự vụ P1 nào bị hạ mức do gộp, tách hay gộp tay trong mọi kiểm thử và lần phát lại [Mục tiêu].
- **SC-005**: Mọi lần gộp, gắn cờ, tách và gộp tay có đúng một bản ghi quyết định, và chuỗi nhật ký vẫn hợp lệ sau
  thao tác [Mục tiêu].
- **SC-006**: Ở OFFLINE, không cặp vùng biên nào bị tự gộp [Mục tiêu].
- **SC-007**: Trên S1, số sự vụ mang cờ "có thể trùng" không quá 15% số sự vụ, để cờ không thành báo động thừa mà
  cán bộ trực bỏ qua [Mục tiêu].
- **SC-008**: Bộ gộp trả kết quả cho một tin trong ≤ 50 ms khi có 2.000 sự vụ đang mở [Mục tiêu].

## Phụ thuộc

- F07 — Trích xuất có kiểu: cung cấp `ExtractedRequest` (số người, nhóm dễ tổn thương, loại nguy hiểm, cờ "đã an
  toàn", cờ "chia sẻ lại").
- F08 — Chuẩn hóa vị trí: cung cấp mã xã mới, độ phân giải và độ tin cậy của vị trí; tên đơn vị cũ được đổi trước
  khi so khớp.
- F01 — Lõi miền: hợp đồng `Incident`, máy trạng thái, I6, I7. Cách đóng sự vụ bị gộp tay ở GĐ1 cần chủ F01 xác
  nhận.
- F02 — Nhật ký quyết định: bản ghi gộp, cờ, tách, gộp tay.
- F03 — Bộ điều phối tất định: bước gộp là một nút của luồng tiếp nhận (spec chính ở PR #7).
- F10 — Sổ bằng chứng và điểm tin cậy: dùng sự vụ đã gộp; việc đếm nguồn độc lập theo người quan sát gốc thuộc
  F10.
- F11 — Xếp ưu tiên: lỗi xếp lại mức tự hạ P1 do F01 sửa (hàm giữ sàn P1, `specs/001-domain-state-machine/`
  T022, T023) và F11 kiểm lại; F09 chỉ thêm kiểm thử hồi quy ở bước gộp.
- F12 — Bàn trực xã: hiện nhãn "có thể trùng", danh sách tin đã gộp, nút tách và nút gộp tay.
- F13 — Duyệt, sửa và ghi đè của con người: bản nháp `specs/013-human-review-override/` (User Story 8, kịch bản
  26 và 27 của F13) cũng mô tả lệnh tách và lệnh gộp ở GĐ1, với cách đóng sự vụ bị gộp khác F09 (trường "đã gộp vào",
  không chuyển trạng thái). Chỉ được có một lệnh tách và một lệnh gộp. Đề xuất: lệnh ở lõi và luật không gộp lại
  thuộc F09, vì tách cụm là tiêu chí 3 của F09 ở danh mục; F13 dùng lại lệnh đó cho thao tác "Tách và Gộp" của mình.
  Cách đóng sự vụ bị gộp chờ trưởng nhóm và chủ F01 chốt (xem Giả định).
- F16 — Phản hồi người dân: mẫu tin "đã nhận yêu cầu" cho mã phiếu mới (đang làm, chưa lên kho chung).
- F18 — Lá chắn chính sách: POL-001, POL-002, POL-003, POL-005.
- F24 — Bộ khung đánh giá: kịch bản giữ riêng S2 và người gán nhãn.
- F26 — Xác thực và phân quyền: danh tính và vai trò cho lệnh tách, gộp tay (spec chính ở PR #11).
- F27 — Đóng gói, triển khai và CI: kho lưu bền cho cờ và hồ sơ so khớp ở GĐ1.
- Spec do người khác giữ (chỉ tham chiếu, không đặc tả lại ở đây; theo #2): F03 — PR #7 (nhánh `spec/F03-supervisor-graph`); F26 — PR #11 (nhánh `spec/F26-auth-rbac`); F16 — spec do Tiến làm, chưa có trên GitHub.

## Ngoài phạm vi

- Đếm nguồn độc lập theo người quan sát gốc, nhãn "đồng loạt", thang xác minh và lịch sử số gửi (issue #13 mục
  6.2): thuộc F10, kể cả dòng đếm nguồn hiện nằm trong hàm hợp nhất của bộ gộp (xem Hiện trạng). F09 chỉ giữ nguyên
  thuộc tính của từng tin để F10 dùng và không sửa dòng đó.
- Sửa lỗi xếp lại mức tự hạ P1: thuộc F01 và F11 (F09 có kiểm thử hồi quy AC-F09-07).
- Gom các chấm sự vụ chồng nhau trên bản đồ (49 sự vụ trên 15 điểm): việc hiển thị của F12, không phải gộp sự vụ.
- Gắn sự vụ với sổ trạng thái hộ và hàng rà soát hộ im lặng (issue #13 mục 6.1, đang chờ quyết): nếu nhóm chốt,
  tính năng đó dùng lại khóa hộ của F09 với cùng nguyên tắc "không chắc thì để người chọn".
- Gộp ảnh trùng: F21 (GĐ1).
- Tách một tin nói về nhiều hộ thành nhiều sự vụ.
- Học ngưỡng và trọng số từ nhãn thí điểm: GĐ2+.
- Gợi ý địa chỉ và vị trí ứng viên cho cán bộ chọn: thuộc F08, đang làm ở một nhánh riêng (xem plan.md).

## Giả định (Assumptions)

- Mọi tin trong kiểm thử và kịch bản là dữ liệu tổng hợp; số điện thoại chỉ có dạng 0900000xxx.
- Nhãn cụm của S1 do trợ lý AI đề xuất, chưa có người rà (`CHUA_RA_SOAT`); S1 chỉ dùng làm tập phát triển và kiểm
  thử hồi quy.
- Băm số liên lạc ổn định giữa các cách viết số (có hay không có mã quốc gia, có dấu cách hay không).
- F08 trả mã xã cho phần lớn tin có tên xã; tin không có xã chỉ được so bằng khóa hộ, độ giống văn bản và số liên
  lạc.
- Ngưỡng gộp, ngưỡng gắn cờ, bán kính và cửa sổ thời gian là số đặt tay ở GĐ0, chưa hiệu chuẩn.
- Kho sự vụ ở GĐ0 nằm trong bộ nhớ; lưu bền và dựng lại hồ sơ so khớp sau khi khởi động lại thuộc GĐ1, cùng F03 và
  F27.
- Danh tính và vai trò ở GĐ0 là tài khoản demo do F26 cung cấp.
- Lệnh tách và gộp tay chỉ cài một lần, ở F09; F13 không cài lại. Nếu trưởng nhóm giao lệnh cho F13 thì User Story 5
  và 6 của F09 chỉ giữ phần bộ gộp (hồ sơ so khớp theo từng tin, luật không gộp lại, không gắn cờ lại).
- Phần chuẩn hóa và gợi ý vị trí của F08 đang làm ở một nhánh riêng, chưa vào nhánh chung; F09 không phụ thuộc phần
  đó ở GĐ0.

## Hiện trạng (đối chiếu mã ngày 10/12/2026, commit f79e2cc)

<!-- Đối chiếu bằng cách đọc mã và kiểm thử ở commit f79e2cc (backend/ và web/ của nhánh docs/speckit-specs giống
     hệt commit này). Không chạy bộ kiểm thử trong phiên đối chiếu (máy thiếu bộ nhớ); các lần chạy thử được nhắc
     tới là của phiên đối chiếu độc lập ngày 10/12/2026. -->

| AC-ID | Trạng thái | Bằng chứng (tệp:dòng, tên kiểm thử) | Việc còn lại |
|---|---|---|---|
| AC-F09-01 | Đạt | Cập nhật 25/12 (Claude, Minh chưa rà): `backend/tests/test_center_flow.py::test_three_relatives_three_phones_one_incident` | — |
| AC-F09-02 | Một phần | Cập nhật 24/12 (Claude, Minh chưa rà): hai hộ cùng thôn không tự gộp khi khác số nhà, khác người hay chỉ chung cảnh ngập: `backend/tests/test_household_pairs.py`; 42 xuống 3 trên 52 cặp phát triển, 14 xuống 0 trên 16 cặp viết sau (research.md R2d). Trên tập giữ riêng không đạt ngưỡng (research.md R9, 02/01/2027) | T055 |
| AC-F09-03 | Đạt | Mã và API xong (cập nhật 17/12): tin sang sự vụ mới có `split_from`, lịch sử gộp giữ nguyên, nhật ký một bản ghi `SPLIT`: `backend/tests/test_center_flow.py::test_split_moves_report_keeps_merge_history`; lời gọi API: `backend/tests/test_api.py` (T020, T024); Cập nhật 25/12 (Claude, Minh chưa rà): nút "Tách tin ra" trong menu thao tác, chọn tin và ghi lý do, trên máy chủ thật: `web/e2e/final-rehearsal.spec.ts`, bước "gop tay roi tach ra" | — |
| AC-F09-04 | Đạt | Cập nhật 25/12 (Claude, Minh chưa rà): máy chủ không gộp cặp ở vùng biên và gắn cờ hai chiều: `backend/tests/test_center_flow.py::test_offline_border_pair_flagged_not_merged`, `backend/tests/test_center_flow.py::test_flag_visible_and_changes_nothing`; trên màn hình: ca "AC-F09-14" `web/e2e/dedup.spec.ts` (02/01/2027, Claude, Minh chưa rà) | — |
| AC-F09-05 | Đạt | Cập nhật 25/12 (Claude, Minh chưa rà): `backend/tests/test_center_flow.py::test_unaccented_old_district_merge_names_hamlet` (lý do gộp nêu "thon my xuan") | — |
| AC-F09-06 | Đạt | Cập nhật 25/12 (Claude, Minh chưa rà): `backend/tests/test_center_flow.py::test_merge_into_rejected_reopens_with_one_merge_record` | — |
| AC-F09-07 | Đạt | Cập nhật 25/12 (Claude, Minh chưa rà): `backend/tests/test_center_flow.py::test_merge_with_falling_water_keeps_p1`, `backend/tests/test_dedup.py::test_merge_keeps_best_location_and_union_of_groups` | — |
| AC-F09-08 | Đạt | Cập nhật 25/12 (Claude, Minh chưa rà): `backend/tests/test_dedup.py::test_two_named_people_same_hamlet_flagged_not_merged`, `backend/tests/test_household_pairs.py::test_two_named_neighbours_are_flagged_without_their_names` (lý do ghi "khác người được nêu", không ghi tên hai người, theo AC-F09-26) | — |
| AC-F09-09 | Đạt | Cập nhật 25/12 (Claude, Minh chưa rà): `backend/tests/test_dedup.py::test_different_hamlets_same_commune_never_merge`, `backend/tests/test_dedup.py::test_hamlet_prefix_variants_still_match` | — |
| AC-F09-10 | Một phần | Cập nhật 24/12: precision gộp và bốn tin "giống nhưng không được gộp" đạt: `backend/tests/test_replay.py::test_s1_dedup_precision_guard`; tỉ lệ cờ CHƯA ĐẠT: 15/59 sự vụ (25%, mục tiêu tối đa 15%), `backend/tests/test_replay.py::test_s1_flag_rate_within_target` còn xfail; mức hiện tại được chốt ở `backend/tests/test_replay.py::test_s1_flags_do_not_creep_up` | T017 (tỉ lệ cờ, research.md R4b) |
| AC-F09-11 | Đạt | `backend/tests/test_dedup.py::test_same_contact_different_household_flagged`, `backend/tests/test_dedup.py::test_same_contact_no_shared_key_flagged` | T012, T013 |
| AC-F09-12 | Đạt | Luật cũ (cùng số liên lạc luôn gộp với điểm 1,0) đã bỏ ở T013. Tin cập nhật chỉ gộp khi số đó có đúng một sự vụ còn mở: `backend/tests/test_dedup.py::test_same_contact_update_merges_single_open`; cùng số nhưng khác xã thì gắn cờ, không gộp: `backend/tests/test_dedup.py::test_same_contact_different_commune_flagged_not_merged` | T012, T013 |
| AC-F09-13 | Đạt | `backend/tests/test_dedup.py::test_same_contact_two_open_incidents_flags_all` | T012, T013 |
| AC-F09-14 | Đạt | Cập nhật 25/12 (Claude, Minh chưa rà): phía máy chủ xong: `backend/tests/test_center_flow.py::test_flag_visible_and_changes_nothing`; `/api/incidents` trả `possible_duplicates`; trên màn hình: ca "AC-F09-14" `web/e2e/dedup.spec.ts` (02/01/2027, Claude, Minh chưa rà) | — |
| AC-F09-15 | Đạt | Cập nhật 17/12: sự vụ gốc giữ P1 khi tin mang dấu hiệu tính mạng bị tách, người báo tin bị tách nhận mã phiếu mới: `backend/tests/test_center_flow.py::test_split_keeps_p1_on_origin_and_sends_new_ticket` | — |
| AC-F09-16 | Đạt | Cập nhật 17/12: tin mới chỉ giống tin đã tách vào sự vụ mới, không gộp lại: `backend/tests/test_center_flow.py::test_split_prevents_remerge_and_reflag`; cặp vùng biên gộp tay rồi tách không bị gắn cờ lại: `backend/tests/test_center_flow.py::test_split_border_pair_is_not_flagged_again` (#160) | — |
| AC-F09-17 | Đạt | Cập nhật 25/12 (Claude, Minh chưa rà): `backend/tests/test_api.py::test_split_requires_desk_or_commander_role`, `backend/tests/test_center_flow.py::test_split_rejects_invalid_requests` | — |
| AC-F09-18 | Đạt | Backend đủ: `backend/tests/test_merge_manual.py::test_manual_merge_keeps_highest_priority_and_is_reversible` (cờ có thể trùng, dời tin, mức cao nhất, đóng `REVIEW → REJECTED` do chính người gộp, mã phiếu cũ tra ra sự vụ giữ lại, một bản ghi `MANUAL_MERGE`, tách đảo ngược được), `backend/tests/test_merge_manual.py::test_manual_merge_rejects_dispatching_or_wrong_role`, `backend/tests/test_api.py::test_merge_api_codes`; còn thiếu nút "Gộp vào sự vụ này" ở giao diện (đối chiếu 19/12/2026, Claude, Minh chưa rà); Cập nhật 25/12 (Claude, Minh chưa rà): gộp tay trên bàn trực chạy được qua menu "Gộp sự vụ khác vào đây": `web/e2e/final-rehearsal.spec.ts`; chưa có lối bấm từ nhãn "có thể trùng" vì nhãn chưa có; trên màn hình: ca "AC-F09-18" `web/e2e/dedup.spec.ts` (02/01/2027, Claude, Minh chưa rà) | — |
| AC-F09-19 | Một phần | Precision, recall, F1 gộp theo cặp, tỉ lệ giảm hàng đợi, số cờ và hai cách làm cơ sở có trong báo cáo (cập nhật 23/12): `backend/tests/test_replay.py::test_dedup_baselines_reported`; đã đo một lần trên S2, S4 ngày 02/01/2027 (research.md R9), không đạt ngưỡng; chưa có hệ số đồng thuận | T032 |
| AC-F09-20 | Đạt | Cập nhật 23/12: `backend/tests/test_dedup.py::test_diacritics_invariance` (20 cặp tổng hợp, có dấu và không dấu kèm teencode) | — |
| AC-F09-21 | Một phần | Cập nhật 23/12, với bộ nhúng giả lập: `backend/tests/test_dedup.py::test_semantic_pair_reaches_border`, `test_semantic_never_passes_a_hard_veto`. Tính năng tắt mặc định | T038 (chạy với bge-m3 thật và hiệu chuẩn mức nền trước khi bật) |
| AC-F09-22 | Đạt | Cập nhật 23/12 lần hai, với mô hình giả lập: `backend/tests/test_adjudicate.py::test_a_valid_same_household_verdict_only_suggests` (cả khi ép `gop` vào cấu hình), `backend/tests/test_adjudicate.py::test_the_merge_setting_no_longer_exists`, `backend/tests/test_adjudicate.py::test_invalid_verdict_keeps_flag`, `backend/tests/test_adjudicate.py::test_offline_never_calls_model`, `backend/tests/test_adjudicate.py::test_hard_veto_never_sent`; bộ ca `eval/cases/gop-trung.yaml`. Tính năng tắt mặc định; chưa chạy với mô hình của laptop demo | Đo trên S2 (T038) trước khi bật `goi_y` ở buổi demo |
| AC-F09-24 | Đạt | Cập nhật 24/12 (Claude, Minh chưa rà): `backend/tests/test_own_words.py` | — |
| AC-F09-25 | Đạt | Cập nhật 24/12: `backend/tests/test_dedup.py::test_neighbours_with_different_stories_stay_two_incidents`, `backend/tests/test_dedup.py::test_what_every_commune_has_never_merges_two_unlocated_homes`, `backend/tests/test_dedup.py::test_common_group_alone_does_not_make_a_flag` | — |
| AC-F09-26 | Đạt | Cập nhật 25/12 (Claude, Minh chưa rà): `backend/tests/test_household_pairs.py`, `backend/tests/test_house_number.py`, `backend/tests/test_named_people.py`; bốn mã lý do mới đã có nhãn tiếng Việt ở `web/src/lib/vocab.ts` (e3f40d2b) | — |
| AC-F09-23 | Đạt | Cập nhật 23/12: `backend/tests/test_dedup.py::test_blocking_2000_open_under_50ms`, `test_blocking_keeps_every_incident_of_the_same_contact`, `test_blocking_cannot_drop_what_has_no_place` | — |

Ghi chú đối chiếu:

- Bản 10/12/2026 gộp mọi tin cùng số, kể cả khác xã và khác câu chữ, ngược với AC-F09-11. T012, T013 đã đổi kiểm thử và
  luật; đối chiếu lại ngày 17/12/2026 trên `feat/khung-du-an`.
- Phiên đối chiếu độc lập ngày 10/12/2026 tái hiện hai lỗi gộp nhầm: "Nhà ông T." với "Nhà anh K." cùng thôn Mỹ Xuân
  (khóa người khác nhau không chặn gộp), và hai tin ở thôn Phú Thứ, thôn Phước Mỹ cùng xã Hòa Thịnh bị gộp thành một
  sự vụ. Lõi điều phối chưa có hàm tách hay gộp tay, chưa có điểm cuối, bàn trực chưa có nút.
- Khi khởi tạo sự vụ mới, mã gán thẳng trạng thái `RECEIVED` (`backend/src/cuunan/service/center.py:293`) thay vì tạo
  sự vụ ở trạng thái đó. Đây không phải một lần chuyển trạng thái, nhưng plan vẫn sửa ở GĐ1 (T049) cho đúng nguyên tắc
  III.
- AC-F09-05 trước đây được ghi "Đạt"; phiên rà ngày 10/12 hạ xuống "Một phần" vì kiểm thử có sẵn không kiểm lý do
  gộp, và lý do thật của cặp tin trong kịch bản chỉ có tuổi 85. T004 thêm kiểm thử; T011 sửa bằng luật khóa thôn
  trùng tiền tố.
- Số nguồn độc lập đang đếm theo số liên lạc ở `backend/src/cuunan/fusion/dedup.py:217` (issue #13 mục 6.2 yêu cầu
  đếm theo người quan sát gốc). Việc sửa thuộc F10; F09 không đổi dòng này để tránh xung đột.
- Lý do gộp trong nhật ký từng chứa khóa hộ ở dạng đọc được; từ 24/12/2026 chỉ còn loại lý do (T048).
- Chuẩn hóa vị trí của F08 (gợi ý địa chỉ, vị trí ứng viên cho cán bộ chọn) đang làm — nhánh feat/goong-geo, chưa vào
  nhánh chung; F09 không làm trùng việc với nhánh này.
