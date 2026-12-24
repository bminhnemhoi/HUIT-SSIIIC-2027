# F34 — Nút biên cấp xã

<!--
  Spec của F34 theo mẫu dự án (.specify/templates/overrides/spec-template.md).
  Quy ước: docs/FEATURES.md mục 5. Tự kiểm: python tools/check_specs.py --strict specs/034-commune-edge-node
  Spec không chứa tên công nghệ; công nghệ và đường dẫn mã nằm ở plan.md (trừ mục "Hiện trạng").
-->

**Mã tính năng**: F34
**Mô-đun**: M2 (Lõi trí tuệ), M7 (Hạ tầng và vận hành)
**Giai đoạn**: GĐ2+
**Cỡ**: L
**Vai phụ trách**: Vai B (sự kiện đồng bộ, đẩy và kéo, hợp nhất, hàng xung đột, nơi ghi, danh tính nút, nối chuỗi băm); phối hợp Vai E (gói cài, bộ giả lập đường truyền, kiểm thử 500 và 5.000 sự kiện, kiểm tự chủ 72 giờ, diễn tập), Vai D (dải chế độ và nơi ghi trên bàn trực, hàng xung đột, trang sức khỏe của nút, màn máy trạm ở máy chủ), Vai C (mô hình cục bộ trên phần cứng của nút, thời gian trích xuất mỗi tin), Vai A (chọn xã đặt máy, quy chế giữ máy và khóa, đánh giá phần cứng)
**Nhánh spec**: `spec/F34-commune-edge-node`
**Thư mục**: `specs/034-commune-edge-node/`
**Ngày tạo**: 2026-12-11
**Trạng thái**: Nháp
**Chủ spec**: Tiến (theo #2)
**Đầu vào**: `docs/FEATURES.md` mục 3 (F34); đề án `docs/DE-AN-SAN-PHAM.md` mục 4.1 (A4 kho ghi theo sự kiện, A7 đa thuê bao, A8 ưu tiên nút biên), mục 4.4 (ba tầng, ba chế độ, quy tắc đồng bộ và xung đột), mục 7.3 (RTO, thời gian tự chủ, toàn vẹn khi đồng bộ lại); hiến pháp `.specify/memory/constitution.md` (nguyên tắc I, II, III, V, VI, VII, VIII, IX, XII); luật kết nối kèm bản giả lập ở `docs/tong-the/02-kien-truc.md` mục 8 và lựa chọn "không tự hợp nhất" ở `docs/tong-the/04-ha-tang.md` (PR #22); spec F19 (PR #10) cho chế độ và nhịp kiểm tra; spec F02 (PR #18) cho chuỗi băm; spec F01 (PR #17) cho máy trạng thái; spec F26 (PR #11) cho tài khoản; spec F27 (PR #20) cho triển khai; spec F33 (PR #37) cho nhịp kết nối, tiếp quản và phạm vi; spec F05 (PR #23) cho bộ nối kênh; spec F29 (PR #34) cho ứng dụng hiện trường; spec F30 (PR #35) cho cơ chế bật kênh

## Tóm tắt

Lũ cắt điện và mạng đúng lúc người dân cần cứu nhất. F34 đặt ở trụ sở xã một máy trạm chạy bản đầy đủ của bàn trực cho riêng xã đó:
dữ liệu của xã, mô hình ngôn ngữ cục bộ, bản đồ và đồ thị đường. Máy trạm (nút biên) làm ba việc:

- **Giữ cho xã làm việc khi mất đường lên**: khi nhịp kiểm tra thất bại ba lần liên tiếp, nút chuyển sang OFFLINE và trở thành nơi
  ghi của xã: nhận tin (nhập tay, tin nhắn qua modem cục bộ), gộp, xếp ưu tiên, duyệt và giao đội của xã như khi có mạng.
- **Đồng bộ mà không mất, không trùng, không tự chọn bên thắng**: mọi thay đổi là một sự kiện chỉ ghi thêm, mang mã nút và số thứ tự
  của nút. Có lại kết nối thì nút đẩy sự kiện lên; máy chủ là nơi hợp nhất duy nhất, kiểm bất biến của máy trạng thái và đưa mọi vi
  phạm (một đội hai nhiệm vụ trùng giờ, một sự vụ hai trạng thái, hai sự vụ nghi trùng) vào hàng xung đột cho người xử lý. Chuỗi
  băm nhật ký của nút được kiểm và neo vào nhật ký của máy chủ.
- **Chỉ giữ đúng phần của xã**: nút chỉ nhận dữ liệu của xã mình và dữ liệu tham chiếu dùng chung; nút có danh tính riêng, ghi danh
  bằng mã dùng một lần, thu hồi được khi hỏng hay mất.

Khi ONLINE, bàn trực xã làm việc trên máy chủ và nút giữ bản sao nóng; khi DEGRADED hoặc OFFLINE, nút là nơi ghi. F34 không thêm
trạng thái sự vụ, không viết lại máy trạng thái hay bộ giải: nút chạy cùng phần mềm với máy chủ, chỉ khác vai.

## Clarifications

### Phiên 2026-12-11

- H: Ai ghi dữ liệu của xã ở mỗi chế độ? → Đ: Theo bảng chế độ của đề án mục 4.4. ONLINE: máy chủ là nơi ghi; bàn trực xã mở ở cùng
  một địa chỉ trong mạng của xã, nút chuyển thao tác lên máy chủ và giữ bản sao. DEGRADED và OFFLINE: nút là nơi ghi cho sự vụ, đội
  và tin của xã; máy chủ chặn thao tác ghi của vai xã vào dữ liệu của xã đó. Tỉnh chỉ ghi vào dữ liệu của xã sau khi tiếp quản (F33).
- H: Tin tới máy chủ (Zalo, web, tổng đài) cho một xã đang ghi tại nút thì sao? → Đ: Máy chủ vẫn nhận và lưu tin gốc, định vị để biết
  xã. Nếu nút còn liên lạc (DEGRADED), máy chủ chuyển tin gốc xuống nút để nút xử lý. Nếu nút mất liên lạc (OFFLINE), máy chủ xử lý
  và tạo sự vụ như bình thường, sự vụ mang nguồn "trung tâm", tỉnh thấy ngay; sự vụ đó đồng bộ xuống nút khi có lại kết nối.
- H: Khi có lại kết nối, ai quyết bản cuối? → Đ: Máy chủ là nơi hợp nhất duy nhất. Nút đẩy hết sự kiện chưa đồng bộ; máy chủ áp dụng
  theo đúng thứ tự của nút, kiểm bất biến; nút kéo về bản đã hợp nhất và dựng lại dữ liệu của xã từ đó. Thay đổi không vi phạm bất
  biến được áp dụng; vi phạm vào hàng xung đột. Không có luật "bên nào sau thì thắng".
- H: "Vi phạm" gồm những gì? → Đ: Ba loại: một đội có hai nhiệm vụ trùng giờ; một sự vụ bị hai bên chuyển từ cùng một trạng thái sang
  hai trạng thái khác nhau; một sự vụ tạo ở máy chủ trong lúc xã mất kết nối nghi trùng với sự vụ của nút. Thêm loại thứ tư cho kỹ
  thuật: chuỗi băm của nút không kiểm được, hoặc máy chủ áp dụng lại một quyết định mà ra bản ghi khác bản ghi của nút; khi đó cả lô bị
  cách ly, không sự kiện nào được áp dụng.
- H: Trong lúc một mục xung đột còn mở, sự vụ hiện thế nào? → Đ: Sự vụ được coi là còn mở (vẫn trong hàng, sàn P1 giữ nguyên, cảnh
  báo P1 chưa có người nhận vẫn chạy), bàn trực hiện cả hai phiên bản kèm nguồn. Đây không phải chọn bên thắng: chỉ giữ sự vụ trong
  tầm mắt cho tới khi người xử lý.
- H: Ai xử lý xung đột? → Đ: Chỉ huy xã sở hữu sự vụ; xung đột có lệnh của tỉnh trong lúc tiếp quản thì chỉ huy xã hoặc chỉ huy tỉnh.
  Lựa chọn trở thành thao tác thật qua máy trạng thái (ví dụ hủy một lệnh giao đội), có bản ghi nhật ký; bên không được chọn vẫn còn
  trong nhật ký.
- H: Nút lên lại ONLINE thế nào? → Đ: Theo F19: nhịp kiểm tra ổn định thì bàn trực gợi ý, chỉ huy xã hoặc quản trị nâng chế độ. Trước
  khi trả nơi ghi về máy chủ, nút đẩy hết sự kiện và nhận bản hợp nhất; trong lúc đó bàn trực ghi "đang đồng bộ".
- H: Nút biết mình là nút của xã nào, và khi hỏng thì sao? → Đ: Quản trị tạo mã ghi danh dùng một lần cho đúng một xã. Kỹ thuật viên
  cài gói cài, nhập mã; nút nhận khóa riêng và tải dữ liệu của xã. Mỗi xã một nút hiệu lực. Nút hỏng hay mất: quản trị thu hồi khóa,
  cài nút mới, dữ liệu của xã khôi phục từ máy chủ.
- H: Chưa có xã thí điểm và máy thật thì kiểm và demo thế nào? → Đ: Hai tiến trình trên một máy (máy chủ và một nút của xã Hòa Thịnh)
  nối qua bộ giả lập đường truyền bật tắt được, làm rớt, lặp, đảo lô và làm chậm; modem SMS dùng bản giả lập; mọi màn hình liên quan
  ghi "mô phỏng".
- H: Vòng học có quản trị của F37 (GĐ2+) cần đưa bản phát hành mô hình xuống nút đang chạy, cho nút quay về tại chỗ và đồng bộ bản
  ghi bật, quay về; F34 có nhận không? → Đ: Nhận, và đây là việc mới của F34: AC-F34-23 chỉ kiểm gói cài lúc cài, chưa có đường
  cập nhật cho nút đang chạy. (1) Máy chủ ghi mục nguồn cấp mới của xã (R-08): `release.available` (mã bản, băm bảng kê, cỡ),
  `release.activated`, `release.revoked`; tệp của bản đi qua một điểm tải riêng, tải được từng phần, chỉ chạy khi ONLINE, địa
  chỉ theo băm nội dung (cùng cách R-12, theo chiều xuống). Nút kiểm chữ ký phát hành và băm, chỉ bật khi nhận
  `release.activated`; nút mất mạng ở lại bản đang chạy. Khóa công khai kiểm chữ ký phát hành nằm trong gói cài như một thành
  phần có băm (AC-F34-23); đổi khóa phát hành là cài lại gói ở GĐ2+. (2) Lệnh quay về tại chỗ chỉ chạy với tài khoản `chi_huy`
  của xã, vì nút chỉ giữ tài khoản của xã mình (AC-F34-20) và vai `hoi_dong_mo_hinh` không gắn xã; hội đồng quay về từ máy chủ
  bằng `release.revoked`, nút tự áp dụng khi bản trước còn trong hai bản đang giữ, và không bao giờ tới bản chưa ký. (3) Danh
  sách loại sự kiện là danh sách đóng (R-02), nên thêm `release.rolled_back` (mã nút, mã bản, mã người, lý do); máy chủ chỉ ghi
  nhớ nút nào đang chạy bản nào, hiện ở màn "Máy trạm tại xã" (AC-F34-28, thêm một cột), không đổi bản đang bật của máy chủ và
  không kéo nút khác quay theo; thao tác này không tạo xung đột khi hợp nhất (R-05). Tiêu chí chấp nhận là User Story 8 (AC-F34-30 đến AC-F34-32), việc cài đặt là T115 đến T122, bảng R-05 có thêm
  một dòng; hợp đồng bên F37 là F37-T101. Căn cứ: Tiến hỏi ở PR #51 (F37, câu Q10); R-02, R-04,
  R-08, R-12, R-15.

## Kịch bản người dùng và kiểm thử (User Scenarios & Testing) *(bắt buộc)*

Mọi story đều ở GĐ2+ (GĐ2: nút biên phiên bản 1 ở một xã thí điểm, chế độ bóng; GĐ3: vận hành trong mùa mưa lũ 2027). Ngày 12/12 và
Chung kết không có nút biên: laptop demo chạy OFFLINE chính là nguyên mẫu của nút (đề án mục 11).

### User Story 1 — Xã vẫn làm việc khi mất đường lên [GĐ2+] (Ưu tiên story: Cao)

**Vai trò người dùng**: cán bộ trực xã, chỉ huy xã

Đêm 19/11, trạm phát sóng gần xã Hòa Thịnh mất điện. Sau ba nhịp kiểm tra thất bại, bàn trực của chị Hạnh chuyển sang nhãn OFFLINE;
chị không phải mở trang khác. Một người dân nhắn tin tới số của ban chỉ huy xã; tin hiện trong hàng sau nửa phút, có trường đã trích và
nhãn "cục bộ". Người chỉ huy xã duyệt và giao xuồng của xã như mọi khi. Sáng ra có lại mạng, bàn trực gợi ý "nâng lên ONLINE"; chỉ huy
xã bấm, bàn trực ghi "đang đồng bộ" một lúc rồi trở lại bình thường.

**Vì sao ưu tiên này**: đây là lý do nút biên tồn tại. Nếu bàn trực dừng khi mất mạng, xã quay về sổ tay và điện thoại đúng lúc đông
tin nhất, và mọi việc làm trong đêm không vào được hệ thống.

**Kiểm thử độc lập (Independent Test)**: chạy máy chủ và một nút qua bộ giả lập đường truyền; cắt đường lên, làm đủ luồng của bàn trực
trên nút, đếm kết nối ra ngoài, nối lại, nâng chế độ và đọc nhật ký.

**Kịch bản chấp nhận (Acceptance Scenarios)**:

1. **AC-F34-01** (tiêu chí 1 của danh mục) — **Given** nút biên mất đường lên, **When** nhịp kiểm tra kết nối thất bại 3 lần liên
   tiếp, **Then** nút chuyển sang OFFLINE, bàn trực trên nút hiện nhãn chế độ và vẫn nhận tin, gộp, xếp ưu tiên, duyệt và giao đội
   của xã.
2. **AC-F34-07** — **Given** nút ở OFFLINE, **When** có tin mới, **Then** trích xuất chạy bằng mô hình cục bộ hoặc quy tắc, mỗi kết quả
   mang nhãn nguồn, bản đồ, tìm đường và bộ giải chạy trên nút, cảnh báo P1 chưa có người nhận chạy như ONLINE, và không có kết nối nào
   ra ngoài mạng của xã ngoài nhịp kiểm tra tới máy chủ.
3. **AC-F34-08** — **Given** nút ở OFFLINE và nhịp kiểm tra thành công trở lại, **When** mạng ổn định, **Then** nút không tự nâng chế
   độ; bàn trực gợi ý và chỉ chỉ huy xã hoặc quản trị nâng được; nút chỉ trả nơi ghi về máy chủ sau khi đã đẩy hết sự kiện và nhận bản
   hợp nhất, trong lúc đó bàn trực ghi "đang đồng bộ".
4. **AC-F34-09** — **Given** nút ở ONLINE, **When** cán bộ xã thao tác trên bàn trực mở ở địa chỉ của nút, **Then** thao tác được thực
   hiện trên máy chủ và bản sao trên nút cập nhật trong ≤ 10 giây `[Mục tiêu]`; nếu máy chủ không trả lời, bàn trực báo lỗi rõ và nút
   không ghi thao tác đó vào dữ liệu của mình.
5. **AC-F34-10** — **Given** nút của xã X đang là nơi ghi, **When** một tài khoản vai xã của xã X thao tác ghi trên máy chủ, hoặc một
   tin cho xã X tới máy chủ, **Then** thao tác ghi bị từ chối với thông báo "xã đang làm việc trên máy trạm tại xã"; tin được chuyển
   xuống nút nếu nút còn liên lạc, hoặc được máy chủ xử lý thành sự vụ mang nguồn "trung tâm" nếu nút mất liên lạc.

---

### User Story 2 — Đồng bộ lại đúng một lần, đúng thứ tự, chuỗi băm hợp lệ [GĐ2+] (Ưu tiên story: Cao)

**Vai trò người dùng**: chỉ huy xã, chỉ huy tỉnh, quản trị

Sau mười tiếng mất mạng, nút của xã Hòa Thịnh có 500 sự kiện chưa đồng bộ. Mạng 4G chập chờn làm đứt kết nối hai lần giữa chừng. Khi
xong, màn tỉnh thấy đủ sự vụ của đêm qua, không thiếu, không lặp; nhật ký của máy chủ có một bản ghi neo đoạn chuỗi băm của nút.

**Vì sao ưu tiên này**: một sự kiện mất là một người kêu cứu biến mất khỏi hồ sơ; một sự kiện lặp là một đội bị giao hai lần. Nhật
ký của nút không kiểm được thì không ai chứng minh được ai đã quyết gì trong đêm.

**Kiểm thử độc lập (Independent Test)**: sinh 500 sự kiện trên nút trong lúc ngắt, nối lại qua bộ giả lập làm rớt, lặp, đảo lô và
đứt giữa chừng; so tập sự kiện và thứ tự trên máy chủ, kiểm chuỗi băm; sửa một bản ghi của nút rồi đồng bộ lại.

**Kịch bản chấp nhận (Acceptance Scenarios)**:

1. **AC-F34-02** (tiêu chí 2 của danh mục) — **Given** 500 sự kiện được ghi trên nút trong lúc OFFLINE, **When** có lại kết nối,
   **Then** mọi sự kiện được ghi nhận trên máy chủ đúng một lần, đúng thứ tự của nút, và chuỗi băm nhật ký của nút kiểm hợp lệ.
2. **AC-F34-11** — **Given** đường truyền làm đứt kết nối giữa một lô, gửi lại lô cũ hoặc gửi lô sau trước lô trước, **When** đồng bộ,
   **Then** không sự kiện nào mất hay được áp dụng hai lần; gặp khe hở, máy chủ trả số thứ tự mong đợi và nút gửi lại từ đó.
3. **AC-F34-12** — **Given** một bản ghi nhật ký trên nút bị sửa sau khi ghi, **When** nút đồng bộ, **Then** cả lô bị cách ly, không sự
   kiện nào của lô được áp dụng, có một bản ghi "chuỗi băm của nút không hợp lệ" và một mục cho quản trị; bàn trực của nút được báo.
4. **AC-F34-13** — **Given** một lần hợp nhất thành công, **When** đọc nhật ký của máy chủ, **Then** có đúng một bản ghi neo gồm mã nút,
   đoạn số thứ tự, băm đầu chuỗi của nút, số sự kiện được áp dụng và số mục xung đột mở ra.
5. **AC-F34-14** — **Given** nút ở DEGRADED với đường lên băng thông thấp, **When** có sự kiện mới, **Then** sự kiện nhỏ (tin, trạng
   thái, lệnh giao, nhật ký) đi lên trước theo thứ tự; ảnh và âm thanh xếp hàng riêng, chỉ gửi khi ONLINE hoặc khi cán bộ cho phép;
   không sự kiện sự vụ nào phải chờ sau tệp đính kèm.

---

### User Story 3 — Xung đột đưa cho người, không bên nào bị ghi đè [GĐ2+] (Ưu tiên story: Cao)

**Vai trò người dùng**: chỉ huy xã, chỉ huy tỉnh

Trong đêm, tỉnh đã tiếp quản xã Hòa Thịnh và giao ca nô Z cho hộ ông Bảy; cùng lúc, chị Hạnh giao chính ca nô Z cho một hộ khác trên
nút. Sáng ra, hàng xung đột của bàn trực có một mục "ca nô Z có hai nhiệm vụ trùng giờ" kèm cả hai lệnh, ai giao, lúc nào. Người chỉ
huy xã gọi cho ca nô, biết ca nô đang chở hộ ông Bảy, chọn giữ lệnh của tỉnh và giao hộ kia cho đội khác.

**Vì sao ưu tiên này**: máy không biết ca nô đang ở đâu thật; chỉ người gọi được cho đội mới biết. Tự chọn bên thắng có thể xóa đúng
lệnh đang cứu người.

**Kiểm thử độc lập (Independent Test)**: dựng ba loại xung đột trên máy chủ và nút trong lúc ngắt, nối lại, đọc hàng xung đột, nhật ký
và hàng của bàn trực; xử lý từng mục và đọc lại.

**Kịch bản chấp nhận (Acceptance Scenarios)**:

1. **AC-F34-03** (tiêu chí 3 của danh mục) — **Given** trong lúc xã OFFLINE, tỉnh đã tiếp quản và giao đội Z cho sự vụ A, còn nút
   giao đội Z cho sự vụ B trùng giờ, **When** hợp nhất, **Then** cả hai quyết định được giữ trong nhật ký, một mục xung đột hiện cho
   người xử lý, và không bên nào bị ghi đè tự động.
2. **AC-F34-15** — **Given** trong lúc ngắt, nút chuyển sự vụ A sang "đã giải quyết" còn máy chủ (tỉnh tiếp quản) giao đội cho A,
   **When** hợp nhất, **Then** có một mục "một sự vụ hai trạng thái"; trong lúc mục còn mở, A được coi là còn mở, giữ sàn P1, cảnh báo
   vẫn chạy và bàn trực hiện cả hai phiên bản kèm nguồn.
3. **AC-F34-16** — **Given** một sự vụ tạo ở máy chủ trong lúc xã mất kết nối và một sự vụ của nút cùng hộ, **When** hợp nhất, **Then**
   có một mục "nghi trùng" kèm lý do; hai sự vụ chỉ gộp khi người xử lý bấm gộp bằng công cụ gộp và tách của F09.
4. **AC-F34-17** — **Given** một mục xung đột, **When** chỉ huy xã (hoặc chỉ huy tỉnh, với mục có lệnh của tỉnh trong lúc tiếp quản)
   chọn cách xử lý, **Then** lựa chọn được thực hiện bằng thao tác thật qua máy trạng thái và luật chính sách, mục đóng với bản ghi có
   `approver_id`; bên không được chọn vẫn còn trong nhật ký; vai khác bấm xử lý thì bị từ chối.
5. **AC-F34-18** — **Given** kịch bản phát lại có một lần mất kết nối, **When** hợp nhất, **Then** 100% vi phạm bất biến vào hàng xung
   đột và không thay đổi hợp lệ nào (tin gốc mới gắn vào sự vụ, trạng thái đội không trùng, sự vụ chỉ một bên đổi) bị đưa vào hàng.

---

### User Story 4 — Nút chỉ giữ đúng phần của xã mình [GĐ2+] (Ưu tiên story: Cao)

**Vai trò người dùng**: quản trị, chỉ huy xã

Máy chủ giữ dữ liệu của cả tỉnh. Nút đặt ở xã Hòa Thịnh, trong một phòng ai cũng vào được; nếu bị lấy mất, chỉ dữ liệu của xã Hòa Thịnh
bị lộ, và ổ đĩa đã được mã hóa.

**Vì sao ưu tiên này**: máy đặt ở trụ sở xã dễ mất hơn máy chủ; giữ dữ liệu của xã khác trên đó là lộ dữ liệu không cần thiết.

**Kiểm thử độc lập (Independent Test)**: máy chủ có dữ liệu của ba xã; đồng bộ nút của một xã; liệt kê mọi thứ trên nút; giả mạo sự
kiện của xã khác từ nút; khóa một tài khoản ở máy chủ rồi đăng nhập trên nút.

**Kịch bản chấp nhận (Acceptance Scenarios)**:

1. **AC-F34-04** (tiêu chí 4 của danh mục) — **Given** máy chủ giữ dữ liệu của nhiều xã, **When** nút biên của xã X đồng bộ, **Then**
   nút chỉ nhận dữ liệu của xã X và dữ liệu tham chiếu dùng chung, không nhận sự vụ của xã khác.
2. **AC-F34-19** — **Given** một lô từ nút của xã X có sự kiện mang mã xã Y, **When** máy chủ nhận, **Then** sự kiện đó bị từ chối kèm
   lý do và có bản ghi; dữ liệu tham chiếu nút nhận đúng bằng danh sách cố định (cây đơn vị, vùng ngập, mẫu tin, bộ luật, phiên bản bản
   đồ và đồ thị đường), không hơn.
3. **AC-F34-20** — **Given** tài khoản của xã X, **When** nút đồng bộ, **Then** nút chỉ giữ tài khoản của xã X; tài khoản bị khóa ở máy
   chủ bị khóa trên nút ở lần đồng bộ kế tiếp; khi OFFLINE, cán bộ đăng nhập được bằng tài khoản đã đồng bộ.

---

### User Story 5 — Cài mới, khôi phục và thu hồi khóa [GĐ2+] (Ưu tiên story: Trung bình)

**Vai trò người dùng**: kỹ thuật viên cài đặt, quản trị

Nút của xã bị nước vào lúc chuyển chỗ. Quản trị thu hồi khóa của nút cũ, tạo mã ghi danh mới. Anh Khoa cắm ổ cài vào máy dự phòng,
nhập mã; hai mươi phút sau bàn trực của xã chạy lại với đủ sự vụ đang mở.

**Vì sao ưu tiên này**: phần cứng ở xã hỏng là chuyện chắc chắn xảy ra; khôi phục chậm hay nút cũ vẫn gửi được dữ liệu đều là rủi ro.

**Kiểm thử độc lập (Independent Test)**: ghi danh một nút, thu hồi, ghi danh nút mới, đo thời gian khôi phục, cho nút cũ gửi lô, dùng
lại mã ghi danh; cài với một thành phần sai mã băm.

**Kịch bản chấp nhận (Acceptance Scenarios)**:

1. **AC-F34-05** (tiêu chí 5 của danh mục) — **Given** nút biên bị hỏng, **When** cài nút mới từ gói cài, **Then** dữ liệu của xã được
   khôi phục từ máy chủ trong ≤ 30 phút `[Mục tiêu]` và khóa của nút cũ bị thu hồi.
2. **AC-F34-21** — **Given** quản trị tạo mã ghi danh cho xã X, **When** kỹ thuật viên nhập mã, **Then** mã chỉ dùng được một lần, hết
   hạn sau 24 giờ `[Mục tiêu]`, chỉ cho xã X; mã đã dùng, hết hạn hoặc của xã khác bị từ chối; mỗi xã có đúng một nút hiệu lực.
3. **AC-F34-22** — **Given** một nút đã bị thu hồi, **When** nút đó gửi lô, **Then** máy chủ từ chối và ghi lại; nếu ổ đĩa của nút cũ
   còn đọc được, sự kiện chưa đồng bộ chỉ được nhập qua thao tác của quản trị có chỉ huy xã xác nhận, sau khi chuỗi băm của nút cũ kiểm
   hợp lệ, và đi qua cùng bước hợp nhất.
4. **AC-F34-23** — **Given** gói cài, **When** cài, **Then** mỗi thành phần (phần mềm, mô hình, bản đồ, đồ thị đường) được kiểm mã băm
   và ghi phiên bản; thành phần sai mã băm làm dừng cài với thông báo nêu tên thành phần; ổ dữ liệu của nút được mã hóa.

---

### User Story 6 — Tin nhắn qua modem cục bộ khi máy chủ không tới được [GĐ2+] (Ưu tiên story: Cao)

**Vai trò người dùng**: người dân, cán bộ trực xã

Mạng dữ liệu mất nhưng sóng thoại và tin nhắn vẫn còn yếu. Một người dân nhắn "nha toi ngap toi mai, 4 nguoi, co ba cu" tới số của
ban chỉ huy xã; modem cắm ở nút nhận tin, tin vào hàng như mọi tin nhắn. Bàn trực gửi lại mã phiếu bằng tin không dấu theo mẫu đã duyệt.

**Vì sao ưu tiên này**: khi mất mạng dữ liệu, tin nhắn thường là kênh cuối cùng còn chạy; không có modem ở xã thì tin chỉ tới khi máy
chủ có lại kết nối.

**Kiểm thử độc lập (Independent Test)**: với bản giả lập modem, gửi tin vào, gửi tin ra theo mẫu, chặn một tin ra sai mẫu, nối lại và
đếm tin trên máy chủ; với modem thật, chạy bộ kiểm thử hợp đồng của kênh.

**Kịch bản chấp nhận (Acceptance Scenarios)**:

1. **AC-F34-06** (tiêu chí 6 của danh mục) — **Given** máy chủ không tới được nhưng còn sóng di động, **When** người dân gửi SMS tới
   modem cục bộ của xã, **Then** tin vào hàng đợi của nút biên như một tin gốc kênh SMS; với bộ nối giả lập, màn hình ghi "mô phỏng".
2. **AC-F34-24** — **Given** một tin ra qua modem, **When** gửi, **Then** tin dùng mẫu đã duyệt, qua luật mẫu tin cho người dân, không
   dấu và tối đa 160 ký tự; tin bị chặn nằm ở hàng chờ gửi kèm lý do.
3. **AC-F34-25** — **Given** modem thật, **When** quản trị bật, **Then** chỉ bật được khi bộ kiểm thử hợp đồng của kênh đạt mọi ca trên
   cùng mã commit; modem hỏng hay hết tiền thì bàn trực báo và tin ra giữ ở hàng chờ, không mất.
4. **AC-F34-26** — **Given** tin SMS đã nhận ở modem trong lúc OFFLINE, **When** có lại kết nối, **Then** mỗi tin lên máy chủ đúng một
   lần; nếu người gửi cũng đã báo tới máy chủ qua kênh khác, hai tin đi qua gộp trùng như mọi tin.

---

### User Story 7 — Theo dõi đội máy trạm [GĐ2+] (Ưu tiên story: Trung bình)

**Vai trò người dùng**: kỹ thuật viên cài đặt, quản trị, chỉ huy tỉnh

Trước mùa mưa, anh Khoa mở màn "Máy trạm tại xã" ở máy chủ: nút của xã Hòa Mỹ chưa gửi nhịp từ hôm qua, nút của xã Sơn Thành lệch đồng
hồ bốn phút. Trên nút của xã Hòa Thịnh, trang sức khỏe cho thấy còn 120 sự kiện chưa đồng bộ và ổ đĩa còn 60%.

**Vì sao ưu tiên này**: nút hỏng mà không ai biết thì đến đêm lũ mới phát hiện; đồng hồ lệch làm việc phát hiện trùng giờ sai.

**Kiểm thử độc lập (Independent Test)**: dựng ba nút mô phỏng có trạng thái khác nhau, đọc màn máy trạm và trang sức khỏe, cho một nút
gửi lô với phiên bản giao thức cũ.

**Kịch bản chấp nhận (Acceptance Scenarios)**:

1. **AC-F34-27** — **Given** một nút, **When** mở trang sức khỏe trên nút, **Then** trang hiện chế độ, nơi ghi, nhịp thành công cuối,
   số sự kiện chưa đồng bộ, dung lượng đĩa còn, mô hình và bản đồ đã nạp kèm phiên bản, phiên bản phần mềm, số mục xung đột mở.
2. **AC-F34-28** — **Given** các nút đã ghi danh, **When** quản trị hoặc chỉ huy tỉnh mở màn "Máy trạm tại xã" ở máy chủ, **Then** thấy
   từng nút với xã, nhịp cuối, độ lệch đồng hồ, phiên bản, bản mô hình đang chạy, số sự kiện chưa đồng bộ do nút báo, trạng thái khóa; đồng hồ lệch quá 2 phút
   `[Mục tiêu]` thì có cảnh báo; chỉ quản trị thao tác được.
3. **AC-F34-29** — **Given** nút gửi lô với phiên bản giao thức không tương thích, **When** máy chủ nhận, **Then** lô bị từ chối kèm lý
   do, nút giữ nguyên sự kiện, bàn trực của nút báo "cần cập nhật phần mềm" và vẫn làm việc như OFFLINE.

---

### User Story 8 — Nút đang chạy nhận bản mô hình mới và quay về tại chỗ [GĐ2+] (Ưu tiên story: Trung bình)

**Vai trò người dùng**: hội đồng mô hình, chỉ huy xã, quản trị

Hội đồng mô hình của F37 phát hành một bản mô hình đã ký. Nút của xã Hòa Thịnh đang chạy bản cũ tải bản mới khi có mạng, kiểm chữ ký rồi
chỉ bật khi máy chủ báo kích hoạt. Đêm lũ, bản mới trích xuất chậm; chỉ huy xã bấm quay về bản trước ngay tại nút mà không chờ ai.

**Vì sao ưu tiên này**: AC-F34-23 chỉ kiểm gói lúc cài; nếu nút không nhận được bản mới và không quay về được khi bản mới tệ thì vòng học
của F37 dừng ở máy chủ, còn xã mất mạng vẫn chạy bản cũ không ai kiểm.

**Kiểm thử độc lập (Independent Test)**: một nút mô phỏng, một bản có chữ ký đúng và một bản sai chữ ký; cắt đường truyền giữa lúc tải;
quay về bằng tài khoản `chi_huy` và bằng tài khoản vai khác; thu hồi bản từ máy chủ.

**Kịch bản chấp nhận (Acceptance Scenarios)**:

1. **AC-F34-30** — **Given** máy chủ ghi `release.available` và `release.activated` cho xã X, **When** nút ONLINE, **Then** nút tải tệp của
   bản theo địa chỉ băm nội dung, tải từng phần và chỉ khi ONLINE, kiểm chữ ký phát hành và băm, và chỉ bật bản đó khi nhận
   `release.activated`; nút mất mạng ở lại bản đang chạy; chữ ký hoặc băm sai thì không bật, giữ bản cũ và bàn trực báo. Khóa công khai
   kiểm chữ ký phát hành nằm trong gói cài như một thành phần có băm (AC-F34-23). Tệp chưa tải xong, chưa kiểm băm hoặc chưa kiểm
   chữ ký KHÔNG tính là một trong hai bản đang giữ: một lần tải hỏng không được đẩy mất bản dự phòng.
2. **AC-F34-31** — **Given** nút giữ tối đa hai bản, **When** có lệnh quay về, **Then** lệnh tại chỗ chỉ chạy với tài khoản `chi_huy`
   của xã; khi máy chủ ghi `release.revoked`, nút tự áp dụng nếu bản trước còn trong hai bản đang giữ, và nếu không còn thì giữ nguyên
   bản đang chạy và báo bàn trực; khi bản bị thu hồi là bản dự phòng đang giữ (không phải bản đang chạy), nút chỉ xóa nó khỏi danh
   sách hai bản và không đổi gì khác, nên không bao giờ quay tới một bản đã bị thu hồi; nút không bao giờ quay tới bản chưa ký.
3. **AC-F34-32** — **Given** nút đã quay về tại chỗ, **When** nối lại, **Then** máy chủ nhận `release.rolled_back` (mã nút, mã bản, mã
   người, lý do), ghi nhớ nút nào đang chạy bản nào và hiện thành một cột ở màn "Máy trạm tại xã"; không đổi bản đang bật của máy chủ,
   không kéo nút khác quay theo, và không tạo xung đột khi hợp nhất. Sau khi quay về, nút ở trạng thái "giữ tại chỗ": các mục
   `release.activated` có thứ tự nguồn cấp không mới hơn lần quay về (kể cả khi được gửi lại lúc nối lại) KHÔNG bật lại bản vừa quay
   khỏi; nút chỉ bỏ giữ khi nhận một `release.activated` mới hơn lần quay về, hoặc khi `chi_huy` của xã gỡ giữ. Màn "Máy trạm tại xã"
   đánh dấu nút đang chạy một bản đã bị thu hồi (kể cả nút OFFLINE chạy bản đó cho tới khi nối lại), để tỉnh biết xã nào cần gọi hướng
   dẫn quay về tay.

---

### Trường hợp biên (Edge Cases)

- **Mất đường lên ngay giữa một thao tác ONLINE**: thao tác chưa có trả lời thì báo lỗi; cán bộ làm lại sau khi nút đã sang OFFLINE.
  Nút không đoán là thao tác đã thành công.
- **Nút chuyển OFFLINE nhưng máy chủ chưa biết (chưa đủ ba nhịp lỡ)**: trong khoảng đó máy chủ vẫn có thể tạo sự vụ từ tin tới máy chủ;
  chúng đồng bộ xuống sau và đi qua kiểm nghi trùng.
- **Hai lần mất kết nối liên tiếp trước khi đồng bộ xong**: phần đã được máy chủ xác nhận không gửi lại; phần còn lại giữ nguyên thứ tự.
- **Tiếp quản của tỉnh còn hiệu lực khi nút nối lại**: nút hiện "Tỉnh đang tiếp quản từ …"; thao tác giao đội và đổi trạng thái của xã
  trên nút bị chặn cho tới khi chỉ huy xã bấm "Nhận lại quyền" (F33).
- **Đồng hồ của nút lệch**: thứ tự trong một nút theo số thứ tự, không theo giờ; phát hiện trùng giờ dùng giờ đã chỉnh theo độ lệch đo
  ở mỗi nhịp; lệch quá ngưỡng thì cảnh báo.
- **Ổ đĩa của nút gần đầy**: bàn trực cảnh báo; tệp đính kèm đã đồng bộ được dọn trước; sự kiện chưa đồng bộ không bao giờ bị xóa.
- **Mất điện đột ngột**: sự kiện đã ghi là bền; sự kiện đang ghi dở không có trong chuỗi; khởi động lại thì nút tiếp tục từ số thứ tự
  cuối đã ghi.
- **Một mục xung đột chưa ai xử lý quá lâu**: sau 30 phút `[Mục tiêu]`, bàn trực xã và màn tỉnh nhắc; mục không tự đóng.
- **Mã sự vụ và mã phiếu tạo trên nút**: mang đoạn mã của nút nên không trùng với mã do máy chủ hay nút khác tạo; mã phiếu đã gửi cho người
  dân không bao giờ bị đổi khi hợp nhất.
- **Phát lại và diễn tập**: sự kiện của trình phát lại mang nhãn, nút mô phỏng và modem giả lập ghi "mô phỏng"; dữ liệu diễn tập không
  trộn với dữ liệu thật.
- **Ứng dụng hiện trường (F29) khi xã OFFLINE**: ứng dụng đồng bộ với nút như với máy chủ; thao tác của đội trở thành sự kiện của nút
  và đi lên máy chủ cùng các sự kiện khác.

## Yêu cầu (Requirements) *(bắt buộc)*

### Yêu cầu chức năng (Functional Requirements)

- **FR-001** [GĐ2+]: Nút PHẢI chạy đủ chức năng cốt lõi của bàn trực xã khi không có đường lên (nhận tin, trích xuất cục bộ hoặc quy
  tắc, gộp, xếp ưu tiên, duyệt, đề xuất và giao đội, cảnh báo) và PHẢI không mở kết nối nào ra ngoài mạng của xã khi OFFLINE ngoài nhịp
  kiểm tra tới máy chủ (AC-F34-01, AC-F34-07).
- **FR-002** [GĐ2+]: Nút PHẢI dùng nhịp kiểm tra của F19 để tự hạ chế độ sau ba lần thất bại liên tiếp và KHÔNG ĐƯỢC tự nâng chế độ;
  nâng chế độ PHẢI do người có quyền theo F19 (AC-F34-01, AC-F34-08).
- **FR-003** [GĐ2+]: Nơi ghi dữ liệu của mỗi xã có nút PHẢI theo chế độ của nút (ONLINE: máy chủ; DEGRADED, OFFLINE: nút); máy chủ PHẢI
  chặn thao tác ghi của vai xã khi nút là nơi ghi; nút PHẢI chỉ trả nơi ghi về máy chủ sau khi đẩy hết sự kiện và nhận bản hợp nhất
  (AC-F34-08, AC-F34-09, AC-F34-10).
- **FR-004** [GĐ2+]: Tin tới máy chủ cho một xã đang ghi tại nút PHẢI được chuyển xuống nút khi nút còn liên lạc, hoặc được máy chủ xử
  lý thành sự vụ mang nguồn "trung tâm" khi nút mất liên lạc (AC-F34-10).
- **FR-005** [GĐ2+]: Mọi thay đổi dữ liệu trên nút và trên máy chủ PHẢI là sự kiện chỉ ghi thêm mang mã nút và số thứ tự của nút; máy
  chủ PHẢI áp dụng sự kiện của mỗi nút đúng một lần theo đúng thứ tự, kể cả khi lô bị rớt, lặp, đảo hay đứt giữa chừng (AC-F34-02,
  AC-F34-11).
- **FR-006** [GĐ2+]: Nút PHẢI có chuỗi băm nhật ký riêng; máy chủ PHẢI kiểm chuỗi trước khi áp dụng một lô, cách ly lô khi chuỗi không
  hợp lệ hoặc khi áp dụng lại ra bản ghi khác bản ghi của nút, và neo mỗi lần hợp nhất thành công vào nhật ký của máy chủ (AC-F34-02,
  AC-F34-12, AC-F34-13).
- **FR-007** [GĐ2+]: Khi DEGRADED, sự kiện nhỏ PHẢI đi lên trước theo thứ tự; tệp đính kèm PHẢI xếp hàng riêng và KHÔNG ĐƯỢC chặn sự
  kiện sự vụ (AC-F34-14).
- **FR-008** [GĐ2+]: Máy chủ PHẢI là nơi hợp nhất duy nhất: áp dụng thay đổi không vi phạm bất biến, đưa mọi vi phạm (đội trùng giờ,
  sự vụ hai trạng thái, nghi trùng giữa hai nút) vào hàng xung đột, và KHÔNG ĐƯỢC tự chọn bên thắng; nút PHẢI dựng lại dữ liệu của xã từ
  bản đã hợp nhất (AC-F34-03, AC-F34-15, AC-F34-16, AC-F34-18).
- **FR-009** [GĐ2+]: Trong lúc một mục xung đột còn mở, sự vụ liên quan PHẢI được coi là còn mở, giữ sàn P1 và hiện cả hai phiên bản
  (AC-F34-15).
- **FR-010** [GĐ2+]: Mục xung đột CHỈ ĐƯỢC xử lý bởi chỉ huy xã sở hữu (hoặc chỉ huy tỉnh với mục có lệnh của tỉnh trong lúc tiếp
  quản), bằng thao tác thật qua máy trạng thái và luật chính sách, có bản ghi nhật ký có người duyệt (AC-F34-17).
- **FR-011** [GĐ2+]: Nút CHỈ ĐƯỢC nhận dữ liệu của xã mình, tài khoản của xã mình và danh sách dữ liệu tham chiếu cố định; máy chủ PHẢI
  từ chối sự kiện của xã khác gửi từ nút (AC-F34-04, AC-F34-19, AC-F34-20).
- **FR-012** [GĐ2+]: Nút PHẢI được ghi danh bằng mã dùng một lần cho đúng một xã, có khóa riêng thu hồi được; mỗi xã có đúng một nút hiệu
  lực; nút đã thu hồi PHẢI bị từ chối (AC-F34-05, AC-F34-21, AC-F34-22).
- **FR-013** [GĐ2+]: Gói cài PHẢI kiểm mã băm từng thành phần, mã hóa ổ dữ liệu, và khôi phục dữ liệu của xã từ máy chủ (AC-F34-05,
  AC-F34-23).
- **FR-014** [GĐ2+]: Modem SMS cục bộ PHẢI là bộ nối kênh có bản giả lập ghi "mô phỏng" và chung bộ kiểm thử hợp đồng; tin ra PHẢI qua
  mẫu đã duyệt và luật mẫu tin; modem thật CHỈ ĐƯỢC bật khi bộ kiểm thử đạt (AC-F34-06, AC-F34-24, AC-F34-25, AC-F34-26).
- **FR-015** [GĐ2+]: Nút PHẢI có trang sức khỏe; máy chủ PHẢI có màn theo dõi các nút kèm cảnh báo đồng hồ lệch, và PHẢI từ chối lô có
  phiên bản giao thức không tương thích mà không làm mất sự kiện của nút (AC-F34-27, AC-F34-28, AC-F34-29).
- **FR-016** [GĐ2+]: Nút PHẢI nhận bản phát hành mô hình đã ký qua nguồn cấp của xã, kiểm chữ ký và băm trước khi bật, chỉ bật khi
  máy chủ báo kích hoạt, giữ hai bản gần nhất và quay về bản trước tại chỗ chỉ với tài khoản `chi_huy` của xã; máy chủ PHẢI ghi nhớ
  bản đang chạy của từng nút mà không đổi bản đang bật của mình; sau khi quay về tại chỗ nút PHẢI giữ nguyên bản cho tới khi có
  lệnh kích hoạt mới hơn hoặc `chi_huy` gỡ giữ (AC-F34-30, AC-F34-31, AC-F34-32).

### Thực thể chính (Key Entities)

- **Nút biên (`EdgeNode`) (mới)**: mã nút, xã, trạng thái khóa (hiệu lực, đã thu hồi), thời điểm ghi danh, phiên bản phần mềm và giao
  thức, nhịp cuối, độ lệch đồng hồ, số sự kiện chưa đồng bộ do nút báo.
- **Mã ghi danh (`EnrollmentCode`) (mới)**: xã, người tạo, hạn dùng, đã dùng hay chưa, nút đã dùng mã.
- **Sự kiện đồng bộ (`SyncEvent`) (mới)**: mã nút, số thứ tự của nút, loại, xã, thực thể, sự kiện cha của thực thể, nội dung, thời điểm
  theo đồng hồ của nút, mã tiếp quản và nguồn (xã hay tỉnh) nếu có.
- **Lô đồng bộ (`SyncBatch`) (mới)**: mã nút, đoạn số thứ tự, đoạn chuỗi băm của nút, phiên bản giao thức, kết quả (đã áp dụng, cách ly,
  từ chối).
- **Nơi ghi của xã (`CommuneWriter`) (mới)**: xã, nơi ghi (máy chủ hay nút), mã nút, từ lúc nào, lý do đổi.
- **Mục xung đột (`SyncConflict`) (mới)**: loại, xã, sự vụ hoặc đội, các sự kiện của mỗi bên, thời điểm phát hiện, trạng thái, cách xử
  lý, người xử lý.
- **Đoạn nhật ký của nút (`NodeLedgerSegment`) (mới)**: mã nút, đoạn số thứ tự, băm đầu và cuối, kết quả kiểm.
- **Sức khỏe của nút (`NodeHealth`) (mới)**: chế độ, nơi ghi, nhịp thành công cuối, hàng chưa đồng bộ, đĩa còn, thành phần đã nạp kèm
  phiên bản.

## Hợp đồng dữ liệu vào/ra

| Hướng | Hợp đồng | Trường dùng | Kiểm tra ngữ nghĩa |
|---|---|---|---|
| Vào, ra | `Incident` (của F01) | toàn bộ, qua sự kiện | Mọi chuyển trạng thái áp dụng ở máy chủ đi qua máy trạng thái với tác nhân gốc |
| Vào, ra | `Assignment`, `DispatchPlan` (của F01, F14) | đội, sự vụ, thời điểm giao và trả | Một đội không có hai nhiệm vụ trùng giờ; vi phạm vào hàng xung đột |
| Vào, ra | `RawMessage` (của F01, F05) | tin gốc, kênh, thời điểm nhận | Idempotency theo kênh và mã tin; tin SMS của modem mang kênh `sms` |
| Vào, ra | `DecisionLogEntry` (của F02) | mọi trường | Chuỗi của nút kiểm theo dạng chuẩn của F02 trước khi áp dụng |
| Vào | Chế độ và nhịp kiểm tra (của F19) | chế độ, kết quả nhịp | Hạ tự động sau ba lần thất bại; nâng do người |
| Ra | Nhịp kết nối (hợp đồng của F33) | mã xã, mã nút, số thứ tự, thời điểm | Một nhịp vừa là nhịp kiểm tra của F19 vừa là nhịp kết nối của F33 |
| Vào | Tiếp quản (của F33) | xã, trạng thái hiệu lực | Nút chặn giao đội của xã khi tiếp quản còn hiệu lực |
| Vào | Tài khoản (của F26) | người dùng, vai, xã, băm mật khẩu, trạng thái khóa | Chỉ tài khoản của xã của nút |
| Vào, ra | Bộ nối kênh (của F05) | tin vào, tin ra | Modem cục bộ cài cùng giao diện, có bản giả lập |
| Ra | `EdgeNode`, `EnrollmentCode`, `SyncEvent`, `SyncBatch`, `CommuneWriter`, `SyncConflict`, `NodeLedgerSegment`, `NodeHealth` (mới) | như mục Thực thể chính | `SyncEvent` của nút chỉ mang mã xã của nút |
| Ra | `DecisionLogEntry` | `EDGE:*` (mới) | Không dữ liệu cá nhân của người dân trong payload |

## Trạng thái nghiệp vụ chạm tới

F34 không thêm trạng thái sự vụ và không đổi bảng chuyển của F01. Mọi chuyển trạng thái trên nút đi qua máy trạng thái của nút; khi hợp
nhất, máy chủ áp dụng lại từng chuyển qua cùng máy trạng thái với tác nhân và vai gốc. Một chuyển không áp dụng được vì máy chủ đã đổi
trạng thái sự vụ từ cùng điểm xuất phát thì không bị bỏ: nó thành một mục xung đột. Mục xung đột có vòng đời riêng; xem data-model.md.

## Bất biến liên quan

| Mã | Cách F34 giữ | Kịch bản kiểm |
|---|---|---|
| AG3 | Tin ra qua modem dùng mẫu đã duyệt và luật mẫu tin; xử lý xung đột bằng thao tác thật qua luật chính sách | AC-F34-17, AC-F34-24 |
| AG5 | Máy chủ áp dụng sự kiện của nút qua máy trạng thái; không chuyển nào được ghi thẳng vào dữ liệu; vi phạm vào hàng xung đột | AC-F34-03, AC-F34-15, AC-F34-18 |
| AG6 | Nút chỉ giữ dữ liệu của xã mình, ổ dữ liệu mã hóa; OFFLINE không kết nối ra ngoài; nhật ký không có dữ liệu cá nhân | AC-F34-04, AC-F34-07, AC-F34-23 |
| AG7 | Nút chạy đủ chức năng cốt lõi khi mất đường lên; mọi kết nối ra ngoài có bản giả lập ghi "mô phỏng" | AC-F34-01, AC-F34-06 |
| AG4 | Trong lúc xung đột còn mở, sàn P1 giữ nguyên; chỉ người hạ P1, kể cả khi xử lý xung đột | AC-F34-15, AC-F34-17 |
| AG8 | Nút mô phỏng và modem giả lập ghi "mô phỏng"; ngưỡng gắn nhãn mục tiêu | AC-F34-06, AC-F34-25 |

## Vai trò của LLM

- **LLM làm gì**: chỉ việc trích xuất đã có của F06, F07, chạy bằng mô hình cục bộ trên nút khi OFFLINE.
- **LLM KHÔNG làm gì**: không quyết định đồng bộ, hợp nhất hay chọn bên trong xung đột; không quyết định đổi chế độ.
- **Khi LLM lỗi hoặc chậm**: trích xuất trên nút dùng quy tắc (F07), kết quả mang nhãn nguồn; đồng bộ và hợp nhất không phụ thuộc mô
  hình.

## Hành động có hậu quả và người phê duyệt

| Hành động | Ai đề xuất | Ai phê duyệt | Luật chính sách | Ghi nhật ký |
|---|---|---|---|---|
| Tạo mã ghi danh cho một xã | quản trị | Chính người tạo | — | `EDGE:ENROLLMENT_ISSUED` |
| Ghi danh nút | kỹ thuật viên (nhập mã) | Mã do quản trị tạo | — | `EDGE:ENROLLED` |
| Thu hồi khóa của nút | quản trị | Chính người thu hồi, kèm lý do | — | `EDGE:REVOKED` |
| Đổi nơi ghi của xã | hệ thống (theo chế độ của nút) | Theo F19: hạ tự động, nâng do người | Luật đổi chế độ của F19 | `EDGE:WRITER_CHANGED` |
| Áp dụng một lô | hệ thống (bước hợp nhất) | Không cần: chỉ áp dụng thay đổi hợp lệ | — | `EDGE:MERGED` (neo) |
| Cách ly lô có chuỗi băm hỏng | hệ thống | Không cần: không áp dụng gì | — | `EDGE:CHAIN_BROKEN` |
| Xử lý mục xung đột | chỉ huy xã; chỉ huy tỉnh với mục có lệnh của tỉnh | Chính người xử lý | Luật của thao tác được chọn (POL-001, POL-004, …) | `EDGE:CONFLICT_RESOLVED` kèm bản ghi của thao tác |
| Nhập sự kiện từ ổ đĩa nút cũ | quản trị | chỉ huy xã xác nhận | — | `EDGE:IMPORTED` |
| Bật modem thật | quản trị | Theo cơ chế bật kênh của F30 | — | Bản ghi bật kênh của F30 |
| Gửi tin qua modem | hệ thống theo mẫu | Mẫu đã duyệt | POL-002 | Bản ghi hộp thư đi của F16 |

## Hành vi theo chế độ vận hành

| Chế độ | Hành vi |
|---|---|
| ONLINE | Máy chủ là nơi ghi của xã; bàn trực mở ở địa chỉ của nút được thực hiện trên máy chủ; nút giữ bản sao nóng, nhận sự kiện xuống liên tục, gửi nhịp; tệp đính kèm đồng bộ nền. |
| DEGRADED | Nút là nơi ghi của xã; sự kiện nhỏ đi lên ngay theo thứ tự, tệp đính kèm xếp hàng; máy chủ chuyển tin của xã xuống nút; màn tỉnh thấy dữ liệu gần thời gian thực, ghi "dữ liệu chậm". |
| OFFLINE | Nút là nơi ghi duy nhất của xã; mọi chức năng cốt lõi chạy cục bộ; tin nhắn qua modem cục bộ; sự kiện xếp hàng có thứ tự; máy chủ xử lý tin của xã tới máy chủ thành sự vụ mang nguồn "trung tâm"; tỉnh chỉ giao đội của xã sau khi tiếp quản (F33). |

## Dữ liệu cá nhân

| Trường | Có phải dữ liệu cá nhân? | Lưu ở đâu | Ai được xem | Gửi ra nước ngoài? |
|---|---|---|---|---|
| Sự vụ, tin gốc, số liên lạc của người dân xã X | Có | Nút của xã X (ổ mã hóa) và máy chủ | Theo bảng quyền của F26 | Không |
| Tài khoản cán bộ xã X (băm mật khẩu) | Có (mã người dùng) | Nút của xã X và máy chủ | Quản trị | Không |
| Sự kiện đồng bộ | Có (chứa dữ liệu sự vụ) | Nút và máy chủ, truyền qua kênh mã hóa | Không ai đọc trực tiếp ngoài bước hợp nhất | Không |
| Khóa riêng của nút | Bí mật | Nút; máy chủ giữ phần kiểm | Không ai | Không |
| Mục xung đột | Có (tham chiếu sự vụ) | Máy chủ, đồng bộ xuống nút của xã | Chỉ huy xã; chỉ huy tỉnh khi liên quan tiếp quản | Không |
| Sức khỏe của nút | Không | Nút và máy chủ | Quản trị, kỹ thuật viên, chỉ huy tỉnh | Không |

## Tiêu chí thành công (Success Criteria) *(bắt buộc)*

### Kết quả đo được (Measurable Outcomes)

- **SC-001**: 0 sự kiện mất và 0 sự kiện áp dụng hai lần trên bộ kiểm thử đồng bộ với đường truyền giả lập làm rớt, lặp, đảo và đứt,
  ở 500 và 5.000 sự kiện [Mục tiêu].
- **SC-002**: 100% vi phạm bất biến vào hàng xung đột và 0 lần hệ thống tự chọn bên thắng, trên mọi kiểm thử, phát lại và diễn tập [Mục tiêu].
- **SC-003**: 0 bản ghi của xã khác trên nút sau đồng bộ, trên bộ kiểm thử phạm vi [Mục tiêu].
- **SC-004**: Nút chuyển sang OFFLINE trong ≤ 3 chu kỳ nhịp sau khi mất đường lên, và không thao tác nào của bàn trực bị mất trong lúc
  chuyển [Mục tiêu].
- **SC-005**: Hợp nhất 500 sự kiện xong trong ≤ 60 giây trên đường lên di động giả lập 1 Mb/giây [Mục tiêu].
- **SC-006**: Khôi phục nút mới tới lúc bàn trực chạy với đủ sự vụ đang mở trong ≤ 30 phút [Mục tiêu].
- **SC-007**: Nút tự chủ ≥ 72 giờ không có Internet trên máy đích, đo trong diễn tập và kiểm thử đồng hồ tăng tốc; ghi kèm mã commit [Mục tiêu].

## Phụ thuộc

- F01 — Miền và máy trạng thái: bảng chuyển, tác nhân, bất biến dùng khi áp dụng sự kiện (PR #17).
- F02 — Nhật ký quyết định: dạng chuẩn, chuỗi băm, bản ghi `EDGE:*` (PR #18).
- F19 — Chế độ vận hành: nhịp kiểm tra, hạ tự động, nâng do người, nhãn chế độ (PR #10).
- F27 — Triển khai: cấu hình triển khai, cơ sở dữ liệu, ảnh cài đặt (PR #20).
- F33 — Trung tâm điều hành tỉnh: hợp đồng nhịp kết nối, tiếp quản, phạm vi theo xã (PR #37).
- F26 — Xác thực và phân quyền: tài khoản, băm mật khẩu, vai, dòng quyền mới (PR #11).
- F05 — Cổng tiếp nhận: bộ nối kênh, bản giả lập SMS, idempotency của tin gốc (PR #23).
- F09 — Gộp trùng: công cụ gộp và tách cho mục nghi trùng (PR #20).
- F13, F14 — Duyệt, ghi đè, điều động: thao tác dùng để xử lý xung đột (PR #20).
- F16 — Phản hồi người dân: mẫu tin và hộp thư đi qua modem (PR #24).
- F18 — Lá chắn chính sách: POL-001, POL-002, POL-004 (PR #19).
- F06, F07 — Trích xuất: chạy cục bộ trên nút (PR #20).
- F12 — Bàn trực xã: dải chế độ và nơi ghi, hàng xung đột (PR #20).
- F29 — Ứng dụng hiện trường: đồng bộ với nút khi xã OFFLINE (PR #34).
- F30 — Kênh: cơ chế bật kênh có điều kiện cho modem thật (PR #35).
- F41 — Hệ thiết kế: nhãn chế độ, nhãn "mô phỏng" (PR #33).
- F37 — Vòng học có quản trị: bản phát hành mô hình, chữ ký, bảng kê, lệnh quay về (PR #51).
- Spec do người khác giữ (chỉ tham chiếu, không đặc tả lại ở đây; theo #2): F01, F02, F18 — PR #17, #18, #19 (Minh Ngô); F19, F26 — PR #10, #11
  (Hiếu Ngô).

## Ngoài phạm vi

- Đồng bộ trực tiếp giữa hai nút của hai xã: mọi đồng bộ đi qua máy chủ.
- Cơ chế tự hợp nhất hay "bên nào sau thì thắng": không dùng (`docs/tong-the/04-ha-tang.md`).
- Mạng lưới vô tuyến tầm xa và thiết bị vệ tinh: chỉ là đường lên khác của nút, không đổi giao thức; chọn thiết bị thuộc quy chế lắp
  đặt.
- Nhiều nút cho một xã, hay một nút cho nhiều xã: phiên bản sau.
- Theo dõi bộ lưu điện qua phần mềm riêng: trang sức khỏe chỉ báo nguồn điện nếu hệ điều hành cung cấp.

## Giả định (Assumptions)

- Phần cứng của nút: máy mini hoặc laptop RAM 32 GB [Giả định], bộ lưu điện, bộ định tuyến 4G; đánh giá phần cứng trước khi mua (câu
  hỏi Q6 của `docs/tong-the/07-cau-hoi-mo.md`).
- Nút chỉ được đặt khi có xã thí điểm đồng ý (câu hỏi Q1); trước đó mọi kiểm thử và diễn tập chạy trên bản mô phỏng.
- Chu kỳ nhịp là chu kỳ nhịp kiểm tra của F19 (15 giây [Mục tiêu]); triển khai có nút thật đặt chu kỳ nhịp mong đợi của F33 (mặc định 30
  giây cho bản mô phỏng) bằng giá trị đó, để màn tỉnh và bàn trực xã cùng đếm ba nhịp.
- Máy chủ và nút chạy cùng phiên bản phần mềm; phiên bản giao thức đồng bộ tương thích trong cùng một mùa.
- Dữ liệu tham chiếu (bản đồ của tỉnh, đồ thị đường, mô hình) nằm sẵn trong gói cài; đồng bộ chỉ đổi phiên bản khi có bản mới.
- Tên sản phẩm đổi theo PR sửa hiến pháp; F34 không tự đổi.

## Hiện trạng (đối chiếu mã ngày 11/12/2026, commit dace1a6)

| AC-ID | Trạng thái | Bằng chứng (tệp:dòng, tên kiểm thử) | Việc còn lại |
|---|---|---|---|
| AC-F34-01 | Một phần | Trên một máy (24/12/2026, Claude, Minh chưa rà): bàn trực OFFLINE nhận, gộp, xếp mức, duyệt và giao đội (`backend/tests/test_offline_autonomy.py::test_offline_desk_full_flow_no_outbound`); chưa có nút biên và nhịp của nút | T014, T019, T020, T028, T029, T030 |
| AC-F34-02 | Chưa | Kho trong bộ nhớ, luồng sự kiện chỉ giữ 5.000 sự kiện gần nhất và mất khi khởi động lại `backend/src/cuunan/store/memory.py:17-36`; nhật ký một chuỗi, không có mã nút `backend/src/cuunan/ledger/ledger.py:22`, `backend/src/cuunan/domain/models.py:319-332` | T031, T037, T038, T039, T040, T043 |
| AC-F34-03 | Chưa | — | T050, T058, T059 |
| AC-F34-04 | Chưa | — | T067, T070 |
| AC-F34-05 | Chưa | Cấu hình triển khai có ba profile, chưa có gói cài cho nút `infra/docker-compose.yml:30,43,52` | T074, T079, T080, T084 |
| AC-F34-06 | Chưa | Kênh `sms` có trong enum `backend/src/cuunan/domain/enums.py:10`; chưa có bộ nối modem | T085, T089, T090 |
| AC-F34-07 | Một phần | Trên một máy (24/12/2026, Claude, Minh chưa rà): trích xuất bằng quy tắc, cảnh báo P1 vẫn chạy, 0 kết nối ra ngoài (`backend/tests/test_offline_autonomy.py::test_72h_accelerated_autonomy`); chưa có nút biên nên chưa kiểm được "chỉ có nhịp tới máy chủ" | T021, T028 |
| AC-F34-08 | Chưa | — | T016, T022, T027, T029, T030 |
| AC-F34-09 | Chưa | — | T017, T025, T026 |
| AC-F34-10 | Chưa | — | T018, T022, T023, T024 |
| AC-F34-11 | Chưa | — | T032, T036, T039, T043 |
| AC-F34-12 | Chưa | Nhật ký có hàm kiểm chuỗi cho một chuỗi `backend/src/cuunan/ledger/ledger.py:96` | T033, T039, T041, T042 |
| AC-F34-13 | Chưa | — | T034, T040, T109 |
| AC-F34-14 | Chưa | — | T035, T047 |
| AC-F34-15 | Chưa | — | T051, T057, T058, T060 |
| AC-F34-16 | Chưa | — | T052, T058, T059 |
| AC-F34-17 | Chưa | — | T053, T061, T062, T063, T065, T066 |
| AC-F34-18 | Chưa | — | T048, T049, T054, T055, T056, T057, T058, T064 |
| AC-F34-19 | Chưa | — | T068, T070, T071 |
| AC-F34-20 | Chưa | — | T069, T072, T073 |
| AC-F34-21 | Chưa | — | T075, T078, T079 |
| AC-F34-22 | Chưa | — | T076, T080, T081 |
| AC-F34-23 | Chưa | — | T077, T082, T083 |
| AC-F34-24 | Chưa | — | T085, T088, T091 |
| AC-F34-25 | Chưa | — | T086, T091, T092, T094 |
| AC-F34-26 | Chưa | — | T087, T093 |
| AC-F34-27 | Chưa | — | T095, T098, T101, T103 |
| AC-F34-28 | Chưa | — | T096, T099, T102, T103, T121 |
| AC-F34-29 | Chưa | — | T097, T100 |
| AC-F34-30 | Chưa | — | T115, T116, T118, T119, T122 |
| AC-F34-31 | Chưa | — | T117, T119 |
| AC-F34-32 | Chưa | — | T117, T120, T121 |
