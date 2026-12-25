# F13 — Duyệt, sửa và ghi đè của con người

<!--
  Spec của F13 theo mẫu dự án (.specify/templates/overrides/spec-template.md).
  Quy ước: docs/FEATURES.md mục 5. Tự kiểm: python tools/check_specs.py --strict specs/013-human-review-override
  Spec không chứa tên công nghệ; công nghệ và đường dẫn mã nằm ở plan.md (trừ mục "Hiện trạng").
-->

**Mã tính năng**: F13
**Mô-đun**: M3 (Bàn Điều hành đa cấp), M7 (Lớp Tin cậy)
**Giai đoạn**: GĐ0 + GĐ1
**Cỡ**: M
**Vai phụ trách**: Vai D (bàn trực và bảng thao tác của người); phối hợp Vai B (lệnh của người ở máy chủ), Vai E (kiểm thử), Vai C (độ chính xác nền, nhãn vận hành), Vai A (chốt phạm vi nút dừng)
**Nhánh spec**: `docs/speckit-specs`
**Thư mục**: `specs/013-human-review-override/`
**Ngày tạo**: 2026-12-10
**Trạng thái**: Nháp
**Chủ spec**: Tiến (theo #2) — bản nháp do Minh chuẩn bị để Tiến dùng hoặc sửa
**Đầu vào**: `docs/FEATURES.md` mục 1, 2 và 3 (F13); hiến pháp `.specify/memory/constitution.md` (nguyên tắc I, III, VI, VIII, XII); `docs/kien-truc/README.md` mục 5 và 6; bản idea thống nhất #13 (mục 3, 5, 6.2, 8, 10); báo cáo dự án mục 6.4 và 10.1

## Tóm tắt

F13 là phần "con người quyết định" của bàn trực xã. Cán bộ trực (`truc_xa`) và người chỉ huy (`chi_huy`)
duyệt những ca hệ thống không tự quyết, đổi mức ưu tiên, hạ P1 có lý do, bác bỏ sự vụ có lý do, ghi kết quả
gọi lại và ghim vị trí. Mỗi thao tác là một quyết định có mã người, có lý do và để lại bản ghi trong nhật ký
quyết định; về sau mỗi lần sửa còn là một nhãn có quản trị cho việc đánh giá.

GĐ0 (Vòng Loại 12/12/2026, đóng băng mã 16:00 11/12) giữ các thao tác đã chạy và bịt những chỗ hở thấy khi
đối chiếu mã: lý do bác bỏ chỉ gồm khoảng trắng vẫn được nhận; đội trưởng vẫn thấy và dùng được thao tác hạ
P1; ô lý do chưa nhắc không ghi dữ liệu cá nhân; nhiều kịch bản đã đúng trong mã nhưng chưa có kiểm thử (mở
lại ca đã bác bỏ, gọi lại "chưa liên lạc được"); và sự vụ P1 thiếu đội bị hệ thống đẩy vào trạng thái không
còn thao tác nào của người (lỗi ngõ cụt ở #13 mục 5; F01 sửa trọn ở GĐ0, F13 kiểm phía người dùng).

GĐ1 (Chung kết 08/01/2027) thêm phần chống thiên lệch tự động hóa mà hiến pháp nguyên tắc I bắt buộc: với
ca có thể là P1, người trực chọn mức của mình trước khi thấy đề xuất của máy; chỗ bất đồng được tô nổi và
thống kê; độ tin cậy hiện kèm độ chính xác nền đã đo; có nút dừng toàn bộ tự động hóa. GĐ1 cũng thêm lối ra
cho sự vụ đã đề nghị cấp trên hỗ trợ, các thao tác sửa trường, tách, gộp sự vụ (danh mục và #13 mục 3 đặt ở GĐ0;
bản này đề xuất lùi, chờ Vai A duyệt, xem Giả định), và xuất nhãn vận hành.

## Clarifications

### Phiên 2026-12-10

- H: Những vai trò nào được hạ P1, đổi mức và bác bỏ? → Đ: Chỉ cán bộ trực (`truc_xa`) và người chỉ huy
  (`chi_huy`), đúng cột "Vai trò" của F13 ở `docs/FEATURES.md` mục 3. Đội trưởng (`doi_truong`) và quản trị
  viên (`quan_tri`) bị chặn. Phần chặn ở lá chắn chính sách do F18 làm; F13 ẩn các thao tác này trên giao
  diện và kiểm từ phía người dùng.
- H: Bác bỏ một sự vụ đã xếp mức (không nằm trong hàng chờ duyệt) bằng đường nào? → Đ: Người trực gọi lại
  rồi ghi kết quả "sai thông tin"; sự vụ chuyển `TRIAGED` → `REVIEW` với tác nhân là người đó và vào hàng chờ
  duyệt, ở đó người duyệt bác bỏ kèm lý do. Đường này đã có, không thêm lệnh hay chuyển trạng thái mới. Bảng
  chuyển của F01 chỉ cho vào `REJECTED` từ `REVIEW`. Tin trùng với một sự vụ khác thì gộp (GĐ1), không bác bỏ.
- H: "Ca có thể là P1" (tiêu chí 4) là những ca nào? → Đ: Sự vụ có ít nhất một luật tính mạng kích hoạt (kể
  cả khi chỉ từ tin chia sẻ lại), hoặc có nguy hiểm thuộc nhóm mắc kẹt, sạt lở, cấp cứu y tế, hoặc hệ thống
  từ chối tự quyết (`CHO_NGUOI_DUYET`). Tập này rộng hơn tập P1 của máy và không suy ra từ mức đề xuất cuối,
  nên việc một ca bị ẩn đề xuất không tự để lộ mức của máy. Căn cứ: báo cáo mục 6.4 ("với ca nguy hiểm tính
  mạng, người trực chọn mức ưu tiên của mình trước"); hiến pháp nguyên tắc I.

## Kịch bản người dùng và kiểm thử (User Scenarios & Testing) *(bắt buộc)*

AC-F13-01 … AC-F13-04 là nguyên văn tiêu chí 1–4 của F13 ở `docs/FEATURES.md` mục 3. AC-F13-05 trở đi là
kịch bản bổ sung từ phạm vi GĐ0 và GĐ1 của danh mục, từ bản idea #13 và từ các lỗi thấy khi đối chiếu mã.
Mọi tin, lý do và số điện thoại trong kịch bản là dữ liệu tổng hợp.

### User Story 1 — Đổi mức ưu tiên và hạ P1 có lý do [GĐ0] (Ưu tiên story: Cao)

**Vai trò người dùng**: cán bộ trực bàn xã (`truc_xa`), người chỉ huy (`chi_huy`); đội trưởng (`doi_truong`)
và quản trị viên (`quan_tri`) khi họ thử một thao tác ngoài thẩm quyền

Sau khi gọi lại, cán bộ trực biết một hộ đã sang nhà hàng xóm cao tầng và muốn hạ ca đó từ P1 xuống P2 để
đội ưu tiên ca khác. Hệ thống cho làm nhưng bắt buộc có lý do, ghi rõ ai làm, và không để lần xếp lại tự
động nào âm thầm đảo quyết định đó xuống thấp hơn. Ngược lại, hệ thống không bao giờ tự hạ một ca P1: khi tin
mới làm công thức cho mức thấp hơn, mức vẫn là P1 cho tới khi một người có thẩm quyền quyết.

**Vì sao ưu tiên này**: "chỉ con người được hạ P1" là bất biến AG4 và I3, nằm trong phần không bao giờ cắt
khỏi GĐ0 (nút duyệt của người); giám khảo sẽ thử bằng cách đổi vai trò rồi bấm hạ mức.

**Kiểm thử độc lập**: tiếp nhận một tin P1 tổng hợp, gọi lệnh đổi mức với các vai trò và lý do khác nhau, rồi
đọc nhật ký; không cần đề xuất điều động hay bản đồ.

**Kịch bản chấp nhận**:

1. **AC-F13-01** — **Given** sự vụ P1, **When** cán bộ hạ xuống P2 mà không nhập lý do, **Then** thao tác bị từ chối; khi có lý do, thao tác được ghi nhật ký với tác nhân là người dùng đó.
2. **AC-F13-05** — **Given** sự vụ P1 từ tin "Cứu với nước lên tới mái rồi, nhà ở thôn Mỹ Xuân xã Hòa Thịnh huyện Tây Hòa Phú Yên, có bà 85 tuổi nằm liệt" (tên đơn vị hành chính trước sắp xếp), **When** cán bộ trực hạ xuống P2 với lý do gõ không dấu "goi lai roi, ca nha da sang nha hang xom 2 tang", **Then** thao tác được nhận, mức là P2 với nhãn "do người quyết", và nhật ký có đúng một bản ghi đổi mức ghi mức cũ P1, mức mới P2, lý do, mã người và vai trò `truc_xa`; **When** lý do chỉ gồm khoảng trắng, **Then** thao tác bị từ chối với thông báo tiếng Việt "Hạ mức P1 phải ghi lý do" kèm mã luật, mức vẫn là P1 và không có bản ghi đổi mức nào.
3. **AC-F13-06** — **Given** cán bộ đã hạ một sự vụ từ P1 xuống P2 kèm lý do, **When** một tin mới cùng hộ được gộp vào mà không mang dấu hiệu tính mạng nào chưa có lúc cán bộ quyết, **Then** mức vẫn là P2 do người quyết; **When** tin mới mang một dấu hiệu tính mạng mới, **Then** hệ thống nâng lại P1 và lý do ghi "Nâng lên P1 do tin mới"; **Given** người đã đặt P1 cho một sự vụ, **When** lần xếp lại cho mức thấp hơn, **Then** mức vẫn là P1.
4. **AC-F13-07** — **Given** sự vụ P1 do hệ thống xếp mà lần xếp lại đề xuất mức thấp hơn nên đang được giữ sàn P1 (bản sửa của F01), **When** cán bộ trực mở sự vụ, **Then** thấy mức P1 và lý do "hệ thống đề xuất hạ mức, chờ người quyết"; **When** cán bộ hạ xuống P3 kèm lý do "gọi lại: cả nhà đã lên xe của xã", **Then** nhật ký có đúng một bản ghi đổi mức từ P1 mang mã người đó, và không có bản ghi nào cho thấy hệ thống tự hạ mức sự vụ này.
5. **AC-F13-08** — **Given** người dùng có vai trò đội trưởng (`doi_truong`) hoặc quản trị viên (`quan_tri`), **When** người đó mở bảng thao tác của một sự vụ, **Then** không thấy thẻ "Đổi mức" và "Duyệt"; **When** người đó gửi thẳng lệnh hạ một sự vụ từ P1 xuống P3 có ghi lý do, **Then** lệnh bị chặn với thông báo tiếng Việt của lá chắn chính sách và mức không đổi.
6. **AC-F13-09** — **Given** cán bộ mở ô lý do của thao tác "Đổi mức" hoặc "Duyệt", **When** ô hiện ra, **Then** dưới ô có lời nhắc "Không ghi họ tên, số điện thoại"; **When** cán bộ vẫn gõ "goi lai 0900000123 gap ba Lan, ko lien lac dc nua" rồi gửi, **Then** thao tác được nhận và không bản ghi nhật ký nào chứa chuỗi "0900000123".

---

### User Story 2 — Duyệt hàng chờ và bác bỏ có lý do [GĐ0] (Ưu tiên story: Cao)

**Vai trò người dùng**: cán bộ trực bàn xã (`truc_xa`), người chỉ huy (`chi_huy`)

Ca hệ thống không tự quyết (tin chia sẻ lại có dấu hiệu tính mạng, tin mâu thuẫn, trích xuất kém tin cậy)
vào hàng chờ duyệt. Cán bộ trực xem bằng chứng rồi giữ mức, chọn mức khác hoặc bác bỏ, luôn kèm lý do. Chỉ
người được bác bỏ; ca đã bác bỏ mà có tin mới cho thấy vẫn còn nguy hiểm thì tự mở lại. Ca đã xếp mức mà gọi
lại mới biết là tin sai thì người trực đưa vào hàng chờ duyệt bằng kết quả gọi lại "sai thông tin".

**Vì sao ưu tiên này**: duyệt và bác bỏ là bước "người quyết" trong demo (tin chia sẻ lại một video cũ). Bác
bỏ nhầm mà không mở lại được là rủi ro bỏ sót người thật.

**Kiểm thử độc lập**: tiếp nhận tin chia sẻ lại tổng hợp để có ca ở hàng chờ duyệt, gọi lệnh duyệt và bác
bỏ, rồi tiếp nhận tin mới cùng hộ; không cần điều động.

**Kịch bản chấp nhận**:

2. **AC-F13-02** — **Given** tác nhân là hệ thống, **When** cố đưa sự vụ vào `REJECTED`, **Then** bị chặn (I6).
3. **AC-F13-03** — **Given** sự vụ `REJECTED`, **When** một tin mới mâu thuẫn được gộp vào, **Then** sự vụ mở lại về `TRIAGED`.
4. **AC-F13-10** — **Given** tin chia sẻ lại "Mọi người xem video này, ông cụ ngồi trên nóc nhà kêu cứu ở Hòa Thịnh, nước cuồn cuộn. Share mạnh!" khiến hệ thống từ chối tự quyết và sự vụ ở `REVIEW` trong hàng chờ duyệt, **When** cán bộ trực chọn mức P3 với lý do "video cũ, đã xác minh", **Then** sự vụ về `TRIAGED`, quyết định mang tác nhân là người và sự vụ rời hàng chờ duyệt.
5. **AC-F13-11** — **Given** sự vụ đang ở hàng chờ duyệt với mức "chờ người duyệt", **When** người duyệt bác bỏ hoặc chọn mức với lý do chỉ gồm khoảng trắng, hoặc chọn "giữ mức" (tức giữ mức chờ người duyệt), **Then** thao tác bị từ chối, sự vụ vẫn ở `REVIEW` và vẫn trong hàng chờ duyệt, không có bản ghi chuyển trạng thái hay đổi mức nào.
6. **AC-F13-12** — **Given** sự vụ ở `TRIAGED` từ tin teencode "e oi nha t o thon 3 Hoa Thinh bi ngap r, cuu vs" mà khi gọi lại người nghe máy cho biết không có ai bị ngập, **When** cán bộ trực ghi kết quả gọi lại "sai thông tin", **Then** sự vụ chuyển `TRIAGED` → `REVIEW` với tác nhân là người đó và có mặt trong hàng chờ duyệt; **When** người duyệt bác bỏ kèm lý do "gọi lại: người nghe máy xác nhận không có ai bị ngập", **Then** sự vụ ở `REJECTED`.

---

### User Story 3 — Ghi kết quả gọi lại và ghim vị trí [GĐ0] (Ưu tiên story: Trung bình)

**Vai trò người dùng**: cán bộ trực bàn xã (`truc_xa`)

Cán bộ trực gọi lại người báo, ghi kết quả (còn nguy hiểm, đã an toàn, chưa liên lạc được, sai thông tin) và
ghim điểm chính xác trên bản đồ khi tin không có vị trí. Kết quả gọi lại thành bằng chứng có mã người gọi.
Không nghe máy không có nghĩa là tin giả, nên kết quả "chưa liên lạc được" không làm giảm mức hay đóng sự vụ.

**Vì sao ưu tiên này**: gọi lại là kiểm chứng duy nhất đặt được `CONFIRMED` (I2) và là cách gỡ ca thiếu vị
trí. Cả hai đã chạy; GĐ0 thêm kiểm thử khóa nguyên tắc "không nghe máy không phải tin giả" (#13 mục 6.2).

**Kiểm thử độc lập**: tiếp nhận tin của người thân báo hộ và tin thiếu vị trí, gọi lệnh ghi gọi lại và lệnh
ghim, rồi đọc trạng thái, mức, độ tin cậy và nhật ký.

**Kịch bản chấp nhận**:

1. **AC-F13-13** — **Given** sự vụ do người thân báo hộ bằng tin không dấu "Nha ba ngoai em o thon My Xuan, Hoa Thinh, Tay Hoa dang ket tren mai, ba 85 tuoi liet. Em o Sai Gon ko lien lac dc", **When** cán bộ trực ghi kết quả gọi lại "còn nguy hiểm" kèm ghi chú "còn kẹt", **Then** độ tin cậy của sự vụ lớn hơn 0,5; **When** sau đó cán bộ ghi "đã an toàn", **Then** sự vụ đóng ở `RESOLVED`.
2. **AC-F13-14** — **Given** sự vụ P1 chưa có cuộc gọi lại nào, **When** cán bộ trực ghi kết quả gọi lại "chưa liên lạc được", **Then** mức vẫn là P1, độ tin cậy không giảm, trạng thái không đổi và sự vụ không vào hàng chờ duyệt.
3. **AC-F13-15** — **Given** sự vụ ở `NEED_INFO` vì tin "cứu với nước lên nhanh quá có em bé 2 tháng" không có vị trí, **When** cán bộ trực ghim điểm 12.889, 109.257 trong địa bàn, **Then** sự vụ đi tiếp tới `TRIAGED`.
4. **AC-F13-16** — **Given** địa bàn hoạt động là tỉnh Đắk Lắk, **When** cán bộ trực ghim điểm 21.0285, 105.8542 (Hà Nội), **Then** thao tác bị từ chối với thông báo "Điểm nằm ngoài địa bàn: chọn lại", vị trí và trạng thái sự vụ không đổi, và điểm vừa chọn vẫn hiện trên bản đồ để chọn lại.

---

### User Story 4 — Sự vụ P1 thiếu đội không thành ngõ cụt [GĐ0] (Ưu tiên story: Cao)

**Vai trò người dùng**: cán bộ trực bàn xã (`truc_xa`), người chỉ huy (`chi_huy`)

Khi số đội không đủ cho mọi ca P1, ca chưa có đội phải ở lại hàng chờ của xã, vẫn để người thao tác (đổi mức,
gọi lại, ghim vị trí) và được xét lại ở lần đề xuất kế tiếp. Mã ở commit đối chiếu tự đẩy ca đó sang trạng
thái "đã đề nghị cấp trên hỗ trợ", từ đó không còn lối ra nào ngoài giao đội trực tiếp, nên ca bị kẹt. Bản
sửa ở bước đề xuất và điều kiện vào trạng thái đó do F01 làm trọn ở GĐ0 (spec F03 không nhận phần này); F13 kiểm
rằng người vẫn thao tác được trên ca đó.

**Vì sao ưu tiên này**: một trong ba lỗi an toàn phải sửa trước 16:00 11/12 (#13 mục 5, mục 10 giao cho F01
và F13); lỗi lộ ra trong demo khi tiêm một tin P1 mới sau lần duyệt điều động đầu tiên.

**Kiểm thử độc lập**: dựng một đội và hai ca P1, yêu cầu đề xuất, rồi gọi các lệnh của người trên ca chưa có đội.

**Kịch bản chấp nhận**:

1. **AC-F13-17** — **Given** chỉ còn một đội sẵn sàng mà có hai sự vụ P1 ở `TRIAGED`, **When** cán bộ trực yêu cầu đề xuất điều động, **Then** sự vụ P1 chưa có đội vẫn ở `TRIAGED` (không tự chuyển `ESCALATED`), và đổi mức có lý do, ghi kết quả gọi lại, ghim vị trí trên sự vụ đó đều thực hiện được, mỗi thao tác có bản ghi nhật ký mang mã người.

---

### User Story 5 — Đánh giá độc lập trước cho ca có thể là P1 [GĐ1] (Ưu tiên story: Cao)

**Vai trò người dùng**: cán bộ trực bàn xã (`truc_xa`), người chỉ huy (`chi_huy`); người đánh giá nội bộ đọc
thống kê bất đồng

Với ca có thể là P1, cán bộ trực xem tin gốc, vị trí và bằng chứng rồi chọn mức của mình trước; chỉ sau đó
đề xuất của máy (mức, điểm, lý do) mới hiện ra. Chỗ người và máy khác nhau được tô nổi; người giữ mức của mình
hoặc theo máy. Độ tin cậy của đề xuất hiện bằng màu kèm độ chính xác nền của mô hình đo trên tập giữ riêng. Tỷ
lệ bất đồng được thống kê để đội biết người có đang bị máy dẫn hay không.

**Vì sao ưu tiên này**: hiến pháp nguyên tắc I bắt buộc từ GĐ1; thiên lệch tự động hóa làm người làm theo gợi
ý sai (báo cáo mục 6.4), và đây là đóng góp đội định đo ở Chung kết.

**Kiểm thử độc lập**: bật chế độ đánh giá độc lập, tiếp nhận vài ca tổng hợp có và không có dấu hiệu tính
mạng, đọc dữ liệu gửi tới bàn trực trước và sau khi người chọn mức.

**Kịch bản chấp nhận**:

4. **AC-F13-04** — **Given** ca có thể là P1 ở GĐ1, **When** cán bộ mở sự vụ, **Then** đề xuất AI bị ẩn cho tới khi cán bộ chọn mức của mình, và tỷ lệ bất đồng được thống kê.
5. **AC-F13-18** — **Given** chế độ đánh giá độc lập đang bật và sự vụ thuộc nhóm "có thể là P1", **When** bàn trực tải hàng đợi, mở chi tiết, đọc nhật ký của sự vụ hoặc nhận cập nhật trực tiếp trước khi cán bộ chọn mức, **Then** dữ liệu gửi tới bàn trực không chứa mức, điểm khẩn cấp hay lý do do hệ thống đề xuất (chỉ có tin gốc đã che, vị trí, bằng chứng), và các sự vụ này đứng đầu hàng đợi trong nhóm "Chờ bạn đánh giá", sắp theo thời gian chờ.
6. **AC-F13-19** — **Given** cán bộ chọn P2 còn hệ thống đề xuất P1, **When** đề xuất hiện ra, **Then** chỗ bất đồng được tô nổi, cán bộ phải chọn giữ mức của mình (bắt buộc lý do vì đây là hạ P1) hoặc theo đề xuất, và nhật ký ghi cả mức độc lập, mức đề xuất và mức cuối.
7. **AC-F13-20** — **Given** đề xuất của hệ thống hiện ra sau khi cán bộ chọn mức, **When** hiển thị, **Then** có màu độ tin cậy theo ba bậc và dòng "Độ chính xác nền trên tập đánh giá" lấy từ kết quả đo trên tập giữ riêng kèm ngày đo và cỡ mẫu; khi chưa có số đo thì dòng đó ghi "chưa đo" và không hiện con số nào.
8. **AC-F13-29** — **Given** chế độ đánh giá độc lập đang tắt và bàn trực đang có sự vụ, **When** người chỉ huy bật chế độ kèm lý do giữa ca trực, **Then** các sự vụ đang có giữ nguyên hiển thị, sự vụ có thể là P1 tạo sau đó bị che đề xuất; vai khác bật hoặc tắt thì bị từ chối; thiếu lý do thì bị từ chối; mỗi lần bật, tắt có một bản ghi nhật ký; khi tắt, mọi sự vụ hiện đủ lại.

---

### User Story 6 — Nút dừng toàn bộ tự động hóa [GĐ1] (Ưu tiên story: Cao)

**Vai trò người dùng**: cán bộ trực bàn xã (`truc_xa`) và người chỉ huy (`chi_huy`) bấm dừng; chỉ người chỉ
huy bật lại

Khi thấy máy đề xuất sai hàng loạt (ví dụ một đợt tin đồn "vỡ đập"), người trực bấm một nút để dừng mọi đề
xuất của máy. Hệ thống không bỏ tin nào: tin vẫn được lưu, che dữ liệu cá nhân, người dân vẫn nhận mẫu tin "đã
nhận", và tin vào hàng đợi thủ công có cấu trúc. Chỉ người chỉ huy được bật lại, kèm lý do.

**Vì sao ưu tiên này**: hiến pháp nguyên tắc I; đề án cần "kịch bản kiểm thử nút dừng" làm bằng chứng con
người luôn can thiệp được.

**Kiểm thử độc lập**: bấm dừng, tiếp nhận tin mới, yêu cầu đề xuất điều động, đếm lời gọi mô hình; rồi bật lại
bằng hai vai trò.

**Kịch bản chấp nhận**:

1. **AC-F13-21** — **Given** hệ thống đang chạy ở bất kỳ chế độ vận hành nào, **When** cán bộ trực hoặc người chỉ huy bấm "Dừng tự động hóa" kèm lý do, **Then** trong ≤ 5 giây [Mục tiêu] mọi bàn trực hiện nhãn "Tự động hóa: ĐÃ DỪNG", từ lúc đó không có lời gọi mô hình ngôn ngữ, không có mức ưu tiên đề xuất hay phương án điều động mới do hệ thống sinh, và nhật ký có một bản ghi dừng mang mã người bấm.
2. **AC-F13-22** — **Given** tự động hóa đã dừng, **When** tin không dấu "cuu voi nuoc len toi noc roi, nha o thon Phu Hiep" đến, **Then** tin được lưu, có mã phiếu, số điện thoại đã che, người dân nhận mẫu tin "đã nhận" đã duyệt sẵn, và tin vào hàng đợi thủ công sắp theo giờ đến, có cờ "dấu hiệu tính mạng theo quy tắc" nhưng không có mức đề xuất; không tin nào bị bỏ.
3. **AC-F13-23** — **Given** tự động hóa đã dừng và trong lúc dừng người trực đã tự đặt mức cho vài sự vụ, **When** cán bộ trực bấm "Bật lại", **Then** bị chặn; **When** người chỉ huy bật lại kèm lý do, **Then** hệ thống xếp lại các sự vụ tồn đọng nhưng không ghi đè mức do người đã chọn, và nhật ký có bản ghi bật lại.

---

### User Story 7 — Lối ra của người cho sự vụ đã đề nghị cấp trên hỗ trợ [GĐ1] (Ưu tiên story: Trung bình)

**Vai trò người dùng**: người chỉ huy (`chi_huy`); cán bộ trực (`truc_xa`) ghi kết quả gọi lại

Từ GĐ1 người chỉ huy được đề nghị cấp trên hỗ trợ cho một ca (lệnh thuộc F14). Khi đội xã rảnh trở lại hoặc
người dân đã an toàn, người chỉ huy phải đưa được ca đó về hàng chờ xã hoặc đóng nó. Hai chuyển trạng thái này
do F01 thêm vào bảng; F13 làm lệnh và giao diện.

**Vì sao ưu tiên này**: không có lối ra thì lỗi ngõ cụt quay lại ngay khi lệnh đề nghị cấp trên hỗ trợ có mặt.

**Kiểm thử độc lập**: dựng một sự vụ ở `ESCALATED`, gọi hai lệnh với các vai trò khác nhau.

**Kịch bản chấp nhận**:

1. **AC-F13-24** — **Given** sự vụ ở `ESCALATED`, **When** người chỉ huy bấm "Trả về hàng chờ xã" kèm lý do, **Then** sự vụ về `TRIAGED` với tác nhân là người đó và có mặt trong lần đề xuất điều động kế tiếp; **When** cán bộ trực ghi kết quả gọi lại "đã an toàn" trên một sự vụ `ESCALATED`, **Then** sự vụ chuyển `RESOLVED`; **When** cán bộ trực bấm "Trả về hàng chờ xã" hoặc tác nhân hệ thống thử một trong hai chuyển này, **Then** bị chặn.

---

### User Story 8 — Sửa trường, tách và gộp sự vụ [GĐ1] (Ưu tiên story: Trung bình)

**Vai trò người dùng**: cán bộ trực bàn xã (`truc_xa`), người chỉ huy (`chi_huy`)

Sau khi gọi lại, cán bộ trực sửa số người, nhóm dễ tổn thương và loại nguy hiểm mà trích xuất ghi sai. Khi hệ
thống gộp nhầm hai hộ trong cùng một thôn (thường do một người báo hộ cho nhiều nhà), cán bộ tách ra; khi hệ
thống chưa gộp hai sự vụ của cùng một hộ, cán bộ gộp lại. Tin gốc không bao giờ bị sửa.

**Vì sao ưu tiên này**: gộp nhầm hai hộ trong một thôn là lỗi đã biết của bước gộp trùng (F09); tách là lối
sửa của người. Danh mục ghi "Sửa trường" và "Tách và Gộp" trong mô tả F13, ghi "sửa" trong phạm vi GĐ0, và bản
idea #13 mục 3 ghi "gộp, tách" cho cán bộ trực ở GĐ0. Phần này đề xuất lùi sang GĐ1 vì không vừa giờ trước 16:00 11/12; đây là thu hẹp phạm vi GĐ0 chờ Vai A duyệt
(xem Giả định).

**Kiểm thử độc lập**: dựng sự vụ gộp tin của hai hộ rồi gọi lệnh tách; dựng hai sự vụ cùng hộ rồi gọi lệnh
gộp; gọi lệnh sửa trường trên một sự vụ P1.

**Kịch bản chấp nhận**:

1. **AC-F13-25** — **Given** sự vụ có số người là 2 do trích xuất, **When** cán bộ trực sửa thành 5 người và thêm nhóm "người già" kèm lý do "gọi lại: 5 người, có ông 80 tuổi", **Then** sự vụ được xếp lại theo giá trị mới, tin gốc không đổi, nhật ký ghi giá trị cũ, giá trị mới, lý do và mã người sửa; **When** việc sửa làm công thức cho mức thấp hơn ở một sự vụ đang P1, **Then** mức vẫn là P1.
2. **AC-F13-26** — **Given** một sự vụ gộp nhầm tin của hai hộ khác nhau trong cùng thôn do cùng một người báo hộ, **When** cán bộ trực chọn tin của hộ thứ hai và bấm "Tách" kèm lý do, **Then** có sự vụ mới với mã phiếu mới chứa đúng các tin đã chọn, cả hai sự vụ được xếp lại, sự vụ cũ giữ mã phiếu cũ, nhật ký có một bản ghi tách nêu các tin chuyển đi và mã người tách, và hệ thống không tự gộp lại hai sự vụ này.
3. **AC-F13-27** — **Given** hai sự vụ cùng một hộ mà hệ thống chưa gộp, **When** cán bộ trực chọn gộp kèm lý do, **Then** sự vụ đích chứa mọi tin của cả hai, mức không thấp hơn mức cao hơn của hai sự vụ, sự vụ nguồn rời hàng đợi và mang ghi chú "đã gộp vào" sự vụ đích, mã phiếu của sự vụ nguồn tra cứu ra trạng thái của sự vụ đích, và nhật ký có một bản ghi gộp.

---

### User Story 9 — Nhãn có quản trị từ mỗi lần sửa của người [GĐ1] (Ưu tiên story: Thấp)

**Vai trò người dùng**: người đánh giá và người gán nhãn nội bộ; quản trị viên (`quan_tri`)

Mỗi lần người đổi mức, bác bỏ, sửa trường, tách hay gộp là một nhãn có quản trị: biết máy đề xuất gì, người
chọn gì, vì sao, ai chọn và theo phiên bản bộ quy tắc nào. Người đánh giá xuất được tập nhãn này để đo mức khớp
giữa máy và người, nhưng không trộn vào tập kiểm thử đóng băng.

**Vì sao ưu tiên này**: cần cho chỉ số "mức khớp giữa đề xuất AI và quyết định của người"; ở GĐ1 chỉ cần
xuất được, chưa dùng để chỉnh quy tắc hay mô hình.

**Kiểm thử độc lập**: phát lại kịch bản S1, thực hiện vài thao tác của người, xuất tập nhãn và đọc từng dòng.

**Kịch bản chấp nhận**:

1. **AC-F13-28** — **Given** một phiên phát lại S1 có các lần đổi mức, bác bỏ, sửa trường của người, **When** người đánh giá xuất tập nhãn vận hành, **Then** mỗi lần sửa là đúng một dòng có giá trị máy đề xuất, giá trị người chọn, lý do đã che dữ liệu cá nhân, mã người (không họ tên), phiên bản bộ quy tắc và mô hình; tập được ghi "nhãn vận hành, chưa rà" và bộ đánh giá từ chối nạp tập này vào tập kiểm thử đóng băng.

---

### Trường hợp biên (Edge Cases)

- **Lý do không dấu, teencode, tên đơn vị hành chính cũ** ("goi lai roi, da so tan len UBND xa Hoa Thinh
  cu"): nhận như mọi lý do; chỉ kiểm không rỗng sau khi cắt khoảng trắng. Lý do không bao giờ được dùng để
  đổi mức hay phân loại tự động.
- **Lý do chứa số điện thoại hoặc họ tên**: giao diện nhắc trước; số điện thoại bị che trước khi ghi nhật ký
  (F02). Tên viết thường không dấu có thể lọt: giới hạn đã biết, ghi ở F02.
- **Bấm hai lần**: lần duyệt thứ hai bị từ chối "sự vụ không ở hàng chờ duyệt"; giao diện tắt lựa chọn trùng
  mức hiện tại, và lệnh đổi sang đúng mức hiện tại gửi thẳng tới máy chủ bị từ chối, không sinh bản ghi.
- **Hai người thao tác cùng lúc trên một sự vụ**: các lệnh chạy lần lượt; lệnh sau áp lên trạng thái mới nhất
  và bàn trực cập nhật lại. Kiểm phiên bản trước khi áp lệnh là việc của GĐ2 (Ngoài phạm vi).
- **Ca đang chờ duyệt thì gọi lại "đã an toàn"**: sự vụ đóng ở `RESOLVED` và rời hàng chờ duyệt; luồng duyệt
  đang chờ của ca đó không còn áp dụng.
- **Đã xác nhận rồi lại "chưa liên lạc được"**: mức P1 không đổi. Độ tin cậy hiện chỉ tính theo cuộc gọi lại
  gần nhất nên rơi về mức "chưa gọi"; có nên giữ xác nhận cũ hay không là câu hỏi của F10.
- **Ca đã bác bỏ nhận tin "đã an toàn"**: không mở lại; sự vụ vẫn `REJECTED`.
- **Gọi lại "sai thông tin" khi sự vụ không ở `TRIAGED`** (ví dụ đã có phương án điều động): chỉ ghi bằng
  chứng, không đổi trạng thái; người chỉ huy từ chối phương án rồi xử lý ở hàng chờ.
- **Sự vụ P1 thiếu đội và I4**: ca ở lại `TRIAGED` nên vẫn được cảnh báo P1 quá hạn. Ca còn ở `ESCALATED` từ
  dữ liệu cũ vẫn hiện trong hàng đợi và vẫn nhận gọi lại, ghim vị trí, đổi mức cho tới khi GĐ1 có lối ra.
- **Mất mạng giữa chừng**: mọi thao tác của F13 chạy trên máy chủ cục bộ, không cần Internet; bàn trực mất kết
  nối tới máy chủ thì nút gửi báo lỗi tiếng Việt và không giả là đã gửi.
- **Đổi vai trò demo giữa phiên**: giao diện ẩn hoặc hiện thao tác theo vai trò mới ngay; máy chủ vẫn là nơi
  quyết định quyền.
- **Thứ tự hàng đợi khi đánh giá độc lập (GĐ1)**: nhóm "Chờ bạn đánh giá" đứng trên mọi mức; trong nhóm sắp
  theo thời gian chờ, không theo điểm của máy, để thứ tự không để lộ mức đề xuất.
- **Dừng tự động hóa khi đang có phương án chờ duyệt (GĐ1)**: phương án đang chờ không bị hủy, người chỉ huy
  vẫn duyệt hoặc từ chối được; chỉ không sinh phương án mới.

## Yêu cầu (Requirements) *(bắt buộc)*

### Yêu cầu chức năng (Functional Requirements)

- **FR-001**: Hệ thống PHẢI cho cán bộ trực và người chỉ huy đổi mức một sự vụ sang P1, P2 hoặc P3 kèm lý do; hạ từ P1 mà lý do rỗng hoặc chỉ gồm khoảng trắng thì PHẢI bị từ chối kèm thông báo tiếng Việt có mã luật (AC-F13-01, AC-F13-05).
- **FR-002**: Mỗi lần đổi mức của người PHẢI sinh đúng một bản ghi nhật ký có mức cũ, mức mới, lý do, mã người và vai trò; thao tác bị từ chối thì không có bản ghi đổi mức (AC-F13-01, AC-F13-05).
- **FR-003**: Lần xếp lại tự động KHÔNG ĐƯỢC đổi mức do người đã chọn xuống thấp hơn, và chỉ được nâng mức của người lên P1 khi tin mới mang dấu hiệu tính mạng chưa có lúc người quyết, kèm ghi chú hiển thị cho người trực (AC-F13-06).
- **FR-004**: Hệ thống KHÔNG ĐƯỢC tự hạ P1; khi đang giữ sàn P1, bàn trực PHẢI thấy lý do "hệ thống đề xuất hạ mức, chờ người quyết" và người hạ bằng thao tác đổi mức có lý do (AC-F13-07).
- **FR-005**: Chỉ vai trò `truc_xa` và `chi_huy` được đổi mức và bác bỏ; giao diện KHÔNG ĐƯỢC hiện thẻ "Đổi mức" và "Duyệt" cho vai trò khác (AC-F13-08).
- **FR-006**: Ô lý do của "Đổi mức" và "Duyệt" PHẢI có lời nhắc "Không ghi họ tên, số điện thoại"; số điện thoại trong lý do không được xuất hiện trong nhật ký (AC-F13-09).
- **FR-007**: Chỉ người được đưa sự vụ vào `REJECTED`, chỉ từ hàng chờ duyệt (AC-F13-02).
- **FR-008**: Mọi lý do của người (đổi mức, duyệt, bác bỏ) PHẢI không rỗng sau khi cắt khoảng trắng; người duyệt KHÔNG ĐƯỢC giữ mức "chờ người duyệt"; thao tác bị từ chối thì sự vụ giữ nguyên trạng thái và vị trí trong hàng chờ (AC-F13-11).
- **FR-009**: Tin mới gộp vào một sự vụ `REJECTED` mà không báo "đã an toàn" PHẢI mở lại sự vụ về `TRIAGED`; tin báo "đã an toàn" thì không mở lại (AC-F13-03).
- **FR-010**: Người duyệt PHẢI chọn được giữ mức (khi mức hiện tại là P1, P2 hoặc P3), chọn mức khác hoặc bác bỏ; sau quyết định sự vụ rời hàng chờ duyệt (AC-F13-10).
- **FR-011**: Ghi kết quả gọi lại "sai thông tin" trên sự vụ `TRIAGED` PHẢI đưa sự vụ vào hàng chờ duyệt với tác nhân là người ghi (AC-F13-12).
- **FR-012**: Kết quả gọi lại PHẢI thành bằng chứng mang mã người gọi; kết quả "chưa liên lạc được" KHÔNG ĐƯỢC làm giảm mức, giảm độ tin cậy so với lúc chưa gọi, đổi trạng thái hay đưa sự vụ vào hàng chờ duyệt (AC-F13-13, AC-F13-14).
- **FR-013**: Ghim vị trí PHẢI đưa sự vụ thiếu vị trí đi tiếp và ghi nhật ký; điểm ghim ngoài địa bàn hoạt động PHẢI bị từ chối với thông báo tiếng Việt, sự vụ không đổi và điểm vừa chọn vẫn hiện (AC-F13-15, AC-F13-16).
- **FR-014**: Sự vụ P1 chưa có đội sau một lần đề xuất PHẢI ở lại hàng chờ của xã và mọi thao tác của người trên nó vẫn dùng được (AC-F13-17).
- **FR-015**: Từ GĐ1, khi bật chế độ đánh giá độc lập, dữ liệu gửi tới bàn trực KHÔNG ĐƯỢC chứa mức, điểm khẩn cấp hay lý do do máy đề xuất cho ca có thể là P1 cho tới khi người đó chọn mức của mình (AC-F13-04, AC-F13-18).
- **FR-016**: Từ GĐ1, hệ thống PHẢI tô nổi chỗ người và máy bất đồng, ghi cả mức độc lập, mức đề xuất và mức cuối, và thống kê tỷ lệ bất đồng ở dạng tổng hợp kèm cỡ mẫu (AC-F13-04, AC-F13-19).
- **FR-017**: Từ GĐ1, độ tin cậy của đề xuất PHẢI hiện bằng màu kèm độ chính xác nền đo trên tập giữ riêng; chưa có số đo thì ghi "chưa đo" (AC-F13-20).
- **FR-018**: Từ GĐ1, cán bộ trực và người chỉ huy PHẢI dừng được toàn bộ đề xuất của máy bằng một thao tác; khi dừng, không tin nào bị bỏ và nhãn trạng thái tự động hóa hiện trên mọi bàn trực (AC-F13-21, AC-F13-22).
- **FR-019**: Từ GĐ1, chỉ người chỉ huy được bật lại tự động hóa, kèm lý do; khi bật lại, mức do người đặt trong lúc dừng được giữ (AC-F13-23).
- **FR-020**: Từ GĐ1, người chỉ huy PHẢI trả được sự vụ `ESCALATED` về hàng chờ xã, và người ghi "đã an toàn" PHẢI đóng được sự vụ đó; tác nhân hệ thống không làm được hai việc này (AC-F13-24).
- **FR-021**: Từ GĐ1, người PHẢI sửa được số người, nhóm dễ tổn thương và loại nguy hiểm kèm lý do; tin gốc không đổi và việc sửa không hạ được P1 (AC-F13-25).
- **FR-022**: Từ GĐ1, người PHẢI tách được tin khỏi một sự vụ thành sự vụ mới có mã phiếu mới; hệ thống không tự gộp lại cặp đã tách (AC-F13-26).
- **FR-023**: Từ GĐ1, người PHẢI gộp được hai sự vụ; mức kết quả không thấp hơn mức cao hơn của hai sự vụ; mã phiếu cũ vẫn tra cứu được (AC-F13-27).
- **FR-024**: Từ GĐ1, mỗi lần sửa của người PHẢI xuất được thành đúng một nhãn vận hành đã che dữ liệu cá nhân, tách khỏi tập kiểm thử đóng băng (AC-F13-28).
- **FR-025**: Mọi thao tác của F13 PHẢI chạy ở chế độ OFFLINE; thao tác bị chặn thì không đổi gì và hiện thông báo tiếng Việt có dấu (AC-F13-05, AC-F13-08, AC-F13-16, AC-F13-21).
- **FR-026**: Từ GĐ1, chỉ người chỉ huy được bật hoặc tắt chế độ đánh giá độc lập lúc hệ thống đang chạy, PHẢI ghi lý do, và chế độ chỉ áp cho sự vụ tạo sau khi bật (AC-F13-29).

### Thực thể chính (Key Entities)

- **Quyết định xếp mức của người** (`TriageDecision` với tác nhân là người): mức do người chọn, lý do ghi đè;
  vẫn giữ điểm và bằng chứng do máy tính để so sánh.
- **Lệnh của người**: đổi mức; duyệt (giữ mức, chọn mức khác, bác bỏ); ghi gọi lại; ghim vị trí. GĐ1 thêm đánh
  giá độc lập, dừng và bật lại tự động hóa, trả về hàng chờ xã, sửa trường, tách, gộp.
- **Hành động đề nghị** (`ProposedAction`): đổi mức và đặt trạng thái `REJECTED` đi qua lá chắn chính sách.
- **Bản ghi nhật ký** (`DecisionLogEntry`): một bản ghi cho mỗi quyết định và mỗi chuyển trạng thái.
- **Bằng chứng gọi lại** (`EvidenceItem` loại gọi lại) và **vị trí ghim** (`Location` độ phân giải tọa độ).
- **Đánh giá độc lập**, **công tắc tự động hóa**, **nhãn vận hành** (GĐ1): xem bảng hợp đồng.

## Hợp đồng dữ liệu vào/ra

| Hướng | Hợp đồng | Trường dùng tới | Validator ngữ nghĩa cần có |
|---|---|---|---|
| Vào | `Incident` (vai trò `VerifiedIncident`) | trạng thái, mức hiện tại, luật đã kích hoạt, bằng chứng, vị trí, các tin đã gộp | chỉ đọc; đổi trạng thái đi qua hàm chuyển của F01 |
| Vào | `ReviewDecision` (mới) — hiện là mô hình của lớp dịch vụ | thao tác (giữ mức, chọn mức khác, bác bỏ), mức, lý do | lý do không rỗng sau khi cắt khoảng trắng; chọn mức khác thì mức thuộc P1, P2, P3 |
| Vào | Lệnh đổi mức, ghi gọi lại, ghim vị trí | mức và lý do; kết quả gọi lại và ghi chú; tọa độ | lý do không rỗng sau khi cắt khoảng trắng; tọa độ trong địa bàn hoạt động (kiểm tra vùng của F01) |
| Ra | `TriageDecision` (bản của người) | mức, tác nhân quyết là người, lý do ghi đè, lý do hiển thị | quyết định của người phải có lý do (đã có); P1 do người đặt không cần luật tính mạng (đã có) |
| Ra | `ProposedAction` | đổi mức (mức cũ, mức mới, lý do); đặt trạng thái bác bỏ (luật đã kích hoạt) | tác nhân và vai trò bắt buộc với hành động của người |
| Ra | `PolicyVerdict` | mã luật, kết quả, lý do tiếng Việt | hiển thị nguyên văn cho người trực khi bị chặn |
| Ra | `DecisionLogEntry` | đổi mức, chuyển trạng thái, gọi lại, ghim vị trí; mã người, vai trò, lý do đã che | đúng một bản ghi cho mỗi quyết định; không chứa số điện thoại thô (F02) |
| Ra | `EvidenceItem` | loại gọi lại, kết quả, mã người gọi, thời điểm | chỉ loại gọi lại mới có kết quả gọi lại (đã có) |
| Ra | `Location` | tọa độ ghim, độ phân giải tọa độ | trong địa bàn hoạt động |
| Ra (GĐ1) | `BlindAssessment` (mới) | sự vụ, mức độc lập, mã người, thời điểm; mức đề xuất và mức cuối ghi sau khi hiện | mức độc lập thuộc P1, P2, P3; ghi trước khi đề xuất được gửi tới người đó |
| Ra (GĐ1) | `AutomationSwitch` (mới) | trạng thái dừng hoặc chạy, mã người, vai trò, lý do, thời điểm | chỉ `chi_huy` bật lại; lý do không rỗng |
| Ra (GĐ1) | `OverrideLabel` (mới) | loại sửa, giá trị máy, giá trị người, lý do đã che, mã người, phiên bản | không có họ tên hay số điện thoại; gắn nhãn "chưa rà" |

## Trạng thái nghiệp vụ chạm tới

| Từ | Sang | Tác nhân được phép | Ghi chú |
|---|---|---|---|
| `REVIEW` | `TRIAGED` | người (`truc_xa`, `chi_huy`) | duyệt: giữ mức hoặc chọn mức khác, kèm lý do |
| `REVIEW` | `REJECTED` | người (`truc_xa`, `chi_huy`), có lý do | I6; POL-005 (giới hạn vai trò do F18 thêm) |
| `REJECTED` | `TRIAGED` | hệ thống | tin mới mâu thuẫn được gộp vào (AC-F13-03) |
| `TRIAGED` | `REVIEW` | người ghi gọi lại "sai thông tin"; hệ thống khi từ chối tự quyết | đã có (AC-F13-12) |
| `NEED_INFO` | `NORMALISED` | người ghim vị trí | rồi `CLUSTERED`, `UNCONFIRMED` và xếp mức (AC-F13-15) |
| `UNCONFIRMED` | `CONFIRMED` | người ghi gọi lại "còn nguy hiểm" | I2 |
| `STALE` | `TRIAGED` | người ghi gọi lại "còn nguy hiểm" | |
| `TRIAGED` | `STALE` | người ghi gọi lại "đã an toàn" | đi tiếp `STALE` → `RESOLVED` trong cùng thao tác |
| `STALE` | `RESOLVED` | người ghi gọi lại "đã an toàn" | |
| `ESCALATED` | `TRIAGED` | người chỉ huy (GĐ1) | chuyển mới do F01 thêm; F13 làm lệnh "Trả về hàng chờ xã" |
| `ESCALATED` | `RESOLVED` | người (GĐ1) | chuyển mới do F01 thêm; qua gọi lại "đã an toàn" |

## Bất biến liên quan

| Mã | Tính năng giữ bất biến thế nào | Kịch bản chứng minh |
|---|---|---|
| AG4 | Chỉ người có vai trò `truc_xa` hoặc `chi_huy` hạ được P1, bắt buộc lý do; mọi lần ghi đè có bản ghi | AC-F13-01, AC-F13-05, AC-F13-07, AC-F13-08 |
| I3 | P1 chỉ do người hạ, kèm lý do; xếp lại tự động không hạ mức của người hay P1 của máy; gọi lại không nghe máy không làm rơi ca P1 | AC-F13-01, AC-F13-06, AC-F13-07, AC-F13-14, AC-F13-25 |
| I6 | Chỉ người đưa sự vụ vào `REJECTED`, chỉ từ hàng chờ duyệt, có lý do không rỗng; tin mới mâu thuẫn mở lại | AC-F13-02, AC-F13-03, AC-F13-11, AC-F13-12 |
| I7 | Mỗi chuyển trạng thái do người gây ra sinh đúng một bản ghi; mỗi quyết định của người (đổi mức, gọi lại, ghim, dừng) có bản ghi riêng | AC-F13-01, AC-F13-05, AC-F13-17, AC-F13-21 |
| I2 | Chỉ gọi lại thành công mới đưa sự vụ vào `CONFIRMED` | AC-F13-13 |
| I1 | F13 không giao đội; trả sự vụ về hàng chờ xã không đi thẳng tới `ASSIGNED` | AC-F13-24 |
| AG5 | Mọi thao tác đổi trạng thái đi qua hàm chuyển trung tâm, không gán thẳng trạng thái | AC-F13-12, AC-F13-17, AC-F13-24 |
| AG7 | Mọi thao tác chạy OFFLINE; nhãn chế độ và nhãn tự động hóa hiện trên bàn trực | AC-F13-21, AC-F13-22 |
| AG8 | Độ chính xác nền chỉ hiện khi đã đo trên tập giữ riêng; tỷ lệ bất đồng báo kèm cỡ mẫu | AC-F13-04, AC-F13-20 |

## Vai trò của LLM

- **LLM làm**: không tham gia quyết định nào của F13. Lý do do mô hình viết (thuộc F11) chỉ được hiển thị như
  một phần đề xuất của máy, kèm nhãn nguồn `live`, `cached` hoặc `rules`; ở GĐ1 nó bị ẩn tới khi người chọn
  mức với ca có thể là P1.
- **LLM không làm**: không đổi mức, không bác bỏ, không mở hay đóng hàng chờ duyệt, không sửa trường, không tách
  hay gộp sự vụ, không viết hay sửa lý do của người. Lý do và ghi chú do người gõ không được gửi tới mô hình đặt
  ở nước ngoài.
- **Khi LLM hỏng hoặc vắng**: F13 chạy nguyên vẹn vì không phụ thuộc mô hình; đề xuất của máy dùng lý do theo
  mẫu (F11). Từ GĐ1, nút dừng tự động hóa chặn mọi lời gọi mô hình cho tới khi người chỉ huy bật lại.

## Hành động có hậu quả và người phê duyệt

| Hành động | Vai trò phê duyệt | Điểm dừng chờ duyệt | Mã luật chính sách | Bản ghi nhật ký |
|---|---|---|---|---|
| Hạ mức P1 | `truc_xa` hoặc `chi_huy`, bắt buộc lý do | lệnh đổi mức hoặc lệnh duyệt của chính người đó (lệnh là quyết định) | POL-001 (giới hạn vai trò do F18 thêm) | bản ghi đổi mức: mức cũ, mức mới, lý do đã che, mã người, vai trò |
| Nâng mức hoặc đổi giữa P2 và P3 | `truc_xa` hoặc `chi_huy`, kèm lý do | lệnh đổi mức hoặc lệnh duyệt | POL-001 cho phép | bản ghi đổi mức |
| Bác bỏ sự vụ | `truc_xa` hoặc `chi_huy`, bắt buộc lý do | điểm dừng của luồng duyệt (sự vụ ở `REVIEW`) | POL-005 | bản ghi chuyển `REVIEW` sang `REJECTED` kèm lý do đã che |
| Đóng sự vụ vì đã an toàn (gửi mẫu tin xác nhận an toàn cho người dân) | `truc_xa` hoặc `chi_huy` sau cuộc gọi lại | lệnh ghi gọi lại; tin dùng mẫu đã duyệt sẵn | POL-002 | bản ghi gọi lại, các bản ghi chuyển trạng thái, bản ghi hộp thư đi |
| Ghim vị trí (nơi đội sẽ tới) | `truc_xa` hoặc `chi_huy` | lệnh ghim | kiểm tra vùng hoạt động của F01 | bản ghi ghim vị trí mang mã người |
| Dừng tự động hóa (GĐ1) | `truc_xa` hoặc `chi_huy`, kèm lý do | lệnh dừng, có hiệu lực ngay | luật mới, mã do F18 cấp | bản ghi dừng |
| Bật lại tự động hóa (GĐ1) | chỉ `chi_huy`, bắt buộc lý do | lệnh bật lại | luật mới, mã do F18 cấp | bản ghi bật lại |
| Trả sự vụ `ESCALATED` về hàng chờ xã (GĐ1) | chỉ `chi_huy`, kèm lý do | lệnh trả về | chặn ở hàm chuyển (F01) | bản ghi chuyển `ESCALATED` sang `TRIAGED` |
| Tách, gộp, sửa trường (GĐ1) | `truc_xa` hoặc `chi_huy`, kèm lý do | lệnh tách, gộp, sửa | không hạ P1 (POL-001) | bản ghi tách, gộp, sửa trường |
| Xuất tập nhãn vận hành (GĐ1) | `quan_tri` hoặc người đánh giá nội bộ; chỉ dùng nội bộ | lệnh xuất | không áp dụng: tệp không ra ngoài hệ thống, lý do đã che | bản ghi xuất: số dòng, phiên bản |

## Hành vi theo chế độ vận hành

| Chế độ | Hành vi | Nhãn hiển thị |
|---|---|---|
| ONLINE | Mọi thao tác như mô tả, chạy trên máy chủ cục bộ của xã, không gọi dịch vụ ngoài; đề xuất của máy hiển thị kèm nhãn nguồn | nhãn chế độ `ONLINE`; nhãn nguồn `live`, `cached` hoặc `rules`; GĐ1 thêm "Tự động hóa: ĐANG CHẠY" hoặc "ĐÃ DỪNG" |
| DEGRADED | Như ONLINE; thao tác của người không bao giờ phải chờ mô hình; đề xuất có thể chỉ có lý do theo mẫu | nhãn chế độ `DEGRADED`; nhãn nguồn `rules` hoặc `cached` |
| OFFLINE | Như ONLINE; toàn bộ thao tác, đánh giá độc lập và nút dừng chạy khi không có Internet | nhãn chế độ `OFFLINE`; nhãn nguồn `cached` hoặc `rules` |

## Dữ liệu cá nhân

| Trường | Là dữ liệu cá nhân? | Nơi lưu | Ai được xem | Có đi ra ngoài hệ thống? |
|---|---|---|---|---|
| Lý do và ghi chú do người gõ (có thể lẫn tên, số điện thoại) | Có thể | sự vụ; nhật ký sau khi che số điện thoại (F02) | bàn trực, người chỉ huy, `quan_tri` | Không; không gửi tới mô hình ở nước ngoài |
| Tọa độ ghim của hộ | Có (vị trí là dữ liệu cá nhân nhạy cảm theo NĐ 356/2025) | sự vụ; nhật ký không giữ tọa độ thô (F02) | bàn trực, đội được giao | Không ở GĐ0 và GĐ1 |
| Mã người thao tác và vai trò | Có (định danh cán bộ; dùng mã, không dùng họ tên) | nhật ký | bàn trực, `quan_tri` | Chỉ qua bản xuất có duyệt (F02) |
| Mức độc lập của từng cán bộ và tỷ lệ bất đồng (GĐ1) | Có (liên quan đánh giá cá nhân) | nhật ký; thống kê chỉ ở dạng tổng hợp | người chỉ huy, người đánh giá nội bộ | Không; không xếp hạng cá nhân |
| Ghi chú gọi lại | Có thể | bằng chứng của sự vụ, nhật ký sau khi che | bàn trực, đội được giao | Không |
| Tập nhãn vận hành (GĐ1) | Đã che, chỉ còn mã | tệp xuất nội bộ | người đánh giá nội bộ | Không |

## Tiêu chí thành công (Success Criteria) *(bắt buộc)*

### Kết quả đo được (Measurable Outcomes)

- **SC-001**: 100% lần hạ P1 trong bộ kiểm thử và khi phát lại S1 có lý do không rỗng, tác nhân là người có vai trò `truc_xa` hoặc `chi_huy`, và đúng một bản ghi đổi mức [Mục tiêu].
- **SC-002**: 0 sự vụ vào `REJECTED` do hệ thống hoặc mô hình, và 0 lần hệ thống tự hạ P1, khi phát lại S1 và chạy toàn bộ kiểm thử [Mục tiêu].
- **SC-003**: 0 sự vụ P1 rơi vào trạng thái không còn thao tác nào của người khi phát lại S1 với số đội ít hơn số ca P1 [Mục tiêu].
- **SC-004**: Cán bộ trực hoàn thành một lần duyệt hoặc đổi mức trong ≤ 30 giây kể từ khi mở sự vụ, đo trong buổi diễn tập GĐ1 [Mục tiêu].
- **SC-005**: Từ GĐ1, 100% ca có thể là P1 trong buổi diễn tập có mức độc lập được ghi trước khi đề xuất hiện ra, và tỷ lệ bất đồng được báo cáo kèm cỡ mẫu [Mục tiêu].
- **SC-006**: Từ GĐ1, sau khi bấm dừng, 0 lời gọi mô hình, 0 đề xuất mới và 0 tin bị bỏ trong một phiên diễn tập rút mạng 10 phút [Mục tiêu].
- **SC-007**: Từ GĐ1, tỷ lệ người làm theo gợi ý sai cài sẵn trong diễn tập được đo và công bố kèm cỡ mẫu; chưa đặt ngưỡng trước khi có số đo nền [Mục tiêu].

## Phụ thuộc

- F02 — Nhật ký quyết định chuỗi băm (bắt buộc): bản ghi đổi mức có mã người phê duyệt; che số điện thoại trong lý do và ghi chú; nhật ký không giữ tọa độ ghim thô.
- F12 — Bàn trực xã (bắt buộc): hàng đợi, chi tiết sự vụ, bảng bằng chứng, cập nhật trực tiếp; F13 thêm bảng thao tác.
- Chốt khi tích hợp ngày 10/12 để không làm hai lần: lệnh tách (F09 T023, T024) và lệnh gộp tay (F09 T029, T030)
  chỉ cài ở F09, nút tách và gộp ở F09 (T025, T031); thao tác trả về hàng chờ và đóng `ESCALATED` chỉ cài ở F01
  (T036–T038). F13 chỉ nối và kiểm theo AC của mình (T041, T044, T046, T047).
- F01 — Lõi miền và máy trạng thái: hàm chuyển, I6, kiểm tra vùng hoạt động cho điểm ghim, giữ sàn P1 khi xếp lại, bỏ việc tự đẩy P1 thiếu đội sang `ESCALATED`, hai chuyển ra khỏi `ESCALATED` ở GĐ1.
- F03 — Đồ thị xử lý (spec ở PR #7): điểm dừng của luồng duyệt mà lệnh duyệt dùng. F03 không nhận phần sửa P1
  thiếu đội; F01 làm trọn phần đó.
- F11 — Xếp ưu tiên: mức, điểm, lý do và từ chối tự quyết mà người duyệt xem và ghi đè.
- F14 — Đề xuất điều động: hiển thị cảnh báo P1 thiếu đội (F01 ghi cảnh báo ở GĐ0); lệnh đề nghị cấp trên hỗ trợ ở GĐ1.
- F18 — Lá chắn chính sách: POL-001, POL-005, giới hạn vai trò `truc_xa`, `chi_huy`; mã luật mới cho nút dừng.
- F19 — Chế độ vận hành: nhãn chế độ; nút dừng độc lập với chế độ.
- F24 — Bộ khung đánh giá: độ chính xác nền đo trên tập giữ riêng cho AC-F13-20; nhận tập nhãn vận hành nhưng không trộn vào tập đóng băng.
- F26 — Xác thực và phân quyền: thay danh tính demo bằng đăng nhập ở GĐ1 (F26 phụ thuộc F13).
- F09 — Gộp trùng: lỗi gộp nhầm hai hộ trong một thôn mà thao tác tách sửa bằng tay; cặp đã tách không được tự gộp lại.
- F10 — Bằng chứng và độ tin cậy: cách tính độ tin cậy từ kết quả gọi lại.
- Spec do người khác giữ (chỉ tham chiếu, không đặc tả lại ở đây; theo #2): F03 — PR #7 (nhánh `spec/F03-supervisor-graph`); F19 — PR #10 (nhánh `spec/F19-operating-modes`); F26 — PR #11 (nhánh `spec/F26-auth-rbac`).

## Ngoài phạm vi

- Luật chính sách và giới hạn vai trò ở lá chắn (F18); bản ghi nhật ký và việc che dữ liệu cá nhân trong lý do (F02).
- Hàm giữ sàn P1 khi xếp lại (F01; #13 mục 5 ghi lỗi này cho F11) và bản sửa bỏ việc tự đẩy sang `ESCALATED` ở
  bước đề xuất (F01). F13 chỉ kiểm phía người dùng.
- Lệnh đề nghị cấp trên hỗ trợ (`TRIAGED` → `ESCALATED`) và duyệt, sửa từng lệnh điều động (F14).
- Kiểm tra vùng hoạt động ở máy chủ cho điểm ghim (F01). Gợi ý địa chỉ và vị trí ứng viên cho cán bộ chọn khi
  ghim: đang làm ở nhánh tích hợp bản đồ (tên nhánh ghi ở mục Hiện trạng), không làm lại ở đây.
- Kiểm phiên bản trước khi áp lệnh để chặn lệnh dựa trên bản cũ; ký số quyết định của người (GĐ2 trở đi).
- Hàng rà soát hộ "chưa rõ tình trạng" và sổ trạng thái hộ (#13 mục 6.1, đang chờ quyết; thuộc F12).
- Chuyển sự vụ tới đúng nơi tiếp nhận (#13 mục 6.5): thuộc F14 (GĐ1); liên thông trực tiếp với các tổng đài khẩn cấp
  để GĐ2 trở đi.
- Học từ nhãn vận hành để chỉnh quy tắc hay mô hình (GĐ2 trở đi).

## Giả định (Assumptions)

- Danh tính ở GĐ0 là danh tính demo (mã người và vai trò do giao diện gửi kèm), không phải xác thực; máy chủ
  vẫn kiểm vai trò qua lá chắn chính sách. GĐ1 thay bằng đăng nhập (F26).
- Lệnh của người chính là quyết định của người đó: đổi mức và ghi gọi lại không cần điểm dừng chờ duyệt thứ
  hai; bác bỏ và duyệt đi qua điểm dừng của luồng duyệt đã có.
- Phạm vi nút dừng (GĐ1), đã chốt ngày 11/12/2026 (Lâm Tiến, chủ F13, giao Claude chọn; Claude giữ giả định mặc định; Minh chưa xem lại): dừng gọi mô hình, dừng hiển thị và sinh mức đề xuất,
  dừng sinh phương án điều động; vẫn nhận, lưu, che dữ liệu cá nhân, gửi mẫu tin "đã nhận", trích trường bằng
  quy tắc tất định và gắn cờ dấu hiệu tính mạng theo quy tắc (quy tắc an toàn, không phải đề xuất của mô hình).
  Cán bộ trực hoặc người chỉ huy dừng; chỉ người chỉ huy bật lại.
- Tách, gộp và sửa trường (ngoài ghim vị trí) đề xuất lùi sang GĐ1, chờ Vai A duyệt. Đây là thu hẹp phạm vi GĐ0:
  danh mục ghi GĐ0 của F13 là "Duyệt, sửa, đổi mức, bác bỏ", và bản idea #13 mục 3 ghi "duyệt, sửa, gộp, tách" cho
  cán bộ trực ở GĐ0. Ở commit đối chiếu, "sửa" mới chỉ có ghim vị trí. Lý do lùi: sửa trường, tách, gộp cộng lại
  khoảng 16,5h (T043–T048), quá sức trước 16:00 11/12 khi phải ưu tiên ba lỗi an toàn. Trong demo GĐ0, người trực
  sửa sai trích xuất bằng cách đổi mức có lý do, và sửa vị trí bằng ghim. Nếu Vai A muốn đưa phần nào lên GĐ0 thì
  phải cắt việc khác (xem tasks.md).
- Giữ quyết định của người khi có tin mới: mã hiện tại nâng lại P1 mỗi khi lần xếp lại cho P1, kể cả khi dấu hiệu
  tính mạng đã có từ trước lúc người quyết. Hành vi này sai về phía an toàn (nâng chứ không hạ) nên được giữ ở
  GĐ0; GĐ1 chỉ nâng khi có dấu hiệu tính mạng mới.
- Bản sửa lỗi ngõ cụt và hàm giữ sàn P1 vào trước 16:00 11/12 theo spec F01; nếu trễ, các kiểm thử phía
  người dùng của F13 cho hai lỗi này được đánh dấu chờ (có lý do) thay vì bị xóa.
- Che lý do trước khi ghi nhật ký do F02 làm. Spec F18 ghi phần này "thuộc F13 (GĐ1)"; F13 không làm lại và đề
  nghị người tích hợp sửa câu đó ở F18.
- Độ chính xác nền chỉ có sau khi F24 có tập giữ riêng; số đo trên S1 (tập phát triển) không được dùng làm độ
  chính xác nền.
- Thống kê bất đồng chỉ ở dạng tổng hợp theo ca, không xếp hạng từng cán bộ.

## Hiện trạng (đối chiếu mã ngày 15/12/2026, commit f730713)

<!-- Dòng đầu đối chiếu ngày 10/12/2026 ở f79e2cc. Đối chiếu lại ngày 15/12/2026 bằng quickstart.md bước 1–4 trên
     backend f730713 (PR #109, nhánh t3-blind-switch) và web 959ccdb (PR #112, feat/f12-f13-gd1-web-api); cả hai
     chưa gộp. Chỉ các AC mà bốn bước đó chạy tới được cập nhật; các dòng GĐ1 khác vẫn là đối chiếu 10/12. -->

| AC-ID | Trạng thái | Bằng chứng (tệp:dòng, tên kiểm thử) | Việc còn lại |
|---|---|---|---|
| AC-F13-01 | Đạt | `backend/src/cuunan/policy/rules/pol_001_p1_downgrade.py:19-27` chặn hạ P1 khi lý do rỗng sau khi cắt khoảng trắng. Chạy 15/12/2026 trên f730713 (PR #109, chưa gộp): `test_human_review.py::test_downgrade_p1_without_reason_is_refused`, `::test_downgrade_p1_with_reason_logs_human_actor`, `::test_priority_blank_reason_returns_policy_403` xanh. Quickstart bước 3: lý do khoảng trắng trả 403 kèm POL-001; lý do không dấu trả 200 và nhật ký có đúng một `PRIORITY_OVERRIDE` mang `truc-xa-b` | — |
| AC-F13-02 | Đạt | `backend/src/cuunan/domain/state_machine.py:69-71`; `backend/src/cuunan/service/center.py:429-430` chặn tác nhân không phải người ở lệnh duyệt; `backend/src/cuunan/policy/rules/pol_005_no_auto_reject_life.py:12-21`; `backend/tests/test_state_machine.py::test_i6_only_humans_reject`; `backend/tests/policy/test_pol_005_no_auto_reject_life.py::test_system_cannot_reject_life_case`; `backend/tests/policy/test_pol_005_no_auto_reject_life.py::test_edge_model_cannot_reject_even_without_life_rule` | — |
| AC-F13-03 | Đạt | Cập nhật 25/12 (Claude, Minh chưa rà): `backend/tests/test_human_review.py::test_rejected_reopens_on_contradicting_message`, `backend/tests/test_human_review.py::test_rejected_stays_on_safe_message` | — |
| AC-F13-04 | Đạt | Cập nhật 25/12 (Claude, Minh chưa rà): đề xuất ẩn tới khi người chọn: `backend/tests/test_human_review.py::test_blind_view_hides_system_proposal`; tỷ lệ bất đồng có cỡ mẫu: `backend/tests/test_human_review.py::test_blind_assessment_logged_and_disagreement_counted`; trên màn hình: `web/e2e/blind-first.spec.ts` | — |
| AC-F13-05 | Đạt | `backend/src/cuunan/api/schemas.py:30-32` cho lý do "   " tới được luật. Chạy 15/12/2026 trên f730713 (PR #109, chưa gộp): `test_human_review.py::test_downgrade_p1_without_reason_is_refused`, `::test_priority_blank_reason_returns_policy_403`; quickstart bước 3 trả 403 kèm POL-001. Giao diện: `human-review.spec.ts::"Người trực thấy lời nhắc dữ liệu cá nhân; lý do toàn khoảng trắng thì không gửi được"` xanh trên web 959ccdb | — |
| AC-F13-06 | Đạt | Cập nhật 25/12 (Claude, Minh chưa rà): `backend/tests/test_human_review.py::test_human_p1_kept_on_lower_retriage`, `backend/tests/test_human_review.py::test_human_p2_raised_with_note_on_new_life_sign`, `backend/tests/test_human_review.py::test_human_p2_kept_without_new_life_sign` | — |
| AC-F13-07 | Đạt | Đối chiếu lại trên `feat/khung-du-an` commit d2cbf13 (11/12): `test_human_review.py::test_floor_hold_then_human_downgrade` (T009, PR #50, bf15af0; chạy thường, xfail bỏ ở merge commit 4c28710) khẳng định lý do mang câu "hệ thống đề xuất hạ mức, chờ người quyết" (`P1_HOLD_VI` trong `backend/src/cuunan/service/center.py`, PR #46), đúng một bản ghi `PRIORITY_OVERRIDE` từ P1 mang mã người, và mọi dòng `TRIAGE` trước lần người hạ đều ghi P1. Kiểm thử hạ xuống P2 thay cho P3 của kịch bản, cùng đường mã. Bàn trực hiện nguyên lý do này ở chi tiết sự vụ (`rationale_vi`), chưa có kiểm thử trình duyệt. Ở mức luật: `backend/tests/policy/test_pol_001_p1_downgrade.py::test_system_cannot_downgrade_p1` | — |
| AC-F13-08 | Đạt | `backend/src/cuunan/api/main.py:174-192` có bốn điểm thao tác (trên f730713 kiểm vai nằm ở lớp dịch vụ). Chạy 15/12/2026 trên f730713 (PR #109, chưa gộp): `test_api.py::test_actions_need_identity_and_role` xanh; quickstart bước 3: vai doi_truong đổi mức trả 403 với op `incident.review`; `human-review.spec.ts` ba ca vai trò xanh trên web 959ccdb. Xác thực danh tính thật vẫn thuộc F18, F26 (ngoài AC này) | — |
| AC-F13-09 | Đạt | Cập nhật 25/12 (Claude, Minh chưa rà): lời nhắc dưới ô lý do: `web/e2e/human-review.spec.ts`; số điện thoại không vào nhật ký: `backend/tests/test_human_review.py::test_reason_phone_not_in_ledger` | — |
| AC-F13-10 | Đạt | `backend/src/cuunan/service/center.py:422-440`; `backend/src/cuunan/service/center.py:476-489`; `backend/src/cuunan/graph/pipelines.py:75-98` (điểm dừng chờ người); `backend/tests/test_center_flow.py::test_review_flow_human_decides` | — |
| AC-F13-11 | Đạt | Cập nhật 25/12 (Claude, Minh chưa rà): `backend/tests/test_human_review.py::test_review_blank_reason_refused`, `backend/tests/test_human_review.py::test_set_same_priority_refused`, `backend/tests/test_human_review.py::test_review_keep_pending_level_refused` | — |
| AC-F13-12 | Đạt | Cập nhật 25/12 (Claude, Minh chưa rà): `backend/tests/test_human_review.py::test_wrong_info_callback_moves_to_review_then_reject`; ghi chú cạnh "Tin sai" trên thẻ Gọi lại: `web/e2e/human-review.spec.ts`, ca "tin sai, sua thong tin, tra ve hang cho xa" | — |
| AC-F13-13 | Đạt | `backend/src/cuunan/service/center.py:529-568`; `backend/src/cuunan/fusion/evidence.py:87-91`; `backend/tests/test_center_flow.py::test_callback_confirms_then_safe_resolves` | — |
| AC-F13-14 | Đạt | Cập nhật 25/12 (Claude, Minh chưa rà): `backend/tests/test_human_review.py::test_unreachable_callback_keeps_p1` | — |
| AC-F13-15 | Đạt | `backend/src/cuunan/service/center.py:570-598`; `backend/tests/test_center_flow.py::test_operator_pin_unblocks_need_info`; `backend/tests/test_center_flow.py::test_unlocated_life_case_is_need_info_but_still_p1` | — |
| AC-F13-16 | Đạt | Cập nhật 25/12 (Claude, Minh chưa rà): máy chủ từ chối 409, màn hình hiện "Điểm nằm ngoài địa bàn: chọn lại" và giữ điểm vừa chọn: `web/e2e/human-review.spec.ts`, ca "ghim ngoai dia ban" | — |
| AC-F13-17 | Đạt | Cập nhật 25/12 (Claude, Minh chưa rà): `backend/tests/test_human_review.py::test_p1_without_team_stays_actionable_by_human`; hệ thống không tự leo thang: `backend/tests/test_p1_no_team.py::test_system_never_escalates_on_its_own` | — |
| AC-F13-18 | Đạt | Cập nhật 25/12 (Claude, Minh chưa rà): hàng đợi, chi tiết và nhật ký trong chi tiết không mang đề xuất: `backend/tests/test_human_review.py::test_blind_view_hides_system_proposal`; luồng cập nhật trực tiếp: `backend/tests/test_human_review.py::test_blind_stream_hides_system_proposal`; nhóm "Chờ bạn đánh giá" trên màn hình: `web/e2e/blind-first.spec.ts`; thứ tự theo thời gian chờ: `web/test/needs-review.test.mjs` | — |
| AC-F13-19 | Đạt | Cập nhật 25/12 (Claude, Minh chưa rà): ghi mức độc lập, mức đề xuất, mức cuối và bắt lý do khi giữ mức thấp hơn P1: `backend/tests/test_human_review.py::test_blind_assessment_logged_and_disagreement_counted`; đề xuất hiện ra sau khi chọn và chỗ bất đồng được tô nổi: `web/e2e/blind-first.spec.ts` | — |
| AC-F13-20 | Một phần | Phía máy chủ đã xong: `backend/tests/test_human_review.py::test_base_accuracy_absent_reports_unmeasured`, `backend/tests/test_base_accuracy.py`. Tệp số đo chưa có vì chưa chạy lần đo trên tập giữ riêng; màn hình chưa có ba bậc màu và câu phải kèm | T029, T031 |
| AC-F13-21 | Đạt | Cập nhật 25/12 (Claude, Minh chưa rà): không lời gọi mô hình, không phương án mới, một bản ghi dừng mang mã người bấm: `backend/tests/test_human_review.py::test_kill_switch_stops_llm_and_proposals`; tin mới không có mức đề xuất: `backend/tests/test_human_review.py::test_kill_switch_keeps_intake`; bàn trực thứ hai hiện nhãn trong 5 giây trên trình duyệt: `web/e2e/kill-switch.spec.ts` | — |
| AC-F13-22 | Đạt | Cập nhật 25/12 (Claude, Minh chưa rà): tin được lưu, có mã phiếu, che số, nhận mẫu TIEP_NHAN, có cờ tính mạng mà không có mức: `backend/tests/test_human_review.py::test_kill_switch_keeps_intake`; hàng đợi thủ công xếp theo giờ đến: `web/test/needs-review.test.mjs` | — |
| AC-F13-23 | Đạt | Cập nhật 25/12 (Claude, Minh chưa rà): `backend/tests/test_human_review.py::test_only_commander_resumes_automation`, `backend/tests/test_human_review.py::test_resume_keeps_human_decision_made_in_review` | — |
| AC-F13-24 | Đạt | Cập nhật 25/12 (Claude, Minh chưa rà): `backend/tests/test_human_review.py::test_commander_returns_escalated_to_commune_queue`, `backend/tests/test_human_review.py::test_operator_cannot_return_escalated`, `backend/tests/test_human_review.py::test_escalated_safe_callback_resolves`; nút chỉ hiện với người chỉ huy, bắt lý do: `web/e2e/human-review.spec.ts` | — |
| AC-F13-25 | Đạt | Cập nhật 25/12 (Claude, Minh chưa rà): `backend/tests/test_human_review.py::test_edit_fields_logged_and_p1_kept`; sửa trên màn hình, nhật ký đủ giá trị cũ, mới, lý do, người sửa: `web/e2e/human-review.spec.ts` | — |
| AC-F13-26 | Đạt | Backend đủ: `backend/tests/test_human_review.py::test_split_creates_new_ticket_and_blocks_auto_remerge` (mã phiếu mới, tin nhắc lại không ghép lại cặp đã tách, một bản ghi `SPLIT`); cặp đã tách không bị gắn cờ "có thể trùng" lại: `backend/tests/test_center_flow.py::test_split_border_pair_is_not_flagged_again`; còn thiếu nút tách ở giao diện (đối chiếu 19/12/2026, Claude, Minh chưa rà); Cập nhật 25/12 (Claude, Minh chưa rà): tách trên bàn trực: `web/e2e/final-rehearsal.spec.ts` | — |
| AC-F13-27 | Đạt | Backend đủ: `backend/tests/test_human_review.py::test_merge_keeps_higher_priority_and_old_ticket` (đích chứa mọi tin, mức không thấp hơn, nguồn rời hàng đợi mang "đã gộp vào", mã phiếu cũ tra ra đích, một bản ghi `MANUAL_MERGE`); gộp sự vụ do người nâng lên P1 vẫn giữ P1: `backend/tests/test_human_review.py::test_merge_keeps_a_manually_raised_priority`; còn thiếu nút gộp ở giao diện (đối chiếu 19/12/2026, Claude, Minh chưa rà); Cập nhật 25/12 (Claude, Minh chưa rà): gộp trên bàn trực, mức không thấp hơn mức cao hơn của hai sự vụ: `web/e2e/final-rehearsal.spec.ts` | — |
| AC-F13-28 | Đạt | `backend/src/cuunan/replay/labels.py`, `backend/src/cuunan/service/label_export.py`; `backend/tests/test_human_review.py::test_override_labels_export_masked_and_not_frozen`; `backend/tests/test_label_export.py::test_export_writes_one_record_and_changes_nothing_else` | — |
| AC-F13-29 | Đạt | Cập nhật 25/12 (Claude, Minh chưa rà): `backend/tests/test_blind_switch.py::test_incident_created_before_switch_stays_visible`, `backend/tests/test_blind_switch.py::test_incident_created_after_switch_is_masked_everywhere`, `backend/tests/test_blind_switch.py::test_mode_change_refused_for_other_roles` | — |

Vị trí mã liên quan tới các AC "Chưa" (để người làm tìm nhanh; chưa có phần nào của kịch bản chạy đúng):

- AC-F13-07: Lỗi: `backend/src/cuunan/service/center.py:342` gán thẳng quyết định xếp lại của hệ thống, kể cả khi thấp hơn P1 (bản sửa thuộc F01)
- AC-F13-08: Lỗi: `backend/src/cuunan/policy/rules/pol_001_p1_downgrade.py:19-22` chỉ chặn hệ thống, mô hình và người không vai trò; `web/src/components/console/incident-actions.tsx:94-96` hiện thẻ "Đổi mức" cho mọi vai trò
- AC-F13-09: Lời nhắc chỉ có ở ghi chú gọi lại: `web/src/components/console/incident-actions.tsx:157-158`; ô lý do của "Đổi mức" và "Duyệt" chưa có; `backend/src/cuunan/service/center.py:504-515` ghi lý do nguyên văn vào nhật ký
- AC-F13-17: Lỗi: `backend/src/cuunan/service/center.py:618-622` tự đẩy P1 thiếu đội sang `ESCALATED`; `backend/src/cuunan/domain/state_machine.py:32` chỉ cho `ESCALATED` → `ASSIGNED` (bản sửa thuộc F01, theo tasks của spec F01; spec F03 ở PR #7 không nhận phần này)
- AC-F13-18: Chỗ sẽ lộ mức đề xuất: `backend/src/cuunan/service/views.py:17-24`; nhật ký trong chi tiết `backend/src/cuunan/api/main.py:166-171`; điểm dừng duyệt gửi mức `backend/src/cuunan/graph/pipelines.py:78-85`

Ghi chú đối chiếu: phần gợi ý địa chỉ, vị trí ứng viên và dịch vụ bản đồ cho ô ghim là việc đang làm — nhánh feat/goong-geo;
F13 không làm lại và chỉ dùng kết quả khi nhánh đó gộp. Ba lỗi an toàn của #13 mục 5 chạm F13 ở AC-F13-07 (hệ thống tự
hạ P1, F01 sửa) và AC-F13-17 (ngõ cụt sau `ESCALATED`, F01 sửa); lỗi thứ ba (hai ca P2 chiếm chỗ một ca P1
trong bộ giải) thuộc F14.
