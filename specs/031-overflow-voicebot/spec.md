# F31 — Voicebot nhận cuộc gọi tràn

<!--
  Spec của F31 theo mẫu dự án (.specify/templates/overrides/spec-template.md).
  Quy ước: docs/FEATURES.md mục 5. Tự kiểm: python tools/check_specs.py --strict specs/031-overflow-voicebot
  Spec không chứa tên công nghệ; công nghệ và đường dẫn mã nằm ở plan.md (trừ mục "Hiện trạng").
-->

**Mã tính năng**: F31
**Mô-đun**: M1 (Cổng Công dân)
**Giai đoạn**: GĐ2+
**Cỡ**: L
**Vai phụ trách**: Vai C (kịch bản hội thoại, phân loại câu trả lời sàng lọc, bộ cuộc gọi tổng hợp có nhãn); phối hợp Vai B (bộ nối tổng đài, phiên cuộc gọi, luật chính sách, gắn tin vào sự vụ), Vai D (bảng giám sát cuộc gọi, trang gọi thử mô phỏng), Vai E (bản giả lập, bộ kiểm thử hợp đồng, diễn tập), Vai A (soạn kịch bản cùng ban chỉ huy, ghi âm câu thoại, chọn tổng đài, câu báo ghi âm)
**Nhánh spec**: `spec/F31-overflow-voicebot`
**Thư mục**: `specs/031-overflow-voicebot/`
**Ngày tạo**: 2026-12-11
**Trạng thái**: Nháp
**Chủ spec**: Tiến (theo #2)
**Đầu vào**: `docs/FEATURES.md` mục 3 (F31); đề án `docs/DE-AN-SAN-PHAM.md` mục 3.3 (M1, sáu quy tắc cứng của voicebot), luồng 2 (xử lý đợt tràn) và bảng tác tử ("Hội thoại voicebot", "Intake giọng nói"); hiến pháp `.specify/memory/constitution.md` (nguyên tắc I, II, IV, V, VI, VII, VIII, XII); luật kết nối kèm bản giả lập ở `docs/tong-the/02-kien-truc.md` mục 8 (PR #22); spec F20 (PR #20) cho nhận dạng giọng nói, kho âm thanh và cờ "đọc lại"; spec F11 (PR #20) cho sàn P1; spec F05 (PR #23) cho cổng tiếp nhận; spec F16 (PR #24) cho mẫu tin; spec F10 (PR #20) cho danh sách cần gọi lại; spec F30 (PR #35) cho cơ chế bật kênh thật có điều kiện

## Tóm tắt

Khi lũ lên, đường dây nóng của ban chỉ huy nghẽn: người gọi nghe tút dài hoặc bị ngắt, và người đang gặp nguy hiểm lẫn trong hàng
chờ với người gọi hỏi thông tin. F31 thêm một voicebot **chỉ nhận cuộc gọi tràn**, theo sáu quy tắc cứng của đề án:

- **Chỉ nhận cuộc gọi tràn**: có cán bộ trực rảnh thì cuộc gọi luôn tới người; bot chỉ nhận khi hàng chờ vượt ngưỡng.
- **Câu đầu tiên sàng lọc tính mạng**: bot tự giới thiệu là trợ lý tự động, nhắc số 112, báo cuộc gọi được ghi âm, rồi hỏi "Có ai
  đang gặp nguy hiểm tính mạng ngay lúc này không?". Trả lời "có" hoặc **không rõ** thì cuộc gọi được giữ ở **đầu hàng chuyển
  người**, một **sự vụ P1 tạm** kèm âm thanh gốc được tạo ngay, và bot **không bao giờ tự kết thúc** cuộc gọi đó.
- **Thu thập có cấu trúc**: vị trí, số người, nhóm dễ tổn thương, nước lên hay đứng, số liên lạc tại chỗ; các trường quan trọng
  được **đọc lại** để người gọi xác nhận, vì nhận dạng giọng nói có thể nghe sai.
- **Giữ hồ sơ gốc**: âm thanh gốc và bản phiên âm có độ tin cậy từng đoạn, ở lại trong hệ thống.
- **Minh bạch** và **không tư vấn ngoài kịch bản**: bot chỉ phát những câu thuộc kịch bản đã được người chỉ huy duyệt.

Cán bộ trực thấy mọi cuộc gọi bot đang xử lý và **nhận cuộc gọi bất cứ lúc nào**. Mỗi kết nối tổng đài có **bản giả lập gọi qua
trình duyệt** ghi "mô phỏng" và chung một bộ kiểm thử hợp đồng. F31 không nhận dạng giọng nói (F20), không xếp ưu tiên (F11) và
không gửi tin (F16): F31 nối các phần đó thành một cuộc hội thoại an toàn.

## Clarifications

### Phiên 2026-12-11

- H: Ai quyết một cuộc gọi đi tới người hay tới bot? → Đ: Hệ thống, theo luật cố định đọc hai số: số cán bộ trực đang rảnh trên
  đường dây và độ dài hàng chờ. Có ít nhất một người rảnh thì luôn là người. Không ai rảnh và hàng chờ vượt ngưỡng của đường dây
  thì bot nhận, nếu bot còn phiên trống. Còn lại cuộc gọi ở hàng chờ người. Mỗi quyết định ghi nhật ký kèm hai số và ngưỡng.
- H: "Không rõ" ở câu sàng lọc gồm những gì? → Đ: Mọi câu trả lời không phải "có" hay "không" chắc chắn: im lặng, tiếng ồn, phím
  khác, lời nghe không chắc, tiếng nói khác tiếng Việt, câu mơ hồ. Chỉ phím "không" hoặc lời "không" nghe chắc và không kèm từ chỉ
  nguy hiểm mới là "không". Sai thì sai về phía chuyển người.
- H: Ở nhánh "có" hay "không rõ", bot làm gì trong lúc chờ người? → Đ: Cuộc gọi đã ở đầu hàng và sự vụ P1 tạm đã có. Trong lúc chờ,
  bot vẫn hỏi vị trí và số người để cán bộ nhận có sẵn thông tin, nhưng cán bộ rảnh là nhận ngay, không chờ bot hỏi xong. Bot không
  có bước kết thúc ở nhánh này. Người gọi gác máy thì bàn trực có một mục gọi lại ưu tiên cao nhất; hệ thống không tự gọi ra.
- H: Bot đọc lại bằng giọng gì? Địa chỉ có phải gửi ra dịch vụ đọc giọng nói bên ngoài không? → Đ: Không. Mọi câu cố định là âm
  thanh ghi sẵn đã duyệt. Phần đọc lại được ghép từ đoạn ghi sẵn cho các danh sách đóng: chữ số, tên thôn và xã có trong danh mục
  địa danh của địa bàn, nhóm dễ tổn thương, nước lên hay đứng hay rút, ký tự của mã phiếu. Tên không có trong danh mục thì không đọc
  lại; bot nói cán bộ sẽ gọi lại hỏi địa chỉ. Vì vậy bot chạy được khi mất mạng và không địa chỉ nào rời hệ thống để được đọc.
- H: Ai duyệt kịch bản? Người gọi hỏi lời khuyên y tế thì sao? → Đ: Vai A soạn cùng ban chỉ huy; người chỉ huy (`chi_huy`) duyệt
  từng phiên bản. Câu hỏi y tế cho thấy có thể có người cần cấp cứu, nên được xử lý như câu sàng lọc "có": bot đọc câu đã duyệt
  ("Tôi là trợ lý tự động, không tư vấn y tế được. Nếu có người cần cấp cứu, gọi 115 hoặc 112 ngay.") và chuyển người ở đầu hàng.
- H: Ghi âm có báo cho người gọi không? Âm thanh đi đâu? → Đ: Có, câu giới thiệu báo cuộc gọi được ghi âm để phục vụ cứu hộ (câu
  chữ do Vai A chốt cùng F28). Âm thanh vào kho âm thanh của F20, có hạn lưu; nhận dạng chạy trong hệ thống; không âm thanh hay bản
  phiên âm nào gửi ra API nước ngoài.
- H: Voicebot đặt trên đường dây nào? → Đ: Đường dây nóng của ban chỉ huy xã hoặc tỉnh, ở GĐ3 (thí điểm mùa mưa lũ 2027). Không
  đặt trên 112, 113, 114, 115; đường dây 113 chỉ khi có thỏa thuận, thuộc F36.
- H: Chưa có tổng đài thật thì kiểm và demo thế nào? → Đ: Bản giả lập gọi qua trình duyệt (dùng micro của máy, hoặc gõ chữ thay lời
  khi không có micro) chạy đủ luồng; mọi màn hình ghi "mô phỏng". Bộ nối thật chỉ bật khi qua cùng bộ kiểm thử hợp đồng.

## Kịch bản người dùng và kiểm thử (User Scenarios & Testing) *(bắt buộc)*

Mọi story đều ở GĐ2+ (GĐ3: đường dây của ban chỉ huy trong thí điểm). Ngày 12/12 và Chung kết không có voicebot; bản ghi cuộc
gọi đã phiên âm sẵn trong kịch bản đi qua trình phát lại như mọi tin (F20).

### User Story 1 — Chỉ nhận cuộc gọi tràn [GĐ2+] (Ưu tiên story: Cao)

**Vai trò người dùng**: người gọi, cán bộ trực

Đêm lũ, đường dây nóng của xã có hai cán bộ trực. Khi cả hai đang nghe máy và đã có ba cuộc gọi chờ, cuộc gọi thứ tư tới bot.
Năm phút sau một cán bộ rảnh: cuộc gọi kế tiếp tới thẳng cán bộ đó, không qua bot.

**Vì sao ưu tiên này**: người dân gọi đường dây nóng để nói với người; bot nhận khi còn người rảnh là làm chậm người đang cần
giúp. Bot chỉ có giá trị khi cuộc gọi đằng nào cũng phải chờ.

**Kiểm thử độc lập (Independent Test)**: trên bản giả lập, đặt số cán bộ rảnh và độ dài hàng chờ theo từng ca, gọi vào, đọc nơi
cuộc gọi tới và nhật ký.

**Kịch bản chấp nhận (Acceptance Scenarios)**:

1. **AC-F31-01** (tiêu chí 1 của danh mục) — **Given** có cán bộ trực đang rảnh, **When** có cuộc gọi đến, **Then** cuộc gọi chuyển
   cho người và voicebot không nhận.
2. **AC-F31-07** — **Given** không cán bộ nào rảnh nhưng hàng chờ chưa tới ngưỡng của đường dây, **When** có cuộc gọi đến, **Then**
   cuộc gọi ở hàng chờ người kèm lời báo chờ đã duyệt, và voicebot không nhận.
3. **AC-F31-08** — **Given** hàng chờ vượt ngưỡng và voicebot đã dùng hết số phiên đồng thời, **When** có cuộc gọi đến, **Then** cuộc
   gọi ở lại hàng chờ người, không bị ngắt hay từ chối, và bàn trực thấy số cuộc gọi đang chờ.
4. **AC-F31-09** — **Given** bất kỳ quyết định chuyển cuộc gọi nào, **When** xem nhật ký, **Then** có đúng một bản ghi kèm số cán bộ
   rảnh, độ dài hàng chờ, ngưỡng, nơi chuyển (người hay voicebot) và lý do; bản ghi không chứa số điện thoại thô.

---

### User Story 2 — Câu đầu tiên sàng lọc tính mạng, không bao giờ bỏ người đang nguy hiểm [GĐ2+] (Ưu tiên story: Cao)

**Vai trò người dùng**: người gọi, cán bộ trực

Bà Năm gọi lúc 2 giờ sáng. Bot nói: "Đây là trợ lý tự động của Ban Chỉ huy xã. Cuộc gọi được ghi âm để phục vụ cứu hộ. Nếu khẩn
cấp, bạn cũng có thể gọi 112. Có ai đang gặp nguy hiểm tính mạng ngay lúc này không? Có thì bấm 1 hoặc nói 'có'." Bà nói trong
tiếng mưa, bot nghe không chắc. Cuộc gọi lên đầu hàng chuyển người, bàn trực hiện một sự vụ P1 tạm kèm đoạn âm thanh của bà. Trong
lúc chờ, bot hỏi bà ở thôn nào; 40 giây sau một cán bộ rảnh và nhận cuộc gọi với thẻ tóm tắt đã có tên thôn.

**Vì sao ưu tiên này**: đây là quy tắc an toàn quan trọng nhất của voicebot. Một người đang nguy hiểm bị bot xếp nhầm vào nhánh
thường, hoặc bị bot cúp máy, là lỗi không sửa lại được.

**Kiểm thử độc lập (Independent Test)**: phát vào bản giả lập bộ cuộc gọi tổng hợp có nhãn: "có", "không", im lặng, tiếng ồn, phím
khác, lời mơ hồ, "không" kèm "nước lên nhanh lắm", gác máy khi đang chờ; đo thời gian tạo sự vụ, đọc vị trí trong hàng và nhật ký.

**Kịch bản chấp nhận (Acceptance Scenarios)**:

1. **AC-F31-02** (tiêu chí 2 của danh mục) — **Given** hàng chờ vượt ngưỡng, **When** voicebot nhận cuộc gọi, **Then** câu đầu tiên tự
   giới thiệu là trợ lý tự động, nhắc số 112 và hỏi có ai đang gặp nguy hiểm tính mạng không.
2. **AC-F31-03** (tiêu chí 3 của danh mục) — **Given** người gọi trả lời "có" hoặc câu trả lời không rõ ở câu sàng lọc, **When** xử lý,
   **Then** cuộc gọi được giữ ở đầu hàng chuyển người, một sự vụ P1 tạm kèm âm thanh gốc được tạo trong ≤ 10 giây `[Mục tiêu]`, và
   bot không tự kết thúc cuộc gọi.
3. **AC-F31-10** — **Given** câu trả lời sàng lọc là im lặng, tiếng ồn, phím khác "có" và "không", lời nghe không chắc, hay lời
   "không" kèm từ chỉ nguy hiểm, **When** phân loại, **Then** kết quả là "không rõ" (hoặc "có" khi có từ chỉ nguy hiểm); chỉ phím
   "không" hoặc lời "không" nghe chắc, không kèm từ chỉ nguy hiểm, mới là "không".
4. **AC-F31-11** — **Given** cuộc gọi đang ở nhánh "không" và bot đang thu thập, **When** người gọi nói từ chỉ nguy hiểm tính mạng
   (ví dụ "nước tới cổ", "bất tỉnh", "bị cuốn"), **Then** cuộc gọi chuyển sang nhánh như "có": lên đầu hàng chuyển người và có sự vụ
   P1 tạm.
5. **AC-F31-12** — **Given** một cuộc gọi đang giữ ở đầu hàng chuyển người, **When** một cán bộ rảnh, **Then** cuộc gọi đó được chuyển
   cho cán bộ trước mọi cuộc gọi khác đang chờ, kèm thẻ tóm tắt (kết quả sàng lọc, trường đã thu, mã phiếu).
6. **AC-F31-13** — **Given** người gọi gác máy khi đang giữ ở đầu hàng, **When** cuộc gọi kết thúc, **Then** bàn trực có một mục gọi
   lại ở vị trí đầu danh sách kèm mã phiếu, sự vụ vẫn P1, và hệ thống không tự gọi ra.
7. **AC-F31-14** — **Given** một cuộc gọi đã giữ ở đầu hàng quá 2 phút `[Mục tiêu]` mà chưa cán bộ nào nhận, **When** vẫn chờ,
   **Then** bot phát lời trấn an đã duyệt theo chu kỳ, vẫn giữ cuộc gọi, và bàn trực nhận cảnh báo "P1 chưa có người nhận"; bot không
   kết thúc cuộc gọi.

---

### User Story 3 — Thu thập có cấu trúc và đọc lại để xác nhận [GĐ2+] (Ưu tiên story: Cao)

**Vai trò người dùng**: người gọi, cán bộ trực

Ông Tư trả lời "không" ở câu sàng lọc. Bot hỏi lần lượt vị trí, số người, có người già hay trẻ nhỏ không, nước đang lên hay đứng,
số điện thoại của người ở đó. Bot đọc lại: "Thôn Hai, xã Hòa Thịnh, năm người, có người già, nước đang lên. Đúng thì bấm 1, sai thì
bấm 2." Ông bấm 2 và nói "sáu người"; bot đọc lại "sáu người", ông bấm 1. Bot đọc mã phiếu từng ký tự, nhắc 112, và ông nhận thêm
tin nhắn có mã phiếu.

**Vì sao ưu tiên này**: nhận dạng giọng nói có thể "bịa" câu; một con số sai làm đội mang thiếu xuồng, một tên thôn sai làm đội
tới nhầm chỗ. Đọc lại là cách duy nhất để người gọi bắt lỗi trước khi lỗi vào sự vụ.

**Kiểm thử độc lập (Independent Test)**: gọi qua bản giả lập với các câu trả lời có lỗi nhận dạng cài sẵn; sửa một trường khi đọc
lại; đọc hồ sơ cuộc gọi, sự vụ và hộp thư đi.

**Kịch bản chấp nhận (Acceptance Scenarios)**:

1. **AC-F31-04** (tiêu chí 4 của danh mục) — **Given** bot đã thu vị trí và số người, **When** kết thúc phần thu thập, **Then** các
   trường quan trọng được đọc lại để người gọi xác nhận; trường bị người gọi sửa được giữ cả bản trước và bản sau trong hồ sơ.
2. **AC-F31-15** — **Given** người gọi nói tên thôn và xã, **When** đọc lại, **Then** tên có trong danh mục địa danh của địa bàn được
   đọc theo tên chuẩn; tên không có trong danh mục thì không được đọc lại, bot nói cán bộ sẽ gọi lại hỏi địa chỉ, và sự vụ ở trạng
   thái cần thêm thông tin vị trí.
3. **AC-F31-16** — **Given** một câu hỏi không nghe được sau hai lần hỏi, **When** tới lượt hỏi tiếp, **Then** bot bỏ qua câu đó, ghi
   trường là "chưa rõ" kèm cờ "đọc lại" cho cán bộ, và không hỏi lần thứ ba.
4. **AC-F31-17** — **Given** bot đã xong thu thập ở nhánh "không", **When** kết thúc cuộc gọi, **Then** bot đọc mã phiếu từng ký tự,
   nhắc 112, mời bấm 0 để gặp cán bộ trước khi chào; và khi có số điện thoại, một tin có mã phiếu được gửi theo mẫu đã duyệt.
5. **AC-F31-18** — **Given** một cuộc gọi đã tạo sự vụ, **When** các phần sau của cùng cuộc gọi (trường đã xác nhận, bản phiên âm
   đầy đủ) đi qua tiếp nhận, **Then** chúng gắn vào đúng sự vụ đó, và trường đã xác nhận chỉ điền vào chỗ trích xuất để trống, không đè
   dữ kiện người gọi đã nói.

---

### User Story 4 — Chỉ nói theo kịch bản đã duyệt [GĐ2+] (Ưu tiên story: Cao)

**Vai trò người dùng**: người gọi, người chỉ huy, Vai A

Một người gọi hỏi: "Con tôi sốt cao thì cho uống thuốc gì?". Bot không tự trả lời. Bot đọc câu đã duyệt về cấp cứu, rồi chuyển
người ở đầu hàng. Tuần sau Vai A sửa câu giới thiệu cho ngắn hơn; phiên bản mới chỉ có hiệu lực sau khi người chỉ huy duyệt.

**Vì sao ưu tiên này**: một lời khuyên sai của bot trong lúc khẩn cấp có thể làm hại người gọi; một câu chữ chưa duyệt là trái
nguyên tắc "tin cho người dân chỉ dùng mẫu đã duyệt".

**Kiểm thử độc lập (Independent Test)**: hỏi bot các câu ngoài kịch bản (y tế, thời tiết, chính sách hỗ trợ); thử phát một câu
không có trong kịch bản; thử kích hoạt một phiên bản kịch bản chưa duyệt.

**Kịch bản chấp nhận (Acceptance Scenarios)**:

1. **AC-F31-05** (tiêu chí 5 của danh mục) — **Given** người gọi hỏi lời khuyên y tế ngoài kịch bản, **When** xử lý, **Then** bot chỉ
   đọc nội dung đã duyệt và đề nghị chuyển cho người.
2. **AC-F31-19** — **Given** bot sắp phát một câu, **When** kiểm, **Then** câu đó thuộc phiên bản kịch bản đang hiệu lực đã duyệt và
   mọi chỗ điền lấy từ danh sách đóng; câu ngoài kịch bản hay chỗ điền ngoài danh sách bị luật chặn, không được phát, và cuộc gọi
   chuyển cho người.
3. **AC-F31-20** — **Given** một phiên bản kịch bản chưa có người chỉ huy duyệt, **When** kích hoạt, **Then** bị từ chối; phiên bản
   đã duyệt chỉ áp cho cuộc gọi mới, cuộc gọi đang diễn ra dùng hết phiên bản cũ.
4. **AC-F31-21** — **Given** người gọi hỏi điều không phải y tế và ngoài kịch bản (thời tiết, tin đồn, chính sách hỗ trợ), **When**
   xử lý, **Then** bot nói không trả lời được câu này và đề nghị chuyển cán bộ; bot không tự soạn câu nào.

---

### User Story 5 — Hồ sơ cuộc gọi đầy đủ, âm thanh ở lại trong hệ thống [GĐ2+] (Ưu tiên story: Trung bình)

**Vai trò người dùng**: cán bộ trực, người chỉ huy

Sáng hôm sau, người chỉ huy mở hồ sơ cuộc gọi của bà Năm: nghe lại từng đoạn bà nói, xem bản phiên âm với đoạn nghe không chắc
được đánh dấu, thấy kết quả sàng lọc "không rõ", phiên bản kịch bản đã dùng, ai nhận cuộc gọi và lúc nào.

**Vì sao ưu tiên này**: khi có tranh cãi ("tôi đã gọi mà không ai tới"), hồ sơ gốc là bằng chứng; bản phiên âm không có âm thanh
gốc thì không kiểm được lỗi nhận dạng.

**Kiểm thử độc lập (Independent Test)**: thực hiện một cuộc gọi qua bản giả lập rồi đọc hồ sơ; quét lưu lượng ra ngoài trong lúc
gọi; chạy dọn dữ liệu sau hạn lưu.

**Kịch bản chấp nhận (Acceptance Scenarios)**:

1. **AC-F31-06** (tiêu chí 6 của danh mục) — **Given** một cuộc gọi đã xong, **When** xem hồ sơ, **Then** có âm thanh gốc, bản phiên
   âm kèm độ tin cậy từng đoạn và nhãn kênh, và âm thanh không được gửi ra API nước ngoài.
2. **AC-F31-22** — **Given** voicebot nhận một cuộc gọi, **When** phát câu giới thiệu, **Then** câu giới thiệu báo cuộc gọi được ghi âm
   để phục vụ cứu hộ, và hồ sơ ghi phiên bản kịch bản đã dùng.
3. **AC-F31-23** — **Given** hết hạn lưu của âm thanh một cuộc gọi, **When** dọn dữ liệu, **Then** âm thanh bị xóa, hồ sơ giữ bản phiên
   âm đã che số và dấu vết "đã xóa âm thanh" kèm ngày; nhật ký không đổi.

---

### User Story 6 — Cán bộ trực giám sát và nhận cuộc gọi bất cứ lúc nào [GĐ2+] (Ưu tiên story: Cao)

**Vai trò người dùng**: cán bộ trực

Bảng giám sát hiện sáu cuộc gọi bot đang xử lý. Hai cuộc ở đầu, nền đỏ: "nguy hiểm: không rõ, đang chờ người, 1 phút 20 giây".
Cán bộ Hà bấm "Nhận cuộc gọi" ở cuộc đầu tiên; bot im ngay, điện thoại của Hà đổ chuông, thẻ tóm tắt hiện tên thôn bot vừa nghe.

**Vì sao ưu tiên này**: con người là người quyết; bot chỉ giữ máy hộ. Cán bộ phải thấy bot đang nói gì với ai và lấy lại cuộc gọi
mà không cần chờ bot.

**Kiểm thử độc lập (Independent Test)**: mở nhiều cuộc gọi trên bản giả lập; nhận một cuộc ở từng bước của hội thoại; hai cán bộ
cùng bấm nhận một cuộc.

**Kịch bản chấp nhận (Acceptance Scenarios)**:

1. **AC-F31-24** — **Given** voicebot đang xử lý nhiều cuộc gọi, **When** cán bộ mở bảng giám sát, **Then** thấy mọi cuộc gọi với bước
   hiện tại, kết quả sàng lọc, phiên âm tới lúc đó kèm độ tin cậy và thời gian; cuộc gọi đang giữ ở đầu hàng đứng trên cùng.
2. **AC-F31-25** — **Given** cán bộ bấm "Nhận cuộc gọi" ở bất kỳ bước nào, **When** nhận, **Then** bot dừng trong ≤ 2 giây `[Mục tiêu]`,
   cuộc gọi chuyển cho cán bộ đó, thẻ tóm tắt hiện ra, và nhật ký ghi người nhận.
3. **AC-F31-26** — **Given** hai cán bộ cùng bấm nhận một cuộc gọi, **When** xử lý, **Then** chỉ một người nhận được, người kia thấy
   "đã có người nhận" kèm tên.

---

### User Story 7 — Bộ nối tổng đài, bản giả lập gọi qua trình duyệt, chế độ chỉ phím bấm [GĐ2+] (Ưu tiên story: Cao)

**Vai trò người dùng**: kỹ thuật viên, cán bộ trực, ban giám khảo xem demo

Chưa chọn được nhà cung cấp tổng đài, đội vẫn gọi thử bằng trình duyệt: bấm "Gọi thử (mô phỏng)", nói vào micro, nghe bot trả lời,
thấy cuộc gọi hiện trên bảng giám sát với nhãn "mô phỏng". Trong diễn tập, bộ nhận dạng giọng nói bị tắt: bot chuyển sang chỉ hỏi
bằng phím bấm, không cuộc gọi nào bị ngắt.

**Vì sao ưu tiên này**: theo luật kết nối kèm bản giả lập, sản phẩm phải chạy đủ luồng trước khi có tổng đài thật; và một voicebot
hỏng phần nhận dạng không được làm rơi cuộc gọi.

**Kiểm thử độc lập (Independent Test)**: chạy bộ kiểm thử hợp đồng với bản giả lập; gọi thử đầu–cuối qua trình duyệt; tắt bộ nhận
dạng giữa cuộc gọi.

**Kịch bản chấp nhận (Acceptance Scenarios)**:

1. **AC-F31-27** — **Given** chưa có tổng đài thật, **When** gọi thử qua trình duyệt, **Then** cuộc gọi đi đủ luồng (tràn, sàng lọc, thu
   thập, đọc lại, cán bộ nhận) và mọi màn hình liên quan ghi "mô phỏng".
2. **AC-F31-28** — **Given** bộ nối tổng đài thật và bản giả lập, **When** chạy bộ kiểm thử hợp đồng chung, **Then** cả hai đạt mọi ca;
   bộ nối thật chỉ được bật khi báo cáo kiểm thử đạt mọi ca.
3. **AC-F31-29** — **Given** bộ nhận dạng giọng nói không chạy (lỗi hoặc quá tải), **When** có cuộc gọi tràn, **Then** bot hỏi bằng
   phím bấm; ở câu sàng lọc, không bấm phím nào là "không rõ"; không cuộc gọi nào bị ngắt vì lỗi nhận dạng.

---

### Trường hợp biên (Edge Cases)

- **Người gọi nói tiếng dân tộc thiểu số hoặc giọng khó nghe**: câu sàng lọc nghe không chắc nên là "không rõ"; cuộc gọi lên đầu
  hàng. Bot không cố hiểu tiếp.
- **Người gọi trả lời "không" nhưng nói thêm "nước lên nhanh lắm"**: có từ chỉ nguy hiểm nên là "có".
- **Số ẩn (không hiện số)**: không gửi tin nhắn được, không gọi lại được; mục gọi lại ghi "không có số"; bot hỏi số liên lạc tại chỗ.
- **Cùng một số gọi nhiều lần**: mỗi cuộc gọi một phiên; gộp trùng giữa các cuộc gọi là việc của F09 theo số đã băm; thẻ tóm tắt cho
  cán bộ hiện sự vụ đang mở của số đó nếu có.
- **Người gọi báo cho người khác**: câu sàng lọc hỏi "có ai" nên vẫn áp; số liên lạc tại chỗ được hỏi riêng với số người gọi.
- **Người gọi bấm 0 ở bất kỳ bước nào**: cuộc gọi vào hàng chuyển người; ở nhánh "có" hay "không rõ" thì vẫn ở đầu hàng.
- **Tổng đài mất kết nối với hệ thống giữa cuộc gọi**: tổng đài trả cuộc gọi về hàng chờ người theo cấu hình mặc định của bộ nối;
  phiên ghi "đứt kết nối"; nếu sàng lọc là "có" hay "không rõ" thì có mục gọi lại.
- **Người gọi nói "không sao rồi" sau khi đã có sự vụ P1 tạm**: bot không hạ mức; câu đó vào hồ sơ để cán bộ quyết.
- **Phát lại và diễn tập**: chỉ bản giả lập nhận cuộc gọi; không cuộc gọi hay tin nhắn nào tới số thật.

## Yêu cầu (Requirements) *(bắt buộc)*

### Yêu cầu chức năng (Functional Requirements)

- **FR-001** [GĐ2+]: Hệ thống PHẢI chuyển cuộc gọi tới người khi có cán bộ rảnh, chỉ chuyển cho voicebot khi không ai rảnh, hàng chờ
  vượt ngưỡng của đường dây và bot còn phiên trống, và ghi mỗi quyết định kèm hai số và ngưỡng (AC-F31-01, AC-F31-07, AC-F31-08,
  AC-F31-09).
- **FR-002** [GĐ2+]: Câu đầu tiên của voicebot PHẢI tự giới thiệu là trợ lý tự động, báo ghi âm, nhắc 112 và hỏi câu sàng lọc tính
  mạng (AC-F31-02, AC-F31-22).
- **FR-003** [GĐ2+]: Câu trả lời sàng lọc PHẢI được phân loại bằng quy tắc cố định, chỉ ra "không" khi chắc chắn; "có" hay "không rõ"
  PHẢI giữ cuộc gọi ở đầu hàng chuyển người và tạo sự vụ P1 tạm kèm âm thanh trong ngưỡng (AC-F31-03, AC-F31-10, AC-F31-11).
- **FR-004** [GĐ2+]: Voicebot KHÔNG ĐƯỢC kết thúc cuộc gọi ở nhánh "có" hay "không rõ"; cuộc gọi đầu hàng PHẢI được chuyển trước mọi
  cuộc khác; gác máy PHẢI sinh mục gọi lại đầu danh sách; hệ thống KHÔNG ĐƯỢC tự gọi ra (AC-F31-12, AC-F31-13, AC-F31-14).
- **FR-005** [GĐ2+]: Voicebot PHẢI thu vị trí, số người, nhóm dễ tổn thương, nước lên hay đứng, số liên lạc tại chỗ, đọc lại trường
  quan trọng bằng danh sách đóng, giữ bản trước và bản sau của trường bị sửa, và hỏi mỗi câu tối đa hai lần (AC-F31-04, AC-F31-15,
  AC-F31-16).
- **FR-006** [GĐ2+]: Mọi phần của một cuộc gọi PHẢI gắn vào cùng một sự vụ; trường đã xác nhận chỉ điền chỗ trống, không đè dữ kiện
  đã trích; khi kết thúc nhánh "không", người gọi PHẢI nghe mã phiếu và nhận tin có mã phiếu khi có số (AC-F31-17, AC-F31-18).
- **FR-007** [GĐ2+]: Voicebot CHỈ ĐƯỢC phát câu thuộc phiên bản kịch bản đang hiệu lực đã được người chỉ huy duyệt, với chỗ điền từ
  danh sách đóng, qua luật chính sách trước mỗi lần phát; câu hỏi ngoài kịch bản PHẢI được trả lời bằng câu đã duyệt và đề nghị
  chuyển người; câu hỏi y tế PHẢI được xử lý như "có" (AC-F31-05, AC-F31-19, AC-F31-20, AC-F31-21).
- **FR-008** [GĐ2+]: Mỗi cuộc gọi PHẢI có hồ sơ gồm âm thanh gốc, bản phiên âm có độ tin cậy từng đoạn, nhãn kênh, kết quả sàng lọc,
  phiên bản kịch bản, người nhận; âm thanh và phiên âm KHÔNG ĐƯỢC gửi ra API nước ngoài; âm thanh PHẢI bị xóa khi hết hạn lưu
  (AC-F31-06, AC-F31-23).
- **FR-009** [GĐ2+]: Bàn trực PHẢI thấy mọi cuộc gọi bot đang xử lý, cuộc giữ ở đầu hàng trên cùng, và nhận được bất kỳ cuộc nào trong
  ngưỡng; một cuộc gọi chỉ một người nhận (AC-F31-24, AC-F31-25, AC-F31-26).
- **FR-010** [GĐ2+]: Bộ nối tổng đài PHẢI có bản giả lập gọi qua trình duyệt ghi "mô phỏng" và chung bộ kiểm thử hợp đồng với bản
  thật; bản thật chỉ bật khi đạt mọi ca (AC-F31-27, AC-F31-28).
- **FR-011** [GĐ2+]: Khi bộ nhận dạng giọng nói không chạy, voicebot PHẢI chuyển sang chỉ hỏi bằng phím bấm và KHÔNG ĐƯỢC ngắt cuộc gọi
  (AC-F31-29).
- **FR-012** [GĐ2+]: Hệ thống KHÔNG ĐƯỢC hạ mức sự vụ P1 tạm vì lời nói sau của người gọi; chỉ con người hạ mức (AC-F31-03).

### Thực thể chính (Key Entities)

- **Phiên cuộc gọi (`CallSession`) (mới)**: mã phiên, đường dây, khóa liên lạc đã băm của người gọi, nơi chuyển (người hay bot) và
  lý do, kết quả sàng lọc, nhánh, có đang giữ ở đầu hàng không, sự vụ và mã phiếu, phiên bản kịch bản, người nhận, cách kết thúc
  (người gọi gác máy, cán bộ nhận, bot chào ở nhánh "không", đứt kết nối), cờ mô phỏng.
- **Lượt hội thoại (`CallTurn`) (mới)**: phiên, mã câu đã phát, đoạn âm thanh của người gọi, các đoạn phiên âm kèm độ tin cậy, phím
  đã bấm, giá trị đọc được, số lần hỏi.
- **Trường xác nhận (`ConfirmedField`) (mới)**: phiên, tên trường, giá trị nghe được, giá trị đã đọc lại, người gọi xác nhận hay sửa,
  bản trước và bản sau.
- **Kịch bản thoại (`VoiceScript`) (mới)**: phiên bản, danh sách câu (mã câu, câu chữ, âm thanh ghi sẵn, chỗ điền), danh sách đóng
  cho chỗ điền, người soạn, người duyệt, ngày hiệu lực, trạng thái (nháp, đã duyệt, ngừng dùng).
- **Quyết định chuyển cuộc gọi (`OverflowDecision`) (mới)**: phiên, số cán bộ rảnh, độ dài hàng chờ, ngưỡng, số phiên bot đang dùng,
  nơi chuyển, lý do.

## Hợp đồng dữ liệu vào/ra

| Hướng | Hợp đồng | Trường dùng | Kiểm tra ngữ nghĩa |
|---|---|---|---|
| Vào | Sự kiện của tổng đài (mới) | cuộc gọi đến, trạng thái cán bộ, đoạn lời, phím, gác máy | Mã cuộc gọi duy nhất; sự kiện của cuộc gọi lạ bị bỏ |
| Vào | Bản phiên âm, cờ "đọc lại" (của F20) | đoạn, độ tin cậy, trường cần đọc lại | Độ tin cậy trong 0..1 |
| Ra | Mục nhận của cổng tiếp nhận (của F05) | kênh tổng đài, khóa idempotency (phiên, phần), văn bản, âm thanh | Một phần của một phiên chỉ tạo một tin gốc |
| Ra | `RawMessage` (qua cổng của F05) | kênh `hotline`, văn bản đã che số, âm thanh đính kèm | Âm thanh là khóa của kho âm thanh, không phải đường dẫn ngoài |
| Vào | `ExtractedRequest` (của F06) | các trường đã trích | Gợi ý của cuộc gọi chỉ điền trường trống |
| Vào | `TriageDecision` (của F11) | mức, luật tính mạng | P1 tạm có luật tính mạng của câu sàng lọc |
| Ra | `CitizenMessage` (qua F16) | mẫu biên nhận, mã phiếu | Mẫu đã duyệt |
| Vào, ra | `ProposedAction`, `PolicyVerdict` | phát câu thoại kèm mã câu, phiên bản, chỗ điền | Câu thuộc kịch bản đã duyệt, chỗ điền trong danh sách đóng |
| Ra | `CallSession`, `CallTurn`, `ConfirmedField`, `VoiceScript`, `OverflowDecision` (mới) | như mục Thực thể chính | Không chứa số điện thoại thô ngoài kho liên lạc |
| Ra | `DecisionLogEntry` | `VOICE:*` (mới) | Không số thô, không nguyên văn lời người gọi |

## Trạng thái nghiệp vụ chạm tới

F31 không thêm trạng thái sự vụ. Tin của cuộc gọi đi qua cổng tiếp nhận như mọi tin: thiếu vị trí thì sự vụ ở `NEED_INFO` (F11 vẫn
xếp P1 khi có luật tính mạng), có vị trí thì đi tiếp như thường. Phiên cuộc gọi và kịch bản thoại có vòng đời riêng; xem
data-model.md.

## Bất biến liên quan

| Mã | Cách F31 giữ | Kịch bản kiểm |
|---|---|---|
| AG1 | Bot không dùng mô hình ngôn ngữ trong hội thoại; bản phiên âm đầy đủ đi qua trích xuất có schema như mọi tin | AC-F31-18 |
| AG2 | Kết quả sàng lọc do quy tắc cố định; mức P1 do luật tính mạng của F11; bot không xếp ưu tiên hay phân công | AC-F31-03, AC-F31-10 |
| AG3 | Mọi câu bot phát thuộc kịch bản đã duyệt và qua luật trước khi phát; tin nhắn mã phiếu dùng mẫu của F16 | AC-F31-05, AC-F31-19 |
| AG4 | Bot không hạ mức sự vụ P1 tạm; chỉ con người hạ | AC-F31-03 |
| AG6 | Âm thanh và phiên âm ở lại trong hệ thống; đọc lại ghép từ đoạn ghi sẵn nên không địa chỉ nào rời hệ thống để được đọc | AC-F31-06, AC-F31-15 |
| AG7 | Câu thoại ghi sẵn, nhận dạng chạy trong hệ thống; chế độ chỉ phím bấm khi nhận dạng hỏng | AC-F31-29 |
| AG8 | Bản giả lập ghi "mô phỏng"; ngưỡng thời gian gắn nhãn mục tiêu | AC-F31-27, AC-F31-03 |

## Vai trò của LLM

- **LLM làm gì**: không gì trong vòng hội thoại. Bản phiên âm đầy đủ của cuộc gọi đi qua bước trích xuất của F06 như mọi tin.
- **LLM KHÔNG làm gì**: không chọn câu bot nói, không soạn câu trả lời, không phân loại câu sàng lọc, không quyết chuyển người hay
  bot, không đọc lại trường.
- **Khi LLM lỗi hoặc chậm**: hội thoại không bị ảnh hưởng; sự vụ P1 tạm đã có trước khi trích xuất chạy.

## Hành động có hậu quả và người phê duyệt

| Hành động | Ai đề xuất | Ai phê duyệt | Luật chính sách | Ghi nhật ký |
|---|---|---|---|---|
| Chuyển cuộc gọi cho bot hay người | hệ thống | Luật cố định, không cần người | — | `VOICE:ROUTED` |
| Phát một câu thoại cho người gọi | voicebot | Không cần thêm: kịch bản đã duyệt | Luật phát câu thoại mới (số do chủ F18 cấp) | `VOICE:PROMPT_BLOCKED` khi bị chặn; phiên bản kịch bản ghi trong `VOICE:CALL_CLOSED` |
| Tạo sự vụ P1 tạm | hệ thống (luật tính mạng của câu sàng lọc) | Không cần: sàn P1 theo luật | — | `VOICE:SCREENED` và bản ghi xếp ưu tiên của F11 |
| Nhận cuộc gọi từ bot | `truc_xa`, `chi_huy` | Chính người nhận | — | `VOICE:TAKEN_OVER` |
| Gửi tin mã phiếu | hệ thống (theo F16) | Không cần thêm: mẫu đã duyệt | POL-002 | `OUTBOX` |
| Kích hoạt một phiên bản kịch bản | Vai A | `chi_huy` | — | `VOICE:SCRIPT_APPROVED` |
| Bật bộ nối tổng đài thật | `quan_tri` | Chính người bật, chỉ khi bộ kiểm thử hợp đồng đạt | — | `CHANNEL:TOGGLED` (của F30) |

## Hành vi theo chế độ vận hành

| Chế độ | Hành vi |
|---|---|
| ONLINE | Bot nhận cuộc gọi tràn, nhận dạng giọng nói chạy trong hệ thống; tin của cuộc gọi đi qua cổng tiếp nhận. |
| DEGRADED | Bot giảm số phiên đồng thời theo năng lực máy; khi bộ nhận dạng quá tải thì chạy chế độ chỉ phím bấm; cuộc gọi thừa ở hàng chờ người. |
| OFFLINE | Nếu tổng đài và hệ thống cùng ở mạng của xã (nút biên F34), bot vẫn chạy vì câu thoại ghi sẵn và nhận dạng cục bộ; nếu tổng đài không tới được hệ thống, tổng đài phát lời báo đã duyệt và chuyển hàng chờ người, không có bot. Bản giả lập chạy khi diễn tập. |

## Dữ liệu cá nhân

| Trường | Có phải dữ liệu cá nhân? | Lưu ở đâu | Ai được xem | Gửi ra nước ngoài? |
|---|---|---|---|---|
| Số điện thoại người gọi | Có | Kho liên lạc của F05 (băm trong nhật ký và phiên) | Cán bộ trực khi gọi lại; bộ gửi tin | Không |
| Âm thanh cuộc gọi | Có | Kho âm thanh của F20, có hạn lưu | `truc_xa`, `chi_huy` | Không |
| Bản phiên âm, trường đã xác nhận (vị trí, số người, số liên lạc tại chỗ) | Có | Hồ sơ cuộc gọi và sự vụ, số đã che trong văn bản | `truc_xa`, `chi_huy`, đội được giao (qua sự vụ) | Không |
| Giọng đọc của người ghi âm câu thoại | Có | Bộ âm thanh của kịch bản | Quản trị | Không; người đọc ký đồng ý |

## Tiêu chí thành công (Success Criteria) *(bắt buộc)*

### Kết quả đo được (Measurable Outcomes)

- **SC-001**: Trên bộ 200 cuộc gọi tổng hợp có nhãn, 0 cuộc có nhãn "có" hoặc "không rõ" bị phân thành "không" [Mục tiêu].
- **SC-002**: Sự vụ P1 tạm được tạo trong ≤ 10 giây sau câu trả lời sàng lọc ở phân vị 95 [Mục tiêu].
- **SC-003**: 0 cuộc gọi ở nhánh "có" hay "không rõ" do bot kết thúc, trên mọi kiểm thử, phát lại và diễn tập [Mục tiêu].
- **SC-004**: 0 câu phát ra ngoài kịch bản đã duyệt trên mọi kiểm thử, phát lại và diễn tập [Mục tiêu].
- **SC-005**: Bot dừng trong ≤ 2 giây sau khi cán bộ bấm nhận ở phân vị 95 [Mục tiêu].
- **SC-006**: Trong diễn tập thí điểm, đo trước và sau khi bật bot: thời gian từ lúc gọi tới lúc có sự vụ, thời gian chờ người của
  cuộc gọi giữ ở đầu hàng, tỉ lệ trường được người gọi sửa khi đọc lại theo từng trường; ghi kèm mã commit, không đặt ngưỡng
  [Mục tiêu].

## Phụ thuộc

- F20 — Đầu vào giọng nói: nhận dạng từng đoạn lời có độ tin cậy, kho âm thanh có hạn lưu, cờ "đọc lại" (PR #20).
- F05 — Cổng tiếp nhận đa kênh: hàm nhận tin, khóa idempotency, kho liên lạc (PR #23).
- F06 — Trích xuất: trích trường từ bản phiên âm đầy đủ; điểm bổ sung trường đã xác nhận sau trích xuất (PR #20).
- F09 — Gộp trùng: khóa "cùng phiên cuộc gọi" để mọi phần của một cuộc gọi vào cùng sự vụ (PR #20).
- F11 — Xếp ưu tiên: luật tính mạng mới cho câu sàng lọc "có" hoặc "không rõ" (PR #20).
- F01 — Miền và máy trạng thái: giá trị mới cho dấu hiệu "người báo xác nhận có nguy hiểm tính mạng, chưa rõ loại" (PR #17).
- F16 — Phản hồi người dân: mẫu biên nhận có mã phiếu (PR #24).
- F10 — Bằng chứng và kiểm chứng: danh sách cần gọi lại; mục của cuộc gọi nguy hiểm bị gác máy đứng đầu danh sách (PR #20).
- F18 — Lá chắn chính sách: luật phát câu thoại mới (PR #19).
- F02 — Nhật ký quyết định: các bản ghi `VOICE:*` (PR #18).
- F12 — Bàn trực: bảng giám sát cuộc gọi, mục gọi lại, cảnh báo P1 chưa có người nhận (PR #20).
- F26 — Xác thực và phân quyền: `truc_xa`, `chi_huy` nhận cuộc gọi; `chi_huy` duyệt kịch bản (PR #11).
- F08 — Vị trí: danh mục địa danh của địa bàn dùng cho đọc lại (PR #20).
- F30 — Kênh thật: cơ chế bật bộ nối thật có điều kiện và tin nhắn SMS mã phiếu (PR #35).
- F19 — Chế độ vận hành: giảm phiên khi DEGRADED (PR #10).
- F28 — Tuân thủ pháp lý: câu báo ghi âm, hạn lưu âm thanh, đồng ý của người đọc câu thoại (PR #20).
- F34 — Nút biên cấp xã: chạy bot trong mạng của xã khi mất kết nối (GĐ2+).
- Spec do người khác giữ (chỉ tham chiếu, không đặc tả lại ở đây; theo #2): F01, F02, F18 — PR #17, #18, #19 (Minh Ngô); F19, F26 — PR #10, #11
  (Hiếu Ngô).

## Ngoài phạm vi

- Mô hình nhận dạng giọng nói và đo tỉ lệ lỗi từ: F20.
- Hiểu tiếng dân tộc thiểu số: nghiên cứu tương lai; hiện tại cuộc gọi không hiểu được thì chuyển người.
- Đặt bot trên 112, 113, 114, 115: không; đường dây 113 khi có thỏa thuận là F36.
- Bot tự gọi ra, gọi lại tự động, điểm danh bằng cuộc gọi tự động.
- Đọc giọng nói tổng hợp cho câu tự do; nhận biết cảm xúc qua giọng nói.
- Trả lời câu hỏi thông tin chung (thời tiết, chính sách hỗ trợ): bot chỉ đề nghị chuyển người.

## Giả định (Assumptions)

- Tổng đài của ban chỉ huy (hoặc tổng đài đám mây của nhà cung cấp trong nước) cho phép điều khiển cuộc gọi từ hệ thống: báo cuộc
  gọi đến và trạng thái cán bộ, phát âm thanh, thu một đoạn lời, nhận phím, đưa cuộc gọi vào đầu hàng, chuyển cho một máy lẻ. Vai A
  xác nhận khi chọn nhà cung cấp.
- Ngưỡng tràn mặc định: hàng chờ từ 3 cuộc gọi trở lên `[Mục tiêu]`; cấu hình được theo đường dây.
- Số phiên bot đồng thời mặc định là 8 `[Mục tiêu]`, chỉnh theo năng lực máy chạy nhận dạng.
- Danh mục địa danh của địa bàn có tên thôn, xã sau sáp nhập (F08); âm thanh đọc tên được ghi sẵn hoặc tạo sẵn một lần rồi người
  nghe duyệt.
- Câu thoại do người thật đọc, chậm và rõ cho người lớn tuổi, có văn bản đồng ý.
- Tên sản phẩm đổi theo PR sửa hiến pháp; F31 không tự đổi.

## Hiện trạng (đối chiếu mã ngày 11/12/2026, commit dace1a6)

| AC-ID | Trạng thái | Bằng chứng (tệp:dòng, tên kiểm thử) | Việc còn lại |
|---|---|---|---|
| AC-F31-01 | Chưa | Chưa có bộ nối tổng đài hay gói thoại; kênh `hotline` đã có trong enum `backend/src/cuunan/domain/enums.py:12` | T013, T017 |
| AC-F31-02 | Chưa | — | T019, T028 |
| AC-F31-03 | Chưa | Bảy luật tính mạng đọc trường đã trích, chưa có luật cho câu sàng lọc `backend/src/cuunan/triage/scoring.py:74-112` | T020, T021, T024, T028, T030, T031, T032, T033, T034, T035, T036 |
| AC-F31-04 | Chưa | — | T039, T044, T046 |
| AC-F31-05 | Chưa | — | T049, T055 |
| AC-F31-06 | Chưa | Chưa có kho âm thanh (F20 tạo ở GĐ1) | T056, T059, T060 |
| AC-F31-07 | Chưa | — | T014, T017 |
| AC-F31-08 | Chưa | — | T015, T018 |
| AC-F31-09 | Chưa | — | T016, T017 |
| AC-F31-10 | Chưa | — | T022, T029 |
| AC-F31-11 | Chưa | — | T023, T028, T029 |
| AC-F31-12 | Chưa | — | T025, T036 |
| AC-F31-13 | Chưa | — | T026, T037 |
| AC-F31-14 | Chưa | Cảnh báo P1 quá hạn chạy trong `tick` `backend/src/cuunan/service/center.py:757-780`, chưa biết cuộc gọi đang chờ | T027, T038 |
| AC-F31-15 | Chưa | Sự vụ thiếu vị trí vào `NEED_INFO` `backend/src/cuunan/service/center.py:298-299` | T040, T044, T045 |
| AC-F31-16 | Chưa | — | T041, T046 |
| AC-F31-17 | Chưa | Biên nhận gửi khi có sự vụ mới `backend/src/cuunan/service/center.py:367-372` | T042, T048 |
| AC-F31-18 | Chưa | — | T043, T035, T047 |
| AC-F31-19 | Chưa | — | T050, T053 |
| AC-F31-20 | Chưa | — | T051, T054 |
| AC-F31-21 | Chưa | — | T052, T055 |
| AC-F31-22 | Chưa | — | T057, T059, T060 |
| AC-F31-23 | Chưa | — | T058, T061 |
| AC-F31-24 | Chưa | — | T062, T066, T067 |
| AC-F31-25 | Chưa | — | T062, T063, T065, T068, T080 |
| AC-F31-26 | Chưa | — | T064, T065 |
| AC-F31-27 | Chưa | — | T069, T072, T073 |
| AC-F31-28 | Chưa | — | T006, T009, T070, T075, T076 |
| AC-F31-29 | Chưa | — | T071, T074 |

Ghi chú đối chiếu:

- Đọc mã ở `backend/` và `web/` của commit dace1a6 (nhánh `docs/tong-the`). Chưa có thư mục `backend/src/cuunan/voice/`; chưa có bộ
  nhận dạng giọng nói, kho âm thanh hay cờ "đọc lại" (F20 tạo ở GĐ1). Kịch bản S1 có bản ghi cuộc gọi dạng văn bản đã phiên âm sẵn,
  đi qua trình phát lại với kênh `hotline`.
- Sáu giá trị hiện có của enum `Hazard` (`backend/src/cuunan/domain/enums.py:24-30`) không có giá trị nào cho câu trả lời
  "có" ở câu sàng lọc khi chưa rõ loại nguy hiểm; F31 cần chủ F01 thêm một giá trị.
- Kiểm thử hiện có liên quan: `backend/tests/test_api.py`, `backend/tests/policy/` (POL-002).
