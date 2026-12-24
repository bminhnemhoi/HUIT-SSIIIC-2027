# F43 — Bản địa hóa cho ASEAN: gói vùng có phiên bản, kích hoạt khi đối tác bản địa đã duyệt

<!--
  Spec của F43 theo mẫu dự án (.specify/templates/overrides/spec-template.md).
  Quy ước: docs/FEATURES.md mục 5. Tự kiểm: python tools/check_specs.py --strict specs/043-asean-localisation
  Spec không chứa tên công nghệ; công nghệ và đường dẫn mã nằm ở plan.md (trừ mục "Hiện trạng").
-->

**Mã tính năng**: F43
**Mô-đun**: M6
**Giai đoạn**: GĐ2+
**Cỡ**: L
**Vai phụ trách**: Vai A (gói vùng, duyệt của đối tác bản địa, luật dữ liệu, kích hoạt); phối hợp Vai B (nạp và kích hoạt gói, chặn chuyển dữ liệu ra nước ngoài, mẫu tin, số khẩn cấp và kênh), Vai C (chuẩn hóa văn bản và bảng từ khóa tính mạng theo ngôn ngữ, bộ ca đánh giá từng ngôn ngữ), Vai D (chuỗi giao diện, định dạng ngày giờ và số, giải địa chỉ theo cây đơn vị hành chính của gói), Vai E (đối chiếu phát lại trước và sau khi tách gói Việt Nam, gói thử khác biệt tối đa)
**Nhánh spec**: `spec/F43-asean-localisation`
**Thư mục**: `specs/043-asean-localisation/`
**Ngày tạo**: 2026-12-10
**Trạng thái**: Nháp
**Chủ spec**: Tiến (theo #2); người làm GĐ2+ theo `docs/tong-the/06-phan-cong.md`: Tiến, hỗ trợ Luân
**Đầu vào**: `docs/FEATURES.md` mục 3 (F43); đề án `docs/DE-AN-SAN-PHAM.md` mục 2.6 (ASEAN), 10.7 (trình tự đi thị trường, từ năm 2029), 11.1 (GĐ5 — ASEAN); `docs/tong-the/05-lo-trinh.md` (F43 ở GĐ5), `docs/tong-the/07-cau-hoi-mo.md` (F43 cắm thật khi có đối tác ở nước sở tại); hiến pháp `.specify/memory/constitution.md` (nguyên tắc I, II, VI, VII, VIII, XII); spec F06, F07, F08, F12, F24, F28 (PR #20) cho chuẩn hóa, trích xuất, vị trí, bàn trực, cổng đánh giá và đánh giá tác động; spec F16 (PR #24) cho bộ mẫu tin; spec F17 (PR #9) cho báo cáo và CAP; spec F41 (PR #33) cho hệ thiết kế; spec F01, F02, F18 (PR #17, #18, #19); spec F05 (PR #23); spec F26 (PR #11); spec F35 (PR #39); spec F36 (PR #44); spec F37 (PR #51) cho bản phát hành mô hình; spec F42 (PR #52) cho mẫu đồng hành

## Tóm tắt

Mọi thứ phụ thuộc nước trong hệ thống hôm nay đều nằm rải trong mã: bộ quy tắc trích xuất viết cho tiếng Việt không dấu, bảng teencode, đầu
số điện thoại Việt Nam, cây đơn vị hành chính sau 1/7/2025, khung tọa độ Việt Nam, số 112, múi giờ Việt Nam, chữ trên giao diện và mẫu tin
bằng tiếng Việt, cảnh báo CAP mang ngôn ngữ tiếng Việt. Muốn mang hệ thống sang một nước ASEAN khác (đề án mục 10.7, từ năm 2029) thì phải
gom chúng lại thành một chỗ có phiên bản, có người duyệt, mà không làm hỏng bản Việt Nam đang chạy.

F43 gom chúng thành **gói vùng**: một gói cho một nước, có một hay nhiều ngôn ngữ. Gói gồm chuỗi giao diện và mẫu tin theo ngôn ngữ, cách
chuẩn hóa văn bản và bảng từ khóa tính mạng theo ngôn ngữ, cây đơn vị hành chính và cách giải địa chỉ, lãnh thổ hợp lệ của tọa độ, quy tắc
số điện thoại, số khẩn cấp, kênh nhắn tin, múi giờ, định dạng ngày giờ và số, và luật dữ liệu (cơ sở pháp lý, nơi lưu, chặn chuyển ra nước
ngoài). Mỗi thành phần có mã băm; mỗi quyết định trong nhật ký ghi mã và phiên bản của gói đang chạy.

F43 có bốn phần:

- **Tách gói Việt Nam (GĐ2+)**: gói Việt Nam được sinh từ đúng các hằng số đang có trong mã. Phát lại S1 trước và sau khi tách phải cho
  cùng chỉ số và cùng từng quyết định.
- **Khung đa ngôn ngữ (GĐ2+)**: chuỗi giao diện, mẫu tin, báo cáo và cảnh báo CAP lấy theo ngôn ngữ của gói; tin cho người dân theo ngôn ngữ
  người dân đã chọn, không bao giờ dịch máy; lưới an toàn chạy bảng từ khóa của mọi ngôn ngữ trong gói.
- **Kích hoạt có điều kiện và luật dữ liệu (GĐ2+)**: gói chỉ kích hoạt được cho vận hành khi đối tác bản địa đã duyệt mẫu tin và bảng từ
  khóa, và bộ ca đánh giá của từng ngôn ngữ đã qua cổng của F24. Luật dữ liệu của gói chặn lời gọi mô hình ra nước ngoài trước khi gửi.
- **Gói mô phỏng và thí điểm ngoài Việt Nam (GĐ2+ tới GĐ5)**: trước khi có đối tác, hệ thống chạy một gói Indonesia mô phỏng có nhãn, chỉ ở
  phòng diễn tập và phát lại. Thí điểm thật ở GĐ5 thay gói mô phỏng bằng gói do đối tác bản địa cung cấp và duyệt.

Lược đồ `ExtractedRequest`, máy trạng thái, luật xếp mức, sàn P1 và các luật chính sách không đổi theo nước. F43 không thêm trạng thái sự
vụ, không dùng mô hình ngôn ngữ để dịch, và không tự kích hoạt gói nào.

## Clarifications

### Phiên 2026-12-10

- H: Gói vùng gồm gì và không gồm gì? → Đ: Gồm mọi thứ đổi theo nước hay theo ngôn ngữ: chuỗi giao diện; mẫu tin cho người dân (của F16 và
  mẫu đồng hành của F42); cách chuẩn hóa văn bản (bỏ dấu, bảng viết tắt, từ dừng); bảng từ khóa tính mạng và bảng từ khóa trích xuất; bảng từ của
  gộp trùng (danh xưng, mốc, tên thôn, quan hệ thân thuộc); mẫu nhận diện địa chỉ; cây đơn vị hành chính và bảng tên cũ; lãnh thổ hợp lệ của tọa độ; quy tắc số điện thoại; số khẩn cấp; kênh nhắn tin; múi giờ;
  định dạng ngày giờ và số; luật dữ liệu; ngôn ngữ của cảnh báo CAP và báo cáo. Không gồm: lược đồ trích xuất, máy trạng thái, công thức xếp
  mức và sàn P1, luật chính sách, mô hình ngôn ngữ và lời nhắc (thuộc bản phát hành của F37). Căn cứ: danh mục F43; hiến pháp nguyên tắc II,
  IV.
- H: Một gói ứng với một nước hay một ngôn ngữ? → Đ: Một nước, vì luật dữ liệu, số khẩn cấp và cây đơn vị hành chính theo nước. Gói có một
  hay nhiều ngôn ngữ (ví dụ một nước dùng hai ngôn ngữ chính thức). Mã gói theo mã nước hai chữ; ngôn ngữ theo mã ngôn ngữ chuẩn kèm mã nước.
  Một bản triển khai chạy đúng một gói.
- H: Tách gói Việt Nam thế nào để chắc không đổi hành vi? → Đ: Gói Việt Nam được sinh bằng công cụ từ đúng các hằng số đang có trong mã, không
  gõ lại tay. Kiểm ba lớp: từng mẫu và từng bảng trong gói bằng đúng hằng số cũ; phát lại S1 trước và sau khi tách cho cùng chỉ số và cùng từng
  quyết định (mức, lý do, vị trí, gộp cụm); bộ hồi quy của F24 cho cùng kết quả. Chỉ khi ba lớp xanh thì mới xóa hằng số khỏi mã.
- H: Tin gửi người dân viết bằng ngôn ngữ nào? → Đ: Ngôn ngữ người dân đã chọn ở điểm vào (trang công khai, bot của kênh), lưu theo khóa liên
  lạc; chưa chọn thì dùng ngôn ngữ mặc định của gói. Hệ thống không đoán ngôn ngữ bằng mô hình và không dịch máy: mẫu thiếu bản của ngôn ngữ
  đó thì gửi bản ngôn ngữ mặc định đã duyệt và ghi nhật ký. Căn cứ: hiến pháp nguyên tắc I (mẫu đã duyệt); bất biến AG3.
- H: Gói có nhiều ngôn ngữ thì lưới an toàn chạy bảng từ khóa nào? → Đ: Mọi bảng từ khóa tính mạng của gói, trên mọi tin, không phụ thuộc ngôn
  ngữ đã chọn. Tin trộn hai ngôn ngữ vẫn được bắt. Kết quả hợp nhất vào cùng các mã nguy hiểm và nhóm dễ tổn thương như hôm nay, nên sàn P1 áp
  dụng giống tiếng Việt.
- H: Ai duyệt gói? → Đ: Đối tác bản địa (vai mới, có tên người và tên tổ chức) duyệt mẫu tin, bảng từ khóa tính mạng, chuỗi giao diện cho người
  dân và nội dung luật dữ liệu. Người soạn không duyệt được thành phần mình soạn. Duyệt gắn với mã băm của thành phần: sửa một ký tự là phải
  duyệt lại. Quản trị triển khai (vai mới) đề nghị kích hoạt; người duyệt kích hoạt là một quản trị triển khai khác người đề nghị.
- H: Cổng đánh giá của một ngôn ngữ mới đòi gì? → Đ: Bộ ca của ngôn ngữ đó (ít nhất 60 tin `[Mục tiêu]`, nhãn do đối tác gán hay duyệt, có tin
  không dấu, viết tắt, trộn ngôn ngữ) chạy trên bộ khung của F24. Ba ngưỡng cứng: 100% ca có dấu hiệu tính mạng nhận sàn P1 bằng bảng từ khóa
  (không cần mô hình); 100% đầu ra qua lược đồ; 0 tin gửi người dân nằm ngoài mẫu đã duyệt. Kết quả cổng gắn với mã băm của gói.
- H: Luật dữ liệu thể hiện thế nào? → Đ: Ba quy tắc khai báo: chuyển dữ liệu ra ngoài nước (cấm; cho phép sau khi che dữ liệu cá nhân; cho
  phép), nơi lưu (bắt buộc trong nước hay không), và cơ sở pháp lý cho từng mục đích xử lý. Gói Việt Nam giữ đúng quy tắc đang chạy: văn bản đã
  che dữ liệu cá nhân được gửi mô hình đám mây (bất biến AG6), cơ sở pháp lý theo đánh giá tác động của F28. Gói chỉ mô tả luật đã được đối tác
  pháp lý duyệt; F43 không tư vấn pháp lý. Vùng đặt máy của nhà cung cấp mô hình không khai báo thì coi như ở nước ngoài.
- H: Gói mô phỏng là gì, khác gói thật thế nào? → Đ: Gói Indonesia mô phỏng (tiếng Indonesia) do nhóm soạn từ dữ liệu tổng hợp, mang nhãn "mô
  phỏng" ở mọi màn và mọi tin. Gói chỉ chạy ở phòng diễn tập (F35) và trình phát lại; không kích hoạt vận hành được; số khẩn cấp hiện ra nhưng
  không bấm gọi được; kênh chạy bản giả lập. Ngoài ra có một gói thử chỉ dùng trong kiểm thử, khác Việt Nam ở mọi giá trị, để bắt chỗ còn viết
  cứng. Chọn Indonesia vì đề án nêu PetaBencana ở Indonesia, chữ Latin cho phép nhóm tự rà, cây đơn vị hành chính bốn cấp và ba múi giờ thử được
  phần trừu tượng của gói (câu hỏi Q1 của research.md).
- H: Đổi phiên bản gói khi đang có sự vụ mở thì sao? → Đ: Phiên bản mới của cùng gói kích hoạt như bản phát hành của F37: duyệt, cổng, bật hai
  pha; quyết định ghi phiên bản đang chạy lúc ra quyết định. Đổi sang gói của nước khác chỉ ở bản triển khai mới, không đổi giữa chừng. Thu hồi
  duyệt một thành phần thì thành phần đó quay về phiên bản đã duyệt trước; bảng từ khóa tính mạng đang chạy không bao giờ bị gỡ giữa chừng.
- H: Thời điểm và múi giờ? → Đ: Mọi thời điểm lưu kèm múi giờ như hôm nay. Hiển thị theo múi giờ của đơn vị hành chính của sự vụ, lấy từ gói;
  nước có nhiều múi giờ khai báo múi giờ cho từng đơn vị cấp một. Màn của bàn trực ghi rõ múi giờ khi khác múi giờ của người xem.

## Kịch bản người dùng và kiểm thử (User Scenarios & Testing) *(bắt buộc)*

Mọi story đều ở GĐ2+. Đợt 1 (tách gói Việt Nam, khung đa ngôn ngữ) làm sau Chung kết, ngoài mùa lũ; đợt 2 (gói mô phỏng, kích hoạt, luật dữ
liệu) trước GĐ5; đợt 3 (story 7) chỉ khi có đối tác ở nước sở tại. Ngày 12/12 và Chung kết không có phần nào của F43.

### User Story 1 — Gói vùng Việt Nam tách từ mã mà không đổi hành vi [GĐ2+] (Ưu tiên story: Cao)

**Vai trò người dùng**: kỹ sư của nhóm; cán bộ trực và chỉ huy xã (không được thấy gì thay đổi)

Anh Phúc chạy công cụ sinh gói Việt Nam từ mã hiện có. Công cụ in danh sách thành phần: 2 bảng từ khóa trích xuất, bảng teencode, quy tắc số
điện thoại, 6 mẫu tin, cây đơn vị hành chính, khung lãnh thổ, số 112, múi giờ, luật dữ liệu. Anh phát lại S1 trước và sau khi chuyển hệ thống
sang đọc gói: 74 tin, cùng 41 sự vụ, cùng từng mức, lý do và vị trí. Sáng hôm sau chị Hạnh vào ca không thấy gì khác, chỉ có dòng nhỏ "Gói vùng:
Việt Nam, phiên bản 1" ở trang giới thiệu.

**Vì sao ưu tiên này**: bản Việt Nam là bản đang cứu người; một bảng từ khóa chép sai một ký tự khi tách là một trẻ sơ sinh không được nâng
lên P1.

**Kiểm thử độc lập (Independent Test)**: sinh gói Việt Nam; so từng bảng với hằng số cũ; phát lại S1 với hai bản (đọc hằng số, đọc gói) và so
từng quyết định; chạy bộ hồi quy của F24 với hai bản.

**Kịch bản chấp nhận (Acceptance Scenarios)**:

1. **AC-F43-01** (tiêu chí 1 của danh mục) — **Given** gói vùng Việt Nam tách từ mã hiện có, **When** phát lại S1, **Then** chỉ số và mọi quyết định giống
   hệt trước khi tách.
2. **AC-F43-07** — **Given** gói Việt Nam vừa sinh, **When** so với mã trước khi tách, **Then** từng mẫu của bảng từ khóa, bảng viết tắt, quy tắc số
   điện thoại, mẫu tin, khung lãnh thổ, số khẩn cấp và múi giờ trong gói bằng đúng hằng số cũ, và công cụ sinh gói chạy lại cho cùng mã băm.
3. **AC-F43-08** — **Given** một gói đang chạy, **When** hệ thống ra bất kỳ quyết định nào, **Then** bản ghi nhật ký có mã gói và phiên bản kèm mã
   băm; sửa một thành phần của gói thì mã băm của gói đổi.
4. **AC-F43-09** — **Given** tọa độ ngoài lãnh thổ của gói đang chạy, **When** hệ thống nhận vị trí của tin hay của đội, **Then** vị trí bị từ chối
   như hôm nay với tọa độ ngoài Việt Nam, và người dân được hỏi lại; với gói Việt Nam, đúng cùng khung tọa độ đang dùng.

---

### User Story 2 — Chuỗi giao diện, mẫu tin và định dạng theo ngôn ngữ của gói [GĐ2+] (Ưu tiên story: Cao)

**Vai trò người dùng**: cán bộ trực và chỉ huy dùng ngôn ngữ khác tiếng Việt; người dân nhắn bằng ngôn ngữ của gói

Phòng diễn tập ở Hà Nội chạy gói Indonesia mô phỏng. Chị Sari, tình nguyện viên nói tiếng Indonesia, chọn "Bahasa Indonesia" ở góc màn. Hàng
sự vụ, bản đồ, nút duyệt, giờ hiển thị theo múi giờ của tỉnh trong kịch bản; dải vàng "Mô phỏng" ở đầu màn. Một tin thử bằng tiếng Indonesia
nhận mẫu xác nhận bằng tiếng Indonesia, cuối tin ghi tin tự động và số khẩn cấp của gói.

**Vì sao ưu tiên này**: cán bộ đọc nhầm chữ trên nút duyệt là duyệt nhầm lệnh; người dân nhận tin bằng ngôn ngữ không đọc được thì như không
nhận.

**Kiểm thử độc lập (Independent Test)**: chạy bàn trực với gói thử có ngôn ngữ giả (mọi chuỗi bị biến dạng có dấu hiệu nhận ra); duyệt qua mọi
màn; đếm chuỗi không biến dạng; gửi tin qua bản giả lập kênh với khóa liên lạc đã chọn ngôn ngữ và chưa chọn.

**Kịch bản chấp nhận (Acceptance Scenarios)**:

1. **AC-F43-02** (tiêu chí 2 của danh mục) — **Given** một gói vùng thứ hai đã kích hoạt, **When** người dùng chọn ngôn ngữ của gói, **Then** mọi chuỗi giao
   diện và mẫu tin hiện bằng ngôn ngữ đó, và kiểm tự động không thấy chuỗi nào nằm ngoài tệp chuỗi của gói.
2. **AC-F43-10** — **Given** gói có múi giờ và định dạng riêng (kể cả nước nhiều múi giờ), **When** bàn trực hiện giờ, ngày và số, **Then** giờ theo
   múi giờ của đơn vị hành chính của sự vụ và định dạng của ngôn ngữ đang chọn; khi múi giờ của sự vụ khác múi giờ của người xem thì màn ghi rõ
   múi giờ.
3. **AC-F43-11** — **Given** khóa liên lạc đã chọn một ngôn ngữ của gói, **When** hệ thống gửi tin theo mẫu, **Then** tin dùng bản mẫu của ngôn ngữ
   đó; mẫu thiếu bản của ngôn ngữ đó thì gửi bản ngôn ngữ mặc định đã duyệt và nhật ký ghi lý do; không có đường nào để mô hình dịch hay viết tin.
4. **AC-F43-12** — **Given** gói có hai ngôn ngữ, **When** xuất cảnh báo CAP và báo cáo tình hình, **Then** cảnh báo có một khối thông tin cho mỗi
   ngôn ngữ, mỗi khối ghi mã ngôn ngữ của gói; báo cáo dùng ngôn ngữ của người xuất.
5. **AC-F43-13** — **Given** bản tin nhắn ngắn của một mẫu ở một ngôn ngữ, **When** kiểm mẫu, **Then** độ dài sau khi điền khe dài nhất tính theo
   bảng mã mà ngôn ngữ đó buộc phải dùng và không vượt giới hạn một tin; mẫu vượt bị từ chối khi nạp gói.

---

### User Story 3 — Bảng từ khóa tính mạng và chuẩn hóa theo ngôn ngữ; lược đồ không đổi [GĐ2+] (Ưu tiên story: Cao)

**Vai trò người dùng**: kỹ sư AI; cán bộ trực (thấy sự vụ lên P1)

Trong buổi diễn tập, một tin tiếng Indonesia viết tắt "tlg, ada bayi, air sdh smp atap" đến. Bảng viết tắt của gói mở rộng câu, bảng từ khóa
tính mạng thấy "bayi" (trẻ sơ sinh) và nước tới mái. Sự vụ lên P1 với cùng lý do như một tin tiếng Việt "co em be, nuoc toi mai". Bản trích xuất
có đúng các trường như với tiếng Việt.

**Vì sao ưu tiên này**: sàn P1 là lưới an toàn cuối cùng; nếu nó chỉ hiểu tiếng Việt thì ở nước khác hệ thống bỏ sót đúng người nguy nhất.

**Kiểm thử độc lập (Independent Test)**: chạy bộ ca của gói mô phỏng với mô hình tắt; đếm ca có dấu hiệu tính mạng nhận sàn P1; kiểm mọi đầu ra
qua cùng lược đồ; gửi tin trộn hai ngôn ngữ.

**Kịch bản chấp nhận (Acceptance Scenarios)**:

1. **AC-F43-03** (tiêu chí 3 của danh mục) — **Given** tin kêu cứu bằng ngôn ngữ của gói có cụm từ nguy hiểm tính mạng trong bảng từ khóa của gói, **When**
   xử lý, **Then** sự vụ nhận sàn P1 như với tiếng Việt và `ExtractedRequest` không đổi lược đồ.
2. **AC-F43-14** — **Given** gói có nhiều ngôn ngữ và một tin trộn hai ngôn ngữ, **When** chạy lưới an toàn, **Then** bảng từ khóa tính mạng của mọi
   ngôn ngữ trong gói đều chạy, kết quả hợp nhất vào cùng mã nguy hiểm và nhóm dễ tổn thương, không phụ thuộc ngôn ngữ đã chọn của khóa liên lạc.
3. **AC-F43-15** — **Given** bản phát hành mô hình đang chạy không có lời nhắc cho một ngôn ngữ của gói, **When** tin bằng ngôn ngữ đó đến, **Then**
   bước trích xuất bằng mô hình không chạy cho tin đó; tin đi bằng quy tắc của gói và nhật ký ghi lý do; kích hoạt gói báo thiếu lời nhắc.
4. **AC-F43-16** — **Given** địa chỉ viết theo cây đơn vị hành chính của gói (kể cả tên cũ trong bảng tên cũ của gói), **When** giải địa chỉ,
   **Then** kết quả ghi mã và tên đơn vị cấp cơ sở và cấp một vào đúng các trường vị trí hiện có; không khớp thì hỏi lại người dân, không tự đoán.
5. **AC-F43-17** — **Given** một tin có số điện thoại của nước khác nước của gói, **When** che dữ liệu cá nhân, **Then** số đó vẫn bị che như số trong
   nước; quy tắc che không bao giờ hẹp hơn quy tắc đang chạy ở gói Việt Nam.

---

### User Story 4 — Kích hoạt có điều kiện: đối tác bản địa duyệt, bộ ca qua cổng [GĐ2+] (Ưu tiên story: Cao)

**Vai trò người dùng**: quản trị triển khai ở nước sở tại; đối tác bản địa; kỹ sư AI

Anh Rizal, quản trị triển khai, bấm "Kích hoạt" cho gói Indonesia phiên bản 3. Màn chặn lại và liệt kê: "Thiếu duyệt của đối tác: bảng từ khóa
tính mạng (tiếng Indonesia), 2 mẫu tin; bộ ca tiếng Indonesia chưa qua cổng". Hai tuần sau, bà Dewi của tổ chức đối tác duyệt bảng từ khóa và
mẫu tin; bộ ca 80 tin qua cổng; một quản trị khác duyệt kích hoạt.

**Vì sao ưu tiên này**: một mẫu tin dịch sai ("chờ đội tới" thành "đừng chờ") hay một bảng từ khóa thiếu chữ "pingsan" (bất tỉnh) ở nước khác là
lỗi chết người mà nhóm không tự thấy được vì không đọc ngôn ngữ đó.

**Kiểm thử độc lập (Independent Test)**: thử kích hoạt gói thiếu từng điều kiện một; sửa một ký tự của mẫu đã duyệt rồi kích hoạt lại; người soạn
tự duyệt; chạy gói mô phỏng ở chế độ vận hành.

**Kịch bản chấp nhận (Acceptance Scenarios)**:

1. **AC-F43-04** (tiêu chí 4 của danh mục) — **Given** gói vùng thiếu bảng từ khóa tính mạng hay có mẫu tin chưa được đối tác bản địa duyệt, **When** quản
   trị kích hoạt, **Then** kích hoạt bị chặn và màn hình nêu thành phần còn thiếu.
2. **AC-F43-18** — **Given** bộ ca của một ngôn ngữ của gói, **When** chạy cổng, **Then** cổng đỏ khi một ca có dấu hiệu tính mạng không nhận sàn P1
   bằng bảng từ khóa, khi một đầu ra không qua lược đồ, hay khi một tin gửi người dân nằm ngoài mẫu đã duyệt; kết quả cổng gắn với mã băm của
   gói và không áp cho gói đã sửa.
3. **AC-F43-19** — **Given** một thành phần đã duyệt, **When** sửa nội dung hay người soạn tự duyệt, **Then** thành phần quay về chưa duyệt khi mã băm
   đổi, và lần tự duyệt bị từ chối; duyệt ghi tên người, tên tổ chức, mã băm và thời điểm.
4. **AC-F43-20** — **Given** đủ duyệt và cổng xanh, **When** kích hoạt, **Then** kích hoạt là một hành động đề xuất qua luật chính sách mới, cần một
   quản trị triển khai khác người đề nghị duyệt, bật hai pha (nạp, kiểm, chuyển), và nhật ký ghi mã băm của gói.
5. **AC-F43-21** — **Given** gói mô phỏng hay gói thử, **When** hệ thống khởi động ở chế độ vận hành hay quản trị kích hoạt nó, **Then** bị từ chối;
   gói mô phỏng chỉ chạy ở phòng diễn tập và trình phát lại, mọi màn và mọi tin mang nhãn "mô phỏng".
6. **AC-F43-22** — **Given** đối tác thu hồi duyệt một thành phần đang chạy, **When** thu hồi có hiệu lực, **Then** thành phần đó quay về phiên bản
   đã duyệt trước; mẫu tin không còn bản nào đã duyệt thì không gửi được tự động (chuyển cho người như POL-002); bảng từ khóa tính mạng đang
   chạy không bị gỡ, quản trị và đối tác nhận cảnh báo.

---

### User Story 5 — Luật dữ liệu của nước sở tại chặn trước khi gửi [GĐ2+] (Ưu tiên story: Cao)

**Vai trò người dùng**: quản trị triển khai; cán bộ trực (không cần làm gì); cơ quan kiểm tra

Gói Indonesia mô phỏng khai báo "cấm chuyển dữ liệu ra ngoài nước". Trong một lần phát lại kịch bản tiếng Indonesia, một tin khó làm bước trích xuất muốn chuyển
lên mô hình đám mây đặt ở nước khác. Lời gọi bị chặn trước khi rời máy; bước trích xuất chạy bằng mô hình cục bộ; nhật ký ghi "chặn theo luật dữ liệu của
gói". Báo cáo cuối lần phát lại đếm 17 lần chặn và 0 lần gửi.

**Vì sao ưu tiên này**: chuyển dữ liệu ra nước ngoài trái luật nước sở tại có thể làm dừng cả dự án ở nước đó; chặn sau khi đã gửi là quá muộn.

**Kiểm thử độc lập (Independent Test)**: chạy bộ ca với nhà cung cấp mô hình đám mây được cấu hình và luật "cấm"; chặn mọi kết nối mạng ra ngoài
trong kiểm thử để chứng minh không có gì rời máy; đổi luật sang "cho phép sau khi che" và kiểm chỉ văn bản đã che rời máy.

**Kịch bản chấp nhận (Acceptance Scenarios)**:

1. **AC-F43-05** (tiêu chí 5 của danh mục) — **Given** luật dữ liệu của gói cấm chuyển dữ liệu ra ngoài nước, **When** một bước cần gọi mô hình đám mây đặt
   ở nước khác, **Then** lời gọi bị chặn trước khi gửi, bước đó chạy bằng mô hình cục bộ hoặc quy tắc, và nhật ký
   ghi lý do.
2. **AC-F43-23** — **Given** luật dữ liệu bắt buộc lưu trong nước, **When** hệ thống khởi động ở chế độ vận hành với vùng lưu trữ khai báo khác nước
   của gói hay không khai báo, **Then** khởi động bị từ chối với thông báo nêu quy tắc.
3. **AC-F43-24** — **Given** gói Việt Nam, **When** bước trích xuất cần mô hình đám mây, **Then** hành vi giống hệt hôm nay: chỉ văn bản đã che dữ liệu
   cá nhân được gửi (bất biến AG6), không lời gọi nào bị chặn thêm hay mở thêm.
4. **AC-F43-25** — **Given** cơ sở pháp lý khai báo cho từng mục đích xử lý, **When** người dân mở thông báo về xử lý dữ liệu hay cơ quan kiểm tra
   mở bộ hồ sơ minh bạch của F28, **Then** thông báo hiện bằng ngôn ngữ người dân đã chọn và hồ sơ ghi đúng cơ sở pháp lý, nơi lưu, quy tắc
   chuyển ra ngoài của gói đang chạy.

---

### User Story 6 — Số khẩn cấp và kênh nhắn tin của nước sở tại [GĐ2+] (Ưu tiên story: Trung bình)

**Vai trò người dùng**: người dân; cán bộ trực

Trang gửi yêu cầu của gói Indonesia mô phỏng có nút "Darurat: 112" nhưng nút không bấm gọi được và ghi "mô phỏng". Kênh nhắn tin phổ biến của
gói là một ứng dụng nhắn tin chưa có bộ nối thật; bàn trực nhận tin qua bản giả lập kênh có nhãn "mô phỏng". Ở gói Việt Nam, nút vẫn gọi 112 và
kênh vẫn là Zalo, SMS, web như hôm nay.

**Vì sao ưu tiên này**: một số khẩn cấp sai trên trang người dân là chỉ người gặp nạn gọi vào số không ai nghe.

**Kiểm thử độc lập (Independent Test)**: chạy mọi màn công khai và mọi mẫu tin với gói thử có số khẩn cấp và kênh khác Việt Nam; đếm chỗ còn hiện
112 hay Zalo; bấm nút gọi trong chế độ mô phỏng.

**Kịch bản chấp nhận (Acceptance Scenarios)**:

1. **AC-F43-06** (tiêu chí 6 của danh mục) — **Given** số khẩn cấp và kênh nhắn tin của nước sở tại, **When** hệ thống hiện nút gọi hoặc trả lời người dân,
   **Then** dùng đúng số và kênh của gói đang chạy; kênh chưa có bộ nối thật chạy bản giả lập có nhãn "mô phỏng".
2. **AC-F43-26** — **Given** gói đang chạy ở phòng diễn tập hay gói mô phỏng, **When** trang hiện số khẩn cấp, **Then** số hiện ra nhưng không bấm gọi
   được và mang nhãn "mô phỏng"; ở chế độ vận hành với gói đã kích hoạt, nút gọi đúng số của gói.
3. **AC-F43-27** — **Given** một mẫu tin cho người dân ở bất kỳ ngôn ngữ nào, **When** nạp gói, **Then** mẫu bị từ chối nếu dòng cuối không có nhãn
   tin tự động và số khẩn cấp chính của gói; quy tắc "tin phải có số 112" của F16 trở thành "tin phải có số khẩn cấp chính của gói".

---

### User Story 7 — Thí điểm ngoài Việt Nam với đối tác bản địa [GĐ2+] (Ưu tiên story: Thấp)

**Vai trò người dùng**: đối tác bản địa; quản trị triển khai ở nước sở tại; Vai A của nhóm

GĐ5. Một tổ chức nhân đạo ở nước sở tại đồng ý thí điểm. Họ cung cấp cây đơn vị hành chính có giấy phép rõ, bộ 120 tin có nhãn do nhân viên của
họ gán, và người duyệt mẫu tin. Gói của đối tác thay gói mô phỏng, chạy diễn tập trên bàn với đội của họ, rồi chạy chế độ bóng một mùa trước khi
có người quyết định cho vận hành có giám sát.

**Vì sao ưu tiên này**: đây là đích của F43, nhưng chỉ có thể làm khi có đối tác; mọi phần trước đó phải sẵn để thí điểm không phải viết lại mã.

**Kiểm thử độc lập (Independent Test)**: dựng gói từ dữ liệu của đối tác bằng cùng công cụ; kiểm giấy phép từng tệp dữ liệu; chạy cổng với bộ ca của
đối tác; chạy diễn tập; thu hồi duyệt thử.

**Kịch bản chấp nhận (Acceptance Scenarios)**:

1. **AC-F43-28** — **Given** gói của đối tác, **When** nạp gói, **Then** mỗi tệp dữ liệu (cây đơn vị hành chính, bảng tên, bộ ca) có nguồn và giấy
   phép ghi trong bảng kê; tệp có giấy phép phi thương mại hay không rõ giấy phép bị từ chối ngoài thư mục đánh giá.
2. **AC-F43-29** — **Given** gói của đối tác đã qua duyệt và cổng, **When** thí điểm bắt đầu, **Then** gói chạy ở phòng diễn tập và chế độ bóng trước;
   kích hoạt cho vận hành có giám sát cần thêm chữ ký của người đại diện đối tác (tên, tổ chức) ghi vào nhật ký.

---

### Trường hợp biên (Edge Cases)

- **Tin trộn hai ngôn ngữ**: lưới an toàn chạy bảng từ khóa của mọi ngôn ngữ của gói; trả lời bằng ngôn ngữ đã lưu của khóa liên lạc.
- **Ngôn ngữ không có khoảng trắng giữa các từ** (tiếng Thái, Lào, Khmer, Miến Điện): bảng từ khóa cần bước tách từ của ngôn ngữ đó; gói chỉ kích
  hoạt được khi bước tách từ có trong gói và bộ ca của ngôn ngữ đó qua cổng.
- **Nhiều bảng mã cho cùng một chữ viết, hay chữ đã chuyển sang chữ Latin**: cách chuẩn hóa của ngôn ngữ đưa về một dạng trước khi so bảng từ
  khóa; bộ ca có tin ở mọi dạng đã khai báo.
- **Mẫu thiếu bản của ngôn ngữ người dân đã chọn**: gửi bản ngôn ngữ mặc định đã duyệt, ghi nhật ký; không dịch máy, không bỏ tin.
- **Tọa độ gần biên giới, ngoài lãnh thổ của gói**: từ chối và hỏi lại như hôm nay; sự vụ xuyên biên giới ngoài phạm vi.
- **Nước nhiều múi giờ**: múi giờ theo đơn vị cấp một của sự vụ; báo cáo tình hình ghi múi giờ của người xuất.
- **Đối tác thu hồi duyệt giữa mùa lũ**: thành phần quay về phiên bản đã duyệt trước; bảng từ khóa tính mạng đang chạy không bị gỡ.
- **Gói mô phỏng bị cấu hình cho vận hành**: hệ thống từ chối khởi động, nêu lý do.
- **Vùng đặt máy của nhà cung cấp mô hình không khai báo hay vừa đổi**: coi như ở nước ngoài khi luật của gói cấm chuyển ra ngoài.
- **Số điện thoại nước ngoài trong tin** (người thân ở nước khác): vẫn bị che như số trong nước.
- **Cán bộ đổi ngôn ngữ giao diện giữa ca**: chỉ đổi chữ hiển thị; dữ liệu, mã trạng thái và nhật ký không đổi.
- **Phòng diễn tập (F35)**: chạy được với gói mô phỏng và gói Việt Nam; mọi tin ra đi bản giả lập kênh. Phòng diễn tập là tiến trình riêng
  với kho riêng, chọn gói bằng cấu hình lúc khởi động, không qua kích hoạt. Nó từ chối khởi động khi có cấu hình mô hình đám mây, nên luật
  chuyển dữ liệu của gói mô phỏng được thử bằng trình phát lại và gói thử.
- **Mất mạng (OFFLINE)**: gói nạp từ đĩa, kích hoạt và cổng chạy cục bộ; luật "cấm chuyển ra ngoài" và chế độ OFFLINE cùng dẫn tới mô hình cục bộ.

## Yêu cầu (Requirements) *(bắt buộc)*

### Yêu cầu chức năng (Functional Requirements)

- **FR-001** [GĐ2+]: Hệ thống PHẢI đọc mọi giá trị phụ thuộc nước và ngôn ngữ (danh sách ở mục Clarifications câu thứ nhất) từ gói vùng đang chạy;
  KHÔNG ĐƯỢC còn giá trị nào viết cứng trong mã sau khi tách (AC-F43-01, AC-F43-06, AC-F43-07).
- **FR-002** [GĐ2+]: Gói Việt Nam PHẢI được sinh bằng công cụ từ hằng số hiện có, chạy lại cho cùng mã băm; phát lại S1 trước và sau khi tách
  PHẢI cho cùng chỉ số và cùng từng quyết định (AC-F43-01, AC-F43-07).
- **FR-003** [GĐ2+]: Gói PHẢI có bảng kê với mã gói, phiên bản, loại (vận hành, mô phỏng, thử), ngôn ngữ, và mã băm của từng thành phần; mã băm của
  gói tính từ bảng kê (AC-F43-08).
- **FR-004** [GĐ2+]: Mỗi bản ghi nhật ký quyết định PHẢI ghi mã, phiên bản và mã băm của gói đang chạy lúc ra quyết định (AC-F43-08).
- **FR-005** [GĐ2+]: Kiểm tọa độ của vị trí tin và vị trí đội PHẢI dùng lãnh thổ của gói đang chạy; gói Việt Nam dùng đúng khung đang có
  (AC-F43-09).
- **FR-006** [GĐ2+]: Mọi chuỗi giao diện PHẢI nằm trong tệp chuỗi theo ngôn ngữ; kiểm tự động PHẢI chạy trên mọi màn với một ngôn ngữ thử biến dạng
  và báo mọi chuỗi không biến dạng (AC-F43-02).
- **FR-007** [GĐ2+]: Giờ, ngày và số PHẢI hiện theo múi giờ của đơn vị hành chính của sự vụ và định dạng của ngôn ngữ đang chọn; múi giờ khác
  người xem PHẢI ghi rõ (AC-F43-10).
- **FR-008** [GĐ2+]: Tin cho người dân PHẢI dùng bản mẫu của ngôn ngữ đã lưu theo khóa liên lạc, hay ngôn ngữ mặc định của gói; KHÔNG ĐƯỢC có
  đường dịch máy hay để mô hình viết tin (AC-F43-11).
- **FR-009** [GĐ2+]: Cảnh báo CAP PHẢI có một khối thông tin cho mỗi ngôn ngữ của gói, ghi mã ngôn ngữ; báo cáo tình hình dùng ngôn ngữ của người
  xuất (AC-F43-12).
- **FR-010** [GĐ2+]: Bộ nạp gói PHẢI từ chối bản tin nhắn ngắn vượt giới hạn một tin theo bảng mã mà ngôn ngữ đó buộc phải dùng (AC-F43-13).
- **FR-011** [GĐ2+]: Lưới an toàn PHẢI chạy bảng từ khóa tính mạng của mọi ngôn ngữ trong gói trên mọi tin và hợp nhất vào cùng mã nguy hiểm và
  nhóm dễ tổn thương; lược đồ trích xuất KHÔNG ĐƯỢC đổi theo gói (AC-F43-03, AC-F43-14).
- **FR-012** [GĐ2+]: Khi bản phát hành mô hình không có lời nhắc cho một ngôn ngữ, bước trích xuất bằng mô hình PHẢI bỏ qua tin của ngôn ngữ đó và
  ghi nhật ký; kích hoạt gói PHẢI báo thiếu (AC-F43-15).
- **FR-013** [GĐ2+]: Giải địa chỉ PHẢI dùng cây đơn vị hành chính, bảng tên cũ và mẫu địa chỉ của gói, ghi vào đúng các trường vị trí hiện có;
  không khớp thì hỏi lại (AC-F43-16).
- **FR-014** [GĐ2+]: Quy tắc che số điện thoại PHẢI che số quốc tế của mọi nước, và KHÔNG ĐƯỢC hẹp hơn quy tắc đang chạy ở gói Việt Nam
  (AC-F43-17).
- **FR-015** [GĐ2+]: Kích hoạt cho vận hành PHẢI bị chặn khi thiếu bảng từ khóa tính mạng của một ngôn ngữ, thiếu duyệt của đối tác cho mẫu tin,
  bảng từ khóa, chuỗi cho người dân hay luật dữ liệu, thiếu lời nhắc trong bản phát hành, hay cổng chưa xanh; màn PHẢI nêu từng thành phần còn
  thiếu (AC-F43-04, AC-F43-15).
- **FR-016** [GĐ2+]: Cổng của mỗi ngôn ngữ PHẢI chạy trên bộ khung của F24 với ba ngưỡng cứng (sàn P1 bằng bảng từ khóa, lược đồ, mẫu đã duyệt);
  kết quả gắn với mã băm của gói (AC-F43-18).
- **FR-017** [GĐ2+]: Duyệt PHẢI gắn với mã băm của thành phần, ghi tên người, tên tổ chức và thời điểm; sửa nội dung làm mất duyệt; người soạn
  KHÔNG ĐƯỢC tự duyệt (AC-F43-19).
- **FR-018** [GĐ2+]: Kích hoạt PHẢI là hành động đề xuất qua luật chính sách mới, cần quản trị triển khai khác người đề nghị duyệt, bật hai pha và
  ghi mã băm (AC-F43-20).
- **FR-019** [GĐ2+]: Gói mô phỏng và gói thử KHÔNG ĐƯỢC chạy ở chế độ vận hành; gói mô phỏng chỉ chạy ở phòng diễn tập và trình phát lại, mang nhãn
  "mô phỏng" ở mọi màn và mọi tin (AC-F43-21, AC-F43-26).
- **FR-020** [GĐ2+]: Thu hồi duyệt PHẢI đưa thành phần về phiên bản đã duyệt trước; mẫu tin không còn bản đã duyệt thì chuyển cho người; bảng từ
  khóa tính mạng đang chạy KHÔNG ĐƯỢC bị gỡ (AC-F43-22).
- **FR-021** [GĐ2+]: Mọi lời gọi mô hình đám mây PHẢI qua bước kiểm luật dữ liệu trước khi gửi; luật "cấm" thì chặn, chuyển sang mô hình cục bộ
  hay quy tắc, ghi nhật ký; vùng đặt máy không khai báo coi như nước ngoài (AC-F43-05).
- **FR-022** [GĐ2+]: Luật "bắt buộc lưu trong nước" PHẢI được kiểm khi khởi động ở chế độ vận hành; sai hay không khai báo thì từ chối khởi động
  (AC-F43-23).
- **FR-023** [GĐ2+]: Gói Việt Nam PHẢI giữ đúng quy tắc chuyển dữ liệu đang chạy (văn bản đã che được gửi mô hình đám mây) (AC-F43-24).
- **FR-024** [GĐ2+]: Thông báo về xử lý dữ liệu cho người dân và bộ hồ sơ minh bạch PHẢI lấy cơ sở pháp lý, nơi lưu, quy tắc chuyển ra ngoài từ gói
  đang chạy, theo ngôn ngữ của người đọc (AC-F43-25).
- **FR-025** [GĐ2+]: Nút gọi và tin cho người dân PHẢI dùng số khẩn cấp và kênh của gói; kênh chưa có bộ nối thật chạy bản giả lập có nhãn "mô
  phỏng" (AC-F43-06).
- **FR-026** [GĐ2+]: Ở phòng diễn tập và với gói mô phỏng, số khẩn cấp KHÔNG ĐƯỢC bấm gọi được (AC-F43-26).
- **FR-027** [GĐ2+]: Bộ nạp gói PHẢI từ chối mẫu tin thiếu nhãn tin tự động hay số khẩn cấp chính của gói ở dòng cuối (AC-F43-27).
- **FR-028** [GĐ2+]: Bảng kê PHẢI ghi nguồn và giấy phép của từng tệp dữ liệu; tệp phi thương mại hay không rõ giấy phép bị từ chối ngoài thư mục
  đánh giá (AC-F43-28).
- **FR-029** [GĐ2+]: Thí điểm ngoài Việt Nam PHẢI chạy diễn tập và chế độ bóng trước; kích hoạt vận hành có giám sát cần chữ ký của người đại diện
  đối tác ghi vào nhật ký (AC-F43-29).

### Thực thể chính (Key Entities)

- **Gói vùng (`LocalePack`) (mới)**: mã gói (mã nước), phiên bản, loại (vận hành, mô phỏng, thử), tên, ngôn ngữ (mặc định và các ngôn ngữ khác),
  danh sách thành phần kèm mã băm, mã băm của gói, nguồn và giấy phép của từng tệp dữ liệu, thời điểm dựng.
- **Thành phần của gói (`LocaleComponent`) (mới)**: loại (chuỗi giao diện, mẫu tin, mẫu đồng hành, cách chuẩn hóa, bảng viết tắt, bảng từ khóa
  trích xuất, bảng từ khóa tính mạng, bảng từ gộp trùng, mẫu địa chỉ, cây đơn vị hành chính, bảng tên cũ, lãnh thổ, quy tắc số điện thoại, số khẩn cấp, kênh, múi
  giờ, định dạng, luật dữ liệu, chuỗi báo cáo), ngôn ngữ (nếu có), đường tệp, mã băm, có cần đối tác duyệt không.
- **Luật dữ liệu của gói (`DataRules`) (mới)**: quy tắc chuyển ra ngoài nước (cấm, cho phép sau khi che, cho phép), lưu trong nước bắt buộc hay không,
  cơ sở pháp lý theo mục đích, người duyệt nội dung pháp lý.
- **Duyệt của đối tác (`PartnerApproval`) (mới)**: mã thành phần, mã băm, người duyệt, tổ chức, thời điểm, trạng thái (còn hiệu lực, đã thu hồi), lý do
  thu hồi.
- **Kết quả cổng của ngôn ngữ (`LocaleGateResult`) (mới)**: mã băm của gói, ngôn ngữ, số ca, kết quả ba ngưỡng cứng, đường tệp kết quả, thời điểm.
- **Kích hoạt gói (`LocaleActivation`) (mới)**: mã băm của gói, người đề nghị, người duyệt, chữ ký của đối tác (thí điểm), chế độ (bóng, vận hành;
  phòng diễn tập không dùng kích hoạt), thời điểm bật, phiên bản trước.
- **Ngôn ngữ của khóa liên lạc (`ContactLanguage`) (mới)**: khóa liên lạc (đã băm), mã ngôn ngữ, nguồn (người dân chọn ở trang, ở bot của kênh, cán
  bộ ghi), thời điểm.
- **Quyết định chuyển dữ liệu (`TransferDecision`) (mới)**: bước, nhà cung cấp, vùng đặt máy khai báo, quy tắc của gói, kết quả (cho gửi, chặn), mã
  bản ghi nhật ký.

## Hợp đồng dữ liệu vào/ra

| Hướng | Hợp đồng | Trường dùng | Kiểm tra ngữ nghĩa |
|---|---|---|---|
| Vào | `RawMessage` (của F05) | văn bản, kênh, khóa liên lạc, giờ nhận | Kênh phải nằm trong danh sách kênh của gói; ngôn ngữ của khóa liên lạc đọc từ `ContactLanguage` (mới) |
| Vào | Gói vùng (mới) | bảng kê và thành phần | Bộ nạp kiểm mã băm, lược đồ từng thành phần, độ dài tin nhắn ngắn, dòng cuối của mẫu, giấy phép |
| Ra | `ExtractedRequest` (của F07) | không đổi | Cùng lược đồ ở mọi gói; lưới an toàn hợp nhất vào cùng mã |
| Ra | `Location` (của F01) | mã và tên đơn vị cấp cơ sở, cấp một, tọa độ | Tọa độ trong lãnh thổ của gói; tên cũ ghi như hôm nay |
| Ra | `CitizenMessage` (của F16) | mã mẫu, phiên bản, ngôn ngữ (mới), nội dung | Mẫu đã duyệt của đúng ngôn ngữ hay ngôn ngữ mặc định; dòng cuối có nhãn tin tự động và số khẩn cấp của gói |
| Ra | `CAPAlert` (của F17) | khối thông tin theo ngôn ngữ | Một khối cho mỗi ngôn ngữ, mã ngôn ngữ của gói |
| Ra | `ProposedAction` | kích hoạt gói (mới), thu hồi duyệt (mới) | Qua luật chính sách mới (số do chủ F18 cấp) |
| Ra | `DecisionLogEntry` (của F02) | mã, phiên bản, mã băm của gói (mới); `LOCALE:*`, `DATA:*` (mới) | Không bản ghi nào chứa văn bản tin hay số liên lạc |
| Ra | `LocalePack`, `LocaleComponent`, `DataRules`, `PartnerApproval`, `LocaleGateResult`, `LocaleActivation`, `ContactLanguage`, `TransferDecision` (mới) | như mục Thực thể chính | Validator ở data-model.md |

## Trạng thái nghiệp vụ chạm tới

F43 không thêm trạng thái sự vụ và không đổi bảng chuyển của F01. Gói vùng, thành phần, duyệt và kích hoạt có vòng đời riêng (xem
data-model.md). Mã trạng thái nghiệp vụ (ví dụ `DE_XUAT`, `DA_DUYET`) giữ nguyên ở mọi gói; chỉ chữ hiển thị đổi theo ngôn ngữ.

## Bất biến liên quan

| Mã | Cách F43 giữ | Kịch bản kiểm |
|---|---|---|
| AG1 | Mọi thành phần của gói qua lược đồ và validator khi nạp; bộ nạp từ chối gói hỏng, không chạy nửa gói | AC-F43-07, AC-F43-13, AC-F43-27 |
| AG2 | Lưới an toàn của mọi ngôn ngữ hợp nhất vào cùng mã; sàn P1 và công thức xếp mức không thuộc gói | AC-F43-03, AC-F43-14 |
| AG3 | Tin cho người dân là mẫu đã duyệt của đúng ngôn ngữ; không dịch máy; kích hoạt qua luật chính sách và người duyệt | AC-F43-11, AC-F43-20, AC-F43-27 |
| AG6 | Luật dữ liệu của gói chặn trước khi gửi; quy tắc che số không bao giờ hẹp hơn gói Việt Nam; gói Việt Nam giữ đúng quy tắc hiện có | AC-F43-05, AC-F43-17, AC-F43-24 |
| AG7 | Gói nạp từ đĩa; kích hoạt và cổng chạy không mạng; gói mô phỏng mang nhãn "mô phỏng" ở mọi màn và mọi tin | AC-F43-21, AC-F43-26 |
| AG8 | Ngưỡng là `[Mục tiêu]`; cổng báo số ca và kết quả từng ngưỡng, số chưa đo ghi "chưa đo" | AC-F43-18 |

## Vai trò của LLM

- **LLM làm gì**: F43 không thêm việc nào cho mô hình ngôn ngữ ở thời gian chạy. Bước trích xuất của F07 dùng lời nhắc theo ngôn ngữ lấy từ bản
  phát hành của F37.
- **LLM KHÔNG làm gì**: không dịch chuỗi giao diện hay mẫu tin, không đoán ngôn ngữ của người dân, không sinh bảng từ khóa đang chạy, không quyết
  kích hoạt. Bản nháp của chuỗi và bảng có thể được soạn với công cụ hỗ trợ, nhưng chỉ chạy được sau khi đối tác bản địa duyệt.
- **Khi LLM lỗi hoặc chậm**: không ảnh hưởng tới F43; luật dữ liệu chặn lời gọi ra ngoài nước trước khi mô hình đám mây được gọi; thiếu lời nhắc của
  một ngôn ngữ thì tin của ngôn ngữ đó chạy bằng quy tắc của gói.

## Hành động có hậu quả và người phê duyệt

| Hành động | Ai đề xuất | Ai phê duyệt | Luật chính sách | Ghi nhật ký |
|---|---|---|---|---|
| Kích hoạt một phiên bản gói (bóng, vận hành) | `quan_tri_trien_khai` (mới) | `quan_tri_trien_khai` khác người đề nghị; thí điểm thêm chữ ký của đối tác | Luật kích hoạt gói vùng (mới) | `LOCALE:ACTIVATED` |
| Quay về phiên bản gói trước | `quan_tri_trien_khai` | Không cần (về bản đã kích hoạt trước) | Luật kích hoạt gói vùng (mới) | `LOCALE:ROLLED_BACK` |
| Duyệt một thành phần | người soạn nộp | `doi_tac_ban_dia` (mới), khác người soạn | — | `LOCALE:COMPONENT_APPROVED` |
| Thu hồi duyệt một thành phần | `doi_tac_ban_dia` | — | Luật kích hoạt gói vùng (mới) | `LOCALE:APPROVAL_REVOKED` |
| Chặn một lời gọi mô hình ra nước ngoài | hệ thống | Không cần (theo luật dữ liệu đã duyệt) | Luật chuyển dữ liệu (mới) | `DATA:TRANSFER_BLOCKED` |
| Ghi ngôn ngữ của khóa liên lạc | người dân (chọn) hay `truc_xa` | — | — | `LOCALE:CONTACT_LANGUAGE` |

## Hành vi theo chế độ vận hành

| Chế độ | Hành vi |
|---|---|
| ONLINE | Mọi chức năng; mô hình đám mây chỉ được gọi khi luật dữ liệu của gói cho phép. |
| DEGRADED | Như ONLINE; khi mô hình đám mây bị chặn theo luật hay lỗi, bước trích xuất dùng mô hình cục bộ hay quy tắc của gói. |
| OFFLINE | Gói nạp từ đĩa; kích hoạt, duyệt đã ghi, cổng và lưới an toàn chạy cục bộ; không lời gọi nào ra ngoài. |

## Dữ liệu cá nhân

| Trường | Có phải dữ liệu cá nhân? | Lưu ở đâu | Ai được xem | Gửi ra nước ngoài? |
|---|---|---|---|---|
| Ngôn ngữ của khóa liên lạc | Có thể (gợi ý dân tộc, nguồn gốc) | Kho `ContactLanguage`, khóa liên lạc đã băm | Hệ thống gửi tin; `truc_xa` thấy ngôn ngữ trên sự vụ | Không |
| Tên người duyệt và tổ chức đối tác | Có (người duyệt) | Kho duyệt, nhật ký | `quan_tri_trien_khai`, cơ quan kiểm tra | Không |
| Văn bản tin bằng ngôn ngữ khác | Có thể (như mọi tin) | Kho tin của cổng | Như mọi tin | Theo luật dữ liệu của gói; gói Việt Nam như hôm nay |
| Bộ ca đánh giá của đối tác | Không (tổng hợp hay đã ẩn danh, do đối tác xác nhận) | `eval/` theo ngôn ngữ | Nhóm, đối tác | Không |

## Tiêu chí thành công (Success Criteria) *(bắt buộc)*

### Kết quả đo được (Measurable Outcomes)

- **SC-001**: 0 quyết định khác nhau khi phát lại S1 trước và sau khi tách gói Việt Nam [Mục tiêu].
- **SC-002**: 0 chuỗi giao diện nằm ngoài tệp chuỗi khi duyệt mọi màn với ngôn ngữ thử biến dạng [Mục tiêu].
- **SC-003**: 100% ca có dấu hiệu tính mạng trong bộ ca của mỗi ngôn ngữ nhận sàn P1 bằng bảng từ khóa, khi mô hình tắt [Mục tiêu].
- **SC-004**: 0 lời gọi mô hình rời máy khi luật dữ liệu của gói cấm chuyển ra ngoài nước, trên bộ kiểm thử có chặn mạng [Mục tiêu].
- **SC-005**: 0 lần kích hoạt vận hành một gói thiếu duyệt, thiếu cổng xanh, hay là gói mô phỏng hay gói thử [Mục tiêu].
- **SC-006**: 0 số khẩn cấp, kênh, múi giờ hay định dạng còn viết cứng, kiểm bằng gói thử khác Việt Nam ở mọi giá trị [Mục tiêu].
- **SC-007**: Thời gian xử lý một tin p95 tăng không quá 5% sau khi tách gói Việt Nam [Mục tiêu].
- **SC-008**: Một thí điểm ngoài Việt Nam chạy ít nhất một buổi diễn tập với gói và bộ ca của đối tác, đo kèm cỡ mẫu [Mục tiêu].

## Phụ thuộc

- F06 — Chuẩn hóa tiếng Việt: cách bỏ dấu và bảng teencode thành thành phần của gói Việt Nam (PR #20).
- F07 — Trích xuất có kiểu: bảng từ khóa trích xuất và tính mạng thành thành phần theo ngôn ngữ; lưới an toàn chạy mọi bảng (PR #20).
- F09 — Gộp trùng minh bạch: bảng từ của khóa hộ (danh xưng, mốc, tên thôn) thành thành phần theo ngôn ngữ (PR #20).
- F08 — Vị trí cũ sang mới: cây đơn vị hành chính, bảng tên cũ, mẫu địa chỉ thành thành phần (PR #20).
- F16 — Phản hồi người dân: bộ mẫu tin có phiên bản thành mẫu theo ngôn ngữ; quy tắc số khẩn cấp ở dòng cuối (PR #24).
- F17 — Báo cáo và CAP: khối thông tin theo ngôn ngữ, chuỗi báo cáo (PR #9).
- F24 — Đánh giá: bộ khung và cổng chạy bộ ca của từng ngôn ngữ (PR #20).
- F41 — Hệ thiết kế: chữ không viết cứng trong token; độ dài chuỗi của ngôn ngữ khác (PR #33).
- F01 — Lõi miền: kiểm lãnh thổ của `Location` và `Team`, ngôn ngữ của `CitizenMessage` (PR #17); F02 — Nhật ký quyết định: mã gói trên mọi bản
  ghi, `LOCALE:*`, `DATA:*` (PR #18); F18 — Lá chắn chính sách: luật kích hoạt gói vùng, luật chuyển dữ liệu (PR #19).
- F05 — Cổng tiếp nhận: kênh theo gói, ngôn ngữ chọn ở điểm vào (PR #23); F26 — vai `quan_tri_trien_khai`, `doi_tac_ban_dia` (mới) (PR #11).
- F12 — Bàn trực, F28 — hồ sơ minh bạch và đánh giá tác động theo luật của gói (PR #20); F35 — phòng diễn tập chạy gói mô phỏng (PR #39); F36 —
  CAP ký số nhiều khối ngôn ngữ (PR #44); F37 — lời nhắc theo ngôn ngữ trong bản phát hành (PR #51); F42 — mẫu đồng hành theo ngôn ngữ (PR #52).
- Spec do người khác giữ (chỉ tham chiếu, không đặc tả lại ở đây; theo #2): F01, F02, F18 — PR #17, #18, #19 (Minh Ngô); F17 — PR #9 (Minh Ngô);
  F26 — PR #11 (Hiếu Ngô).

## Ngoài phạm vi

- Dịch máy chuỗi, mẫu tin hay tin của người dân ở thời gian chạy: không làm.
- Đoán ngôn ngữ của người dân bằng mô hình: không làm.
- Sự vụ xuyên biên giới, điều phối giữa hai nước: không làm.
- Đổi lược đồ trích xuất, máy trạng thái, công thức xếp mức hay sàn P1 theo nước: không làm.
- Tư vấn pháp lý về luật dữ liệu của nước sở tại: không làm; gói chỉ mô tả luật đã được đối tác pháp lý duyệt.
- Bộ nối thật cho kênh nhắn tin của nước khác: chỉ ở thí điểm GĐ5 với đối tác; trước đó là bản giả lập.
- Giọng nói và ảnh theo ngôn ngữ khác: thuộc F20, F21 khi có đối tác.

## Giả định (Assumptions)

- Đợt 1 làm sau Chung kết, ngoài mùa lũ, khi bộ hồi quy của F24 và phát lại S1 đã ổn định.
- Gói Indonesia mô phỏng do nhóm soạn từ dữ liệu tổng hợp, không thay cho duyệt của người bản ngữ (câu hỏi Q1, Q2 của research.md).
- Thí điểm ngoài Việt Nam chỉ bắt đầu khi có đối tác ở nước sở tại (`docs/tong-the/07-cau-hoi-mo.md`) và có tư vấn pháp lý về luật dữ liệu của
  nước đó.
- Một bản triển khai phục vụ một nước; không có bản triển khai dùng chung cho nhiều nước.
- Tên sản phẩm đổi theo PR sửa hiến pháp; F43 không tự đổi.

## Hiện trạng (đối chiếu mã ngày 10/12/2026, commit 8f7b37a)

| AC-ID | Trạng thái | Bằng chứng (tệp:dòng, tên kiểm thử) | Việc còn lại |
|---|---|---|---|
| AC-F43-01 | Chưa | Mọi giá trị phụ thuộc nước viết cứng trong mã: bảng từ khóa `backend/src/cuunan/extraction/rules.py:22,97,168-174`, bảng teencode `backend/src/cuunan/nlp/normalize.py:19-50`, bảng từ của gộp trùng `backend/src/cuunan/fusion/dedup.py:30-47`; đã có phát lại S1 có chỉ số `backend/tests/test_replay.py::test_s1_scenario_safety_bar` | T021, T024, T026, T027, T031, T035 |
| AC-F43-02 | Chưa | Chuỗi giao diện viết thẳng trong thành phần và trong `web/src/lib/vocab.ts`; trang đặt cứng ngôn ngữ `web/src/app/layout.tsx:23` | T036, T043, T044, T045, T046, T047, T048, T049 |
| AC-F43-03 | Một phần | Sàn P1 chạy trên mã nguy hiểm, không phụ thuộc ngôn ngữ `backend/src/cuunan/triage/scoring.py:75,192-202`; bảng từ khóa chỉ có tiếng Việt `backend/src/cuunan/extraction/rules.py:22,97,248` | T015, T062, T067, T068 |
| AC-F43-04 | Chưa | — | T072, T081, T082, T090 |
| AC-F43-05 | Chưa | Đã có che số trước khi gọi mô hình `backend/src/cuunan/nlp/normalize.py:131`; chưa có kiểm luật dữ liệu theo nước; nhà cung cấp đám mây cấu hình ở `backend/src/cuunan/config.py:46-50` | T097, T101, T102, T103 |
| AC-F43-06 | Chưa | Số 112 viết cứng `backend/src/cuunan/comms/templates.py:14`, `web/src/app/(public)/layout.tsx:12-15`; danh sách kênh cố định `backend/src/cuunan/domain/enums.py:8-14` | T108, T112, T113 |
| AC-F43-07 | Chưa | Quy tắc số điện thoại Việt Nam `backend/src/cuunan/nlp/normalize.py:14`; mẫu tin `backend/src/cuunan/comms/templates.py:16-23` | T020, T024, T025 |
| AC-F43-08 | Chưa | Bản ghi nhật ký có phiên bản bộ quy tắc và mô hình, chưa có mã gói `backend/src/cuunan/ledger/ledger.py:61-82` | T010, T016, T022, T032 |
| AC-F43-09 | Một phần | Khung tọa độ Việt Nam cố định `backend/src/cuunan/domain/models.py:36-48`, dùng cho vị trí tin và đội `backend/src/cuunan/domain/models.py:96,246` | T023, T030 |
| AC-F43-10 | Chưa | Múi giờ và định dạng Việt Nam cố định `web/src/lib/format.ts:2-13,74` | T037, T050 |
| AC-F43-11 | Chưa | Tin cho người dân chỉ có một trường tiếng Việt `backend/src/cuunan/domain/models.py:291` | T038, T052, T053, T054, T056 |
| AC-F43-12 | Chưa | Cảnh báo CAP có một khối ngôn ngữ tiếng Việt `backend/src/cuunan/reports/cap.py:67`; chuỗi báo cáo tiếng Việt `backend/src/cuunan/reports/sitrep.py:54-65` | T039, T058, T059 |
| AC-F43-13 | Chưa | — | T040, T055 |
| AC-F43-14 | Chưa | — | T063, T068 |
| AC-F43-15 | Chưa | Lời nhắc trích xuất một ngôn ngữ `backend/src/cuunan/extraction/llm.py:21-23` | T064, T069 |
| AC-F43-16 | Một phần | Bộ giải địa chỉ Việt Nam với bảng tên cũ `backend/src/cuunan/geo/admin.py:103-116,357`; mẫu thôn xóm `backend/src/cuunan/geo/locate.py:18-19`; tỉnh hoạt động trong cấu hình `backend/src/cuunan/config.py:55-58` | T029, T065, T070 |
| AC-F43-17 | Một phần | Cập nhật 24/12 (Claude, Minh chưa rà): gói Việt Nam đã che số nước ngoài có "+" hay "00" ở cổng tiếp nhận, nhật ký, POL-003 và POL-007 (`foreign_phones` ở `backend/src/cuunan/nlp/normalize.py`), kiểm bằng `backend/tests/locale/test_phones.py::test_foreign_number_redacted`. Còn thiếu: `find_phones` theo gói nước, bộ `phonenumbers` | T066, T071 |
| AC-F43-18 | Chưa | Bộ ca đánh giá một ngôn ngữ `eval/cases/tiep-nhan.yaml` | T073, T085, T086, T087 |
| AC-F43-19 | Chưa | — | T074, T080 |
| AC-F43-20 | Chưa | — | T075, T082, T083 |
| AC-F43-21 | Chưa | — | T013, T076, T083, T096 |
| AC-F43-22 | Chưa | — | T077, T084 |
| AC-F43-23 | Chưa | — | T098, T104 |
| AC-F43-24 | Một phần | Văn bản đã che là thứ duy nhất gửi mô hình đám mây (bất biến AG6) `backend/src/cuunan/nlp/normalize.py:131`; chưa có kiểm thử đối chiếu sau khi tách | T099, T102, T103 |
| AC-F43-25 | Chưa | — | T100, T105, T106, T107 |
| AC-F43-26 | Chưa | Nút gọi 112 luôn bấm được `web/src/app/(public)/layout.tsx:12` | T096, T109, T114 |
| AC-F43-27 | Chưa | Mọi mẫu có dòng tin tự động và số 112 cố định `backend/src/cuunan/comms/templates.py:14,40` | T053, T110, T112 |
| AC-F43-28 | Chưa | Bộ kiểm giấy phép chỉ quét phụ thuộc phần mềm `tools/check_licenses.py` | T117, T119 |
| AC-F43-29 | Chưa | — | T118, T120, T124, T125 |
