# F41 — Hệ thiết kế và tệp DESIGN.md

<!--
  Spec của F41 theo mẫu dự án (.specify/templates/overrides/spec-template.md).
  Quy ước: docs/FEATURES.md mục 5. Tự kiểm: python tools/check_specs.py --strict specs/041-design-system
  Spec không chứa tên công nghệ; công nghệ và đường dẫn mã nằm ở plan.md (trừ mục "Hiện trạng").
-->

**Mã tính năng**: F41
**Mô-đun**: M3 (Bàn điều hành đa cấp; dùng chung cho mọi màn hình)
**Giai đoạn**: GĐ1 (User Story 8 ở GĐ2+)
**Cỡ**: M
**Vai phụ trách**: Vai D (token, chủ đề, thành phần dùng chung, atlas); phối hợp Vai E (kiểm tự động: tương phản, mù màu, ảnh chụp ba khung, chặn mạng; script dựng atlas), Vai A (duyệt câu chữ trên thành phần dùng chung)
**Nhánh spec**: `spec/F41-design-system`
**Thư mục**: `specs/041-design-system/`
**Ngày tạo**: 2026-12-10
**Trạng thái**: Nháp
**Chủ spec**: Tiến (theo #2); Tiến chủ trì hướng hình thức
**Người duyệt**: Hiếu Ngô duyệt chính (theo `06-phan-cong.md` và bình luận của Tiến ở #2); Minh duyệt phần chạm F02, F14, F17, F18
**Đầu vào**: `docs/FEATURES.md` mục 3 (F41); hiến pháp `.specify/memory/constitution.md` (nguyên tắc VII, XII); `docs/tong-the/03-giao-dien.md` (nguyên tắc chung, danh sách màn S01–S21, mục 5 bản đồ, mục 6 thuật ngữ); mục "Luật nền" của `DESIGN.md` (các luật thiết kế của Tiến, chép vào kho ở T086); Quyết định 18/2021/QĐ-TTg Điều 4 (màu cấp độ rủi ro thiên tai); spec F38 (PR #25) cho trạng thái hộ; spec F40 (PR #30) cho sa bàn; spec F12, F13, F14 (PR #20) cho bàn trực

## Tóm tắt

Bàn trực đang có một bộ màu sáng "sổ trực ban" viết trong mã, nhưng chưa có một nơi duy nhất nói **hình thức của sản phẩm là
gì**: màu bản đồ viết riêng một chỗ, nhãn trung thực mỗi màn tự làm, chưa có chủ đề tối, và ca P1 trên bản đồ chỉ khác ca P2
bằng sắc đỏ với sắc cam. F41 lập **hệ thiết kế** của sản phẩm:

- **Một nguồn duy nhất**: tệp `DESIGN.md` mô tả mọi token (màu, chữ, khoảng cách, bo góc, bóng, chuyển động) và lý do; một tệp
  token gốc sinh ra màu cho giao diện lẫn bản đồ. Bộ kiểm tự động bắt màu viết thẳng, khoảng cách ngoài thang, và lệch giữa tài
  liệu với mã.
- **Màu mang nghĩa, không chỉ là màu**: thang mức ưu tiên P1, P2, P3, "Chờ người duyệt" tách khỏi thang cấp độ rủi ro thiên tai
  theo Quyết định 18/2021; mỗi mức có hình dạng và chữ riêng, nên người mù màu đỏ–lục hay màn in đen trắng vẫn nhận ra ca P1.
- **Hai chủ đề và bản in**: chủ đề tối **"phòng trực đêm"** là mặc định của bàn trực (ca trực đêm, giảm chói); chủ đề sáng giữ
  bộ "sổ trực ban" đang có; trang công khai theo thiết lập của máy người dân; bản in luôn nền trắng chữ mực.
- **Thành phần dùng chung cho sự trung thực**: nhãn nguồn `live`/`cached`/`rules`, nhãn chế độ, nhãn "mô phỏng", nhãn "mục
  tiêu", hộp xác nhận hành động có hậu quả, bốn trạng thái của danh sách, ghim bản đồ, thẻ bằng chứng.
- **Màn atlas cả nước** (S21): bản đồ 34 tỉnh vẽ bằng nét mực, có Hoàng Sa và Trường Sa, dùng làm màn tổng quan và bìa thuyết
  trình.

F41 học **cách làm** của dự án Folio do chính Tiến thiết kế (DESIGN.md là nguồn duy nhất, mục "Chưa chốt" do Tiến quyết, thang
màu cấp độ rủi ro đã kiểm mù màu, luật chuyển động, atlas vẽ bằng dữ liệu) nhưng có **bản sắc riêng** và không chép mã từ kho
Folio. Hướng hình thức cụ thể (màu nhấn, phông tiêu đề, cách vẽ mặt nước) do Tiến chốt sau vòng khám phá; spec này chỉ chốt các
ràng buộc đo được.

## Clarifications

### Phiên 2026-12-10

- H: Ai chốt hướng hình thức cụ thể (màu nhấn, phông tiêu đề, họa tiết, cách vẽ nước), và khi nào? → Đ: Tiến chốt, sau một vòng
  khám phá 2–3 hướng dựng trên màn thật của bàn trực (không phải ảnh minh họa rời). Kết quả ghi vào mục "Hướng đã chốt" của
  `DESIGN.md` kèm ngày. Mọi lựa chọn chưa chốt nằm ở mục "Chưa chốt"; người khác và trợ lý AI không tự chọn thay. Spec này chỉ
  đặt ràng buộc đo được (tương phản, phân biệt màu, ngoại tuyến, chuyển động, chữ tiếng Việt).
- H: Chủ đề mặc định là gì? → Đ: Bàn trực và mọi màn nội bộ mặc định **tối** khi người dùng chưa tự chọn, không theo hệ điều
  hành: ca trực đêm trong phòng tối, màn hình sáng gây chói và mỏi mắt. Trang công khai cho người dân (S01–S03) **theo thiết lập
  sáng/tối của máy**, mặc định sáng nếu máy không nói gì, vì người dân thường dùng điện thoại ngoài trời. Bản in luôn sáng.
- H: Bộ màu sáng "sổ trực ban" đang có trong mã thì sao? → Đ: Giữ làm chủ đề sáng; F41 ghi nó vào `DESIGN.md`, kiểm lại tương
  phản, rồi thêm chủ đề tối có giá trị riêng (không đảo màu).
- H: Thang cấp độ rủi ro theo Quyết định 18/2021 có cấp 4 màu đỏ, trùng họ với P1. Tách thế nào? → Đ: Tách bằng **hai cách cùng
  lúc**: (1) hình thức khác nhau: mức ưu tiên chỉ xuất hiện trên ghim, nhãn và dòng sự vụ, luôn kèm hình dạng và chữ; cấp độ rủi
  ro chỉ là màu tô vùng, luôn kèm số cấp; (2) khoảng cách màu: mọi cặp màu ưu tiên–màu cấp độ cách nhau ít nhất 15 đơn vị theo
  thước đo khác biệt màu CIEDE2000, ở cả mắt thường lẫn mô phỏng mù màu đỏ–lục `[Mục tiêu]`.
- H: Học Folio tới đâu? → Đ: Học cách làm và tinh thần "mỗi màn một vật thật làm chủ đề trang trí"; không chép mã, tệp token
  hay tài sản trang trí từ kho Folio; màu của thang cấp độ rủi ro chọn theo tên màu của Quyết định 18/2021 và kiểm lại trên nền
  của sản phẩm này. Bản sắc riêng: Folio là "sổ ghi chép thực địa" cho người ủng hộ; sản phẩm này là công cụ làm việc của phòng
  trực, ưu tiên mật độ thông tin và tốc độ đọc.
- H: Vì sao cấm hộp gợi ý mặc định của trình duyệt? → Đ: Theo mục "Luật nền" của `DESIGN.md` (luật thiết kế của Tiến, chép vào kho ở T086): hộp đó không
  theo chủ đề, không mở được bằng bàn phím, không hiện trên màn cảm ứng và hiện chậm. Gợi ý dùng thành phần gợi ý riêng; mô tả
  cho trình đọc màn hình dùng nhãn trợ năng.
- H: Atlas có thay bản đồ tác chiến không? → Đ: Không. Atlas là màn tổng quan cả nước và bìa thuyết trình; bàn trực vẫn dùng bản
  đồ tác chiến zoom tới thôn xóm. Hai bản đồ dùng chung token màu.

### Phiên 2026-12-11

- H: Ngưỡng khác biệt màu 15 giữ thế nào cho cặp P1–P2, khi bộ màu sáng đang có chỉ cách nhau khoảng 13 ở mô phỏng thiếu sắc tố lục?
  → Đ: Cặp P1–P2 dùng ≥ 10 `[Mục tiêu]` và phân biệt thêm bằng hình dạng và chữ (AC-F41-10); mọi cặp ưu tiên–cấp độ rủi ro khác, và
  P1 với "Chờ người duyệt", P3, giữ ≥ 15 `[Mục tiêu]`. Bộ màu sáng giữ nguyên; T013 đo lại bằng culori, cặp nào trượt thì ghi một mục
  `H-NN` trong `DESIGN.md` thay vì tự đổi màu. (Tiến, chủ spec, 11/12)

## Kịch bản người dùng và kiểm thử (User Scenarios & Testing) *(bắt buộc)*

Story 1–7 ở GĐ1 (Chung kết 08/01/2027). Story 8 ở GĐ2+. Ngày 12/12 không có phần nào của F41 (bàn trực GĐ0 dùng bộ màu sáng
đang có).

### User Story 1 — Một nguồn duy nhất cho hình thức, có kiểm tự động [GĐ1] (Ưu tiên story: Cao)

**Vai trò người dùng**: nhóm phát triển frontend; Tiến (chủ trì thiết kế)

Hiếu Nguyễn cần thêm màu cho trạng thái "đội đang tới" trên thẻ nhiệm vụ. Thay vì gõ một mã màu mới, Hiếu mở `DESIGN.md`, thấy
token trạng thái đã có, dùng nó. Hôm sau Tiến chỉnh màu nhấn trong tệp token gốc: nút chính trên bàn trực và đường viền ca đã
giao trên bản đồ cùng đổi sau một lần dựng. Một PR khác lỡ viết thẳng mã màu vào thành phần: CI báo đỏ, chỉ đúng dòng.

**Vì sao ưu tiên này**: năm người cùng viết giao diện; không có nguồn duy nhất thì sau hai tuần mỗi màn một kiểu, và màu P1 trên
bản đồ lệch màu P1 trong hàng đợi.

**Kiểm thử độc lập (Independent Test)**: đổi một giá trị trong tệp token gốc, dựng lại, so màu của nút chính và đường viền trên
bản đồ; thêm một mã màu viết thẳng vào một thành phần và chạy bộ kiểm.

**Kịch bản chấp nhận (Acceptance Scenarios)**:

1. **AC-F41-06** — **Given** tệp token gốc, **When** dựng giao diện, **Then** biến màu của cả hai chủ đề cho giao diện và hằng
   màu cho bản đồ đều sinh từ tệp đó, và đổi một giá trị trong tệp gốc làm giao diện lẫn bản đồ đổi theo sau một lần dựng.
2. **AC-F41-07** — **Given** mã giao diện, **When** chạy bộ kiểm hình thức, **Then** có 0 giá trị màu viết thẳng ngoài tệp token
   (trừ danh sách ngoại lệ có lý do ghi trong `DESIGN.md`), 0 khoảng cách viết dạng giá trị tùy ý ngoài thang 4, 8, 12, 16,
   24, 32 điểm ảnh (các bậc chuẩn 0,5, 1,5, 2,5 của khung giao diện được phép; chỉ giá trị tùy ý bị bắt), và 0 cỡ chữ, bo góc hay độ dày viền viết dạng giá trị tùy ý ngoài thang; mỗi vi phạm được báo kèm tệp và
   dòng.
3. **AC-F41-08** — **Given** `DESIGN.md` và tệp token, **When** chạy bộ kiểm đồng bộ, **Then** mọi token trong tệp có mục trong
   `DESIGN.md` (giá trị ở từng chủ đề, tỉ lệ tương phản với nền, chỗ dùng) và mọi token trong `DESIGN.md` có trong tệp; lệch thì
   CI đỏ.
4. **AC-F41-09** — **Given** `DESIGN.md`, **When** đọc mục "Hướng đã chốt", **Then** mỗi lựa chọn hình thức ghi người chốt và
   ngày; lựa chọn chưa chốt chỉ nằm ở mục "Chưa chốt" kèm người quyết, và không token nào trỏ tới một mục chưa chốt.

---

### User Story 2 — Màu mang nghĩa: mức ưu tiên, cấp độ rủi ro, trạng thái hộ [GĐ1] (Ưu tiên story: Cao)

**Vai trò người dùng**: cán bộ trực, người chỉ huy (kể cả người mù màu đỏ–lục)

Anh Toàn trực đêm bị mù màu đỏ–lục. Trên bản đồ tác chiến, vùng cấp độ rủi ro 4 tô đỏ, và giữa vùng đó có ba ghim: một P1, hai
P2. Anh vẫn nhận ra ngay ca P1 vì ghim P1 có hình dạng riêng và chữ "P1", còn vùng rủi ro mang số cấp "4". Ở hàng rà soát, hộ
"chưa rõ" không bao giờ mang màu xanh của "an toàn".

**Vì sao ưu tiên này**: khoảng 8% nam giới mù màu đỏ–lục; một ca P1 bị đọc nhầm là P2 có thể là một người không được cứu.

**Kiểm thử độc lập (Independent Test)**: kiểm khác biệt màu của mọi cặp màu ưu tiên–cấp độ ở mắt thường và hai mô phỏng mù màu;
chụp bản đồ và hàng đợi ở thang xám; đối chiếu bảng màu trạng thái hộ.

**Kịch bản chấp nhận (Acceptance Scenarios)**:

1. **AC-F41-02** (tiêu chí 2 của danh mục) — **Given** bàn trực ở chủ đề tối và sáng, **When** so màu P1, P2, P3 với thang cấp độ
   rủi ro, **Then** không màu ưu tiên nào trùng màu cấp độ rủi ro, và P1 vẫn phân biệt được khi xem ở chế độ mô phỏng mù màu
   đỏ–lục.
2. **AC-F41-10** — **Given** bản đồ tác chiến, hàng đợi và chú giải hiển thị ở thang xám, **When** so ca P1 với P2, "Chờ người
   duyệt" và P3, **Then** mỗi mức phân biệt được nhờ hình dạng ghim hoặc ký hiệu và chữ riêng, không chỉ nhờ màu; cặp P1–P2, có ngưỡng
   khác biệt màu thấp hơn các cặp khác (SC-003), dựa vào hình dạng và chữ.
3. **AC-F41-11** — **Given** thang cấp độ rủi ro, **When** hiển thị, **Then** có 5 cấp (1 đến 5, không có cấp 0) theo tên màu của
   Quyết định 18/2021 Điều 4 (xanh dương nhạt, vàng nhạt, da cam, đỏ, tím), số cấp luôn ghi kèm màu, cấp độ luôn ghi kèm loại thiên
   tai vì Quyết định phân cấp theo từng loại thiên tai, nơi chưa có dữ liệu dùng họa tiết riêng kèm chữ "chưa có dữ liệu" (không để
   trống, không mang màu của cấp nào), và hai cấp kề nhau cách nhau ít nhất 15 đơn vị khác biệt màu ở mắt thường và ở mô phỏng mù
   màu đỏ–lục, ở cả hai chủ đề `[Mục tiêu]`.
4. **AC-F41-12** — **Given** sáu trạng thái hộ của F38 ("chưa rõ", "mất liên lạc", "ở lại an toàn", "đã sơ tán", "cần hỗ trợ",
   "đã kiểm tra"), **When** hiển thị ở hàng rà soát, bản đồ hộ và sa bàn, **Then** mỗi trạng thái có một token màu, một biểu tượng
   và chữ, và "chưa rõ", "mất liên lạc" không dùng họ màu của "ở lại an toàn" hay "đã sơ tán".
5. **AC-F41-13** — **Given** mã giao diện, **When** chạy bộ kiểm hình thức, **Then** token màu của mức ưu tiên chỉ được dùng trong
   thành phần hiển thị mức ưu tiên (nhãn mức, ghim, dòng sự vụ, chú giải), không dùng cho trang trí, nút thường hay liên kết.

---

### User Story 3 — Đọc được với mọi người, ở cả hai chủ đề [GĐ1] (Ưu tiên story: Cao)

**Vai trò người dùng**: mọi người dùng giao diện

Chị Mai trực ca 2h sáng, giảm độ sáng màn hình laptop xuống thấp nhất. Mọi chữ trên bàn trực vẫn đọc rõ. Chị đi giữa các nút
bằng phím Tab và luôn thấy vòng tiêu điểm. Rê chuột lên nhãn mức ưu tiên thì hiện gợi ý theo chủ đề, mở được bằng bàn phím,
không có hộp đen của trình duyệt.

**Vì sao ưu tiên này**: bàn trực dùng lâu, lúc mệt, ánh sáng xấu; chữ khó đọc là thông tin bị bỏ sót.

**Kiểm thử độc lập (Independent Test)**: kiểm tương phản tự động mọi cặp chữ–nền trong tệp token ở hai chủ đề; quét mã tìm hộp
gợi ý mặc định; đi bàn phím qua các màn chính; đo vùng bấm.

**Kịch bản chấp nhận (Acceptance Scenarios)**:

1. **AC-F41-01** (tiêu chí 1 của danh mục) — **Given** mọi cặp màu chữ và nền trong token, **When** kiểm tương phản, **Then** mọi
   cặp đạt WCAG 2.2 AA: ≥ 4,5:1 cho chữ thường, ≥ 3:1 cho chữ lớn và thành phần giao diện.
2. **AC-F41-14** — **Given** mã giao diện, **When** chạy bộ kiểm hình thức, **Then** có 0 phần tử tạo hộp gợi ý mặc định của
   trình duyệt; gợi ý dùng thành phần gợi ý riêng có độ trễ, mở được bằng bàn phím, và phần tử chỉ có biểu tượng có nhãn trợ năng.
3. **AC-F41-15** — **Given** bàn trực ở hai chủ đề, **When** đi qua mọi phần tử bấm được bằng phím Tab, **Then** mỗi phần tử có
   vòng tiêu điểm nhìn thấy được, tương phản ≥ 3:1 với màu kề bên.
4. **AC-F41-16** — **Given** các thành phần bấm được dùng chung, **When** đo ở khung rộng 768 và 1440 điểm ảnh, **Then** vùng bấm
   ≥ 24 × 24 điểm ảnh; ở khung rộng 390 điểm ảnh, nút chính và mục điều hướng có vùng bấm ≥ 44 × 44 điểm ảnh.
5. **AC-F41-17** — **Given** hệ điều hành bật chế độ tương phản cưỡng bức, **When** mở bàn trực, **Then** ca P1 vẫn phân biệt
   được nhờ hình dạng và chữ, nhãn nguồn và nhãn chế độ vẫn đọc được.

---

### User Story 4 — Chủ đề tối "phòng trực đêm", chủ đề sáng và bản in [GĐ1] (Ưu tiên story: Cao)

**Vai trò người dùng**: cán bộ trực, người chỉ huy, người dân

Máy trực ở xã mở bàn trực lần đầu: màn hiện nền tối ngay từ khung hình đầu, không chớp trắng. Ban ngày chị Mai chuyển sang chủ
đề sáng; lần sau mở máy vẫn là sáng. Bản đồ đổi màu lớp theo chủ đề mà không tải lại sự vụ. Cuối ca người chỉ huy in báo cáo
tình hình: bản in nền trắng, chữ mực, có neo nhật ký của báo cáo. Người dân mở trang gửi yêu cầu trên điện thoại ngoài trời: trang sáng theo
thiết lập của máy.

**Vì sao ưu tiên này**: nền trắng trong phòng tối gây chói và mỏi mắt suốt ca trực; một lần chớp trắng lúc mở màn cũng làm mất
thích nghi bóng tối của mắt.

**Kiểm thử độc lập (Independent Test)**: mở bàn trực ở hồ sơ trình duyệt mới; đổi chủ đề, tải lại; chặn bộ nhớ trình duyệt; đo
thời gian đổi chủ đề; in thử màn báo cáo; mở trang công khai với hai thiết lập của hệ điều hành.

**Kịch bản chấp nhận (Acceptance Scenarios)**:

1. **AC-F41-18** — **Given** máy chưa từng chọn chủ đề, **When** mở bàn trực, **Then** chủ đề tối hiện ngay từ khung hình đầu
   (không có khung nền sáng nào trước đó); **When** mở trang công khai, **Then** chủ đề theo thiết lập sáng/tối của hệ điều hành,
   mặc định sáng, kể cả khi máy đã chọn chủ đề khác ở bàn trực (lựa chọn ở bàn trực không áp sang trang công khai).
2. **AC-F41-19** — **Given** người dùng đổi chủ đề, **When** tải lại, **Then** lựa chọn được giữ trên máy; khi không đọc được bộ
   nhớ trình duyệt thì dùng mặc định; màu của giao diện đổi xong trong ≤ 200 ms `[Mục tiêu]` (cách đo ở SC-006) và bản đồ đổi màu lớp mà
   không tải lại dữ liệu sự vụ.
3. **AC-F41-20** — **Given** hai chủ đề, **When** kiểm token nền, **Then** không nền lớn nào dùng đen tuyền hay trắng tuyền, và
   màu nhấn ở chủ đề tối có độ bão hòa thấp hơn ở chủ đề sáng.
4. **AC-F41-21** — **Given** màn báo cáo tình hình hoặc nhật ký quyết định, **When** in, **Then** bản in nền trắng chữ mực ở cả
   hai chủ đề, không có nền tối, và nhãn nguồn, nhãn mức ưu tiên vẫn đọc được khi in đen trắng; bản in có **neo nhật ký** (số thứ tự và
   mã băm của bản ghi cuối chuỗi, thời điểm lấy neo) lấy từ dữ liệu báo cáo do F17 cấp lúc TẠO báo cáo (FR-015 của F17), không tính lại
   lúc in, và **thời điểm in** ở một dòng riêng có nhãn; nhật ký có thêm bản ghi giữa lúc tạo và lúc in thì neo trên bản in vẫn là neo
   lúc tạo.

---

### User Story 5 — Thành phần dùng chung cho sự trung thực và hành động có hậu quả [GĐ1] (Ưu tiên story: Cao)

**Vai trò người dùng**: mọi người dùng nội bộ; giám khảo xem demo

Giám khảo hỏi: "Con số này máy tính thật hay lưu sẵn?". Mọi trường do máy sinh trong bảng bằng chứng đều có nhãn `live`,
`cached` hoặc `rules` giống hệt nhau ở mọi màn; thanh trên ghi OFFLINE khi rút mạng; đội tổng hợp mang nhãn "mô phỏng"; con số
chưa đo mang nhãn "mục tiêu". Khi người chỉ huy bấm duyệt điều động, hộp xác nhận nói rõ "Giao 3 nhiệm vụ cho 2 đội" và hậu quả,
tiêu điểm nằm sẵn ở nút hủy.

**Vì sao ưu tiên này**: nhãn trung thực là bất biến AG7, AG8 và là điểm giám khảo kiểm; nếu mỗi màn tự làm một kiểu thì sẽ có màn
thiếu nhãn. Hộp xác nhận thống nhất là chỗ người chịu trách nhiệm hiểu đúng mình đang quyết gì (AG3).

**Kiểm thử độc lập (Independent Test)**: mở mọi màn nội bộ ở OFFLINE; đếm trường máy sinh có nhãn nguồn; mở hộp xác nhận của F13,
F14, F17; xem trang mẫu thành phần ở ba khung rộng.

**Kịch bản chấp nhận (Acceptance Scenarios)**:

1. **AC-F41-22** — **Given** mọi màn nội bộ ở chế độ OFFLINE, **When** hiển thị, **Then** nhãn chế độ ở thanh trên ghi OFFLINE ở
   mọi đường dẫn (nhãn có chỗ cho chữ phụ của F19, ví dụ "ONLINE (không có mô hình đám mây)"); mỗi trường do máy sinh trong bảng bằng chứng có nhãn nguồn; dữ liệu tổng hợp và kết nối giả lập có nhãn "mô
   phỏng"; con số chưa đo có nhãn "mục tiêu"; và mọi nhãn đó đến từ cùng một bộ thành phần dùng chung.
2. **AC-F41-23** — **Given** một hành động có hậu quả, tức mọi thao tác của người sinh một `ProposedAction` của F01 (`GIAO_NHIEM_VU`,
   `DOI_MUC_UU_TIEN` khi hạ P1, `DAT_TRANG_THAI`, `XUAT_BAO_CAO`, `GUI_TIN_DAN`; thêm `LAM_MOI_DU_LIEU_DEMO` theo POL-011 và đổi chế
   độ vận hành theo F19, POL-013, GĐ1, khi F01 nhận hai hành động này), **When** người dùng bấm, **Then** hộp xác nhận có tiêu
   đề và nút chính dạng động từ cộng kết quả, phần thân nêu hậu quả và người chịu trách nhiệm (với hành động bắt buộc có lý do như
   hạ P1, phần thân hiện lại lý do đã nhập, còn ô nhập lý do và lời nhắc "Không ghi họ tên, số điện thoại" do F13 dựng và không bị
   thay), tiêu điểm mặc định ở nút hủy, phím Esc hủy, bấm ra ngoài không đóng hộp, và hành động phá hủy dùng nút đỏ có chữ. Danh sách
   đi theo `ProposedAction`, không liệt kê tay ở đây; hộp xác nhận là chỗ người chịu trách nhiệm đọc hậu quả ở phía giao diện, không
   thay cổng chặn ở máy chủ (xem bảng "Bất biến liên quan", dòng AG3).
3. **AC-F41-24** — **Given** một danh sách, bảng hoặc biểu mẫu dùng chung, **When** dữ liệu đang tải, trống, lỗi hoặc có dữ liệu,
   **Then** có đủ bốn trạng thái: khung xương đúng kích thước hiện sau 150–200 ms và giữ ít nhất 300 ms, trạng thái trống có câu
   hướng dẫn, trạng thái lỗi có nút thử lại, vùng đang tải có thuộc tính bận; không có chỉ báo xoay toàn màn trừ lần khởi động
   đầu.
4. **AC-F41-25** — **Given** trang mẫu thành phần (chỉ có ở bản phát triển và bản demo), **When** mở, **Then** mọi thành phần dùng
   chung hiện ở mọi trạng thái và ở cả hai chủ đề, và ảnh chụp ở khung rộng 390, 768, 1440 điểm ảnh khớp ảnh chuẩn đã commit.

---

### User Story 6 — Ngoại tuyến, chuyển động có chừng mực, chữ tiếng Việt không vỡ [GĐ1] (Ưu tiên story: Trung bình)

**Vai trò người dùng**: mọi người dùng giao diện

Hội trường mất mạng giữa buổi demo: phông chữ, biểu tượng vẫn đúng. Một giám khảo bật giảm chuyển động trên máy của mình: không
còn thứ gì trượt hay nhấp nháy, chỉ đổi trạng thái nhanh và gọn. Tên xã dài nhất "Phường Bình Kiến (thành phố Tuy Hòa cũ)" hiện
đủ dấu ở mọi khung rộng.

**Vì sao ưu tiên này**: AG7 yêu cầu chạy không cần mạng; chuyển động thừa làm mệt và gây khó chịu cho người nhạy cảm với chuyển
động; chữ tiếng Việt bị cắt dấu là lỗi nghiêm trọng với người đọc Việt.

**Kiểm thử độc lập (Independent Test)**: chặn mọi yêu cầu ra Internet rồi mở từng màn; bật giảm chuyển động; chụp các màn chính
với chuỗi dài nhất ở ba khung rộng.

**Kịch bản chấp nhận (Acceptance Scenarios)**:

1. **AC-F41-03** (tiêu chí 3 của danh mục) — **Given** máy không có mạng, **When** mở mọi màn hình, **Then** phông chữ, biểu tượng
   và token tải từ máy, không có yêu cầu nào ra Internet.
2. **AC-F41-04** (tiêu chí 4 của danh mục) — **Given** hệ điều hành bật giảm chuyển động, **When** thao tác, **Then** mọi chuyển
   động trang trí tắt và chuyển trạng thái dùng hiệu ứng ≤ 150 ms `[Mục tiêu]`.
3. **AC-F41-05** (tiêu chí 5 của danh mục) — **Given** chuỗi tiếng Việt dài nhất của giao diện ở khung rộng 390, 768 và 1440 điểm
   ảnh, **When** hiển thị, **Then** không chữ nào bị cắt dấu, tràn khung hay vỡ từ.
4. **AC-F41-26** — **Given** mã giao diện, **When** chạy bộ kiểm hình thức, **Then** chuyển động chỉ đổi vị trí và tỉ lệ, độ mờ,
   vùng cắt hoặc màu; không có chuyển động áp cho mọi thuộc tính, không động chiều rộng, chiều cao hay lề; mọi thời lượng và đường
   cong lấy từ token chuyển động.
5. **AC-F41-27** — **Given** phông chữ giao diện đã nạp (AC chỉ xét phông giao diện; phông glyph của nhãn nền bản đồ không tính), **When** kiểm, **Then** có tối đa hai họ phông, cả hai đủ dấu tiếng Việt, và mọi
   số liệu xếp cột hoặc thay đổi theo thời gian dùng chữ số đều.

---

### User Story 7 — Atlas cả nước nét mực [GĐ1] (Ưu tiên story: Trung bình)

**Vai trò người dùng**: giám khảo, cấp trên; người trình bày

Mở đầu phần thuyết trình, màn atlas hiện Việt Nam 34 tỉnh bằng nét mực, có Hoàng Sa, Trường Sa và Biển Đông. Các tỉnh trong kịch
bản tô theo cấp độ rủi ro của một loại thiên tai, kèm số cấp và nhãn "mô phỏng"; tỉnh chưa có dữ liệu mang họa tiết riêng và chữ "chưa có dữ liệu". Người trình bày bấm Đắk Lắk để vào bàn trực của xã demo.

**Vì sao ưu tiên này**: giám khảo cần thấy tầm nhìn đa cấp trước khi xem một xã; một bản đồ Việt Nam thiếu hai quần đảo là lỗi
không chấp nhận được.

**Kiểm thử độc lập (Independent Test)**: đếm hình tỉnh và quần đảo; đối chiếu danh sách đảo ven bờ; dựng hai lần so mã kiểm; đi
bàn phím qua danh sách tỉnh; chặn mạng.

**Kịch bản chấp nhận (Acceptance Scenarios)**:

1. **AC-F41-28** — **Given** màn atlas, **When** hiển thị, **Then** có đủ 34 đơn vị cấp tỉnh sau sáp nhập, quần đảo Hoàng Sa (thuộc
   thành phố Đà Nẵng) và quần đảo Trường Sa (thuộc tỉnh Khánh Hòa) có nhãn, nhãn Biển Đông, mọi đảo ven bờ trong danh sách kiểm
   vẫn còn sau bước làm gọn nét, và dưới bản đồ có dòng "Sơ đồ minh họa, không phải bản đồ chính thức".
2. **AC-F41-29** — **Given** script dựng atlas, **When** chạy hai lần trên cùng đầu vào, **Then** kết quả có cùng mã kiểm, nguồn
   và giấy phép của từng lớp dữ liệu ghi trong tệp nguồn, và màn atlas không dùng nền bản đồ của bên thứ ba, chạy được khi không
   có mạng.
3. **AC-F41-30** — **Given** dữ liệu cấp độ rủi ro của kịch bản (mỗi dòng có mã tỉnh, loại thiên tai và cấp 1 đến 5), **When** hiển
   thị atlas, **Then** mỗi tỉnh có dòng được tô theo thang của AC-F41-11 và ghi "cấp độ rủi ro do {loại thiên tai}", kèm số cấp và
   nhãn "mô phỏng"; tỉnh không có dòng mang họa tiết "chưa có dữ liệu" kèm chữ, không để trống; tệp dữ liệu sai làm từ chối cả
   tệp, atlas không tô tỉnh nào và hiện lý do; có danh sách tỉnh dạng văn bản đọc được bằng trình đọc màn hình, đi được bằng bàn
   phím, và bấm một tỉnh có xã demo thì mở bàn trực của xã đó.
4. **AC-F41-31** — **Given** hệ điều hành bật giảm chuyển động, **When** mở atlas, **Then** bản đồ hiện ngay, không có hiệu ứng nét
   tự vẽ hay phóng to dần.

---

### User Story 8 — Token dùng chung cho ứng dụng khác và chủ đề ngoài trời [GĐ2+] (Ưu tiên story: Thấp)

**Vai trò người dùng**: đội cứu hộ (ứng dụng hiện trường F29); cán bộ tỉnh (trung tâm điều hành F33)

Ứng dụng hiện trường và trung tâm tỉnh dùng cùng một gói token có phiên bản với bàn trực xã, nên P1 ở ba nơi là một. Đội trưởng
đứng trên ca nô giữa trưa bật chủ đề "ngoài trời" có tương phản rất cao.

**Vì sao ưu tiên này**: khi có nhiều ứng dụng, một màu P1 lệch giữa xã và tỉnh là nguồn nhầm lẫn; ánh nắng trực tiếp làm chủ đề
thường khó đọc.

**Kiểm thử độc lập (Independent Test)**: hai ứng dụng mẫu cùng nạp gói token; đổi một token và nâng phiên bản; kiểm tương phản
chủ đề ngoài trời.

**Kịch bản chấp nhận (Acceptance Scenarios)**:

1. **AC-F41-32** — **Given** gói token có phiên bản, **When** bàn trực, ứng dụng hiện trường và trung tâm tỉnh cùng dùng, **Then**
   không ứng dụng nào chép giá trị token, và đổi một token trong gói làm cả ba đổi sau khi nâng phiên bản.
2. **AC-F41-33** — **Given** chủ đề "ngoài trời", **When** kiểm tương phản, **Then** mọi cặp chữ–nền ≥ 7:1 và thành phần giao diện
   ≥ 4,5:1.

---

### Trường hợp biên (Edge Cases)

- **Trình duyệt phóng to 200%**: không mất nội dung hay chức năng; bảng bằng chứng xuống dòng, không cuộn ngang trừ bảng dữ liệu.
- **Chế độ tương phản cưỡng bức**: màu do hệ điều hành thay; mức ưu tiên vẫn phân biệt bằng hình dạng và chữ (AC-F41-17).
- **Tên địa danh rất dài, tên có cả tên cũ và tên mới**: xuống dòng theo từ, không cắt dấu; nếu phải rút gọn thì có cách xem đủ.
- **Màn rất hẹp (dưới 390 điểm ảnh)**: bàn trực không cam kết dùng được; trang công khai vẫn dùng được ở 320 điểm ảnh.
- **Bộ nhớ trình duyệt bị chặn hoặc đầy**: chủ đề về mặc định, không báo lỗi.
- **Cùng một máy mở bàn trực và trang công khai** (laptop demo mở cả hai): lựa chọn chủ đề ở bàn trực không áp sang trang công khai;
  trang công khai luôn theo thiết lập của hệ điều hành.
- **Đổi chủ đề khi bản đồ đang mở**: chỉ đổi màu lớp, giữ khung nhìn, ca đang chọn và dữ liệu.
- **In từ chủ đề tối**: bản in vẫn nền trắng chữ mực (AC-F41-21).
- **Máy không hỗ trợ cách biểu diễn màu mới**: token có giá trị dự phòng tương đương; tương phản kiểm trên giá trị dự phòng.
- **Một thành phần cần màu chưa có token**: thêm token vào tệp gốc và `DESIGN.md` trong cùng PR; không viết thẳng.
- **Dữ liệu cấp độ rủi ro thiếu cho một tỉnh**: tỉnh mang họa tiết "chưa có dữ liệu" kèm chữ, không để trống, không mang màu của cấp
  nào và không đoán; "chưa có tin báo" không có nghĩa là an toàn (F22, FR-018).
- **Hai lựa chọn hình thức mâu thuẫn giữa luật trong `DESIGN.md` và một thư viện thành phần**: luật trong `DESIGN.md` thắng; chỗ
  mâu thuẫn ghi vào mục "Ngoại lệ" của `DESIGN.md`.

## Yêu cầu (Requirements) *(bắt buộc)*

### Yêu cầu chức năng (Functional Requirements)

- **FR-001** [GĐ1]: Hệ thống PHẢI có tệp `DESIGN.md` mô tả mọi token, lý do và chỗ dùng, cùng mục "Hướng đã chốt" và "Chưa chốt"
  (AC-F41-08, AC-F41-09).
- **FR-002** [GĐ1]: Màu của giao diện và của mọi bản đồ PHẢI sinh từ một tệp token gốc (AC-F41-06).
- **FR-003** [GĐ1]: Bộ kiểm hình thức chạy trong CI PHẢI bắt màu viết thẳng, khoảng cách và cỡ chữ ngoài thang, hộp gợi ý mặc
  định, chuyển động sai thuộc tính và token mức ưu tiên dùng sai chỗ, kèm tệp và dòng (AC-F41-07, AC-F41-13, AC-F41-14,
  AC-F41-26).
- **FR-004** [GĐ1]: Thang mức ưu tiên PHẢI tách khỏi thang cấp độ rủi ro về màu và về hình thức; mỗi mức ưu tiên PHẢI có hình
  dạng hoặc ký hiệu và chữ riêng (AC-F41-02, AC-F41-10, AC-F41-17).
- **FR-005** [GĐ1]: Thang cấp độ rủi ro PHẢI theo tên màu của Quyết định 18/2021 Điều 4, gồm cấp 1 đến 5 (không có cấp 0), luôn
  ghi số cấp và loại thiên tai; nơi chưa có dữ liệu PHẢI dùng họa tiết riêng kèm chữ "chưa có dữ liệu", không để trống (AC-F41-11).
- **FR-006** [GĐ1]: Mỗi trạng thái hộ của F38 PHẢI có token màu, biểu tượng và chữ; trạng thái chưa rõ PHẢI không dùng họ màu an
  toàn (AC-F41-12).
- **FR-007** [GĐ1]: Mọi cặp chữ–nền trong token PHẢI đạt WCAG 2.2 AA ở cả hai chủ đề, kiểm tự động (AC-F41-01).
- **FR-008** [GĐ1]: Mọi phần tử bấm được PHẢI có vòng tiêu điểm nhìn thấy được và vùng bấm theo AC-F41-16 (AC-F41-15, AC-F41-16).
- **FR-009** [GĐ1]: Hệ thống PHẢI có chủ đề tối (mặc định cho màn nội bộ), chủ đề sáng, và theo thiết lập máy cho trang công
  khai; không chớp nền sáng lúc mở; lựa chọn được nhớ trên máy (AC-F41-18, AC-F41-19).
- **FR-010** [GĐ1]: Nền lớn KHÔNG ĐƯỢC dùng đen tuyền hay trắng tuyền; màu nhấn ở chủ đề tối PHẢI giảm bão hòa (AC-F41-20).
- **FR-011** [GĐ1]: Màn báo cáo và nhật ký PHẢI có bản in nền trắng chữ mực, in neo nhật ký (bản ghi cuối chuỗi) do F17 cấp lúc tạo báo cáo và thời điểm in ở dòng riêng (AC-F41-21; FR-015 của F17).
- **FR-012** [GĐ1]: Nhãn nguồn, nhãn chế độ, nhãn "mô phỏng" và nhãn "mục tiêu" PHẢI là thành phần dùng chung và có mặt ở mọi chỗ
  theo AC-F41-22 (AC-F41-22).
- **FR-013** [GĐ1]: Mọi hành động có hậu quả PHẢI dùng hộp xác nhận dùng chung theo AC-F41-23 (AC-F41-23).
- **FR-014** [GĐ1]: Mọi danh sách, bảng, biểu mẫu dùng chung PHẢI có đủ bốn trạng thái theo AC-F41-24 (AC-F41-24).
- **FR-015** [GĐ1]: Hệ thống PHẢI có trang mẫu thành phần ở bản phát triển và bản demo, không có ở bản công khai cho người dân
  (AC-F41-25).
- **FR-016** [GĐ1]: Phông chữ, biểu tượng và token PHẢI tải từ máy (AC-F41-03).
- **FR-017** [GĐ1]: Chuyển động PHẢI theo token chuyển động và tôn trọng giảm chuyển động (AC-F41-04, AC-F41-26, AC-F41-31).
- **FR-018** [GĐ1]: Chữ tiếng Việt PHẢI không bị cắt dấu hay tràn khung ở ba khung rộng; tối đa hai họ phông đủ dấu tiếng Việt
  (AC-F41-05, AC-F41-27).
- **FR-019** [GĐ1]: Màn atlas PHẢI có 34 đơn vị cấp tỉnh, Hoàng Sa, Trường Sa, Biển Đông và các đảo ven bờ trong danh sách kiểm;
  dựng tái lập từ dữ liệu có giấy phép ghi rõ; không dùng nền bản đồ của bên thứ ba (AC-F41-28, AC-F41-29).
- **FR-020** [GĐ1]: Atlas PHẢI tô cấp độ rủi ro kèm số cấp, loại thiên tai và nhãn "mô phỏng", đánh dấu riêng tỉnh chưa có dữ liệu,
  có danh sách tỉnh dạng văn bản đi được bằng bàn phím (AC-F41-30, AC-F41-31).
- **FR-021** [GĐ2+]: Token PHẢI có thể đóng thành gói có phiên bản dùng chung cho ứng dụng khác; PHẢI có chủ đề ngoài trời tương
  phản cao (AC-F41-32, AC-F41-33).

### Thực thể chính (Key Entities)

- **Token thiết kế (mới)**: tên, nhóm (màu, chữ, khoảng cách, bo góc, bóng, chuyển động), giá trị ở chủ đề sáng, tối và (GĐ2+)
  ngoài trời, giá trị dự phòng, chỗ dùng, người chốt, ngày chốt.
- **Cặp tương phản (mới)**: token chữ, token nền, chủ đề, tỉ lệ đo được, ngưỡng áp dụng (chữ thường, chữ lớn, thành phần).
- **Mục "Chưa chốt" (mới)**: câu hỏi, các phương án, người quyết (Tiến), hạn.
- **Lớp dữ liệu atlas (mới)**: tên lớp, nguồn, giấy phép, câu ghi nguồn, mã kiểm.
- **Bản cấp độ rủi ro theo tỉnh (mới)**: kịch bản, thời điểm, nguồn, nhãn "mô phỏng", danh sách (mã tỉnh, loại thiên tai theo
  Quyết định 18/2021, cấp 1–5). Khác với điểm nguy cơ 0–1 theo xã của F22.

## Hợp đồng dữ liệu vào/ra

F41 không thêm hợp đồng dữ liệu nghiệp vụ chạy ở máy chủ và không đổi hợp đồng của tính năng khác (theo danh mục). F41 chỉ có một
tệp dữ liệu mô phỏng tĩnh cho atlas, nằm cạnh mã giao diện, không có điểm đọc ở máy chủ (data-model.md mục 5, contracts/province-risk-data.md). Nó
đọc các giá trị liệt kê của tính năng khác để gán hình thức:

| Hướng | Hợp đồng | Trường dùng | Kiểm tra ngữ nghĩa |
|---|---|---|---|
| Vào | Mức ưu tiên của F01 | P1, P2, P3, `CHO_NGUOI_DUYET` | Mỗi giá trị có token màu, hình dạng, chữ; thiếu thì bộ kiểm báo |
| Vào | Nguồn kết quả của F01 | `live`, `cached`, `rules` | Mỗi giá trị có kiểu nhãn riêng, phân biệt được ở thang xám |
| Vào | Chế độ vận hành của F19 | ONLINE, DEGRADED, OFFLINE | Mỗi giá trị có kiểu nhãn riêng ở thanh trên; trạng thái kết nối tới máy chủ (ok, mất) là một trục riêng của trình duyệt, không phải giá trị thứ tư của chế độ |
| Vào | Hành động đề xuất của F01 | `ProposedAction.action` | Mỗi giá trị do người bấm có hộp xác nhận (AC-F41-23); danh sách đi theo F01, không chép tay |
| Vào | Trạng thái hộ của F38 | sáu trạng thái | Mỗi giá trị có token màu, biểu tượng, chữ |
| Vào | Cấp độ rủi ro theo tỉnh của kịch bản (mới, tệp dữ liệu mô phỏng tĩnh do F41 định nghĩa) | mã tỉnh, loại thiên tai, cấp 1–5, thời điểm, nguồn | Cấp 1–5 theo thang của AC-F41-11, không có cấp 0; tỉnh không có dòng hiện họa tiết "chưa có dữ liệu"; tệp sai bị từ chối cả tệp (`tu_choi`, `reason_vi`), tệp vắng là `khong_co`, theo tên của F22 |
| Vào | Điểm nguy cơ theo xã của F22 | điểm 0–1 | Thang một sắc độ riêng, không xanh lá, không trùng thang cấp độ rủi ro hay mức ưu tiên (theo spec F22) |
| Vào | Lớp độ sâu của vùng ngập và sa bàn (F22, F40) | bốn lớp độ sâu | Mỗi lớp có token màu; đọc được trên nền địa hình sáng và tối |
| Ra | Tệp token và `DESIGN.md` | mọi token | Đồng bộ hai chiều (AC-F41-08) |

## Trạng thái nghiệp vụ chạm tới

F41 không thêm, không đổi trạng thái nghiệp vụ nào; chỉ quy định cách hiển thị các trạng thái do F01, F19, F38 định nghĩa.

## Bất biến liên quan

| Mã | Cách F41 giữ | Kịch bản kiểm |
|---|---|---|
| AG3 | Hộp xác nhận hỗ trợ phía giao diện: buộc nêu hậu quả và người chịu trách nhiệm trước mọi hành động có hậu quả. Cổng chặn vẫn là Policy Guardian và `interrupt()` ở máy chủ (F18); hộp xác nhận không phải cổng an toàn | AC-F41-23 |
| AG7 | Phông chữ, biểu tượng, token và atlas tải từ máy; nhãn chế độ và nhãn nguồn là thành phần dùng chung có mặt ở mọi màn | AC-F41-03, AC-F41-22 |
| AG8 | Nhãn "mô phỏng" và nhãn "mục tiêu" là thành phần dùng chung; atlas dùng dữ liệu kịch bản mang nhãn "mô phỏng" | AC-F41-22, AC-F41-30 |

## Vai trò của LLM

- **LLM làm gì**: không gì trong F41 lúc chạy. Trợ lý AI có thể giúp viết mã và soạn phương án khám phá, nhưng không tự chốt lựa
  chọn hình thức (mục "Chưa chốt").
- **LLM KHÔNG làm gì**: không chọn màu, không đổi token, không quyết hướng hình thức.
- **Khi LLM lỗi hoặc chậm**: F41 không bị ảnh hưởng.

## Hành động có hậu quả và người phê duyệt

| Hành động | Ai đề xuất | Ai phê duyệt | Luật chính sách | Ghi nhật ký |
|---|---|---|---|---|
| Chốt hoặc đổi một lựa chọn hình thức trong `DESIGN.md` | Người viết PR | Tiến duyệt PR | Bộ kiểm hình thức và kiểm đồng bộ trong CI | Lịch sử git và mục "Hướng đã chốt" |
| Đổi chủ đề trên một máy | Người dùng | Không cần (chỉ ảnh hưởng máy đó) | — | Không ghi |
| In báo cáo hoặc nhật ký | Người đang xem (lệnh in của trình duyệt không gác được theo vai); bản chính thức đi qua bước xuất báo cáo của F17 và POL-006 | Theo F17, F02 | Theo F17, F02 | Theo F17, F02 |

## Hành vi theo chế độ vận hành

| Chế độ | Hành vi |
|---|---|
| ONLINE | Đầy đủ. Không tải phông, biểu tượng hay token từ Internet. |
| DEGRADED | Như ONLINE. |
| OFFLINE | Như ONLINE, vì mọi tài nguyên hình thức nằm trên máy. |

## Dữ liệu cá nhân

| Trường | Có phải dữ liệu cá nhân? | Lưu ở đâu | Ai được xem | Gửi ra nước ngoài? |
|---|---|---|---|---|
| Lựa chọn chủ đề | Không | Bộ nhớ trình duyệt của máy | Người dùng máy đó | Không |
| Token, `DESIGN.md`, atlas | Không | Kho mã | Mọi người | Không áp dụng |

## Tiêu chí thành công (Success Criteria) *(bắt buộc)*

### Kết quả đo được (Measurable Outcomes)

- **SC-001**: 100% cặp chữ–nền trong token đạt WCAG 2.2 AA ở cả hai chủ đề trong bộ kiểm tự động [Mục tiêu].
- **SC-002**: 0 màu viết thẳng, 0 khoảng cách và cỡ chữ ngoài thang, 0 hộp gợi ý mặc định của trình duyệt trong mã giao diện,
  kiểm trong CI [Mục tiêu].
- **SC-003**: Mọi cặp màu mức ưu tiên–cấp độ rủi ro, và P1 với "Chờ người duyệt" và P3, cách nhau ít nhất 15 đơn vị khác biệt màu ở
  mắt thường và ở hai mô phỏng mù màu đỏ–lục, ở cả hai chủ đề [Mục tiêu]; cặp P1–P2 cách nhau ít nhất 10 [Mục tiêu] và phân biệt
  thêm bằng hình dạng và chữ (AC-F41-10).
- **SC-004**: 0 yêu cầu ra ngoài máy cục bộ khi mở lần lượt mọi màn nội bộ, trang công khai và atlas ở chế độ chặn mạng [Mục tiêu].
- **SC-005**: 0 chuỗi bị cắt dấu hay tràn khung trong ảnh chụp trang mẫu thành phần và các màn S01, S05, S07, S09, S12, S13 ở ba
  khung rộng [Mục tiêu].
- **SC-006**: Đo trên laptop demo: màu của giao diện (DOM) đổi xong trong ≤ 200 ms tính từ lúc bấm nút đổi chủ đề; bản đồ phát sự
  kiện `idle` (dựng xong, yên) trong ≤ 1 s; 0 khung nền sáng trước khung tối đầu tiên khi mở bàn trực [Mục tiêu].
- **SC-007**: Atlas có 34 đơn vị cấp tỉnh và 2 quần đảo; tệp atlas ≤ 400 KB sau nén; dựng hai lần cho cùng mã kiểm [Mục tiêu].

## Phụ thuộc

- F01 — Lõi miền: mức ưu tiên, nguồn kết quả (PR #17, nhánh `spec/F01-domain-state-machine`).
- F19 — Chế độ vận hành: ba chế độ (PR #10, nhánh `spec/F19-operating-modes`).
- F38 — Người không lên tiếng: sáu trạng thái hộ (PR #25).
- F22 — Lớp nguy cơ theo xã: điểm nguy cơ 0–1 dùng thang một sắc độ của F41, lớp độ sâu của vùng ngập (PR #20).
- F26 — Xác thực và phân quyền: bước xác thực lại ngay trước khi duyệt điều động có hiệu lực (F26, GĐ1); cách nối bước này vào
  hộp xác nhận chờ chủ F26 (research.md) (PR #11).
- F12, F13, F14 — Bàn trực, duyệt, điều động: nơi dùng nhiều thành phần nhất; hộp xác nhận của F13, F14 (PR #20).
- F17, F02 — Báo cáo và nhật ký: bản in; nội dung neo nhật ký do F17 cấp (FR-015 của F17), F41 chỉ lo hình thức (PR #9, PR #18).
- F40 — Sa bàn: màu mặt nước theo lớp độ sâu và màu trạng thái hộ lấy từ token của F41 (PR #30).
- #47 — Bản đồ demo GĐ0 (nhánh `fix/gd0-ban-do-demo`, đã gộp vào `feat/khung-du-an` ở d2cbf13): đã có `incident-layers.ts` (nhãn "P1"
  ở mọi mức zoom, dấu nhóm), `confirm-dialog.tsx`, `alert-dialog.tsx`, `map-legend.tsx`, `basemap.ts`. F41 mở rộng các tệp này,
  không viết lại, không tạo thành phần thứ hai.
- #49 — Việc GĐ0 của Vai D (nhánh `feat/vai-d-gd0-hieu`, chưa gộp vào `feat/khung-du-an` ở d2cbf13): móc kiểm thử bản đồ
  `E2E_MAP_KEY` ở `web/src/lib/test-hook.ts` (F41 dùng lại, không tự làm móc mới) và lời nhắc "Không ghi họ tên, số điện thoại" ở
  ô lý do hạ P1 của F13 (kiểm bằng `web/e2e/human-review.spec.ts`; hộp xác nhận của F41 không được phá kiểm thử này).
- Spec do người khác giữ (chỉ tham chiếu, không đặc tả lại ở đây; theo #2): F01 — PR #17 (nhánh
  `spec/F01-domain-state-machine`); F19 — PR #10 (nhánh `spec/F19-operating-modes`).

### Tính năng dùng F41

Các spec dưới đây đã ghi là dùng F41; F41 phải giữ phần này ổn định (đổi tên hay xóa token là thay đổi phá vỡ):

| Tính năng | Dùng gì của F41 |
|---|---|
| F32 — Điểm danh an toàn | Token và thành phần cho khung điểm danh (soạn, xem trước, "Duyệt và gửi") ở bàn trực (F32, T044) |
| F33 — Trung tâm điều hành tỉnh | Màu mức ưu tiên, nhãn "mô phỏng", thành phần bản đồ (PR #37) |
| F34 — Nút biên của xã | Nhãn chế độ, nhãn "mô phỏng", màu trạng thái (PR #38) |
| F35 — Diễn tập trên bàn | Dải "DIỄN TẬP" màu riêng, không trùng màu mức ưu tiên, và nguồn `drill` (`StatusBand`, token `source-drill`, `[GĐ2+]`) (PR #39) |
| F36 — Liên thông 112, 113 | `SimulatedLabel` (PR #44) |
| F38 — Người không lên tiếng | Họa tiết "vùng im lặng" (tô gạch chéo) và màu sáu trạng thái hộ (F38, T037) (PR #25) |
| F40 — Sa bàn lũ 3D | Màu mặt nước theo bốn lớp độ sâu, màu trạng thái hộ, cỡ chữ của bảng số (F40, T075) (PR #30) |

Chiều ngược lại: F41 sửa tệp của F12, F13, F14, F17 (T018, T028, T037, T047, T053), còn spec của F02, F12, F13, F14, F17, F19, F22 và F26
chưa nhắc tới F41. Việc nhờ chủ các tính năng đó thêm dòng "F41 — Hệ thiết kế" vào Phụ thuộc nằm ở research.md, "Câu hỏi chờ người khác
trả lời".

### Đề nghị người tích hợp sửa danh mục

F41 không sửa `docs/FEATURES.md` (người tích hợp đổi). Các điểm spec này lệch với mục F41 của danh mục:

1. **Cỡ**: danh mục ghi M; cỡ thực tế là **L**. Phần bắt buộc ở GĐ1 là 74,75 giờ theo "Đường cắt GĐ1" (tasks.md), chưa kể phần nếu còn giờ và atlas. Đề nghị đổi cỡ F41 từ M sang L; đầu spec này giữ M cho tới khi danh mục đổi, vì bộ kiểm spec đòi khớp danh mục.
2. **Hợp đồng dữ liệu**: danh mục ghi "Không"; spec có một tệp dữ liệu mô phỏng tĩnh cho atlas (cấp độ rủi ro theo tỉnh, data-model.md mục 5), không có điểm đọc ở máy chủ.
3. **Phụ thuộc**: danh mục ghi "Không"; spec có F01, F02, F12, F13, F14, F17, F19, F22, F26, F38, F40 và hai việc GĐ0 #47, #49 (mục Phụ thuộc), cộng chiều ngược lại ở tiểu mục "Tính năng dùng F41".
4. **Atlas**: mục F41 của danh mục không nhắc atlas; atlas chỉ có ở `docs/tong-the/03-giao-dien.md` (S21). Atlas nằm ở tầng 3 của "Đường cắt GĐ1" (dời GĐ2+, chờ D10); đề nghị ghi atlas S21 vào mục F41 hoặc vào GĐ2+ khi D10 quyết.
5. **Chờ Chủ F41 (Tiến) quyết sau, phần thiết kế** (người tích hợp chưa sửa, chưa phải lỗi của danh mục): vị trí `DESIGN.md` (danh mục ghi "ở gốc `web/`", spec ghi "ở gốc kho"); tên chủ đề tối (danh mục "sa bàn chỉ huy đêm lũ", spec "phòng trực đêm"); chủ đề mặc định (cột GĐ1 của danh mục ghi "chủ đề sáng", còn phần Mô tả của danh mục và spec đặt nền tối làm mặc định). Ba điểm này nằm ở research.md, "Câu hỏi chờ người khác trả lời".

## Ngoài phạm vi

- Bản địa hóa nhiều ngôn ngữ (F43, GĐ5): F41 chỉ giữ chữ tiếng Việt; chuỗi không viết cứng trong token.
- Logo và nhận diện thương hiệu ngoài sản phẩm (slide, áo đội): tên sản phẩm còn chờ PR sửa hiến pháp.
- Thiết kế từng màn hình: nội dung và hành vi của màn thuộc spec của tính năng đó; F41 chỉ cung cấp token và thành phần dùng chung.
- Ảnh phong cảnh 34 tỉnh như Folio: không làm, vì sản phẩm là công cụ làm việc của phòng trực.
- Tính hay công bố cấp độ rủi ro thiên tai: sản phẩm không tự tính hay công bố cấp độ rủi ro thiên tai; GĐ2+ chỉ hiển thị nguyên văn
  bản tin của cơ quan có thẩm quyền, kèm nguồn và thời điểm. Cấp độ trên atlas ở GĐ1 là dữ liệu mô phỏng có nhãn.

## Giả định (Assumptions)

- Chủ đề sáng là bộ màu "sổ trực ban" đang có trong mã; chủ đề tối được thiết kế mới, có giá trị riêng.
- Ngưỡng khác biệt màu 15 đơn vị CIEDE2000 `[Mục tiêu]`, riêng cặp P1–P2 là 10 `[Mục tiêu]` (Tiến, chủ spec, 11/12); Tiến có thể nâng ngưỡng khi chốt. Chưa có số đo làm căn cứ: T013 đo trên bộ màu sáng đang có.
- Các luật thiết kế của Tiến (tối đa hai họ phông, cấm hộp gợi ý mặc định của trình duyệt, luật chuyển động, …) hiện nằm ngoài kho nên người duyệt và giám khảo không đọc được. T086 chép chúng vào mục "Luật nền" của `DESIGN.md`, mỗi luật có ngày; nội dung luật do Tiến viết, người khác và trợ lý AI không tự viết.
- Mô phỏng mù màu dùng hai dạng đỏ–lục phổ biến nhất (thiếu sắc tố lục và thiếu sắc tố đỏ).
- Dữ liệu ranh giới 34 tỉnh dựng từ nguồn công khai có giấy phép cho phép dùng lại kèm ghi nguồn; giấy phép được Vai A xác nhận
  trước khi gộp, cùng với cách thể hiện đường biên giới quốc gia, Hoàng Sa và Trường Sa theo Luật Đo đạc và bản đồ 2018 (research.md).
- Trang mẫu thành phần không chứa dữ liệu thật.
- Tên sản phẩm đổi theo PR sửa hiến pháp; F41 không tự đổi.

## Hiện trạng (đối chiếu mã ngày 11/12/2026, commit d2cbf13)

| AC-ID | Trạng thái | Bằng chứng (tệp:dòng, tên kiểm thử) | Việc còn lại |
|---|---|---|---|
| AC-F41-01 | Một phần | Chủ đề sáng có token, chú thích ghi mục tiêu ≥ 4,5:1 `web/src/app/globals.css:5-8`, `web/src/app/globals.css:69-122`; chưa có kiểm tự động, chưa có chủ đề tối | T032, T013, T043 |
| AC-F41-02 | Chưa | Màu bản đồ P1 `#c4342c`, P2 `#e2661f` `web/src/components/map/geo.ts:9-14`; chưa có thang cấp độ rủi ro | T023, T026, T043 |
| AC-F41-03 | Một phần | Phông đóng gói trên máy `web/src/app/layout.tsx:2-6`; biểu tượng đóng gói cùng mã; chưa có kiểm thử chặn mạng cho mọi màn. 15/12/2026 (trên nhánh #110): `design-offline.spec.ts` (ca "no external requests on any route", "font families at most two") đỏ có chủ đích (test.fail) chờ T055, T064; commit 61ee858 | T057, T064, T075 |
| AC-F41-04 | Một phần | Giảm chuyển động tắt mọi chuyển động `web/src/app/globals.css:167-173`; chưa có token chuyển động. 15/12/2026 (trên nhánh #110): `design-a11y.spec.ts` (ca "reduced motion") đã đạt sẵn trên mã hiện tại, không đặt `test.fail`; commit 2013d71 | T058, T061 |
| AC-F41-05 | Chưa | — | T059, T063 |
| AC-F41-06 | Chưa | Màu bản đồ viết riêng `web/src/components/map/geo.ts:9-20`, trùng với token `web/src/app/globals.css:69-122`. 15/12/2026 (trên nhánh #110): `build-tokens.test.mjs` (ca "one value drives css and map") xanh sau khi bản đồ đọc `TOKENS`, `MAP_COLORS` không còn hex viết thẳng; commit 7f470e3, 62b1c68 | T005, T015, T009, T010, T018 |
| AC-F41-07 | Chưa | Màu viết thẳng ở `web/src/app/layout.tsx:17`, `web/src/components/map/geo.ts:9-20`, `web/src/components/app-header.tsx:150`, và `#ffffff` trong lớp ghim (xem Ghi chú đối chiếu); 26 lớp màu của bảng màu mặc định (`text-white` và tương tự) ở 9 tệp; 15 giá trị điểm ảnh tùy ý, 2 trong đó là khoảng cách (`web/src/components/ui/tabs.tsx:27`, `web/src/components/map/incident-map.tsx`, dòng 476 trên feat/khung-du-an d2cbf13); 111 cỡ chữ dạng `text-[…rem]`. 15/12/2026 (trên nhánh #110): `check-design.test.mjs` (ca "src tree is clean (colour, space, type, radius)") đỏ trên mã hiện tại (D-COLOR 284 · D-SPACE 15 · D-TYPE 173 · D-RADIUS 19) rồi để `todo` chờ T019, T020; sau 62b1c68 D-COLOR còn 61 dòng, `components/map/**` 0 | T006, T016, T012, T019, T020, T022 |
| AC-F41-08 | Chưa | Chưa có `DESIGN.md` | T008, T017, T014, T021 |
| AC-F41-09 | Chưa | — | T008, T004, T021 |
| AC-F41-10 | Một phần | Nhãn chữ "P1" vẽ ở mọi mức zoom (lớp `inc-p1-tag` không có `minzoom`) và ghim còn là hình tròn chỉ khác màu và cỡ, ở `incident-layers.ts` trên feat/khung-du-an d2cbf13 (#47), chi tiết ở Ghi chú đối chiếu; trên nhánh này ghim vẽ ở `web/src/components/map/incident-map.tsx`; chưa có hình riêng theo mức, hàng đợi chưa có ký hiệu riêng. 15/12/2026 (trên nhánh #110): `design-priority.spec.ts` (ca "priority readable in grayscale") đỏ có chủ đích (test.fail), đo được 0 ảnh ghim theo mức, chờ T027, T028; commit 2013d71 | T024, T027, T028 |
| AC-F41-11 | Chưa | 15/12/2026 (trên nhánh #110): `design-priority.spec.ts` (ca "legend shows numbers") đỏ có chủ đích (test.fail), chú giải thiếu cả 5 cấp rủi ro, chờ T030; commit 2013d71 | T023, T024, T026, T030 |
| AC-F41-12 | Chưa | Trạng thái hộ chưa có trong mã (F38) | T023, T026, T030 |
| AC-F41-13 | Chưa | Chú thích đặt luật màu ưu tiên chỉ dùng cho mức `web/src/app/globals.css:5-7`, nhưng token `p1`, `review` đang dùng cho lỗi, cảnh báo, luật chặn và nút gọi khẩn cấp ở 28 dòng trong 12 tệp (đếm bằng tìm `bg-`, `text-`, `border-` đi với `p1`, `review` ngoài nhãn mức và bộ lọc mức), ví dụ `web/src/components/console/error-notice.tsx:16`, `web/src/components/citizen-portal.tsx:159`, `web/src/app/(public)/layout.tsx:13`, `web/src/components/app-header.tsx:120-122`; chưa có kiểm | T025, T029, T031 |
| AC-F41-14 | Chưa | 17 thuộc tính `title=` ở 11 tệp, ví dụ `web/src/components/console/marks.tsx:26`, `web/src/components/console/marks.tsx:49`; đã có thành phần gợi ý riêng dùng ở `web/src/components/app-header.tsx:30-40`. 15/12/2026 (trên nhánh #110): `design-a11y.spec.ts` (ca "hint opens on keyboard focus") đỏ có chủ đích (test.fail): 160 lần Tab không tới được nhãn mức, chờ T035; commit 2013d71 | T033, T034, T035, T039 |
| AC-F41-15 | Một phần | Viền tiêu điểm 2 px `web/src/app/globals.css:146`; chưa kiểm tỉ lệ, chưa có chủ đề tối. 15/12/2026 (trên nhánh #110): `design-a11y.spec.ts` (ca "focus ring visible") đỏ có chủ đích (test.fail): 3 phần tử không có vòng, thấp nhất trong số có vòng là 1,79:1, chờ T036; commit 2013d71 | T034, T036 |
| AC-F41-16 | Chưa | 15/12/2026 (trên nhánh #110): `design-a11y.spec.ts` (ca "target sizes") đỏ có chủ đích (test.fail): 0 vi phạm < 24 × 24 ở 768/1440 nhưng nút chính ở 390 là 112 × 28, chờ T037; commit 2013d71 | T034, T037 |
| AC-F41-17 | Chưa | 15/12/2026 (trên nhánh #110): `design-a11y.spec.ts` (ca "forced colors") đã đạt sẵn trên mã hiện tại, không đặt `test.fail`; commit 2013d71 | T034, T038 |
| AC-F41-18 | Chưa | Chưa có chủ đề tối | T040, T044 |
| AC-F41-19 | Chưa | — | T040, T045, T046 |
| AC-F41-20 | Một phần | Nền sáng không trắng tuyền `web/src/app/globals.css:71`; chủ đề tối chưa có | T041, T043 |
| AC-F41-21 | Chưa | — | T042, T047 |
| AC-F41-22 | Một phần | Nhãn nguồn `web/src/components/console/marks.tsx:39-60`, nhãn chế độ `web/src/components/app-header.tsx:116-126`; nhãn "mô phỏng" và "mục tiêu" chưa là thành phần dùng chung. 15/12/2026 (trên nhánh #110): `design-honesty.spec.ts` (ca "offline labels on every route") đỏ có chủ đích (test.fail): nhãn nhìn thấy ghi "Offline", không ghi "OFFLINE", chờ T050; commit 61ee858 | T048, T050 |
| AC-F41-23 | Một phần | Hộp xác nhận `ConfirmDialog` (tiêu điểm đầu ở "Quay lại", bấm ra ngoài không đóng) có trên feat/khung-du-an d2cbf13 (#47), chi tiết ở Ghi chú đối chiếu; trên nhánh này chưa có tệp đó, hành động hạ P1 nằm ở `web/src/components/console/incident-actions.tsx`; chưa nêu người chịu trách nhiệm, chưa có `tone`, chưa dùng cho duyệt điều động, hạ P1, bác bỏ, xuất báo cáo. 15/12/2026 (trên nhánh #110): `design-honesty.spec.ts` (ca "consequential actions confirm") đỏ có chủ đích (test.fail): bốn nút của T053 chưa mở hộp xác nhận; commit 61ee858 | T049, T048, T052, T053 |
| AC-F41-24 | Một phần | Có thành phần khung xương `web/src/components/ui/skeleton.tsx`; chưa đủ bốn trạng thái ở thành phần dùng chung | T049, T054 |
| AC-F41-25 | Chưa | — | T049, T055 |
| AC-F41-26 | Chưa | `transition-all` ở `web/src/components/ui/badge.tsx:7`, `web/src/components/ui/button.tsx:7`, `web/src/components/ui/tabs.tsx:65`; động chiều rộng `web/src/components/console/replay-view.tsx:83`; chưa có token chuyển động | T060, T062, T065 |
| AC-F41-27 | Một phần | Một họ phông `web/src/app/layout.tsx:3-6` cộng phông đơn cách của hệ thống `web/src/app/globals.css:12-13`; chữ số đều cho bảng `web/src/app/globals.css:159-160`. 15/12/2026 (trên nhánh #110): `design-offline.spec.ts` (ca "font families at most two") đỏ có chủ đích (test.fail): giao diện nạp ba họ phông (Be Vietnam Pro, Lora, IBM Plex Mono), chờ T064; commit 61ee858 | T057, T064 |
| AC-F41-28 | Chưa | 15/12/2026 (trên nhánh #110): `test_atlas_build.py::test_committed_atlas_complete` (xfail strict) và `atlas.spec.ts` (ca "atlas complete", test.fail) đỏ có chủ đích chờ T071, T074; commit c7288ff, 208388f, 61ee858 | T067, T069, T071, T074 |
| AC-F41-29 | Chưa | 15/12/2026 (trên nhánh #110): `test_atlas_build.py::test_build_is_reproducible` đỏ có chủ đích (xfail strict) chờ T071; commit c7288ff, 208388f | T066, T001, T070, T071 |
| AC-F41-30 | Chưa | 15/12/2026 (trên nhánh #110): `test_atlas_build.py::test_province_risk_file_valid` xanh trên `province-risk.json` thật (T073, commit 0714d91); `atlas.spec.ts` (ca "risk levels with numbers") đỏ có chủ đích (test.fail) chờ T074 | T069, T067, T073, T074 |
| AC-F41-31 | Chưa | 15/12/2026 (trên nhánh #110): `atlas.spec.ts` (ca "reduced motion") đỏ có chủ đích (test.fail) chờ T074, T075; commit 61ee858 | T069, T075 |
| AC-F41-32 | Chưa | — | T076, T078, T079 |
| AC-F41-33 | Chưa | — | T077, T080 |

Ghi chú đối chiếu:

- Đọc mã ở `web/` của commit d2cbf13 (gộp #47, nhánh `feat/khung-du-an`; số đếm trên `web/src`, chạy lại bằng quickstart.md mục 2).
  Số cũ ở 3b461f6 (nền của nhánh `docs/tong-the`): 13 giá trị điểm ảnh, 103 cỡ chữ, 21 lớp màu, 12 `title=`, 4 chuyển động sai.
  Chưa có `DESIGN.md`, chưa có chủ đề tối, chưa có thang cấp độ rủi ro, chưa có màn atlas.
- 17 thuộc tính `title=` nằm ở `incident-detail.tsx` (4), `marks.tsx` (3), `incident-map.tsx` (2) và mỗi tệp 1 ở `dispatch-view.tsx`,
  `field-view.tsx`, `incident-actions.tsx`, `queue.tsx`, `replay-view.tsx`, `reports-view.tsx`, `map-legend.tsx`, `spot-list.tsx`,
  đều trong `web/src/components/`. Năm thuộc tính mới so với 3b461f6 đến từ #47.
- Tệp có trên feat/khung-du-an d2cbf13 (#47) nhưng chưa có trên nhánh spec (nền `docs/tong-the`), nên không đặt ở cột bằng chứng:
  `web/src/components/map/incident-layers.ts` (lớp `inc-p1-tag` dòng 152-166, lớp ghim hình tròn dòng 91-117, `#ffffff` dòng 113),
  `web/src/components/map/incident-map.tsx:476` (`right-[10px]`, `size-[29px]`), `web/src/components/console/confirm-dialog.tsx:37`
  (`ConfirmDialog`), `web/src/components/console/replay-view.tsx:226` và `web/src/components/console/field-view.tsx:165` (nơi dùng).
  Trạng thái AC-F41-10 và AC-F41-23 giữ "Một phần" cho tới khi nhánh có #47.
- Hai số theo dõi thêm (Hiếu Yuto báo ở PR #33, đã đo lại ở d2cbf13): dòng có lớp `p1` hoặc `review` ngoài `components/map/` là 37
  (35 ở 3b461f6), gồm cả dòng dùng đúng cho nhãn mức và bộ lọc mức; mã màu hex 6 chữ số trong tệp `.ts` và `.tsx` là 21 (17 ở
  3b461f6). Số "28 dòng dùng sai" ở AC-F41-13 là số đếm tay ở 3b461f6; hai dòng tăng thêm ở d2cbf13 (`incident-detail.tsx:169`,
  `dispatch-view.tsx:411`) đều dùng `review` hoặc `p1` cho cảnh báo, nên T012 phải ghi lại số đúng.
- Cột "Việc còn lại" được sinh lại từ ma trận AC → kiểm thử của tasks.md.
