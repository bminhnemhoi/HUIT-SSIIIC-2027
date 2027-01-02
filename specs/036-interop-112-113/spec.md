# F36 — Liên thông: OpenAPI, EDXL, CAP ký số, kết nối 112/113

<!--
  Spec của F36 theo mẫu dự án (.specify/templates/overrides/spec-template.md).
  Quy ước: docs/FEATURES.md mục 5. Tự kiểm: python tools/check_specs.py --strict specs/036-interop-112-113
  Spec không chứa tên công nghệ; công nghệ và đường dẫn mã nằm ở plan.md (trừ mục "Hiện trạng").
-->

**Mã tính năng**: F36
**Mô-đun**: M6 (Liên thông và tiêu chuẩn)
**Giai đoạn**: GĐ2+
**Cỡ**: L
**Vai phụ trách**: Vai B (giao diện lập trình cho đối tác, xác thực máy với máy, phạm vi, giới hạn tốc độ, sổ lời gọi, ký số, đóng gói, hộp thư đi liên thông, bộ nối từng đối tác, luật gửi đối tác); phối hợp Vai A (mẫu thỏa thuận chia sẻ dữ liệu, cơ sở pháp lý, đầu mối với 112, 113, VNDMS, trung tâm điều hành tỉnh, điều khoản nguồn bản đồ tình nguyện, đưa luồng chia sẻ cho đối tác vào DPIA của F28, hồ sơ đề xuất cấp độ an toàn hệ thống thông tin, hỏi về LGSP/NDXP), Vai D (nút gửi điện tử trên thẻ chuyển giao, màn đối tác liên thông, nhãn "mô phỏng"), Vai E (bản giả lập từng đối tác, bộ kiểm thử hợp đồng, tệp bản đồ tình nguyện tổng hợp), Vai C (dòng bản đồ tình nguyện là nguồn gián tiếp trong điểm tin cậy, gộp trùng)
**Nhánh spec**: `spec/F36-interop-112-113`
**Thư mục**: `specs/036-interop-112-113/`
**Ngày tạo**: 2026-12-10
**Trạng thái**: Nháp
**Chủ spec**: Tiến (theo #2); người làm GĐ2+ theo #2: Minh Ngô
**Đầu vào**: `docs/FEATURES.md` mục 3 (F36); đề án `docs/DE-AN-SAN-PHAM.md` mô-đun M6 (bảng chuẩn: CAP 1.2 ký số, EDXL-SitRep 1.0 và EDXL-DE 2.0 bản Committee Specification, OpenAPI 3, nhập bản đồ tình nguyện, mẫu thỏa thuận chia sẻ dữ liệu, máy chủ công cụ cho tác tử của đối tác), mục bối cảnh tổng đài 112 và 113 hợp nhất, lộ trình GĐ4 (liên thông 113, xuất CAP và EDXL cho 112); hiến pháp `.specify/memory/constitution.md` (nguyên tắc I, III, V, VI, VII, VIII, IX, XI, XII); `docs/tong-the/01-tam-nhin.md` (bảng nơi chuyển giao, thẻ chuyển giao), `docs/tong-the/02-kien-truc.md` mục 8 (luật kết nối kèm bản giả lập), `docs/tong-the/07-cau-hoi-mo.md` (Q5) (PR #22); spec F12 (PR #20) cho thẻ chuyển giao; spec F17 (PR #9) cho báo cáo tình hình, bản CAP đã duyệt và POL-006; spec F18 (PR #19) cho luật chính sách; spec F26 (PR #11) cho xác thực và bảng quyền; spec F02 (PR #18) cho nhật ký; spec F05 (PR #23) cho cổng tiếp nhận và bộ nối; spec F10 (PR #20) cho điểm tin cậy; spec F33 (PR #37) cho bản tổng quan quốc gia; spec F35 (PR #39) cho danh sách biến bộ nối thật của phòng diễn tập; đặc tả OASIS CAP 1.2 (mục 3.3.4.1 chữ ký số), EDXL-DE 2.0 và EDXL-SitRep 1.0

## Tóm tắt

Xã đã có thẻ chuyển giao (F12) và bản CAP đã duyệt (F17), nhưng cả hai vẫn đi bằng tay: cán bộ gọi điện, tải tệp, gửi thư. F36 nối
hệ thống với các cơ quan khác theo chuẩn và theo thỏa thuận, mà không bao giờ đứng giữa người bị nạn và tổng đài.

F36 có năm phần:

- **Bản tin ký số và báo cáo theo chuẩn trao đổi**: bản CAP đã duyệt được ký số theo đúng cách CAP 1.2 quy định, để bên nhận biết bản
  tin thật do ban chỉ huy phát và chưa bị sửa. Báo cáo tình hình xuất theo EDXL-SitRep 1.0, đóng gói phân phối theo EDXL-DE 2.0, kiểm
  theo lược đồ chính thức của OASIS mà không cần mạng.
- **Giao diện lập trình cho đối tác**: đặc tả công khai cho tích hợp hai chiều; mỗi đối tác xác thực bằng khóa riêng, chỉ có phạm vi
  ghi trong thỏa thuận, có giới hạn tốc độ, và mọi lời gọi vào sổ lời gọi nối chuỗi băm.
- **Thẻ chuyển giao gửi tổng đài 113**: cán bộ đề xuất, chỉ huy duyệt, luật chính sách kiểm, rồi thẻ mới đi; bản gửi chỉ có trường thỏa
  thuận cho phép; đối tác trả mã tiếp nhận. Nút gọi 113 luôn hiện và không chờ gì.
- **Bộ nối kèm bản giả lập cho từng đối tác**: 112, 113, VNDMS, trung tâm điều hành tỉnh; mỗi bộ nối có bản giả lập và bộ kiểm thử hợp
  đồng chạy với cả hai bản. Chưa có kết nối thật thì mọi màn hình liên quan ghi "mô phỏng".
- **Nguồn ngoài đi vào như tin khác**: tệp bản đồ cứu hộ tình nguyện và ca đối tác chuyển về xã thành tin gốc qua cổng tiếp nhận, đi qua
  gộp trùng và xếp mức như mọi tin.

Kèm theo: hồ sơ đối tác gắn với thỏa thuận chia sẻ dữ liệu (có mẫu thỏa thuận) và, ở GĐ4, máy chủ công cụ chỉ đọc cho tác tử của đối
tác. F36 không thêm trạng thái sự vụ, không đổi cách xếp mức hay điểm tin cậy, và không dùng mô hình ngôn ngữ.

## Clarifications

### Phiên 2026-12-10

- H: Tổng đài 113 hợp nhất chưa công bố chuẩn kết nối (câu hỏi Q5), vậy bộ nối 113 gửi gì? → Đ: Thẻ chuyển giao theo hợp đồng trung lập
  của dự án (các trường của thẻ F12, mã sự vụ, mã phiếu, mã người duyệt), đóng trong gói phân phối EDXL-DE; bản giả lập 113 nhận đúng hợp
  đồng này. Khi 113 công bố chuẩn, chỉ viết bộ chuyển đổi từ hợp đồng trung lập sang chuẩn đó; không đoán trước định dạng của 113. Luồng
  duyệt, luật chính sách và nhật ký không đổi.
- H: Ai duyệt gửi thẻ, và gửi điện tử có thay cuộc gọi không? → Đ: Cán bộ trực đề xuất, chỉ huy duyệt từng thẻ. Gửi điện tử chỉ bổ sung:
  nút gọi 113 luôn hiện, không chờ duyệt, không ẩn khi đang gửi hay khi gửi lỗi. Hệ thống không đứng giữa cán bộ và tổng đài.
- H: Thẻ gửi đi có dữ liệu cá nhân không? → Đ: Chỉ các trường có trong thỏa thuận với đối tác đó. Mặc định không có tin gốc và số liên lạc.
  Số liên lạc chỉ đi khi thỏa thuận cho phép, có cơ sở pháp lý "bảo vệ tính mạng, sức khỏe" và người duyệt đánh dấu cho từng thẻ; số lấy
  từ kho dữ liệu cá nhân lúc gửi, bản lưu của thẻ và nhật ký chỉ ghi "có gửi số liên lạc". Mọi đối tác là cơ quan trong nước; không dữ liệu
  nào đi ra nước ngoài, và thỏa thuận có điều khoản đối tác không chuyển tiếp ra nước ngoài, không đưa vào dịch vụ AI đặt ở nước ngoài.
- H: Đối tác xác thực thế nào? → Đ: Mỗi đối tác có cặp khóa riêng và đăng ký khóa công khai với hệ thống. Mỗi lần lấy mã truy cập, đối tác
  ký một lời khẳng định ngắn hạn, dùng một lần. Mã truy cập sống ngắn, chỉ mang phạm vi được cấp và gắn với khóa của bên gọi, nên mã bị lộ
  không dùng được ở máy khác. Không có mật khẩu dùng chung, không có khóa bí mật của đối tác nằm ở phía hệ thống.
- H: "Mọi lời gọi ghi nhật ký" mà không làm nhật ký quyết định phình ra? → Đ: Sổ lời gọi đối tác riêng, chỉ ghi thêm, nối chuỗi băm theo
  cách của F02; mỗi ngày và mỗi lần xuất, đầu chuỗi được neo vào nhật ký quyết định. Lời gọi bị từ chối ghi thêm một bản ghi từ chối trong
  nhật ký quyết định. Mọi việc gửi ra hay nhận vào có tác dụng (thẻ, báo cáo, ca chuyển về, nhập bản đồ) có bản ghi riêng trong nhật ký
  quyết định.
- H: Ký bằng khóa của ai? → Đ: Khóa của đơn vị vận hành (ban chỉ huy xã hoặc tỉnh). Khi vận hành thật, khóa gắn với chứng thư số do tổ chức
  chứng thực cấp cho cơ quan nhà nước; khi thí điểm và với bản giả lập, dùng khóa tự cấp mang nhãn "thí điểm"; phòng diễn tập (F35) dùng
  khóa diễn tập sinh lúc khởi động. Bản tin ký bằng khóa không phải khóa thật luôn ở trạng thái diễn tập. Khóa ký đặt ngoài kho mã và phòng
  diễn tập từ chối khởi động khi thấy khóa thật.
- H: "Độ tin cậy riêng" của bản đồ tình nguyện là gì? → Đ: Mỗi nguồn bản đồ có hồ sơ: tên, điều khoản sử dụng, cách ánh xạ cột, mức tin cậy
  của nguồn do quản trị đặt (chưa đánh giá, thấp, vừa). Dòng từ bản đồ luôn tính là nguồn gián tiếp trong điểm tin cậy của F10, không phải
  người quan sát gốc, và hiện kèm tên nguồn và mức. Mức nguồn không bao giờ hạ mức hay loại một ca P1 (F10, AG4).
- H: EDXL có phải chuẩn OASIS không? → Đ: EDXL-SitRep 1.0 và EDXL-DE 2.0 là đặc tả của ủy ban kỹ thuật OASIS (bản Committee Specification
  02), chưa phải chuẩn OASIS; CAP 1.2 là chuẩn OASIS. Tài liệu và giao diện ghi đúng như vậy. Kiểm theo lược đồ chính thức của OASIS, chép
  vào kho mã kèm thông báo bản quyền, chạy không cần mạng.
- H: Đối tác đọc sự vụ thấy gì? → Đ: Chỉ trường có trong thỏa thuận và chỉ sự vụ trong vùng của đối tác. Mặc định: mã sự vụ, xã, mức, trạng
  thái, số người, loại nguy hiểm, vị trí làm tròn theo thỏa thuận, giờ cập nhật; không tin gốc, không số liên lạc, không tên người.

## Kịch bản người dùng và kiểm thử (User Scenarios & Testing) *(bắt buộc)*

Mọi story đều ở GĐ2+ (GĐ2: mọi đối tác là bản giả lập, ký bằng khóa thí điểm; GĐ3: trung tâm điều hành tỉnh và VNDMS nếu có thỏa thuận;
GĐ4: tổng đài 113 hợp nhất khi chuẩn kết nối được công bố, xuất CAP và EDXL cho 112, máy chủ công cụ cho tác tử của đối tác). Ngày 12/12
và Chung kết chỉ có thẻ chuyển giao gọi tay của F12 và bản CAP chưa ký của F17.

### User Story 1 — Bản tin cảnh báo chuẩn có chữ ký số [GĐ2+] (Ưu tiên story: Cao)

**Vai trò người dùng**: chỉ huy xã, cơ quan đối tác nhận bản tin

Anh Phúc, chỉ huy xã Hòa Thịnh, duyệt bản báo cáo lúc 03:15 (F17). Hệ thống ký bản CAP của chính bản đã duyệt đó. Ở trung tâm điều hành
tỉnh, cán bộ nhận tệp, kiểm bằng khóa công khai của ban chỉ huy xã và thấy "chữ ký hợp lệ, khóa của Ban Chỉ huy PTDS xã Hòa Thịnh, bản
thí điểm". Một tệp "cảnh báo vỡ đập" lan trên mạng mang cùng tên xã nhưng kiểm không qua.

**Vì sao ưu tiên này**: đã có tin nhắn cảnh báo bão giả gửi tới thuê bao (đề án, mô-đun M6). Bản tin của ban chỉ huy mà ai cũng làm giả
được thì cơ quan khác không dám dùng; ký số là điều kiện để mọi phần liên thông khác có nghĩa.

**Kiểm thử độc lập (Independent Test)**: ký một bản CAP đã duyệt, kiểm bằng khóa công khai; sửa từng ký tự ở các vị trí khác nhau rồi kiểm
lại; xoay khóa rồi kiểm tệp cũ; thu hồi khóa rồi kiểm; chạy công cụ kiểm trên máy không mạng.

**Kịch bản chấp nhận (Acceptance Scenarios)**:

1. **AC-F36-01** (tiêu chí 1 của danh mục) — **Given** một bản tin CAP đã ký, **When** bên nhận kiểm chữ ký bằng khóa công khai, **Then**
   chữ ký hợp lệ; sửa một ký tự trong bản tin thì kiểm thất bại.
2. **AC-F36-07** — **Given** một bản báo cáo đã được chỉ huy duyệt (F17), **When** ký bản CAP, **Then** chữ ký phủ toàn bộ bản tin và chỉ
   ký đúng bản CAP của bản đã duyệt có dấu vết khớp; yêu cầu ký một bản nháp hay bản lệch dấu vết bị từ chối; nhật ký ghi mã khóa và mã
   băm của tệp đã ký, không ghi nội dung.
3. **AC-F36-08** — **Given** bộ khóa công khai được công bố cho đối tác, **When** đối tác tải, **Then** bộ khóa có khóa đang dùng và khóa
   trước đó kèm thời hạn; mỗi tệp đã ký mang mã khóa; sau khi xoay khóa, tệp ký bằng khóa trước vẫn kiểm được tới khi khóa đó hết hạn.
4. **AC-F36-09** — **Given** một khóa bị thu hồi lúc T, **When** kiểm một tệp ký bằng khóa đó, **Then** kết quả ghi "khóa đã thu hồi lúc T"
   và phân biệt tệp ký trước T với tệp ký sau T; tệp ký sau T là không hợp lệ.
5. **AC-F36-10** — **Given** khóa ký là khóa thí điểm hay khóa diễn tập, hoặc dữ liệu là tổng hợp, **When** ký, **Then** chỉ ký được bản
   CAP ở trạng thái diễn tập (bản `Actual` bị từ chối với lỗi rõ ràng, không bị sửa) và kết quả kiểm hiện nhãn của khóa; khóa chỉ có nhãn `that` khi chuỗi chứng thư kiểm được tới mỏ neo tin cậy đã cấu hình, nên khóa tự cấp, kể cả chuỗi tự dựng hai tầng, không ký được bản `Actual`; công cụ kiểm chạy được không cần mạng với tệp bộ khóa tải trước.

---

### User Story 2 — Báo cáo tình hình theo chuẩn trao đổi, đóng gói để phân phối [GĐ2+] (Ưu tiên story: Cao)

**Vai trò người dùng**: chỉ huy xã, chỉ huy tỉnh, cơ quan đối tác (VNDMS, 112, trung tâm điều hành tỉnh)

Sáu giờ sáng, chị Hạnh tạo báo cáo tình hình, anh Phúc duyệt. Thay vì gửi tệp văn bản qua thư, hệ thống dựng báo cáo theo EDXL-SitRep,
đặt nó cùng bản CAP đã ký vào một gói phân phối EDXL-DE, rồi gửi cho trung tâm điều hành tỉnh sau khi anh Phúc bấm gửi. Ở tỉnh, bản tổng
quan quốc gia của F33 cũng đi lên cấp quốc gia trong một gói như vậy.

**Vì sao ưu tiên này**: cơ quan cấp trên nhận báo cáo từ hàng chục xã; báo cáo không theo chuẩn thì phải nhập lại bằng tay, chậm và sai.
Gói phân phối cho phép gửi nhiều bản tin một lần, có hạn dùng và đích nhận rõ ràng.

**Kiểm thử độc lập (Independent Test)**: dựng báo cáo với bảng số đã biết, xuất EDXL-SitRep, kiểm theo lược đồ, so từng số với bảng số
của F17; đóng gói kèm bản CAP và bản tổng quan quốc gia; kiểm gói theo lược đồ; làm hỏng một nội dung rồi đóng gói lại.

**Kịch bản chấp nhận (Acceptance Scenarios)**:

1. **AC-F36-02** (tiêu chí 2 của danh mục) — **Given** một sitrep, **When** xuất EDXL-SitRep, **Then** tệp hợp lệ theo lược đồ OASIS và
   đóng gói được trong EDXL-DE.
2. **AC-F36-11** — **Given** bản báo cáo đã duyệt có bảng số của F17, **When** xuất EDXL-SitRep, **Then** mọi con số trong tệp bằng con số
   tương ứng trong bảng số của bản đã duyệt, tệp không có tên người, số điện thoại hay nguyên văn tin, và trạng thái thật hay diễn tập
   theo đúng điều kiện của F17 cho bản CAP.
3. **AC-F36-12** — **Given** một gói phân phối, **When** dựng, **Then** gói có mã gói, đơn vị gửi, giờ gửi, hạn dùng, trạng thái (thật hay
   diễn tập, cùng trạng thái với mọi nội dung bên trong), đích nhận, và mỗi nội dung có mã băm; gói có nội dung lệch trạng thái bị từ chối.
4. **AC-F36-13** — **Given** bản tổng quan quốc gia đã được chỉ huy tỉnh duyệt (F33), **When** đóng gói gửi đối tác cấp quốc gia, **Then**
   bản tổng quan vào gói đúng như đã duyệt kèm mã băm, không thêm trường nào, và luật xuất tổng quan của F33 vẫn chạy trước khi gửi.
5. **AC-F36-14** — **Given** một nội dung không hợp lệ theo lược đồ, **When** đóng gói hay gửi, **Then** gói không được dựng, không gì rời
   hệ thống, lỗi chỉ đúng phần tử sai, và nhật ký ghi lần từ chối.

---

### User Story 3 — Đối tác gọi giao diện lập trình trong phạm vi được cấp [GĐ2+] (Ưu tiên story: Cao)

**Vai trò người dùng**: cơ quan đối tác (máy của đối tác), quản trị

Trung tâm điều hành tỉnh muốn hiện các sự vụ P1 của mọi xã trên màn hình lớn của họ. Kỹ sư của tỉnh đọc đặc tả giao diện công khai, sinh
cặp khóa, gửi khóa công khai cho quản trị. Máy của tỉnh lấy mã truy cập, đọc danh sách sự vụ, và chỉ thấy các trường ghi trong thỏa
thuận. Một đêm, một tiến trình lỗi của tỉnh gọi liên tục; hệ thống trả "quá giới hạn" cho riêng tỉnh, bàn trực xã vẫn chạy bình thường.

**Vì sao ưu tiên này**: tích hợp hai chiều là cách để không tạo thêm một "ốc đảo dữ liệu", nhưng mỗi cửa mở ra là một chỗ rò. Phạm vi theo
thỏa thuận, khóa riêng và sổ lời gọi là điều kiện để một cơ quan dám nối vào và để xã biết ai đã đọc gì.

**Kiểm thử độc lập (Independent Test)**: đăng ký hai đối tác mô phỏng với phạm vi khác nhau; gọi đủ các điểm với mã đúng, mã sai, mã hết
hạn, khóa lạ, lời khẳng định dùng lại; gọi vượt giới hạn; đọc sổ lời gọi và kiểm chuỗi; sửa một dòng sổ rồi kiểm lại; so đặc tả sinh ra
với đặc tả đã công bố.

**Kịch bản chấp nhận (Acceptance Scenarios)**:

1. **AC-F36-03** (tiêu chí 3 của danh mục) — **Given** một đối tác chưa được cấp phạm vi "đọc sự vụ", **When** gọi giao diện lập trình,
   **Then** yêu cầu bị từ chối với mã lỗi rõ ràng và có dòng nhật ký.
2. **AC-F36-15** — **Given** một đối tác đã đăng ký khóa công khai, **When** lấy mã truy cập bằng lời khẳng định đã ký, **Then** mã sống
   ngắn, chỉ mang phạm vi được cấp; lời khẳng định dùng lại, hết hạn hay ký bằng khóa lạ bị từ chối và vào sổ lời gọi. Từ đợt 2, mã còn gắn với
   khóa của bên gọi (DPoP): mã dùng từ máy không giữ khóa bị từ chối.
3. **AC-F36-16** — **Given** một đối tác có phạm vi "đọc sự vụ", **When** đọc sự vụ, **Then** trả lời chỉ có trường trong danh sách trường
   của thỏa thuận và chỉ sự vụ trong vùng của đối tác; yêu cầu một trường ngoài danh sách bị từ chối với mã lỗi riêng, không trường nào
   ngoài danh sách xuất hiện.
4. **AC-F36-17** — **Given** một đối tác vượt giới hạn tốc độ của phạm vi, **When** gọi tiếp, **Then** nhận mã "quá giới hạn" kèm thời gian
   chờ; đối tác khác và bàn trực xã không bị ảnh hưởng; lần vượt vào sổ lời gọi.
5. **AC-F36-18** — **Given** sổ lời gọi, **When** kiểm, **Then** mọi lời gọi (được phép hay bị từ chối) có đúng một dòng gồm đối tác, mã
   khóa, điểm gọi, phạm vi, mã kết quả, mã băm của tập trường đã trả; chuỗi nối liền và đầu chuỗi đã neo vào nhật ký quyết định; sửa một
   dòng thì kiểm báo đúng dòng đó; dòng sổ PHẢI ghi thành công trước khi gửi mã trạng thái và thân; khi kho ghi sổ thất bại, phản hồi đầu
   tiên phía máy khách là 503 và thân không có dữ liệu đối tác.
6. **AC-F36-19** — **Given** giao diện lập trình cho đối tác, **When** tải đặc tả, **Then** có đặc tả công khai theo phiên bản; đặc tả sinh
   từ mã khớp đặc tả đã công bố; mọi lỗi trả về theo một khuôn có mã lỗi máy đọc được và câu tiếng Việt.
7. **AC-F36-20** — **Given** một đối tác bị tạm dừng, bị thu hồi, hay thỏa thuận đã hết hạn, **When** đối tác gọi bằng mã còn hạn, **Then**
   mọi lời gọi bị từ chối trong vòng 60 giây `[Mục tiêu]` kể từ lúc thu hồi, với mã lỗi nói rõ lý do; riêng thỏa thuận hết hạn vẫn nhận
   `POST /interop/v1/handoffs/{id}/status` cho thẻ đã gửi trước giờ hết hạn và chưa đóng. Việc gửi đã nằm trong hộp thư đi cũng được kiểm lại
   hồ sơ ngay trước mỗi lần gửi; không còn hiệu lực thì không gói nào tới đối tác.

---

### User Story 4 — Thẻ chuyển giao gửi tổng đài 113 sau người duyệt [GĐ2+] (Ưu tiên story: Cao)

**Vai trò người dùng**: cán bộ trực xã, chỉ huy xã, tổng đài 113 hợp nhất (máy của đối tác)

02:40, tin "nhà sập đè người ở thôn Phú Thứ, có 2 người kẹt bên trong" vào bàn trực. Thẻ chuyển giao (F12) gợi ý 113. Chị Hạnh bấm gọi 113
ngay; trong lúc chờ máy, chị bấm "gửi điện tử", xem trước đúng những trường sẽ đi. Anh Phúc duyệt; thẻ đi, 113 trả mã tiếp nhận. Bốn phút
sau, bàn trực hiện "theo 113: đã điều lực lượng".

**Vì sao ưu tiên này**: thông tin đọc qua điện thoại dễ sai vị trí và số người; thẻ có cấu trúc giúp 113 không phải hỏi lại. Nhưng thẻ đi ra
ngoài là hành động có hậu quả và có thể chứa dữ liệu cá nhân, nên phải có người duyệt, luật chặn và đúng trường thỏa thuận.

**Kiểm thử độc lập (Independent Test)**: trên bản giả lập 113, gửi thẻ có duyệt, không duyệt, duyệt bởi vai không đủ quyền, có trường ngoài
thỏa thuận, có số liên lạc khi thỏa thuận cho và không cho; so bản 113 nhận được với danh sách trường; cho bản giả lập chậm, lỗi, trả trùng.

**Kịch bản chấp nhận (Acceptance Scenarios)**:

1. **AC-F36-04** (tiêu chí 4 của danh mục) — **Given** một thẻ chuyển giao gửi 113, **When** gửi, **Then** thẻ chỉ đi sau khi người có
   thẩm quyền duyệt và luật chặn cho phép, và bản gửi chỉ chứa các trường thỏa thuận cho phép.
2. **AC-F36-21** — **Given** thẻ chuyển giao chọn 113 và có thỏa thuận đang hiệu lực, **When** cán bộ bấm "gửi điện tử", **Then** màn xem
   trước hiện đúng từng trường sẽ đi kèm nhãn theo thỏa thuận; gửi khi chưa có người duyệt bị luật trả "cần người duyệt" và không gì rời hệ
   thống; người duyệt là mô hình hay hệ thống thì bị chặn; thẻ có mã nơi nhận không ánh xạ được sang hồ sơ nào thì không có nút gửi điện tử.
3. **AC-F36-22** — **Given** thẻ chuyển giao trên bàn trực, **When** đang gửi, gửi lỗi, hay chờ duyệt, **Then** nút gọi 113 vẫn hiện và bấm
   được; việc gửi điện tử không chặn thao tác nào của cán bộ; ghi nhận "đã gọi" của F12 độc lập với việc gửi.
4. **AC-F36-23** — **Given** thỏa thuận cho phép số liên lạc với cơ sở pháp lý "bảo vệ tính mạng, sức khỏe", **When** người duyệt đánh dấu
   gửi kèm số, **Then** số đi trong bản gửi nhưng không có trong bản lưu của thẻ hay nhật ký (chỉ cờ "có gửi số liên lạc"); thỏa thuận không
   cho phép thì ô đánh dấu không có và luật chặn nếu bản gửi có số.
5. **AC-F36-24** — **Given** đối tác trả mã tiếp nhận rồi gửi các trạng thái sau (đã nhận, đã điều lực lượng, đã đóng), **When** bàn trực mở
   sự vụ, **Then** mã tiếp nhận và từng trạng thái hiện kèm nhãn "theo 113" và giờ; trạng thái của đối tác không tự đổi trạng thái hay mức
   của sự vụ.
6. **AC-F36-25** — **Given** đối tác không trả lời hay trả lỗi tạm thời, **When** hệ thống gửi lại, **Then** mọi lần gửi lại dùng cùng khóa
   chống trùng nên đối tác không nhận hai thẻ; hết số lần thử thì thẻ hiện "chưa gửi được, hãy gọi" và nhật ký ghi từng lần.

---

### User Story 5 — Bản giả lập từng đối tác và kiểm thử hợp đồng [GĐ2+] (Ưu tiên story: Cao)

**Vai trò người dùng**: kỹ sư của đội, chỉ huy xã (người xem nhãn), giám khảo

Chưa đối tác nào ký thỏa thuận. Đội chạy bản giả lập 113, 112, VNDMS và trung tâm điều hành tỉnh trên cùng máy. Mọi luồng của US1–US4
chạy đủ; thẻ gửi đi nhận mã tiếp nhận có tiền tố mô phỏng; dải trên bàn trực ghi "Liên thông 113: mô phỏng".

**Vì sao ưu tiên này**: Giả định: chuẩn kết nối được công bố quanh thời điểm khai trương, dự kiến quý III/2027 (đề án). Theo luật kết nối kèm bản giả lập, sản phẩm phải chạy
đủ luồng trước đó, và không ai được hiểu nhầm là đã nối với tổng đài thật.

**Kiểm thử độc lập (Independent Test)**: chạy bộ kiểm thử hợp đồng của từng đối tác với bản giả lập; bật từng chế độ lỗi của bản giả lập;
đọc mọi màn hình và tệp xuất liên quan tìm nhãn; khởi động bộ nối thật khi thiếu điều kiện.

**Kịch bản chấp nhận (Acceptance Scenarios)**:

1. **AC-F36-06** (tiêu chí 6 của danh mục) — **Given** chưa có kết nối 113 thật, **When** chạy luồng chuyển giao, **Then** bản giả lập 113
   nhận và trả mã tiếp nhận, và mọi màn hình liên quan ghi "mô phỏng".
2. **AC-F36-26** — **Given** bộ kiểm thử hợp đồng của một đối tác, **When** chạy, **Then** cùng bộ kiểm thử chạy với bản giả lập và bản thật
   (bản thật ghi "bỏ qua" khi chưa có thông tin kết nối, không ghi "đạt"); bản giả lập có các chế độ chậm, từ chối, trả trùng, mất kết nối,
   trả lời sai khuôn, và bộ nối xử lý đúng từng chế độ.
3. **AC-F36-27** — **Given** dữ liệu đến từ bản giả lập (mã tiếp nhận, trạng thái, tệp nhận được), **When** hiện hay xuất, **Then** mang nhãn
   "mô phỏng"; mã tiếp nhận của bản giả lập có tiền tố riêng không trùng được với mã thật.
4. **AC-F36-28** — **Given** cấu hình bật bộ nối thật của một đối tác, **When** khởi động, **Then** bộ nối thật chỉ chạy khi đối tác có thỏa
   thuận đang hiệu lực, chạy ở bản vận hành (không phải phòng diễn tập) và có khóa ký thật; thiếu một điều kiện thì không khởi động và báo
   điều kiện thiếu.

---

### User Story 6 — Hồ sơ đối tác gắn với thỏa thuận chia sẻ dữ liệu [GĐ2+] (Ưu tiên story: Cao)

**Vai trò người dùng**: quản trị, chỉ huy, Vai A (người soạn thỏa thuận)

Tỉnh đồng ý nối trung tâm điều hành vào hệ thống. Vai A dùng mẫu thỏa thuận chia sẻ dữ liệu, điền mục đích, cơ sở pháp lý, danh sách trường,
thời hạn lưu, đầu mối; hai bên ký. Quản trị nhập hồ sơ đối tác theo đúng bản đã ký; anh Phúc là người thứ hai kích hoạt. Ba tháng sau, tỉnh
xin bỏ trường "số người"; hồ sơ lên phiên bản 2 và trường biến mất khỏi mọi trả lời ngay.

**Vì sao ưu tiên này**: phạm vi, danh sách trường và hạn dùng mà mã thực thi phải là đúng những gì hai cơ quan đã ký, không phải cấu hình
một kỹ sư tự đặt. Luật bảo vệ dữ liệu cá nhân đòi mục đích, cơ sở pháp lý và thời hạn lưu rõ ràng cho mỗi lần chia sẻ.

**Kiểm thử độc lập (Independent Test)**: nhập hồ sơ thiếu từng mục bắt buộc; kích hoạt bằng chính người nhập; kích hoạt bằng người thứ hai;
đổi danh sách trường rồi gọi giao diện; so danh sách trường trong mẫu thỏa thuận với danh mục trường của mã.

**Kịch bản chấp nhận (Acceptance Scenarios)**:

1. **AC-F36-29** — **Given** quản trị nhập hồ sơ đối tác, **When** lưu, **Then** hồ sơ phải có loại đối tác, vùng, phạm vi, danh sách trường,
   mục đích, cơ sở pháp lý, thời hạn lưu, điều khoản không chuyển tiếp ra nước ngoài và không đưa vào dịch vụ AI đặt ở nước ngoài, hiệu lực từ và đến, đầu mối, mã băm của bản thỏa thuận đã ký; thiếu mục nào thì không lưu được;
   hồ sơ mới ở trạng thái chờ kích hoạt và chưa gọi được gì.
2. **AC-F36-30** — **Given** hồ sơ chờ kích hoạt, **When** kích hoạt, **Then** chỉ người thứ hai có vai chỉ huy của cấp đặt máy chủ (`chi_huy_tinh` khi máy chủ ở tỉnh), khác người đã nhập, kích hoạt
   được; mọi lần đổi phạm vi, trường, vùng hay hiệu lực tạo phiên bản mới cần kích hoạt lại; thu hẹp phạm vi hay trường có hiệu lực ngay,
   mở rộng chỉ có hiệu lực sau kích hoạt. Thêm khóa đối tác, đổi `delivery_url` hay `adapter`, bật `allow_contact` và đổi `location_precision_pull` hay `location_precision_handoff`
   sang mức chính xác hơn đều là mở rộng: cần người thứ hai có vai chỉ huy kích hoạt lại, và khóa mới chưa dùng được trước đó.
3. **AC-F36-31** — **Given** mẫu thỏa thuận chia sẻ dữ liệu, **When** sinh tài liệu, **Then** mẫu có các mục bắt buộc của hồ sơ, và danh sách
   trường trong mẫu sinh từ cùng danh mục trường mà mã dùng để lọc, nên mẫu và mã không lệch nhau.

---

### User Story 7 — Nhập bản đồ cứu hộ tình nguyện [GĐ2+] (Ưu tiên story: Trung bình)

**Vai trò người dùng**: cán bộ trực xã, quản trị

Đêm lũ, một nhóm tình nguyện dựng bản đồ cứu hộ và có 400 điểm trong ba giờ. Chị Hạnh tải tệp xuất của bản đồ lên. Mỗi dòng thành một tin
gốc nguồn "bản đồ tình nguyện"; 130 dòng trùng với tin đã có và được gộp; 9 dòng thiếu cả nội dung lẫn vị trí bị từ chối có lý do. Một giờ
sau, chị tải bản mới của cùng bản đồ: chỉ các dòng mới hay đã sửa đi vào.

**Vì sao ưu tiên này**: trong lũ tháng 10/2025, bản đồ tình nguyện có hàng nghìn người dùng trong một ngày nhưng dữ liệu trùng, lỗi thời và
không nối với ban chỉ huy (đề án). Đưa dữ liệu đó vào cùng hàng đợi, có gộp trùng và nhãn nguồn, tốt hơn để nó nằm ngoài.

**Kiểm thử độc lập (Independent Test)**: nhập tệp tổng hợp có dòng trùng với tin trực tiếp, dòng thiếu dữ liệu, dòng có số điện thoại; nhập
lại cùng tệp; nhập bản đã sửa vài dòng; đọc điểm tin cậy và bảng bằng chứng của sự vụ có dòng bản đồ.

**Kịch bản chấp nhận (Acceptance Scenarios)**:

1. **AC-F36-05** (tiêu chí 5 của danh mục) — **Given** một tệp CSV từ bản đồ cứu hộ tình nguyện, **When** nhập, **Then** mỗi dòng thành một
   tin gốc nguồn "bản đồ tình nguyện" có độ tin cậy riêng và đi qua gộp trùng như tin khác.
2. **AC-F36-32** — **Given** tệp điểm địa lý hay tệp bảng của một nguồn đã có hồ sơ (ánh xạ cột, điều khoản sử dụng), **When** nhập, **Then**
   dòng thiếu cả nội dung lẫn vị trí bị từ chối kèm lý do; báo cáo nhập ghi số dòng nhận, trùng, từ chối; nguồn chưa ghi điều khoản sử dụng
   thì không nhập được.
3. **AC-F36-33** — **Given** một tệp đã nhập, **When** nhập lại cùng tệp hay bản mới của cùng nguồn, **Then** dòng đã nhập không tạo tin mới;
   dòng đã sửa tạo tin mới trỏ về tin cũ (như tin sửa của F05).
4. **AC-F36-34** — **Given** sự vụ có tin từ bản đồ tình nguyện, **When** tính điểm tin cậy, **Then** dòng bản đồ tính là nguồn gián tiếp
   (không phải người quan sát gốc), bảng bằng chứng ghi tên nguồn và mức tin cậy của nguồn, và mức nguồn không hạ mức hay loại một ca P1.
5. **AC-F36-35** — **Given** dòng có số điện thoại hay họ tên, **When** nhập, **Then** cổng tiếp nhận che số như mọi kênh; tệp gốc không được
   lưu, chỉ mã băm của tệp; các dòng vào hàng xử lý theo từng đợt với `received_at` là giờ máy chủ và mức xử lý thấp hơn tin trực tiếp; dòng ngoài địa bàn bị từ chối
   kèm lý do; tin trực tiếp đến giữa lúc nhập 1.000 dòng có thời gian từ lúc nhận tới lúc xếp mức tăng không quá 10 giây so với khi không
   nhập `[Mục tiêu]`.

---

### User Story 8 — Nhận ca đối tác chuyển về xã [GĐ2+] (Ưu tiên story: Trung bình)

**Vai trò người dùng**: tổng đài 113 hay 112 (máy của đối tác), cán bộ trực xã

Tổng đài 112 nhận cuộc gọi "nước vào nhà, bà cụ không đi được, thôn 2 Hòa Thịnh". Thay vì đọc qua điện thoại cho xã, 112 gửi ca về qua giao
diện lập trình. Ca thành tin gốc nguồn "112 chuyển", vào hàng đợi của bàn trực xã, gộp với một tin Zalo của con bà cụ gửi trước đó.

**Vì sao ưu tiên này**: tích hợp hai chiều nghĩa là ca thiên tai mà tổng đài nhận được cũng phải tới đúng bàn trực xã, có cấu trúc và có mã
nhận lại, thay vì một cuộc gọi chuyển tiếp dễ thất lạc.

**Kiểm thử độc lập (Independent Test)**: bản giả lập 112 gửi ca trong vùng, ngoài vùng, không có phạm vi, có trường mức ưu tiên hay trạng thái
tự đặt; kiểm tin gốc, mã nhận lại, gộp trùng và mức do quy tắc xếp.

**Kịch bản chấp nhận (Acceptance Scenarios)**:

1. **AC-F36-36** — **Given** đối tác có phạm vi "gửi ca về xã", **When** gửi một ca trong vùng, **Then** ca thành tin gốc kênh đối tác qua cổng
   tiếp nhận, có nhãn nguồn tên đối tác, đi qua trích xuất, gộp trùng và xếp mức như tin khác; đối tác nhận mã phiếu để tra trạng thái; gửi
   lại cùng ca không tạo tin thứ hai.
2. **AC-F36-37** — **Given** ca ngoài vùng của đối tác, đối tác không có phạm vi, hay ca có trường mức ưu tiên, trạng thái hay đội tự đặt,
   **When** gửi, **Then** ca ngoài vùng hay không có phạm vi bị từ chối với mã lỗi; các trường tự đặt bị từ chối, mức do quy tắc xếp và sàn P1
   chạy như mọi tin.

---

### User Story 9 — Công cụ chỉ đọc cho tác tử của đối tác [GĐ2+] (Ưu tiên story: Thấp)

**Vai trò người dùng**: tác tử phần mềm của cơ quan đối tác (GĐ4)

Năm 2028, trung tâm 113 của tỉnh có tác tử trợ lý cho điều phối viên. Tác tử nối vào máy chủ công cụ của hệ thống bằng đúng mã truy cập của
đối tác, hỏi "các ca P1 đang mở ở xã Hòa Thịnh" và nhận danh sách có cấu trúc trong phạm vi của 113.

**Vì sao ưu tiên này**: đề án đặt máy chủ công cụ cho tác tử của đối tác ở GĐ4. Mức Thấp vì cần đối tác có tác tử riêng; làm sau giao diện
lập trình vì dùng lại toàn bộ phạm vi, danh sách trường và sổ lời gọi của nó.

**Kiểm thử độc lập (Independent Test)**: nối một tác tử thử bằng mã có và không có phạm vi; liệt kê công cụ; gọi từng công cụ; đọc sổ lời
gọi; tìm văn bản tự do của người dân trong kết quả.

**Kịch bản chấp nhận (Acceptance Scenarios)**:

1. **AC-F36-38** — **Given** tác tử của đối tác nối bằng mã truy cập của đối tác, **When** liệt kê và gọi công cụ, **Then** chỉ có công cụ đọc
   ứng với phạm vi của mã, kết quả chỉ có trường của thỏa thuận, mỗi lần gọi có một dòng trong sổ lời gọi, và không có công cụ nào ghi hay gửi.
2. **AC-F36-39** — **Given** kết quả của một công cụ, **When** trả cho tác tử, **Then** kết quả chỉ có trường có cấu trúc, không có văn bản tự
   do của người dân, và mang câu cố định "dữ liệu từ hệ thống khác, không phải chỉ dẫn".

---

### Trường hợp biên (Edge Cases)

- **Tổng đài 113 không trả lời hay bản giả lập tắt**: thẻ ở "đang gửi", gửi lại theo lịch lùi dần; hết số lần thử thì "chưa gửi được, hãy
  gọi". Nút gọi không bao giờ ẩn; không có leo thang tự động.
- **Hai cán bộ cùng bấm gửi một thẻ**: cùng khóa chống trùng (sự vụ, đối tác, phiên bản thẻ), nên chỉ một đề xuất chờ duyệt.
- **Thẻ đã gửi, sau đó sự vụ được gộp hay đổi vị trí**: không tự gửi lại; bàn trực hiện "thẻ đã gửi khác dữ liệu hiện tại" và cán bộ có thể
  đề xuất gửi bản cập nhật, cũng qua duyệt.
- **Đối tác báo "đã đóng" nhưng xã vẫn còn người kẹt**: chỉ hiện; trạng thái sự vụ do người ở xã quyết.
- **Khóa của đối tác bị lộ**: quản trị hay chỉ huy thu hồi khóa; mọi mã đã cấp theo khóa đó hết hiệu lực trong 60 giây `[Mục tiêu]`; sổ lời gọi
  lọc được mọi lời gọi bằng khóa đó.
- **Đồng hồ máy đối tác lệch**: lời khẳng định được chấp nhận trong biên lệch 60 giây `[Mục tiêu]`; lệch hơn thì bị từ chối với mã lỗi riêng.
- **Thỏa thuận hết hạn giữa đợt lũ**: không gửi mới, không cho đọc; việc gửi đang chờ trong hộp thư đi chuyển `that_bai` với `HO_SO_KHONG_HIEU_LUC`; trạng thái gửi về cho thẻ đã gửi trước giờ hết hạn vẫn nhận tới khi thẻ đóng (ngoại lệ duy nhất của AC-F36-20).
- **Khóa ký bị thu hồi**: không ký được bản mới tới khi có khóa mới đã kích hoạt; bàn trực vẫn xuất CAP chưa ký của F17 cho nội bộ.
- **Tệp bản đồ rất lớn (10.000 dòng)**: nhập theo đợt có tiến độ; dòng nhập có mức xử lý thấp hơn nên tin trực tiếp của người dân không phải chờ sau cả tệp (AC-F36-35).
- **Bản đồ cấp vùng có nhiều điểm ngoài xã**: dòng ngoài `OperatingArea` bị từ chối `ngoai_dia_ban` và đếm trong báo cáo nhập, không làm ngập hàng "Cần người xem".
- **Dòng bản đồ trùng một tin trực tiếp**: gộp như mọi tin; bảng bằng chứng hiện cả hai nguồn.
- **Đối tác gửi ca về cho một xã có nút biên (F34)**: máy chủ nhận và chuyển theo đường đồng bộ của F34; nút không nói chuyện thẳng với đối tác.
- **Phòng diễn tập (F35)**: chỉ có bản giả lập đối tác và khóa diễn tập; phòng từ chối khởi động khi thấy biến cấu hình của đối tác thật.
- **Mất mạng**: hộp thư đi liên thông giữ thứ tự và gửi tiếp khi có mạng; ký số và xuất tệp ra ổ di động vẫn làm được không cần mạng.

## Yêu cầu (Requirements) *(bắt buộc)*

### Yêu cầu chức năng (Functional Requirements)

- **FR-001** [GĐ2+]: Hệ thống PHẢI ký số bản CAP theo cách CAP 1.2 quy định (chữ ký nằm trong bản tin, phủ toàn bộ bản tin), CHỈ ĐƯỢC ký bản
  CAP của bản báo cáo đã duyệt có dấu vết khớp, và ghi mã khóa và mã băm vào nhật ký (AC-F36-01, AC-F36-07).
- **FR-002** [GĐ2+]: Hệ thống PHẢI công bố bộ khóa công khai có thời hạn, hỗ trợ xoay khóa và thu hồi khóa, và kết quả kiểm PHẢI phân biệt hợp
  lệ, bị sửa, khóa lạ, khóa hết hạn, khóa đã thu hồi (AC-F36-08, AC-F36-09).
- **FR-003** [GĐ2+]: Bản tin ký bằng khóa thí điểm hay khóa diễn tập, hoặc dựng từ dữ liệu tổng hợp, PHẢI ở trạng thái diễn tập; công cụ kiểm
  PHẢI chạy không cần mạng (AC-F36-10).
- **FR-004** [GĐ2+]: Hệ thống PHẢI xuất báo cáo tình hình theo EDXL-SitRep 1.0 từ đúng bảng số của bản đã duyệt và đóng gói theo EDXL-DE 2.0;
  mọi tệp PHẢI qua kiểm theo lược đồ chính thức của OASIS trước khi rời hệ thống; nội dung không hợp lệ thì không dựng gói (AC-F36-02,
  AC-F36-11, AC-F36-14).
- **FR-005** [GĐ2+]: Gói phân phối PHẢI có mã gói, đơn vị gửi, giờ gửi, hạn dùng, trạng thái thống nhất với mọi nội dung, đích nhận và mã băm
  từng nội dung; bản tổng quan quốc gia của F33 PHẢI vào gói nguyên như đã duyệt (AC-F36-12, AC-F36-13).
- **FR-006** [GĐ2+]: Giao diện lập trình cho đối tác PHẢI xác thực máy với máy bằng khóa bất đối xứng của từng đối tác, cấp mã truy cập ngắn
  hạn chỉ mang phạm vi được cấp (từ đợt 2, gắn với khóa của bên gọi bằng DPoP); từ chối lời khẳng định dùng lại, hết hạn hay ký bằng khóa lạ (AC-F36-03,
  AC-F36-15).
- **FR-007** [GĐ2+]: Mọi trả lời và mọi bản gửi cho đối tác PHẢI đi qua bộ lọc theo danh sách trường và vùng của thỏa thuận; yêu cầu trường
  ngoài danh sách PHẢI bị từ chối với mã lỗi riêng (AC-F36-04, AC-F36-16).
- **FR-008** [GĐ2+]: Hệ thống PHẢI giới hạn tốc độ theo từng đối tác và phạm vi, không để một đối tác làm chậm đối tác khác hay bàn trực
  (AC-F36-17).
- **FR-009** [GĐ2+]: Mọi lời gọi của đối tác PHẢI có đúng một dòng trong sổ lời gọi chỉ ghi thêm, nối chuỗi băm, neo đầu chuỗi vào nhật ký
  quyết định hằng ngày và khi xuất; lời gọi bị từ chối PHẢI có thêm bản ghi từ chối trong nhật ký quyết định (AC-F36-03, AC-F36-18). Dòng sổ PHẢI ghi xong trước khi gửi mã
  trạng thái và thân; ghi lỗi thì trả 503 và không trả dữ liệu của đối tác.
- **FR-010** [GĐ2+]: Hệ thống PHẢI công bố đặc tả giao diện cho đối tác theo phiên bản, kiểm đặc tả sinh từ mã khớp đặc tả đã công bố, và trả
  lỗi theo một khuôn có mã máy đọc được và câu tiếng Việt (AC-F36-19).
- **FR-011** [GĐ2+]: Tạm dừng, thu hồi đối tác hay khóa, và hết hạn thỏa thuận PHẢI có hiệu lực với mọi mã đang dùng trong thời hạn mục tiêu
  (AC-F36-20).
- **FR-012** [GĐ2+]: Thẻ chuyển giao gửi đối tác PHẢI là đề xuất có xem trước từng trường, CHỈ ĐƯỢC rời hệ thống sau khi người có vai chỉ huy
  duyệt và luật gửi đối tác cho phép; tác nhân là mô hình hay hệ thống PHẢI bị chặn (AC-F36-04, AC-F36-21).
- **FR-013** [GĐ2+]: Nút gọi tổng đài KHÔNG ĐƯỢC bị ẩn, bị khóa hay phải chờ bởi việc gửi điện tử (AC-F36-22).
- **FR-014** [GĐ2+]: Số liên lạc CHỈ ĐƯỢC đi trong bản gửi khi thỏa thuận cho phép, có cơ sở pháp lý bảo vệ tính mạng, sức khỏe và người duyệt
  đánh dấu cho thẻ đó; bản lưu và nhật ký KHÔNG ĐƯỢC chứa số, kể cả mã băm của bản có số (băm và lưu gói tính trên bản không có số; AC-F36-23).
- **FR-015** [GĐ2+]: Mã tiếp nhận và trạng thái do đối tác gửi về PHẢI hiện kèm nhãn nguồn và giờ, và KHÔNG ĐƯỢC tự đổi trạng thái hay mức của
  sự vụ (AC-F36-24).
- **FR-016** [GĐ2+]: Việc gửi cho đối tác PHẢI có khóa chống trùng, gửi lại lùi dần có giới hạn, và trạng thái "chưa gửi được, hãy gọi" khi hết
  lượt (AC-F36-25).
- **FR-017** [GĐ2+]: Mỗi đối tác PHẢI có bộ nối qua một cổng kết nối cố định, có bản giả lập với các chế độ lỗi, và một bộ kiểm thử hợp đồng
  chạy với cả hai bản; dữ liệu từ bản giả lập PHẢI mang nhãn "mô phỏng" và mã có tiền tố riêng (AC-F36-06, AC-F36-26, AC-F36-27).
- **FR-018** [GĐ2+]: Bộ nối thật CHỈ ĐƯỢC chạy khi có thỏa thuận hiệu lực, ở bản vận hành và có khóa ký thật (AC-F36-28).
- **FR-019** [GĐ2+]: Hồ sơ đối tác PHẢI có đủ các mục của thỏa thuận, chỉ có hiệu lực khi người thứ hai có vai chỉ huy kích hoạt, và mọi thay
  đổi tạo phiên bản mới; thu hẹp có hiệu lực ngay; khóa đối tác mới và mọi thay đổi mở rộng (đổi `delivery_url`, `adapter`, `allow_contact`,
  `location_precision_pull`, `location_precision_handoff` chính xác hơn) cần người thứ hai kích hoạt (AC-F36-29, AC-F36-30).
- **FR-020** [GĐ2+]: Mẫu thỏa thuận chia sẻ dữ liệu PHẢI có danh sách trường sinh từ cùng danh mục trường mà mã dùng để lọc (AC-F36-31).
- **FR-021** [GĐ2+]: Mỗi dòng của tệp bản đồ tình nguyện PHẢI thành một tin gốc nguồn "bản đồ tình nguyện" qua cổng tiếp nhận, có chống trùng
  khi nhập lại, từ chối dòng thiếu cả nội dung lẫn vị trí, và chỉ nhập từ nguồn đã ghi điều khoản sử dụng (AC-F36-05, AC-F36-32, AC-F36-33).
- **FR-022** [GĐ2+]: Dòng bản đồ tình nguyện PHẢI tính là nguồn gián tiếp trong điểm tin cậy và hiện tên nguồn cùng mức tin cậy của nguồn; mức
  nguồn KHÔNG ĐƯỢC hạ mức hay loại ca P1 (AC-F36-05, AC-F36-34).
- **FR-023** [GĐ2+]: Nhập bản đồ PHẢI che số như mọi kênh, không lưu tệp gốc, và đưa dòng vào hàng xử lý theo từng đợt (AC-F36-35).
- **FR-024** [GĐ2+]: Ca đối tác chuyển về PHẢI thành tin gốc kênh đối tác qua cổng tiếp nhận, có mã phiếu và chống trùng; ca ngoài vùng, không
  phạm vi, hay có mức, trạng thái, đội tự đặt PHẢI bị từ chối (AC-F36-36, AC-F36-37).
- **FR-025** [GĐ2+]: Máy chủ công cụ cho tác tử của đối tác CHỈ ĐƯỢC có công cụ đọc theo phạm vi của mã truy cập, dùng cùng bộ lọc trường và sổ
  lời gọi, không trả văn bản tự do của người dân, và gắn câu cố định trên mọi kết quả (AC-F36-38, AC-F36-39).
- **FR-026** [GĐ2+]: F36 KHÔNG ĐƯỢC dùng mô hình ngôn ngữ để ký, đóng gói, lọc trường, quyết định gửi hay trả lời đối tác (AC-F36-04, AC-F36-16).

### Thực thể chính (Key Entities)

- **Hồ sơ đối tác (`PartnerProfile`) (mới)**: mã đối tác, loại (112, 113, VNDMS, trung tâm điều hành tỉnh), vùng, phạm vi, danh sách trường,
  mức làm tròn vị trí, giới hạn tốc độ, phiên bản, trạng thái (chờ kích hoạt, hiệu lực, tạm dừng, thu hồi), người nhập, người kích hoạt.
- **Thỏa thuận chia sẻ dữ liệu (`DataSharingAgreement`) (mới)**: mục đích, cơ sở pháp lý, danh sách trường, thời hạn lưu, điều khoản không chuyển ra nước ngoài, an ninh, trách nhiệm,
  hiệu lực, đầu mối hai bên, mã băm của bản đã ký.
- **Khóa của đối tác (`PartnerKey`) (mới)**: mã khóa, khóa công khai, thuật toán, hiệu lực, trạng thái (hiệu lực, thu hồi).
- **Mã truy cập (`AccessGrant`) (mới)**: đối tác, mã khóa, phạm vi, phiên bản hồ sơ, giờ cấp, giờ hết hạn, dấu của khóa bên gọi.
- **Dòng sổ lời gọi (`PartnerCallRecord`) (mới)**: số thứ tự, giờ, đối tác, mã khóa, điểm gọi, phạm vi, mã kết quả, mã băm tập trường đã trả,
  băm dòng trước, băm dòng này.
- **Khóa ký của đơn vị (`SigningKey`) (mới)**: mã khóa, nhãn (thật, thí điểm, diễn tập), chứng thư hay khóa công khai, hiệu lực, trạng thái.
- **Bản tin đã ký (`SignedDocument`) (mới)**: loại (CAP, gói phân phối), mã bản báo cáo nguồn, mã khóa, mã băm, trạng thái thật hay diễn tập.
- **Gói phân phối (`DistributionPackage`) (mới)**: mã gói, đơn vị gửi, giờ gửi, hạn dùng, trạng thái, loại, đích nhận, các nội dung kèm mã băm.
- **Thẻ chuyển giao gửi đối tác (`PartnerHandoff`) (mới)**: thẻ của F12, đối tác, phiên bản thẻ, các trường đã gửi (tên trường), cờ "có gửi số
  liên lạc", người đề xuất, người duyệt, khóa chống trùng, trạng thái gửi, mã tiếp nhận, các trạng thái đối tác gửi về.
- **Việc gửi liên thông (`InteropDelivery`) (mới)**: đối tác, loại nội dung, khóa chống trùng, số lần thử, lần thử kế tiếp, kết quả, nhãn mô phỏng.
- **Nguồn bản đồ tình nguyện (`VolunteerMapSource`) (mới)**: tên, điều khoản sử dụng, ánh xạ cột, mức tin cậy của nguồn, người đặt mức.
- **Lần nhập bản đồ (`VolunteerImport`) (mới)**: nguồn, mã băm tệp, số dòng nhận, trùng, từ chối và lý do, người nhập.

## Hợp đồng dữ liệu vào/ra

| Hướng | Hợp đồng | Trường dùng | Kiểm tra ngữ nghĩa |
|---|---|---|---|
| Vào | `Incident` (của F01) | mã, xã, mức, trạng thái, số người, loại nguy hiểm, vị trí và độ bất định, giờ cập nhật | Chỉ đọc; chiếu qua danh sách trường của thỏa thuận; vị trí làm tròn theo hồ sơ |
| Vào | Thẻ chuyển giao (của F12) | sự vụ, nơi nhận gợi ý, nơi nhận đã chọn (`HandoffCard.chosen`) | Chỉ nơi nhận có hồ sơ đối tác hiệu lực, mà mã nơi nhận nằm trong `handoff_target_codes` của hồ sơ, mới có nút gửi điện tử |
| Vào | `SitRep`, `CAPAlert` và bản duyệt (của F17) | bảng số, bản CAP, dấu vết, bản duyệt | Chỉ bản đã duyệt có dấu vết khớp mới được ký, đóng gói hay gửi |
| Vào | Bản tổng quan quốc gia (của F33) | các số đếm đã duyệt | Đóng gói nguyên; luật xuất tổng quan của F33 chạy trước |
| Ra | `ProposedAction` | loại hành động gửi đối tác (mới), đối tác, loại nội dung, tên các trường, cờ số liên lạc, bản duyệt | Mọi lần gửi và mọi lần đối tác đọc đều qua luật |
| Ra | `PolicyVerdict` | POL-019 luật gửi đối tác (mới), POL-006 | Cho phép mới có bản gửi; hỏi người khi thiếu duyệt; chặn khi tác nhân không phải người hay có trường ngoài thỏa thuận |
| Ra | `RawMessage` (của F01, F05) | kênh bản đồ tình nguyện và kênh đối tác (mới), loại người gửi, khóa chống trùng, nguồn | Qua cổng tiếp nhận của F05; che số; không đặt mức hay trạng thái |
| Ra | `DecisionLogEntry` | `INTEROP:*` (mới), `AUTH:TU_CHOI` (của F26) | Không bản ghi nào chứa nội dung bản tin, số liên lạc hay văn bản tin |
| Ra | `PartnerProfile`, `DataSharingAgreement`, `PartnerKey`, `AccessGrant`, `PartnerCallRecord`, `SigningKey`, `SignedDocument`, `DistributionPackage`, `PartnerHandoff`, `InteropDelivery`, `VolunteerMapSource`, `VolunteerImport` (mới) | như mục Thực thể chính | Mọi bản gửi qua kiểm lược đồ và bộ lọc trường |

## Trạng thái nghiệp vụ chạm tới

F36 không thêm trạng thái sự vụ và không đổi bảng chuyển của F01. Tin bản đồ tình nguyện và ca đối tác chuyển về đi vào như tin gốc qua cổng
tiếp nhận và từ đó theo đúng máy trạng thái. Trạng thái do đối tác gửi về chỉ là thông tin hiện trên bàn trực. Thẻ chuyển giao gửi đối tác,
việc gửi liên thông và hồ sơ đối tác có vòng đời riêng (xem data-model.md).

## Bất biến liên quan

| Mã | Cách F36 giữ | Kịch bản kiểm |
|---|---|---|
| AG3 | Mọi bản gửi ra (thẻ, CAP, gói phân phối) là đề xuất qua luật chính sách và chỉ đi sau người duyệt; đối tác đọc dữ liệu qua thỏa thuận đã được người thứ hai kích hoạt và qua luật ở mỗi lời gọi; gửi có khóa chống trùng | AC-F36-04, AC-F36-21, AC-F36-25, AC-F36-30 |
| AG4 | Ca chuyển về và dòng bản đồ đi qua sàn P1 như mọi tin; mức nguồn và trạng thái đối tác không hạ hay đổi mức | AC-F36-24, AC-F36-34, AC-F36-37 |
| AG5 | Không gọi thẳng bước nào: tin ngoài vào qua cổng tiếp nhận và máy trạng thái; trạng thái đối tác không đổi trạng thái sự vụ | AC-F36-24, AC-F36-36 |
| AG6 | Chỉ trường thỏa thuận; số liên lạc chỉ khi thỏa thuận và người duyệt cho phép, không nằm trong bản lưu hay nhật ký; mọi đối tác trong nước, không chuyển tiếp ra nước ngoài; tin ngoài vào chỉ trích xuất bằng quy tắc hay mô hình cục bộ trừ khi thỏa thuận cho phép; tệp bản đồ gốc không lưu | AC-F36-16, AC-F36-23, AC-F36-35, AC-F36-39 |
| AG7 | Ký số, kiểm chữ ký, kiểm lược đồ, xuất tệp và mọi bản giả lập chạy không cần mạng; hộp thư đi giữ việc gửi khi mất mạng | AC-F36-10, AC-F36-14, AC-F36-26 |
| AG8 | Mọi dữ liệu từ bản giả lập ghi "mô phỏng"; khóa thí điểm luôn kèm trạng thái diễn tập; bộ kiểm thử bản thật ghi "bỏ qua" chứ không ghi "đạt" khi chưa có kết nối; EDXL ghi đúng là đặc tả ủy ban | AC-F36-06, AC-F36-10, AC-F36-26, AC-F36-27 |

## Vai trò của LLM

- **LLM làm gì**: không có việc mới. Tin bản đồ tình nguyện và ca đối tác chuyển về đi qua trích xuất của F06, F07 như mọi tin, nhưng chỉ bằng quy tắc
  hoặc mô hình cục bộ (có nhãn nguồn), trừ khi thỏa thuận với đối tác cho phép mô hình đám mây; luật chặn ở POL-003 (việc nhờ F18).
- **LLM KHÔNG làm gì**: không ký, không đóng gói, không chọn trường gửi, không quyết định gửi, không trả lời đối tác, không đặt mức tin cậy của
  nguồn, không chạy sau máy chủ công cụ cho tác tử của đối tác.
- **Khi LLM lỗi hoặc chậm**: không ảnh hưởng F36; tin ngoài vào dùng quy tắc của F07 như mọi tin.

## Hành động có hậu quả và người phê duyệt

| Hành động | Ai đề xuất | Ai phê duyệt | Luật chính sách | Ghi nhật ký |
|---|---|---|---|---|
| Nhập hồ sơ đối tác, thỏa thuận, khóa của đối tác | `quan_tri` | vai chỉ huy của cấp đặt máy chủ (`chi_huy_tinh` khi máy chủ ở tỉnh), khác người nhập (kích hoạt) | — | `INTEROP:PARTNER_REGISTERED`, `INTEROP:PARTNER_ACTIVATED` |
| Đổi phạm vi, trường, vùng, hiệu lực | `quan_tri` | `chi_huy` khác người nhập; thu hẹp có hiệu lực ngay | — | `INTEROP:PARTNER_VERSIONED` |
| Tạm dừng, thu hồi đối tác hay khóa của đối tác | `quan_tri` hoặc `chi_huy` | Chính người thu hồi (không chờ) | — | `INTEROP:PARTNER_SUSPENDED`, `INTEROP:PARTNER_REVOKED`, `INTEROP:PARTNER_KEY_REVOKED` |
| Tạo, xoay, thu hồi khóa ký của đơn vị | `quan_tri` | `chi_huy` | — | `INTEROP:SIGNING_KEY_ADDED`, `INTEROP:SIGNING_KEY_REVOKED` |
| Ký bản CAP | `chi_huy` | Bản đã duyệt của F17 | POL-006 | `INTEROP:CAP_SIGNED` |
| Gửi CAP, báo cáo, gói phân phối cho đối tác | `truc_xa`, `chi_huy`, `chi_huy_tinh` | `chi_huy` (cấp tỉnh: `chi_huy_tinh`) | POL-019 (mới), POL-006 | `INTEROP:SENT`, `INTEROP:DELIVERY_*` |
| Gửi thẻ chuyển giao | `truc_xa`, `chi_huy` | `chi_huy` | Luật gửi đối tác (mới) | `INTEROP:HANDOFF_PROPOSED`, `INTEROP:HANDOFF_SENT`, `INTEROP:HANDOFF_ACK` |
| Đối tác đọc dữ liệu | đối tác | Thỏa thuận đã kích hoạt | Luật gửi đối tác (chiều kéo) | Sổ lời gọi; từ chối: `AUTH:TU_CHOI` |
| Nhập bản đồ tình nguyện, đặt mức tin cậy nguồn | `truc_xa`, `quan_tri` (mức nguồn: `quan_tri`) | — (tin vào, không có tác dụng ra ngoài) | — | `INTEROP:VOLUNTEER_IMPORTED`, `INTEROP:VOLUNTEER_SOURCE_SET` |
| Nhận ca đối tác chuyển về | đối tác | — (tin vào) | — | Bản ghi tin của F05, `INTEROP:REFERRAL_RECEIVED` |

## Hành vi theo chế độ vận hành

| Chế độ | Hành vi |
|---|---|
| ONLINE | Mọi chức năng; kéo tệp bản đồ từ địa chỉ của nguồn theo lịch nếu quản trị bật. |
| DEGRADED | Hộp thư đi liên thông vẫn gửi theo thứ tự ưu tiên (thẻ chuyển giao trước báo cáo); đối tác vẫn đọc được; tạm dừng kéo tệp bản đồ theo lịch; ký số không đổi. |
| OFFLINE | Bộ nối thật dừng; việc gửi tới đối tác thật nằm trong hộp thư đi, thẻ hiện "chưa gửi được, hãy gọi". Bộ nối giả lập trên `127.0.0.1` vẫn chạy (không rời máy), nên thử tay và kiểm thử không cần mạng. Ký số, kiểm chữ ký, kiểm lược đồ và xuất tệp ra ổ di động vẫn làm được; nhập bản đồ từ tệp vẫn làm được; đối tác thật không với tới máy chủ. |

## Dữ liệu cá nhân

| Trường | Có phải dữ liệu cá nhân? | Lưu ở đâu | Ai được xem | Gửi ra nước ngoài? |
|---|---|---|---|---|
| Trường của thẻ chuyển giao (vị trí, số người, loại nguy hiểm) | Có khi vị trí đủ chính xác để chỉ một hộ; vị trí chính xác trong thẻ đi theo cơ sở pháp lý khẩn cấp (`khan_cap_tinh_mang_suc_khoe`) và người duyệt từng thẻ | Kho sự vụ; bản gửi cho đối tác theo thỏa thuận | Bàn trực; đối tác có thỏa thuận | Không |
| Nhóm dễ tổn thương (`vulnerable`: bệnh nền, khuyết tật, thai phụ, nằm liệt) và văn bản tin đã che số (`message_text_redacted`) | Nhạy cảm (thông tin sức khỏe; văn bản đã che số vẫn có thể còn họ tên, địa chỉ, bệnh tình) | Kho sự vụ; bản gửi cho đối tác chỉ khi thỏa thuận có trường đó và người duyệt đánh dấu riêng cho thẻ đó | Bàn trực; đối tác có thỏa thuận | Không |
| Số liên lạc trong thẻ | Có | Kho dữ liệu cá nhân; chỉ nằm trong bản gửi, không trong bản lưu hay nhật ký | Đối tác khi thỏa thuận và người duyệt cho phép | Không |
| Sự vụ đối tác đọc qua giao diện | Theo danh sách trường; mặc định không | Không lưu thêm | Đối tác có phạm vi | Không |
| Đầu mối của đối tác (họ tên, thư điện tử, số máy) | Có | Hồ sơ đối tác | `quan_tri`, `chi_huy` | Không |
| Sổ lời gọi | Không (mã đối tác, điểm gọi, mã kết quả, mã băm; không nội dung) | Sổ lời gọi | `quan_tri`, `chi_huy`; đối tác xem dòng của mình | Không |
| Dòng bản đồ tình nguyện (có thể có họ tên, số) | Có | Tin gốc đã che số; số trong kho dữ liệu cá nhân; tệp gốc không lưu | Bàn trực | Không |
| Ca đối tác chuyển về (có thể có số người gọi) | Có | Như tin gốc của mọi kênh | Bàn trực | Không |
| Bản CAP | Có: tọa độ từng sự vụ (cỡ 1 m), số người và mã phiếu | Kho bản tin đã ký | Chỉ gửi cho đối tác có `cap` trong `accepts`, có mức vị trí của chiều đó (`location_precision_handoff` khi đẩy, `location_precision_pull` khi kéo) là `chinh_xac`, và có vùng chứa mọi `area` của bản tin | Không |
| EDXL-SitRep, gói phân phối không có CAP, bản tổng quan quốc gia | Không (F17, F33 bảo đảm) | Kho bản tin đã ký | Đối tác có thỏa thuận | Không |

## Tiêu chí thành công (Success Criteria) *(bắt buộc)*

### Kết quả đo được (Measurable Outcomes)

- **SC-001**: 100% bản tin đã ký kiểm hợp lệ và 100% bản bị sửa một ký tự kiểm thất bại, trên bộ ca kiểm chữ ký [Mục tiêu].
- **SC-002**: 0 trường ngoài thỏa thuận trong mọi trả lời của giao diện lập trình và mọi bản gửi, kiểm bằng bộ quét trên kịch bản S1 [Mục tiêu].
- **SC-003**: 0 bản gửi rời hệ thống khi chưa có người duyệt và luật cho phép, trên bộ kiểm thử và mọi lần phát lại [Mục tiêu].
- **SC-004**: 100% lời gọi của đối tác có đúng một dòng trong sổ lời gọi và chuỗi kiểm nguyên vẹn [Mục tiêu].
- **SC-005**: Thẻ đã duyệt tới bản giả lập 113 và có mã tiếp nhận trong ≤ 10 giây ở p95 khi mạng thường [Mục tiêu].
- **SC-006**: Nhập tệp bản đồ 1.000 dòng xong trong ≤ 5 phút, và 0 tin mới khi nhập lại cùng tệp [Mục tiêu].
- **SC-007**: Thu hồi đối tác hay khóa có hiệu lực với mọi mã đang dùng trong ≤ 60 giây [Mục tiêu].
- **SC-008**: 100% tệp CAP, EDXL-SitRep và EDXL-DE xuất ra hợp lệ theo lược đồ OASIS trên bộ ca kiểm, chạy không cần mạng [Mục tiêu].

Không chỉ số nào ở trên đo trong diễn tập, nên F36 không đăng ký chỉ số diễn tập với F35.

## Phụ thuộc

- F02 — Nhật ký quyết định: hàm nối chuỗi băm dùng cho sổ lời gọi, bản ghi neo, các loại bản ghi `INTEROP:*` (PR #18).
- F17 — Báo cáo tình hình và CAP: bản đã duyệt, dấu vết, điều kiện trạng thái thật hay diễn tập, lược đồ CAP 1.2 trong kho mã (PR #9).
- F18 — Lá chắn chính sách: loại hành động gửi đối tác và luật POL-019 mới, POL-006 (PR #19).
- F26 — Xác thực và phân quyền: chủ thể loại đối tác, dòng quyền mới, bản ghi từ chối (PR #11).
- F01 — Lõi miền: loại tác nhân đối tác, kênh mới, loại hành động mới trong hợp đồng (PR #17).
- F05 — Cổng tiếp nhận và bộ nối kênh: tin ngoài vào qua cổng, khóa chống trùng, che số; khuôn bộ nối kèm bản giả lập (PR #23).
- F10 — Bằng chứng và độ tin cậy: dòng bản đồ là nguồn gián tiếp; độ tin cậy không hạ ca P1 (PR #20).
- F09 — Gộp trùng: tin ngoài vào gộp như mọi tin (PR #20).
- F12 — Bàn trực xã: thẻ chuyển giao và nút gọi; chỗ hiện mã tiếp nhận và trạng thái đối tác (PR #20).
- F19 — Chế độ vận hành: hành vi của hộp thư đi liên thông theo chế độ (PR #10).
- F27 — Triển khai: khóa ký và khóa cấp mã ngoài kho mã, cổng vào cho đối tác (PR #20).
- F33 — Trung tâm điều hành tỉnh: bản tổng quan quốc gia, vai `chi_huy_tinh` (PR #37).
- F34 — Nút biên: chỉ máy chủ nói chuyện với đối tác (PR #38).
- F35 — Diễn tập: danh sách biến bộ nối thật mà phòng diễn tập từ chối; khóa diễn tập (PR #39).
- F41 — Hệ thiết kế: nhãn "mô phỏng" (PR #33).
- Spec do người khác giữ (chỉ tham chiếu, không đặc tả lại ở đây; theo #2): F01, F02, F18 — PR #17, #18, #19 (Minh Ngô); F17, F19, F26 — PR
  #9, #10, #11 (Hiếu Ngô).

## Ngoài phạm vi

- Thay thế 112 hay 113, hoặc nhận cuộc gọi thay tổng đài: không làm.
- Đặt trợ lý tự động trên đường dây 112, 113, 114, 115: không làm (F31).
- Đoán trước định dạng kết nối của 113 hợp nhất khi chưa công bố: không làm; chỉ có hợp đồng trung lập và bản giả lập.
- Nhận dữ liệu định vị người gọi hay bản ghi cuộc gọi của tổng đài: cần thỏa thuận riêng, chưa có.
- Gửi cảnh báo công cộng tới mọi thuê bao qua nhà mạng: không thuộc sản phẩm.
- Tác tử của các cơ quan trao đổi nhiệm vụ với nhau: phiên bản sau (GĐ5).
- Nhận dữ liệu khí tượng thủy văn, ngập từ VNDMS: thuộc F10, F22 (câu hỏi Q4); F36 chỉ gửi báo cáo cho VNDMS (việc VNDMS nhận EDXL-SitRep là giả định chưa kiểm chứng, xem mục Giả định).

## Giả định (Assumptions)

- Chưa có đối tác nào ký thỏa thuận trước GĐ4 với 113 (câu hỏi Q5); trước đó mọi đối tác là bản giả lập và mọi kiểm thử chạy với bản giả lập.
- Khi vận hành thật, đơn vị vận hành xin được chứng thư số cho cơ quan nhà nước; trước đó dùng khóa tự cấp mang nhãn thí điểm.
- Đối tác dùng được xác thực bằng khóa bất đối xứng; đối tác chỉ dùng cách khác thì viết bộ nối riêng, giữ nguyên phạm vi, bộ lọc và sổ lời gọi.
- Tỉnh dựng cổng vào để đối tác với tới máy chủ (F27); máy chủ đặt tại Việt Nam.
- Nguồn bản đồ tình nguyện cho phép dùng dữ liệu cho cứu nạn, ghi trong hồ sơ nguồn; nguồn không cho phép thì không nhập.
- Việc VNDMS nhận được báo cáo theo EDXL-SitRep là giả định chưa kiểm chứng; cần hỏi đơn vị vận hành VNDMS (research.md Q11). Trước đó đóng gói và gửi cho VNDMS chỉ chạy với bản giả lập.
- Hệ thống của các cơ quan thường nối với nhau qua nền tảng tích hợp, chia sẻ dữ liệu cấp tỉnh (LGSP) và cấp quốc gia (NDXP). Giả định mặc định: bộ nối qua LGSP chỉ là một bộ nối khác, `handoff/v1` không đổi (research.md Q11).
- Mở cổng cho hệ thống bên ngoài cần hồ sơ đề xuất cấp độ an toàn hệ thống thông tin (Nghị định 85/2016/NĐ-CP, TCVN 11930:2017; đề án ghi "cấp độ 3" ở `docs/DE-AN-SAN-PHAM.md`); lập trước khi kích hoạt đối tác thật (T145).
- Tên sản phẩm đổi theo PR sửa hiến pháp; F36 không tự đổi.

## Hiện trạng (đối chiếu mã ngày 10/12/2026, commit dace1a6)

| AC-ID | Trạng thái | Bằng chứng (tệp:dòng, tên kiểm thử) | Việc còn lại |
|---|---|---|---|
| AC-F36-01 | Chưa | Bản CAP dựng bằng thư viện chuẩn, không có chữ ký `backend/src/cuunan/reports/cap.py:31-91` | T025, T026, T032, T033, T034 |
| AC-F36-02 | Chưa | Báo cáo tình hình chỉ là văn bản tiếng Việt, chưa có EDXL `backend/src/cuunan/api/main.py:247-255` | T006, T019, T039, T040, T047, T048 |
| AC-F36-03 | Chưa | Danh tính chỉ là tiêu đề của bản demo, không có chủ thể đối tác `backend/src/cuunan/api/deps.py:1,32` | T053, T063, T068 |
| AC-F36-04 | Một phần | Duyệt ở hàng chờ của F18, thẻ đúng bảy trường: `backend/tests/interop/test_handoff_flow.py::test_handoff_sent_only_after_approval_and_policy`, `backend/tests/interop/test_handoff_payload.py::test_every_s1_incident_sends_only_the_allowed_fields`; danh sách trường theo từng thỏa thuận chưa có | T020, T073, T081, T083 |
| AC-F36-05 | Chưa | Kênh chưa có bản đồ tình nguyện `backend/src/cuunan/domain/enums.py:8-14` | T112, T121, T123 |
| AC-F36-06 | Một phần | Luồng máy chủ chạy trên bản giả lập trong tiến trình: `backend/tests/interop/test_interop_api.py::test_whole_flow_over_http`; chưa có màn hình | T095, T096, T098, T103 |
| AC-F36-07 | Một phần | Điểm xuất CAP đã qua POL-006, chỉ `chi_huy`, có `REPORT:XUAT_CAP` kèm sha256 (ở `756a361`, xem ghi chú dưới bảng); chưa có bản đã duyệt và dấu vết của F17 `backend/src/cuunan/api/main.py:258-269` | T027, T026, T033, T036 |
| AC-F36-08 | Chưa | — | T028, T031, T035, T038 |
| AC-F36-09 | Chưa | — | T029, T034 |
| AC-F36-10 | Một phần | Bản CAP mặc định trạng thái diễn tập `backend/src/cuunan/reports/cap.py:38-42`; chưa có khóa ký | T030, T031, T032, T034, T037 |
| AC-F36-11 | Chưa | Bảng số của báo cáo tình hình `backend/src/cuunan/reports/sitrep.py:19-51` | T041, T047 |
| AC-F36-12 | Chưa | — | T042, T045, T046, T048, T050, T051 |
| AC-F36-13 | Chưa | — | T043, T046, T048, T049, T052 |
| AC-F36-14 | Chưa | — | T010, T019, T044, T049 |
| AC-F36-15 | Chưa | — | T023, T054, T062, T147, T148 |
| AC-F36-16 | Chưa | Danh sách sự vụ trả mọi trường cho bàn trực `backend/src/cuunan/api/main.py:152-172` | T008, T013, T055, T056, T064, T065 |
| AC-F36-17 | Chưa | — | T009, T017, T057, T066 |
| AC-F36-18 | Chưa | Nhật ký quyết định chuỗi băm có sẵn `backend/src/cuunan/ledger/ledger.py:30,61,96` | T058, T061, T067, T071 |
| AC-F36-19 | Một phần | Đặc tả tự sinh cho toàn bộ giao diện nội bộ `backend/src/cuunan/api/main.py:50-55`; chưa có đặc tả riêng cho đối tác | T059, T068, T069, T070 |
| AC-F36-20 | Chưa | — | T060, T063 |
| AC-F36-21 | Một phần | Máy chủ: `backend/tests/interop/test_handoff_flow.py::test_preview_lists_exact_fields_and_needs_approver`; chưa có màn hình và ánh xạ mã nơi nhận | T074, T080, T088, T089 |
| AC-F36-22 | Chưa | — | T080, T089, T090 |
| AC-F36-23 | Chưa | Số liên lạc nằm trong lược đồ riêng có mã hóa `infra/db/schema.sql:113-119` | T075, T083, T086 |
| AC-F36-24 | Một phần | Máy chủ: `backend/tests/interop/contract/test_partner_contract.py::test_partner_status_shown_not_applied`; chưa có màn hình | T076, T087 |
| AC-F36-25 | Một phần | `backend/tests/interop/contract/test_partner_contract.py::test_outage_ends_in_call_113`, `backend/tests/interop/test_handoff_restart.py::test_resume_after_interrupt_sends_once`; chưa có hộp thư đi cho đối tác thật | T022, T077, T078, T084, T088 |
| AC-F36-26 | Một phần | Năm chế độ lỗi trên bản giả lập: `backend/tests/interop/contract/test_partner_contract.py::test_adapter_handles_each_fault`; chưa có bản thật và ba đối tác còn lại | T091, T085, T097, T099, T100, T142 |
| AC-F36-27 | Một phần | Cờ `simulated` ở mọi mã, trạng thái, bản ghi, trả lời API: `backend/tests/interop/contract/test_partner_contract.py::test_nothing_here_can_claim_to_be_real`; chưa có màn hình và tệp xuất | T093, T101, T102 |
| AC-F36-28 | Một phần | Chưa có bộ nối thật; xin kết nối thật thì bị từ chối kèm lý do: `backend/tests/interop/test_handoff_flow.py::test_real_mode_is_refused_with_a_clear_reason` | T094, T101 |
| AC-F36-29 | Chưa | — | T007, T012, T104, T108, T109 |
| AC-F36-30 | Chưa | — | T011, T021, T105, T107, T108, T111 |
| AC-F36-31 | Chưa | — | T106, T110 |
| AC-F36-32 | Chưa | — | T113, T120, T122 |
| AC-F36-33 | Chưa | — | T114, T117, T121 |
| AC-F36-34 | Chưa | Điểm tin cậy đếm nguồn độc lập theo số tin `backend/src/cuunan/fusion/evidence.py:81-108` | T115, T118, T119, T125 |
| AC-F36-35 | Chưa | Cổng tiếp nhận nhận văn bản và kênh `backend/src/cuunan/service/center.py:203-240` | T116, T121 |
| AC-F36-36 | Chưa | — | T126, T128, T129, T130 |
| AC-F36-37 | Chưa | — | T127, T129 |
| AC-F36-38 | Chưa | — | T011, T021, T131, T133 |
| AC-F36-39 | Chưa | — | T132, T133 |

### Bản chạy 24/12/2026: một bàn 113 mô phỏng

Vai A chốt phạm vi ngày 24/12/2026: chỉ một lát nhỏ chạy thật, để trả lời câu "đã có 113 thì sản phẩm này đứng ở đâu". Không có kết nối
nào tới tổng đài 113 hay 112 thật; bàn 113 mô phỏng chạy ngay trong máy, không gì rời máy. Lát này khác bản đầy đủ ở các điểm sau:

- **Chỉ việc an ninh.** Người đề xuất tự chọn trong bốn loại: trộm cướp, gây rối, đánh nhau, người mất tích có dấu hiệu bị hại. Không luật
  hay mô hình nào chọn thay. Cháy và sập nhà thì hệ thống từ chối và bảo gọi 114, cấp cứu gọi 115, theo bảng chuyển đúng nơi đã duyệt
  (`data/reference/handover_targets.json`). Ví dụ "nhà sập" chuyển 113 ở User Story 4 viết trước bảng này, nên không còn đúng.
- **Đúng bảy trường rời bàn trực**: mã sự vụ, loại việc, mức, số người, vị trí, xã, giờ báo đầu. Không có số điện thoại, tên, mã phiếu, câu
  của người báo, ghi chú hay mã của người trực. Danh sách nằm trong luật POL-019; trường lạ bị chặn.
- **Người chỉ huy duyệt ở hàng "Chờ người có thẩm quyền" sẵn có** (F18), không có đường duyệt riêng và không có đồ thị `interop_handoff`. Quá
  30 phút thì đề xuất hết hạn. Dữ liệu sự vụ đổi sau khi đề xuất thì không duyệt được, phải đề xuất lại.
- **Chưa làm**: hồ sơ đối tác, thỏa thuận, ký số, HTTP, số liên lạc trong thẻ (AC-F36-23), màn hình (AC-F36-22), đối tác thật.

Ghi chú đối chiếu lại ngày 11/12/2026 ở `756a361` (nhánh tích hợp; nhánh spec này chưa có mã đó nên số dòng ở bảng vẫn ghim `dace1a6`): dựng CAP ở
`cap.py` dòng 52–104, trạng thái mặc định `Exercise` dòng 52–62; báo cáo nhanh ở `main.py` dòng 348–357 và xuất CAP ở dòng 360–369, qua
`CommandCenter.export_cap` (`center.py` dòng 1084–1124: POL-006, chỉ `chi_huy`, ghi `REPORT:XUAT_CAP` kèm sha256); danh sách sự vụ ở `main.py`
dòng 249–261; `ProposedAction` ở `models.py` dòng 323–337; `append` và `verify` ở `ledger.py` dòng 61 và 183 (hàm băm theo hợp đồng của F02, không
gọi `_digest`); `credibility` ở `evidence.py` dòng 97–124; cổng tiếp nhận `ingest` ở `center.py` dòng 342. Các dòng dẫn `pipelines.py`, `policy/`,
`config.py`, `pyproject.toml`, `docker-compose.yml`, `reports-view.tsx` chưa đối chiếu lại.
