# F33 — Trung tâm điều hành tỉnh

<!--
  Spec của F33 theo mẫu dự án (.specify/templates/overrides/spec-template.md).
  Quy ước: docs/FEATURES.md mục 5. Tự kiểm: python tools/check_specs.py --strict specs/033-province-command
  Spec không chứa tên công nghệ; công nghệ và đường dẫn mã nằm ở plan.md (trừ mục "Hiện trạng").
-->

**Mã tính năng**: F33
**Mô-đun**: M3 (Bàn Điều hành đa cấp)
**Giai đoạn**: GĐ2+
**Cỡ**: L
**Vai phụ trách**: Vai D (màn tỉnh, bản đồ tỉnh, bản đồ nhiệt, bảng what-if, bàn giao ca); phối hợp Vai B (phạm vi đa thuê bao, đề nghị hỗ trợ, tiếp quản, luật chính sách, bản tổng quan quốc gia), Vai E (bản mô phỏng ba xã và hai tỉnh, bộ kiểm thử phạm vi, diễn tập), Vai C (quy tắc quá tải, chỉ số what-if), Vai A (danh sách nguồn lực của tỉnh, quy chế tiếp quản cùng ban chỉ huy tỉnh, mẫu bản tổng quan)
**Nhánh spec**: `spec/F33-province-command`
**Thư mục**: `specs/033-province-command/`
**Ngày tạo**: 2026-12-11
**Trạng thái**: Nháp
**Chủ spec**: Tiến (theo #2)
**Đầu vào**: `docs/FEATURES.md` mục 3 (F33); đề án `docs/DE-AN-SAN-PHAM.md` mục 3.3 (M3: trung tâm điều hành tỉnh, mô phỏng what-if, bàn giao ca, tổng quan quốc gia), mục 4.3 (A7: đa cấp, đa thuê bao theo cây hành chính), mục 4.4 (quy tắc đồng bộ và xung đột), luồng 1 và luồng 3, vòng đời sự vụ mục 4.6; hiến pháp `.specify/memory/constitution.md` (nguyên tắc I, II, III, IV, V, VI, VII, VIII, XII); luật kết nối kèm bản giả lập ở `docs/tong-the/02-kien-truc.md` mục 8 (PR #22); spec F01 (PR #17) cho trạng thái leo thang; spec F14 và F13 (PR #20) cho thao tác "Đề nghị cấp trên hỗ trợ" và lệnh trả về hàng chờ xã; spec F26 (PR #11) cho vai và phạm vi xã; spec F19 (PR #10) cho nhịp kiểm tra kết nối; spec F12, F08, F09, F23 (PR #20); spec F40 (PR #30) cho mực nước

## Tóm tắt

Lũ lớn không dừng ở ranh giới xã. Hôm nay tỉnh tổng hợp tình hình bằng điện thoại và báo cáo gửi tay: không ai thấy cùng lúc xã nào
đang quá tải, xã nào mất liên lạc, ca nô của tỉnh đang ở đâu. F33 cho Ban Chỉ huy Phòng thủ dân sự tỉnh một **bức tranh tác chiến
chung** của mọi xã thuộc tỉnh, trên cùng kho sự vụ, cùng máy trạng thái và cùng nhật ký với bàn trực xã:

- **Đa thuê bao theo cây hành chính**: xã sở hữu sự vụ của mình; tỉnh đọc mọi sự vụ của các xã thuộc tỉnh; cấp quốc gia chỉ nhận bản
  tổng hợp không có dữ liệu cá nhân. Đọc ngoài phạm vi bị từ chối và ghi nhật ký.
- **Bức tranh chung**: bản đồ nhiệt theo ô lục giác, xã quá tải (tỷ lệ P1 chưa có người nhận vượt ngưỡng), sự vụ liên xã, sự vụ chưa
  rõ xã, nguồn lực của tỉnh (ca nô, xe, đội chuyên nghiệp).
- **Đề nghị hỗ trợ**: khi người chỉ huy xã leo thang một ca, tỉnh nhận, điều đội của tỉnh qua **cùng bộ giải và cổng duyệt** như cấp
  xã; bàn trực xã thấy "tỉnh đã nhận".
- **Tiếp quản**: khi xã mất kết nối, tỉnh chỉ giao đội của xã sau khi chỉ huy tỉnh bấm "tiếp quản" kèm lý do; quyền được trả lại khi
  xã có kết nối, cũng bằng thao tác của người.
- **Mô phỏng what-if** ("đóng tuyến X", "mực nước +0,5 m", "đội Y rút") trên bản sao trạng thái, ghi "mô phỏng", không đổi gì thật.
- **Bàn giao ca** soạn từ dữ liệu, và **bản tổng quan quốc gia** có cấu trúc cố định, kiểm bằng danh sách trường cấm.

F33 không thêm trạng thái sự vụ, không xếp lại ưu tiên (F11) và không viết bộ giải mới (F14): F33 cho tỉnh đúng bức tranh và đúng
quyền.

## Clarifications

### Phiên 2026-12-11

- H: "Tỷ lệ P1 chưa có người nhận" của một xã tính thế nào, khi nào là "quá tải"? → Đ: Số P1 đang mở chưa có đội (chưa ở "Đã giao
  đội", "Đang tiếp cận" và chưa đóng) chia cho số P1 đang mở của xã. P1 đã leo thang vẫn tính là chưa có đội cho tới khi được giao.
  Xã là "quá tải" khi có từ 3 P1 chưa có đội trở lên và tỷ lệ từ 50% trở lên `[Mục tiêu]`; hai ngưỡng cấu hình được theo tỉnh. Dấu
  "quá tải" chỉ bỏ khi xã ở dưới ngưỡng thả liên tục 5 phút `[Mục tiêu]`, để bản đồ không nhấp nháy.
- H: Tỉnh được ghi những gì vào dữ liệu của xã? → Đ: Năm loại quyết định: nhận hoặc trả lại đề nghị hỗ trợ; duyệt điều đội của tỉnh;
  tiếp quản và trả quyền; gán xã sở hữu cho sự vụ chưa rõ xã; xuất bản tổng quan quốc gia. Ngoài thời gian tiếp quản, tỉnh không
  duyệt, không sửa mức, không gọi lại, không sửa vị trí sự vụ của xã. Mức ưu tiên luôn do quy tắc quyết; tỉnh không xếp lại.
- H: "Tiếp quản" cho tỉnh làm gì, ai bấm, khi nào kết thúc? → Đ: Chỉ chỉ huy tỉnh bấm, kèm lý do, và chỉ khi xã đang mất kết nối.
  Trong thời gian tiếp quản, cán bộ tỉnh làm việc của bàn trực xã với sự vụ của xã đó trên hệ thống chung: duyệt, sửa mức theo luật
  hạ P1, gọi lại, đề xuất và duyệt điều đội của xã. Tiếp quản không tự kết thúc khi xã có kết nối lại, để quyền không đổi qua đổi lại
  theo đường truyền: chỉ huy xã bấm "nhận lại quyền" hoặc chỉ huy tỉnh bấm "trả quyền".
- H: Khi nào một xã được coi là "mất kết nối"? → Đ: Khi nút biên của xã lỡ ba nhịp kiểm tra liên tiếp, theo cùng luật của F19. Mạng
  chập chờn không làm trạng thái đổi liên tục. Màn tỉnh hiện thời điểm nhịp cuối cùng nhận được.
- H: Đề nghị hỗ trợ đi đâu và tỉnh trả lời thế nào? → Đ: Khi chỉ huy xã bấm "Đề nghị cấp trên hỗ trợ" (F14), một đề nghị vào hàng của
  tỉnh chứa xã đó. Cán bộ trực tỉnh bấm "tỉnh đã nhận"; hệ thống đề xuất đội của tỉnh bằng cùng bộ giải và cổng duyệt; chỉ huy tỉnh
  duyệt. Tỉnh không có đội phù hợp thì chỉ huy tỉnh trả lại kèm lý do; sự vụ vẫn ở trạng thái leo thang cho tới khi chỉ huy xã trả về
  hàng chờ xã bằng lệnh của F13.
- H: Sự vụ chỉ xác định được tới tỉnh, không rõ xã, thì ai giữ? → Đ: Sự vụ vào hàng "chưa rõ xã" của tỉnh đó. Cán bộ trực tỉnh chọn
  xã sở hữu trong các xã ứng viên do bước định vị đưa ra; từ đó sự vụ thuộc xã đã chọn. Trong lúc chờ, sự vụ vẫn được xếp mức như mọi
  sự vụ và hiện ở màn tỉnh.
- H: What-if chạy trên dữ liệu nào và có ghi gì không? → Đ: Trên bản sao trạng thái chụp lúc bấm chạy. Bộ giải chạy lại với đầu vào đã
  đổi; kết quả chỉ hiển thị, có nhãn "mô phỏng", không có nút duyệt. Lần chạy lưu ở nhật ký chạy riêng, không vào nhật ký quyết định.
  "Đóng tuyến" dùng bộ định tuyến tránh vùng (F23); "mực nước" dùng phép tính mực nước của sa bàn (F40).
- H: Cấp quốc gia nhận gì, gửi bằng cách nào? → Đ: Một bản tổng quan có cấu trúc cố định: số đếm theo tỉnh và theo xã (sự vụ mở theo
  mức và theo trạng thái, xã quá tải, xã mất kết nối, đội theo loại và trạng thái). Không mã sự vụ, mã phiếu, tọa độ hay văn bản tự do.
  Chỉ huy tỉnh duyệt xuất; luật chính sách kiểm danh sách trường cấm và quét giá trị. Bản xuất được tải về; gửi qua bộ nối liên thông
  khi F36 có.
- H: Chưa có tỉnh thật thì demo và kiểm thế nào? → Đ: Bản mô phỏng gồm ba xã của kịch bản S1 thuộc tỉnh Đắk Lắk và một tỉnh tổng hợp
  thứ hai để kiểm từ chối liên tỉnh. Kết nối của từng xã bật tắt được trên bản mô phỏng; mọi màn hình ghi "mô phỏng".

## Kịch bản người dùng và kiểm thử (User Scenarios & Testing) *(bắt buộc)*

Mọi story đều ở GĐ2+ (GĐ2: bản mô phỏng ba xã; GĐ3: vận hành ở một tỉnh trong mùa mưa lũ 2027). Ngày 12/12 và Chung kết không có
màn tỉnh; bàn trực Chung kết chỉ có lọc nhiều xã (F12).

### User Story 1 — Mỗi cấp chỉ thấy đúng địa bàn của mình [GĐ2+] (Ưu tiên story: Cao)

**Vai trò người dùng**: cán bộ trực tỉnh, chỉ huy tỉnh, tài khoản tổng hợp cấp quốc gia

Chị Mai trực ban ở tỉnh Đắk Lắk mở màn tỉnh: thấy sự vụ của mọi xã thuộc Đắk Lắk, không thấy sự vụ nào của tỉnh bên cạnh. Một đường
dẫn sự vụ của tỉnh khác được gửi nhầm cho chị; mở ra chỉ thấy thông báo không có quyền, và nhật ký ghi lại lần thử đó. Chị đọc được
chi tiết một sự vụ của xã Hòa Thịnh, nhưng nút "Duyệt" và "Sửa mức" không có: đó là việc của bàn trực xã.

**Vì sao ưu tiên này**: dữ liệu sự vụ có số điện thoại, địa chỉ và tình trạng sức khỏe của người dân; trách nhiệm theo NĐ 200/2025
chia theo địa bàn. Không chia đúng phạm vi thì không tỉnh nào được phép bật màn tỉnh.

**Kiểm thử độc lập (Independent Test)**: trên bản mô phỏng hai tỉnh, gọi mọi điểm đọc và ghi sự vụ bằng từng vai, trong và ngoài phạm
vi, so kết quả với bảng mong đợi và đọc nhật ký.

**Kịch bản chấp nhận (Acceptance Scenarios)**:

1. **AC-F33-01** (tiêu chí 1 của danh mục) — **Given** cán bộ của tỉnh A, **When** mở màn tỉnh, **Then** chỉ thấy sự vụ của các xã
   thuộc tỉnh A; yêu cầu đọc sự vụ của tỉnh B bị từ chối và được ghi nhật ký.
2. **AC-F33-07** — **Given** một yêu cầu đọc ngoài phạm vi, **When** bị từ chối, **Then** câu trả lời giống hệt nhau dù sự vụ có tồn
   tại hay không, và bản ghi nhật ký có người yêu cầu, phạm vi của họ, loại dữ liệu và mã đã băm của thứ bị đọc, không có dữ liệu của
   sự vụ.
3. **AC-F33-08** — **Given** cán bộ tỉnh và một sự vụ của xã thuộc tỉnh, khi xã đó không bị tiếp quản, **When** gọi một thao tác ghi
   của bàn trực xã (duyệt, sửa mức, gọi lại, sửa vị trí, duyệt điều đội của xã), **Then** bị từ chối với thông báo tiếng Việt nêu lý
   do; thao tác đọc vẫn được.
4. **AC-F33-09** — **Given** người dùng đã đăng nhập, **When** yêu cầu tự khai một tỉnh hay xã khác với phạm vi của tài khoản,
   **Then** bị từ chối; phạm vi luôn lấy từ tài khoản.
5. **AC-F33-10** — **Given** tài khoản tổng hợp cấp quốc gia, **When** gọi bất kỳ điểm đọc sự vụ, đội hay bản đồ nhiệt nào, **Then**
   bị từ chối; tài khoản này chỉ tải được bản tổng quan quốc gia đã xuất.

---

### User Story 2 — Bức tranh tác chiến chung của cả tỉnh [GĐ2+] (Ưu tiên story: Cao)

**Vai trò người dùng**: cán bộ trực tỉnh, chỉ huy tỉnh

Đêm 19/11, màn tỉnh hiện bản đồ Đắk Lắk với các ô lục giác đỏ dần ở phía đông. Xã Hòa Thịnh chuyển sang viền "quá tải": năm P1 chưa có
đội trên bảy P1 đang mở. Một sự vụ có tin báo từ hai xã giáp ranh nằm trong danh sách "liên xã". Ba sự vụ chỉ ghi "Tây Hòa" (tên
huyện cũ, nay gồm nhiều xã) nằm ở hàng "chưa rõ xã"; chị Mai chọn xã sở hữu cho từng sự vụ. Bảng nguồn lực cho thấy hai ca nô của tỉnh
đang rảnh ở thành phố.

**Vì sao ưu tiên này**: tỉnh chỉ điều phối được khi thấy cùng lúc nơi nào đang cần và nguồn lực nào đang rảnh. Không có hàng "chưa
rõ xã", sự vụ không gán được xã sẽ không thuộc bàn trực nào.

**Kiểm thử độc lập (Independent Test)**: phát lại kịch bản S1 trên bản mô phỏng ba xã, đếm sự vụ theo ô và theo xã, đẩy một xã qua
ngưỡng quá tải rồi xuống dưới ngưỡng, đo thời gian đánh dấu và đọc nhật ký.

**Kịch bản chấp nhận (Acceptance Scenarios)**:

1. **AC-F33-02** (tiêu chí 2 của danh mục) — **Given** một xã có tỷ lệ P1 chưa có người nhận vượt ngưỡng, **When** dữ liệu cập nhật,
   **Then** xã đó được đánh dấu "quá tải" trên bản đồ tỉnh trong ≤ 30 giây `[Mục tiêu]`.
2. **AC-F33-11** — **Given** các sự vụ đang mở của tỉnh, **When** xem bản đồ nhiệt, **Then** mỗi ô lục giác ghi số sự vụ mở theo từng
   mức; tổng mọi ô bằng số sự vụ mở có tọa độ của tỉnh; sự vụ chưa có tọa độ được đếm riêng ở dòng "chưa có vị trí", không bị bỏ.
3. **AC-F33-12** — **Given** một xã đang "quá tải", **When** số liệu xuống dưới ngưỡng, **Then** dấu chỉ bỏ sau khi xã ở dưới ngưỡng
   thả liên tục 5 phút `[Mục tiêu]`; mỗi lần đánh dấu và bỏ dấu có đúng một bản ghi nhật ký kèm số P1 chưa có đội, số P1 đang mở và
   ngưỡng.
4. **AC-F33-13** — **Given** một sự vụ có tin gốc từ hai xã trở lên, **When** xem màn tỉnh, **Then** sự vụ nằm trong danh sách "liên
   xã" kèm tên các xã liên quan, và vẫn thuộc xã của vị trí sự vụ.
5. **AC-F33-14** — **Given** một sự vụ chỉ xác định được tới tỉnh, **When** cán bộ trực tỉnh chọn xã sở hữu trong các xã ứng viên,
   **Then** sự vụ thuộc xã đã chọn và hiện ở bàn trực xã đó, nhật ký ghi người chọn và các xã ứng viên; chọn một xã không nằm trong
   tỉnh bị từ chối.
6. **AC-F33-15** — **Given** đội của tỉnh và đội của các xã, **When** xem bảng nguồn lực, **Then** đội của tỉnh hiện theo loại, trạng
   thái, vị trí và việc đang làm; đội của xã chỉ hiện tổng số theo trạng thái, trừ xã đang bị tiếp quản thì hiện từng đội.

---

### User Story 3 — Xã đề nghị hỗ trợ, tỉnh điều đội của tỉnh [GĐ2+] (Ưu tiên story: Cao)

**Vai trò người dùng**: chỉ huy xã, cán bộ trực tỉnh, chỉ huy tỉnh

Xã Hòa Thịnh hết xuồng cho một hộ có cụ già nằm liệt, nước đã tới mái. Người chỉ huy xã bấm "Đề nghị cấp trên hỗ trợ". Màn tỉnh hiện
đề nghị ở đầu hàng; chị Mai bấm "tỉnh đã nhận", và bàn trực xã thấy ngay "tỉnh đã nhận". Hệ thống đề xuất ca nô số 2 của tỉnh, tới
nơi dự kiến sau 25 phút; chỉ huy tỉnh duyệt như người chỉ huy xã vẫn duyệt. Một đề nghị khác tỉnh không có đội phù hợp: chỉ huy tỉnh
trả lại kèm lý do "đường vào bị chia cắt, ca nô không tới được".

**Vì sao ưu tiên này**: đây là đường thoát duy nhất cho một P1 khi xã hết nguồn lực. Nếu đề nghị không có người nhận hay không ai biết
tỉnh đã nhận, người chỉ huy xã phải gọi điện hỏi giữa lúc bận nhất.

**Kiểm thử độc lập (Independent Test)**: trên bản mô phỏng, leo thang một P1 từ bàn trực xã, nhận, đề xuất và duyệt ở màn tỉnh, đọc
trạng thái ở bàn trực xã và nhật ký; lặp lại với trả lại và xã rút lại.

**Kịch bản chấp nhận (Acceptance Scenarios)**:

1. **AC-F33-04** (tiêu chí 4 của danh mục) — **Given** xã gửi đề nghị hỗ trợ cho một ca P1, **When** tỉnh điều đội, **Then** đề xuất
   đi qua solver và cổng duyệt như cấp xã, và bàn trực xã thấy trạng thái "tỉnh đã nhận".
2. **AC-F33-16** — **Given** một đề nghị hỗ trợ chưa có ai nhận, **When** quá 5 phút `[Mục tiêu]`, **Then** màn tỉnh hiện cảnh báo
   một lần và đề nghị giữ ở đầu hàng; đề nghị cho sự vụ P1 luôn xếp trước đề nghị cho sự vụ mức thấp hơn.
3. **AC-F33-17** — **Given** tỉnh không có đội phù hợp, **When** chỉ huy tỉnh trả lại đề nghị kèm lý do, **Then** bàn trực xã thấy
   "tỉnh trả lại" kèm lý do; sự vụ vẫn ở trạng thái leo thang cho tới khi chỉ huy xã trả về hàng chờ xã; tỉnh không đổi trạng thái sự
   vụ.
4. **AC-F33-18** — **Given** một đề xuất dùng đội của tỉnh, **When** cán bộ trực tỉnh hoặc chỉ huy xã bấm duyệt, **Then** bị từ chối;
   chỉ chỉ huy tỉnh duyệt được, và mức P1 của sự vụ không đổi.
5. **AC-F33-19** — **Given** một đề nghị đang chờ hoặc tỉnh đã nhận, **When** chỉ huy xã trả sự vụ về hàng chờ xã, **Then** đề nghị
   đóng với lý do "xã rút lại", đề xuất của tỉnh đang chờ cho sự vụ đó bị hủy, và không lệnh nào được giao từ đề xuất đó.

---

### User Story 4 — Tiếp quản khi xã mất kết nối [GĐ2+] (Ưu tiên story: Cao)

**Vai trò người dùng**: chỉ huy tỉnh, cán bộ trực tỉnh, chỉ huy xã

Ba giờ sáng, xã Hòa Mỹ mất kết nối: màn tỉnh ghi "mất kết nối từ 02:57". Tin kêu cứu của người dân xã đó vẫn tới hệ thống chung qua
tin nhắn. Chị Mai định giao đội xuồng của xã cho một P1 thì bị chặn: "Xã đang mất kết nối; cần chỉ huy tỉnh tiếp quản". Chỉ huy tỉnh
bấm "Tiếp quản", ghi lý do "xã mất kết nối, có 4 P1 chưa có đội". Sáng ra xã có kết nối lại; bàn trực xã hiện "Tỉnh đang tiếp quản từ
03:05" và nút "Nhận lại quyền". Một đội vừa được tỉnh giao lại cũng bị nút biên của xã giao cho việc khác trong đêm: hệ thống đưa
trường hợp đó cho người xử lý.

**Vì sao ưu tiên này**: xã mất kết nối đúng lúc lũ lớn nhất. Nếu không ai được giao đội của xã, người dân chờ vô ích; nếu tỉnh giao mà
không ai bấm, không ghi lại, hai nơi sẽ cùng giao một đội.

**Kiểm thử độc lập (Independent Test)**: trên bản mô phỏng, cắt kết nối của một xã, thử giao đội của xã trước và sau khi tiếp quản,
nối lại, trả quyền, tạo một xung đột giao đội và đọc nhật ký.

**Kịch bản chấp nhận (Acceptance Scenarios)**:

1. **AC-F33-03** (tiêu chí 3 của danh mục) — **Given** xã X đang mất kết nối, **When** cán bộ tỉnh định giao đội của xã X, **Then**
   thao tác bị chặn cho tới khi chỉ huy tỉnh bấm "tiếp quản" kèm lý do; tiếp quản và trả quyền đều có bản ghi nhật ký có
   `approver_id`.
2. **AC-F33-20** — **Given** xã đang có kết nối hoặc mới lỡ dưới ba nhịp kiểm tra, **When** chỉ huy tỉnh bấm tiếp quản, **Then** bị từ
   chối kèm lý do "xã đang có kết nối"; mạng chập chờn không làm trạng thái kết nối của xã đổi qua đổi lại.
3. **AC-F33-21** — **Given** tỉnh đang tiếp quản xã X, **When** xã X có kết nối lại, **Then** tiếp quản không tự kết thúc; bàn trực xã
   hiện "Tỉnh đang tiếp quản từ …" và nút "Nhận lại quyền" cho chỉ huy xã; chỉ huy tỉnh cũng bấm "Trả quyền" được; người bấm là
   `approver_id` của bản ghi trả quyền.
4. **AC-F33-22** — **Given** tỉnh đang tiếp quản xã X, **When** cán bộ tỉnh duyệt, sửa mức, gọi lại hoặc đề xuất và duyệt điều đội của
   xã X trên hệ thống chung, **Then** thao tác được nhận theo đúng luật của bàn trực xã, và mỗi bản ghi nhật ký có người tỉnh làm và
   mã tiếp quản.
5. **AC-F33-23** — **Given** trong lúc mất kết nối một đội của xã được cả tỉnh và nút biên của xã giao, **When** xã có kết nối lại,
   **Then** trường hợp đó vào hàng xung đột cho người xử lý; hệ thống không tự chọn bên thắng.
6. **AC-F33-24** — **Given** chưa có nút biên thật, **When** chạy bản mô phỏng ba xã và bật tắt kết nối của từng xã, **Then** màn tỉnh
   đổi trạng thái kết nối đúng luật ba nhịp và mọi màn hình liên quan ghi "mô phỏng"; bản mô phỏng và nhịp thật của nút biên qua cùng
   bộ kiểm thử hợp đồng.

---

### User Story 5 — Mô phỏng what-if trên bản sao trạng thái [GĐ2+] (Ưu tiên story: Trung bình)

**Vai trò người dùng**: chỉ huy tỉnh, cán bộ trực tỉnh

Trước khi rút ca nô số 1 về sửa, chỉ huy tỉnh hỏi "nếu đội này rút thì sao". Bảng kết quả ghi "mô phỏng": thêm hai P1 chưa có đội, thời
gian tới lớn nhất của P1 tăng từ 40 lên 65 phút. Chị Mai vẽ một đoạn quốc lộ bị ngập và hỏi "đóng tuyến này"; rồi kéo mực nước lên
0,5 m. Không sự vụ hay lệnh nào đổi; muốn làm thật thì chỉ huy làm bằng thao tác thật.

**Vì sao ưu tiên này**: quyết định rút hay điều một nguồn lực của tỉnh ảnh hưởng nhiều xã cùng lúc; thử trước trên bản sao rẻ hơn
nhiều so với thử trên người thật.

**Kiểm thử độc lập (Independent Test)**: chụp mã băm trạng thái và độ dài nhật ký quyết định, chạy ba loại câu hỏi, so lại.

**Kịch bản chấp nhận (Acceptance Scenarios)**:

1. **AC-F33-05** (tiêu chí 5 của danh mục) — **Given** một câu hỏi what-if "đội Y rút", **When** chạy, **Then** kết quả hiện với nhãn
   "mô phỏng" và không sự vụ, lệnh điều đội hay trạng thái thật nào thay đổi.
2. **AC-F33-25** — **Given** mỗi loại câu hỏi (đóng tuyến, mực nước, đội rút), **When** chạy, **Then** kết quả là bảng so sánh trước và
   sau: số P1 chưa có đội, thời gian tới dự kiến trung vị và lớn nhất của P1, sự vụ trở thành không tiếp cận được, đội được dùng; kèm
   thời điểm chụp trạng thái.
3. **AC-F33-26** — **Given** bộ định tuyến tránh vùng không chạy, **When** mở câu hỏi "đóng tuyến", **Then** loại câu hỏi đó bị tắt kèm
   lý do; hệ thống không trả kết quả ước đoán.
4. **AC-F33-27** — **Given** một kết quả what-if, **When** xem, **Then** không có nút duyệt và không cách nào biến nó thành lệnh điều
   đội; nếu trạng thái thật đã đổi sau lúc chụp, kết quả ghi "đã cũ" kèm thời điểm chụp.

---

### User Story 6 — Bàn giao ca soạn từ dữ liệu [GĐ2+] (Ưu tiên story: Trung bình)

**Vai trò người dùng**: cán bộ trực tỉnh, chỉ huy tỉnh

Sáu giờ sáng đổi ca. Chị Mai bấm "Soạn bàn giao": bản bàn giao đặt lên đầu xã Hòa Mỹ đang bị tiếp quản, một đề nghị hỗ trợ chưa ai
nhận và hai P1 quá hạn, rồi tới xã quá tải, xung đột chưa xử lý và nguồn lực. Anh Tuấn nhận ca, đọc, bấm "Đã nhận ca".

**Vì sao ưu tiên này**: việc rơi rụng nhiều nhất xảy ra lúc đổi ca. Một bản bàn giao soạn tay lúc 6 giờ sáng sau đêm trắng dễ sót
đúng việc quan trọng nhất.

**Kiểm thử độc lập (Independent Test)**: dựng trạng thái có đủ các loại việc, soạn bàn giao, so từng con số với truy vấn cùng thời
điểm; xác nhận nhận ca và đọc nhật ký.

**Kịch bản chấp nhận (Acceptance Scenarios)**:

1. **AC-F33-28** — **Given** trạng thái của tỉnh lúc soạn, **When** soạn bàn giao, **Then** bản bàn giao liệt kê theo thứ tự: tiếp quản
   đang hiệu lực, đề nghị hỗ trợ chưa nhận, P1 quá hạn, xã quá tải, xã mất kết nối, xung đột chưa xử lý, nguồn lực; mỗi con số khớp
   truy vấn cùng thời điểm; không có đoạn văn do mô hình ngôn ngữ viết.
2. **AC-F33-29** — **Given** một bản bàn giao, **When** người nhận ca bấm "Đã nhận ca", **Then** nhật ký có người giao, người nhận, thời
   điểm và mã băm nội dung; chưa ai xác nhận sau 15 phút `[Mục tiêu]` thì màn tỉnh nhắc.

---

### User Story 7 — Bản tổng quan quốc gia không có dữ liệu cá nhân [GĐ2+] (Ưu tiên story: Trung bình)

**Vai trò người dùng**: chỉ huy tỉnh, tài khoản tổng hợp cấp quốc gia

Văn phòng thường trực cần số liệu của tỉnh lúc 8 giờ. Chỉ huy tỉnh mở "Tổng quan quốc gia", xem bản xem trước: số sự vụ mở theo mức
và trạng thái của từng xã, số xã quá tải, xã mất kết nối, đội theo loại. Ông duyệt xuất. Một lần khác, ô ghi chú của một xã lỡ có số
điện thoại: luật chặn xuất và nói rõ trường nào.

**Vì sao ưu tiên này**: số liệu tổng hợp phải lên trên nhanh, nhưng dữ liệu cá nhân của người dân không được rời phạm vi tỉnh.

**Kiểm thử độc lập (Independent Test)**: xuất trên dữ liệu mô phỏng; chèn một trường lạ và một giá trị có dáng số điện thoại vào dữ
liệu nguồn, xuất lại, đọc kết quả của luật và nhật ký.

**Kịch bản chấp nhận (Acceptance Scenarios)**:

1. **AC-F33-06** (tiêu chí 6 của danh mục) — **Given** bản tổng quan gửi cấp quốc gia, **When** xuất, **Then** không có trường dữ liệu
   cá nhân nào, kiểm bằng danh sách trường cấm.
2. **AC-F33-30** — **Given** bản tổng quan đã dựng, **When** xuất, **Then** chỉ chỉ huy tỉnh duyệt được và luật chính sách chạy trước;
   một giá trị có dáng số điện thoại, thư điện tử, mã phiếu hay tọa độ làm luật chặn xuất, kèm tên trường, và nhật ký ghi lần bị chặn.
3. **AC-F33-31** — **Given** dữ liệu nguồn có thêm một trường không có trong cấu trúc của bản tổng quan, **When** dựng bản tổng quan,
   **Then** trường đó không xuất hiện; bản tổng quan chỉ có số đếm theo tỉnh và xã, không mã sự vụ, mã phiếu, tọa độ hay văn bản tự do.

---

### Trường hợp biên (Edge Cases)

- **Cán bộ được giao hai tỉnh (luân chuyển, tăng cường)**: mỗi phiên làm việc chọn một tỉnh hiệu lực; màn tỉnh chỉ hiện tỉnh đó; đổi
  tỉnh được ghi nhật ký.
- **Sự vụ ở tỉnh B, người báo ở tỉnh A**: sự vụ thuộc xã của vị trí (tỉnh B); tỉnh A không thấy. Nếu vị trí chỉ rõ tới tỉnh, sự vụ vào
  hàng "chưa rõ xã" của tỉnh đó.
- **Hai chỉ huy tỉnh cùng bấm tiếp quản một xã**: chỉ một lần thành công; người kia thấy tiếp quản đang hiệu lực kèm tên người bấm.
- **Xã mất kết nối khi đang có đề nghị hỗ trợ chờ tỉnh**: tỉnh vẫn điều đội của tỉnh cho sự vụ đó mà không cần tiếp quản, vì đội là của
  tỉnh; "tỉnh đã nhận" tới bàn trực xã khi xã có kết nối lại.
- **Đề nghị hỗ trợ cho sự vụ không phải P1**: tỉnh vẫn nhận; hàng xếp theo mức do quy tắc quyết, P1 trước.
- **Đội của tỉnh đang làm việc ở xã khác**: bộ giải chỉ chọn đội đang rảnh; thời gian tới tính từ vị trí hiện tại của đội.
- **Cây hành chính đổi giữa mùa (sáp nhập, đổi mã)**: cây có phiên bản; sự vụ giữ mã xã lúc tạo kèm phiên bản cây; phạm vi đọc theo
  bảng ánh xạ sang mã mới.
- **What-if trên trạng thái lớn**: chạy nền có giới hạn thời gian, hủy được; quá giờ thì báo, không trả kết quả dở.
- **Phát lại và diễn tập**: dữ liệu của bản mô phỏng có nhãn; bản tổng quan dựng từ dữ liệu mô phỏng ghi "mô phỏng" và không gửi đi.
- **Tỉnh mất kết nối với hệ thống chung**: màn tỉnh báo mất kết nối; các xã có nút biên tiếp tục tự vận hành; không tiếp quản nào bắt
  đầu hay kết thúc cho tới khi có kết nối lại.

## Yêu cầu (Requirements) *(bắt buộc)*

### Yêu cầu chức năng (Functional Requirements)

- **FR-001** [GĐ2+]: Hệ thống PHẢI tổ chức đơn vị theo cây hành chính quốc gia → tỉnh → xã có phiên bản; mỗi sự vụ thuộc đúng một xã
  theo vị trí, hoặc thuộc hàng "chưa rõ xã" của một tỉnh (AC-F33-01, AC-F33-14).
- **FR-002** [GĐ2+]: Mọi điểm đọc sự vụ, đội, bản đồ và sự kiện trực tiếp PHẢI lọc theo phạm vi lấy từ tài khoản; đọc ngoài phạm vi
  PHẢI bị từ chối với câu trả lời như nhau dù dữ liệu có tồn tại hay không, và PHẢI ghi nhật ký không kèm dữ liệu sự vụ (AC-F33-01,
  AC-F33-07, AC-F33-09).
- **FR-003** [GĐ2+]: Cán bộ tỉnh KHÔNG ĐƯỢC làm thao tác ghi của bàn trực xã trên sự vụ của xã không bị tiếp quản; tài khoản cấp quốc
  gia CHỈ ĐƯỢC tải bản tổng quan đã xuất (AC-F33-08, AC-F33-10).
- **FR-004** [GĐ2+]: Màn tỉnh PHẢI có bản đồ nhiệt theo ô lục giác với số sự vụ mở theo mức, đếm riêng sự vụ chưa có tọa độ, danh sách
  sự vụ liên xã và hàng "chưa rõ xã"; cán bộ tỉnh PHẢI gán được xã sở hữu trong các xã ứng viên thuộc tỉnh (AC-F33-11, AC-F33-13,
  AC-F33-14).
- **FR-005** [GĐ2+]: Hệ thống PHẢI tính trạng thái quá tải của từng xã bằng quy tắc cố định có ngưỡng thả, đánh dấu trong ngưỡng thời
  gian, và ghi mỗi lần đánh dấu, bỏ dấu kèm số liệu (AC-F33-02, AC-F33-12).
- **FR-006** [GĐ2+]: Bảng nguồn lực PHẢI hiện đội của tỉnh theo loại, trạng thái, vị trí, việc đang làm, và đội của xã theo tổng số trạng
  thái, trừ xã đang bị tiếp quản (AC-F33-15).
- **FR-007** [GĐ2+]: Mỗi lần chỉ huy xã leo thang PHẢI sinh một đề nghị hỗ trợ ở hàng của tỉnh chứa xã; đề nghị PHẢI có các bước nhận,
  trả lại kèm lý do, đã điều đội, xã rút lại; bàn trực xã PHẢI thấy trạng thái của đề nghị; đề nghị chưa nhận quá ngưỡng PHẢI sinh cảnh
  báo (AC-F33-04, AC-F33-16, AC-F33-17, AC-F33-19).
- **FR-008** [GĐ2+]: Đề xuất điều đội của tỉnh PHẢI đi qua cùng bộ giải và cổng duyệt như cấp xã; chỉ chỉ huy tỉnh có phạm vi chứa xã
  của sự vụ được duyệt; tỉnh KHÔNG ĐƯỢC đổi mức ưu tiên hay trạng thái sự vụ ngoài bước duyệt điều đội (AC-F33-04, AC-F33-18).
- **FR-009** [GĐ2+]: Hệ thống PHẢI theo dõi trạng thái kết nối của từng xã theo luật ba nhịp; tiếp quản CHỈ ĐƯỢC bắt đầu bởi chỉ huy
  tỉnh, kèm lý do, khi xã đang mất kết nối; giao đội của xã bởi cán bộ tỉnh PHẢI bị chặn khi không có tiếp quản (AC-F33-03,
  AC-F33-20).
- **FR-010** [GĐ2+]: Tiếp quản KHÔNG ĐƯỢC tự kết thúc; chỉ chỉ huy xã (sau khi có kết nối) hoặc chỉ huy tỉnh trả quyền; trong lúc tiếp
  quản, cán bộ tỉnh làm được thao tác của bàn trực xã với sự vụ của xã đó, mỗi bản ghi mang mã tiếp quản (AC-F33-03, AC-F33-21,
  AC-F33-22).
- **FR-011** [GĐ2+]: Xung đột giao đội phát sinh trong lúc mất kết nối PHẢI vào hàng xung đột cho người xử lý; hệ thống KHÔNG ĐƯỢC tự
  chọn bên thắng (AC-F33-23).
- **FR-012** [GĐ2+]: Kết nối của xã PHẢI có bản mô phỏng ghi "mô phỏng" và chung bộ kiểm thử hợp đồng với nhịp thật của nút biên
  (AC-F33-24).
- **FR-013** [GĐ2+]: What-if PHẢI chạy trên bản sao trạng thái, trả bảng so sánh trước và sau, ghi "mô phỏng", không có đường biến thành
  lệnh thật, và KHÔNG ĐƯỢC đổi sự vụ, lệnh, trạng thái hay nhật ký quyết định; câu hỏi cần bộ định tuyến tránh vùng PHẢI tắt kèm lý do
  khi bộ đó không chạy (AC-F33-05, AC-F33-25, AC-F33-26, AC-F33-27).
- **FR-014** [GĐ2+]: Bàn giao ca PHẢI soạn từ dữ liệu theo thứ tự cố định, không dùng mô hình ngôn ngữ, và ghi xác nhận nhận ca kèm mã
  băm nội dung (AC-F33-28, AC-F33-29).
- **FR-015** [GĐ2+]: Bản tổng quan quốc gia PHẢI có cấu trúc cố định chỉ gồm số đếm theo tỉnh và xã, PHẢI được chỉ huy tỉnh duyệt và
  qua luật chính sách kiểm danh sách trường cấm và quét giá trị trước khi xuất (AC-F33-06, AC-F33-30, AC-F33-31).

### Thực thể chính (Key Entities)

- **Đơn vị hành chính (`OrgUnit`) (mới)**: mã, cấp (quốc gia, tỉnh, xã), mã đơn vị cha, tên, phiên bản cây, ranh giới.
- **Phạm vi người dùng (`UserScope`) (mới, mở rộng phạm vi xã của F26)**: người dùng, các đơn vị được giao (xã hoặc tỉnh), đơn vị hiệu
  lực của phiên.
- **Quyền sở hữu đội (`TeamOwnership`) (mới)**: đội, đơn vị sở hữu (xã hoặc tỉnh), loại nguồn lực (ca nô, xuồng, xe, đội chuyên nghiệp).
- **Trạng thái kết nối xã (`CommuneLinkStatus`) (mới)**: xã, trạng thái (có kết nối, chập chờn, mất kết nối), nhịp cuối, số nhịp lỡ
  liên tiếp, nguồn (nút biên hay mô phỏng).
- **Đề nghị hỗ trợ (`SupportRequest`) (mới)**: sự vụ, xã, tỉnh, người gửi, trạng thái (chờ, tỉnh đã nhận, đã điều đội, tỉnh trả lại, xã
  rút lại), người nhận, lý do trả lại, đề xuất điều động liên quan.
- **Tiếp quản (`Takeover`) (mới)**: xã, tỉnh, lý do, người bắt đầu, thời điểm bắt đầu, người trả quyền, thời điểm trả, trạng thái kết
  nối lúc bắt đầu.
- **Trạng thái quá tải (`OverloadStatus`) (mới)**: xã, số P1 chưa có đội, số P1 đang mở, tỷ lệ, có quá tải không, từ lúc nào.
- **Ô bản đồ nhiệt (`HeatCell`) (mới)**: mã ô, độ phân giải, số sự vụ mở theo mức.
- **Lần chạy what-if (`WhatIfRun`) (mới)**: loại câu hỏi, tham số, thời điểm chụp, chỉ số trước và sau, phương án mô phỏng, người chạy,
  cờ mô phỏng.
- **Bàn giao ca (`ShiftHandover`) (mới)**: đơn vị, người giao, người nhận, các mục, mã băm nội dung, thời điểm soạn và xác nhận.
- **Bản tổng quan quốc gia (`NationalOverview`) (mới)**: thời điểm, tỉnh, số đếm theo xã, cờ mô phỏng; cấu trúc cố định.

## Hợp đồng dữ liệu vào/ra

| Hướng | Hợp đồng | Trường dùng | Kiểm tra ngữ nghĩa |
|---|---|---|---|
| Vào | `Incident` (của F01) | vị trí kèm mã xã, trạng thái, mức, đội được giao, tin gốc | Mã xã thuộc cây hành chính; sự vụ không có xã vào hàng "chưa rõ xã" |
| Vào | `TriageDecision` (của F11) | mức, luật tính mạng | Tỉnh không đổi mức |
| Vào, ra | `DispatchPlan` (của F14) | phương án, đội, trạng thái, người duyệt | Đội của tỉnh chỉ do chỉ huy tỉnh duyệt; đội của xã chỉ khi có tiếp quản |
| Vào | `Team` (của F01) | loại, sức chứa, vị trí, trạng thái | Mỗi đội có đúng một đơn vị sở hữu |
| Vào | Thao tác leo thang (của F14), lệnh trả về hàng chờ xã (của F13) | sự vụ, người chỉ huy xã | Sinh hoặc đóng đề nghị hỗ trợ |
| Vào | Nhịp kiểm tra của nút biên (của F34) hoặc bản mô phỏng | xã, thời điểm, số thứ tự | Nhịp của xã lạ bị bỏ |
| Vào | Phép tính tránh vùng (của F23), mực nước (của F40) | vùng đóng, mực nước | Chỉ dùng trong what-if |
| Vào, ra | `ProposedAction`, `PolicyVerdict` | duyệt điều đội ngoài xã, xuất tổng quan | Phạm vi của người duyệt chứa xã; không trường cấm |
| Ra | `OrgUnit`, `UserScope`, `TeamOwnership`, `CommuneLinkStatus`, `SupportRequest`, `Takeover`, `OverloadStatus`, `HeatCell`, `WhatIfRun`, `ShiftHandover`, `NationalOverview` (mới) | như mục Thực thể chính | `WhatIfRun` luôn mang cờ mô phỏng; `NationalOverview` không trường lạ |
| Ra | `DecisionLogEntry` | `PROVINCE:*`, `ACCESS:CROSS_SCOPE_DENIED` (mới) | Không dữ liệu sự vụ trong bản ghi từ chối |

## Trạng thái nghiệp vụ chạm tới

F33 không thêm trạng thái sự vụ và không đổi bảng chuyển của F01. Chuyển "leo thang → đã giao đội" xảy ra khi chỉ huy tỉnh duyệt đề
xuất đội của tỉnh qua cổng duyệt của F14. Trong lúc tiếp quản, chuyển "đề xuất điều động → đã giao đội" của sự vụ thuộc xã bị tiếp quản
do chỉ huy tỉnh duyệt. Chuyển "đã xếp ưu tiên → leo thang" vẫn là thao tác của chỉ huy xã (F14), và "leo thang → đã xếp ưu tiên" vẫn
là lệnh của chỉ huy xã (F13). Đề nghị hỗ trợ và tiếp quản có vòng đời riêng; xem data-model.md.

## Bất biến liên quan

| Mã | Cách F33 giữ | Kịch bản kiểm |
|---|---|---|
| AG2 | Quá tải do quy tắc cố định; phương án của tỉnh do bộ giải; tỉnh không xếp lại mức; F33 không dùng mô hình ngôn ngữ | AC-F33-04, AC-F33-12, AC-F33-18 |
| AG3 | Lệnh điều đội của tỉnh sau cổng duyệt; xuất tổng quan sau duyệt của chỉ huy tỉnh và luật chính sách | AC-F33-04, AC-F33-30 |
| AG4 | Tỉnh không hạ mức P1 ngoài tiếp quản; trong tiếp quản theo đúng luật hạ P1 của bàn trực xã | AC-F33-08, AC-F33-18, AC-F33-22 |
| AG5 | Mọi chuyển trạng thái do tỉnh gây ra đi qua máy trạng thái và cổng duyệt; what-if không chạm trạng thái thật | AC-F33-04, AC-F33-05 |
| AG6 | Bản tổng quan quốc gia không có dữ liệu cá nhân; bản ghi từ chối không chứa dữ liệu sự vụ | AC-F33-06, AC-F33-07, AC-F33-30 |
| AG8 | Bản mô phỏng ba xã, what-if và bản tổng quan từ dữ liệu mô phỏng ghi "mô phỏng"; ngưỡng gắn nhãn mục tiêu | AC-F33-05, AC-F33-24 |

## Vai trò của LLM

- **LLM làm gì**: không gì. F33 không gọi mô hình ngôn ngữ.
- **LLM KHÔNG làm gì**: không đánh giá quá tải, không chọn đội của tỉnh, không trả lời câu hỏi what-if, không viết bàn giao ca hay bản
  tổng quan.
- **Khi LLM lỗi hoặc chậm**: không ảnh hưởng F33.

## Hành động có hậu quả và người phê duyệt

| Hành động | Ai đề xuất | Ai phê duyệt | Luật chính sách | Ghi nhật ký |
|---|---|---|---|---|
| Đọc dữ liệu ngoài phạm vi | người dùng | Không cho phép | — | `ACCESS:CROSS_SCOPE_DENIED` |
| Nhận đề nghị hỗ trợ ("tỉnh đã nhận") | cán bộ trực tỉnh, chỉ huy tỉnh | Chính người nhận | — | `PROVINCE:SUPPORT_ACK` |
| Trả lại đề nghị hỗ trợ | chỉ huy tỉnh | Chính người trả, kèm lý do | — | `PROVINCE:SUPPORT_RETURNED` |
| Duyệt điều đội của tỉnh | hệ thống (bộ giải của F14) | chỉ huy tỉnh | Luật phạm vi điều động mới (số do chủ F18 cấp) và POL-004 | Bản ghi điều động của F14 |
| Tiếp quản một xã | chỉ huy tỉnh | Chính người bấm, kèm lý do, khi xã mất kết nối | — | `PROVINCE:TAKEOVER_STARTED` |
| Trả quyền | chỉ huy xã (sau khi có kết nối) hoặc chỉ huy tỉnh | Chính người bấm | — | `PROVINCE:TAKEOVER_ENDED` |
| Gán xã sở hữu cho sự vụ chưa rõ xã | cán bộ trực tỉnh, chỉ huy tỉnh | Chính người chọn | — | `PROVINCE:OWNER_SET` |
| Đánh dấu và bỏ dấu quá tải | hệ thống (quy tắc) | Không cần: chỉ là cảnh báo | — | `PROVINCE:OVERLOAD_FLAG` |
| Chạy what-if | cán bộ trực tỉnh, chỉ huy tỉnh | Không cần: không đổi gì thật | — | Nhật ký chạy riêng, không vào nhật ký quyết định |
| Xác nhận nhận ca | người nhận ca | Chính người nhận | — | `PROVINCE:SHIFT_HANDOVER` |
| Xuất bản tổng quan quốc gia | hệ thống dựng | chỉ huy tỉnh | Luật xuất tổng quan mới (số do chủ F18 cấp) | `PROVINCE:NATIONAL_EXPORTED`; lần bị chặn ghi kết quả của luật |

## Hành vi theo chế độ vận hành

| Chế độ | Hành vi |
|---|---|
| ONLINE | Màn tỉnh chạy trên hệ thống chung, đọc dữ liệu của mọi xã thuộc tỉnh, sự kiện trực tiếp cập nhật bản đồ và các hàng. |
| DEGRADED | Xã chập chờn gửi dữ liệu chậm: màn tỉnh ghi thời điểm cập nhật cuối của từng xã; quá tải tính trên dữ liệu đang có, ghi "dữ liệu chậm". What-if có thể bị tắt để dành năng lực cho bộ giải thật. |
| OFFLINE | Xã mất kết nối hiện "mất kết nối" trên màn tỉnh và mở đường tiếp quản. Nếu chính tỉnh mất kết nối với hệ thống chung, màn tỉnh báo rõ và không thao tác nào của tỉnh được nhận; các xã có nút biên tự vận hành. Bản mô phỏng chạy không cần mạng cho diễn tập. |

## Dữ liệu cá nhân

| Trường | Có phải dữ liệu cá nhân? | Lưu ở đâu | Ai được xem | Gửi ra nước ngoài? |
|---|---|---|---|---|
| Chi tiết sự vụ (vị trí, số người, nhóm dễ tổn thương, mã phiếu) | Có | Kho sự vụ chung, lọc theo phạm vi | Cán bộ tỉnh trong phạm vi; bàn trực xã sở hữu | Không |
| Số liên lạc của người dân | Có | Kho liên lạc của F05 | Theo bảng quyền của F26; cán bộ tỉnh chỉ khi tiếp quản | Không |
| Ô bản đồ nhiệt | Không (số đếm theo ô) | Tính khi xem | Cán bộ tỉnh trong phạm vi | Không |
| Bản ghi từ chối đọc | Có (mã người dùng) | Nhật ký quyết định, mã thứ bị đọc đã băm | Quản trị, chỉ huy tỉnh | Không |
| Bàn giao ca | Có (mã phiếu, tên người trực) | Kho của F33 | Cán bộ tỉnh trong phạm vi | Không |
| Bản tổng quan quốc gia | Không (số đếm) | Tệp xuất | Tài khoản tổng hợp cấp quốc gia | Không; gửi trong nước khi F36 có |

## Tiêu chí thành công (Success Criteria) *(bắt buộc)*

### Kết quả đo được (Measurable Outcomes)

- **SC-001**: Xã vượt ngưỡng được đánh dấu "quá tải" trong ≤ 30 giây sau khi dữ liệu đổi, ở phân vị 95 [Mục tiêu].
- **SC-002**: 0 lần đọc ngoài phạm vi thành công trên bộ kiểm thử phạm vi gồm mọi điểm đọc, mọi vai, trong và ngoài phạm vi [Mục tiêu].
- **SC-003**: 0 lệnh giao đội của xã mất kết nối khi chưa có tiếp quản, trên mọi kiểm thử, phát lại và diễn tập [Mục tiêu].
- **SC-004**: 0 thay đổi trạng thái thật sau mọi lần chạy what-if, so bằng mã băm trạng thái và độ dài nhật ký quyết định [Mục tiêu].
- **SC-005**: 0 trường hay giá trị dữ liệu cá nhân trong mọi bản tổng quan quốc gia đã xuất [Mục tiêu].
- **SC-006**: Màn tỉnh mở và vẽ xong bản đồ với 100 xã và 5.000 sự vụ mở trong ≤ 3 giây trên máy của trung tâm tỉnh [Mục tiêu].
- **SC-007**: Trong diễn tập thí điểm, đo thời gian từ lúc xã gửi đề nghị hỗ trợ tới "tỉnh đã nhận" và tới lúc đội của tỉnh được giao,
  và thời gian từ lúc xã mất kết nối tới lúc tiếp quản; ghi kèm mã commit, không đặt ngưỡng [Mục tiêu].

## Phụ thuộc

- F01 — Miền và máy trạng thái: trạng thái leo thang, chuyển "leo thang → đã giao đội", tập vai chỉ huy cho I1 (PR #17).
- F26 — Xác thực và phân quyền: vai mới cho tỉnh, phạm vi theo xã mở rộng tới tỉnh, bảng quyền (PR #11).
- F14 — Đề xuất điều động: bộ giải, cổng duyệt, thao tác "Đề nghị cấp trên hỗ trợ" (PR #20).
- F13 — Duyệt và ghi đè: lệnh trả sự vụ về hàng chờ xã (PR #20).
- F12 — Bàn trực xã: trạng thái đề nghị hỗ trợ, dải "tỉnh đang tiếp quản", nút "nhận lại quyền" (PR #20).
- F34 — Nút biên cấp xã: nhịp kiểm tra kết nối, hàng xung đột khi hợp nhất (GĐ2+).
- F19 — Chế độ vận hành: luật ba nhịp, chống đổi trạng thái liên tục (PR #10).
- F08 — Vị trí: mã xã, mã tỉnh, xã ứng viên khi chỉ rõ tới tỉnh (PR #20).
- F09 — Gộp trùng: tin gốc của một sự vụ đến từ những xã nào (PR #20).
- F11 — Xếp ưu tiên: mức của sự vụ (PR #20).
- F23 — Định tuyến tránh vùng ngập: câu hỏi "đóng tuyến" (PR #20).
- F40 — Sa bàn 3D nước dâng: phép tính mực nước cho câu hỏi "mực nước" (PR #30).
- F05 — Cổng tiếp nhận: kho liên lạc (PR #23).
- F02 — Nhật ký quyết định: các bản ghi `PROVINCE:*`, `ACCESS:CROSS_SCOPE_DENIED` (PR #18).
- F18 — Lá chắn chính sách: luật phạm vi điều động, luật xuất tổng quan (PR #19).
- F41 — Hệ thiết kế: màu mức ưu tiên, nhãn "mô phỏng", thành phần bản đồ (PR #33).
- F36 — Liên thông: gửi bản tổng quan qua bộ nối khi có (GĐ2+).
- Spec do người khác giữ (chỉ tham chiếu, không đặc tả lại ở đây; theo #2): F01, F02, F18 — PR #17, #18, #19 (Minh Ngô); F19, F26 — PR #10, #11
  (Hiếu Ngô).

## Ngoài phạm vi

- Màn riêng của cấp quốc gia: cấp quốc gia chỉ nhận bản tổng quan đã xuất (tương lai).
- Điều phối liên tỉnh và đa tỉnh: GĐ4.
- Liên thông với tổng đài 112, 113: F36.
- Tỉnh xếp lại mức ưu tiên, hạ P1 hay bác bỏ sự vụ của xã ngoài thời gian tiếp quản.
- What-if tự áp dụng kết quả, hoặc tối ưu công bằng liên xã: không; quyết định thật luôn là thao tác thật.
- Bàn giao ca hay bản tổng quan có đoạn văn do mô hình ngôn ngữ viết.

## Giả định (Assumptions)

- Tỉnh thí điểm là Đắk Lắk sau sắp xếp ngày 1/7/2025; mã tỉnh và mã xã lấy từ cùng nguồn dữ liệu đơn vị hành chính mà F08 dùng.
- Danh sách đội của tỉnh (ca nô, xe, đội chuyên nghiệp) do Vai A lấy từ Ban Chỉ huy PTDS tỉnh; bản mô phỏng dùng danh sách tổng hợp.
- Nút biên gửi nhịp mỗi 30 giây `[Mục tiêu]`; "mất kết nối" sau ba nhịp lỡ liên tiếp, theo F19.
- Ngưỡng quá tải mặc định: từ 3 P1 chưa có đội và tỷ lệ từ 50% `[Mục tiêu]`; ngưỡng thả 5 phút `[Mục tiêu]`.
- Quy chế tiếp quản (ai là chỉ huy tỉnh, lý do nào chấp nhận) do Vai A chốt cùng ban chỉ huy tỉnh trước khi vận hành thật.
- Bản mô phỏng gồm ba xã của kịch bản S1 và một tỉnh tổng hợp thứ hai; mọi số liệu là tổng hợp.
- Tên sản phẩm đổi theo PR sửa hiến pháp; F33 không tự đổi.

## Hiện trạng (đối chiếu mã ngày 11/12/2026, commit dace1a6)

| AC-ID | Trạng thái | Bằng chứng (tệp:dòng, tên kiểm thử) | Việc còn lại |
|---|---|---|---|
| AC-F33-01 | Một phần | Tài khoản theo xã chỉ thấy và chỉ đếm sự vụ của xã mình, lần đọc xã khác bị từ chối và có bản ghi: `backend/tests/test_auth_scope.py::test_commander_other_commune_denied`, `backend/tests/test_province_overview.py::test_a_two_commune_account_sees_only_its_two`; chưa có vai và phạm vi cấp tỉnh | T012, T017, T020, T022, T024 |
| AC-F33-02 | Một phần | Máy chủ tính dấu quá tải kèm con số ở mỗi lần đọc: `backend/src/cuunan/province/overview.py`, `backend/tests/test_province_overload.py::test_overload_rule_and_latency`; chưa hiện trên bản đồ tỉnh | T032, T033, T040, T041, T106 |
| AC-F33-03 | Chưa | Chưa có trạng thái kết nối xã hay tiếp quản | T059, T061, T069, T072 |
| AC-F33-04 | Chưa | Hệ thống tự đưa P1 thiếu đội vào leo thang `backend/src/cuunan/service/center.py:621` (F01 sửa ở GĐ0); leo thang chỉ sang đã giao đội `backend/src/cuunan/domain/state_machine.py:32` | T043, T048, T049, T050, T051, T053, T055, T056, T057 |
| AC-F33-05 | Chưa | — | T078, T083, T084, T087, T089 |
| AC-F33-06 | Chưa | — | T005, T095, T100 |
| AC-F33-07 | Chưa | — | T013, T020, T021 |
| AC-F33-08 | Chưa | — | T014, T023 |
| AC-F33-09 | Chưa | Vai lấy từ tiêu đề do người gọi tự khai `backend/src/cuunan/api/deps.py:27-37` (F26 sửa ở GĐ1) | T015, T018, T019, T020, T025 |
| AC-F33-10 | Chưa | Bốn vai, chưa có vai tỉnh hay quốc gia `backend/src/cuunan/domain/enums.py:124-128` | T016, T023, T100 |
| AC-F33-11 | Chưa | Sự vụ có mã xã trong vị trí `backend/src/cuunan/domain/models.py:85` | T028, T032, T034, T035, T041 |
| AC-F33-12 | Chưa | — | T027, T033 |
| AC-F33-13 | Chưa | — | T029, T037, T042 |
| AC-F33-14 | Một phần | Sự vụ chưa rõ xã có hàng riêng trong bản tổng quan: `backend/tests/test_province_overview.py::test_every_commune_has_a_row_and_the_unknown_ones_have_their_own`; chưa có bước chọn xã và danh sách xã ứng viên | T030, T036, T037, T039 |
| AC-F33-15 | Chưa | Đội không có đơn vị sở hữu `backend/src/cuunan/domain/models.py:233-241`, `infra/db/schema.sql:98-108` | T031, T038, T042 |
| AC-F33-16 | Chưa | — | T044, T054 |
| AC-F33-17 | Chưa | — | T045, T049, T055, T057 |
| AC-F33-18 | Chưa | — | T046, T051, T052 |
| AC-F33-19 | Chưa | — | T047, T050 |
| AC-F33-20 | Chưa | — | T060, T068, T069 |
| AC-F33-21 | Chưa | — | T062, T066, T069, T074, T075, T076 |
| AC-F33-22 | Chưa | — | T063, T070 |
| AC-F33-23 | Chưa | — | T064, T071 |
| AC-F33-24 | Chưa | — | T058, T065, T066, T067, T068, T073, T077 |
| AC-F33-25 | Chưa | — | T079, T082, T085, T086, T087, T088 |
| AC-F33-26 | Chưa | — | T080, T085 |
| AC-F33-27 | Chưa | — | T081, T083, T087, T089 |
| AC-F33-28 | Chưa | — | T090, T092, T094 |
| AC-F33-29 | Chưa | — | T091, T093 |
| AC-F33-30 | Chưa | — | T096, T099, T101 |
| AC-F33-31 | Chưa | — | T097, T098 |
