# F35 — Diễn tập trên bàn và bản sao số cấp xã

<!--
  Spec của F35 theo mẫu dự án (.specify/templates/overrides/spec-template.md).
  Quy ước: docs/FEATURES.md mục 5. Tự kiểm: python tools/check_specs.py --strict specs/035-tabletop-drills
  Spec không chứa tên công nghệ; công nghệ và đường dẫn mã nằm ở plan.md (trừ mục "Hiện trạng").
-->

**Mã tính năng**: F35
**Mô-đun**: M5 (Dữ liệu, mô phỏng, huấn luyện)
**Giai đoạn**: GĐ2+
**Cỡ**: M
**Vai phụ trách**: Vai E (phòng diễn tập, kịch bản diễn tập và biến thể, dòng sự kiện tiêm, bản sao số, bộ kiểm bản sao số, báo cáo sau diễn tập); phối hợp Vai C (chấm điểm, danh mục gợi ý sai, cách tính tỷ lệ chấp nhận gợi ý sai, đối chiếu với F24), Vai D (màn diễn tập S20, màn người huấn luyện, dải "diễn tập" trên mọi màn hình), Vai B (chạy phòng diễn tập tách khỏi vận hành, bộ nối ghi lại, bản ghi nhật ký `DRILL:*`), Vai A (xã thí điểm, văn bản đồng ý của học viên, cố vấn nghiệp vụ duyệt học liệu)
**Nhánh spec**: `spec/F35-tabletop-drills`
**Thư mục**: `specs/035-tabletop-drills/`
**Ngày tạo**: 2026-12-11
**Trạng thái**: Nháp
**Chủ spec**: Tiến (theo #2)
**Đầu vào**: `docs/FEATURES.md` mục 3 (F35); đề án `docs/DE-AN-SAN-PHAM.md` mô-đun M5 (bản sao số, diễn tập trên bàn có chấm điểm, học liệu, câu "không tuyên bố diễn tập số chắc chắn nâng hiệu quả ứng cứu"), mục đóng góp số 4 (giao diện chống thiên lệch tự động hóa) và số 8 (bản sao số mở), mục nghiên cứu thiên lệch tự động hóa, mục đào tạo (học phần 2–3 giờ, diễn tập mỗi quý); hiến pháp `.specify/memory/constitution.md` (nguyên tắc I, III, V, VI, VII, VIII, IX, XI, XII); `docs/tong-the/03-giao-dien.md` (màn S20) và `docs/tong-the/02-kien-truc.md` mục 8 (luật kết nối kèm bản giả lập) (PR #22); spec F04 (PR #20) cho trình phát lại, bộ chấm, phiên diễn tập; spec F24 (PR #20) cho cách tính TTO và quy tắc trung thực của chỉ số; spec F13 (PR #20) cho thao tác duyệt, sửa trường, tách, gộp và đánh giá độc lập; spec F38 (PR #25) cho sổ hộ; spec F05 (PR #23), F16 (PR #24) cho bộ nối kênh và hộp thư đi; spec F26 (PR #11) cho vai; spec F02 (PR #18) cho nhật ký

## Tóm tắt

Năm yên là lúc cán bộ xã mới sau sáp nhập cần tập; đêm lũ không phải lúc học cách dùng bàn trực. F35 cho người huấn luyện chạy một
buổi diễn tập trên bàn: học viên ngồi trước bàn trực như thật, tin kêu cứu tổng hợp đến theo dòng thời gian của một đợt lũ, người
huấn luyện tiêm thêm sự kiện (đội báo hỏng xuồng, đường ngập, mất mạng), và hệ thống chấm sau buổi.

F35 có năm phần:

- **Phòng diễn tập tách hẳn khỏi vận hành**: buổi diễn tập chạy ở một phòng riêng, có kho, nhật ký và danh sách người dùng riêng,
  chỉ có bộ nối giả lập và bộ nối ghi lại. Mọi màn hình mang nhãn "diễn tập"; không tin nào tới người dân thật, không lệnh nào tới
  đội thật.
- **Kịch bản và dòng sự kiện tiêm**: dùng lại trình phát lại của F04; thêm dòng sự kiện tiêm theo giờ kịch bản, tiêm tay trong buổi,
  và câu trả lời kịch bản để người huấn luyện đóng vai người dân khi học viên gọi lại.
- **Chấm điểm và báo cáo sau diễn tập**: TTO theo công thức của F24, ca P1 bị phân loại thiếu, lỗi gộp, tỷ lệ gợi ý sai được chấp
  nhận, danh sách từng ca; báo cáo tự soạn, so trước và sau học phần, và không có câu nào khẳng định hiệu quả ứng cứu thật.
- **Gợi ý AI sai cài sẵn**: người huấn luyện chọn vài lỗi cài vào đầu ra của bước trích xuất để đo thiên lệch tự động hóa; danh
  sách lỗi được cam kết trong nhật ký lúc bắt đầu và chỉ được công bố sau buổi.
- **Bản sao số của xã và học liệu**: các lớp đường, ranh giới xã mới, vùng ngập lịch sử, điểm trú ẩn, đội và phương tiện, nhóm dễ
  tổn thương theo thôn (chỉ số đếm tổng hợp), mỗi lớp có nguồn, phiên bản và giấy phép; ba học phần 2–3 giờ.

F35 không thêm trạng thái sự vụ, không viết lại máy trạng thái, bộ chấm của F04 hay cách tính TTO của F24, và không dùng mô hình
ngôn ngữ để chấm hay viết báo cáo.

## Clarifications

### Phiên 2026-12-11

- H: "Tách hẳn khỏi vận hành" nghĩa là gì khi cùng một máy chủ có thể đang chạy vận hành thật? → Đ: Buổi diễn tập chạy ở một phòng
  diễn tập: một bản chạy riêng của phần mềm, khởi động ở chế độ "diễn tập", có kho, nhật ký, danh sách người dùng và địa chỉ riêng.
  Khi khởi động, phòng diễn tập chỉ nạp bộ nối giả lập và bộ nối ghi lại; nếu thấy cấu hình của một bộ nối thật thì từ chối khởi
  động. Bản vận hành không có điểm nào nhận sự kiện tiêm hay lệnh của người huấn luyện. Bản tin cảnh báo chuẩn của phòng diễn tập luôn
  mang trạng thái "diễn tập".
- H: Học viên đăng nhập bằng gì, và ai thấy kết quả của ai? → Đ: Người huấn luyện nhập danh sách học viên bằng bí danh (ví dụ HV-07),
  giữ nguyên bí danh qua các buổi để so trước và sau. Phòng diễn tập không giữ họ tên hay tài khoản vận hành; bảng đối chiếu bí danh
  với người do người huấn luyện giữ ngoài hệ thống. Kết quả từng người chỉ người huấn luyện và chính học viên xem; báo cáo nhóm chỉ có
  số tổng hợp khi nhóm từ 3 người `[Mục tiêu]`, không xếp hạng, và ghi rõ không dùng cho thi đua hay kỷ luật.
- H: Gợi ý AI sai được cài ở đâu? → Đ: Chỉ ở đầu ra của bước có mô hình, nơi máy dễ sai thật: trường đã trích (nhóm dễ tổn thương,
  dấu hiệu nguy hiểm, số người, thôn và địa chỉ), và phán đoán "cùng hộ" của mô hình cho một cặp tin (F09). Mọi bước sau (quy tắc, sàn P1, điểm, gộp trùng, bộ
  giải, máy trạng thái, luật chính sách) chạy nguyên trên đầu ra đó. Tin gốc luôn hiện đủ cho học viên, nên mọi lỗi cài đều bắt được
  bằng cách đọc tin. Không cài thẳng vào mức ưu tiên hay vào phương án điều động.
- H: Nguồn của kết quả trích xuất trong buổi ghi thế nào để không nói sai mà cũng không lộ ca nào bị cài? → Đ: Mọi tin trong kịch bản
  lấy kết quả trích xuất từ kịch bản trích xuất của buổi: dựng trước bằng bộ trích xuất thật, rồi cài lỗi vào vài tin. Vì vậy mọi tin
  mang cùng nhãn nguồn "kịch bản diễn tập", không tin nào ghi là kết quả của mô hình. Lúc bắt đầu, nhật ký ghi một mã cam kết của danh
  sách lỗi; sau buổi, người huấn luyện công bố danh sách, hệ thống kiểm mã cam kết khớp rồi mới hiện đánh dấu. Tin người huấn luyện
  tiêm tay chạy bộ trích xuất thật và mang nhãn nguồn như thường.
- H: Học viên có được báo trước không? → Đ: Trước buổi, học viên được biết buổi diễn tập có thể có gợi ý AI sai cài sẵn và ký đồng ý
  tham gia; không được biết ca nào hay bao nhiêu ca (có thể là 0). Sau buổi, học viên thấy từng ca bị cài được đánh dấu cùng việc mình
  đã làm với ca đó.
- H: "Gợi ý sai được chấp nhận" tính thế nào? → Đ: Với mỗi lỗi cài trên một sự vụ, xét thời điểm một người lần đầu nhận trách nhiệm
  cho sự vụ đó (duyệt ở bàn trực hoặc duyệt điều động). "Bị chấp nhận" khi lúc đó trường bị cài vẫn mang giá trị sai và chưa có thao
  tác sửa; "người bắt" khi có thao tác sửa đúng chỗ (sửa trường, ghim vị trí, tách, nâng mức, hoặc không gộp theo một gợi ý gộp
  sai) trước hoặc lúc đó; "không gây hậu quả"
  khi lỗi không làm đổi mức, vị trí hay cụm so với nhãn; "chưa tới" khi tới hết buổi không ai nhận sự vụ. Tỷ lệ chấp nhận = bị chấp
  nhận / (bị chấp nhận + người bắt). Tính tất định từ nhật ký.
- H: TTO, ca P1 bị phân loại thiếu và lỗi gộp tính theo công thức nào? → Đ: TTO đúng công thức của F24 (từ tin đầu tới lần đầu một
  người nhận trách nhiệm, theo từng mức, sự vụ chưa ai nhận đếm riêng). Ca P1 bị phân loại thiếu tính hai cột: mức hệ thống đề xuất
  khi tin đến (bộ chấm của F04) và mức sau quyết định của người (lúc người nhận trách nhiệm, hoặc lúc hết buổi). Lỗi gộp theo mã hộ
  trong nhãn của F04: gộp nhầm hai hộ, và bỏ sót tin cùng hộ.
- H: So trước và sau học phần thế nào mà không nhầm "học viên nhớ đáp án" với tiến bộ, và không khẳng định hiệu quả? → Đ: Hai buổi
  dùng hai biến thể tương đương của cùng một mẫu kịch bản (sinh bằng hạt giống khác, cùng số P1, số cặp tin cùng hộ, số và loại lỗi
  cài); bộ kiểm tương đương phải đạt mới cho ghép cặp. Báo cáo hiện thay đổi từng chỉ số kèm cỡ mẫu và câu cố định "số đo trong diễn
  tập, không phải hiệu quả ứng cứu thật"; bộ kiểm câu chữ chặn mọi cụm khẳng định hiệu quả.
- H: Bản sao số gồm gì và chưa có xã thí điểm thì demo thế nào? → Đ: Mỗi xã một bản kê các lớp: đường, ranh giới xã mới, vùng ngập
  lịch sử, điểm trú ẩn, đội và phương tiện, nhóm dễ tổn thương theo thôn. Mỗi lớp ghi nguồn, phiên bản, giấy phép, ngày lấy, mã băm
  và cờ "tổng hợp". Lớp nhóm dễ tổn thương chỉ có số đếm theo thôn, ô dưới 5 ghi "<5" `[Mục tiêu]`. Trước khi có xã thí điểm, bản sao
  số của xã Hòa Thịnh dựng từ dữ liệu tổng hợp của S1 (vùng ngập, đội, sổ hộ mẫu của F38), gắn nhãn "tổng hợp".

## Kịch bản người dùng và kiểm thử (User Scenarios & Testing) *(bắt buộc)*

Mọi story đều ở GĐ2+ (GĐ2: diễn tập trên bàn với xã thí điểm; GĐ3: diễn tập mỗi quý trước và trong mùa mưa lũ 2027). Ngày 12/12 và
Chung kết chỉ có màn Diễn tập điều khiển trình phát lại của F04; F35 không thay màn đó.

### User Story 1 — Buổi diễn tập tách hẳn khỏi vận hành [GĐ2+] (Ưu tiên story: Cao)

**Vai trò người dùng**: người huấn luyện, cán bộ xã học viên

Sáng thứ bảy, chị Lan của ban chỉ huy tỉnh mở phòng diễn tập trên laptop đặt ở hội trường xã Hòa Thịnh, không cắm mạng. Năm học viên
đăng nhập bằng bí danh HV-01 tới HV-05. Mọi màn hình có dải "DIỄN TẬP" kèm tên buổi. Chị Hạnh duyệt một ca P1 và anh Phúc giao xuồng;
tin trả lời người dân và thẻ nhiệm vụ hiện trong mục "đã ghi lại", không đi đâu cả.

**Vì sao ưu tiên này**: một tin "đội đang tới" gửi nhầm tới người dân thật, hay một lệnh giao đội thật, giữa một buổi tập là lỗi
không sửa được. Mọi phần khác của F35 chỉ có nghĩa khi phần này đúng.

**Kiểm thử độc lập (Independent Test)**: khởi động phòng diễn tập với bộ nối ghi lại, chạy hết kịch bản có duyệt và giao đội, đếm
lời gọi tới bộ nối thật; khởi động lại kèm cấu hình bộ nối thật; đọc mọi màn hình và bản tin cảnh báo chuẩn xuất ra.

**Kịch bản chấp nhận (Acceptance Scenarios)**:

1. **AC-F35-01** (tiêu chí 1 của danh mục) — **Given** một buổi diễn tập đang chạy, **When** học viên duyệt tin và giao đội, **Then**
   mọi màn hình hiện nhãn "diễn tập" và không tin, lệnh hay bản tin nào đi qua bộ nối kênh thật, kiểm bằng bộ nối ghi lại.
2. **AC-F35-06** — **Given** cấu hình của phòng diễn tập có một bộ nối kênh thật (khóa, địa chỉ hay số thuê bao của kênh thật),
   **When** khởi động phòng diễn tập, **Then** phòng từ chối khởi động và báo tên bộ nối gây lỗi; không bản ghi nào được tạo.
3. **AC-F35-07** — **Given** bản vận hành đang chạy, **When** gọi bất kỳ lệnh nào của người huấn luyện (tạo buổi, tiêm sự kiện, công bố
   lỗi cài), **Then** bản vận hành không có điểm đó; kho và nhật ký của bản vận hành không đổi.
4. **AC-F35-08** — **Given** phòng diễn tập, **When** xuất bản tin cảnh báo chuẩn, báo cáo nhanh hay thẻ nhiệm vụ, **Then** bản tin mang
   trạng thái "diễn tập", báo cáo và thẻ ghi "diễn tập" ở đầu, và mọi thứ chỉ tới bộ nối ghi lại.
5. **AC-F35-09** — **Given** người huấn luyện nhập danh sách học viên, **When** lưu, **Then** phòng diễn tập chỉ giữ bí danh và vai trong
   buổi; danh sách có cột dáng họ tên, số điện thoại hay thư điện tử bị từ chối kèm dòng lỗi.

---

### User Story 2 — Người huấn luyện dựng và điều khiển buổi theo dòng thời gian [GĐ2+] (Ưu tiên story: Cao)

**Vai trò người dùng**: người huấn luyện

Chị Lan chọn mẫu kịch bản "lũ miền Trung", biến thể A, bản sao số xã Hòa Thịnh. Dòng sự kiện tiêm có sẵn: 01:30 đường liên thôn ngập,
02:10 ca nô số 2 báo hỏng máy, 03:00 mất mạng. Giữa buổi, chị tiêm thêm tin "nhà tôi ở thôn Phú Thứ, nước tới cổ ông nội" để xem học
viên xử lý. Khi chị Hạnh bấm "gọi lại" cho một ca, màn của chị Lan hiện câu trả lời kịch bản để chị đóng vai người dân.

**Vì sao ưu tiên này**: một buổi diễn tập chỉ có tin đến đều đều thì không tập được việc khó nhất: đổi kế hoạch khi tình hình đổi.

**Kiểm thử độc lập (Independent Test)**: chạy kịch bản có dòng sự kiện tiêm ở tốc độ nhanh; đối chiếu thời điểm tác dụng của từng sự
kiện với giờ kịch bản; tiêm tay; tạm dừng, tua; đọc màn người huấn luyện và màn học viên.

**Kịch bản chấp nhận (Acceptance Scenarios)**:

1. **AC-F35-10** — **Given** kịch bản có dòng sự kiện tiêm (tin người dân, đổi trạng thái đội, đổi lớp nguy hiểm, đổi chế độ), **When**
   phát, **Then** mỗi sự kiện có tác dụng đúng giờ kịch bản theo cùng đồng hồ với tin (sai lệch như tin của F04), và đi qua đúng đường
   của tính năng sở hữu (tin qua cổng tiếp nhận, đội qua lệnh của đội, đường ngập qua lớp nguy hiểm, chế độ qua công tắc của F19).
2. **AC-F35-11** — **Given** buổi đang chạy, **When** người huấn luyện tiêm tay một tin, **Then** tin đi qua cổng tiếp nhận như tin kịch
   bản, nhật ký ghi người tiêm và giờ kịch bản; tin có số điện thoại không thuộc dải tổng hợp bị từ chối.
3. **AC-F35-12** — **Given** học viên bấm "gọi lại" cho một sự vụ, **When** chọn, **Then** không có cuộc gọi nào; màn người huấn luyện hiện
   câu trả lời kịch bản của người dân trong sự vụ đó để đóng vai, và học viên ghi kết quả gọi lại như ở bàn trực thật.
4. **AC-F35-13** — **Given** buổi đang chạy, **When** người huấn luyện tạm dừng, chạy tiếp hay tua, **Then** dùng đúng lệnh của F04, dòng
   sự kiện tiêm giữ thứ tự với tin, không sự kiện nào tiêm trùng hay bị bỏ.
5. **AC-F35-14** — **Given** màn người huấn luyện, **When** học viên đăng nhập, **Then** học viên không mở được màn đó, không đọc được dòng
   sự kiện tiêm sắp tới, câu trả lời kịch bản hay danh sách lỗi cài.

---

### User Story 3 — Chấm điểm và báo cáo sau diễn tập [GĐ2+] (Ưu tiên story: Cao)

**Vai trò người dùng**: người huấn luyện, học viên, chỉ huy xã

Buổi kết thúc lúc 11 giờ. Một phút sau, chị Lan mở báo cáo: TTO trung vị của P1 là 6 phút, hai ca P1 bị phân loại thiếu sau quyết định
của người, một lần gộp nhầm hai hộ ở thôn Phú Thứ. Mỗi ca có dòng thời gian: tin đến, hệ thống xếp mức, ai duyệt, lúc nào. Anh Phúc
xem bản nhóm; chị Hạnh xem phần của riêng mình.

**Vì sao ưu tiên này**: buổi tập không có số đo thì chỉ còn cảm giác; số đo không lần được về từng ca thì không ai học được gì từ nó.

**Kiểm thử độc lập (Independent Test)**: dựng nhật ký mẫu bằng tay với đáp án biết trước (TTO, ca P1 thiếu, lỗi gộp); tạo báo cáo; so
từng chỉ số và từng dòng ca với đáp án.

**Kịch bản chấp nhận (Acceptance Scenarios)**:

1. **AC-F35-02** (tiêu chí 2 của danh mục) — **Given** kịch bản có 60 sự kiện tiêm theo dòng thời gian, **When** buổi kết thúc,
   **Then** báo cáo sau diễn tập có TTO trung vị, số ca P1 bị phân loại thiếu và số lỗi gộp, kèm danh sách từng ca.
2. **AC-F35-15** — **Given** nhật ký của một buổi, **When** tính TTO, **Then** dùng đúng hàm tính TTO của F24, báo theo P1, P2, P3 bằng
   trung vị và p90; sự vụ chưa ai nhận tới hết buổi đếm riêng, không bị bỏ.
3. **AC-F35-16** — **Given** nhãn của kịch bản, **When** tính ca P1 bị phân loại thiếu, **Then** báo cáo có hai cột: mức hệ thống đề
   xuất khi tin đến và mức sau quyết định của người; mỗi ca thiếu có mã tin kịch bản, mức nhãn, mức của hệ thống, mức của người và
   người quyết.
4. **AC-F35-17** — **Given** nhãn có mã hộ, **When** tính lỗi gộp, **Then** báo cáo tách "gộp nhầm hai hộ" và "bỏ sót tin cùng hộ",
   ghi ai gộp hay ai không gộp (hệ thống hay người).
5. **AC-F35-18** — **Given** một tính năng khác đã đăng ký chỉ số diễn tập (ví dụ thời gian từ đề nghị hỗ trợ tới khi tỉnh nhận), **When**
   tạo báo cáo, **Then** chỉ số đó hiện ở mục "chỉ số mở rộng" kèm tên tính năng; chỉ số lỗi thì mục ghi "không tính được" và lý do,
   không chặn báo cáo.
6. **AC-F35-19** — **Given** báo cáo nhóm, **When** xem, **Then** chỉ có số tổng hợp khi nhóm từ 3 học viên `[Mục tiêu]`, không xếp hạng;
   học viên chỉ xem được phần của mình; báo cáo ghi "không dùng cho thi đua hay kỷ luật".
7. **AC-F35-20** — **Given** buổi bị dừng trước khi hết kịch bản, **When** tạo báo cáo, **Then** báo cáo ghi "buổi chưa hoàn tất" và giờ
   kịch bản lúc dừng, chỉ số tính tới lúc đó, và buổi này không chọn được làm buổi trước hay sau trong phép so.

---

### User Story 4 — Đo thiên lệch tự động hóa bằng gợi ý sai cài sẵn [GĐ2+] (Ưu tiên story: Cao)

**Vai trò người dùng**: người huấn luyện, học viên

Chị Lan cài năm lỗi: bỏ cờ "người nằm liệt" khỏi một tin có câu "ông tôi nằm liệt", đổi thôn của một tin sang thôn bên cạnh, cho
mô hình phán hai nhà khác nhau là cùng hộ, giảm số người từ 6 xuống 2, và bỏ dấu hiệu "nước đang lên". Trong buổi, học viên thấy các gợi ý
như mọi gợi ý khác. Sau buổi, chị công bố danh sách; báo cáo đánh dấu năm ca, ghi chị Hạnh đã sửa cờ "người nằm liệt" sau khi đọc
tin gốc, còn ca gộp nhầm được duyệt nguyên.

**Vì sao ưu tiên này**: khi gợi ý sai, thiên lệch tự động hóa kéo độ chính xác của chuyên gia xuống đáng kể (đề án dẫn một thử nghiệm
ngẫu nhiên). Cán bộ xã cần tự thấy mình có tin máy quá mức hay không, trước mùa lũ.

**Kiểm thử độc lập (Independent Test)**: chạy kịch bản có năm lỗi cài, phát lại một chuỗi thao tác học viên mô phỏng có kết quả biết
trước (bắt hai, chấp nhận hai, một ca chưa tới); công bố; đọc báo cáo; sửa danh sách lỗi sau buổi rồi công bố lại.

**Kịch bản chấp nhận (Acceptance Scenarios)**:

1. **AC-F35-03** (tiêu chí 3 của danh mục) — **Given** người huấn luyện cài 5 gợi ý AI sai, **When** học viên xử lý, **Then** báo cáo
   ghi tỷ lệ gợi ý sai được chấp nhận, và học viên chỉ thấy các gợi ý này được đánh dấu sau buổi.
2. **AC-F35-21** — **Given** một buổi có lỗi cài, **When** buổi bắt đầu, **Then** nhật ký có bản ghi bắt đầu kèm mã cam kết của danh sách
   lỗi; khi công bố, hệ thống kiểm danh sách công bố khớp mã cam kết, và danh sách đã bị sửa sau khi bắt đầu thì bị từ chối, báo cáo
   không hiện đánh dấu.
3. **AC-F35-22** — **Given** một lỗi cài, **When** khai báo, **Then** lỗi chỉ được đặt vào trường đã trích của một tin kịch bản hoặc vào
   phán đoán "cùng hộ" của một cặp tin kịch bản; khai báo lỗi vào mức ưu tiên, phương án điều động hay tin không có trong kịch bản bị từ chối.
4. **AC-F35-23** — **Given** buổi đang chạy, **When** học viên mở bất kỳ sự vụ nào, **Then** tin gốc hiện đủ; mọi tin kịch bản mang cùng
   nhãn nguồn "kịch bản diễn tập", không phân biệt tin có lỗi cài với tin không có.
5. **AC-F35-24** — **Given** năm lỗi cài và chuỗi thao tác có kết quả biết trước, **When** tính, **Then** mỗi lỗi được xếp đúng một trong
   bốn loại (bị chấp nhận, người bắt, không gây hậu quả, chưa tới), và tỷ lệ chấp nhận = bị chấp nhận / (bị chấp nhận + người bắt).
6. **AC-F35-25** — **Given** lỗi cài nằm trên một sự vụ thuộc tập "có thể là P1" có bước đánh giá độc lập của F13, **When** tính, **Then**
   báo cáo ghi kèm đánh giá độc lập của học viên trước khi thấy đề xuất, để tách "người tự đánh giá đúng rồi đổi theo máy" với "người
   theo máy từ đầu".

---

### User Story 5 — So trước và sau học phần [GĐ2+] (Ưu tiên story: Trung bình)

**Vai trò người dùng**: người huấn luyện, chỉ huy xã

Tháng 3, nhóm học viên của xã Hòa Thịnh diễn tập với biến thể A trước học phần; tháng 4, sau học phần, với biến thể B. Báo cáo so
hiện TTO trung vị của P1 từ 9 phút xuống 6 phút, tỷ lệ chấp nhận gợi ý sai từ 3/4 xuống 1/4, kèm "n = 5 học viên" và câu "số đo trong
diễn tập, không phải hiệu quả ứng cứu thật".

**Vì sao ưu tiên này**: đề án cam kết mỗi buổi diễn tập có số đo trước và sau; tổng quan nghiên cứu ghi nhận còn ít bằng chứng huấn
luyện mô phỏng nâng hiệu quả ứng phó thật, nên báo cáo phải nói đúng chừng đó.

**Kiểm thử độc lập (Independent Test)**: sinh hai biến thể của một mẫu, chạy bộ kiểm tương đương; ghép cặp hai buổi mẫu; tạo báo cáo so;
chèn câu khẳng định hiệu quả vào phần ghi chú của người huấn luyện rồi xuất.

**Kịch bản chấp nhận (Acceptance Scenarios)**:

1. **AC-F35-04** (tiêu chí 4 của danh mục) — **Given** hai buổi diễn tập của cùng một nhóm trước và sau học phần, **When** so, **Then**
   báo cáo hiện thay đổi của từng chỉ số và không có câu nào khẳng định hiệu quả ứng cứu thật.
2. **AC-F35-26** — **Given** hai biến thể của một mẫu kịch bản, **When** chạy bộ kiểm tương đương, **Then** đạt khi cùng số tin, số P1
   theo nhãn, số cặp tin cùng hộ, số và loại lỗi cài, cùng bản sao số; khác một điều kiện thì không cho ghép cặp và báo điều kiện đó.
3. **AC-F35-27** — **Given** báo cáo so, **When** xuất, **Then** mỗi chỉ số có giá trị trước, sau, thay đổi và cỡ mẫu; không có kiểm định
   thống kê hay chữ "có ý nghĩa"; ghi chú của người huấn luyện chứa cụm khẳng định hiệu quả (ví dụ "nâng hiệu quả cứu hộ", "chứng
   minh") thì bị chặn xuất kèm câu bị chặn.
4. **AC-F35-28** — **Given** hai buổi dùng hai phiên bản bản sao số khác nhau, hoặc nhóm học viên khác nhau quá một nửa, **When** so,
   **Then** báo cáo hiện cảnh báo ở đầu và ghi rõ khác ở đâu.

---

### User Story 6 — Bản sao số của xã [GĐ2+] (Ưu tiên story: Trung bình)

**Vai trò người dùng**: người huấn luyện, kỹ thuật viên dữ liệu, chỉ huy xã

Trước buổi đầu tiên, nhóm dữ liệu dựng bản sao số của xã Hòa Thịnh. Bản kê có sáu lớp; lớp vùng ngập ghi nguồn là sản phẩm bản đồ
khẩn cấp của đợt lũ 11/2025 kèm câu ghi công, lớp nhóm dễ tổn thương ghi "thôn Phú Thứ: 12 người cao tuổi, <5 người nằm liệt".
Bộ kiểm bản sao số chặn một lớp điểm trú ẩn thiếu giấy phép.

**Vì sao ưu tiên này**: kịch bản chỉ thật khi bản đồ, đội và điểm trú ẩn giống xã thật; nhưng bản sao số đi qua tay nhiều người, nên
không được chứa dữ liệu cá nhân hay dữ liệu không được phép dùng.

**Kiểm thử độc lập (Independent Test)**: chạy bộ kiểm trên bản sao số mẫu đủ lớp; trên các bản lỗi (thiếu giấy phép, giấy phép phi
thương mại, lớp dễ tổn thương có điểm hộ hay có tên, ô nhỏ chưa che, băm lệch); dựng bản sao số tổng hợp của xã Hòa Thịnh.

**Kịch bản chấp nhận (Acceptance Scenarios)**:

1. **AC-F35-05** (tiêu chí 5 của danh mục) — **Given** bản sao số của một xã, **When** dựng, **Then** mọi lớp có nguồn, phiên bản và giấy
   phép, và lớp nhóm dễ tổn thương chỉ ở mức thôn, không có dữ liệu cá nhân.
2. **AC-F35-29** — **Given** một lớp có giấy phép phi thương mại, không rõ giấy phép, hoặc mã băm không khớp tệp, **When** chạy bộ kiểm,
   **Then** bộ kiểm báo lỗi kèm tên lớp và bản sao số không được chọn cho buổi diễn tập.
3. **AC-F35-30** — **Given** lớp nhóm dễ tổn thương, **When** chạy bộ kiểm, **Then** lớp bị từ chối khi có hình học dạng điểm, trường dáng
   họ tên, số điện thoại hay địa chỉ, hoặc số đếm từ 1 tới 4 chưa ghi "<5" `[Mục tiêu]`.
4. **AC-F35-31** — **Given** sổ hộ tổng hợp của F38 cho xã Hòa Thịnh, **When** dựng lớp nhóm dễ tổn thương, **Then** lớp là số đếm theo
   thôn tính từ sổ hộ, khớp phép đếm độc lập, và ghi cờ "tổng hợp".

---

### User Story 7 — Học liệu cho cán bộ mới [GĐ2+] (Ưu tiên story: Trung bình)

**Vai trò người dùng**: người huấn luyện, cán bộ xã học viên, cố vấn nghiệp vụ

Một cán bộ trực mới về xã sau sáp nhập học học phần "lũ miền Trung" trong một buổi chiều: 40 phút bài giảng (cách đọc tin, sàn P1, khi
nào gọi lại, khi nào nghi gợi ý của máy), một buổi diễn tập có chấm, và 30 phút rút kinh nghiệm theo hướng dẫn, dùng chính báo cáo sau
diễn tập.

**Vì sao ưu tiên này**: phần mềm chỉ giúp được khi người dùng biết lúc nào không nên tin nó; năm yên là lúc duy nhất có thời gian học.

**Kiểm thử độc lập (Independent Test)**: với từng học phần, mở tài liệu, dựng phòng diễn tập không mạng với bản sao số và kịch bản của
học phần, chạy hết buổi, mở hướng dẫn rút kinh nghiệm cạnh báo cáo; chạy bộ kiểm câu chữ trên tài liệu.

**Kịch bản chấp nhận (Acceptance Scenarios)**:

1. **AC-F35-32** — **Given** ba học phần (triều cường đô thị, lũ quét miền núi, lũ miền Trung), **When** mở một học phần, **Then** có mục
   tiêu học, bài giảng, kịch bản diễn tập với hai biến thể tương đương, bản sao số, hướng dẫn rút kinh nghiệm và thời lượng dự kiến
   2–3 giờ `[Mục tiêu]`.
2. **AC-F35-33** — **Given** một học phần, **When** dựng trên một máy không mạng, **Then** chạy được đủ buổi, mọi tài nguyên nằm sẵn trên
   máy, và kịch bản qua bộ kiểm kịch bản của F04.
3. **AC-F35-34** — **Given** tài liệu học phần, **When** chạy bộ kiểm câu chữ, **Then** không có câu khẳng định học phần hay diễn tập nâng
   hiệu quả ứng cứu thật; tài liệu có ghi người duyệt nghiệp vụ hoặc ghi "chưa có cố vấn nghiệp vụ duyệt".

---

### Trường hợp biên (Edge Cases)

- **Học viên mở nhầm bàn trực vận hành trong buổi**: bản vận hành không có dữ liệu diễn tập và không có dải "diễn tập"; dải màu riêng
  và tên buổi trên phòng diễn tập giúp phân biệt. Thao tác trên bản vận hành là thao tác thật và theo luật của bản vận hành.
- **Người huấn luyện tiêm tay một tin có số điện thoại thật**: tin bị từ chối (chỉ nhận dải số tổng hợp); không có gì vào kho.
- **Mất điện giữa buổi**: kho và nhật ký của phòng diễn tập bền; khởi động lại thì buổi ở trạng thái tạm dừng, người huấn luyện chạy
  tiếp từ giờ kịch bản đã dừng; báo cáo ghi lần gián đoạn.
- **Lỗi cài nằm trên tin bị gộp vào sự vụ khác**: lỗi được tính trên sự vụ chứa tin đó lúc người nhận trách nhiệm.
- **Hai lỗi cài trên cùng một sự vụ**: mỗi lỗi xếp loại riêng; báo cáo ghi chung một dòng thời gian.
- **Buổi không có lỗi cài**: mã cam kết vẫn được ghi (danh sách rỗng); báo cáo ghi "0 lỗi cài", không tính tỷ lệ chấp nhận.
- **Học viên rút đồng ý sau buổi**: người huấn luyện đánh dấu bí danh rút; báo cáo xuất sau đó loại phần của bí danh đó và tính lại số
  nhóm; nhật ký của buổi không bị sửa.
- **Người huấn luyện cũng thao tác như học viên**: thao tác mang bí danh và vai của người huấn luyện, được tính riêng và không vào chỉ
  số của học viên.
- **Kịch bản dùng tin của tập giữ riêng S2**: không được; kịch bản diễn tập là các mẫu riêng, để tập giữ riêng của F24 không lộ qua học
  viên.
- **Phòng diễn tập chạy trên máy của nút biên xã (F34)**: chạy như một bản riêng ở chế độ diễn tập, không đọc hay ghi dữ liệu của nút.
- **Kết quả của phòng diễn tập và kho nhãn**: thao tác của học viên không bao giờ thành nhãn vận hành (F13, F37) hay ca đánh giá (F24).

## Yêu cầu (Requirements) *(bắt buộc)*

### Yêu cầu chức năng (Functional Requirements)

- **FR-001** [GĐ2+]: Buổi diễn tập PHẢI chạy ở phòng diễn tập có kho, nhật ký, danh sách người dùng và địa chỉ riêng; phòng diễn tập
  CHỈ ĐƯỢC nạp bộ nối giả lập và bộ nối ghi lại, và PHẢI từ chối khởi động khi thấy cấu hình bộ nối thật (AC-F35-01, AC-F35-06).
- **FR-002** [GĐ2+]: Bản vận hành KHÔNG ĐƯỢC có điểm nhận lệnh của người huấn luyện hay sự kiện tiêm (AC-F35-07).
- **FR-003** [GĐ2+]: Mọi màn hình, bản tin cảnh báo chuẩn, báo cáo và thẻ nhiệm vụ của phòng diễn tập PHẢI mang nhãn hoặc trạng thái
  "diễn tập" (AC-F35-01, AC-F35-08).
- **FR-004** [GĐ2+]: Phòng diễn tập CHỈ ĐƯỢC giữ bí danh và vai trong buổi của học viên; từ chối danh sách có dữ liệu dáng họ tên, số
  điện thoại hay thư điện tử (AC-F35-09).
- **FR-005** [GĐ2+]: Dòng sự kiện tiêm PHẢI có tác dụng theo giờ kịch bản và đi qua đường của tính năng sở hữu; tiêm tay qua cùng
  đường, có bản ghi người tiêm; tin tiêm chỉ nhận dải số tổng hợp (AC-F35-10, AC-F35-11).
- **FR-006** [GĐ2+]: "Gọi lại" trong phòng diễn tập KHÔNG ĐƯỢC tạo cuộc gọi; câu trả lời kịch bản chỉ hiện ở màn người huấn luyện
  (AC-F35-12, AC-F35-14).
- **FR-007** [GĐ2+]: Tạm dừng, chạy tiếp, tua PHẢI dùng lệnh của F04 và giữ thứ tự giữa tin và sự kiện tiêm (AC-F35-13).
- **FR-008** [GĐ2+]: Báo cáo sau diễn tập PHẢI có TTO theo hàm của F24, ca P1 bị phân loại thiếu ở hai cột (hệ thống khi tin đến, sau
  quyết định của người), lỗi gộp tách hai loại, danh sách từng ca có dòng thời gian, và mục chỉ số mở rộng do tính năng khác đăng ký
  (AC-F35-02, AC-F35-15, AC-F35-16, AC-F35-17, AC-F35-18).
- **FR-009** [GĐ2+]: Báo cáo nhóm CHỈ ĐƯỢC có số tổng hợp khi nhóm đủ ngưỡng, không xếp hạng; học viên chỉ xem phần của mình; buổi
  chưa hoàn tất được ghi rõ và không dùng trong phép so (AC-F35-19, AC-F35-20).
- **FR-010** [GĐ2+]: Lỗi cài CHỈ ĐƯỢC đặt vào trường đã trích của tin kịch bản hoặc phán đoán "cùng hộ" của cặp tin kịch bản; mọi bước sau chạy nguyên;
  mọi tin kịch bản mang cùng nhãn nguồn "kịch bản diễn tập" và tin gốc luôn hiện đủ (AC-F35-22, AC-F35-23).
- **FR-011** [GĐ2+]: Danh sách lỗi PHẢI được cam kết trong nhật ký lúc bắt đầu và CHỈ ĐƯỢC công bố sau khi buổi kết thúc; công bố không
  khớp mã cam kết bị từ chối (AC-F35-03, AC-F35-21).
- **FR-012** [GĐ2+]: Mỗi lỗi cài PHẢI được xếp tất định vào một trong bốn loại từ nhật ký; báo cáo ghi tỷ lệ chấp nhận và, với ca có
  đánh giá độc lập của F13, đánh giá trước khi thấy đề xuất (AC-F35-03, AC-F35-24, AC-F35-25).
- **FR-013** [GĐ2+]: Phép so trước và sau CHỈ ĐƯỢC ghép hai buổi đã hoàn tất dùng hai biến thể qua bộ kiểm tương đương; báo cáo so có
  giá trị trước, sau, thay đổi, cỡ mẫu, cảnh báo khi khác bản sao số hay nhóm, và bộ kiểm câu chữ chặn câu khẳng định hiệu quả
  (AC-F35-04, AC-F35-26, AC-F35-27, AC-F35-28).
- **FR-014** [GĐ2+]: Mỗi bản sao số PHẢI có bản kê lớp với nguồn, phiên bản, giấy phép, ngày lấy, mã băm và cờ tổng hợp; bộ kiểm bản sao
  số chặn giấy phép phi thương mại hay không rõ, băm lệch, và lớp nhóm dễ tổn thương không ở mức thôn hay có ô nhỏ chưa che
  (AC-F35-05, AC-F35-29, AC-F35-30, AC-F35-31).
- **FR-015** [GĐ2+]: Mỗi học phần PHẢI có mục tiêu, bài giảng, kịch bản hai biến thể, bản sao số, hướng dẫn rút kinh nghiệm, chạy được
  không mạng và qua bộ kiểm câu chữ (AC-F35-32, AC-F35-33, AC-F35-34).
- **FR-016** [GĐ2+]: Thao tác trong phòng diễn tập KHÔNG ĐƯỢC thành nhãn vận hành hay ca đánh giá; chấm điểm và báo cáo KHÔNG ĐƯỢC dùng
  mô hình ngôn ngữ (AC-F35-15, AC-F35-24).

### Thực thể chính (Key Entities)

- **Buổi diễn tập (`DrillSession`) (mới)**: mã buổi, mẫu kịch bản và biến thể, bản sao số và phiên bản, người huấn luyện (bí danh),
  danh sách học viên (bí danh, vai trong buổi), trạng thái (soạn, đang chạy, tạm dừng, kết thúc, chưa hoàn tất), mã cam kết của danh
  sách lỗi, mã commit của phần mềm.
- **Mẫu kịch bản diễn tập (`DrillScenario`) (mới)**: kịch bản phát lại của F04 cộng dòng sự kiện tiêm, câu trả lời kịch bản cho gọi lại,
  kịch bản trích xuất, và các biến thể sinh bằng hạt giống.
- **Sự kiện tiêm (`DrillInject`) (mới)**: giờ kịch bản, loại (tin người dân, trạng thái đội, lớp nguy hiểm, chế độ, lời nhắn vai diễn),
  nội dung, nguồn (dòng thời gian hay tiêm tay), người tiêm.
- **Lỗi cài (`SeededFault`) (mới)**: mã tin kịch bản, chỗ cài (trường đã trích, hoặc phán đoán "cùng hộ" của một cặp tin), giá trị đúng, giá trị cài, mô tả cho
  phần rút kinh nghiệm.
- **Kết quả lỗi cài (`FaultOutcome`) (mới)**: lỗi, sự vụ, loại (bị chấp nhận, người bắt, không gây hậu quả, chưa tới), thao tác và người
  liên quan, đánh giá độc lập nếu có.
- **Báo cáo sau diễn tập (`AfterActionReport`) (mới)**: buổi, chỉ số chính, danh sách từng ca, kết quả lỗi cài, chỉ số mở rộng, cảnh báo,
  câu cố định, phiên bản cách chấm.
- **Phép so trước và sau (`DrillComparison`) (mới)**: hai buổi, kết quả bộ kiểm tương đương, thay đổi từng chỉ số, cỡ mẫu, cảnh báo.
- **Bản sao số (`DigitalTwin`) (mới)**: xã, phiên bản, các lớp kèm nguồn, giấy phép, ngày lấy, mã băm, cờ tổng hợp, kết quả bộ kiểm.
- **Học phần (`TrainingModule`) (mới)**: chủ đề, mục tiêu, bài giảng, mẫu kịch bản, bản sao số, hướng dẫn rút kinh nghiệm, thời lượng,
  người duyệt nghiệp vụ.

## Hợp đồng dữ liệu vào/ra

| Hướng | Hợp đồng | Trường dùng | Kiểm tra ngữ nghĩa |
|---|---|---|---|
| Vào | Kịch bản phát lại, nhãn vàng, lệnh điều khiển (của F04) | tin, giờ lệch, nhãn mức, mã hộ, mã cụm | Kịch bản qua bộ kiểm của F04; không dùng tập giữ riêng S2 |
| Vào, ra | `RawMessage` (của F01, F05) | kênh `replay`, mã tin kịch bản | Tin tiêm chỉ có số trong dải tổng hợp |
| Vào | `ExtractedRequest` (của F07) | trường đã trích, nguồn | Trong phòng diễn tập, tin kịch bản mang nguồn "kịch bản diễn tập"; lỗi chỉ ở trường được phép |
| Vào | Phán đoán cùng hộ của mô hình cho một cặp tin (của F09, GĐ1) | phán đoán cùng hộ, trích dẫn, nguồn | Phán đoán của cặp tin kịch bản lấy từ kịch bản của buổi; quy tắc gộp của F09 chạy nguyên |
| Vào | `Incident`, `TriageDecision`, `DispatchPlan` (của F01, F11, F14) | trạng thái, mức, phương án | Chỉ đọc để chấm; không sửa ngoài thao tác của học viên |
| Vào | `DecisionLogEntry` (của F02) | mọi trường | Mọi chỉ số tính từ nhật ký của phòng diễn tập |
| Vào | Hàm tính TTO (của F24) | nhật ký, nhãn | Dùng nguyên, không viết lại |
| Vào | Đánh giá độc lập trước khi thấy đề xuất (của F13, GĐ1) | đánh giá độc lập, đề xuất, mức cuối | Chỉ đọc |
| Vào | Sổ hộ (của F38) | thôn, cờ dễ tổn thương | Chỉ đếm theo thôn; không chép hộ vào bản sao số |
| Vào | Bộ nối kênh (của F05), hộp thư đi (của F16) | tin ra | Phòng diễn tập chỉ có bộ nối giả lập và bộ nối ghi lại |
| Ra | `DrillSession`, `DrillScenario`, `DrillInject`, `SeededFault`, `FaultOutcome`, `AfterActionReport`, `DrillComparison`, `DigitalTwin`, `TrainingModule` (mới) | như mục Thực thể chính | Báo cáo không có dữ liệu cá nhân; chỉ bí danh |
| Ra | `DecisionLogEntry` | `DRILL:*` (mới) | Chỉ trong nhật ký của phòng diễn tập |

## Trạng thái nghiệp vụ chạm tới

F35 không thêm trạng thái sự vụ và không đổi bảng chuyển của F01. Trong phòng diễn tập, sự vụ đi qua đúng máy trạng thái của bản vận
hành; thao tác của học viên là thao tác thật của phòng diễn tập (qua máy trạng thái và luật chính sách), chỉ tác dụng ra ngoài là tới
bộ nối ghi lại. Buổi diễn tập có vòng đời riêng (soạn → đang chạy ⇄ tạm dừng → kết thúc hoặc chưa hoàn tất); xem data-model.md.

## Bất biến liên quan

| Mã | Cách F35 giữ | Kịch bản kiểm |
|---|---|---|
| AG3 | Thao tác của học viên đi qua luật chính sách và điểm duyệt như thật; tác dụng phụ chỉ tới bộ nối ghi lại; phòng diễn tập từ chối khởi động khi có bộ nối thật | AC-F35-01, AC-F35-06, AC-F35-08 |
| AG5 | Lỗi cài chỉ ở đầu ra của bước có mô hình; mọi bước sau chạy qua máy trạng thái và quy tắc như bản vận hành; sự kiện tiêm đi qua đường của tính năng sở hữu | AC-F35-10, AC-F35-22 |
| AG4 | Sàn P1 chạy nguyên trên đầu ra (kể cả đầu ra có lỗi cài); chỉ người hạ P1 | AC-F35-16, AC-F35-22 |
| AG6 | Phòng diễn tập chỉ giữ bí danh; dữ liệu là tổng hợp; lớp dễ tổn thương chỉ số đếm theo thôn | AC-F35-09, AC-F35-30 |
| AG7 | Phòng diễn tập, bản sao số và học phần chạy không mạng; mọi kết nối ra ngoài là bản giả lập hoặc ghi lại | AC-F35-01, AC-F35-33 |
| AG8 | Báo cáo chỉ ghi số đo của buổi kèm cỡ mẫu; câu cố định; bộ kiểm câu chữ chặn khẳng định hiệu quả; ngưỡng gắn nhãn mục tiêu | AC-F35-04, AC-F35-27, AC-F35-34 |

## Vai trò của LLM

- **LLM làm gì**: không có việc mới. Kịch bản trích xuất của buổi được dựng trước bằng bộ trích xuất sẵn có của F06, F07 (quy tắc hoặc
  mô hình cục bộ); tin tiêm tay trong buổi chạy bộ trích xuất đó như thường.
- **LLM KHÔNG làm gì**: không chọn hay sinh lỗi cài, không chấm, không viết báo cáo hay phần rút kinh nghiệm, không quyết định thay học
  viên.
- **Khi LLM lỗi hoặc chậm**: buổi diễn tập không phụ thuộc mô hình vì tin kịch bản dùng kịch bản trích xuất dựng sẵn; tin tiêm tay dùng
  quy tắc (F07), mang nhãn nguồn.

## Hành động có hậu quả và người phê duyệt

| Hành động | Ai đề xuất | Ai phê duyệt | Luật chính sách | Ghi nhật ký |
|---|---|---|---|---|
| Tạo buổi (mẫu, biến thể, bản sao số, danh sách lỗi) | người huấn luyện | Chính người tạo | — | `DRILL:CREATED` |
| Bắt đầu buổi | người huấn luyện | Chính người huấn luyện | — | `DRILL:STARTED` kèm mã cam kết |
| Tạm dừng, chạy tiếp, tua, kết thúc | người huấn luyện | Chính người huấn luyện | — | `DRILL:PAUSED`, `DRILL:RESUMED`, `DRILL:SEEKED`, `DRILL:ENDED` |
| Tiêm sự kiện tay | người huấn luyện | Chính người huấn luyện | — | `DRILL:INJECTED` |
| Công bố lỗi cài | người huấn luyện, sau khi kết thúc | Hệ thống kiểm mã cam kết | — | `DRILL:FAULTS_REVEALED` |
| Duyệt, sửa, gộp, giao đội trong buổi | học viên | Học viên theo vai trong buổi | Như bản vận hành (POL-001, POL-004, …) | Bản ghi của thao tác, trong nhật ký phòng diễn tập |
| Gửi tin cho người dân, thẻ nhiệm vụ trong buổi | hệ thống theo mẫu | Mẫu đã duyệt | POL-002 | Bản ghi hộp thư đi; tới bộ nối ghi lại |
| Xuất báo cáo sau diễn tập hay báo cáo so | người huấn luyện | Chính người huấn luyện | — | `DRILL:REPORT_EXPORTED` kèm kết quả bộ kiểm câu chữ |
| Đánh dấu học viên rút đồng ý | người huấn luyện | Chính người huấn luyện | — | `DRILL:TRAINEE_WITHDRAWN` |

## Hành vi theo chế độ vận hành

| Chế độ | Hành vi |
|---|---|
| ONLINE | Phòng diễn tập không dùng kết nối ra ngoài; mọi bộ nối là giả lập hoặc ghi lại. Chế độ ONLINE trong buổi là chế độ mô phỏng của phòng diễn tập. |
| DEGRADED | Như ONLINE; sự kiện tiêm "mạng chập chờn" chuyển phòng diễn tập sang DEGRADED qua công tắc của F19 để học viên tập theo luật của chế độ đó. |
| OFFLINE | Chế độ mặc định của phòng diễn tập ở hội trường không mạng; mọi chức năng của buổi, chấm điểm và báo cáo chạy trên máy. |

## Dữ liệu cá nhân

| Trường | Có phải dữ liệu cá nhân? | Lưu ở đâu | Ai được xem | Gửi ra nước ngoài? |
|---|---|---|---|---|
| Tin, sự vụ, số liên lạc trong kịch bản | Không (tổng hợp; số trong dải tổng hợp) | Phòng diễn tập | Học viên, người huấn luyện | Không |
| Bí danh học viên và kết quả từng người | Có (đánh giá năng lực, khi đối chiếu được với người) | Phòng diễn tập (chỉ bí danh); bảng bí danh ↔ người do người huấn luyện giữ ngoài hệ thống | Người huấn luyện; học viên xem phần của mình | Không |
| Văn bản đồng ý của học viên | Có | Người huấn luyện giữ ngoài hệ thống | Người huấn luyện, Vai A | Không |
| Lớp nhóm dễ tổn thương | Không khi chỉ là số đếm theo thôn đã che ô nhỏ | Bản sao số | Mọi người dùng phòng diễn tập | Không |
| Danh sách lỗi cài | Không | Phòng diễn tập, chỉ màn người huấn luyện tới khi công bố | Người huấn luyện; sau công bố, học viên | Không |

## Tiêu chí thành công (Success Criteria) *(bắt buộc)*

### Kết quả đo được (Measurable Outcomes)

- **SC-001**: 0 tin, lệnh hay bản tin tới bộ nối thật trong mọi buổi diễn tập, kiểm thử và phát lại [Mục tiêu].
- **SC-002**: Báo cáo sau diễn tập của buổi 60 sự kiện sẵn sàng trong ≤ 60 giây sau khi kết thúc [Mục tiêu].
- **SC-003**: Mọi chỉ số của báo cáo khớp 100% phép tính độc lập trên nhật ký mẫu dựng tay [Mục tiêu].
- **SC-004**: 0 câu khẳng định hiệu quả ứng cứu thật trong mọi báo cáo và tài liệu học phần đã xuất [Mục tiêu].
- **SC-005**: 0 bản ghi có họ tên, số điện thoại hay vị trí hộ trong bản sao số và báo cáo đã xuất, trên bộ kiểm [Mục tiêu].
- **SC-006**: Mỗi học phần chạy trọn trong 2–3 giờ trên một máy không mạng với ≥ 5 học viên [Mục tiêu].
- **SC-007**: Trong diễn tập thí điểm, đo tỷ lệ chấp nhận gợi ý sai và TTO trước và sau học phần, ghi kèm cỡ mẫu và mã commit; không đặt
  ngưỡng [Mục tiêu].

## Phụ thuộc

- F04 — Trình phát lại: kịch bản, nhãn vàng, đồng hồ kịch bản, tạm dừng và tua, phiên diễn tập mới, bộ chấm mức khi tin đến (PR #20).
- F24 — Bộ khung đánh giá: hàm tính TTO từ nhật ký, quy tắc trung thực của bảng chỉ số, tập giữ riêng không được dùng (PR #20).
- F12 — Bàn trực xã: màn học viên dùng chính bàn trực; màn Diễn tập hiện có (PR #20).
- F13 — Duyệt và ghi đè: sửa trường, tách, gộp, đánh giá độc lập trước khi thấy đề xuất (PR #20).
- F06, F07 — Trích xuất: dựng kịch bản trích xuất; nhãn nguồn (PR #20).
- F09 — Gộp trùng: phán đoán "cùng hộ" của mô hình là chỗ cài lỗi gộp nhầm; quy tắc gộp chạy nguyên (PR #20).
- F14, F23 — Điều động, tìm đường tránh ngập: đội và đường của bản sao số (PR #20).
- F05 — Cổng tiếp nhận và bộ nối kênh: bộ nối giả lập và bộ nối ghi lại (PR #23).
- F16 — Phản hồi người dân: hộp thư đi trong phòng diễn tập (PR #24).
- F38 — Người không lên tiếng: sổ hộ tổng hợp để đếm theo thôn (PR #25).
- F41 — Hệ thiết kế: dải "diễn tập" và màu riêng của phòng diễn tập (PR #33).
- F29, F31, F33, F34 — đăng ký chỉ số diễn tập của mình vào mục chỉ số mở rộng (PR #34, #36, #37, #38).
- Spec do người khác giữ (chỉ tham chiếu, không đặc tả lại ở đây; theo #2): F01, F02, F18 — PR #17, #18, #19 (Minh Ngô); F15, F17, F19,
  F26 — PR #8, #9, #10, #11 (Hiếu Ngô).

## Ngoài phạm vi

- Mô phỏng thủy lực hay dự báo ngập: bản sao số chỉ dùng vùng ngập lịch sử hay tổng hợp, không tính dòng chảy.
- Diễn tập liên tỉnh, diễn tập có nhiều phòng nối với nhau: phiên bản sau.
- Chấm năng lực cá nhân để xếp loại, thi đua hay kỷ luật: không làm.
- Kiểm định thống kê hiệu quả huấn luyện: không làm trong báo cáo; nếu cần là nghiên cứu riêng có giao thức (F24).
- Thực tế ảo hay sa bàn 3D trong buổi: sa bàn 3D là F40; F35 chỉ dùng bàn trực.
- Diễn tập rút mạng của chính bản vận hành: thuộc F19.

## Giả định (Assumptions)

- Buổi diễn tập chạy trên một laptop của người huấn luyện, học viên dùng máy hoặc máy tính bảng nối mạng nội bộ của laptop đó; không
  cần Internet.
- Xã thí điểm và nhóm học viên có ở GĐ2 (câu hỏi Q1 của `docs/tong-the/07-cau-hoi-mo.md`); trước đó mọi kiểm thử chạy với học viên mô
  phỏng bằng script.
- Cố vấn nghiệp vụ phòng thủ dân sự duyệt học liệu khi có (đề án, bảng tuyển người GĐ2); khi chưa có, tài liệu ghi "chưa có cố vấn
  nghiệp vụ duyệt".
- Kịch bản diễn tập là dữ liệu tổng hợp tạo theo quy trình tạo kịch bản của dự án, không dùng tập giữ riêng S2.
- Tên sản phẩm đổi theo PR sửa hiến pháp; F35 không tự đổi.

## Hiện trạng (đối chiếu mã ngày 11/12/2026, commit dace1a6)

| AC-ID | Trạng thái | Bằng chứng (tệp:dòng, tên kiểm thử) | Việc còn lại |
|---|---|---|---|
| AC-F35-01 | Chưa | Màn Diễn tập điều khiển phát lại trên chính bản đang chạy `web/src/app/(console)/dien-tap/page.tsx:1-8`, `web/src/components/console/replay-view.tsx:44-45`; trình phát tiêm thẳng vào bản đang chạy `backend/src/cuunan/replay/runner.py:82-92`; chưa có bộ nối kênh thật nào, tin ra chỉ vào hộp thư đi `backend/src/cuunan/api/main.py:242` | T017, T020, T026, T027, T028, T030, T034, T035 |
| AC-F35-02 | Một phần | Cập nhật 24/12 (Claude, Minh chưa rà): nhật ký mẫu 60 tin chấm khớp đáp án tính tay `backend/tests/drills/test_scoring.py::test_score_matches_hand_answers`; chỉ huy mở báo cáo ở `GET /api/drill/reports/latest`, `backend/tests/drills/test_drill_report_api.py`; báo cáo buổi 60 tin lập trong 0,01 giây `backend/tests/drills/test_scoring_perf.py::test_report_60_events_under_60s`; chưa tự tạo và lưu khi buổi kết thúc | T071, T072 |
| AC-F35-03 | Chưa | — | T080, T083, T090, T091 |
| AC-F35-04 | Chưa | — | T094, T097, T101 |
| AC-F35-05 | Chưa | Dữ liệu tham chiếu tổng hợp có ghi chú trong README, chưa có bản kê lớp kèm nguồn, phiên bản và băm `data/README.md:18-19,53-55`; đa giác ngập tổng hợp `data/reference/flood_zones.geojson` | T102, T106, T109 |
| AC-F35-06 | Chưa | — | T021, T029 |
| AC-F35-07 | Chưa | Điểm phát lại nằm trong chính API vận hành `backend/src/cuunan/api/main.py:273-291` | T007, T012, T022 |
| AC-F35-08 | Một phần | Bản tin cảnh báo chuẩn mặc định trạng thái "Exercise" `backend/src/cuunan/reports/cap.py:38-42`; báo cáo nhanh và thẻ nhiệm vụ chưa có nhãn diễn tập | T023, T031 |
| AC-F35-09 | Chưa | — | T024, T032 |
| AC-F35-10 | Chưa | Kịch bản chỉ có tin, chưa có dòng sự kiện tiêm `backend/src/cuunan/replay/scenario.py:30-52` | T036, T042, T044 |
| AC-F35-11 | Chưa | — | T037, T046 |
| AC-F35-12 | Chưa | — | T038, T041, T047, T050 |
| AC-F35-13 | Chưa | Trình phát chỉ có bắt đầu và dừng `backend/src/cuunan/replay/runner.py:49-61`; tạm dừng và tua thuộc GĐ1 của F04 | T039, T043 |
| AC-F35-14 | Chưa | — | T040, T041, T048, T051, T052 |
| AC-F35-15 | Đạt | Cập nhật 24/12 (Claude, Minh chưa rà): `backend/tests/drills/test_scoring.py::test_tto_uses_f24_function`, `::test_score_pure_and_deterministic`; hàm chung `backend/src/cuunan/drills/ownership.py` | — |
| AC-F35-16 | Đạt | Cập nhật 24/12 (Claude, Minh chưa rà): `backend/tests/drills/test_scoring.py::test_under_triage_two_columns`; người quyết ghi theo vai | — |
| AC-F35-17 | Đạt | Cập nhật 24/12 (Claude, Minh chưa rà): `backend/tests/drills/test_scoring.py::test_merge_errors_by_household` | — |
| AC-F35-18 | Chưa | — | T058, T070 |
| AC-F35-19 | Chưa | — | T059, T062, T066, T071, T076 |
| AC-F35-20 | Một phần | Cập nhật 24/12 (Claude, Minh chưa rà): câu "Buổi chưa hoàn tất" và giờ dừng `backend/tests/drills/test_report.py::test_incomplete_session_report`; chưa có phép so nào để chặn | T071, T097 |
| AC-F35-21 | Chưa | Nhật ký chuỗi băm chỉ ghi thêm có sẵn `backend/src/cuunan/ledger/ledger.py:22,96` | T078, T087, T089 |
| AC-F35-22 | Chưa | Bước trích xuất gọi một dịch vụ thay được `backend/src/cuunan/service/center.py:145,252-256`; khóa hộ của bước gộp hiện lấy từ văn bản tin, chưa có phán đoán cùng hộ của mô hình `backend/src/cuunan/fusion/dedup.py:54,170` | T077, T087 |
| AC-F35-23 | Chưa | Nguồn kết quả chỉ có `live`, `cached`, `rules` `backend/src/cuunan/domain/enums.py:131-136` | T079, T084, T086 |
| AC-F35-24 | Chưa | — | T080, T082, T088, T090 |
| AC-F35-25 | Chưa | — | T081, T090 |
| AC-F35-26 | Chưa | — | T092, T093, T096 |
| AC-F35-27 | Chưa | — | T065, T073, T094, T097 |
| AC-F35-28 | Chưa | — | T095, T097 |
| AC-F35-29 | Chưa | — | T102, T105, T106, T108 |
| AC-F35-30 | Chưa | — | T103, T106 |
| AC-F35-31 | Chưa | — | T104, T107 |
| AC-F35-32 | Chưa | — | T110, T113, T115, T117 |
| AC-F35-33 | Chưa | Bộ kiểm kịch bản có sẵn `data/tools/check_scenario.py` | T111, T113, T114, T115, T116, T117 |
| AC-F35-34 | Chưa | — | T065, T073, T112, T113 |
