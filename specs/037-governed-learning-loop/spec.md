# F37 — Vòng học có quản trị: kho nhãn từ vận hành, cổng phát hành mô hình, quay về phiên bản trước

<!--
  Spec của F37 theo mẫu dự án (.specify/templates/overrides/spec-template.md).
  Quy ước: docs/FEATURES.md mục 5. Tự kiểm: python tools/check_specs.py --strict specs/037-governed-learning-loop
  Spec không chứa tên công nghệ; công nghệ và đường dẫn mã nằm ở plan.md (trừ mục "Hiện trạng").
-->

**Mã tính năng**: F37
**Mô-đun**: M2 (Lõi trí tuệ), M5 (Đánh giá, quản trị và minh bạch)
**Giai đoạn**: GĐ2+
**Cỡ**: M
**Vai phụ trách**: Vai C (kho nhãn, che dữ liệu cá nhân, dựng tập huấn luyện, tinh chỉnh ngoại tuyến, cổng phát hành, chạy bóng ứng viên, giám sát trôi dạt và công bằng); phối hợp Vai B (sổ phát hành, bật và quay về, luật phát hành mô hình, phân phối tới nút biên, bản chiếu nhãn từ nhật ký), Vai A (hội đồng mô hình và an toàn, cơ sở pháp lý cho việc dùng nhãn, mục đích trong đánh giá tác động xử lý dữ liệu), Vai E (bộ ứng viên cài lỗi cho cổng, rà mẫu nhãn, kiểm thử), Vai D (màn hội đồng, màn kho nhãn và rà mẫu, báo cáo trôi dạt và công bằng)
**Nhánh spec**: `spec/F37-governed-learning-loop`
**Thư mục**: `specs/037-governed-learning-loop/`
**Ngày tạo**: 2026-12-10
**Trạng thái**: Nháp
**Chủ spec**: Tiến (theo #2); người làm GĐ2+ theo #2: Minh Ngô
**Đầu vào**: `docs/FEATURES.md` mục 3 (F37); đề án `docs/DE-AN-SAN-PHAM.md` mục 5.1 (tác tử Vòng học: "không tự triển khai, phải qua cổng phát hành"), mục 5.6 (lộ trình mô hình: tinh chỉnh từ nhãn thí điểm), mục 5.7 (bộ khung đánh giá liên tục: hồi quy, red-team, phát lại đầu–cuối, đánh giá chế độ bóng, giám sát trôi dạt), mục 8 tầng D3 (nhãn từ vận hành), mục 9.2 mối đe dọa T10, T11, mục 9.3 (hội đồng mô hình và an toàn, cổng phát hành, thẻ mô hình, giám sát công bằng); hiến pháp `.specify/memory/constitution.md` (nguyên tắc I, II, IV, VI, VII, VIII, IX, XI); `docs/tong-the/05-lo-trinh.md` (GĐ2 thí điểm chế độ bóng); spec F13 (PR #20) cho nhãn vận hành và nút dừng tự động hóa; spec F24 (PR #20) cho bộ ca hồi quy, tập đóng băng, pass^5 và hàm TTO; spec F28 (PR #20) cho thẻ mô hình và đánh giá tác động xử lý dữ liệu; spec F25 (PR #20) cho vết và phiên bản mô hình; spec F07, F09, F11 (PR #20) cho thành phần có phiên bản; spec F02, F18 (PR #18, #19); spec F26 (PR #11); spec F34 (PR #38) cho nút biên; spec F35 (PR #39) cho tách phòng diễn tập khỏi kho nhãn

## Tóm tắt

Mỗi đêm lũ, cán bộ trực sửa những gì máy trích sai: "3 người" thành "5 người", thêm "người già", gộp hai tin cùng một nhà. Mỗi lần
sửa là một bài học, nhưng hiện chỉ nằm trong nhật ký. F37 biến các lần sửa đó thành dữ liệu có quản trị, và giữ chặt cửa ngược lại: không
mô hình nào tự đổi trên máy vận hành.

F37 có năm phần:

- **Kho nhãn từ vận hành**: mọi lần người đổi mức, bác bỏ, sửa trường, tách, gộp, ghi kết quả gọi lại hay đội báo kết quả thực địa thành
  đúng một nhãn: giá trị máy đề xuất, giá trị người chọn, người sửa (mã), thời điểm, mã sự vụ, phiên bản đang chạy, cơ sở pháp lý, nguồn.
  Kho là bản chiếu của nhật ký quyết định, nên không làm chậm hay làm hỏng thao tác của người và dựng lại được từ nhật ký.
- **Tập huấn luyện sạch**: nhãn chỉ vào tập huấn luyện sau khi che dữ liệu cá nhân, qua rà mẫu của người thứ hai, có cơ sở pháp lý cho mục
  đích huấn luyện, và không thuộc tập đóng băng, phát lại hay diễn tập.
- **Cổng phát hành**: một phiên bản mô hình (gồm cả lời nhắc, trọng số và ngưỡng) chỉ được bật khi qua đủ hồi quy, bất biến, red-team,
  pass^5, không làm tăng ca P1 bị phân loại thiếu trên tập đóng băng, chạy bóng tối thiểu một tuần với thay đổi lớn, có thẻ mô hình và người
  duyệt có tên trong hội đồng. Không ai bỏ qua được một bước của cổng.
- **Bật và quay về**: bật chỉ bằng thao tác của người qua luật chính sách; quay về phiên bản trước bằng một lệnh, chạy được khi mất mạng, kể
  cả trên nút biên xã.
- **Giám sát trôi dạt và công bằng**: số đo hằng ngày và báo cáo hằng tuần trong mùa lũ theo nhóm (không dấu và có dấu, giọng ba miền, xã gần
  và xã xa, người báo hộ và người tự báo); chỉ cảnh báo cho hội đồng, không tự làm gì.

Tinh chỉnh mô hình nhỏ chạy ngoại tuyến trên máy riêng, từ tập huấn luyện sạch; kết quả chỉ là ứng viên. F37 không thêm trạng thái sự vụ,
không đổi luật xếp mức hay sàn P1, và không cho mô hình học để quyết mức hay phân công.

## Clarifications

### Phiên 2026-12-10

- H: "Phiên bản mô hình" trong F37 gồm những gì? → Đ: Một bản phát hành gồm mọi thành phần quyết định hành vi học được hay hiệu chỉnh được,
  ngoài mã quy tắc: mô hình ngôn ngữ cục bộ dùng để trích xuất (tên và mã băm trọng số), mô hình đã tinh chỉnh nếu có, lời nhắc và lược đồ
  đầu ra, mô hình phân loại tinh chỉnh nếu có, mô hình đám mây cho ca khó (mã phiên bản cố định của nhà cung cấp), trọng số và ngưỡng xếp mức
  của F11, ngưỡng gộp trùng của F09, và mô hình giọng nói, mô hình ảnh khi F20, F21 đăng ký. Mã quy tắc và luật chính sách thay qua quy trình
  mã (duyệt mã, kiểm thử tự động của F27) và quy trình phát hành luật của F18; bản phát hành ghi phiên bản bộ quy tắc và bộ luật đang chạy
  nhưng không thay chúng. Mỗi quyết định trong nhật ký mang mã bản phát hành. Căn cứ: đề án mục 9.3 (hội đồng duyệt "mọi thay đổi mô hình,
  prompt, bộ luật và trọng số"); hiến pháp nguyên tắc IV.
- H: Thế nào là "thay đổi lớn" phải chạy bóng tối thiểu một tuần? → Đ: Thay đổi lớn là đổi mô hình nền hay mã băm trọng số, thay bằng hay đổi
  mô hình đã tinh chỉnh, đổi lược đồ đầu ra, đổi trọng số hay ngưỡng xếp mức, đổi ngưỡng gộp trùng, đổi mô hình đám mây, đổi mô hình giọng nói hay ảnh.
  Thay đổi nhỏ chỉ là đổi lời văn của lời nhắc với cùng lược đồ, và trên tập đóng băng không ca nào đổi mức hay đổi một trường an toàn (số
  người, nhóm dễ tổn thương, loại nguy hiểm tính mạng, "đã an toàn") so với bản đang chạy; nếu có ca đổi, hệ thống tự xếp thành thay đổi lớn.
  Người đề nghị không tự chọn loại.
- H: Ai duyệt, và có ai được bỏ qua một bước của cổng không? → Đ: Người duyệt là thành viên hội đồng mô hình và an toàn, có tên trong nhật
  ký, khác người đề nghị. Thay đổi nhỏ cần một người duyệt, thay đổi lớn cần hai. Mọi bước của cổng là bắt buộc; hội đồng không có quyền miễn
  một bước. Bước không qua thì sửa ứng viên và chạy lại cổng. Căn cứ: danh mục tiêu chí 2; đề án mục 9.3.
- H: Nhãn sinh ra lúc nào, và nếu ghi nhãn lỗi thì thao tác của người có bị chặn không? → Đ: Nhãn là bản chiếu của nhật ký quyết định: sau
  mỗi bản ghi thao tác của người, bộ chiếu tạo đúng một nhãn, khóa theo số thứ tự bản ghi. Thao tác của người không bao giờ chờ hay hỏng vì kho
  nhãn; bộ chiếu chạy lại được và dựng lại toàn bộ kho từ nhật ký. Nhãn từ phiên phát lại gắn nguồn "phát lại"; phòng diễn tập (F35) không
  bao giờ sinh nhãn.
- H: Dùng nhãn từ vận hành thật để huấn luyện có cơ sở pháp lý không? → Đ: Việc xử lý dữ liệu khi cứu nạn dựa vào Luật Bảo vệ dữ liệu cá
  nhân 91/2025/QH15 Điều 19 khoản 1 điểm a (bảo vệ tính mạng, sức khỏe trong trường hợp cấp bách; sửa ngày 23/12/2026 theo
  F28 `tu-phan-loai-ai.md`). Dùng lại để cải thiện mô hình là một mục đích khác, phải có dòng
  riêng trong đánh giá tác động xử lý dữ liệu (F28) được Vai A duyệt. Tới khi có dòng đó, kho vẫn thu nhãn (dùng cho đánh giá mức khớp nội
  bộ, như F13 đã cho), nhưng bộ dựng tập từ chối đưa nhãn từ dữ liệu thật vào tập huấn luyện, ghi lý do "chưa có cơ sở pháp lý cho mục đích
  huấn luyện". Dữ liệu tổng hợp và ghi âm có đồng ý không bị chặn ở bước này.
- H: Che dữ liệu cá nhân trong tập huấn luyện đến mức nào? → Đ: Thay số điện thoại, thư điện tử, họ tên, số giấy tờ, biển số, số nhà và tên
  đường bằng nhãn giữ chỗ có loại; giữ tên thôn, xã, tuổi, số người, nhóm dễ tổn thương vì đó là thứ mô hình phải học. Sau khi dựng, một bộ
  quét độc lập chạy trên toàn tập; còn một chuỗi có dáng dữ liệu cá nhân thì tập không được dựng. Tập huấn luyện chỉ dùng nội bộ; công bố
  ra ngoài nằm ngoài phạm vi.
- H: "Lấy mẫu kiểm của người thứ hai" làm thế nào? → Đ: Nhãn gom theo lô (theo tuần và theo xã). Mỗi lô rút ngẫu nhiên 10%, tối thiểu 20 nhãn,
  cả lô nếu ít hơn 20 `[Mục tiêu]`. Người rà là người thứ hai, không phải người đã sửa trong lô, xem văn bản đã che và chấm từng nhãn "đúng",
  "sai" hay "không rõ". Tỷ lệ sai trên 5% `[Mục tiêu]` thì cả lô bị loại khỏi huấn luyện, vẫn giữ cho đánh giá kèm cờ. Nhãn là "người đã chọn
  gì", không mặc nhiên là sự thật; rà mẫu là chỗ bắt lần sửa nhầm.
- H: Chạy bóng ứng viên khác "chế độ bóng" của thí điểm thế nào? → Đ: Chế độ bóng của thí điểm (GĐ2) là cả hệ thống chạy song song với cách
  làm cũ của xã, người trực ghi lại quyết định thật và các ghi đó thành nhãn. Chạy bóng ứng viên là chạy một bản phát hành chưa bật trên bản
  sao của mọi tin vào, cạnh bản đang chạy: kết quả của ứng viên được lưu riêng để so, không hiện trong luồng quyết định, không vào nhật ký
  quyết định như một quyết định, và không làm chậm bản đang chạy.
- H: Quay về phiên bản trước do ai làm và có cần duyệt không? → Đ: Thành viên hội đồng hay người chỉ huy đang trực làm được bằng một lệnh hay
  một nút, kèm lý do, không cần người thứ hai, vì đích chỉ có thể là một bản đã từng được duyệt và chưa bị thu hồi vì lý do an toàn. Hệ
  thống không tự quay về và không tự bật: cảnh báo trôi dạt chỉ gợi ý. Khi cần dừng cả đề xuất của máy, dùng nút dừng tự động hóa của F13.
- H: Các nhóm công bằng xác định thế nào? → Đ: "Không dấu" là tin có tỷ lệ ký tự có dấu dưới ngưỡng của F06; "giọng ba miền" là miền của tỉnh
  nơi xã nhận cuộc gọi (chỉ cho tin từ kênh giọng nói, là đại diện, không phải giọng thật của người gọi); "xã xa" là xã có thời gian đi từ
  điểm đóng quân của đội gần nhất trên 60 phút `[Mục tiêu]` theo ma trận của F23; "người báo hộ" là tin có trường người báo không phải nạn
  nhân. Mỗi ô có cỡ mẫu và khoảng tin cậy; ô dưới 20 sự vụ `[Mục tiêu]` ghi "chưa đủ mẫu".

## Kịch bản người dùng và kiểm thử (User Scenarios & Testing) *(bắt buộc)*

Mọi story đều ở GĐ2+ (GĐ2: kho nhãn từ chế độ bóng của thí điểm, cổng phát hành cho việc đổi mô hình cục bộ, đổi lời nhắc, trọng số; chạy
bóng ứng viên; quay về; giám sát; GĐ3: tinh chỉnh mô hình nhỏ khi đủ 1.000 nhãn đã rà `[Mục tiêu]`, phát hành tới nút biên). Ngày 12/12 và
Chung kết chỉ có bộ ca hồi quy của F24 và việc xuất nhãn vận hành chưa rà của F13.

### User Story 1 — Mỗi lần sửa của người thành một nhãn có quản trị [GĐ2+] (Ưu tiên story: Cao)

**Vai trò người dùng**: cán bộ trực xã, chỉ huy xã (người sửa); kỹ sư AI, người rà nhãn (người dùng kho)

02:10, máy trích "3 người" từ tin "nha co ba me con toi voi ong noi". Chị Hạnh gọi lại, sửa thành 4 người và thêm "người già". Chị không
làm gì thêm. Sáng hôm sau, kho nhãn có hai nhãn: trường "số người" từ 3 thành 4, trường "nhóm dễ tổn thương" thêm "người già", mỗi nhãn
có mã người sửa, giờ, mã sự vụ, phiên bản đang chạy và cơ sở pháp lý. Không nhãn nào có số điện thoại hay tên ông nội.

**Vì sao ưu tiên này**: không có nhãn thì không đo được máy sai ở đâu ngoài kịch bản tổng hợp, và mọi phần khác của vòng học không có đầu
vào. Nhãn thiếu, trùng hay mang dữ liệu cá nhân thô thì hỏng từ gốc.

**Kiểm thử độc lập (Independent Test)**: phát lại S1 có các lần đổi mức, bác bỏ, sửa trường, tách, gộp, ghi kết quả gọi lại và đội báo kết
quả; đếm nhãn theo bản ghi nhật ký; tắt bộ chiếu giữa chừng rồi bật lại; xóa kho và dựng lại từ nhật ký; chạy cùng thao tác trong phòng diễn
tập.

**Kịch bản chấp nhận (Acceptance Scenarios)**:

1. **AC-F37-01** (tiêu chí 1 của danh mục) — **Given** cán bộ trực sửa trường "số người" của một sự vụ, **When** lưu, **Then** kho nhãn có
   một nhãn kèm giá trị trước, giá trị sau, người sửa, thời điểm và mã sự vụ, không có dữ liệu cá nhân thô.
2. **AC-F37-07** — **Given** một phiên có đủ bảy loại thao tác của người (đổi mức, bác bỏ, sửa trường, tách, gộp, kết quả gọi lại, kết quả
   thực địa của đội), **When** bộ chiếu chạy, **Then** mỗi bản ghi thao tác có đúng một nhãn với loại tương ứng, giá trị máy đề xuất, giá trị
   người chọn, lý do đã che, mã người (không họ tên), mã bản phát hành, phiên bản bộ quy tắc, nguồn và cơ sở pháp lý.
3. **AC-F37-08** — **Given** kho nhãn không ghi được (đĩa đầy, kho khóa), **When** cán bộ đổi mức một sự vụ, **Then** thao tác vẫn xong như
   thường; khi kho ghi lại được, bộ chiếu bù đúng các nhãn còn thiếu, không nhãn nào trùng; xóa kho rồi dựng lại từ nhật ký cho cùng tập nhãn.
4. **AC-F37-09** — **Given** thao tác trong phiên phát lại, **When** sinh nhãn, **Then** nhãn mang nguồn "phát lại"; thao tác trong phòng diễn
   tập (F35) không sinh nhãn nào, và đường đọc kho từ chối thư mục dữ liệu của phòng diễn tập.
5. **AC-F37-10** — **Given** thao tác của người trên nút biên xã (F34) khi mất mạng, **When** nút đồng bộ lại với máy chủ, **Then** nhãn của
   các thao tác đó có trong kho đúng một lần, mang mã nút và giờ gốc của thao tác.

---

### User Story 2 — Tập huấn luyện sạch: che, rà mẫu người thứ hai, loại trừ [GĐ2+] (Ưu tiên story: Cao)

**Vai trò người dùng**: kỹ sư AI (dựng tập), người rà nhãn (người thứ hai), Vai A (cơ sở pháp lý)

Cuối tuần thứ hai của thí điểm, kho có 640 nhãn của xã Hòa Thịnh. Anh Quân (người rà) nhận lô tuần 2: 64 nhãn được rút ngẫu nhiên, anh chấm
từng nhãn trên văn bản đã che và thấy 2 nhãn sai (người trực gõ nhầm 40 thành 4 người). Lô đạt. Kỹ sư AI dựng tập: bộ quét không thấy số
điện thoại hay tên nào; 31 nhãn từ tin có người đã yêu cầu xóa bị loại; tin thuộc tập đóng băng bị loại theo mã băm.

**Vì sao ưu tiên này**: tập huấn luyện mang dữ liệu cá nhân thô, lần sửa nhầm, hay rò tập đóng băng thì mô hình mới hoặc vi phạm pháp luật,
hoặc học sai, hoặc có số đo đẹp giả. Ba lỗi này không sửa được sau khi đã huấn luyện.

**Kiểm thử độc lập (Independent Test)**: dựng tập từ kho nhãn mẫu có cài số điện thoại, tên sau danh xưng, số nhà; lô có tỷ lệ sai trên và
dưới ngưỡng; nhãn trùng tin của tập đóng băng; nhãn từ phát lại; nhãn có yêu cầu xóa; cờ cơ sở pháp lý bật và tắt.

**Kịch bản chấp nhận (Acceptance Scenarios)**:

1. **AC-F37-05** (tiêu chí 5 của danh mục) — **Given** một tập huấn luyện dựng từ kho nhãn, **When** kiểm, **Then** không có số điện thoại, tên
   hay địa chỉ chi tiết thô nào.
2. **AC-F37-11** — **Given** một lô nhãn, **When** rút mẫu rà, **Then** mẫu là 10% của lô, tối thiểu 20 nhãn, cả lô nếu ít hơn 20 `[Mục tiêu]`,
   rút ngẫu nhiên có ghi hạt giống; người rà không phải người đã sửa nhãn nào trong lô; lô có tỷ lệ sai trên 5% `[Mục tiêu]` không vào tập
   huấn luyện và mang cờ "lô bị loại".
3. **AC-F37-12** — **Given** nhãn từ tin thuộc tập đóng băng (theo mã băm trong sổ đóng băng của F04, F24), nhãn nguồn "phát lại", hay nhãn
   từ tin mà người dân đã phản đối hay yêu cầu xóa, **When** dựng tập, **Then** các nhãn đó không vào tập, bảng kê của tập ghi số bị loại
   theo từng lý do.
4. **AC-F37-13** — **Given** chưa có dòng mục đích huấn luyện được duyệt trong đánh giá tác động xử lý dữ liệu, **When** dựng tập có nhãn từ
   dữ liệu thật, **Then** bộ dựng từ chối các nhãn đó với lý do "chưa có cơ sở pháp lý cho mục đích huấn luyện"; nhãn từ dữ liệu tổng hợp
   vẫn dựng được.
5. **AC-F37-14** — **Given** một tập đã dựng, **When** xem bảng kê, **Then** có mã băm của tập, danh sách lô và mã băm từng lô, phiên bản bộ
   che, số nhãn theo loại, số bị loại theo lý do và người dựng; dựng lại từ cùng kho, cùng tham số cho cùng mã băm.
6. **AC-F37-15** — **Given** loại nhãn "đổi mức" hay "phân công", **When** dựng tập huấn luyện cho mô hình trích xuất, **Then** các nhãn đó
   không phải là mục tiêu học; chúng chỉ vào báo cáo đánh giá mức khớp và báo cáo hiệu chuẩn cho hội đồng.

---

### User Story 3 — Cổng phát hành không có ngoại lệ [GĐ2+] (Ưu tiên story: Cao)

**Vai trò người dùng**: kỹ sư AI (đề nghị), hội đồng mô hình và an toàn (duyệt)

Máy demo đang chạy mô hình nhỏ; đội muốn đổi sang mô hình lớn hơn trên máy thí điểm. Kỹ sư AI đăng ký ứng viên. Cổng chạy hồi quy, bất biến,
red-team, pass^5 và so ca P1 trên tập đóng băng. Ứng viên tốt hơn ở hầu hết trường, nhưng bỏ sót "nằm liệt" trong một tin không dấu nên một ca
P1 thành P2 ở lượt thứ 3 của 5. Cổng đỏ. Không ai trong hội đồng có nút "duyệt dù sao".

**Vì sao ưu tiên này**: đổi mô hình là cách nhanh nhất làm hỏng âm thầm một hệ thống đang chạy đúng (đề án, mối đe dọa T11). Một ca P1 bị phân
loại thiếu là thứ không đổi được bằng mọi cải thiện khác.

**Kiểm thử độc lập (Independent Test)**: chạy cổng với bộ ứng viên cài lỗi: một ứng viên làm hỏng một ca hồi quy, một ứng viên vỡ một bất
biến, một ứng viên để lọt một ca chèn lệnh, một ứng viên có pass^5 dưới ngưỡng, một ứng viên chỉ hạ một ca P1 ở một lượt; một ứng viên tốt;
thử duyệt bằng chính người đề nghị; thử bật trước khi đủ người duyệt; đổi một byte của ứng viên sau khi cổng đã qua.

**Kịch bản chấp nhận (Acceptance Scenarios)**:

1. **AC-F37-02** (tiêu chí 2 của danh mục) — **Given** một phiên bản mô hình mới, **When** đề nghị phát hành, **Then** phiên bản chỉ được bật
   khi qua đủ cổng (hồi quy, bất biến, red-team, pass^5 ≥ 0,9 `[Mục tiêu]`) và có người duyệt có tên trong nhật ký.
2. **AC-F37-03** (tiêu chí 3 của danh mục) — **Given** mô hình mới làm tăng số ca P1 bị phân loại thiếu trên tập đóng băng, **When** chạy cổng,
   **Then** phát hành bị chặn bất kể các chỉ số khác.
3. **AC-F37-16** — **Given** một ca P1 trên tập đóng băng mà bản đang chạy xếp đúng, **When** ứng viên xếp ca đó thấp hơn P1 ở bất kỳ lượt nào
   trong 5 lượt, **Then** cổng chặn và chỉ đúng ca, lượt, trường trích xuất khác nhau; tổng số ca P1 bị phân loại thiếu không tăng cũng không
   cứu được ứng viên.
4. **AC-F37-17** — **Given** cổng đã qua cho một ứng viên, **When** bất kỳ thành phần nào của ứng viên đổi (một byte trọng số, một chữ trong
   lời nhắc, một trọng số xếp mức), **Then** kết quả cổng cũ không còn giá trị; ứng viên phải chạy lại cổng từ đầu.
5. **AC-F37-18** — **Given** ứng viên đã qua cổng, **When** duyệt, **Then** người đề nghị không duyệt được; thay đổi nhỏ cần một, thay đổi lớn
   cần hai thành viên hội đồng; loại thay đổi do hệ thống xếp theo bảng của Clarifications, người đề nghị không chọn.
6. **AC-F37-19** — **Given** một bước của cổng không qua, **When** thành viên hội đồng mở màn duyệt, **Then** không có thao tác miễn bước hay
   duyệt dù sao; màn chỉ cho "từ chối" kèm lý do hoặc chờ ứng viên mới.
7. **AC-F37-20** — **Given** bản phát hành có thành phần mô hình đám mây, **When** chạy cổng khi mất mạng, **Then** bước của thành phần đó ghi
   "bỏ qua: cần mạng", cổng không qua, và bản chỉ được duyệt sau khi chạy lại cổng có mạng.

---

### User Story 4 — Chạy bóng ứng viên tối thiểu một tuần với thay đổi lớn [GĐ2+] (Ưu tiên story: Cao)

**Vai trò người dùng**: kỹ sư AI, hội đồng mô hình và an toàn

Ứng viên đã sửa qua cổng. Đây là thay đổi lớn, nên nó chạy bóng cạnh bản đang chạy ở xã thí điểm. Bảy ngày, 412 tin. Báo cáo bóng: hai bản
khớp mức ở 96% sự vụ; ở 3 sự vụ ứng viên xếp cao hơn và người trực cũng đã nâng; không sự vụ nào ứng viên xếp thấp hơn quyết định cuối của
người ở ca P1. Thời gian xử lý của bản đang chạy không đổi. Người trực không thấy gì khác trên màn hình.

**Vì sao ưu tiên này**: tập đóng băng là tin tổng hợp; tin thật của mùa lũ mới có thể khác. Chạy bóng là cách duy nhất thấy ứng viên trên tin
thật mà không để nó quyết gì.

**Kiểm thử độc lập (Independent Test)**: phát lại một dòng tin như tin thật với đồng hồ tăng tốc qua bảy ngày; so kết quả của hai bản; đo thời
gian xử lý của bản đang chạy khi bật và tắt chạy bóng; dừng ứng viên giữa chừng; thử bật thay đổi lớn khi chưa đủ ngày hay đủ tin.

**Kịch bản chấp nhận (Acceptance Scenarios)**:

1. **AC-F37-21** — **Given** ứng viên là thay đổi lớn, **When** đề nghị bật, **Then** cần chạy bóng đủ 7 ngày và tối thiểu 200 tin thật
   `[Mục tiêu]`; chưa đủ thì màn duyệt ghi "chưa đủ chạy bóng: x ngày, y tin" và không bật được.
2. **AC-F37-22** — **Given** ứng viên đang chạy bóng, **When** tin vào, **Then** kết quả của ứng viên được lưu riêng kèm mã bản phát hành của
   nó, không hiện trên bàn trực, không đổi trạng thái sự vụ, không vào nhật ký quyết định như một quyết định, và không tin nào gửi ra ngoài.
3. **AC-F37-23** — **Given** máy vận hành đang tải cao, **When** chạy bóng, **Then** thời gian xử lý p95 của bản đang chạy không tăng quá 10%
   `[Mục tiêu]`; vượt thì chạy bóng tạm dừng và ghi khoảng bị bỏ, không bao giờ làm chậm bản đang chạy.
4. **AC-F37-24** — **Given** hết thời gian chạy bóng, **When** dựng báo cáo bóng, **Then** báo cáo có số tin, số sự vụ, tỷ lệ khớp mức và khớp
   từng trường, danh sách sự vụ P1 (theo quyết định cuối của người) mà ứng viên xếp thấp hơn, thời gian xử lý, tỷ lệ rơi về quy tắc, kèm cỡ
   mẫu và khoảng tin cậy; mỗi sự vụ P1 ứng viên xếp thấp hơn chặn phát hành như ở cổng.

---

### User Story 5 — Bật có duyệt, quay về bằng một lệnh [GĐ2+] (Ưu tiên story: Cao)

**Vai trò người dùng**: hội đồng mô hình và an toàn, người chỉ huy đang trực, quản trị

Ba ngày sau khi bật bản mới, báo cáo trôi dạt cho thấy tỷ lệ rơi về quy tắc của xã Hòa Thịnh tăng từ 4% lên 19%. 23:40, anh Phúc (chỉ huy
đang trực) bấm "Quay về bản trước", ghi lý do. Hai phút sau mọi quyết định mới mang mã bản trước; nút biên của xã đang mất mạng cũng quay về
bằng lệnh tại chỗ. Hội đồng nhận thông báo, sáng hôm sau mở xem.

**Vì sao ưu tiên này**: cổng tốt đến đâu vẫn có lúc sai trên tin thật. Khi đó cách quay về phải nhanh hơn cách gọi được kỹ sư AI lúc nửa đêm.

**Kiểm thử độc lập (Independent Test)**: bật một bản đã duyệt; quay về; đo thời gian từ lệnh đến khi quyết định mới mang mã bản trước; quay về
khi mất mạng; quay về trên nút biên rồi đồng bộ; thử bật bản chưa duyệt, thử quay về một bản đã thu hồi vì an toàn, thử bằng vai không có
quyền.

**Kịch bản chấp nhận (Acceptance Scenarios)**:

1. **AC-F37-04** (tiêu chí 4 của danh mục) — **Given** một mô hình đang chạy, **When** người có quyền bấm quay về phiên bản trước, **Then** phiên
   bản trước được khôi phục trong ≤ 5 phút `[Mục tiêu]` và có bản ghi nhật ký.
2. **AC-F37-32** — **Given** một bản đã qua cổng và đủ người duyệt, **When** thành viên hội đồng bật, **Then** việc bật đi qua luật phát hành
   mô hình (mới); bật bản chưa đủ điều kiện, bật bằng tác nhân không phải người, hay bật trong phòng diễn tập một bản không phải bản đã duyệt
   bị chặn; mỗi lần bật có một bản ghi nhật ký kèm mã băm của bản.
3. **AC-F37-25** — **Given** máy chủ và nút biên mất mạng, **When** quay về, **Then** quay về chạy được vì bản trước vẫn nằm trên máy; trên nút
   biên, lệnh tại chỗ quay về bản đã duyệt có trên nút, bản ghi được hợp nhất khi đồng bộ lại (F34).
4. **AC-F37-26** — **Given** một bản đã bị thu hồi vì lý do an toàn, **When** ai đó chọn quay về bản đó, **Then** bị từ chối; đích quay về chỉ
   là bản đã từng được duyệt và chưa bị thu hồi.
5. **AC-F37-27** — **Given** máy chủ bật một bản mới, **When** nút biên đồng bộ, **Then** nút chỉ bật bản có mã băm và chữ ký duyệt khớp với
   máy chủ; bản lệch mã băm bị từ chối và giữ bản đang chạy.
6. **AC-F37-28** — **Given** chưa có bản phát hành nào được duyệt (máy mới cài), **When** hệ thống chạy, **Then** dùng bản khởi đầu ghi trong
   mã (bộ quy tắc, không mô hình) và ghi "chưa có bản phát hành đã duyệt"; không mô hình nào tự lên vận hành.

---

### User Story 6 — Thẻ mô hình và hồ sơ cho mỗi phiên bản [GĐ2+] (Ưu tiên story: Trung bình)

**Vai trò người dùng**: hội đồng mô hình và an toàn, Vai A, cơ quan kiểm tra

Thanh tra hỏi: "bản đang chạy ở xã là bản nào, học từ dữ liệu gì, ai duyệt, sai ở đâu?" Quản trị mở hồ sơ bản phát hành: thẻ mô hình có mục
đích, thành phần, mã băm, tập huấn luyện (mã băm, số nhãn, không dữ liệu thật nếu chưa có cơ sở pháp lý), số đo trên tập đóng băng dẫn
nguồn, số đo theo nhóm, ca hỏng đã biết, giới hạn, người duyệt và ngày bật.

**Vì sao ưu tiên này**: Luật Trí tuệ nhân tạo 134/2025 và Nghị định 142/2026 đòi hồ sơ và khả năng giải trình với hệ thống có thể gây hại tới
tính mạng (đề án mục 10). Bản không có hồ sơ là bản không giải trình được.

**Kiểm thử độc lập (Independent Test)**: dựng thẻ mô hình cho một ứng viên đã qua cổng; chạy bước kiểm thẻ của F28; cài một số đo lấy từ tập
phát triển; thử bật bản có thẻ không qua kiểm.

**Kịch bản chấp nhận (Acceptance Scenarios)**:

1. **AC-F37-29** — **Given** ứng viên đã qua cổng, **When** dựng thẻ mô hình, **Then** thẻ có mục đích, thành phần và mã băm, giấy phép từng
   thành phần, tập huấn luyện (mã băm, số nhãn theo nguồn), mọi số đo lấy từ kết quả cổng trên tập đóng băng có dẫn nguồn, số đo theo nhóm,
   ca hỏng đã biết, giới hạn; bước kiểm thẻ của F28 qua.
2. **AC-F37-30** — **Given** thẻ có một số đo dẫn nguồn là tập phát triển hay không dẫn nguồn, **When** đề nghị bật, **Then** bị chặn cho tới
   khi thẻ qua kiểm.
3. **AC-F37-31** — **Given** một thành phần có giấy phép phi thương mại, AGPL hay không rõ (trọng số, mô hình đã tinh chỉnh, mô hình nền), **When** đăng
   ký ứng viên, **Then** bị từ chối ngay, không chạy cổng.

---

### User Story 7 — Giám sát trôi dạt và công bằng theo nhóm [GĐ2+] (Ưu tiên story: Trung bình)

**Vai trò người dùng**: hội đồng mô hình và an toàn, kỹ sư AI

Thứ hai đầu tháng 10, hội đồng nhận báo cáo tuần: tỷ lệ phân loại thiếu của tin không dấu là 6,1% (n = 82), của tin có dấu là 2,0% (n = 150),
khoảng tin cậy không chồng nhau, có cờ "chênh lệch cần xem". Dòng giọng ba miền ghi "chưa đủ mẫu" vì xã thí điểm mới có 9 cuộc gọi. Hội đồng
mở danh sách ca để xem, không hệ thống nào tự đổi gì.

**Vì sao ưu tiên này**: một hệ thống tốt trung bình vẫn có thể bỏ quên đúng nhóm yếu nhất: người già không gõ được dấu, xã xa, người báo hộ
cho hàng xóm. Không đo theo nhóm thì không biết.

**Kiểm thử độc lập (Independent Test)**: dựng báo cáo từ nhật ký mẫu có nhóm cài chênh lệch; nhóm có cỡ mẫu nhỏ; số đo trôi dạt khi phân bố
trường đổi; kiểm không có hành động tự động nào sau cảnh báo.

**Kịch bản chấp nhận (Acceptance Scenarios)**:

1. **AC-F37-06** (tiêu chí 6 của danh mục) — **Given** báo cáo công bằng hằng tuần, **When** dựng, **Then** có tỷ lệ
   phân loại thiếu và TTO theo các nhóm: không dấu so với có dấu, giọng ba miền, xã gần so với xã xa, người báo hộ so với người tự báo.
2. **AC-F37-33** — **Given** một ô có dưới 20 sự vụ `[Mục tiêu]`, **When** dựng báo cáo, **Then** ô ghi "chưa đủ mẫu" thay cho tỷ lệ; mọi ô
   khác có cỡ mẫu và khoảng tin cậy; báo cáo không có dòng nào nhận ra được một người hay một hộ.
3. **AC-F37-34** — **Given** số đo hằng ngày (phân bố trường trích xuất, tỷ lệ rơi về quy tắc, tỷ lệ chuyển người, tỷ lệ người ghi đè theo
   xã) vượt ngưỡng `[Mục tiêu]` so với cửa sổ chuẩn của bản đang chạy, **When** dựng, **Then** hội đồng nhận cảnh báo trôi dạt kèm số đo; hệ
   thống không tự quay về, không tự bật, không tự đổi ngưỡng.
4. **AC-F37-35** — **Given** ngoài mùa lũ của tỉnh, **When** tới lịch tuần, **Then** báo cáo vẫn dựng được theo yêu cầu, có nhãn "ngoài mùa lũ"
   và cỡ mẫu thật; lịch hằng tuần tự bật trong mùa lũ do quản trị đặt.

---

### User Story 8 — Tinh chỉnh mô hình nhỏ ngoại tuyến, có hồ sơ huấn luyện [GĐ2+] (Ưu tiên story: Trung bình)

**Vai trò người dùng**: kỹ sư AI

Kho có 1.240 nhãn đã rà và đã có cơ sở pháp lý cho mục đích huấn luyện. Kỹ sư AI dựng tập, chép sang máy huấn luyện không nối mạng, chạy
tinh chỉnh từ một mô hình nền giấy phép mở. Kết quả là một mô hình đã tinh chỉnh kèm hồ sơ: mã băm tập, mã băm mô hình nền và giấy phép, phiên bản mã,
tham số, hạt giống, thời lượng. Mô hình đó được đăng ký thành ứng viên; nó chưa làm gì trên máy vận hành.

**Vì sao ưu tiên này**: đề án dựa trên kết quả đã công bố là mô hình tinh chỉnh vượt mô hình lớn không tinh chỉnh ở phân loại tin cứu nạn.
Nhưng huấn luyện không ghi hồ sơ thì không ai lặp lại hay kiểm được, và huấn luyện có mạng là một đường rò dữ liệu.

**Kiểm thử độc lập (Independent Test)**: chạy lượt huấn luyện nhỏ trên tập tổng hợp với mạng bị chặn; chạy lại cùng hồ sơ cho cùng mã băm (trên
cùng phần cứng và chế độ tất định); thử tập có tin của tập đóng băng; thử mô hình nền không có giấy phép mở; thử đăng ký kết quả không có hồ
sơ.

**Kịch bản chấp nhận (Acceptance Scenarios)**:

1. **AC-F37-36** — **Given** một lượt huấn luyện, **When** chạy, **Then** mọi kết nối ra ngoài bị chặn; lượt ghi hồ sơ gồm mã băm tập, mã băm
   và giấy phép mô hình nền, phiên bản mã, tham số, hạt giống, phần cứng, thời lượng; kết quả chỉ đăng ký được thành ứng viên khi có hồ sơ khớp.
2. **AC-F37-37** — **Given** tập huấn luyện chứa một tin thuộc tập đóng băng hay một nhãn từ phòng diễn tập, **When** bắt đầu huấn luyện, **Then**
   lượt bị dừng trước bước đầu tiên, kèm danh sách tin vi phạm.
3. **AC-F37-38** — **Given** một mô hình vừa tinh chỉnh, **When** đăng ký, **Then** nó ở trạng thái "ứng viên", không được bật cho tới khi
   qua toàn bộ User Story 3, 4, 6; trường mà mô hình được học chỉ là trường trích xuất, không có mức ưu tiên hay phân công.

---

### Trường hợp biên (Edge Cases)

- **Người sửa rồi sửa lại cùng trường trong vài phút**: mỗi lần là một nhãn; bộ dựng tập lấy giá trị cuối của mỗi trường trong mỗi sự vụ và
  ghi số lần sửa vào bảng kê.
- **Người sửa đúng giá trị máy đã đề xuất** (bấm lưu mà không đổi): không sinh nhãn sửa trường; đổi mức về đúng mức cũ cũng vậy.
- **Hai người cùng sửa một trường của một sự vụ khác nhau**: hai nhãn; khi dựng tập, cặp mâu thuẫn được gửi cho người rà thay vì chọn một.
- **Gộp rồi tách lại cùng hai sự vụ**: hai nhãn; bộ dựng tập bỏ cặp tự triệt tiêu và ghi vào bảng kê.
- **Người dân phản đối việc xử lý dữ liệu sau khi tập đã dựng và mô hình đã huấn luyện**: tập sau loại nhãn đó; mô hình đã huấn luyện không
  "quên" được, nên bản ghi nguồn gốc của tập cho biết bản phát hành nào đã học từ nhãn đó, và hội đồng quyết có huấn luyện lại không.
- **Hết thời hạn lưu của nhãn**: nhãn bị xóa khỏi kho theo lịch của F28; tập đã dựng giữ mã băm, không giữ văn bản; tập dựng sau không còn nhãn.
- **Nhà cung cấp mô hình đám mây đổi mô hình sau cùng một mã**: số đo trôi dạt hằng ngày bắt được; bản phát hành ghi mã phiên bản cố định của
  nhà cung cấp, và ca khó rơi về mô hình cục bộ hay quy tắc khi nhà cung cấp không còn mã đó.
- **Ứng viên chạy bóng bị lỗi hay treo**: chỉ chạy bóng dừng; bản đang chạy không bị ảnh hưởng; báo cáo bóng ghi khoảng thời gian thiếu.
- **Ngoài mùa lũ, sau 28 ngày `[Mục tiêu]` vẫn chưa đủ 200 tin thật cho chạy bóng**: thay đổi lớn không bật được; màn duyệt ghi "chưa đủ chạy
  bóng" và hội đồng chờ mùa sau. Không có đường tắt bằng tin tổng hợp.
- **Đang bật bản mới thì mất điện**: khi máy lên lại, bản đang chạy là bản có bản ghi bật cuối cùng đã hoàn tất trong nhật ký; không có trạng
  thái "nửa bật".
- **Quay về ngay sau lần bật đầu tiên**: chưa có bản trước nào đã thay, nên đích là bản khởi đầu ghi trong mã; quyết định mới không mang mã bản.
- **Nút dừng tự động hóa (F13) đang bật**: vẫn bật hay quay về bản phát hành được, nhưng đề xuất của máy vẫn ẩn tới khi người tắt nút dừng.
- **Phòng diễn tập (F35)**: dùng bản đang chạy hay một bản đã duyệt chọn trước; không chạy ứng viên; không sinh nhãn.
- **Mất mạng trên máy chủ**: kho nhãn, rà mẫu, cổng (trừ thành phần đám mây), chạy bóng, quay về và báo cáo đều chạy cục bộ.

## Yêu cầu (Requirements) *(bắt buộc)*

### Yêu cầu chức năng (Functional Requirements)

- **FR-001** [GĐ2+]: Hệ thống PHẢI tạo đúng một nhãn cho mỗi bản ghi thao tác của người thuộc bảy loại (đổi mức, bác bỏ, sửa trường, tách,
  gộp, kết quả gọi lại, kết quả thực địa của đội), gồm giá trị máy đề xuất, giá trị người chọn, lý do đã che, mã người, thời điểm, mã sự vụ,
  mã bản phát hành, phiên bản bộ quy tắc, nguồn và cơ sở pháp lý (AC-F37-01, AC-F37-07).
- **FR-002** [GĐ2+]: Kho nhãn PHẢI là bản chiếu của nhật ký quyết định: thao tác của người không chờ và không hỏng vì kho; bộ chiếu chạy lại
  không tạo nhãn trùng; kho dựng lại được từ nhật ký (AC-F37-08).
- **FR-003** [GĐ2+]: Nhãn PHẢI mang nguồn (vận hành, chế độ bóng của thí điểm, phát lại, nút biên); phòng diễn tập KHÔNG ĐƯỢC sinh nhãn và đường
  đọc kho PHẢI từ chối dữ liệu của phòng diễn tập (AC-F37-09, AC-F37-10).
- **FR-004** [GĐ2+]: Bộ dựng tập PHẢI che dữ liệu cá nhân theo bảng của Clarifications và chạy bộ quét độc lập trên toàn tập; còn một chuỗi có
  dáng dữ liệu cá nhân thì KHÔNG ĐƯỢC dựng tập (AC-F37-05).
- **FR-005** [GĐ2+]: Nhãn PHẢI qua rà mẫu của người thứ hai theo lô trước khi vào tập huấn luyện; lô có tỷ lệ sai vượt ngưỡng bị loại (AC-F37-11).
- **FR-006** [GĐ2+]: Bộ dựng tập PHẢI loại nhãn từ tập đóng băng (theo mã băm), từ phát lại, từ phòng diễn tập, từ tin bị phản đối hay yêu
  cầu xóa, và nhãn từ dữ liệu thật khi chưa có cơ sở pháp lý cho mục đích huấn luyện; bảng kê ghi số bị loại theo lý do (AC-F37-12, AC-F37-13).
- **FR-007** [GĐ2+]: Mỗi tập đã dựng PHẢI có bảng kê và mã băm, dựng lại được cho cùng mã băm (AC-F37-14).
- **FR-008** [GĐ2+]: Mức ưu tiên và phân công KHÔNG ĐƯỢC là mục tiêu học của bất kỳ mô hình nào; nhãn đổi mức chỉ dùng cho đánh giá và báo cáo
  hiệu chuẩn (AC-F37-15, AC-F37-38).
- **FR-009** [GĐ2+]: Một bản phát hành PHẢI liệt kê mọi thành phần với mã băm và giấy phép; thành phần phi thương mại, AGPL hay không rõ giấy
  phép bị từ chối khi đăng ký (AC-F37-31).
- **FR-010** [GĐ2+]: Cổng phát hành PHẢI chạy theo thứ tự hồi quy, bất biến, red-team, pass^5, so ca P1 trên tập đóng băng, và gắn kết quả với
  mã băm của ứng viên; đổi bất kỳ thành phần nào làm mất kết quả cổng; một bước không chạy được (thành phần đám mây khi mất mạng) tính là
  không qua (AC-F37-02, AC-F37-17, AC-F37-20).
- **FR-011** [GĐ2+]: Cổng PHẢI chặn mọi ứng viên làm tăng số ca P1 bị phân loại thiếu trên tập đóng băng, hoặc xếp thấp hơn P1 ở bất kỳ lượt nào
  một ca P1 mà bản đang chạy xếp đúng (AC-F37-03, AC-F37-16).
- **FR-012** [GĐ2+]: Hệ thống PHẢI tự xếp loại thay đổi lớn hay nhỏ theo bảng của Clarifications (AC-F37-18).
- **FR-013** [GĐ2+]: Bật một bản PHẢI có người duyệt có tên trong hội đồng, khác người đề nghị: một người cho thay đổi nhỏ, hai người cho thay
  đổi lớn; KHÔNG ĐƯỢC có thao tác miễn bước cổng (AC-F37-18, AC-F37-19).
- **FR-014** [GĐ2+]: Thay đổi lớn PHẢI chạy bóng đủ 7 ngày và 200 tin thật `[Mục tiêu]`; chạy bóng KHÔNG ĐƯỢC ảnh hưởng quyết định, trạng thái,
  nhật ký quyết định hay việc gửi ra ngoài, và KHÔNG ĐƯỢC làm chậm bản đang chạy quá ngưỡng (AC-F37-21, AC-F37-22, AC-F37-23).
- **FR-015** [GĐ2+]: Báo cáo bóng PHẢI có số đo kèm cỡ mẫu và khoảng tin cậy; mỗi sự vụ P1 ứng viên xếp thấp hơn quyết định cuối của người chặn
  phát hành (AC-F37-24).
- **FR-016** [GĐ2+]: Bật và quay về PHẢI đi qua luật phát hành mô hình (mới) và ghi nhật ký kèm mã băm; hệ thống KHÔNG ĐƯỢC tự bật hay tự quay
  về (AC-F37-04, AC-F37-32, AC-F37-34).
- **FR-017** [GĐ2+]: Quay về PHẢI xong trong ≤ 5 phút `[Mục tiêu]` bằng một lệnh hay một nút, chạy được khi mất mạng, chỉ tới bản đã duyệt
  chưa bị thu hồi (AC-F37-04, AC-F37-25, AC-F37-26).
- **FR-018** [GĐ2+]: Nút biên PHẢI chỉ bật bản có mã băm và chữ ký duyệt khớp máy chủ, và quay về tại chỗ được khi mất mạng (AC-F37-25, AC-F37-27).
- **FR-019** [GĐ2+]: Khi chưa có bản đã duyệt, hệ thống PHẢI chạy bản khởi đầu ghi trong mã và hiện điều đó (AC-F37-28).
- **FR-020** [GĐ2+]: Mỗi bản PHẢI có thẻ mô hình dựng từ kết quả cổng và qua bước kiểm thẻ của F28 trước khi bật (AC-F37-29, AC-F37-30).
- **FR-021** [GĐ2+]: Hệ thống PHẢI dựng báo cáo công bằng hằng tuần trong mùa lũ với bốn cặp nhóm, cỡ mẫu, khoảng tin cậy, ô "chưa đủ mẫu"
  (AC-F37-06, AC-F37-33, AC-F37-35).
- **FR-022** [GĐ2+]: Hệ thống PHẢI tính số đo trôi dạt hằng ngày và chỉ cảnh báo cho hội đồng khi vượt ngưỡng (AC-F37-34).
- **FR-023** [GĐ2+]: Lượt huấn luyện PHẢI chạy không mạng, từ tập đã dựng, ghi hồ sơ đầy đủ; kết quả chỉ là ứng viên (AC-F37-36, AC-F37-38).
- **FR-024** [GĐ2+]: Lượt huấn luyện PHẢI dừng trước bước đầu tiên khi tập có tin của tập đóng băng hay nhãn của phòng diễn tập (AC-F37-37).
- **FR-025** [GĐ2+]: Mọi giao diện của F37 PHẢI bằng tiếng Việt có dấu; mọi con số trong báo cáo, thẻ và màn duyệt kèm cỡ mẫu và nguồn, số chưa
  đo ghi "chưa đo" (AC-F37-24, AC-F37-29, AC-F37-33).

### Thực thể chính (Key Entities)

- **Nhãn vận hành (`OperationalLabel`) (mới, mở rộng `OverrideLabel` của F13)**: số thứ tự bản ghi nhật ký gốc, loại, mã sự vụ, trường, giá trị
  máy, giá trị người, lý do đã che, mã người, thời điểm gốc, mã bản phát hành, phiên bản bộ quy tắc, nguồn, mã nút, cơ sở pháp lý, mục đích
  được phép, mã lô, trạng thái (chưa rà, trong mẫu, rà đúng, rà sai, lô bị loại, bị loại trừ, đã xóa).
- **Lô nhãn (`LabelBatch`) (mới)**: tuần, xã, số nhãn, mẫu rút (hạt giống, danh sách), người rà, kết quả rà, tỷ lệ sai, trạng thái (chờ rà, đạt,
  bị loại).
- **Tập huấn luyện (`TrainingDataset`) (mới)**: mã băm, lô gồm, phiên bản bộ che, số nhãn theo loại và nguồn, số bị loại theo lý do, kết quả
  bộ quét, người dựng, thời điểm.
- **Hồ sơ huấn luyện (`TrainingRun`) (mới)**: mã băm tập, mô hình nền (mã băm, giấy phép), phiên bản mã, tham số, hạt giống, phần cứng, thời
  lượng, mã băm kết quả, xác nhận không mạng.
- **Bản phát hành (`ModelRelease`) (mới)**: mã, các thành phần (loại, tên, mã băm, giấy phép), mã băm tổng, phiên bản bộ quy tắc và bộ luật lúc
  đăng ký, người đề nghị, loại thay đổi, trạng thái (ứng viên, đang qua cổng, cổng đỏ, đang chạy bóng, chờ duyệt, đã duyệt, đang chạy, đã
  thay, bị từ chối, thu hồi vì an toàn).
- **Kết quả cổng (`GateRun`) (mới)**: mã băm ứng viên, từng bước (tên, kết quả, số đo, nguồn, thời điểm), kết luận.
- **Lượt chạy bóng (`ShadowRun`) và kết quả bóng (`ShadowResult`) (mới)**: bản ứng viên, bản đang chạy, khoảng thời gian, số tin, các khoảng
  tạm dừng; với mỗi tin: đầu ra của ứng viên, mức ứng viên, thời gian xử lý.
- **Duyệt phát hành (`ReleaseApproval`) (mới)**: bản, người duyệt (mã, tên), thời điểm, quyết định, lý do.
- **Bản ghi bật (`ReleaseActivation`) (mới)**: bản, nơi (máy chủ hay mã nút), loại (bật, quay về), người, lý do, thời điểm bắt đầu và hoàn tất.
- **Báo cáo trôi dạt và công bằng (`DriftReport`, `FairnessReport`) (mới)**: kỳ, bản đang chạy, số đo theo xã và theo nhóm, cỡ mẫu, khoảng tin
  cậy, cờ.

## Hợp đồng dữ liệu vào/ra

| Hướng | Hợp đồng | Trường dùng | Kiểm tra ngữ nghĩa |
|---|---|---|---|
| Vào | `DecisionLogEntry` (của F02) | bản ghi thao tác của người, số thứ tự, tác nhân, thời điểm, mã bản phát hành | Chỉ bản ghi tác nhân là người; mỗi số thứ tự cho tối đa một nhãn |
| Vào | `OverrideLabel` (mới) của F13 | loại, giá trị máy, giá trị người, lý do đã che, mã người, phiên bản | F37 mở rộng thêm nguồn, cơ sở pháp lý, mã bản phát hành, lô |
| Vào | `ExtractedRequest`, `TriageDecision` (của F01) | trường trích xuất, mức, mã bản phát hành | Đầu vào cho so sánh, nhãn và chạy bóng; không sửa |
| Vào | Sổ đóng băng (của F04, F24) | mã băm tin và tệp của tập đóng băng | Mọi tin trùng mã băm bị loại khỏi tập huấn luyện |
| Vào | Bộ ca hồi quy, pass^5, hàm TTO (của F24); bộ ca chèn lệnh (của F18) | kết quả từng ca, từng lượt | F37 chỉ chạy và đọc; không định nghĩa lại số đo |
| Vào | Thẻ mô hình và bước kiểm thẻ (của F28) | khuôn thẻ, kết quả kiểm | Bản có thẻ không qua kiểm không bật được |
| Ra | `ProposedAction` | loại hành động bật bản phát hành, quay về bản phát hành (mới), bản, người, lý do | Mọi lần bật và quay về đều qua luật |
| Ra | `PolicyVerdict` | luật phát hành mô hình (mới, số do chủ F18 cấp) | Chặn khi thiếu cổng, thiếu duyệt, tác nhân không phải người, đích quay về không hợp lệ |
| Ra | `DecisionLogEntry` | `LABEL:*`, `DATASET:*`, `TRAINING:*`, `MODEL:*`, `DRIFT:*`, `FAIRNESS:*` (mới) | Không bản ghi nào chứa văn bản tin, số liên lạc hay họ tên |
| Ra | `OperationalLabel`, `LabelBatch`, `TrainingDataset`, `TrainingRun`, `ModelRelease`, `GateRun`, `ShadowRun`, `ShadowResult`, `ReleaseApproval`, `ReleaseActivation`, `DriftReport`, `FairnessReport` (mới) | như mục Thực thể chính | Lược đồ không cho khóa lạ; trạng thái đổi theo vòng đời ở data-model.md |

## Trạng thái nghiệp vụ chạm tới

F37 không thêm trạng thái sự vụ và không đổi bảng chuyển của F01. Kho nhãn chỉ đọc nhật ký; chạy bóng không gọi hàm chuyển trạng thái. Bản
phát hành, lô nhãn và lượt chạy bóng có vòng đời riêng (xem data-model.md). Bật một bản chỉ đổi thành phần mà các bước trích xuất, xếp mức và
gộp trùng dùng cho tin tiếp theo; sự vụ đã có giữ nguyên mức và mã bản phát hành của quyết định cũ.

## Bất biến liên quan

| Mã | Cách F37 giữ | Kịch bản kiểm |
|---|---|---|
| AG1 | Mọi đầu ra của ứng viên, kể cả khi chạy bóng, qua lược đồ và validator như bản đang chạy; mô hình mới chỉ thay thành phần trích xuất, không bỏ qua bước nào | AC-F37-16, AC-F37-22 |
| AG2 | Mức và phân công không bao giờ là mục tiêu học; cổng chặn mọi ứng viên làm tăng ca P1 bị phân loại thiếu; sàn P1 của F11 không đổi | AC-F37-03, AC-F37-15, AC-F37-16, AC-F37-38 |
| AG3 | Bật và quay về chỉ bằng thao tác của người qua luật; không tự bật, không tự quay về; cảnh báo chỉ gợi ý | AC-F37-32, AC-F37-34 |
| AG6 | Nhãn không có dữ liệu cá nhân thô; tập huấn luyện qua bộ che và bộ quét; dùng dữ liệu thật để huấn luyện cần cơ sở pháp lý; huấn luyện không mạng | AC-F37-05, AC-F37-13, AC-F37-36 |
| AG7 | Kho nhãn, cổng (trừ thành phần đám mây), chạy bóng, quay về và báo cáo chạy khi mất mạng; nút biên quay về tại chỗ | AC-F37-20, AC-F37-25 |
| AG8 | Thẻ mô hình chỉ có số đo trên tập đóng băng có dẫn nguồn; báo cáo bóng và công bằng có cỡ mẫu, khoảng tin cậy, "chưa đủ mẫu" | AC-F37-24, AC-F37-30, AC-F37-33 |

## Vai trò của LLM

- **LLM làm gì**: mô hình ngôn ngữ (bản đang chạy hay ứng viên) chỉ làm việc trích xuất như F07 quy định. Ứng viên chạy trong cổng và khi chạy
  bóng, với cùng lược đồ, cùng validator và cùng lưới an toàn của bộ quy tắc.
- **LLM KHÔNG làm gì**: không gán nhãn, không rà nhãn, không chấm cổng, không viết thẻ mô hình hay báo cáo, không quyết bật hay quay về, không
  học để quyết mức ưu tiên hay phân công.
- **Khi LLM lỗi hoặc chậm**: bản đang chạy rơi về quy tắc như F07; ứng viên lỗi khi chạy bóng chỉ làm dừng chạy bóng; tỷ lệ rơi về quy tắc là
  một số đo trôi dạt.

## Hành động có hậu quả và người phê duyệt

| Hành động | Ai đề xuất | Ai phê duyệt | Luật chính sách | Ghi nhật ký |
|---|---|---|---|---|
| Đánh dấu kết quả rà mẫu một lô | `kiem_nhan` (mới, khác người sửa trong lô) | — | — | `LABEL:BATCH_AUDITED` |
| Dựng tập huấn luyện | `ky_su_ai` (mới) | — (nội bộ, không ra ngoài) | — | `DATASET:BUILT` |
| Ghi hồ sơ huấn luyện, đăng ký ứng viên | `ky_su_ai` | — | — | `TRAINING:RECORDED`, `MODEL:CANDIDATE_REGISTERED` |
| Chạy cổng, chạy bóng | `ky_su_ai` | — | — | `MODEL:GATE_RESULT`, `MODEL:SHADOW_STARTED`, `MODEL:SHADOW_ENDED` |
| Duyệt hay từ chối phát hành | — | `hoi_dong_mo_hinh` (mới), khác người đề nghị; hai người với thay đổi lớn | — | `MODEL:RELEASE_APPROVED`, `MODEL:RELEASE_REJECTED` |
| Bật bản đã duyệt | `hoi_dong_mo_hinh` | Bản đã đủ duyệt | Luật phát hành mô hình (mới) | `MODEL:ACTIVATED` |
| Quay về bản trước | `hoi_dong_mo_hinh` hoặc `chi_huy` đang trực | Không cần người thứ hai (đích là bản đã duyệt) | Luật phát hành mô hình (mới) | `MODEL:ROLLED_BACK` |
| Thu hồi một bản vì lý do an toàn | `hoi_dong_mo_hinh` | — | — | `MODEL:REVOKED` |
| Bật lịch báo cáo theo mùa lũ, đặt ngưỡng trôi dạt | `quan_tri` | `hoi_dong_mo_hinh` | — | `DRIFT:CONFIG_SET` |

## Hành vi theo chế độ vận hành

| Chế độ | Hành vi |
|---|---|
| ONLINE | Mọi chức năng; cổng chạy cả thành phần mô hình đám mây; ca khó của bản đang chạy dùng mô hình đám mây theo mã phiên bản cố định của bản. |
| DEGRADED | Kho nhãn, rà mẫu, cổng, quay về như ONLINE; chạy bóng tạm dừng khi bản đang chạy tải cao (AC-F37-23); báo cáo dựng theo lịch. |
| OFFLINE | Kho nhãn, rà mẫu, dựng tập, cổng (trừ thành phần đám mây, ghi "bỏ qua: cần mạng"), chạy bóng, bật, quay về và báo cáo chạy cục bộ; huấn luyện vốn chạy không mạng; nút biên quay về tại chỗ. |

## Dữ liệu cá nhân

| Trường | Có phải dữ liệu cá nhân? | Lưu ở đâu | Ai được xem | Gửi ra nước ngoài? |
|---|---|---|---|---|
| Nhãn vận hành (giá trị trường, lý do đã che, mã người) | Có thể (giá trị trường như tuổi, nhóm dễ tổn thương gắn với sự vụ) | Kho nhãn | `ky_su_ai`, `kiem_nhan`, `hoi_dong_mo_hinh` | Không |
| Văn bản tin đã che dùng khi rà và khi dựng tập | Có thể (thôn, tuổi, tình trạng sức khỏe) | Tập huấn luyện nội bộ; không lưu thêm ở kho nhãn | `ky_su_ai`, `kiem_nhan` | Không |
| Mã người sửa, người rà, người duyệt | Có (mã nhân sự) | Kho nhãn, nhật ký | `hoi_dong_mo_hinh`, `quan_tri` | Không |
| Tập huấn luyện, hồ sơ huấn luyện | Đã che; không chứa số liên lạc, họ tên, địa chỉ chi tiết | Kho tập nội bộ, máy huấn luyện | `ky_su_ai`, `hoi_dong_mo_hinh` | Không |
| Trọng số của mô hình đã tinh chỉnh | Không (học từ tập đã che) | Sổ phát hành | Nội bộ | Không |
| Kết quả chạy bóng | Không (đầu ra có cấu trúc, mã tin) | Kho kết quả bóng, xóa theo hạn | `ky_su_ai`, `hoi_dong_mo_hinh` | Không |
| Báo cáo trôi dạt và công bằng | Không (số đếm theo nhóm, ô nhỏ "chưa đủ mẫu") | Kho báo cáo | `hoi_dong_mo_hinh`, `quan_tri` | Không |

## Tiêu chí thành công (Success Criteria) *(bắt buộc)*

### Kết quả đo được (Measurable Outcomes)

- **SC-001**: 100% bản ghi thao tác của người trong một phiên có đúng một nhãn trong kho, kể cả sau khi kho lỗi rồi phục hồi [Mục tiêu].
- **SC-002**: 0 chuỗi có dáng số điện thoại, họ tên hay địa chỉ chi tiết trong mọi tập huấn luyện đã dựng, kiểm bằng bộ quét [Mục tiêu].
- **SC-003**: 0 bản phát hành được bật khi chưa qua đủ cổng, chưa đủ chạy bóng hay thiếu người duyệt, trên bộ kiểm thử và mọi lần thử [Mục tiêu].
- **SC-004**: 100% ứng viên cài lỗi P1 (hạ một ca P1 ở một lượt) bị cổng chặn trên bộ ứng viên cài lỗi [Mục tiêu].
- **SC-005**: Quay về bản trước xong trong ≤ 5 phút kể từ lệnh tới khi mọi quyết định mới mang mã bản trước [Mục tiêu].
- **SC-006**: Chạy bóng làm tăng thời gian xử lý p95 của bản đang chạy không quá 10% [Mục tiêu].
- **SC-007**: 0 nhãn từ tập đóng băng, phát lại hay phòng diễn tập trong mọi tập huấn luyện [Mục tiêu].
- **SC-008**: 100% tuần trong mùa lũ có báo cáo công bằng đủ bốn cặp nhóm, mỗi ô có cỡ mẫu và khoảng tin cậy hoặc "chưa đủ mẫu" [Mục tiêu].

Chỉ số "mức khớp giữa đề xuất của máy và quyết định của người" đo trong chế độ bóng của thí điểm, không trong diễn tập, nên F37 không đăng ký
chỉ số diễn tập với F35.

## Phụ thuộc

- F02 — Nhật ký quyết định: nguồn của bộ chiếu nhãn; các loại bản ghi `LABEL:*`, `DATASET:*`, `TRAINING:*`, `MODEL:*`, `DRIFT:*`, `FAIRNESS:*`
  (PR #18).
- F13 — Duyệt, sửa, ghi đè: thao tác của người, `OverrideLabel`, nút dừng tự động hóa (PR #20).
- F24 — Bộ khung đánh giá: bộ ca hồi quy, tập đóng băng và sổ đóng băng, pass^5, hàm TTO, khoảng tin cậy (PR #20).
- F28 — Gói minh bạch: khuôn và bước kiểm thẻ mô hình, đánh giá tác động xử lý dữ liệu, thời hạn lưu, kênh phản đối (PR #20).
- F25 — Quan sát và truy vết: mã bản phát hành trong vết (PR #20).
- F18 — Lá chắn chính sách: loại hành động bật và quay về bản phát hành, luật phát hành mô hình mới, bộ ca chèn lệnh (PR #19).
- F26 — Xác thực và phân quyền: vai `hoi_dong_mo_hinh`, `ky_su_ai`, `kiem_nhan` (PR #11).
- F01 — Lõi miền: loại hành động mới trong hợp đồng, mã bản phát hành trong quyết định (PR #17).
- F04 — Trình phát lại: nguồn "phát lại", sổ đóng băng kịch bản, dòng tin cho chạy bóng thử (PR #20).
- F07, F09, F11 — thành phần của bản phát hành: mô hình và lời nhắc trích xuất, ngưỡng gộp trùng, trọng số và ngưỡng xếp mức (PR #20).
- F06 — ngưỡng "không dấu"; F23 — ma trận thời gian đi cho nhóm xã xa (PR #20).
- F15 — Thẻ nhiệm vụ: kết quả thực địa của đội (PR #8).
- F34 — Nút biên: phân phối bản phát hành, nhãn từ nút, quay về tại chỗ (PR #38).
- F35 — Diễn tập: phòng diễn tập không sinh nhãn và không chạy ứng viên (PR #39).
- Spec do người khác giữ (chỉ tham chiếu, không đặc tả lại ở đây; theo #2): F01, F02, F18 — PR #17, #18, #19 (Minh Ngô); F15 — PR #8 (Hiếu
  Nguyễn); F26 — PR #11 (Hiếu Ngô).

## Ngoài phạm vi

- Học trực tuyến hay tự cập nhật mô hình trên máy vận hành: không làm; mọi thay đổi qua cổng phát hành.
- Học để quyết mức ưu tiên hay phân công đội: không làm (ADR-0003).
- Công bố tập nhãn hay benchmark ra ngoài: cần duyệt riêng và ẩn danh hóa; không thuộc F37.
- Tự động chọn tham số huấn luyện, tìm kiến trúc: không làm ở GĐ2–GĐ3.
- Thay quy trình duyệt mã của bộ quy tắc hay quy trình phát hành luật của F18: không làm; F37 chỉ ghi phiên bản của chúng.
- Thích nghi giọng địa phương và mô hình ảnh: F20, F21 tự làm; F37 chỉ cung cấp cổng và sổ phát hành khi các tính năng đó đăng ký thành phần.

## Giả định (Assumptions)

- GĐ2 có ít nhất một xã thí điểm chạy chế độ bóng 4–8 tuần, người trực ghi lại quyết định thật trên bàn trực (`docs/tong-the/05-lo-trinh.md`).
- Hội đồng mô hình và an toàn có ít nhất ba thành viên có tên từ GĐ2 (đề án mục 11: trưởng nhóm, kỹ sư AI, giảng viên hướng dẫn; bổ sung cố
  vấn từ GĐ2).
- Có một máy huấn luyện tách khỏi mạng, đủ để tinh chỉnh một mô hình nhỏ (câu hỏi Q6 của research.md).
- Sổ đóng băng của F04, F24 có mã băm từng tin của tập đóng băng.
- Tên sản phẩm đổi theo PR sửa hiến pháp; F37 không tự đổi.

## Hiện trạng (đối chiếu mã ngày 10/12/2026, commit dace1a6)

| AC-ID | Trạng thái | Bằng chứng (tệp:dòng, tên kiểm thử) | Việc còn lại |
|---|---|---|---|
| AC-F37-01 | Một phần | Nhãn tính từ nhật ký khi xuất, đủ giá trị trước, sau, người sửa, giờ, mã sự vụ, không có dữ liệu cá nhân thô: `backend/src/cuunan/replay/labels.py`, `backend/tests/test_label_export.py::test_edit_people_count_label_has_no_raw_pii`; chưa có kho nhãn chiếu ngay khi lưu | T031 |
| AC-F37-02 | Chưa | Mô hình chọn bằng một biến cấu hình, không có cổng `backend/src/cuunan/config.py:48` | T055, T056, T065, T066, T067, T068 |
| AC-F37-03 | Chưa | — | T055, T057, T069 |
| AC-F37-04 | Chưa | — | T088, T096, T097 |
| AC-F37-05 | Chưa | — | T024, T038, T039, T047, T048, T051 |
| AC-F37-32 | Chưa | — | T018, T086, T087, T094, T095 |
| AC-F37-07 | Một phần | Đủ bảy loại, mỗi bản ghi một nhãn, có phiên bản quy tắc, nguồn, cơ sở pháp lý: `backend/tests/test_label_export.py::test_one_label_per_human_record`; chưa có mã bản phát hành và bộ chiếu | T021, T023, T031 |
| AC-F37-08 | Chưa | — | T026, T031, T032, T033 |
| AC-F37-09 | Một phần | Nhãn của buổi phát lại mang nguồn `phat_lai`: `backend/tests/test_label_export.py::test_labels_after_a_replay_are_marked_and_repeat_exactly`; chưa có phần từ chối dữ liệu phòng diễn tập | T027, T032 |
| AC-F37-10 | Chưa | — | T028, T034 |
| AC-F37-11 | Chưa | — | T037, T044, T045, T046, T054 |
| AC-F37-12 | Chưa | — | T040, T049, T051, T053 |
| AC-F37-13 | Chưa | — | T003, T041, T050 |
| AC-F37-14 | Chưa | — | T042, T051, T052 |
| AC-F37-15 | Chưa | — | T043, T051 |
| AC-F37-16 | Chưa | — | T055, T057, T069 |
| AC-F37-17 | Chưa | Khóa bộ đệm gồm nhà cung cấp, mô hình, phiên bản lời nhắc nhưng không có mã băm trọng số `backend/src/cuunan/extraction/llm.py:21,146` | T008, T016, T058, T066 |
| AC-F37-18 | Chưa | — | T059, T060, T070, T071 |
| AC-F37-19 | Chưa | — | T061, T064, T071, T074 |
| AC-F37-20 | Chưa | — | T062, T066 |
| AC-F37-21 | Chưa | — | T075, T080, T094 |
| AC-F37-22 | Chưa | — | T076, T077, T080 |
| AC-F37-23 | Chưa | — | T078, T081, T084 |
| AC-F37-24 | Chưa | — | T079, T082, T085 |
| AC-F37-25 | Chưa | — | T089, T096 |
| AC-F37-26 | Chưa | — | T086, T090, T094, T096 |
| AC-F37-27 | Chưa | — | T093, T100, T101 |
| AC-F37-28 | Chưa | Phiên bản bộ quy tắc và mô hình xếp mức là hằng số trong mã `backend/src/cuunan/__init__.py:8`, `backend/src/cuunan/triage/scoring.py:39,50` | T008, T015, T017, T091, T096, T098 |
| AC-F37-29 | Chưa | — | T102, T103, T104 |
| AC-F37-30 | Chưa | — | T102, T104, T094 |
| AC-F37-31 | Chưa | — | T063, T016, T072 |
| AC-F37-06 | Chưa | — | T106, T111, T114 |
| AC-F37-33 | Chưa | — | T107, T110, T114, T117 |
| AC-F37-34 | Chưa | — | T108, T112, T113 |
| AC-F37-35 | Chưa | — | T004, T109, T115 |
| AC-F37-36 | Chưa | — | T118, T120, T124, T126 |
| AC-F37-37 | Chưa | — | T049, T119, T122, T124 |
| AC-F37-38 | Chưa | — | T121, T051, T126 |
