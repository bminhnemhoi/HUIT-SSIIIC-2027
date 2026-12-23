# F05 — Cổng tiếp nhận đa kênh

<!--
  Spec của F05 theo mẫu dự án (.specify/templates/overrides/spec-template.md).
  Quy ước: docs/FEATURES.md mục 5. Tự kiểm: python tools/check_specs.py --strict specs/005-multichannel-intake
  Spec không chứa tên công nghệ; công nghệ và đường dẫn mã nằm ở plan.md (trừ mục "Hiện trạng").
-->

**Mã tính năng**: F05
**Mô-đun**: M1 (Cổng công dân)
**Giai đoạn**: GĐ0 + GĐ1
**Cỡ**: M
**Vai phụ trách**: Vai B (cổng tiếp nhận, kho dữ liệu cá nhân, bộ nối kênh); phối hợp Vai D (form người dân), Vai E (kiểm thử, cập nhật bot giả lập, diễn tập), Vai A (chốt loại bot, câu chữ mẫu xác nhận, dữ liệu cá nhân)
**Nhánh spec**: `spec/F05-multichannel-intake`
**Thư mục**: `specs/005-multichannel-intake/`
**Ngày tạo**: 2026-12-10
**Trạng thái**: Nháp
**Chủ spec**: Tiến (theo #2)
**Đầu vào**: `docs/FEATURES.md` mục 1, 2 và 3 (F05); hiến pháp `.specify/memory/constitution.md` (nguyên tắc I, II, V, VI, VII, VIII, XII); ADR-0006 (chạy ngoại tuyến); `docs/kien-truc/README.md` mục 2; bản idea thống nhất #13; giả định về F05 trong các spec đã viết: F01 (PR #17), F04, F06, F07, F08, F09, F12, F20, F21, F24, F27 (PR #20), F18 (PR #19)

## Tóm tắt

F05 là cửa vào duy nhất của mọi lời kêu cứu: form web của người dân, bot nhắn tin, tin nhắn SMS, cuộc gọi do cán bộ
trực nhập tay, và trình phát lại kịch bản. Cổng làm năm việc theo thứ tự, không việc nào cần mô hình ngôn ngữ:

1. nhận và kiểm tin (không rỗng, đúng kênh, đúng người được dùng kênh đó);
2. bỏ qua bản gửi lặp của cùng một tin (khóa idempotency);
3. tách số điện thoại sang kho dữ liệu cá nhân, chỉ chuyển khóa tham chiếu đi tiếp;
4. lưu bản đã che và ghi nhật ký;
5. trả mã phiếu ngay cho người gửi, rồi giao tin cho bộ điều phối (F03).

GĐ0 (Vòng Loại 12/12/2026, đóng băng mã 16:00 11/12) đã có form web, tách số, mã phiếu và tra cứu. Demo chạy OFFLINE
nên bot, vốn cần Internet, không nằm trong đường demo. Việc GĐ0 là bịt bốn chỗ hở so với danh mục:

- mẫu tin xác nhận chưa có câu "chưa phải xác nhận cứu hộ";
- chưa có khóa idempotency, nên một cập nhật bot nhận hai lần sẽ thành hai tin;
- tiêu chí "bot mất kết nối thì form web cục bộ vẫn chạy" chưa có kiểm thử chặn mạng ngoài tương ứng;
- chưa đo thời gian trả mã phiếu.

GĐ1 (Chung kết 08/01/2027) thêm:

- mã phiếu cấp trước mọi bước AI, cho từng người báo, kể cả khi tin được gộp vào sự vụ có sẵn;
- hàng đợi bền, không mất tin khi máy chủ khởi động lại hay khi tin đổ về dồn dập;
- form công khai không được tự chọn kênh hay giờ nhận, và không thấy mức ưu tiên;
- bộ nối bot nhắn tin chạy long polling và bộ nối SMS, mỗi bộ nối có bản giả lập;
- form đủ: nút gửi vị trí kèm độ chính xác, dán đường dẫn bản đồ, ô ảnh tùy chọn, gửi lại khi rớt mạng;
- cán bộ trực nhập tay cuộc gọi;
- khóa tham chiếu số điện thoại không dò ngược được khi không có khóa bí mật.

## Clarifications

### Phiên 2026-12-10

- H: Mã phiếu thuộc về tin hay về sự vụ? → Đ: GĐ0 giữ như mã hiện tại: mã cấp khi tạo sự vụ, tin gộp vào sự vụ có
  sẵn nhận mã của sự vụ đó. GĐ1 đổi thành mã của từng lần tiếp nhận: mã cấp ngay khi lưu tin, trước mọi bước AI; khi
  tin được gộp, mã trỏ tới sự vụ; mã của tin đầu tiên là mã chính hiển thị trên bàn trực; khi tách cụm (F09), mã đi theo
  tin nên người báo không phải đổi mã. Căn cứ: danh mục F05 ("trả mã phiếu ngay mà không cần AI"); mỗi người báo phải
  tra cứu được bằng mã của chính mình; ba người thân báo cùng một hộ không được dùng chung một mã.
- H: Bot nào ở GĐ0? → Đ: Không bot nào nằm trong đường demo 12/12 vì demo chạy OFFLINE (ADR-0006). GĐ0 chỉ làm phần
  chung của cổng mà mọi bot dùng: khóa idempotency theo kênh và mã cập nhật, kiểm bằng cập nhật bot giả lập. Bộ nối bot
  thật ở GĐ1; chọn loại bot (Telegram hay Zalo Bot) theo câu trả lời của trưởng nhóm và người giữ bot ở #2. Mọi bộ nối
  có bản giả lập dùng được khi không có mạng.
- H: "Không bao giờ bỏ tin khi quá tải" nghĩa là gì? → Đ: Mọi tin đã tới cổng được lưu trước khi cổng trả lời. Khi
  phía sau chậm, tin xếp hàng chứ không bị từ chối. Tin dài hơn giới hạn xử lý vẫn được lưu nguyên văn, chỉ phần đầu
  đưa vào trích xuất, kèm cờ "tin bị cắt khi xử lý". Tin nghi gửi lặp vẫn được lưu và gắn cờ, không bị xóa. Cổng chỉ từ
  chối tin rỗng hoặc tin từ kênh mà người gửi không được dùng.
- H: Form công khai có được chọn kênh và giờ nhận không? → Đ: Không. Kênh và giờ nhận do máy chủ đặt. Kênh `replay`
  chỉ đến từ trình phát lại (F04); kênh tổng đài và nhập tay chỉ từ người đã đăng nhập vai `truc_xa`. Trả lời của form
  công khai chỉ gồm mã phiếu, câu xác nhận và nhãn tin tự động; không có mức ưu tiên, trạng thái nội bộ hay mã sự vụ,
  để người gửi không dò được cách xếp mức. Thay đổi này ở GĐ1 vì kiểm thử hiện có đọc mã sự vụ từ trả lời (xem Hiện trạng).

## Kịch bản người dùng và kiểm thử (User Scenarios & Testing) *(bắt buộc)*

Vai trò: người dân, người thân báo hộ, giám khảo nhắn thử (dùng form như người dân), cán bộ trực bàn xã (`truc_xa`)
nhập tay cuộc gọi. Mọi tin, mã phiếu và số điện thoại trong spec là dữ liệu tổng hợp.

### User Story 1 — Người dân gửi tin qua form và nhận mã phiếu ngay [GĐ0] (Ưu tiên story: Cao)

**Vai trò người dùng**: người dân, người thân báo hộ, giám khảo nhắn thử

Người đang kẹt hay người thân ở xa mở form trên điện thoại, gõ vài dòng, có thể để lại số điện thoại, bấm gửi. Họ
cần biết ngay tin đã tới nơi và có một mã để tra cứu, nhưng không được hiểu nhầm rằng đội cứu hộ đã nhận việc.

**Vì sao ưu tiên này**: form web là kênh duy nhất chạy được trong demo OFFLINE và là kênh giám khảo dùng để nhắn thử.
Một câu xác nhận sai ("đã nhận yêu cầu cứu hộ") có thể khiến người dân ngồi chờ thay vì tìm cách khác.

**Kiểm thử độc lập**: gửi một tin tổng hợp qua điểm nhận của form ở chế độ OFFLINE, đọc trả lời, đọc kho tin và nhật ký.

**Kịch bản chấp nhận**:

1. **AC-F05-01** (tiêu chí 1 của danh mục) — **Given** người dân gửi tin qua form web, **When** cổng nhận, **Then** mã phiếu được trả trong p95 ≤ 5 giây `[Mục tiêu]` kèm câu "Đã ghi nhận, chưa phải xác nhận cứu hộ" và nhãn tin tự động. GĐ0 đo trên laptop demo ở chế độ OFFLINE, trích xuất bằng bộ quy tắc; GĐ1 đo ở mọi chế độ vì mã cấp trước bước AI.
2. **AC-F05-03** (tiêu chí 3) — **Given** tin chứa số điện thoại "0900000123", hoặc số được nhập ở ô số điện thoại, **When** lưu, **Then** tin chuyển vào luồng xử lý chỉ có khóa tham chiếu; số thô chỉ nằm trong kho dữ liệu cá nhân, không có trong văn bản tin đã lưu, nhật ký hay dữ liệu bàn trực nhận.
3. **AC-F05-04** (tiêu chí 4) — **Given** bot mất kết nối (máy demo không có mạng ngoài), **When** người dùng gửi qua form web cục bộ, **Then** tin vẫn vào hàng đợi và có mã phiếu; kiểm thử chặn mọi yêu cầu ra Internet ghi nhận 0 yêu cầu ra ngoài.

---

### User Story 2 — Một tin gửi lặp chỉ thành một tin [GĐ0] (Ưu tiên story: Cao)

**Vai trò người dùng**: người dân (qua bot), hệ thống bot

Bot nhắn tin có thể giao cùng một cập nhật hai lần khi mạng chập chờn; người dân có thể bấm gửi hai lần. Một tin bị
nhân đôi làm phồng bộ đếm, có thể sinh hai sự vụ và làm bàn trực mất thời gian gộp tay.

**Vì sao ưu tiên này**: tiêu chí 2 của danh mục. Khóa idempotency là phần chung mà mọi bộ nối bot ở GĐ1 dựa vào; làm ở
GĐ0 thì GĐ1 chỉ còn viết bộ nối.

**Kiểm thử độc lập**: đưa vào cổng hai cập nhật bot giả lập cùng mã cập nhật; đếm tin trong kho và bản ghi nhật ký.

**Kịch bản chấp nhận**:

1. **AC-F05-02** (tiêu chí 2) — **Given** bot nhận cùng một cập nhật hai lần (cùng `update_id`), **When** cổng xử lý, **Then** chỉ một `RawMessage` được tạo; lần thứ hai trả lại đúng mã phiếu của lần đầu và nhật ký có một bản ghi "tin lặp" thay cho bản ghi nhận tin thứ hai.
2. **AC-F05-05** — **Given** hai cập nhật cùng số `update_id` nhưng đến từ hai kênh khác nhau, **When** cổng xử lý, **Then** hai tin được tạo, vì khóa idempotency gồm cả kênh.

---

### User Story 3 — Mã phiếu cho từng người báo, không mất tin khi dồn dập [GĐ1] (Ưu tiên story: Cao)

**Vai trò người dùng**: người dân, người thân báo hộ

Đêm lũ, hàng trăm tin tới trong vài phút, mô hình ngôn ngữ có thể chậm hay lỗi, máy chủ có thể phải khởi động lại. Ba
người con ở ba nơi cùng báo cho một bà cụ. Mỗi người cần mã của mình ngay, và không tin nào được mất.

**Vì sao ưu tiên này**: một tin mất là một người có thể bị bỏ lại. Mã phiếu chờ AI chạy xong thì người dân có thể đợi
lâu rồi gửi lại, làm tin trùng tăng thêm.

**Kiểm thử độc lập**: chạy cổng với mô hình giả lập chậm và lỗi, gửi dồn 50 tin, khởi động lại máy chủ giữa chừng; đếm tin,
mã phiếu và thứ tự xử lý.

**Kịch bản chấp nhận**:

1. **AC-F05-06** — **Given** mô hình ngôn ngữ chậm 30 giây mỗi tin, **When** 20 tin tới form trong 10 giây, **Then** mỗi tin có mã phiếu trong ≤ 5 giây `[Mục tiêu]`, cả 20 tin được lưu, và bước xử lý sau lấy tin theo thứ tự đến.
2. **AC-F05-07** — **Given** ba người thân dùng ba số khác nhau báo cùng một hộ, **When** ba tin được gộp vào một sự vụ, **Then** mỗi người có mã phiếu riêng, tra cứu mã nào cũng ra trạng thái của cùng sự vụ, và bàn trực hiện mã chính là mã của tin đến đầu tiên.
3. **AC-F05-08** — **Given** 5 tin đã lưu nhưng chưa xử lý xong, **When** máy chủ khởi động lại, **Then** sau khi lên lại cả 5 tin được xử lý tiếp, không tin nào mất và không tin nào được xử lý hai lần.
4. **AC-F05-09** — **Given** một tin dài 6.000 ký tự, **When** cổng nhận, **Then** tin được lưu nguyên văn (đã che số), chỉ phần đầu đi vào trích xuất, sự vụ mang cờ "tin bị cắt khi xử lý", và bàn trực xem được nguyên văn.
5. **AC-F05-10** — **Given** cùng một số điện thoại gửi 30 tin trong 1 phút, **When** cổng nhận, **Then** cả 30 tin được lưu; từ tin vượt ngưỡng đặt trước, tin mang cờ "nghi gửi lặp" và được xử lý sau tin thường; không tin nào bị xóa, và tin có dấu hiệu nguy hiểm tính mạng trong số đó vẫn đi tiếp ngay.
6. **AC-F05-11** — **Given** form công khai gửi kèm kênh `replay` hoặc giờ nhận lùi hai ngày, **When** cổng nhận, **Then** kênh khác `web` bị từ chối với thông báo tiếng Việt, giờ nhận do máy chủ đặt, và trả lời chỉ có mã phiếu, câu xác nhận, nhãn tin tự động.
7. **AC-F05-21** — **Given** triển khai có khóa bí mật riêng, **When** cùng một số điện thoại gửi hai tin, **Then** hai tin có cùng khóa tham chiếu, khóa đó khác giá trị băm không khóa của số, và ở chế độ ONLINE máy chủ từ chối khởi động khi thiếu khóa bí mật.

---

### User Story 4 — Bot nhắn tin và SMS đi qua cùng một cổng [GĐ1] (Ưu tiên story: Trung bình)

**Vai trò người dùng**: người dân, người thân báo hộ

Người dân quen nhắn qua ứng dụng nhắn tin hơn là mở form. Khi mạng dữ liệu yếu, SMS là đường còn lại. Mỗi kênh có một
bộ nối riêng nhưng mọi tin đi qua cùng năm bước của cổng.

**Vì sao ưu tiên này**: tăng số người báo được, nhưng demo không phụ thuộc vào nó, nên mức Trung bình. Bot chạy long
polling nên không cần địa chỉ công khai; mọi bộ nối có bản giả lập để kiểm thử và diễn tập khi không có mạng.

**Kiểm thử độc lập**: chạy bộ nối với máy chủ bot giả lập và cổng SMS giả lập; gửi văn bản, ảnh, vị trí ghim, tin thoại;
ngắt mạng giữa chừng.

**Kịch bản chấp nhận**:

1. **AC-F05-12** — **Given** bộ nối bot nối với máy chủ bot giả lập, **When** nhận một cập nhật văn bản, một ảnh và một vị trí ghim, **Then** mỗi cập nhật thành một tin đúng kênh; vị trí ghim thành tọa độ "người dân tự gửi" chuyển cho F08; ảnh chuyển cho F21; mỗi người gửi nhận mã phiếu qua đúng kênh đó.
2. **AC-F05-13** — **Given** bộ nối bot mất mạng 10 phút trong khi máy chủ bot giữ 7 cập nhật, **When** có mạng lại, **Then** bộ nối lấy tiếp từ cập nhật cuối đã xác nhận: đủ 7 tin, không thiếu, không trùng.
3. **AC-F05-14** — **Given** một SMS tới cổng SMS giả lập, **When** cổng xử lý, **Then** một tin kênh `sms` được tạo và tin trả lời mã phiếu là văn bản không dấu dài tối đa 160 ký tự theo mẫu của F16.
4. **AC-F05-15** — **Given** một tin thoại tới bot khi trưởng nhóm chưa duyệt kênh thoại, **When** cổng nhận, **Then** tin được lưu dạng tệp đính kèm, người gửi nhận mẫu "chưa nghe được tin thoại, vui lòng nhắn chữ", và bàn trực thấy tin có đính kèm thoại.

---

### User Story 5 — Form người dân đủ dùng trên điện thoại yếu [GĐ1] (Ưu tiên story: Trung bình)

**Vai trò người dùng**: người dân, người thân báo hộ

Vị trí là thứ hay thiếu nhất. Người đang kẹt có thể bấm một nút để gửi vị trí; người thân ở xa có thể dán đường dẫn
bản đồ mà người nhà gửi cho họ. Mạng yếu thì gửi có thể rớt, và nội dung đã gõ không được mất.

**Vì sao ưu tiên này**: tin có tọa độ đi thẳng vào bản đồ, không phải hỏi lại (F08). Mức Trung bình vì GĐ0 đã có form
gõ chữ chạy được.

**Kiểm thử độc lập**: kiểm thử trình duyệt trên khung 360 px với mạng 3G giả lập: cho phép và từ chối vị trí, dán các
dạng đường dẫn, rớt mạng khi gửi.

**Kịch bản chấp nhận**:

1. **AC-F05-16** — **Given** người dân bấm "Gửi vị trí của tôi" và cho phép trình duyệt đọc vị trí, **When** gửi, **Then** tin mang tọa độ kèm độ chính xác (mét) và nguồn "người dân tự gửi"; khi người dân từ chối, form vẫn gửi được và gợi ý ghi thôn, xã, một mốc gần nhà.
2. **AC-F05-17** — **Given** người dân dán đường dẫn bản đồ có tọa độ hoặc cặp số "13.0912, 109.2345" vào nội dung, **When** gửi, **Then** cổng giữ nguyên đường dẫn trong văn bản đã lưu (không che nhầm thành số điện thoại, không cắt), bước định vị (F08) ra tọa độ đó, và cổng không mở đường dẫn rút gọn hay gọi mạng.
3. **AC-F05-18** — **Given** người dùng chọn "Tôi báo giúp người thân", **When** gửi, **Then** tin mang loại người gửi là người thân, nên quy tắc I5 về tin báo hộ áp dụng cho sự vụ.
4. **AC-F05-19** — **Given** khung 360 px và mạng 3G giả lập, **When** mở form rồi gửi lúc mạng rớt, **Then** form tải xong trong ≤ 3 giây `[Mục tiêu]`, nội dung đã gõ còn nguyên, có nút "Gửi lại", và lần gửi lại dùng cùng khóa idempotency nên không sinh tin thứ hai.

---

### User Story 6 — Cán bộ trực nhập tay cuộc gọi [GĐ1] (Ưu tiên story: Trung bình)

**Vai trò người dùng**: cán bộ trực bàn xã (`truc_xa`)

Nhiều người, nhất là người già, gọi thẳng cho cán bộ xã. Cán bộ cần ghi cuộc gọi vào cùng hàng đợi trong vài giây,
không phải chép lại vào sổ.

**Vì sao ưu tiên này**: không có đường này thì các cuộc gọi nằm ngoài hệ thống và bị đếm thiếu. Mức Trung bình vì cần
đăng nhập theo vai (F26).

**Kiểm thử độc lập**: đăng nhập vai `truc_xa`, nhập một cuộc gọi kèm số người gọi; thử lại bằng vai khác.

**Kịch bản chấp nhận**:

1. **AC-F05-20** — **Given** cán bộ vai `truc_xa` đã đăng nhập, **When** nhập nội dung một cuộc gọi kèm số người gọi, **Then** một tin kênh tổng đài được tạo với tác nhân là người đó, số vào kho dữ liệu cá nhân, và mã phiếu hiện để cán bộ đọc cho người gọi; người không đăng nhập hoặc vai khác bị từ chối.

---

### Trường hợp biên (Edge Cases)

- **Tin rỗng hoặc chỉ có khoảng trắng**: từ chối với thông báo tiếng Việt; không lưu, không cấp mã.
- **Trang người dân mở qua địa chỉ không an toàn** (không phải HTTPS, không phải máy cục bộ): trình duyệt không cho đọc
  vị trí, nên form ẩn nút "Gửi vị trí của tôi" và hiện gợi ý ghi thôn, xã, mốc gần nhà.
- **Quá 10 ảnh trong một tin** (giới hạn của F21): form chặn trước; nếu phần ảnh vẫn bị từ chối, phần chữ vẫn được gửi.
- **Tin chỉ có số điện thoại**: lưu, cấp mã; sự vụ thiếu vị trí và tình trạng đi vào `NEED_INFO`, F16 gửi mẫu hỏi lại.
- **Tin có nhiều số điện thoại** (số mình và số người kẹt): mọi số được che; khóa liên lạc là số ở ô nhập riêng nếu có,
  nếu không là số đầu tiên trong tin. Số còn lại vẫn nằm trong kho dữ liệu cá nhân, gắn với tin.
- **Số máy bàn, số viết tách nhóm, họ tên**: GĐ0 chỉ che số di động; che số máy bàn và họ tên thuộc F06 và F18. Đây là
  giới hạn đã biết, không phải ngoại lệ chấp nhận lâu dài.
- **Cùng nội dung gửi qua hai kênh** (form và bot): hai tin khác nhau, hai mã phiếu; việc gộp là của F09.
- **Bấm gửi hai lần ở form**: GĐ0 tạo hai tin (F09 gộp). GĐ1 form gửi kèm khóa idempotency nên chỉ một tin (AC-F05-19).
- **Bot giao cập nhật đã sửa** (người dân sửa tin đã gửi): lưu thành tin mới tham chiếu tin cũ; không ghi đè tin cũ.
- **Tin của trình phát lại**: kênh `replay`, đi cùng năm bước; tin phản hồi của sự vụ phát lại không bao giờ ra kênh
  thật (F04, F16).
- **Máy chủ đầy bộ nhớ hoặc ổ đĩa**: cổng trả lỗi "hệ thống đang quá tải, vui lòng gọi 112" thay vì trả mã phiếu giả;
  không bao giờ trả mã phiếu cho tin chưa lưu.
- **Giờ trên điện thoại người dân sai**: giờ nhận luôn là giờ máy chủ; giờ do kênh báo (nếu có) chỉ được lưu để tham khảo.
- **Mã phiếu trùng**: mã sinh ngẫu nhiên và kiểm trùng trước khi cấp; không mã nào được cấp lại cho tin khác.
- **Dò mã phiếu**: tra cứu chỉ trả trạng thái công khai, không có thông tin người khác; GĐ1 giới hạn số lần tra theo
  thiết bị để chặn dò mã (F16).

## Yêu cầu (Requirements) *(bắt buộc)*

### Yêu cầu chức năng (Functional Requirements)

- **FR-001** [GĐ0]: Cổng PHẢI là điểm vào duy nhất của mọi kênh (form, bot, SMS, tổng đài, phát lại) và PHẢI làm đủ năm
  bước theo thứ tự: kiểm tin, kiểm idempotency, tách số điện thoại, lưu và ghi nhật ký, trả mã phiếu rồi giao cho bộ
  điều phối. Không bước nào của cổng được gọi mô hình ngôn ngữ (AC-F05-01).
- **FR-002** [GĐ0]: Tin xác nhận trả cho người gửi PHẢI dùng mẫu đã duyệt, có câu "Đã ghi nhận, chưa phải xác nhận cứu
  hộ", mã phiếu và nhãn tin tự động (AC-F05-01).
- **FR-003** [GĐ0]: Cổng PHẢI bỏ qua bản gửi lặp theo khóa idempotency gồm kênh và mã cập nhật (hoặc khóa do form gửi
  kèm), trả lại mã phiếu của lần đầu và ghi một bản ghi "tin lặp" (AC-F05-02, AC-F05-05).
- **FR-004** [GĐ0]: Số điện thoại trong tin và ở ô nhập riêng PHẢI được tách sang kho dữ liệu cá nhân trước khi lưu
  tin; tin, nhật ký và mọi bước sau chỉ thấy khóa tham chiếu (AC-F05-03).
- **FR-005** [GĐ0]: Form web PHẢI chạy từ máy demo, không phụ thuộc kênh hay dịch vụ bên ngoài (AC-F05-04).
- **FR-006** [GĐ1]: Cổng PHẢI cấp mã phiếu cho từng lần tiếp nhận ngay khi lưu tin, trước mọi bước AI; mã trỏ tới sự vụ
  khi tin được gộp; mã của tin đầu là mã chính của sự vụ; tách cụm không đổi mã của tin (AC-F05-06, AC-F05-07).
- **FR-007** [GĐ1]: Tin đã nhận PHẢI được lưu bền trước khi cổng trả lời, xếp hàng theo thứ tự đến và xử lý đúng một lần,
  kể cả khi máy chủ khởi động lại (AC-F05-06, AC-F05-08).
- **FR-008** [GĐ1]: Cổng KHÔNG ĐƯỢC bỏ tin vì quá tải, vì quá dài hay vì nghi gửi lặp; tin dài được lưu nguyên văn và
  cắt khi xử lý kèm cờ; tin nghi gửi lặp được gắn cờ và xếp sau, trừ tin có dấu hiệu nguy hiểm tính mạng (AC-F05-09,
  AC-F05-10).
- **FR-009** [GĐ1]: Kênh và giờ nhận PHẢI do máy chủ đặt. Kênh `replay` chỉ nhận từ trình phát lại; kênh tổng đài chỉ
  nhận từ người vai `truc_xa`. Trả lời cho form công khai KHÔNG ĐƯỢC chứa mức ưu tiên, trạng thái nội bộ hay mã sự vụ
  (AC-F05-11, AC-F05-20).
- **FR-010** [GĐ1]: Mỗi bộ nối kênh (bot nhắn tin, SMS) PHẢI có bản giả lập chạy không cần mạng, PHẢI nhớ vị trí cập
  nhật cuối đã xác nhận để không thiếu, không trùng sau khi mất mạng, và PHẢI đưa tin vào cổng như mọi kênh (AC-F05-12,
  AC-F05-13, AC-F05-14).
- **FR-011** [GĐ1]: Vị trí ghim từ bot và vị trí từ nút "Gửi vị trí của tôi" PHẢI được chuyển cho F08 dưới dạng tọa độ
  "người dân tự gửi" kèm độ chính xác nếu có. Đường dẫn bản đồ trong nội dung PHẢI được giữ nguyên văn để F08 đọc; cổng
  KHÔNG ĐƯỢC mở đường dẫn hay gọi mạng (AC-F05-12, AC-F05-16, AC-F05-17).
- **FR-012** [GĐ1]: Ảnh và tin thoại PHẢI được lưu dạng tệp đính kèm và chuyển cho F21, F20; khi kênh thoại chưa được
  duyệt, người gửi nhận mẫu xin nhắn chữ (AC-F05-12, AC-F05-15).
- **FR-013** [GĐ1]: Form PHẢI giữ nội dung khi gửi thất bại, có nút gửi lại dùng cùng khóa idempotency, có lựa chọn
  "Tôi báo giúp người thân" và ô ảnh tùy chọn ghi rõ "ảnh không bắt buộc" (AC-F05-18, AC-F05-19).
- **FR-014** [GĐ1]: Khóa tham chiếu số điện thoại PHẢI không dò ngược được nếu không có khóa bí mật của triển khai; cùng
  một số trong cùng triển khai vẫn cho cùng một khóa để F09 gộp được (AC-F05-21).

### Thực thể chính (Key Entities)

- **Tin gốc (`RawMessage`)**: một lần tiếp nhận từ một kênh; văn bản đã che số, kênh, giờ nhận của máy chủ, loại người
  gửi, khóa liên lạc, mã nguồn (mã cập nhật của bot, mã tin kịch bản), tệp đính kèm.
- **Biên nhận tiếp nhận (`IntakeReceipt`) (mới), GĐ1**: mã phiếu, mã tin, thời điểm cấp, sự vụ đang trỏ tới (rỗng cho tới
  khi gộp), cờ "mã chính của sự vụ".
- **Cập nhật kênh (`ChannelUpdate`) (mới), GĐ1**: dữ liệu một bộ nối đưa vào cổng: kênh, mã cập nhật, văn bản, vị trí ghim,
  tệp đính kèm, số liên lạc của người gửi; chưa che số, chỉ sống trong bộ nhớ của cổng.
- **Kho dữ liệu cá nhân**: ánh xạ khóa tham chiếu sang số thật; tách khỏi kho tin.

## Hợp đồng dữ liệu vào/ra

| Hướng | Hợp đồng | Trường dùng | Kiểm tra ngữ nghĩa |
|---|---|---|---|
| Vào | `ChannelUpdate` (mới), GĐ1 | kênh, mã cập nhật, văn bản, vị trí ghim, đính kèm, số người gửi | Có ít nhất văn bản, vị trí hoặc đính kèm; mã cập nhật bắt buộc với kênh bot và SMS |
| Ra | `RawMessage` | `channel`, `received_at`, `text` (đã che), `sender_kind`, `contact_ref`, `source_ref`, `attachments` | Giờ nhận có múi giờ (đã có); văn bản không chứa số di động thô; `contact_ref` dạng tham chiếu, không phải số |
| Ra | `IntakeReceipt` (mới), GĐ1 | mã phiếu, mã tin, sự vụ, cờ mã chính | Mã duy nhất; mỗi tin đúng một biên nhận |
| Ra | `CitizenMessage` | `template_id` = mẫu xác nhận, `ticket_code`, `body_vi`, `automated` | Chỉ mẫu đã duyệt; có câu "chưa phải xác nhận cứu hộ" và nhãn tin tự động |
| Ra | `DecisionLogEntry` | `MSG:RECEIVED` (đã có), `MSG:DUPLICATE` (mới), `MSG:TRUNCATED` (mới, GĐ1) | Một bản ghi cho mỗi tin nhận hoặc bỏ qua; không chứa số thô |

## Trạng thái nghiệp vụ chạm tới

F05 không đổi trạng thái sự vụ nào. Tin cổng giao cho bộ điều phối (F03) mới khởi đầu luồng tạo hoặc cập nhật sự vụ
(`RECEIVED` → `NORMALISED` → …, theo F01). Cổng chỉ tạo tin gốc, biên nhận và bản ghi nhật ký.

| Từ | Sang | Ai được làm | Ghi chú |
|---|---|---|---|
| — | `RECEIVED` | hệ thống (F03, sau khi cổng giao tin) | F05 không tự tạo sự vụ; tin lặp không khởi luồng mới |

## Bất biến liên quan

| Mã | Cách F05 giữ | Kịch bản kiểm |
|---|---|---|
| AG3 | Tin xác nhận cho người gửi chỉ dùng mẫu đã duyệt, qua cổng chính sách POL-002 | AC-F05-01 |
| AG6 | Tách số điện thoại trước khi lưu và trước mọi bước AI; khóa tham chiếu không dò ngược được (GĐ1) | AC-F05-03, AC-F05-21 |
| AG7 | Form chạy từ máy demo; bộ nối có bản giả lập; mọi bước cổng chạy OFFLINE | AC-F05-04 |
| AG8 | Ngưỡng thời gian và tải chưa đo đều mang nhãn mục tiêu | AC-F05-01, AC-F05-06 |
| I5 | Ghi đúng loại người gửi "người thân" để phép kiểm tin báo hộ áp dụng | AC-F05-18 |
| I7 | Cổng không chuyển trạng thái; mọi chuyển trạng thái sau đó đi qua hàm chuyển trung tâm | — (F01) |

## Vai trò của LLM

- **LLM làm gì**: không gì. Không bước nào của cổng gọi mô hình ngôn ngữ; trích xuất là việc của F07 sau khi cổng đã trả
  mã phiếu.
- **LLM KHÔNG làm gì**: không quyết tin nào được nhận, không soạn tin xác nhận, không đọc số điện thoại thô.
- **Khi LLM lỗi hoặc chậm**: cổng không bị ảnh hưởng (GĐ1 bảo đảm bằng mã cấp trước AI; GĐ0 dùng bộ quy tắc trong demo).

## Hành động có hậu quả và người phê duyệt

| Hành động | Ai đề xuất | Ai phê duyệt | Luật chính sách | Ghi nhật ký |
|---|---|---|---|---|
| Gửi tin xác nhận mã phiếu cho người gửi | hệ thống (cổng) | Không cần, mẫu đã duyệt sẵn | POL-002 | `OUTBOX` |
| Lưu số điện thoại vào kho dữ liệu cá nhân | hệ thống (cổng) | Không cần; cổng chỉ lưu số người dân tự gửi | — | `MSG:RECEIVED` (chỉ đếm số đã che) |
| Nhập tay cuộc gọi (GĐ1) | cán bộ `truc_xa` | Chính người nhập (có danh tính) | — | `MSG:RECEIVED` mang mã người nhập |

## Hành vi theo chế độ vận hành

| Chế độ | Hành vi |
|---|---|
| ONLINE | Mọi kênh mở: form, bot, SMS, nhập tay, phát lại. Mã phiếu trả ngay; tin xác nhận đi qua kênh của người gửi. |
| DEGRADED | Bộ nối bot và SMS có thể trễ; cổng vẫn nhận và xếp hàng mọi tin; tin xác nhận ra kênh ngoài được xếp chờ (F16). |
| OFFLINE | Form cục bộ, nhập tay và phát lại vẫn chạy đủ năm bước. Bộ nối bot và SMS tạm dừng nhưng giữ vị trí cập nhật cuối để lấy tiếp khi có mạng. Không yêu cầu nào ra Internet. |

## Dữ liệu cá nhân

| Trường | Có phải dữ liệu cá nhân? | Lưu ở đâu | Ai được xem | Gửi ra nước ngoài? |
|---|---|---|---|---|
| Số điện thoại người gửi và số trong tin | Có | Kho dữ liệu cá nhân, tham chiếu bằng `contact_ref` | Bàn trực khi gọi lại, đội được giao (F12, F15) | Không |
| Khóa tham chiếu `contact_ref` | Có thể, nếu dò ngược được | Tin gốc, yêu cầu đã trích | Mã nội bộ; không trả cho bàn trực | Không. GĐ1 dùng khóa bí mật nên không dò ngược được |
| Văn bản tin (đã che số di động) | Có thể: họ tên, địa chỉ, sức khỏe | Kho tin | Bàn trực, đội được giao | Chỉ qua F07 sau khi che, theo POL-003 |
| Tọa độ người dân tự gửi | Có, nhạy cảm (Nghị định 356/2025 Điều 4 khoản 1 điểm h, theo #13 mục 6.3); chỉ thu khi người dân bấm nút, căn cứ khẩn cấp | Tin gốc, sự vụ | Bàn trực, đội được giao | Không |
| Ảnh, tin thoại | Có | Kho tệp đính kèm cục bộ | Bàn trực | Không (F20, F21 chạy cục bộ) |

## Tiêu chí thành công (Success Criteria) *(bắt buộc)*

### Kết quả đo được (Measurable Outcomes)

- **SC-001**: Trên laptop demo ở chế độ OFFLINE, 20 lần gửi tin qua form liên tiếp đều nhận mã phiếu, p95 ≤ 5 giây
  [Mục tiêu].
- **SC-002**: Khi phát lại S1, văn bản tin đã lưu và nhật ký chứa 0 chuỗi số di động thô [Mục tiêu].
- **SC-003**: 100 cập nhật bot giả lập, mỗi cập nhật giao hai lần, tạo đúng 100 tin [Mục tiêu].
- **SC-004** [GĐ1]: Với mô hình giả lập chậm 30 giây mỗi tin và 50 tin dồn trong 10 giây, 50/50 tin có mã phiếu trong
  ≤ 5 giây và 0 tin mất qua một lần khởi động lại máy chủ [Mục tiêu].
- **SC-005** [GĐ1]: Bộ nối bot qua 3 lần ngắt mạng 10 phút không thiếu và không trùng cập nhật nào [Mục tiêu].
- **SC-006** [GĐ1]: Ít nhất 80% tin gửi từ form có nút vị trí được bấm mang tọa độ dùng được trong buổi thử với người
  dùng [Mục tiêu].

## Phụ thuộc

- F01 — Lõi miền: hợp đồng `RawMessage`, `CitizenMessage`, hàm chuyển trung tâm (PR #17, nhánh `spec/F01-domain-state-machine`).
- F03 — Bộ điều phối: nhận tin từ cổng, chạy các bước sau (PR #7, nhánh `spec/F03-supervisor-graph`).
- F04 — Trình phát lại: tiêm tin kênh `replay` qua cổng (PR #20).
- F06 — Chuẩn hóa văn bản: hàm che số mà cổng gọi khi lưu (PR #20).
- F08 — Vị trí: nhận tọa độ người dân tự gửi kèm độ chính xác (PR #20).
- F09 — Gộp trùng: dùng khóa liên lạc; với mã phiếu theo tin (GĐ1), tách cụm không cần mã mới (PR #20).
- F16 — Phản hồi người dân: mẫu tin xác nhận, câu chữ SMS, gửi qua kênh của người gửi (nhánh `spec/F16-citizen-feedback`).
- F18 — Luật chính sách: POL-002 cho tin gửi người dân (PR #19, nhánh `spec/F18-policy-guardian`).
- F20, F21 — Giọng nói, hình ảnh: nhận tệp đính kèm từ cổng (PR #20).
- F26 — Phân quyền: danh tính và vai cho nhập tay (PR #11, nhánh `spec/F26-auth-rbac`).
- Spec do người khác giữ (chỉ tham chiếu, không đặc tả lại ở đây; theo #2): F03 — PR #7 (nhánh `spec/F03-supervisor-graph`); F26 — PR #11 (nhánh `spec/F26-auth-rbac`).

## Ngoài phạm vi

- Trích xuất trường từ tin (F07), chuẩn hóa văn bản (F06), định vị (F08), gộp trùng (F09).
- Nội dung các mẫu tin trạng thái sau tin xác nhận, việc gửi chúng và tra cứu mã phiếu (F16).
- Tài khoản Zalo chính thức, mẫu tin chủ động và ứng dụng nhỏ trong Zalo (F30, GĐ2+); tổng đài thoại tự động (F31).
- Nhận dạng giọng nói và mô tả ảnh (F20, F21); cổng chỉ nhận và lưu tệp.
- Cào mạng xã hội: không làm (đề án mục 3.1). Cổng chỉ nhận tin người dân chủ động gửi tới.
- Đọc tọa độ từ đường dẫn bản đồ và Plus Code trong nội dung: F08 (`geo/coords.py`, tiêu chí 3 của F08); F05 chỉ giữ nguyên văn bản.
- "Lần cuối thấy" của mỗi hộ (giờ, vị trí, phần trăm pin; #13 mục 6.3), sổ trạng thái hộ, điểm danh an toàn và nút
  "Ổn / Cần giúp": F16, F32, F38. Câu trả lời của người dân vẫn đi vào qua cổng như mọi tin.

## Giả định (Assumptions)

- GĐ0 không có bot trong đường demo; câu hỏi loại bot của đội ở #2 chưa có trả lời. Mặc định GĐ1: một bộ nối bot long
  polling cho loại bot đội đang giữ, cộng bản giả lập.
- Cổng SMS thật cần hợp đồng với nhà mạng; GĐ1 chỉ có bộ nối SMS giả lập và giao diện đã sẵn để cắm cổng thật (luật kết
  nối kèm giả lập ở `docs/tong-the/02-kien-truc.md`, PR #22).
- Ngưỡng "nghi gửi lặp" mặc định 10 tin mỗi phút cho một khóa liên lạc; Vai A chốt ở GĐ1.
- Giới hạn xử lý văn bản mặc định 2.000 ký tự (bằng giới hạn hiện tại của form); kho tin giữ tới 10.000 ký tự.
- Mọi số điện thoại trong kiểm thử dạng 0900000xxx.

## Hiện trạng (đối chiếu mã ngày 10/12/2026, commit c100e01)

| AC-ID | Trạng thái | Bằng chứng (tệp:dòng, tên kiểm thử) | Việc còn lại |
|---|---|---|---|
| AC-F05-01 | Đạt | `backend/tests/test_center_flow.py::test_ack_says_not_a_rescue_confirmation`; `backend/tests/test_api.py::test_ticket_p95_under_5s_offline`; GĐ1 mã phiếu trả trước trích xuất: `backend/tests/test_intake_queue.py::test_ticket_before_ai_with_slow_model`; màn "Đã ghi nhận": `web/e2e/citizen-offline.spec.ts` (đối chiếu 19/12/2026, Claude, Minh chưa rà) | — |
| AC-F05-02 | Đạt | ở cổng tiếp nhận: `backend/tests/test_center_flow.py::test_repeated_update_creates_one_message`; `backend/tests/test_api.py::test_idempotency_header_returns_first_result` (đối chiếu 19/12/2026, Claude, Minh chưa rà) | bộ nối bot đưa `update_id` vào cổng ở T029, T030 |
| AC-F05-03 | Đạt | `backend/tests/test_api.py::test_phone_field_goes_to_vault_only`; `backend/tests/test_center_flow.py::test_phone_field_goes_to_vault_only` (đối chiếu 19/12/2026, Claude, Minh chưa rà) | — |
| AC-F05-04 | Đạt | `web/e2e/citizen-offline.spec.ts` (chặn mọi yêu cầu ra ngoài, có mã phiếu) (đối chiếu 19/12/2026, Claude, Minh chưa rà) | — |
| AC-F05-05 | Đạt | `backend/tests/test_center_flow.py::test_same_update_id_other_channel_is_new` (đối chiếu 19/12/2026, Claude, Minh chưa rà) | — |
| AC-F05-06 | Đạt | `backend/tests/test_intake_queue.py::test_ticket_before_ai_with_slow_model`; `backend/tests/test_intake_http.py::test_public_form_returns_before_background_extraction` (đối chiếu 19/12/2026, Claude, Minh chưa rà) | — |
| AC-F05-07 | Đạt | `backend/tests/test_intake_queue.py::test_each_reporter_gets_own_ticket_on_merge`; `backend/tests/test_intake_queue.py::test_split_keeps_ticket`; sau khởi động lại: `backend/tests/test_restart_resume.py::test_split_after_a_restart_moves_the_reporter_ticket` (đối chiếu 19/12/2026, Claude, Minh chưa rà) | — |
| AC-F05-08 | Một phần | bản SQLite: tin dở dang chạy lại đúng một lần sau khi tiến trình bị tắt `backend/tests/test_restart_resume.py::test_a_killed_process_is_resumed_by_the_next_one`; lược đồ bốn bảng hàng đợi ở `infra/db/schema.sql` (`backend/tests/test_schema_sql.py::test_f05_intake_sql_tables`) (đối chiếu 19/12/2026, Claude, Minh chưa rà) | bản Postgres của hàng đợi và kiểm thử trên Postgres (T015, T021) |
| AC-F05-09 | Đạt | `backend/tests/test_intake_limits.py::test_long_message_kept_and_truncated`; `backend/tests/test_intake_limits.py::test_short_message_is_not_truncated` (đối chiếu 19/12/2026, Claude, Minh chưa rà) | — |
| AC-F05-10 | Đạt | `backend/tests/test_intake_limits.py::test_flood_flagged_but_life_threat_first`; `backend/tests/test_intake_limits.py::test_flood_deferred_after_normal_but_life_threat_goes_now`; `backend/tests/test_intake_limits.py::test_deferred_not_starved_by_steady_normal_stream` (đối chiếu 19/12/2026, Claude, Minh chưa rà) | — |
| AC-F05-11 | Đạt | `backend/tests/test_intake_http.py::test_public_form_cannot_set_channel_or_time`; `backend/tests/test_intake_http.py::test_public_reply_hides_internal_fields` (đối chiếu 19/12/2026, Claude, Minh chưa rà) | — |
| AC-F05-12 | Đạt | `backend/tests/test_channel_adapters.py::test_telegram_text_photo_and_pin_become_messages`; `backend/tests/test_channel_adapters.py::test_zalo_text_image_voice_and_link_become_messages` (đối chiếu 24/12/2026, Claude, Minh chưa rà) | — |
| AC-F05-13 | Đạt | `backend/tests/test_channel_adapters.py::test_three_ten_minute_outages_lose_and_duplicate_nothing`; `backend/tests/test_channel_adapters.py::test_killed_before_cursor_saved_keeps_the_ticket`; máy chủ giả lập, chưa đo với bot thật (đối chiếu 24/12/2026, Claude, Minh chưa rà) | — |
| AC-F05-14 | Đạt | `backend/tests/test_channel_adapters.py::test_sms_in_and_out_while_offline` (đối chiếu 24/12/2026, Claude, Minh chưa rà) | — |
| AC-F05-15 | Một phần | `backend/tests/test_channel_adapters.py::test_unreadable_message_gets_ticket_and_guidance`; `backend/tests/test_channel_adapters.py::test_desk_sees_simulated_voice_and_no_phone` (đối chiếu 24/12/2026, Claude, Minh chưa rà) | T032: chờ Vai A duyệt câu XIN_NHAN_CHU và KHONG_DOC_DUOC |
| AC-F05-16 | Đạt | `web/e2e/citizen-form.spec.ts` ("cấp quyền vị trí", "từ chối quyền vị trí"); phía máy chủ `backend/tests/test_intake_location.py::test_device_location_reaches_message` (đối chiếu 19/12/2026, Claude, Minh chưa rà) | — |
| AC-F05-17 | Đạt | `backend/tests/test_intake_location.py::test_map_link_survives_gateway`; `backend/tests/test_intake_location.py::test_short_link_is_not_fetched` (đối chiếu 19/12/2026, Claude, Minh chưa rà) | — |
| AC-F05-18 | Đạt | `backend/tests/test_intake_location.py::test_form_sender_kind_reaches_message` (đối chiếu 19/12/2026, Claude, Minh chưa rà) | — |
| AC-F05-19 | Một phần | `web/e2e/citizen-form.spec.ts` ("mạng yếu": nội dung còn, "Gửi lại" mang cùng `Idempotency-Key`, chỉ một tin; tải lại vẫn còn bản nháp) (đối chiếu 19/12/2026, Claude, Minh chưa rà) | T036, T039: khung 360 px, 3G giả lập, tải ≤ 3 giây (#107, ngoài phạm vi đã duyệt) |
| AC-F05-20 | Đạt | `backend/tests/test_intake_calls.py::test_manual_call_requires_truc_xa`; `web/e2e/manual-call.spec.ts` (đối chiếu 19/12/2026, Claude, Minh chưa rà) | — |
| AC-F05-21 | Đạt | `backend/tests/test_intake_contact.py::test_contact_ref_is_keyed`; `backend/tests/test_intake_contact.py::test_online_requires_contact_key` (đối chiếu 19/12/2026, Claude, Minh chưa rà) | — |

Ghi chú đối chiếu:

- Đọc mã ở `backend/` và `web/` của nhánh `speckit/nen-mau-va-linter` (commit c100e01, mã giống commit f79e2cc mà các
  spec ở PR #20 đối chiếu). Không chạy kiểm thử trong phiên viết spec.
- `contact_ref` hiện là băm SHA-256 không khóa của số chuẩn hóa, cắt 16 ký tự (`backend/src/cuunan/nlp/normalize.py:102-104`).
  Số di động Việt Nam có khoảng một tỷ khả năng nên băm này dò ngược được. Hiện kho chỉ nằm trong bộ nhớ và khóa không
  rời máy, nên rủi ro thấp ở GĐ0; khi lưu bền ở GĐ1 phải đổi sang băm có khóa bí mật (FR-014, AC-F05-21, T024).
- Lỗi khóa kho bị giữ suốt lời gọi mô hình (F03, F07, F12) có bản sửa ứng viên trên nhánh `fix/gd0-an-toan` của Vai B
  (commit 320d0a4, 7c22ea0; `specs/README.md` mục 4, PR #20). Bản sửa đưa trích xuất ra ngoài khóa nhưng vẫn chạy trong
  lời gọi của điểm nhận, nên AC-F05-06 vẫn cần mã phiếu cấp trước AI; F05 không làm lại phần tách khóa.
- Nhận xét cho chủ F08: mẫu tọa độ `_COORD` (`backend/src/cuunan/geo/coords.py:12`) chỉ nhận dấu phẩy, chấm phẩy hoặc
  khoảng trắng giữa vĩ độ và kinh độ, nên dạng `!3d13.0912!4d109.2345` của đường dẫn chia sẻ địa điểm không ra tọa độ.
  F05 không sửa; ghi để F08 cân nhắc.
