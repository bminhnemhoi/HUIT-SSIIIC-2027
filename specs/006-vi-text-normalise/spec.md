# F06 — Chuẩn hóa văn bản tiếng Việt

<!--
  Spec của F06 theo mẫu dự án (.specify/templates/overrides/spec-template.md).
  Quy ước: docs/FEATURES.md mục 5. Tự kiểm: python tools/check_specs.py --strict specs/006-vi-text-normalise
  Spec không chứa tên công nghệ; công nghệ và đường dẫn mã nằm ở plan.md (trừ mục "Hiện trạng").
-->

**Mã tính năng**: F06
**Mô-đun**: M2 (Lõi trí tuệ)
**Giai đoạn**: GĐ0 + GĐ1
**Cỡ**: S
**Vai phụ trách**: Vai C (AI/NLP và đánh giá); phối hợp Vai E (đo trước và sau, viết và đóng băng tập 50 cặp ở GĐ1), Vai B (bước che ở cổng tiếp nhận, trả văn bản tin trong chi tiết sự vụ ở GĐ1), Vai D (hiện cụm từ khóa trên bàn trực ở GĐ1, thuộc F12), Vai A (duyệt câu hỏi mở và con số đưa lên báo cáo)
**Chủ spec**: Tiến (theo #2) — bản nháp do Minh chuẩn bị để Tiến dùng hoặc sửa
**Nhánh spec**: `docs/speckit-specs`
**Thư mục**: `specs/006-vi-text-normalise/`
**Ngày tạo**: 2026-12-10
**Trạng thái**: Nháp
**Đầu vào**: `docs/FEATURES.md` mục 1 (phụ thuộc), mục 2 (dòng F06), mục 3 (F06); hiến pháp `.specify/memory/constitution.md` (nguyên tắc VII, VIII, IX, XI, XII); `docs/kien-truc/README.md` mục 2 (dòng `nlp/`) và mục 5; bản idea thống nhất (issue #13) mục 2, 6.2, 8, 9, 10; bản đối chiếu mã ngày 10/12/2026

## Tóm tắt

Người dân nhắn tin kêu cứu lúc hoảng loạn: không dấu, viết tắt, teencode, số viết bằng chữ, tuổi viết tắt kiểu "80t",
dùng tên huyện, tỉnh cũ. F06 đưa mọi tin về một dạng chuẩn để bộ quy tắc và bước trích xuất (F07) hiểu đúng, chạy hoàn
toàn trên máy bằng quy tắc, không cần mạng, và luôn giữ nguyên văn gốc bên cạnh bản chuẩn hóa. F06 cũng giữ bước che số
điện thoại trước khi tin vào luồng xử lý, và ở GĐ1 che tên người trước khi văn bản đi ra mô hình bên ngoài.

Ở GĐ0 (Vòng Loại 12/12/2026), mã đã gấp chữ (bỏ dấu), giải teencode, đếm người từ số viết bằng chữ đơn và che số di
động. Còn thiếu: đọc tuổi và tháng viết tắt ("80t", "2th"), chữ đơn sau số bị đọc nhầm thành teencode ("80 t" thành
"80 tôi", "1,5 m" thành "1 5 mình"), số ghép bằng chữ ("mười hai người" đang ra 2), và kiểm thử cho câu ví dụ của tiêu
chí 1 cùng ngưỡng thời gian. Ở GĐ1 (Chung kết 08/01/2027): đo độ chính xác trên tập 50 cặp đóng băng, che số máy bàn và
tên người, cụm từ khóa có dấu, đoạn địa chỉ và dấu vân tay văn bản cho các bước sau. Giá trị đo được: độ chính xác cấp
từ, thời gian mỗi tin khi không có mạng, số điện thoại và tên còn lọt; tất cả gắn [Mục tiêu] cho tới khi đo.

## Clarifications

### Phiên 2026-12-10

- H: Đầu ra của F06 là gì, có lưu thành bản ghi riêng không? → Đ: F06 không thay văn bản gốc. Văn bản tin lưu ở cổng
  tiếp nhận là nguyên văn người dân gửi, chỉ thay số điện thoại bằng "[SĐT]". F06 sinh hai dạng tính lại được bất cứ lúc
  nào vì tất định: (1) dạng so khớp (chữ thường, không dấu, đã giải viết tắt, số đã đổi), dùng cho luật và gộp trùng,
  có ngay ở GĐ0; (2) bản chuẩn hóa có cấu trúc `NormalizedText` (mới, GĐ1) gồm văn bản gốc, dạng so khớp, cụm từ khóa có
  dấu kèm vị trí, đoạn địa chỉ, dấu vân tay và phiên bản bộ chuẩn hóa. Không thêm bảng lưu; phiên bản bộ chuẩn hóa ghi vào
  bản ghi trích xuất đã có của nhật ký để chạy lại ra đúng kết quả. Căn cứ: `docs/FEATURES.md` mục 3 F06 ("Giữ nguyên văn
  gốc bên cạnh bản chuẩn hóa"; hợp đồng "`RawMessage` → văn bản chuẩn hóa"); `docs/kien-truc/README.md` mục 2 (dòng
  `nlp/`); mã ở commit f79e2cc lưu văn bản đã che số và tính dạng so khớp mỗi lần chạy luật (xem mục Hiện trạng).
- H: "Khôi phục dấu cho cụm từ khóa" làm tới đâu, ở giai đoạn nào? → Đ: Chỉ khôi phục cụm trong một từ điển đóng (nguy
  hiểm, nhóm dễ tổn thương, số lượng, xu hướng nước, từ chỉ cấp hành chính), có luật ngữ cảnh, làm ở GĐ1 (User Story 6).
  Chữ nhập nhằng ("ba" là bà, ba hay số 3; "nam" là năm, nằm hay nam) chỉ khôi phục khi ngữ cảnh rõ, còn lại giữ nguyên,
  không đoán. Khôi phục dấu toàn câu bằng mô hình tinh chỉnh để GĐ2+. Ở GĐ0, AC-F06-01 được kiểm trên dạng so khớp và kết
  quả phân tích (4 người, người già 80 tuổi, nước lên tới mái), vì luật chạy trên chữ đã bỏ dấu nên tin có dấu và không dấu
  được đối xử như nhau. Căn cứ: `docs/FEATURES.md` mục 2 (cột GĐ0 "Teencode, không dấu, số"; GĐ2+ "Mô hình khôi phục dấu
  tinh chỉnh"); hiến pháp nguyên tắc XII (không dấu là trường hợp chính).
- H: "Độ chính xác cấp từ" ở AC-F06-02 đo thế nào, trên tập nào? → Đ: Tập 50 cặp TỔNG HỢP (đầu vào không dấu, teencode,
  viết tắt, số bằng chữ, tên hành chính cũ; bản chuẩn là câu tiếng Việt có dấu), do Vai E viết, người chỉnh từ điển không
  xem trước khi đóng băng, đóng băng bằng băm và ngày. Độ chính xác cấp từ = số từ của dạng so khớp do F06 sinh trùng với
  từ tương ứng của bản chuẩn đã gấp, chia cho số từ của bản chuẩn, sau khi căn chỉnh hai chuỗi từ. Vì dạng so khớp không
  có dấu, con số này đo phần giải viết tắt, teencode và đổi số; độ đúng của cụm từ khóa có dấu (GĐ1) báo riêng cạnh đó.
  Báo cáo ghi rõ "đo trên tập tổng hợp", kèm danh sách ca sai. Dữ liệu có giấy phép phi thương mại chỉ được dùng trong thư
  mục đánh giá và không dùng cho con số chính. Căn cứ: hiến pháp nguyên tắc VII (số chưa đo là [Mục tiêu]), IX (dữ liệu
  phi thương mại chỉ ở thư mục đánh giá), XI (tập đóng băng không dùng để chỉnh); issue #13 mục 8 (S1 đã dùng để chỉnh
  quy tắc, số trên S1 không phải số giữ riêng). Vai A xác nhận định nghĩa trước khi đưa số lên slide.

## Kịch bản người dùng và kiểm thử (User Scenarios & Testing) *(bắt buộc)*

### User Story 1 — Hiểu đúng tin thực địa: không dấu, teencode, số và tuổi viết tắt [GĐ0] (Ưu tiên story: Cao)

**Vai trò người dùng**: cán bộ trực bàn xã (`truc_xa`) đọc kết quả trích xuất; nguồn tin là người dân và người thân báo
hộ nhắn qua form web, bot hoặc tin phát lại.

Người dân gõ "nha co 4 nguoi, ba ngoai 80t, nuoc len toi mai" hoặc "nha co muoi hai nguoi". Cán bộ trực phải thấy đúng
số người, đúng nhóm dễ tổn thương và đúng nguy hiểm, như khi tin được viết có dấu đầy đủ. Một chữ "80t" bị bỏ qua là
một cụ già không được tính; "mười hai" đọc thành 2 là đội mang thiếu chỗ.

**Vì sao ưu tiên này**: tin không dấu và teencode là trường hợp chính (hiến pháp nguyên tắc XII). Đọc sai tuổi hay số
người làm sai nhóm dễ tổn thương và sức chứa của đội. Đối chiếu mã ngày 10/12/2026 cho thấy hậu quả an toàn: tin "nha co
ong 80t, nuoc dang len nhanh" không có nhóm người già, còn "be 2th" chỉ ra trẻ em, nên hai luật tính mạng của bước xếp
mức không có dữ kiện để đặt sàn P1. Ban giám khảo có thể gõ một tin như vậy trong buổi demo.

**Kiểm thử độc lập**: chạy bộ chuẩn hóa và bộ phân tích quy tắc trên các câu ở dưới, không cần mạng, không cần mô hình.

**Kịch bản chấp nhận**:

1. **AC-F06-01** — **Given** tin "nha co 4 nguoi, ba ngoai 80t, nuoc len toi mai", **When** chuẩn hóa, **Then** nhận ra
   được "4 người", "bà ngoại 80 tuổi", "nước lên tới mái". (Cách kiểm ở GĐ0: dạng so khớp có "4 nguoi", "ba ngoai 80
   tuoi", "nuoc len toi mai"; kết quả phân tích có 4 người, nhóm người già, nguy hiểm nước dâng và mắc kẹt, xu hướng nước
   đang lên. Cụm có dấu để hiển thị thuộc AC-F06-15.)
2. **AC-F06-04** — **Given** tin teencode "ko lien lac dc, mn oi cuu e voi", **When** chuẩn hóa, **Then** dạng so khớp là
   "khong lien lac duoc moi nguoi oi cuu em voi"; và tin teencode có tên xã viết trơn "mn oi giup e vs, nha e o hoa thinh nc
   ngap toi nguc r, e be 2 thang tuoi dang khoc" vẫn ra nhóm trẻ sơ sinh, mức P1 và đúng xã.
3. **AC-F06-05** — **Given** tin "nha co ong 80t, nuoc dang len nhanh" (không có cụm "bà ngoại") và tin "be 2th, nuoc
   ngap toi giuong", **When** chuẩn hóa và phân tích, **Then** "80t" được đọc là "80 tuổi" nên có nhóm người già, "2th"
   được đọc là "2 tháng" nên có nhóm trẻ sơ sinh (không chỉ trẻ em); các cách viết "80 t" và "80tuoi" cho cùng kết quả.
   Nhờ đó luật tính mạng "người già khi nước đang lên" và "trẻ sơ sinh trong vùng nước" của F11 có đủ dữ kiện.
4. **AC-F06-06** — **Given** tin "ong 80 t, nuoc cao 1,5 m roi", **When** chuẩn hóa, **Then** chữ đơn đứng ngay sau số được
   đọc là đơn vị ("80 tuổi", "1,5 mét"), không bị giải thành "tôi" hay "mình", và "1,5" (hoặc "1.5") vẫn là một số.
5. **AC-F06-07** — **Given** tin "nha co muoi hai nguoi ket tren mai" và tin "hai muoi nguoi o nha van hoa thon", **When**
   chuẩn hóa và phân tích, **Then** số người lần lượt là 12 và 20 (không phải 2 và 10); "vai chuc nguoi" không thành một
   số cụ thể (để trống để cán bộ hỏi lại); "ba nguoi" ra 3 còn "ba ngoai" không thành số.
6. **AC-F06-08** — **Given** cùng một tin viết có dấu "Cứu với, nước lên tới nóc, có bà già 85 tuổi nằm liệt" và không dấu
   "cuu voi, nuoc len toi noc, co ba gia 85 tuoi nam liet", **When** chuẩn hóa và phân tích, **Then** hai bản cho cùng
   nhóm nguy hiểm, cùng nhóm dễ tổn thương và cùng xu hướng nước.

---

### User Story 2 — Chạy ngoại tuyến, nhanh và chịu được nhiễu [GĐ0] (Ưu tiên story: Cao)

**Vai trò người dùng**: người điều khiển demo; cán bộ trực ở xã đang mất mạng.

Hội trường không có mạng, xã bị cắt điện và mạng: bước chuẩn hóa vẫn phải chạy trên máy, đủ nhanh để không làm chậm hàng
đợi khi tin đổ về dồn dập, và không vỡ khi tin dán từ mạng xã hội có ký tự lạ.

**Vì sao ưu tiên này**: AG7 bắt demo chạy OFFLINE. F06 nằm trên đường găng GĐ0 (F05 → F06 → F07), nên một lỗi ở đây chặn
mọi bước sau.

**Kiểm thử độc lập**: chặn mọi kết nối mạng trong kiểm thử, chuẩn hóa toàn bộ tin của kịch bản S1 và bộ ca tiếp nhận, đo
thời gian từng tin.

**Kịch bản chấp nhận**:

1. **AC-F06-03** — **Given** máy không có mạng, **When** chuẩn hóa một tin, **Then** chạy xong trong ≤ 50 ms `[Mục tiêu]`.
   (Tiêu chí 3 của F06. Cách kiểm: thời gian của TỪNG tin, kể cả tin chậm nhất, trên mọi tin của kịch bản S1 và bộ ca
   tiếp nhận, khi mọi kết nối mạng bị chặn. Không dùng phân vị 95 vì tiêu chí gốc đặt ngưỡng cho một tin bất kỳ.)
2. **AC-F06-09** — **Given** cùng một tin viết bằng dấu tổ hợp (dấu tách khỏi chữ cái), có ký tự vô hình chèn giữa chữ, có
   biểu tượng cảm xúc, hoặc viết toàn chữ in hoa "CỨU VỚI NƯỚC LÊN TỚI MÁI NHÀ CÓ 5 NGƯỜI", **When** chuẩn hóa và phân
   tích, **Then** kết quả (nhóm nguy hiểm, nhóm dễ tổn thương, xu hướng nước, số người) giống hệt bản viết sạch, không phát
   sinh lỗi, và văn bản gốc lưu lại không bị sửa.

---

### User Story 3 — Che số điện thoại trước khi tin vào luồng xử lý [GĐ0] (Ưu tiên story: Cao)

**Vai trò người dùng**: người dân gửi tin (chủ dữ liệu); cán bộ trực bàn xã (`truc_xa`) và đội được giao, những người duy
nhất được xem số thật.

Người dân hay dán số điện thoại vào giữa câu, đủ kiểu: tách nhóm, có mã quốc gia, gõ chữ "O" thay số 0, số máy bàn của
nhà hàng xóm. Các bước AI chỉ được thấy khóa liên lạc, không thấy số.

**Vì sao ưu tiên này**: hiến pháp nguyên tắc VIII bắt tách dữ liệu cá nhân ngay ở cổng tiếp nhận; số lọt vào văn bản sẽ
theo văn bản đi vào nhật ký và lời gọi mô hình. Phần số di động đã có; phần số máy bàn và số viết lẫn chữ dời sang GĐ1 vì
lý do ở tasks.md (dữ liệu demo chỉ có số tổng hợp dạng di động, chế độ demo không gọi mô hình bên ngoài).

**Kiểm thử độc lập**: đưa các tin có số ở nhiều dạng qua bước che; kiểm văn bản ra, khóa liên lạc và kho dữ liệu cá nhân.

**Kịch bản chấp nhận**:

1. **AC-F06-10** — **Given** tin chứa số di động viết liền, tách nhóm bằng dấu cách hay dấu chấm, hoặc có mã quốc gia
   ("0900000123", "0900 000 123", "0900.000.123", "+84 900 000 123"), **When** cổng tiếp nhận lưu tin, **Then** văn bản đi
   vào luồng xử lý chỉ còn "[SĐT]", số thô chỉ nằm trong kho dữ liệu cá nhân, và cùng một số ở các dạng khác nhau cho cùng
   một `contact_ref`.
2. **AC-F06-11** — **Given** tin chứa số máy bàn 11 chữ số bắt đầu bằng 02 (viết liền hoặc tách nhóm), số di động gõ chữ
   "O" thay số 0 ("O900000123"), hoặc số dính ngay sau chữ viết tắt có dấu chấm ("lh.0900000123"), **When** cổng tiếp nhận
   lưu tin, **Then** các số này cũng được thay bằng "[SĐT]" và đưa vào kho dữ liệu cá nhân như số di động.
3. **AC-F06-12** — **Given** tin có tọa độ thập phân ("12.8896, 109.2570"), Plus Code, mã phiếu, tuổi, số người và mực
   nước ("nha co 5 nguoi, ba 85 tuoi, nuoc cao 1.5m"), **When** che số điện thoại, **Then** không chuỗi nào trong số đó bị
   che, để bước vị trí và bước trích xuất vẫn đọc được.

---

### User Story 4 — Che tên người trước khi văn bản đi ra mô hình bên ngoài [GĐ1] (Ưu tiên story: Cao)

**Vai trò người dùng**: người dân (chủ dữ liệu); quản trị (`quan_tri`) bật chế độ ONLINE có dùng mô hình đặt ở nước
ngoài; Vai A chịu trách nhiệm pháp lý.

Ở chế độ ONLINE, bước trích xuất có thể gửi văn bản tới mô hình ngôn ngữ đặt ở nước ngoài. Trước lúc đó, mọi cụm danh xưng
kèm tên riêng phải được che, còn các cụm chỉ quan hệ thân tộc thì giữ để mô hình vẫn hiểu có người già, trẻ nhỏ.

**Vì sao ưu tiên này**: AG6 cấm gửi dữ liệu cá nhân thật ra API nước ngoài; luật chặn POL-003 chỉ là lớp thứ hai. Đặt ở
GĐ1 vì demo 12/12 chạy OFFLINE và mặc định không gọi mô hình bên ngoài.

**Kiểm thử độc lập**: gọi bước che cho văn bản gửi ra ngoài với các câu dưới; kiểm bằng một mô hình giả ghi lại văn bản
nhận được.

**Kịch bản chấp nhận**:

1. **AC-F06-13** — **Given** văn bản sắp gửi tới mô hình ngôn ngữ đặt ở nước ngoài có cụm danh xưng kèm tên riêng ("bà
   Lan", "anh Tuấn", "chi H."), **When** che dữ liệu cá nhân, **Then** các cụm đó thành "[TÊN]" trong bản gửi đi; cụm thân
   tộc và số đếm ("bà ngoại", "bà con", "ông bà", "ba nguoi") giữ nguyên; văn bản lưu ở máy và kết quả ở chế độ OFFLINE
   không đổi.

---

### User Story 5 — Đo độ chính xác trên tập 50 cặp đóng băng [GĐ1] (Ưu tiên story: Trung bình)

**Vai trò người dùng**: người đánh giá (Vai E viết tập, Vai C chạy đo); Vai A đưa con số lên báo cáo và slide.

Đội cần một con số trung thực về việc bộ chuẩn hóa làm đúng tới đâu, đo trên tập không ai dùng để chỉnh từ điển, kèm các
ca sai để hội đồng thấy giới hạn.

**Vì sao ưu tiên này**: AG8 cấm trình bày mục tiêu như kết quả. Không cần cho buổi Vòng Loại (chưa công bố con số này),
cần cho Chung kết.

**Kiểm thử độc lập**: chạy lệnh đo trên tập đã đóng băng; kiểm bộ chấm trên vài ca tự dựng có đáp án biết trước.

**Kịch bản chấp nhận**:

1. **AC-F06-02** — **Given** tập 50 cặp không dấu hoặc teencode và bản chuẩn, **When** chạy, **Then** độ chính xác cấp từ
   ≥ 90% `[Mục tiêu]` và con số đo được ghi vào báo cáo. (Tiêu chí 2 của F06; định nghĩa phép đo ở mục Clarifications.)
2. **AC-F06-14** — **Given** tập 50 cặp đã đóng băng (có băm và ngày) do người không chỉnh từ điển viết, **When** từ điển
   hay quy tắc chuẩn hóa đổi rồi đo lại, **Then** mỗi lần đo ghi phiên bản bộ chuẩn hóa, băm tập và danh sách ca sai cạnh
   con số; nếu tập bị sửa sau khi đóng băng thì lệnh đo dừng và báo lỗi thay vì in số; con số mang nhãn "đo trên tập tổng
   hợp", không trình bày như kết quả thực địa.

---

### User Story 6 — Bản chuẩn hóa có cấu trúc đặt cạnh văn bản gốc [GĐ1] (Ưu tiên story: Trung bình)

**Vai trò người dùng**: cán bộ trực bàn xã (`truc_xa`) đọc tin; bước vị trí (F08) và bước kiểm chứng (F10) dùng đầu ra.

Cán bộ trực mở một sự vụ và thấy nguyên văn tin người dân gửi, bên cạnh là các cụm đã hiểu được viết có dấu ("bà bầu 8
tháng", "nước lên tới mái") và đoạn địa chỉ đã tách. Bước vị trí nhận đoạn địa chỉ làm gợi ý; bước kiểm chứng nhận dấu
vân tay để biết các tin dán lại cùng một chữ.

**Vì sao ưu tiên này**: giúp cán bộ đọc nhanh và kiểm được máy hiểu gì, nhưng bàn trực GĐ0 vẫn chạy được không có phần này.
Dấu vân tay phục vụ việc đếm nguồn độc lập theo gốc (issue #13 mục 6.2), việc của GĐ1.

**Kiểm thử độc lập**: gọi hàm tạo bản chuẩn hóa trên các câu dưới; gọi chi tiết sự vụ qua giao diện lập trình và kiểm các
trường trả về.

**Kịch bản chấp nhận**:

1. **AC-F06-15** — **Given** tin không dấu "nha co ba bau 8 thang, nuoc len toi mai, ba toi bi liet", **When** tạo bản chuẩn
   hóa, **Then** các cụm từ khóa được khôi phục dấu theo từ điển đóng ("bà bầu 8 tháng", "nước lên tới mái", "liệt"), mỗi
   cụm trỏ về đúng vị trí trong văn bản gốc; chữ "ba" không có ngữ cảnh rõ ("ba toi") giữ nguyên, không đoán thành "bà"
   hay "ba".
2. **AC-F06-16** — **Given** tin dùng tên đơn vị hành chính cũ "nha e o thon 3 xa hoa dong huyen tay hoa, nuoc dang len",
   **When** tạo bản chuẩn hóa, **Then** đoạn địa chỉ "thon 3 xa hoa dong huyen tay hoa" được tách riêng, có nhãn cấp (thôn,
   xã, huyện) và được chuyển làm gợi ý cho bước vị trí; F06 không tự đổi tên cũ sang tên mới (F08 làm).
3. **AC-F06-17** — **Given** một tin đã qua cổng tiếp nhận, **When** cán bộ trực mở chi tiết sự vụ, **Then** thấy văn bản
   gốc (chỉ thay số điện thoại) đặt cạnh các cụm từ khóa đã chuẩn hóa có nhãn `rules`; bản chuẩn hóa không bao giờ ghi đè
   văn bản gốc trong kho tin hay nhật ký, và bản ghi trích xuất của nhật ký có phiên bản bộ chuẩn hóa.
4. **AC-F06-18** — **Given** hai tin cùng nội dung chỉ khác dấu, hoa thường, khoảng trắng, dấu câu, teencode hoặc số điện
   thoại (đã che), **When** tính dấu vân tay văn bản, **Then** hai dấu vân tay bằng nhau; hai tin khác số người hoặc khác
   tên thôn thì khác nhau. F06 chỉ cấp dấu vân tay; việc tính các tin trùng chữ là một nguồn thuộc F10.

---

### Trường hợp biên (Edge Cases)

- Chữ "ba" nhập nhằng: bà (người già), ba (cha, giọng miền Nam) hay số 3. Chỉ đổi thành số khi đứng trước danh từ đếm
  ("ba nguoi" ra 3); "ba ngoai", "ba noi", "ba gia", "ba bau" là người; "ba toi" giữ nguyên (AC-F06-07, AC-F06-15).
- Chữ "nam" là năm (số 5), nằm hay nam: chỉ đổi thành 5 trước danh từ đếm; "nam liet" là nằm liệt, không thành số.
- "hong" trong từ điển viết tắt là "không", nhưng "ngập tới hông" là mực nước tới hông. Ở GĐ0 bộ chuẩn hóa vẫn đọc là
  "không" (mất thông tin mực nước, không đổi nguy hiểm vì cụm "ngập tới" đã đủ); cặp này đưa vào tập 50 cặp để đo và sửa
  bằng luật ngữ cảnh ở GĐ1 nếu số đo cho thấy cần.
- Tuổi viết tắt sát số "8t" là trẻ 8 tuổi, "80t" là người 80 tuổi; "2th" là 2 tháng. Không đoán "2t" là tháng.
- Chữ kéo dài lúc hoảng loạn ("cứuuuu", "ơiiii", "nuocccc"): GĐ0 chưa rút gọn; đưa vào tập 50 cặp để đo ở GĐ1.
- Tên huyện, tỉnh trước 1/7/2025 ("huyện Tây Hòa", "Phú Yên"): F06 chỉ tách đoạn địa chỉ, không đổi sang tên mới (F08).
- Cách đặt dấu cũ và mới ("hoà" và "hòa", "thuỷ" và "thủy") và dấu tổ hợp: cho cùng dạng so khớp; văn bản gốc giữ nguyên.
- Tin chỉ có số điện thoại hoặc biểu tượng: sau khi che còn "[SĐT]"; dạng so khớp gần rỗng, phân tích ra nguy hiểm "khác",
  không ném lỗi, tin vẫn vào hàng để cán bộ hỏi lại.
- Tin dài tới giới hạn 4000 ký tự: vẫn trong ngân sách thời gian của AC-F06-03.
- Mất mạng giữa chừng: không ảnh hưởng, F06 không dùng mạng ở mọi chế độ.
- Một bước chuẩn hóa gặp lỗi bất ngờ: rơi về dạng so khớp tối thiểu (gấp chữ và giải teencode, như trước khi có bước số và
  đơn vị), ghi cảnh báo; tin không bị mất và vẫn đi tiếp.
- Tọa độ có dấu chấm thập phân dài ("108.84912345"): không được bị nhận nhầm là số điện thoại khi nới mẫu số dính sau dấu
  chấm (AC-F06-11, AC-F06-12).
- Tên người viết không dấu ("ba lan", "anh tuan"): ở GĐ1 chỉ che khi đứng sau danh xưng và không phải cụm thân tộc; chấp
  nhận che thừa hơn là lọt tên ra ngoài.

## Yêu cầu (Requirements) *(bắt buộc)*

### Yêu cầu chức năng (Functional Requirements)

- **FR-001**: Hệ thống PHẢI tạo dạng so khớp cho mọi tin (chữ thường, bỏ dấu, "đ" thành "d", bỏ dấu câu, giải teencode và
  viết tắt theo từ điển) và mọi luật trích xuất PHẢI chạy trên dạng này (AC-F06-01, AC-F06-04, AC-F06-08).
- **FR-002**: Hệ thống PHẢI đọc tuổi và tháng viết tắt sát số ("80t", "80tuoi", "2th") thành tuổi và tháng; chữ đơn đứng
  ngay sau số PHẢI được đọc là đơn vị, KHÔNG ĐƯỢC giải như teencode; số thập phân PHẢI giữ là một số (AC-F06-05,
  AC-F06-06).
- **FR-003**: Hệ thống PHẢI đổi số viết bằng chữ, kể cả số ghép từ 11 đến 99, thành chữ số khi đứng trước danh từ đếm
  (người, nhân khẩu, mạng, cháu, đứa, tháng, tuổi); KHÔNG ĐƯỢC đổi khi không có danh từ đếm hoặc khi là ước lượng ("vài
  chục") (AC-F06-07).
- **FR-004**: Bộ chuẩn hóa PHẢI chạy hoàn toàn trên máy, không gọi mạng, không gọi mô hình ngôn ngữ, và cùng đầu vào cho
  cùng đầu ra ở mọi chế độ vận hành (AC-F06-03).
- **FR-005**: Hệ thống PHẢI đưa văn bản về dạng tổ hợp sẵn và bỏ ký tự vô hình trước khi gấp chữ; chữ in hoa và biểu tượng
  cảm xúc KHÔNG ĐƯỢC làm đổi kết quả phân tích; lỗi bất ngờ ở một bước chuẩn hóa KHÔNG ĐƯỢC làm mất tin (rơi về dạng so khớp
  tối thiểu: gấp chữ và giải teencode, ghi cảnh báo) (AC-F06-09).
- **FR-006**: Hệ thống PHẢI thay mọi số điện thoại (số di động ở mọi dạng hay gặp, số máy bàn đầu 02, số có chữ "O" thay
  số 0, số dính sau chữ viết tắt) bằng "[SĐT]" và đưa số thô vào kho dữ liệu cá nhân trước khi tin vào luồng xử lý
  (AC-F06-10, AC-F06-11).
- **FR-007**: Bước che số KHÔNG ĐƯỢC che tọa độ, Plus Code, mã phiếu, tuổi, số người hay mực nước (AC-F06-12).
- **FR-008**: Hệ thống PHẢI che cụm danh xưng kèm tên riêng thành "[TÊN]" trong mọi bản văn bản gửi tới mô hình ngôn ngữ
  bên ngoài; KHÔNG ĐƯỢC che cụm thân tộc ("bà ngoại", "bà con", "ông bà"); văn bản lưu trên máy KHÔNG ĐƯỢC bị đổi
  (AC-F06-13).
- **FR-009**: Hệ thống PHẢI có tập 50 cặp tổng hợp đóng băng và một lệnh đo in độ chính xác cấp từ cùng phiên bản bộ chuẩn
  hóa, băm tập và danh sách ca sai; tập đã đổi sau khi đóng băng thì lệnh PHẢI dừng (AC-F06-02, AC-F06-14).
- **FR-010**: Hệ thống PHẢI khôi phục dấu chỉ cho cụm trong từ điển cụm từ khóa đóng khi ngữ cảnh rõ, kèm vị trí trong văn
  bản gốc; KHÔNG ĐƯỢC đoán khi chữ nhập nhằng (AC-F06-15).
- **FR-011**: Hệ thống PHẢI tách đoạn địa chỉ (số nhà, thôn, buôn, ấp, tổ, xã, phường, huyện, tỉnh, kể cả tên cũ) và chuyển
  cho bước vị trí làm gợi ý; KHÔNG ĐƯỢC tự đổi tên đơn vị cũ sang tên mới (AC-F06-16).
- **FR-012**: Hệ thống PHẢI giữ văn bản gốc nguyên văn (chỉ thay số điện thoại) bên cạnh bản chuẩn hóa; bản chuẩn hóa KHÔNG
  ĐƯỢC ghi đè văn bản gốc; phiên bản bộ chuẩn hóa PHẢI có trong bản ghi trích xuất của nhật ký (AC-F06-17).
- **FR-013**: Hệ thống PHẢI cấp dấu vân tay văn bản không đổi khi hai tin chỉ khác dấu, hoa thường, khoảng trắng, dấu câu,
  teencode hay số đã che, và khác đi khi số người hoặc tên thôn khác (AC-F06-18).
- **FR-014**: Bộ chuẩn hóa KHÔNG ĐƯỢC quyết định mức ưu tiên, gộp sự vụ, đếm nguồn hay đổi trạng thái sự vụ; đầu ra của nó
  chỉ là các dạng văn bản (AC-F06-08, AC-F06-18).

### Thực thể chính (Key Entities)

- **`RawMessage`**: tin đã qua cổng tiếp nhận; văn bản là nguyên văn người dân gửi, chỉ thay số điện thoại bằng "[SĐT]";
  có `contact_ref` trỏ vào kho dữ liệu cá nhân. F06 đọc, không sửa.
- **Bản chuẩn hóa (`NormalizedText`, mới, GĐ1)**: văn bản gốc, dạng so khớp, danh sách cụm từ khóa có dấu (mỗi cụm có vị
  trí bắt đầu, kết thúc trong văn bản gốc và nhóm nghĩa), danh sách đoạn địa chỉ (có nhãn cấp), dấu vân tay, phiên bản bộ
  chuẩn hóa. Tính lại được, không lưu thành bảng riêng.
- **Tập cặp chuẩn hóa (mới, GĐ1)**: 50 cặp tổng hợp (đầu vào thực địa, bản chuẩn có dấu, thẻ loại lỗi) kèm băm và ngày đóng
  băng.
- **Báo cáo đo chuẩn hóa (mới, GĐ1)**: độ chính xác cấp từ, độ đúng cụm từ khóa, phiên bản, băm tập, danh sách ca sai.

## Hợp đồng dữ liệu vào/ra

| Hướng | Hợp đồng | Trường dùng tới | Validator ngữ nghĩa cần có |
|---|---|---|---|
| Vào | `RawMessage` | `text` (đã che số), `msg_id` | Đã có: văn bản dài 1–4000 ký tự; thời điểm nhận có múi giờ |
| Ra (GĐ0) | Dạng so khớp (chuỗi) | dùng bởi bộ quy tắc trích xuất, gộp trùng, giải vị trí | Không có chữ có dấu; tất định |
| Ra (GĐ1) | `NormalizedText` (mới) | văn bản gốc, dạng so khớp, cụm từ khóa, đoạn địa chỉ, dấu vân tay, phiên bản | Văn bản gốc trùng nguyên văn `RawMessage.text` sau chuẩn hóa dạng tổ hợp; mỗi cụm có vị trí nằm trong văn bản gốc; dạng so khớp không có chữ có dấu; phiên bản khác rỗng |
| Ra (gián tiếp) | `ExtractedRequest` | `people_count`, `vulnerable`, `hazards`, `water_trend` do F07 điền từ dạng so khớp | Của F01 và F07: số người 1–500; nguy hiểm không rỗng |
| Ra (gián tiếp, GĐ1) | `Location` | `raw_text` nhận đoạn địa chỉ làm gợi ý; F08 giải | Của F01: tọa độ trong lãnh thổ, độ phân giải nhất quán |
| Ra | Văn bản đã che và danh sách khóa liên lạc | `RawMessage.text`, `contact_ref` | Không còn chuỗi có dáng số điện thoại; số thô chỉ ở kho dữ liệu cá nhân |
| Ra (GĐ1) | Văn bản gửi ra mô hình bên ngoài | bản đã che số và tên | Không còn số điện thoại, email hay cụm danh xưng kèm tên riêng |

## Trạng thái nghiệp vụ chạm tới

Tính năng không đổi trạng thái sự vụ.

Bộ chuẩn hóa chạy bên trong bước trích xuất. Chuyển `RECEIVED` sang `NORMALISED` do bộ điều phối (F03) thực hiện qua máy
trạng thái sau khi bước trích xuất (F07) trả đối tượng hợp lệ. F06 không được chặn chuyển này: lỗi ở một bước chuẩn hóa thì
rơi về dạng so khớp tối thiểu và tin vẫn đi tiếp (FR-005).

## Bất biến liên quan

| Mã | Tính năng giữ bất biến thế nào | Kịch bản chứng minh |
|---|---|---|
| AG7 | Chuẩn hóa thuần quy tắc, chạy trên máy, không gọi mạng hay mô hình ở mọi chế độ; nhanh để không làm chậm hàng đợi | AC-F06-03, AC-F06-09 |
| AG6 | Số điện thoại bị che trước khi tin vào luồng xử lý; tên người bị che trước khi văn bản đi ra mô hình bên ngoài | AC-F06-10, AC-F06-11, AC-F06-13 |
| AG8 | Độ chính xác chỉ công bố sau khi đo trên tập đóng băng, kèm ca sai, nhãn "tập tổng hợp"; trước đó gắn [Mục tiêu] | AC-F06-02, AC-F06-14 |

Hiến pháp nguyên tắc XII (tiếng Việt thực địa là trường hợp chính) được chứng minh bằng AC-F06-01, AC-F06-04 đến
AC-F06-08 và AC-F06-16.

## Vai trò của LLM

Tính năng không dùng LLM.

- Mọi bước của F06 là quy tắc và từ điển tất định, chạy trên máy (`docs/FEATURES.md` mục 3: "LLM chỉ là đường nâng cao ở
  F07").
- F07 có thể gửi văn bản cho mô hình ngôn ngữ; F06 chỉ cung cấp bước che chạy trước lời gọi đó (User Story 4).
- Mô hình khôi phục dấu tinh chỉnh để GĐ2+, ngoài phạm vi spec này.

## Hành động có hậu quả và người phê duyệt

Tính năng không sinh hành động có hậu quả. F06 chỉ biến đổi văn bản trong máy: không gửi tin, không giao việc, không xuất
báo cáo, không đổi mức hay trạng thái. Lời gọi mô hình ngôn ngữ bên ngoài là hành động của F07, được luật POL-003 (F18)
kiểm; F06 chỉ cấp bước che chạy trước lời gọi đó.

## Hành vi theo chế độ vận hành

| Chế độ | Hành vi | Nhãn hiển thị |
|---|---|---|
| ONLINE | Chuẩn hóa và che số giống hệt OFFLINE. Thêm (GĐ1): che tên người trong bản văn bản gửi ra mô hình bên ngoài, trước khi luật POL-003 kiểm | Cụm từ khóa chuẩn hóa mang nhãn `rules`; nhãn nguồn của kết quả trích xuất (`live`, `cached`, `rules`) do F07 đặt |
| DEGRADED | Giống hệt OFFLINE; F06 không có bước nào bị tắt khi xuống cấp | `rules` |
| OFFLINE | Chạy đầy đủ trên máy, không cần mạng; là chế độ của buổi demo 12/12 | `rules` |

## Dữ liệu cá nhân

| Trường | Là dữ liệu cá nhân? | Nơi lưu | Ai được xem | Có đi ra ngoài hệ thống? |
|---|---|---|---|---|
| Số điện thoại trong văn bản tin (di động, máy bàn) | Có | Kho dữ liệu cá nhân; văn bản trong luồng chỉ còn "[SĐT]" và `contact_ref` | Bàn trực, đội được giao | Không |
| Họ tên sau danh xưng trong văn bản tin | Có | Văn bản tin lưu trên máy (bàn trực cần để gọi đúng người; gộp hộ dùng chữ cái đầu) | Bàn trực | Không: bị thay bằng "[TÊN]" trước khi gửi ra mô hình bên ngoài (GĐ1) |
| Đoạn địa chỉ tách được | Có (định danh gián tiếp) | Trên máy, trong bản chuẩn hóa tính lại | Bàn trực, bước vị trí | Không ở GĐ0; tra địa chỉ trực tuyến theo luật riêng của nhánh tích hợp địa chỉ (đang làm) |
| Nhóm sức khỏe nhận ra (bệnh nền, mang thai, liệt) | Có (nhạy cảm) | `ExtractedRequest` trên máy | Bàn trực, đội được giao | Không |
| Dấu vân tay văn bản | Không trực tiếp (băm một chiều của dạng so khớp đã che) | Trên máy | Hệ thống (F10) | Không |
| Tập 50 cặp chuẩn hóa | Không (dữ liệu tổng hợp) | Thư mục đánh giá | Đội dự án | Không |

## Tiêu chí thành công (Success Criteria) *(bắt buộc)*

### Kết quả đo được (Measurable Outcomes)

- **SC-001**: Độ chính xác cấp từ ≥ 90% trên tập 50 cặp đóng băng, báo kèm danh sách ca sai [Mục tiêu].
- **SC-002**: 100% câu của User Story 1 (câu ví dụ của tiêu chí 1, tuổi và tháng viết tắt, đơn vị sau số, số ghép bằng chữ)
  cho đúng kết quả phân tích [Mục tiêu].
- **SC-003**: Thời gian chuẩn hóa của từng tin (kể cả tin chậm nhất) ≤ 50 ms khi không có mạng, trên mọi tin của S1 và bộ ca tiếp nhận
  [Mục tiêu].
- **SC-004**: 0 chuỗi có dáng số điện thoại (di động hoặc máy bàn) còn trong văn bản đi vào luồng xử lý, trên bộ ca kiểm
  thử che số [Mục tiêu].
- **SC-005**: 0 cụm danh xưng kèm tên riêng trong văn bản gửi ra mô hình bên ngoài, và 0 cụm thân tộc bị che nhầm, trên bộ
  ca kiểm thử che tên [Mục tiêu].
- **SC-006**: Mỗi lần đổi bộ chuẩn hóa, recall P1 theo sự vụ khi phát lại S1 không giảm so với lần đo trước khi đổi
  [Mục tiêu].
- **SC-007**: Mọi con số về chuẩn hóa đưa lên báo cáo hay slide đều có phiên bản bộ chuẩn hóa, băm tập đo và nhãn "đo trên
  tập tổng hợp".

## Phụ thuộc

- F01 — Lõi miền: hợp đồng `RawMessage`, `ExtractedRequest`, máy trạng thái (bắt buộc).
- F05 — Cổng tiếp nhận đa kênh: gọi bước che số khi lưu tin (chủ spec: Tiến, đang làm; F06 không đặc tả lại).
- F07 — Trích xuất có kiểu: dùng dạng so khớp và bản chuẩn hóa; gọi bước che tên trước lời gọi mô hình bên ngoài.
- F08 — Vị trí: nhận đoạn địa chỉ làm gợi ý, đổi tên đơn vị cũ sang mới.
- F09, F10 — Gộp trùng và sổ bằng chứng: dùng tập từ của dạng so khớp và dấu vân tay; F10 đếm nguồn độc lập theo gốc.
- F02 — Nhật ký: bản ghi trích xuất mang phiên bản bộ chuẩn hóa; dùng chung mẫu số máy bàn với bộ che chữ tự do của nhật ký
  (`specs/002-decision-ledger/tasks.md`, T026).
- F18 — POL-003: lớp chặn thứ hai sau bước che của F06.
- F12 — Bàn trực: hiển thị văn bản gốc cạnh cụm từ khóa (GĐ1).
- F24 — Khung đánh giá: tập 50 cặp và báo cáo đo đặt cạnh các bộ đo khác.
- F03 — Bộ điều phối: gọi bước trích xuất có bộ chuẩn hóa bên trong và chuyển trạng thái.
- Spec do người khác giữ (chỉ tham chiếu, không đặc tả lại ở đây; theo #2): F03 — PR #7 (nhánh `spec/F03-supervisor-graph`); F05 — spec do Tiến làm, chưa có trên GitHub.

## Ngoài phạm vi

- Khôi phục dấu toàn câu bằng mô hình tinh chỉnh (GĐ2+).
- Đổi tên đơn vị hành chính cũ sang mới, tra địa chỉ, Plus Code, tọa độ (F08; phần tra địa chỉ trực tuyến đang làm ở nhánh
  tích hợp địa chỉ, không đặc tả lại).
- Trích xuất trường có kiểu, bộ đệm và lời gọi mô hình (F07); luật chặn gửi dữ liệu cá nhân (F18, POL-003).
- Gộp trùng (F09), đếm nguồn độc lập và nhãn "đồng loạt" (F10), xếp mức (F11).
- Che chữ tự do trong nhật ký (F02, T026 của `specs/002-decision-ledger/tasks.md`).
- Phiên âm giọng nói (F20); đầu vào hình ảnh (F21).
- Giao diện hiển thị cụm từ khóa trên bàn trực (F12); F06 chỉ cấp dữ liệu.

## Giả định (Assumptions)

- Dữ liệu demo và dữ liệu kiểm thử là dữ liệu tổng hợp; số liên lạc chỉ dạng 0900000xxx, tên người chỉ dạng "chị H.".
- Kịch bản S1 (77 tin) là tập phát triển, đã dùng để chỉnh quy tắc; số đo trên S1 không phải số giữ riêng (issue #13 mục 8).
  Theo bản quét lại ngày 10/12/2026, S1 không có tin nào chứa tuổi hay tháng viết tắt ("80t", "2th"), chữ đơn tách sau số
  hay số ghép bằng chữ. S1 chỉ có một cách viết đơn vị dính số ("1m6" ở S1-0009, nghĩa là 1 mét 6) và một số điện thoại có
  dấu chấm (S1-0047), số này bị che trước khi chuẩn hóa. Bước số và đơn vị không được làm đổi kết quả của tin S1-0009, nên
  các sửa GĐ0 không làm đổi kết quả phát lại S1 mà nhắm vào tin gõ trực tiếp trong demo và tin thực địa.
- Từ điển viết tắt và teencode là danh sách đóng, viết tay, ưu tiên mục ít nhập nhằng; mục mới chỉ thêm khi có ca thực địa
  hoặc ca trong tập phát triển, không thêm từ tập đo đã đóng băng.
- Văn bản lưu trên máy giữ tên người để bàn trực gọi đúng người; che tên chỉ áp vào bản gửi ra ngoài (câu hỏi mở cho trưởng
  nhóm ghi ở research.md).
- Trước khi phần che tên (User Story 4) xong, không bật mô hình ngôn ngữ đặt ở nước ngoài với dữ liệu thật; mặc định của
  hệ thống là OFFLINE và không có nhà cung cấp mô hình, đúng cho buổi demo 12/12.
- Phần tra địa chỉ và gợi ý địa chỉ trực tuyến, kèm bộ nhận diện tên người dùng cho luật chính sách: đang làm — nhánh tích
  hợp địa chỉ trực tuyến (tên nhánh ở plan.md). F06 dùng lại bộ nhận diện tên đó sau khi gộp, không viết lại.
- Mỗi việc trong tasks.md ghi vai, không ghi người; Vai A phân người.

## Hiện trạng (đối chiếu mã ngày 10/12/2026, commit f79e2cc)

Đối chiếu bằng đọc mã và kiểm thử ở `backend/` (giống hệt commit f79e2cc), cộng một script ngoài repo chạy thẳng hai hàm
`normalize_for_match` và `analyse` trên các câu của spec. Chưa chạy lại bộ pytest (máy thiếu bộ nhớ). Lượt rà độc lập
ngày 10/12/2026 đọc lại mọi tệp:dòng và kiểm thử dưới đây, chạy lại câu của các AC trên mã ở `backend/src`, chạy ca 03 của bộ
ca tiếp nhận qua đường quy tắc (ra P1, trẻ sơ sinh, đúng mã xã) và kiểm bốn dạng số di động cho cùng một khóa liên lạc. Tổng:
3 Đạt, 8 Một phần, 7 Chưa. Đếm lại ngày 25/12/2026 sau khi cập nhật bảng: 14 Đạt, 3 Một phần, 1 Chưa. Ngày 02/01/2027, sau lần đo một lần: 14 Đạt, 4 Một phần, 0 Chưa.

| AC-ID | Trạng thái | Bằng chứng (tệp:dòng, tên kiểm thử) | Việc còn lại |
|---|---|---|---|
| AC-F06-01 | Đạt | Cập nhật 25/12 (Claude, Minh chưa rà): `backend/tests/test_normalize.py::test_feature_example_sentence` (dạng so khớp, và từ 25/12 cả kết quả phân tích: 4 người, người già, nước dâng, mắc kẹt, nước đang lên) | — |
| AC-F06-02 | Một phần | Đo một lần ngày 02/01/2027: 92,8% cấp từ trên 50 cặp đóng băng, 18 cặp còn chỗ sai [Đã đo: eval/normalise]; `backend/tests/test_normalize_eval.py::test_report_lists_failures_and_version` | T022: bản chuẩn do AI viết, chưa có người thứ hai rà |
| AC-F06-03 | Một phần | Cập nhật 25/12 (Claude, Minh chưa rà): `backend/tests/test_normalize.py::test_offline_normalise_each_message_under_50ms` có chặn mạng và đo từng tin (S1, bộ ca, một tin dài 4.000 ký tự). Chạy bốn lượt trên máy đang bận 100% CPU: hai lượt đạt, hai lượt vượt 50 ms (51,6 và 68,3 ms ở tin chậm nhất); chưa đo trên máy rảnh | T010 đã viết xong kiểm thử; còn đo lại trên laptop demo khi máy rảnh |
| AC-F06-04 | Đạt | `backend/tests/test_normalize.py::test_teencode_expansion`; `backend/tests/test_eval_cases.py::test_rules_pipeline_on_eval_case` (ca 03, teencode, trẻ 2 tháng, xã viết trơn); `backend/src/cuunan/nlp/normalize.py:19-50` | — |
| AC-F06-05 | Đạt | Cập nhật 25/12 (Claude, Minh chưa rà): `backend/tests/test_normalize.py::test_age_and_month_abbreviations`, `backend/tests/test_rules_extractor.py::test_elderly_from_age_abbreviation`, `backend/tests/test_rules_extractor.py::test_newborn_from_month_abbreviation` | — |
| AC-F06-06 | Đạt | Cập nhật 25/12 (Claude, Minh chưa rà): `backend/tests/test_normalize.py::test_units_after_numbers_are_not_teencode` | — |
| AC-F06-07 | Đạt | Cập nhật 25/12 (Claude, Minh chưa rà): `backend/tests/test_rules_extractor.py::test_compound_number_words_count`, `backend/tests/test_rules_extractor.py::test_people_count` | — |
| AC-F06-08 | Đạt | `backend/tests/test_rules_extractor.py::test_diacritics_do_not_change_findings`; `backend/src/cuunan/nlp/normalize.py:53-58`; `backend/src/cuunan/extraction/rules.py:266-269` | — |
| AC-F06-09 | Đạt | Cập nhật 25/12 (Claude, Minh chưa rà): `backend/tests/test_rules_extractor.py::test_noisy_input_gives_same_findings`, `backend/tests/test_normalize.py::test_normaliser_error_falls_back_to_fold` | — |
| AC-F06-10 | Đạt | `backend/tests/test_normalize.py::test_phone_redaction_formats`; `backend/tests/test_normalize.py::test_same_phone_same_ref_for_dedup`; `backend/tests/test_center_flow.py::test_raw_phone_never_stored_outside_vault`; `backend/src/cuunan/nlp/normalize.py:131-139`; `backend/src/cuunan/service/center.py:215-224` | — |
| AC-F06-11 | Đạt | Cập nhật 25/12 (Claude, Minh chưa rà): `backend/tests/test_normalize.py::test_landline_letter_o_and_dotted_prefix_are_masked` | — |
| AC-F06-12 | Đạt | Cập nhật 25/12 (Claude, Minh chưa rà): `backend/tests/test_normalize.py::test_numbers_that_are_not_phones_are_kept`, `backend/tests/test_normalize.py::test_coordinates_plus_codes_and_quantities_are_not_phones` | — |
| AC-F06-13 | Đạt | Cập nhật 23/12: `backend/tests/test_normalize.py::test_names_masked_only_in_external_payload`, `backend/tests/test_extraction_service.py::test_cloud_payload_has_no_names` | — |
| AC-F06-14 | Một phần | `backend/tests/test_normalize_eval.py::test_frozen_set_hash_checked`; `backend/tests/test_normalize_eval.py::test_report_lists_failures_and_version`; `backend/tests/test_normalize_pairs.py::test_pair_set_matches_the_frozen_hash_in_the_readme` (cập nhật 24/12, Claude, Minh chưa rà) | T022: chưa có người rà bản chuẩn. Đã đo một lần 02/01/2027 |
| AC-F06-15 | Đạt | Cập nhật 25/12 (Claude, Minh chưa rà): `backend/tests/test_normalize.py::test_keyword_restoration_with_ambiguity_guard` | — |
| AC-F06-16 | Đạt | Cập nhật 25/12 (Claude, Minh chưa rà): `backend/tests/test_normalize.py::test_address_segment_keeps_old_admin_names`, `backend/tests/test_extraction_service.py::test_address_segment_is_the_hint_of_the_locate_step` (bỏ bước chuyển gợi ý thì kiểm thử sau đỏ) | — |
| AC-F06-17 | Đạt | Cập nhật 25/12 (Claude, Minh chưa rà): phần máy chủ xong: `backend/tests/test_api.py::test_incident_detail_shows_original_and_normalised`, `backend/tests/test_center_flow.py::test_extract_ledger_records_normaliser_version`; trên màn hình: ca "AC-F06-17" `web/e2e/detail-marks.spec.ts` (02/01/2027, Claude, Minh chưa rà) | — |
| AC-F06-18 | Đạt | Cập nhật 25/12 (Claude, Minh chưa rà): `backend/tests/test_normalize.py::test_fingerprint_same_text_variants` | — |
