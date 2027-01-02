# F20 — Đầu vào giọng nói tiếng Việt

<!--
  Spec của F20 theo mẫu dự án (.specify/templates/overrides/spec-template.md).
  Quy ước: docs/FEATURES.md mục 5. Tự kiểm bằng tools/check_specs.py --strict specs/020-voice-intake
  Spec không chứa tên công nghệ hay tên mô hình; các tên đó nằm ở plan.md và research.md (trừ mục "Hiện trạng").
-->

**Mã tính năng**: F20
**Mô-đun**: M1 (Cổng Công dân), M2 (Lõi Trí tuệ đa tác tử)
**Giai đoạn**: GĐ0 + GĐ1
**Cỡ**: M
**Vai phụ trách**: Vai C (AI/NLP và đánh giá); phối hợp Vai E (ghi âm có đồng ý, bản chép chuẩn, diễn tập OFFLINE), Vai B (cổng nhận tin thoại, kho âm thanh trong vùng dữ liệu cá nhân, bản ghi nhật ký), Vai D (bản phiên âm, cờ "đọc lại" và trình nghe trên bàn trực), Vai A (mẫu văn bản đồng ý, thời hạn lưu, rà giấy phép)
**Chủ spec**: Tiến (theo #2) — bản nháp do Minh chuẩn bị để Tiến dùng hoặc sửa
**Nhánh spec**: `docs/speckit-specs`
**Thư mục**: `specs/020-voice-intake/`
**Ngày tạo**: 2026-12-10
**Trạng thái**: Nháp
**Đầu vào**: `docs/FEATURES.md` mục 1 (F07 → F20), mục 2 (dòng F20), mục 3 (F20), mục 5.3; issue #13 (mục 6.2, mục 10); báo cáo nâng cấp ở `reports/` mục 10.1 và 10.2; đề án `docs/DE-AN-SAN-PHAM.md` (tác tử "Intake giọng nói", bộ dữ liệu D2 "Ghi âm có đồng ý"); hiến pháp `.specify/memory/constitution.md` (nguyên tắc II, IV, VII, VIII, IX, XI, XII); datasheet kịch bản S1

## Tóm tắt

Người dân và tổng đài viên báo tin bằng giọng nói: cuộc gọi tổng đài, tin thoại gửi qua kênh nhắn tin. F20 biến lời nói
thành văn bản tiếng Việt (bản phiên âm) có độ tin cậy từng đoạn, rồi đưa văn bản đó vào đúng luồng tiếp nhận mà tin chữ đang
dùng, để ra một phiếu `ExtractedRequest` như mọi tin khác. Âm thanh gốc được giữ để cán bộ trực nghe lại. Trường quan trọng
(số người, vị trí, từ chỉ nguy hiểm tính mạng) nghe không chắc thì mang cờ "đọc lại" để cán bộ hỏi lại người gọi. Độ tin cậy
phiên âm không bao giờ làm giảm mức ưu tiên.

Ở GĐ0 (Vòng Loại 12/12/2026) không có giọng nói trực tiếp: báo cáo nâng cấp mục 10.1 ghi "chỉ một đoạn đã phiên âm". Phạm vi
GĐ0 là 8 bản ghi cuộc gọi tổng hợp đã phiên âm sẵn trong kịch bản S1, đi qua trình phát lại như mọi tin. Đối chiếu mã ngày
10/12/2026 cho thấy luồng này đã chạy, nhưng chú thích của bản ghi như "(ngắt quãng)" hay "[Cuộc gọi bị ngắt sau 37 giây]"
làm bộ quy tắc tưởng có người "ngất" và gắn nhầm "cấp cứu y tế" cho 2 trong 8 bản ghi. GĐ0 sửa lỗi đó, khóa hành vi của các
bản ghi còn lại bằng kiểm thử, và thêm một kiểm thử hồi quy cho lỗi "hệ thống tự hạ P1" khi một cuộc gọi đến sau nói "nước
rút bớt rồi". Ở GĐ1 (Chung kết 08/01/2027): nhận dạng giọng nói chạy trên máy, không cần mạng; độ tin cậy từng đoạn; âm thanh
gốc giữ trong kho dữ liệu cá nhân; cờ "đọc lại"; và đo tỉ lệ lỗi từ (WER: số từ sai chia cho tổng số từ của bản chép chuẩn)
theo giọng Bắc, Trung, Nam trên tập 50–100 ghi âm có văn bản đồng ý, không đặt mục tiêu. Mọi con số khác trong spec là
`[Mục tiêu]` cho tới khi đo.

## Clarifications

### Phiên 2026-12-10

- H: Danh mục ghi GĐ0 là "một đoạn ghi âm đã phiên âm sẵn, phát lại được". Buổi 12/12 có cần một tệp âm thanh thật không?
  → Đ: Không. GĐ0 dùng 8 bản ghi cuộc gọi tổng hợp đã có trong S1. Mỗi bản là văn bản phiên âm sẵn, mở đầu bằng dòng
  "[Bản ghi cuộc gọi – chuyển giọng nói thành văn bản – DỮ LIỆU TỔNG HỢP]". "Phát lại được" nghĩa là đi qua trình phát
  kịch bản (F04) như mọi tin khác. Âm thanh, văn bản đồng ý và bộ nhận dạng ngoại tuyến chuyển sang tuần 1 của GĐ1. Căn cứ:
  báo cáo nâng cấp mục 10.1 ("Không có trong demo 12/12: giọng nói trực tiếp (chỉ một đoạn đã phiên âm)") và mục 10.2 (tuần
  13–19/12: ghi âm có đồng ý, luồng giọng nói); `docs/FEATURES.md` mục 5.3 (F20 thuộc nhóm "Sau 12/12"); datasheet S1 (bản
  ghi tổng đài là văn bản tổng hợp, không chuyển từ ghi âm thật). Có đưa thêm một đoạn âm thanh có đồng ý vào buổi 12/12
  hay không do trưởng nhóm quyết; mặc định là không.
- H: Một đoạn nghe không chắc có chứa từ chỉ nguy hiểm tính mạng ("nước tới cổ", "bất tỉnh"). Độ tin cậy thấp có được làm
  hạ mức hay đưa sự vụ xuống hàng thường không? → Đ: Không. Độ tin cậy phiên âm chỉ làm hai việc: gắn cờ "đọc lại" cho
  trường liên quan, và chặn trên độ chắc của phiếu trích xuất (phiếu không thể chắc hơn bản phiên âm mà nó dựa vào). Từ
  chỉ nguy hiểm tính mạng trong đoạn nghe không chắc vẫn được tính, nên luật tính mạng vẫn chạy và sự vụ vẫn P1. Ca không
  có luật tính mạng mà độ chắc thấp thì đi theo đường "chờ người duyệt" đã có. Căn cứ: AG2 và AG4 (`AGENTS.md` mục 4);
  issue #13 mục 6.2 (bảng "nguy hiểm tính mạng, tin cậy thấp: vẫn P1, xác minh song song"); cách xếp mức hiện tại (mục
  Hiện trạng).
- H: Bản ghi có lời của tổng đài viên ("Có ai bị thương không?") lẫn lời người gọi. Ở GĐ0 có bỏ lời tổng đài viên trước khi
  trích xuất không? → Đ: Không. GĐ0 chỉ bỏ, khi so khớp quy tắc, các chú thích của bản ghi trong một danh sách đóng: dòng đầu
  "Bản ghi cuộc gọi", dòng "[Cuộc gọi bị ngắt …]", "[Cuộc gọi kết thúc …]", và năm dấu nhiễu "(ngắt quãng)", "(tiếng ồn)",
  "(nhiễu)", "(mất tín hiệu)", "(tín hiệu chập chờn)". Văn bản lưu không đổi. Lời tổng đài viên được giữ, vì bỏ đi có thể
  mất thông tin khi người gọi chỉ đáp "Có". Lượt đọc thử ngoài kho mã ngày 10/12 ghi nhận nguy cơ bộ quy tắc gắn cấp cứu y tế
  từ câu hỏi của tổng đài viên. Khi kiểm chứng lại bằng trình phát S1 ngày 11/12, cả bản demo `1914888` và PR #81
  (`ee1a8cb`) đều xếp sự vụ S1-0046 là P3 và không gắn `cap_cuu_y_te` cho tin đó. Xem kết quả T010 trong
  [quickstart](./quickstart.md#kết-quả-kiểm-chứng-ngày-11122026). GĐ1 thêm cách đọc theo lượt lời để chỉ tính câu hỏi của
  tổng đài viên khi người gọi xác nhận.
- H: Mô tả người nói như "NG (giọng người lớn tuổi)" có nằm trong danh sách đóng không? → Đ: Không. Đọc thử ngày 10/12 cho
  thấy nhóm người già của S1-0043, và do đó P1 của nó, hiện chỉ đến từ chính mô tả này: lời "cứu bà với", "chân bà yếu" không
  được bộ quy tắc hiểu là người già. Bỏ mô tả đó ở GĐ0 sẽ làm S1-0043 mất P1. Ở GĐ1, bộ nhận dạng thật không sinh mô tả
  người nói, nên tin thoại kiểu S1-0043 có nguy cơ mất P1; GĐ1 thêm một ca kiểm thử cho trường hợp này (bản sửa luật thuộc
  F07).

## Kịch bản người dùng và kiểm thử (User Scenarios & Testing) *(bắt buộc)*

### User Story 1 — Bản ghi cuộc gọi đã phiên âm sẵn đi đúng luồng khi phát lại [GĐ0] (Ưu tiên story: Cao)

**Vai trò người dùng**: người điều khiển demo; cán bộ trực bàn xã (`truc_xa`) xem sự vụ; giám khảo xem phát lại S1

Trong phiên phát lại S1, 8 bản ghi cuộc gọi tổng hợp đến xen với tin nhắn. Mỗi bản ghi thành một phiếu trích xuất hợp lệ,
vào đúng sự vụ, giữ dòng đầu "DỮ LIỆU TỔNG HỢP" để không ai tưởng là cuộc gọi thật. Chú thích của bản ghi như dấu nhiễu
hay "cuộc gọi bị ngắt" không được biến thành loại nguy hiểm. Một cuộc gọi đến sau nói "nước rút bớt rồi" không được làm hệ
thống tự hạ một sự vụ đang P1.

**Vì sao ưu tiên này**: Đây là toàn bộ phạm vi GĐ0 của F20 và là phần giám khảo thấy được ngày 12/12. Một "cấp cứu y tế" gắn
nhầm từ chữ "ngắt" hiện trên bảng bằng chứng sẽ làm hỏng câu chuyện "lý do trích đúng chữ trong tin". Lỗi tự hạ P1 là lỗi
an toàn mà kiểm tra ngày 10/12 đã tái hiện.

**Kiểm thử độc lập**: chạy cổng tiếp nhận và bộ quy tắc trên 8 bản ghi cuộc gọi của S1 ở chế độ OFFLINE, không có mô hình
ngôn ngữ; so với nhãn của kịch bản.

**Kịch bản chấp nhận**:

1. **AC-F20-04** — **Given** 8 bản ghi cuộc gọi tổng hợp của S1 (mỗi bản mở đầu bằng dòng "DỮ LIỆU TỔNG HỢP"), chế độ
   OFFLINE, không có mô hình ngôn ngữ, **When** trình phát lại tiêm cả 8 bản qua cổng tiếp nhận, **Then** mỗi bản cho đúng
   một phiếu `ExtractedRequest` hợp lệ có nhãn nguồn `rules`; không bản nào bị mất (mỗi bản nằm trong đúng một sự vụ); văn bản lưu
   vẫn còn dòng "DỮ LIỆU TỔNG HỢP"; nhật ký có đúng một bản ghi nhận tin và một bản ghi trích xuất cho mỗi bản. Kết quả
   không phụ thuộc kênh: vẫn đúng khi tin phát lại mang kênh phát lại theo quyết định của F04.
2. **AC-F20-05** — **Given** bản ghi S1-0008 có dấu "(ngắt quãng)" và bản ghi S1-0022 có "(mất tín hiệu)", "[Cuộc gọi bị
   ngắt sau 37 giây]" cùng tên đơn vị cũ "thị trấn La Hai, huyện Đồng Xuân", **When** bộ quy tắc trích xuất hai bản,
   **Then** không bản nào có loại nguy hiểm "cấp cứu y tế" (nhãn của cả hai đều không có); cả hai vẫn P1 nhờ một luật tính
   mạng khác (người nằm liệt trong vùng nước; nhà sập có 6 người tại chỗ); S1-0022 vẫn có nhóm trẻ em và 6 người; văn bản
   lưu vẫn giữ nguyên chú thích và tên đơn vị cũ để bước định vị (F08) xử lý.
3. **AC-F20-06** — **Given** S1-0043 (giọng người lớn tuổi "Con ơi cứu bà với, nước vô tới giường rồi con...", có dòng
   "[Tổng đài viên giữ máy …]"), S1-0019 (vợ đau bụng sanh, nước lên tới giường) và S1-0061 (người bị kẹt chân, đang chảy
   máu), **When** bỏ chú thích theo danh sách đóng rồi trích xuất, **Then** S1-0043 vẫn có nhóm người già và vẫn P1 (mô tả
   người nói "NG (giọng người lớn tuổi)" không bị bỏ);
   S1-0019 và S1-0061 vẫn có "cấp cứu y tế" (nhãn có) và vẫn P1; mọi tin S1 ngoài S1-0008 và S1-0022 (75 tin,
   gồm cả ba tin trên) cho kết quả trích xuất giống hệt trước khi sửa.
4. **AC-F20-07** — **Given** một sự vụ đang P1 do luật tính mạng từ một bản ghi cuộc gọi, **When** một bản ghi cuộc gọi tổng
   hợp đến sau được gộp vào cùng sự vụ với lời "Dạ nước rút bớt rồi anh ơi, mà bà ngoại vẫn... (mất tín hiệu)", **Then** sự
   vụ vẫn P1; hệ thống chỉ ghi đề xuất hạ mức chờ người quyết, không tự hạ; nhật ký ghi lần xếp lại kèm lý do. Bản sửa
   thuộc F01 (sàn P1 khi xếp lại) và được F11 kiểm lại; F20 chỉ thêm kiểm thử hồi quy qua đường bản ghi cuộc gọi.

---

### User Story 2 — Phiên âm tin thoại ngay trên máy, giữ âm thanh gốc [GĐ1] (Ưu tiên story: Cao)

**Vai trò người dùng**: người dân gửi tin thoại; cán bộ trực bàn xã (`truc_xa`) và người chỉ huy (`chi_huy`) nghe lại;
người điều khiển demo

Một người dân ở vùng ngập gửi tin thoại 20–40 giây bằng giọng miền Trung, có tiếng mưa. Máy của trung tâm phiên âm ngay tại
chỗ, không cần mạng. Bản phiên âm chia đoạn, mỗi đoạn có độ tin cậy và biết ai nói (người gọi hay tổng đài viên). Văn bản
phiên âm đi tiếp vào luồng trích xuất như tin chữ. Cán bộ trực thấy bản phiên âm, nhãn nguồn, và bấm nghe lại âm thanh gốc
bất cứ lúc nào.

**Vì sao ưu tiên này**: Đây là phần lõi của F20 ở Chung kết (đề án: "Nhận dạng giọng nói tiếng Việt có giữ âm thanh gốc").
Không có nó thì không có cờ "đọc lại" và không đo được lỗi theo giọng.

**Kiểm thử độc lập**: dùng bộ nhận dạng giả (trả bản phiên âm định sẵn cho từng tệp âm thanh tổng hợp) để kiểm luồng; dùng
bộ nhận dạng thật trên 3–5 đoạn ghi âm có đồng ý để kiểm đầu–cuối trên laptop demo đã rút mạng.

**Kịch bản chấp nhận**:

1. **AC-F20-01** (tiêu chí 1 của danh mục) — **Given** một đoạn ghi âm tổng hợp có văn bản đồng ý, **When** xử lý ở OFFLINE, **Then** sinh bản
   phiên âm kèm độ tin cậy và một `ExtractedRequest` hợp lệ; âm thanh gốc được giữ.
2. **AC-F20-08** — **Given** chế độ OFFLINE và máy đã chặn mọi kết nối mạng, **When** cùng một đoạn ghi âm được xử lý hai
   lần, **Then** không có lời gọi mạng nào; lần đầu bản phiên âm mang nhãn `live`, lần hai mang nhãn `cached` với nội dung
   giống hệt; mỗi lần có đúng một bản ghi phiên âm trong nhật ký, chứa mã băm âm thanh và phiên bản bộ nhận dạng, không
   chứa âm thanh hay văn bản.
3. **AC-F20-09** — **Given** một sự vụ có tin thoại, **When** cán bộ vai `truc_xa` hoặc `chi_huy` mở chi tiết sự vụ,
   **Then** thấy bản phiên âm theo từng đoạn (giờ bắt đầu, người nói, độ tin cậy), nhãn nguồn của bản phiên âm và của
   phiếu trích xuất, và nghe được âm thanh gốc; vai `doi_truong` và `quan_tri` không nghe được âm thanh (bị từ chối, có lý
   do).
4. **AC-F20-10** — **Given** một tin thoại chỉ có tiếng mưa, im lặng hoặc định dạng không đọc được, **When** xử lý, **Then**
   tin vẫn được ghi nhận với văn bản giữ chỗ "[Không nhận dạng được tin thoại, cần nghe lại]", âm thanh gốc vẫn được giữ, sự
   vụ vào hàng "Cần người xem" với lý do; tin không bao giờ bị từ chối hay bỏ mất; đoạn im lặng không sinh ra câu chữ.
5. **AC-F20-11** — **Given** một tin thoại mà đoạn chứa "nước lên tới cổ rồi" có độ tin cậy thấp hơn ngưỡng gắn cờ
   `[Mục tiêu]`, **When** trích xuất và xếp mức, **Then** loại nguy hiểm vẫn được tính, luật tính mạng vẫn chạy, sự vụ vẫn
   P1; trường liên quan mang cờ "đọc lại"; độ chắc của phiếu không lớn hơn độ tin cậy nhỏ nhất của các đoạn chứa trường
   quan trọng; hai bản phiên âm chỉ khác nhau ở độ tin cậy cho ra cùng một mức ưu tiên.
6. **AC-F20-12** — **Given** tin thoại giọng miền Trung dùng tên đơn vị cũ và số đọc bằng chữ: "thôn Mỹ Xuân xã Hòa Thịnh
   huyện Tây Hòa, nhà có bà già tám mươi tuổi, nước lên tới giường rồi", **When** xử lý ở OFFLINE, **Then** phiếu có nhóm
   người già và nước đang dâng, sự vụ P1; đoạn địa chỉ giữ tên cũ để bước định vị (F08) đổi sang xã mới; "tám mươi tuổi"
   được hiểu là 80 tuổi.
7. **AC-F20-13** — **Given** bản ghi S1-0030 (tổng đài viên hỏi "Trong nhà có ai bị thương không?", người gọi đáp
   "Chưa...") và S1-0046 (hỏi "Có ai bị thương hay cần cấp cứu không?", đáp "Không, chỉ xin báo xã ghi tên để nhận gạo với
   nước"), **When** trích xuất theo lượt lời, **Then** không phiếu nào có "cấp cứu y tế"; và với biến thể người gọi đáp "Có,
   ông nhà tui bị thương chảy máu" thì phiếu có "cấp cứu y tế" và sự vụ P1.

---

### User Story 3 — Cờ "đọc lại" cho trường quan trọng nghe không chắc [GĐ1] (Ưu tiên story: Cao)

**Vai trò người dùng**: cán bộ trực bàn xã (`truc_xa`)

Người gọi nói "Năm... à không, sáu người", hoặc tên thôn bị tiếng ồn lấp mất. Bàn trực không âm thầm chọn một giá trị: trường
đó mang cờ "đọc lại", hiện các giá trị nghe được, và gợi ý câu hỏi khi gọi lại. Cán bộ trực đọc lại với người gọi rồi xác
nhận hoặc sửa; âm thanh và bản phiên âm gốc không đổi.

**Vì sao ưu tiên này**: Đề án ghi "các trường quan trọng được đọc lại để xác nhận, vì nhận dạng giọng nói có thể sai". Sai số
người hay sai thôn là sai đội, sai xuồng. Cờ là cách trung thực để nói "máy nghe không chắc".

**Kiểm thử độc lập**: đưa bản phiên âm có độ tin cậy định sẵn (không cần bộ nhận dạng thật) vào bước gắn cờ; kiểm chi tiết
sự vụ và màn bàn trực.

**Kịch bản chấp nhận**:

1. **AC-F20-03** (tiêu chí 3 của danh mục) — **Given** số người được nhận dạng với độ tin cậy thấp, **When** hiển thị, **Then** trường đó có cờ
   "đọc lại" trên bàn trực.
2. **AC-F20-14** — **Given** bản ghi S1-0022 có câu người gọi tự sửa "Năm... à không, sáu người", **When** trích xuất và hiển
   thị, **Then** số người là 6, trường số người mang cờ "đọc lại" và hiện cả hai giá trị "5 → 6 (người gọi tự sửa)"; mức ưu
   tiên giống hệt khi không có cờ.
3. **AC-F20-15** — **Given** bản ghi S1-0026 "...Phú... (nhiễu)... gần cái... (mất tín hiệu)", gọi lại không liên lạc được,
   **When** xử lý, **Then** hệ thống không tự đoán xã từ chữ "Phú"; vị trí mang cờ "đọc lại"; sự vụ vẫn P1 và ở trạng thái
   `NEED_INFO`; bàn trực hiện 4 câu hỏi cố định khi gọi lại: ai, ở đâu (mốc gần nhà), mấy người, nguy hiểm gì ngay lúc này.
4. **AC-F20-16** — **Given** trường số người đang có cờ "đọc lại", **When** cán bộ `truc_xa` đọc lại với người gọi rồi xác
   nhận đúng giá trị (lý do "đã đọc lại với người gọi") hoặc sửa thành giá trị khác qua thao tác sửa trường của F13,
   **Then** cờ được gỡ; nhật ký ghi người, vai, giá trị cũ, giá trị mới và lý do; âm thanh gốc và bản phiên âm không đổi;
   lần sửa làm thấp mức của sự vụ P1 vẫn phải qua luật hạ P1 như mọi lần sửa khác.

---

### User Story 4 — Đo lỗi nhận dạng theo giọng Bắc, Trung, Nam [GĐ1] (Ưu tiên story: Trung bình)

**Vai trò người dùng**: người đánh giá của đội (Vai C, Vai E); giám khảo đọc bảng kết quả

Đội ghi 50–100 đoạn đọc kịch bản cuộc gọi tổng hợp bằng ba giọng, có trộn tiếng mưa, gió, máy nổ, mỗi đoạn có văn bản đồng
ý. Tập được đóng băng bằng mã băm và phần kiểm không dùng để chỉnh. Báo cáo công bố WER theo từng giọng, cùng tỉ lệ sai ở
trường quan trọng, có khoảng tin cậy và các ca sai nặng nhất.

**Vì sao ưu tiên này**: Danh mục yêu cầu công bố WER theo giọng. Không đặt mục tiêu vì tập do đội tự ghi, nhỏ và chưa đại
diện; con số chỉ để nói thật bộ nhận dạng yếu ở giọng nào.

**Kiểm thử độc lập**: chạy bộ tính trên một tập đồ chơi 6 đoạn có bản chép chuẩn biết trước; kiểm con số, khoảng tin cậy và
việc loại đoạn thiếu đồng ý.

**Kịch bản chấp nhận**:

1. **AC-F20-02** (tiêu chí 2 của danh mục) — **Given** tập 50–100 ghi âm ba giọng, **When** đánh giá, **Then** công bố WER theo từng giọng (không
   đặt mục tiêu).
2. **AC-F20-17** — **Given** bảng khai tập ghi âm có một đoạn thiếu bản ghi đồng ý và một đoạn có mã băm khác với lúc đóng
   băng, **When** chạy đánh giá ở chế độ ra kết quả, **Then** đoạn thiếu đồng ý bị loại và được đếm trong báo cáo; lệch
   mã băm thì từ chối ra kết quả; phần dùng để chọn bộ nhận dạng và chỉnh tham số không trùng đoạn nào, không trùng người
   đọc nào với phần kiểm.
3. **AC-F20-18** — **Given** kết quả trên phần kiểm, **When** xuất báo cáo, **Then** mỗi giọng có số đoạn N, WER, tỉ lệ sai ở
   trường quan trọng (số người, tên thôn hoặc xã hoặc huyện, từ chỉ nguy hiểm tính mạng), khoảng tin cậy 95% tính theo
   đoạn, 3 ca sai nặng nhất kèm bản chép chuẩn, phiên bản bộ nhận dạng và dòng "tập của đội, N đoạn, chưa đại diện".

---

### User Story 5 — Giọng nói là dữ liệu cá nhân [GĐ1] (Ưu tiên story: Trung bình)

**Vai trò người dùng**: quản trị (`quan_tri`); cán bộ trực bàn xã (`truc_xa`); người có giọng được ghi

Giọng nói nhận ra được người nói và thường chứa tên, địa chỉ, số điện thoại. Âm thanh chỉ nằm trong kho dữ liệu cá nhân,
được tham chiếu bằng khóa; nhật ký chỉ giữ mã băm. Số điện thoại đọc bằng lời cũng được che như số viết. Hết hạn lưu thì
quản trị xóa âm thanh và việc xóa được ghi lại.

**Vì sao ưu tiên này**: Nguyên tắc VIII của hiến pháp và AG6. Một bản ghi âm lộ ra ngoài khó thu hồi hơn một dòng chữ.

**Kiểm thử độc lập**: kiểm kho, nhật ký và nội dung thật sự gửi tới mô hình bên ngoài bằng bộ nhận dạng giả và bản phiên
âm tổng hợp.

**Kịch bản chấp nhận**:

1. **AC-F20-19** — **Given** một tin thoại tổng hợp đã xử lý, **When** đọc nhật ký, chi tiết sự vụ và mọi nội dung gửi ra
   ngoài ở chế độ ONLINE, **Then** âm thanh chỉ nằm trong kho dữ liệu cá nhân và được tham chiếu bằng khóa; nhật ký chỉ có
   mã băm và thời lượng; âm thanh không bao giờ rời hệ thống; ra mô hình đặt ở nước ngoài chỉ có bản phiên âm đã che số,
   đã qua luật POL-003 và được đánh dấu là dữ liệu tổng hợp; bản phiên âm không mang dấu tổng hợp thì không được gửi ra mô
   hình đặt ở nước ngoài (bước trích xuất dùng mô hình cục bộ hoặc bộ quy tắc), vì bước che hiện chưa che tên người, địa chỉ
   và số máy bàn.
2. **AC-F20-20** — **Given** bản phiên âm có câu "số con là không chín không không không không không bốn năm sáu", **When**
   qua bước che, **Then** dãy số đọc bằng lời được hiểu là 0900000456, chuyển vào kho dữ liệu cá nhân thành khóa liên lạc,
   và chỗ đó trong bản phiên âm lưu, trên bàn trực và trong nội dung gửi ra ngoài chỉ còn "[SĐT]".
3. **AC-F20-21** — **Given** âm thanh đã quá hạn lưu, hoặc người ghi âm rút lại đồng ý, **When** quản trị (`quan_tri`) ra lệnh
   xóa có lý do, **Then** âm thanh bị xóa khỏi kho; bản phiên âm đã che và mã băm vẫn giữ; nhật ký ghi người xóa, vai, lý
   do và mã băm; nút nghe lại trên bàn trực hiện "Âm thanh đã xóa theo hạn lưu"; vai khác `quan_tri` bị từ chối.

---

### Trường hợp biên (Edge Cases)

- Tin thực địa dùng tên đơn vị trước 1/7/2025 ("huyện Tây Hòa", "thị trấn La Hai, huyện Đồng Xuân"): bản phiên âm giữ nguyên
  chữ; việc đổi sang đơn vị mới thuộc F08 (AC-F20-05, AC-F20-12).
- Người gọi tự sửa số ("năm... à không, sáu"), nói số bằng chữ ("tám mươi", "mười mấy người") hay nói mập mờ ("chừng chục
  người"): lấy giá trị người gọi chốt sau cùng, gắn cờ "đọc lại" và hiện các giá trị nghe được (AC-F20-14).
- Câu hỏi của tổng đài viên chứa từ nguy hiểm ("có ai bị thương không?"): GĐ0 còn gắn thừa "cấp cứu y tế", không làm mất P1;
  GĐ1 chỉ tính khi người gọi xác nhận (AC-F20-13).
- Bộ nhận dạng "bịa" câu cho đoạn im lặng hay tiếng mưa (đề án mục "Đa phương thức" đã nêu rủi ro này): đoạn im lặng phải ra
  rỗng hoặc có độ tin cậy thấp (AC-F20-10). Nếu vẫn bịa ra từ nguy hiểm thì hệ quả là gắn thừa và có cờ, không phải bỏ sót.
- Tin thoại dài quá giới hạn `[Mục tiêu]` hoặc tệp hỏng: ghi nhận với văn bản giữ chỗ, vào hàng "Cần người xem" (AC-F20-10).
- Cùng một tin thoại gửi hai lần (người dân bấm gửi lại): mã băm âm thanh giống nhau thì dùng lại bản phiên âm (`cached`);
  gộp trùng hai tin là việc của F09.
- Mất điện hay khởi động lại giữa lúc đang phiên âm: tin đã ghi nhận vẫn còn với văn bản giữ chỗ; phiên âm chạy lại được.
- Người gọi nói tiếng dân tộc thiểu số hoặc tiếng nước ngoài: ngoài phạm vi; độ tin cậy thấp đưa tin vào hàng "Cần người xem",
  không bao giờ từ chối tin.
- Lời nói trong video gửi kèm: thuộc F21, không xử lý ở F20.
- Bản ghi văn bản có mô tả người nói ("NG (giọng người lớn tuổi)") mà tin thoại thật không có: nhóm người già của S1-0043
  hiện chỉ đến từ mô tả này. Mô tả người nói không bị bỏ ở GĐ0 (AC-F20-06). Tin thoại GĐ1 chỉ có lời "cứu bà với", "chân bà
  yếu" phải vẫn ra người già và P1; ca kiểm thử nằm ở F20, bản sửa luật thuộc F07.
- Người gọi đọc số máy bàn hoặc nói tên người: bước che hiện chỉ bắt số di động viết bằng chữ số (lỗi đã biết của F06, F18).
  F20 chỉ đổi số đọc bằng lời sang chữ số; bản phiên âm chưa che tên và số bàn nên không được gửi ra mô hình đặt ở nước
  ngoài trừ khi là dữ liệu tổng hợp (FR-017).
- Kịch bản S1 là tập phát triển: danh sách đóng được chọn bằng cách đọc chính 77 tin S1, nên kết quả trên S1 không phải số đo
  trên tập giữ riêng (issue #13 mục 8; tập giữ riêng thuộc F24).

## Yêu cầu (Requirements) *(bắt buộc)*

### Yêu cầu chức năng (Functional Requirements)

- **FR-001**: Hệ thống PHẢI đưa mọi bản ghi cuộc gọi đã phiên âm sẵn qua đúng cổng tiếp nhận và luồng trích xuất mà tin chữ
  dùng, mỗi bản ra đúng một phiếu hợp lệ, không phụ thuộc kênh của tin (AC-F20-04).
- **FR-002**: Khi so khớp quy tắc, hệ thống PHẢI bỏ qua chú thích của bản ghi cuộc gọi theo một danh sách đóng (dòng đầu
  "Bản ghi cuộc gọi", dòng báo cuộc gọi bị ngắt hoặc kết thúc, năm dấu nhiễu); văn bản lưu KHÔNG ĐƯỢC bị sửa (AC-F20-05,
  AC-F20-06).
- **FR-003**: Ở GĐ0, hệ thống KHÔNG ĐƯỢC bỏ lời tổng đài viên hay bất kỳ câu nào của người gọi khỏi văn bản đem so khớp
  (AC-F20-06).
- **FR-004**: Hệ thống KHÔNG ĐƯỢC tự hạ một sự vụ đang P1 vì một bản ghi cuộc gọi đến sau; chỉ được ghi đề xuất hạ mức chờ
  người (AC-F20-07; bản sửa thuộc F01).
- **FR-005**: Ở GĐ1, hệ thống PHẢI phiên âm tin thoại hoàn toàn trên máy của trung tâm, không gửi âm thanh ra ngoài ở bất kỳ
  chế độ nào, và sinh bản phiên âm chia đoạn có độ tin cậy, người nói, phiên bản bộ nhận dạng và nhãn nguồn `live` hoặc
  `cached` (AC-F20-01, AC-F20-08).
- **FR-006**: Hệ thống PHẢI giữ âm thanh gốc và chỉ cho vai `truc_xa`, `chi_huy` nghe lại; vai khác bị từ chối có lý do
  (AC-F20-09).
- **FR-007**: Hệ thống KHÔNG ĐƯỢC từ chối hay bỏ một tin thoại không nhận dạng được; tin đó mang văn bản giữ chỗ và vào hàng
  "Cần người xem" (AC-F20-10).
- **FR-008**: Độ tin cậy phiên âm KHÔNG ĐƯỢC làm giảm mức ưu tiên hay chặn luật tính mạng; nó chỉ gắn cờ "đọc lại" và chặn
  trên độ chắc của phiếu trích xuất (AC-F20-11, AC-F20-14).
- **FR-009**: Hệ thống PHẢI hiểu số đọc bằng chữ và tên đơn vị cũ trong bản phiên âm như trong tin chữ (AC-F20-12).
- **FR-010**: Ở GĐ1, câu hỏi của tổng đài viên chỉ được tính vào phiếu khi lượt lời kế tiếp của người gọi xác nhận; câu trả
  lời phủ định không sinh loại nguy hiểm (AC-F20-13).
- **FR-011**: Hệ thống PHẢI gắn cờ "đọc lại" cho số người, vị trí, tuổi và từ chỉ nguy hiểm tính mạng khi đoạn chứa chúng có
  độ tin cậy thấp, khi người gọi tự sửa, hoặc khi có dấu nhiễu ngay cạnh; cờ hiện trên bàn trực kèm các giá trị nghe được
  (AC-F20-03, AC-F20-14, AC-F20-15).
- **FR-012**: Hệ thống KHÔNG ĐƯỢC tự đoán xã từ một mảnh tên nghe được; vị trí chưa rõ thì giữ P1 nếu có luật tính mạng và đưa
  sự vụ vào `NEED_INFO` với 4 câu hỏi gọi lại cố định (AC-F20-15).
- **FR-013**: Cờ "đọc lại" chỉ được gỡ bằng thao tác xác nhận hoặc sửa trường của người, có lý do, có ghi nhật ký; âm thanh và
  bản phiên âm gốc không bao giờ bị sửa (AC-F20-16).
- **FR-014**: Tập đánh giá giọng nói PHẢI chỉ gồm ghi âm có bản ghi đồng ý, được đóng băng bằng mã băm, tách phần chọn và phần
  kiểm; báo cáo công bố WER theo từng giọng mà không đặt mục tiêu (AC-F20-02, AC-F20-17, AC-F20-18).
- **FR-015**: Âm thanh PHẢI nằm trong kho dữ liệu cá nhân, được tham chiếu bằng khóa, có hạn xóa; nhật ký chỉ giữ mã băm
  (AC-F20-19, AC-F20-21).
- **FR-016**: Số điện thoại đọc bằng lời trong bản phiên âm PHẢI được che như số viết trước khi lưu, hiển thị hay gửi đi
  (AC-F20-20).
- **FR-017**: Chừng nào bước che chưa che được tên người, địa chỉ và số máy bàn, bản phiên âm của tin thoại KHÔNG ĐƯỢC gửi ra
  mô hình đặt ở nước ngoài, trừ khi tin được đánh dấu là dữ liệu tổng hợp bằng cấu hình triển khai (AC-F20-19).

### Thực thể chính (Key Entities)

- **Bản ghi cuộc gọi đã phiên âm sẵn** (GĐ0): văn bản tổng hợp trong kịch bản, dòng đầu "DỮ LIỆU TỔNG HỢP", lượt lời "TĐV:"
  (tổng đài viên) và "NG:" (người gọi), chú thích trong ngoặc. Không phải hợp đồng mới; là văn bản của `RawMessage`.
- **Bản phiên âm** (GĐ1, mới): các đoạn (giờ bắt đầu, giờ kết thúc, văn bản, độ tin cậy, người nói), phiên bản bộ nhận dạng,
  nhãn nguồn, khóa âm thanh, mã băm âm thanh, danh sách trường cần đọc lại.
- **Cờ đọc lại** (GĐ1, mới): trường, lý do (độ tin cậy thấp, người gọi tự sửa, nhiễu cạnh bên), các giá trị nghe được, trạng
  thái (đang mở, đã xác nhận, đã sửa).
- **Bản ghi đồng ý** (GĐ1, mới, chỉ cho tập đánh giá): mã ẩn danh của người ghi, giọng vùng, mục đích, phạm vi công bố, hạn
  lưu, ngày ký; tên thật không vào kho mã.

## Hợp đồng dữ liệu vào/ra

| Hướng | Hợp đồng | Trường dùng tới | Validator ngữ nghĩa cần có |
|---|---|---|---|
| Vào | `RawMessage` | văn bản (GĐ0: bản ghi đã phiên âm; GĐ1: bản phiên âm đã che số hoặc văn bản giữ chỗ), kênh, giờ nhận, loại người gửi, khóa liên lạc, tệp đính kèm (GĐ1: khóa âm thanh), tham chiếu nguồn | Đã có: giờ có múi giờ, văn bản 1–4000 ký tự. Thêm ở GĐ1: tệp đính kèm âm thanh chỉ là khóa trong kho dữ liệu cá nhân, không bao giờ là đường dẫn ngoài hay dữ liệu thô |
| Nội bộ | `Transcript` (mới) | đoạn, độ tin cậy, người nói, phiên bản bộ nhận dạng, nhãn nguồn, mã băm âm thanh, khóa âm thanh, trường cần đọc lại, cờ dữ liệu tổng hợp | Các đoạn theo thứ tự thời gian, không chồng nhau, nằm trong thời lượng; độ tin cậy trong 0..1; nhãn nguồn chỉ `live` hoặc `cached`; trường cần đọc lại thuộc tập cho phép |
| Nội bộ | `TranscriptSegment` (mới) | giờ bắt đầu, giờ kết thúc, văn bản, độ tin cậy, người nói | Bắt đầu nhỏ hơn kết thúc; người nói thuộc {người gọi, tổng đài viên, không rõ} |
| Ra | `ExtractedRequest` | loại nguy hiểm, nhóm dễ tổn thương, số người, đoạn địa chỉ, độ chắc, nhãn nguồn, trường thiếu | Đã có. Thêm ở GĐ1: độ chắc không lớn hơn độ tin cậy nhỏ nhất của các đoạn chứa trường quan trọng |
| Ra | `DecisionLogEntry` | bản ghi phiên âm, bản ghi trích xuất, bản ghi gỡ cờ, bản ghi xóa âm thanh | Chỉ chứa mã băm, thời lượng, số đoạn, độ tin cậy tóm tắt, phiên bản; không chứa âm thanh hay văn bản |
| Ra | `Incident` | chi tiết sự vụ thêm bản phiên âm theo đoạn và cờ đọc lại (GĐ1) | Không thêm trường quyết định mức; cờ không đổi mức |

## Trạng thái nghiệp vụ chạm tới

F20 không tự gọi chuyển trạng thái. Tin thoại và bản ghi cuộc gọi đi qua luồng tiếp nhận đã có; các chuyển trạng thái dưới đây
do luồng đó làm, F20 chỉ cung cấp văn bản, độ tin cậy và cờ.

| Từ | Sang | Tác nhân được phép | Ghi chú |
|---|---|---|---|
| `RECEIVED` | `NORMALISED` | hệ thống, qua luồng tiếp nhận | Như mọi tin; tin thoại không nhận dạng được vẫn đi qua với văn bản giữ chỗ |
| `NORMALISED` | `NEED_INFO` | hệ thống, qua luồng tiếp nhận | Khi vị trí nghe không ra (S1-0026); vẫn giữ P1 nếu có luật tính mạng |
| `UNCONFIRMED` | `TRIAGED` | hệ thống, qua bước xếp mức | Độ tin cậy phiên âm không làm giảm mức; ca không có luật tính mạng mà độ chắc thấp thì "chờ người duyệt" như hiện nay |
| `TRIAGED` | `REVIEW` | hệ thống, qua luồng tiếp nhận | Tin thoại không nhận dạng được vào hàng "Cần người xem" (F03 sở hữu hàng) |

## Bất biến liên quan

| Mã | Tính năng giữ bất biến thế nào | Kịch bản chứng minh |
|---|---|---|
| AG1 | Bản phiên âm chỉ được ghi khi qua hợp đồng có validator (đoạn có thứ tự, độ tin cậy trong khoảng, nhãn nguồn hợp lệ); văn bản phiên âm sinh phiếu qua đúng bộ trích xuất và validator đã có | AC-F20-01, AC-F20-04 |
| AG2 | Bộ nhận dạng và mô hình ngôn ngữ không quyết mức; độ tin cậy phiên âm không phải đầu vào của luật xếp mức | AC-F20-11, AC-F20-14 |
| AG4 | Một cuộc gọi đến sau, hay một độ tin cậy thấp, không làm hệ thống tự hạ P1; lần sửa trường làm thấp mức vẫn qua luật hạ P1 | AC-F20-07, AC-F20-11, AC-F20-16 |
| AG6 | Âm thanh không bao giờ rời hệ thống; chỉ bản phiên âm đã che số (cả số đọc bằng lời) của dữ liệu tổng hợp mới có thể đi ra mô hình bên ngoài, sau POL-003 (FR-017: bước che chưa bắt tên, địa chỉ, số máy bàn) | AC-F20-19, AC-F20-20 |
| AG7 | Phiên âm chạy trên máy, không cần mạng; bản phiên âm có nhãn `live` hoặc `cached`; phiếu trích xuất giữ nhãn `live`, `cached` hoặc `rules` | AC-F20-04, AC-F20-08 |
| AG8 | WER công bố kèm N, khoảng tin cậy và dòng "chưa đại diện", không đặt mục tiêu; mọi ngưỡng khác là `[Mục tiêu]` | AC-F20-02, AC-F20-18 |
| I3 | Sự vụ có luật tính mạng giữ P1 dù tin đến từ giọng nói nghe không chắc | AC-F20-11, AC-F20-15 |

## Vai trò của LLM

- **LLM làm**: không có ở bước phiên âm. Sau phiên âm, văn bản đi vào bước trích xuất của F07 như tin chữ; ở đó mô hình ngôn
  ngữ (nếu được cấu hình) chỉ điền trường có kiểu, có bộ quy tắc làm lưới an toàn.
- **LLM không làm**: không phiên âm, không sửa bản phiên âm, không chấm độ tin cậy, không gỡ cờ "đọc lại", không quyết mức,
  không nhận âm thanh. Bộ nhận dạng giọng nói cũng là mô hình học máy nhưng chỉ sinh văn bản và độ tin cậy, không quyết gì.
- **Khi LLM hỏng hoặc vắng**: phiên âm vẫn chạy; trích xuất rơi về bộ quy tắc với nhãn `rules` như F07 đã quy định. Khi bộ
  nhận dạng hỏng hoặc vắng: tin thoại vẫn được ghi nhận với văn bản giữ chỗ, giữ âm thanh, vào hàng "Cần người xem"
  (AC-F20-10).

## Hành động có hậu quả và người phê duyệt

| Hành động | Vai trò phê duyệt | Điểm dừng chờ duyệt | Mã luật chính sách | Bản ghi nhật ký |
|---|---|---|---|---|
| Hạ mức một sự vụ P1 sau khi có bản ghi cuộc gọi mới | Chỉ người (`truc_xa` hoặc `chi_huy`), có lý do | Hệ thống chỉ ghi đề xuất; người quyết ở F13 | POL-001 | bản ghi xếp lại có đề xuất; bản ghi đổi mức của người |
| Xác nhận hoặc sửa trường có cờ "đọc lại" | `truc_xa` hoặc `chi_huy` | Thao tác sửa trường của F13 | POL-001 nếu làm thấp mức của sự vụ P1 | bản ghi sửa trường kèm lý do |
| Gửi bản phiên âm đã che ra mô hình đặt ở nước ngoài (chỉ ONLINE, khi được cấu hình) | `quan_tri` bật cấu hình (F07); từng lời gọi do luật chặn | Trước mỗi lời gọi | POL-003 | bản ghi trích xuất như F07 |
| Xóa âm thanh khi hết hạn lưu hoặc người ghi rút đồng ý | `quan_tri` | Lệnh xóa có lý do | Không có luật riêng; kiểm vai ở cổng API | bản ghi xóa âm thanh (mã băm, lý do, người) |
| Đưa một đoạn ghi âm vào tập đánh giá; công bố WER lên slide | Vai A | Duyệt bảng khai đồng ý và bản báo cáo qua PR | Không áp dụng (ngoài luồng vận hành) | lịch sử PR và sổ đóng băng |

## Hành vi theo chế độ vận hành

| Chế độ | Hành vi | Nhãn hiển thị |
|---|---|---|
| ONLINE | Phiên âm vẫn chạy trên máy của trung tâm; âm thanh không bao giờ gửi đi. Bản phiên âm đã che số chỉ đi tiếp ra mô hình đặt ở nước ngoài ở bước trích xuất của F07 khi được cấu hình, sau POL-003, và chỉ với dữ liệu tổng hợp (FR-017); tin khác dùng mô hình cục bộ hoặc bộ quy tắc | Bản phiên âm: `live` hoặc `cached`. Phiếu: `live`, `cached` hoặc `rules` |
| DEGRADED | Như OFFLINE cho giọng nói; trích xuất dùng mô hình cục bộ hoặc bộ quy tắc | Như trên, kèm nhãn chế độ trên thanh trạng thái |
| OFFLINE | Chế độ mặc định và chế độ của demo. Phiên âm trên máy; bản phiên âm đã có thì dùng lại (`cached`). GĐ0: bản ghi đã phiên âm sẵn đi qua bộ quy tắc | GĐ0: phiếu `rules`, văn bản mang dòng "DỮ LIỆU TỔNG HỢP". GĐ1: bản phiên âm `live` hoặc `cached` |

## Dữ liệu cá nhân

| Trường | Là dữ liệu cá nhân? | Nơi lưu | Ai được xem | Có đi ra ngoài hệ thống? |
|---|---|---|---|---|
| Âm thanh tin thoại | Có; nhận ra được người nói, có thể chứa tên, địa chỉ, số | Kho dữ liệu cá nhân, tham chiếu bằng khóa, có hạn xóa | `truc_xa`, `chi_huy` (nghe lại); `quan_tri` (chỉ xóa) | Không, ở mọi chế độ |
| Bản phiên âm | Có (có thể chứa tên, địa chỉ, số máy bàn: bước che hiện chưa bắt) | Văn bản tin đã che số di động trong kho sự vụ | `truc_xa`, `chi_huy`; đội chỉ thấy phần trên thẻ nhiệm vụ | Chỉ bản đã che số, chỉ ở ONLINE, sau POL-003, và chỉ khi là dữ liệu tổng hợp (FR-017) |
| Số điện thoại đọc bằng lời | Có | Kho dữ liệu cá nhân như số viết | Như số liên lạc hiện nay | Không |
| Mã băm âm thanh, thời lượng | Không (không đảo ngược được) | Nhật ký | Mọi vai đọc nhật ký | Không |
| Giọng vùng của người ghi (tập đánh giá) | Có (gợi ra quê quán) | Bảng khai tập đánh giá, mã ẩn danh | Vai C, Vai E | Chỉ số tổng hợp theo giọng trong báo cáo |
| Bản ghi đồng ý (tập đánh giá) | Có | Bản ký để ngoài kho mã công khai; trong kho chỉ có mã ẩn danh và hạn lưu | Vai A | Không |

## Tiêu chí thành công (Success Criteria) *(bắt buộc)*

### Kết quả đo được (Measurable Outcomes)

- **SC-001**: 8/8 bản ghi cuộc gọi của S1 cho phiếu hợp lệ, 0 tin mất, 0 loại nguy hiểm sinh ra từ chú thích, 7/7 bản ghi
  có nhãn P1 ra P1 khi phát lại OFFLINE [Mục tiêu]
- **SC-002**: 0 lần hệ thống tự hạ P1 vì một bản ghi cuộc gọi đến sau, trong kiểm thử hồi quy và khi phát lại S1 [Mục tiêu]
- **SC-003**: Tin thoại 30 giây phiên âm xong trong ≤ 15 giây trên laptop demo đã rút mạng, với 0 lời gọi mạng [Mục tiêu]
- **SC-004**: 100% trường số người và vị trí nằm trong đoạn có độ tin cậy dưới ngưỡng mang cờ "đọc lại" trên phần chọn của
  tập ghi âm; 0 lần cờ làm đổi mức ưu tiên [Mục tiêu]
- **SC-005**: Báo cáo công bố WER cho cả 3 giọng, mỗi giọng có N và khoảng tin cậy 95%, trên ít nhất 50 ghi âm có đồng ý;
  bản thân WER không có mục tiêu [Mục tiêu]
- **SC-006**: 0 byte âm thanh và 0 ký tự bản phiên âm trong nhật ký; 0 lần âm thanh rời hệ thống trong kiểm thử bắt nội dung
  gửi đi [Mục tiêu]

## Phụ thuộc

- F07 — Trích xuất có kiểu (bắt buộc): văn bản phiên âm đi vào đúng bộ trích xuất, lưới an toàn và nhãn nguồn của F07.
- F01 — Lõi miền: sàn P1 khi xếp lại (bản sửa lỗi tự hạ P1); hợp đồng `RawMessage`, `ExtractedRequest`.
- F03 — Supervisor: hàng "Cần người xem" cho tin thoại không nhận dạng được. Nhóm F03, F15, F17, F19, F26 có chủ spec
  riêng theo #2; F20 chỉ dẫn chiếu, không đặc tả lại.
- F04 — Trình phát lại: đường tiêm 8 bản ghi cuộc gọi ở GĐ0, quyết định kênh của tin phát lại.
- F05 — Cổng tiếp nhận đa kênh (cùng chủ spec với F20 theo #2): đường nhận tin thoại từ bot nếu trưởng nhóm duyệt cho GĐ1; F20 chỉ cung cấp
  bước phiên âm.
- F06 — Chuẩn hóa văn bản: hàm che số; F20 thêm bước hiểu số đọc bằng lời ngay trước bước che.
- F08 — Vị trí: đổi tên đơn vị cũ nghe được sang đơn vị mới.
- F11 — Xếp mức: luật tính mạng chạy trên trường đã trích; kiểm lại sàn P1.
- F13 — Duyệt của người: thao tác sửa trường dùng để gỡ cờ "đọc lại"; đổi mức có lý do.
- F16 — Phản hồi người dân (cùng chủ spec với F20 theo #2): tin phản hồi cho người gửi tin thoại theo mẫu của F16; F20 không gửi tin.
- F18 — Cổng chính sách: POL-001 (hạ P1), POL-003 (gửi ra mô hình bên ngoài).
- F24 — Bộ đánh giá: ca bản ghi cuộc gọi đăng ký vào bảng khai của F24; tập ghi âm đóng băng theo cùng cách với F24.
- F15, F17, F19, F26: không phụ thuộc trực tiếp; các tính năng này chỉ đọc kết quả trích xuất.
- Spec do người khác giữ (chỉ tham chiếu, không đặc tả lại ở đây; theo #2): F03 — PR #7 (nhánh `spec/F03-supervisor-graph`); F15 — PR #8 (nhánh `spec/F15-team-task-cards`); F17 — PR #9 (nhánh `spec/F17-sitrep-cap-export`); F19 — PR #10 (nhánh `spec/F19-operating-modes`); F26 — PR #11 (nhánh `spec/F26-auth-rbac`); F05, F16 — spec do Tiến làm, chưa có trên GitHub.

## Ngoài phạm vi

- Nghe trực tiếp cuộc gọi tổng đài thật, tích hợp tổng đài, tách người nói tự động trên cuộc gọi hai kênh: GĐ2+.
- Voicebot nhận cuộc gọi tràn (F31), kế thừa F20.
- Tin thoại thật của người dân qua bot nhắn tin: chỉ khi trưởng nhóm duyệt cho GĐ1; đường nhận thuộc F05.
- Tiếng dân tộc thiểu số, huấn luyện thêm bộ nhận dạng cho giọng địa phương: GĐ2+ (đề án ghi "nghiên cứu cùng đối tác").
- Sửa lỗi tự hạ P1 (F01), hàng "Cần người xem" (F03), đổi tên đơn vị (F08), gộp trùng (F09), thao tác sửa trường (F13).
- Lời nói trong video gửi kèm (F21).

## Giả định (Assumptions)

- Laptop demo GĐ1 đủ bộ nhớ để chạy bộ nhận dạng cỡ vừa trên bộ xử lý thường; nếu không, dùng bản nhỏ hơn và ghi đúng tên bản
  đã dùng trên tình trạng hệ thống. Trọng số bộ nhận dạng được tải sẵn trước khi rút mạng.
- Mọi ghi âm ở GĐ1 là ghi âm tổng hợp: thành viên và tình nguyện viên đọc kịch bản tổng hợp, ký mẫu đồng ý do Vai A soạn. Âm
  thanh để ngoài kho mã công khai; kho mã chỉ giữ bản chép chuẩn, nhãn, mã băm và bản ghi đồng ý đã ẩn danh. GĐ1 không xử
  lý ghi âm của người dân thật.
- Căn cứ pháp lý để xử lý tin thoại thật trong vận hành (GĐ2+) do Vai A rà theo luật bảo vệ dữ liệu cá nhân; F20 chỉ chuẩn bị
  kho có hạn xóa và nhật ký xóa.
- Ngưỡng độ tin cậy để gắn cờ, giới hạn thời lượng và cỡ tệp là `[Mục tiêu]`, chọn trên phần chọn của tập ghi âm ở GĐ1.
- Bản ghi cuộc gọi trong S1 do người viết kịch bản soạn, nên không có lỗi nhận dạng thật; GĐ0 chỉ chứng minh luồng và cách
  xử lý chú thích, không chứng minh chất lượng nhận dạng.
- F06 sửa bộ chuẩn hóa và bộ quy tắc trong cùng ngày 10–11/12; F20 đặt hàm bỏ chú thích trong một tệp riêng và chỉ thêm một
  lời gọi vào bộ quy tắc để tránh xung đột.

## Hiện trạng (đối chiếu mã ngày 10/12/2026, commit f79e2cc)

**Cập nhật 30/12/2026.** Bảng cuối mục này là trạng thái hiện tại: 17 Đạt, 4 Một phần, 0 Chưa. Hai đoạn văn trước bảng là ghi chép
lúc bắt đầu, giữ lại làm lịch sử; các dòng "Chưa" trong đó không còn đúng. Mọi ca backend nêu trong bảng có trong lượt chạy toàn bộ
ngày 30/12 và đạt, trừ một ca con `nguoi-gia-tin-thoai` của `test_call_transcript_cases` là xfail (thuộc F07); số liệu ở
`docs/HUIT-SSIIC-2026/claude-3-ket-qua.md`. `web/e2e/voice-intake.spec.ts` và `web/e2e/voice-reread.spec.ts` cũng đạt ngày 30/12. Bốn dòng Một phần chờ ghi âm có
đồng ý hoặc bộ nhận dạng thật trên máy thi.

Đối chiếu bằng đọc mã và kiểm thử ở `backend/`, `eval/`, `web/`, `data/` (giống hệt commit f79e2cc; HEAD của nhánh spec chỉ
thêm kiểm thử của bộ kiểm spec). Chưa chạy lại pytest vì máy phát triển thiếu bộ nhớ; "Đạt" chỉ dùng khi đã đọc kiểm thử
chứng minh. Ghi chú từ phiên đọc thử ngày 10/12 (ngoài kho mã, chỉ nạp ba tệp `backend/src/cuunan/domain/enums.py`,
`backend/src/cuunan/nlp/normalize.py`, `backend/src/cuunan/extraction/rules.py` bằng thư viện chuẩn rồi gọi `analyse` trên 77 tin S1):
bộ quy tắc gắn "cấp cứu y tế" cho 6 trong 8 bản ghi cuộc gọi, trong khi nhãn chỉ có ở 2 bản (S1-0019, S1-0061). Hai bản
(S1-0008, S1-0022) do chú thích có chữ "ngắt"; hai bản (S1-0030, S1-0046) do câu hỏi của tổng đài viên; bỏ chú thích theo
danh sách đóng chỉ đổi kết quả của S1-0008 và S1-0022, cả hai vẫn còn luật tính mạng khác. S1-0022 có nhãn "mắc kẹt, nước
dâng" lấy từ sự vụ gốc, còn chữ của bản ghi chỉ nói "nhà sụp một bên", nên bộ quy tắc ra "sạt lở"; F20 không đổi nhãn. Rà lại
ngày 10/12 (cùng cách đọc thử) thêm hai điểm: (1) S1-0046 mang nhãn P3 nhưng "cấp cứu y tế" từ câu hỏi của tổng đài viên
kích hoạt luật tính mạng `R_TINH_MANG_CAP_CUU_Y_TE` (`backend/src/cuunan/triage/scoring.py:93`), nên sự vụ của nó thành P1
giả; (2) nhóm người già của S1-0043 chỉ đến từ mô tả "NG (giọng người lớn tuổi)": chỉ riêng lời "cứu bà với … chân bà yếu"
thì bộ quy tắc ra nước dâng mà không có người già. Ngoài ra, chữ "ngắt" của S1-0008 hiện tạo "cấp cứu y tế" giữ P1 vô điều
kiện; sau T008, P1 của sự vụ này dựa vào luật người không tự di chuyển trong vùng nước, luật này tắt khi xu hướng nước đổi
sang "đang rút", nên lỗi tự hạ P1 của F01 lộ ra rõ hơn (T007, T010 kiểm). Gợi ý địa chỉ trực tuyến cho đoạn địa chỉ nghe
được: đang làm — nhánh feat/goong-geo; F20 không làm lại. Tổng lúc 10/12: 0 Đạt, 4 Một phần, 17 Chưa.

Bằng chứng đã đọc ngày 10/12 cho các dòng "Chưa" khi đó (mã liên quan có, nhưng chưa có phần nào của kịch bản):

- AC-F20-01: không có thư viện âm thanh hay bộ nhận dạng nào trong `backend/pyproject.toml:8-19`; tệp đính kèm của tin chỉ là
  danh sách chuỗi (`backend/src/cuunan/domain/models.py:69`); cổng tiếp nhận không nhận tệp đính kèm
  (`backend/src/cuunan/service/center.py:203-249`).
- AC-F20-03: chi tiết sự vụ không trả văn bản phiên âm hay cờ (`backend/src/cuunan/service/views.py:50-67`); danh sách "Tin
  đã gộp" chỉ hiện kênh, người gửi, nhãn nguồn, trường đã trích, độ chắc và phiên bản
  (`web/src/components/console/incident-detail.tsx:221-258`).
- AC-F20-05: mẫu "cấp cứu y tế" bắt chữ "ngat" sau khi bỏ dấu (`backend/src/cuunan/extraction/rules.py:73`); đọc thử: S1-0008
  và S1-0022 ra "cấp cứu y tế" từ "(ngắt quãng)" và "[Cuộc gọi bị ngắt …]".
- AC-F20-07: lần xếp lại gán thẳng quyết định mới cho sự vụ, kể cả khi thấp hơn P1, nếu quyết định cũ không phải của người
  (`backend/src/cuunan/service/center.py:322-366`); bản sửa thuộc F01.
- AC-F20-08: cơ chế `live` rồi `cached` và chặn mạng mới có cho mô hình ngôn ngữ
  (`backend/tests/test_extraction_service.py::test_live_then_cached`,
  `backend/tests/test_extraction_service.py::test_cloud_llm_not_called_offline`), chưa có cho phiên âm.
- AC-F20-09: vai người dùng chỉ là header của bản demo (`backend/src/cuunan/api/deps.py:27-37`); chưa có đường nghe âm thanh.
- AC-F20-10: văn bản tin bắt buộc dài 1–4000 ký tự (`backend/src/cuunan/domain/models.py:60-77`), nên tin thoại không nhận
  dạng được cần văn bản giữ chỗ.
- AC-F20-11: luật tính mạng chạy trên trường đã trích, không biết độ tin cậy phiên âm
  (`backend/src/cuunan/triage/scoring.py:75-111`); "chờ người duyệt" khi độ chắc dưới ngưỡng, xét sau luật tính mạng
  (`backend/src/cuunan/triage/scoring.py:218-235`, `backend/src/cuunan/config.py:67`).
- AC-F20-13: phủ định chỉ bắt trong cùng một cụm từ (`backend/src/cuunan/extraction/rules.py:223-226`); đọc thử: S1-0030 và
  S1-0046 ra "cấp cứu y tế" từ câu hỏi của tổng đài viên.
- AC-F20-16: người mới chỉ ghim được vị trí (`backend/tests/test_center_flow.py::test_operator_pin_unblocks_need_info`);
  chưa sửa được số người hay nhóm dễ tổn thương.
- AC-F20-19: kho dữ liệu cá nhân hiện chỉ giữ số điện thoại (`backend/src/cuunan/nlp/normalize.py:107-139`,
  `infra/db/schema.sql:113-119`, `backend/tests/test_center_flow.py::test_raw_phone_never_stored_outside_vault`); POL-003 chỉ
  chặn số di động và email (`backend/src/cuunan/policy/rules/pol_003_cloud_pii.py:12-13`).
- AC-F20-20: mẫu số chỉ bắt chữ số (`backend/src/cuunan/nlp/normalize.py:14`;
  `backend/tests/test_normalize.py::test_phone_redaction_formats`).
- AC-F20-21: cột hạn xóa mới có cho số liên lạc (`infra/db/schema.sql:118`).

| AC-ID | Trạng thái | Bằng chứng (tệp:dòng, tên kiểm thử) | Việc còn lại |
|---|---|---|---|
| AC-F20-01 | Một phần | Với bộ nhận dạng giả: `backend/tests/test_voice_intake.py::test_offline_voice_note_yields_transcript_and_request` (24/12/2026, Claude, Minh chưa rà) | T019, T026, T050: bộ nhận dạng thật trên laptop đã rút mạng |
| AC-F20-02 | Một phần | Bộ tính trên sáu đoạn đồ chơi: `backend/tests/test_asr_eval.py::test_wer_reported_per_accent_without_target` (24/12/2026, Claude, Minh chưa rà); chưa có số đo thật | T037, T038, T051, T052: ghi âm và bản chép; T040: chạy và báo cáo |
| AC-F20-03 | Đạt | Phía máy chủ: `backend/tests/test_reread.py::test_low_confidence_people_count_is_flagged` (24/12/2026, Claude, Minh chưa rà). Giao diện `web/e2e/voice-intake.spec.ts` (30/12/2026). Dữ liệu phiên âm và âm thanh giả lập. | — |
| AC-F20-04 | Đạt | `backend/tests/test_voice_intake.py::test_s1_call_transcripts_each_yield_one_request` (kênh tổng đài và kênh phát lại) | — |
| AC-F20-05 | Đạt | `backend/tests/test_voice_intake.py::test_call_annotations_do_not_create_medical_emergency`, `backend/tests/test_voice_intake.py::test_strip_call_annotations_closed_list` | — |
| AC-F20-06 | Đạt | `backend/tests/test_voice_intake.py::test_annotation_strip_changes_only_two_s1_messages` | — |
| AC-F20-07 | Đạt | `backend/tests/test_voice_intake.py::test_later_call_transcript_never_lowers_p1` | — |
| AC-F20-08 | Một phần | Với bộ nhận dạng giả: `backend/tests/test_asr.py::test_offline_no_network_live_then_cached`, `backend/tests/test_asr.py::test_one_transcribe_entry_hash_only` (24/12/2026, Claude, Minh chưa rà) | T019, T026, T050: bộ nhận dạng thật trên laptop đã rút mạng |
| AC-F20-09 | Đạt | Phía máy chủ: `backend/tests/test_api_audio.py::test_audio_playback_roles`, `backend/tests/test_api_audio.py::test_upload_gives_a_ticket_then_a_transcript` (24/12/2026, Claude, Minh chưa rà). Giao diện `web/e2e/voice-intake.spec.ts` (30/12/2026). Dữ liệu phiên âm và âm thanh giả lập. | — |
| AC-F20-10 | Đạt | `backend/tests/test_voice_intake.py::test_unrecognised_voice_note_is_kept_for_review`, `backend/tests/test_api_audio.py::test_unusable_upload_is_still_recorded` (24/12/2026, Claude, Minh chưa rà) | — |
| AC-F20-11 | Đạt | `backend/tests/test_voice_intake.py::test_low_asr_confidence_keeps_life_rule_and_p1` (24/12/2026, Claude, Minh chưa rà) | — |
| AC-F20-12 | Đạt | `eval/cases/ban-ghi-cuoc-goi.yaml` ca mien-trung-ten-cu; `backend/tests/test_voice_intake.py::test_call_transcript_cases` (24/12/2026, Claude, Minh chưa rà) | T025: đoạn ghi âm cho buổi trình diễn |
| AC-F20-13 | Đạt | `eval/cases/ban-ghi-cuoc-goi.yaml` ca hoi-bi-thuong-dap-khong, hoi-bi-thuong-dap-chua, hoi-bi-thuong-dap-co; `backend/tests/test_voice_intake.py::test_operator_question_counts_only_when_confirmed` (24/12/2026, Claude, Minh chưa rà) | — |
| AC-F20-14 | Đạt | Phía máy chủ: `backend/tests/test_reread.py::test_self_correction_shows_both_values`, `backend/tests/test_reread.py::test_flag_never_changes_priority` (24/12/2026, Claude, Minh chưa rà). Giao diện `web/e2e/voice-intake.spec.ts` (30/12/2026). Dữ liệu phiên âm và âm thanh giả lập. | — |
| AC-F20-15 | Đạt | Phía máy chủ: `backend/tests/test_reread.py::test_noisy_location_flagged_not_guessed`; `backend/tests/test_center_flow.py::test_unlocated_life_case_is_need_info_but_still_p1` (24/12/2026, Claude, Minh chưa rà). Giao diện `web/e2e/voice-intake.spec.ts` (30/12/2026). Dữ liệu phiên âm và âm thanh giả lập. | — |
| AC-F20-16 | Đạt | `backend/tests/test_reread.py::test_reread_flag_cleared_only_by_human_edit`, `backend/tests/test_reread.py::test_removing_the_heard_danger_does_not_lower_p1` (24/12/2026, Claude, Minh chưa rà) | — (màn hình, 30/12/2026, chờ người rà: `web/e2e/voice-reread.spec.ts` với backend thật, `web/e2e/voice-intake.spec.ts` với API giả lập) |
| AC-F20-17 | Đạt | `backend/tests/test_asr_eval.py::test_missing_consent_excluded_and_counted`, `backend/tests/test_asr_eval.py::test_hash_mismatch_refuses_result`, `backend/tests/test_asr_eval.py::test_same_reader_in_both_splits_stops` (24/12/2026, Claude, Minh chưa rà; tập đồ chơi) | T035: mẫu văn bản đồng ý |
| AC-F20-18 | Một phần | Dạng báo cáo: `backend/tests/test_asr_eval.py::test_wer_reported_per_accent_without_target`, `backend/tests/test_asr_eval.py::test_critical_field_error_and_ci` (24/12/2026, Claude, Minh chưa rà) | T040: báo cáo trên phần kiểm thật |
| AC-F20-19 | Đạt | `backend/tests/test_voice_privacy.py::test_audio_never_in_ledger_or_outbound`, `backend/tests/test_voice_privacy.py::test_only_the_masked_transcript_may_leave_online`, `backend/tests/test_voice_privacy.py::test_real_voice_never_reaches_a_cloud_model` (24/12/2026, Claude, Minh chưa rà) | — |
| AC-F20-20 | Đạt | `backend/tests/test_voice_intake.py::test_spoken_phone_is_masked_everywhere`, `backend/tests/test_spoken_numbers.py::test_spoken_phone_is_masked` (24/12/2026, Claude, Minh chưa rà) | — |
| AC-F20-21 | Đạt | `backend/tests/test_voice_privacy.py::test_purge_requires_quan_tri_and_reason`, `backend/tests/test_voice_privacy.py::test_overdue_counts_from_closing_not_from_receiving` (24/12/2026, Claude, Minh chưa rà) | — (màn hình: T024 đã xong, `web/e2e/voice-intake.spec.ts`) |
