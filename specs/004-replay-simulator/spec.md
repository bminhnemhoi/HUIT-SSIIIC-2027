# F04 — Trình phát lại kịch bản thảm họa

<!--
  Spec của F04 theo mẫu dự án (.specify/templates/overrides/spec-template.md).
  Quy ước: docs/FEATURES.md mục 5. Tự kiểm: python tools/check_specs.py --strict specs/004-replay-simulator
  Spec không chứa tên công nghệ; công nghệ và đường dẫn mã nằm ở plan.md (trừ mục "Hiện trạng").
-->

**Mã tính năng**: F04
**Mô-đun**: M5 (Dữ liệu, Mô phỏng và Huấn luyện)
**Giai đoạn**: GĐ0 + GĐ1
**Cỡ**: M
**Vai phụ trách**: Vai E (dữ liệu, QA, trình phát lại); phối hợp Vai B (cổng tiếp nhận và lệnh điều khiển phát lại), Vai C (bộ chấm và đánh giá), Vai D (màn Diễn tập trên bàn trực), Vai A (duyệt vai trò của tập giữ riêng, thứ tự demo và các câu hỏi mở)
**Chủ spec**: Tiến (theo #2) — bản nháp do Minh chuẩn bị để Tiến dùng hoặc sửa
**Nhánh spec**: `docs/speckit-specs`
**Thư mục**: `specs/004-replay-simulator/`
**Ngày tạo**: 2026-12-10
**Trạng thái**: Nháp
**Đầu vào**: `docs/FEATURES.md` mục 1 (phụ thuộc: F01, F05 → F04 → F24), mục 2 (dòng F04), mục 3 (F04); hiến pháp `.specify/memory/constitution.md` (nguyên tắc III, VI, VII, VIII, XI); ADR-0006 (offline-first); `docs/kien-truc/README.md` mục 3 và 9; đề án `docs/DE-AN-SAN-PHAM.md` mục M5, D1 và bảng giai đoạn; báo cáo mô tả dự án mục 10.1 và 13; `data/scenarios/S1-dong-dak-lak-2025-11/datasheet.md`; bản idea thống nhất (issue #13) mục 6.2, 8, 9, 10

## Tóm tắt

F04 phát lại một kịch bản tin kêu cứu **tổng hợp** bám dòng thời gian của một đợt thiên tai thật (S1: lũ Đông Đắk
Lắk 19–21/11/2025) vào cổng tiếp nhận như một kênh thật, với đồng hồ hệ thống chạy theo giờ của kịch bản ở tốc độ
1x–600x. Đây là trục của buổi demo Vòng Loại (chạy trên laptop, không cần mạng) và là nơi sinh ra mọi con số "đo
được" của dự án: bộ chấm so đầu ra của hệ thống với nhãn vàng. Người dùng là người điều khiển demo, người đánh giá
và giám khảo (xem).

Ở GĐ0 (Vòng Loại 12/12/2026), phần lõi đã chạy trong mã: đọc S1 (77 tin), tốc độ chỉnh được, đồng hồ theo kịch
bản, chặn phát chồng khi đang chạy. Còn thiếu: kiểm thử tự động cho ba tiêu chí GĐ0, kênh `replay` thay cho kênh
gốc mô phỏng, chặn lượt thứ hai khi lượt cũ chưa ngừng hẳn, chặn phát lần hai trên kho đã dùng (thời điểm nhật ký
đi lùi), dòng "tập phát triển, nhãn chưa rà" trên mọi bảng chỉ số, và thanh an toàn "hệ thống không tự hạ P1" trên
lượt phát S1. Ở GĐ1 (Chung kết 08/01/2027): bộ chấm đủ trường, chấm theo mức tại thời điểm tin đến, đếm ca thật bị
hạ mức vì nghi là giả; nhãn có mã hộ; bốn kịch bản S1–S4 với S2 giữ riêng; tạm dừng, tua, phiên diễn tập mới và
kiểm vai trò người điều khiển. Giá trị đo được: số lần phát S1 liên tiếp không lỗi khi rút mạng, độ lệch nhịp mỗi
tin, và tỷ lệ bảng chỉ số ghi đúng vai trò tập dữ liệu; mọi ngưỡng gắn `[Mục tiêu]`.

## Clarifications

### Phiên 2026-12-10

- H: Tiêu chí 2 nói "hai chuỗi `RawMessage` giống hệt nhau, trừ mã phiên" và "cùng hạt giống ngẫu nhiên". So khớp
  những trường nào, và hạt giống nằm ở đâu? → Đ: "Mã phiên" là mã tin do cổng tiếp nhận sinh ngẫu nhiên mỗi lần
  (`msg_id`) và mã phiên phát lại (mới, GĐ1). Mọi trường còn lại phải giống hệt và theo cùng thứ tự: kênh, giờ nhận,
  văn bản đã che số, loại người gửi, khóa liên lạc, tệp đính kèm, mã tin kịch bản. Trình phát hiện không dùng số
  ngẫu nhiên; thứ tự tiêm là thứ tự theo độ lệch thời gian, hòa thì theo mã tin kịch bản. Mọi phần ngẫu nhiên thêm
  sau này (ví dụ xáo nhịp tin trong diễn tập GĐ1) chỉ được lấy từ `seed` khai trong tệp mô tả kịch bản. Căn cứ:
  tệp mô tả S1 có `seed` 20251119 cho bước sinh dữ liệu; mã tin sinh ngẫu nhiên ở hợp đồng `RawMessage`; khóa liên
  lạc là băm của số nên ổn định giữa hai lần chạy (đọc mã, xem mục Hiện trạng).
- H: Tin phát lại mang kênh `replay` hay kênh gốc mô phỏng (Zalo, SMS, tổng đài, web)? → Đ: Kênh `replay`, đúng
  `docs/FEATURES.md` mục 3 ("kênh `replay`") và bảng mô-đun ở `docs/kien-truc/README.md` mục 3. Kênh gốc mô phỏng
  vẫn nằm trong tệp kịch bản, tra được qua mã tin kịch bản, để bộ chấm và màn Diễn tập ghi "mô phỏng Zalo". Lý do:
  (1) tin tổng hợp không được trông như tin thật trên bàn trực (AG8, nguyên tắc VII về trung thực nguồn); (2) tin
  phản hồi người dân của một sự vụ đi theo kênh của tin đầu, nên khi F05 và F16 nối kênh thật, sự vụ phát lại không
  bao giờ được gửi ra kênh thật. Mã hiện tại tiêm theo kênh gốc mô phỏng; sửa ở GĐ0 (AC-F04-05). Ảnh hưởng tới lời
  dẫn demo nằm trong danh sách hỏi trưởng nhóm.
- H: Phát lại lần hai trên cùng kho, hoặc phát sau khi đã có tin thử gửi qua form, thì xử lý thế nào? → Đ: GĐ0 từ
  chối bắt đầu khi lượt cũ còn chạy hoặc đã từng chạy trên kho này, hoặc khi giờ gốc của kịch bản sớm hơn thời điểm
  của bản ghi nhật ký mới nhất (đồng hồ sẽ đi lùi); lời từ chối hướng dẫn khởi động lại máy chủ. GĐ1 thêm lệnh
  "phiên diễn tập mới" lưu trữ nhật ký phiên cũ và vẫn kiểm chứng được (AC-F04-24). Căn cứ:
  `specs/002-decision-ledger/spec.md` (trường hợp biên và mục Ngoài phạm vi: "Lệnh làm mới kho giữa hai lần phát lại
  (F04)"; tiêu chí số 11 của F02 đòi thời điểm không lùi trong một lần phát); lần tái hiện "phát hai lần thì 77 tin gộp vào 59 sự
  vụ cũ, thời điểm nhật ký đi lùi" của phiên đối chiếu ngày 10/12/2026; lời dặn "khởi động lại backend" trên màn
  Diễn tập.

## Kịch bản người dùng và kiểm thử (User Scenarios & Testing) *(bắt buộc)*

AC-F04-01 … AC-F04-04 là nguyên văn tiêu chí 1–4 của F04 ở `docs/FEATURES.md` mục 3. AC-F04-05 trở đi là kịch bản
bổ sung từ mô tả F04 (kênh `replay`, tạm dừng và tua, nhãn mã hộ), đề án mục M5 và D1, issue #13 (mục 6.2, 8, 9) và
lần đối chiếu mã ngày 10/12/2026 (lỗi hai lượt phát cùng sống, phát lần hai làm hỏng kho, đồng hồ đứng yên).

### User Story 1 — Phát kịch bản S1 như một kênh thật, đúng nhịp [GĐ0] (Ưu tiên story: Cao)

**Vai trò người dùng**: người điều khiển demo (`quan_tri`); giám khảo xem bàn trực

Người điều khiển chọn S1 và tốc độ (60x là tốc độ đo của báo cáo mục 10.1; tốc độ trình diễn do trưởng nhóm
chốt, xem Giả định), rồi bấm bắt đầu. Tin lần lượt vào
cổng tiếp nhận đúng nhịp, mang kênh "Phát lại", văn bản giữ nguyên lối viết thực địa (không dấu, teencode, tên
huyện cũ). Đồng hồ hệ thống chạy theo giờ của đêm lũ nên thời gian chờ, cảnh báo P1 quá hạn và chuyển "báo hộ
quá lâu" diễn ra đúng nhịp sự kiện. Một tin lỗi không làm dừng buổi diễn tập.

**Vì sao ưu tiên này**: báo cáo mục 10.1 ghi sản phẩm số 1 của Vòng Loại là "Trình phát lại kịch bản S1 … đồng
hồ 60x", và luồng demo ở mục 10.2 mở đầu bằng "Bật phát lại S1 ở 60x". Không có nó bàn trực trống, và năm thứ không bao giờ cắt (gộp trùng, ưu tiên có lý do, nút duyệt, nhật ký, bản đồ) không có gì để
trình diễn.

**Kiểm thử độc lập**: phát một kịch bản nhỏ dựng sẵn qua cổng tiếp nhận bằng bộ quy tắc, không cần bàn trực; đo giờ
tiêm từng tin, đọc kho tin, nhật ký và đồng hồ hệ thống.

**Kịch bản chấp nhận**:

1. **AC-F04-01** — **Given** kịch bản S1 có 60–80 tin, **When** phát ở 60x, **Then** mọi tin được tiêm đúng thứ tự
   thời gian tương đối, lệch ≤ 1 giây thời gian thực mỗi tin `[Mục tiêu]` (tiêu chí 1 của danh mục).
2. **AC-F04-05** — **Given** một tin của S1 có kênh gốc mô phỏng "zalo" và chứa số 0900000123, **When** trình phát
   tiêm tin, **Then** tin đi qua đúng cổng tiếp nhận mà form web dùng: kho tin có đúng một `RawMessage` mang kênh
   `replay`, mang mã tin kịch bản làm tham chiếu nguồn và chỉ có khóa liên lạc thay cho số; nhật ký có đúng một bản
   ghi nhận tin; tin phản hồi người dân của sự vụ này (nếu có) cũng mang kênh `replay` và không đi ra kênh thật nào.
3. **AC-F04-06** — **Given** tin kịch bản viết không dấu, teencode và dùng tên huyện, tỉnh cũ "nha ba ngoai e o thon
   my xuan xa hoa thinh huyen tay hoa phu yen, nuoc len toi mai r ko ai toi", **When** trình phát tiêm, **Then** văn
   bản trong `RawMessage` giống từng ký tự với tệp kịch bản: trình phát không thêm dấu, không sửa teencode, không
   đổi tên đơn vị hành chính (chuẩn hóa là việc của bước sau, F06 và F08).
4. **AC-F04-07** — **Given** kịch bản có giờ gốc 18:00 ngày 19/11/2025 (+07:00) và tin cuối ở phút thứ 40, **When**
   phát hết, **Then** đồng hồ hệ thống chỉ 18:40 ngày 19/11/2025 và mỗi tin nhận giờ bằng giờ gốc cộng độ lệch của
   tin.
5. **AC-F04-08** — **Given** một tin trong kịch bản làm cổng tiếp nhận báo lỗi (ví dụ văn bản dài quá giới hạn),
   **When** phát, **Then** trình phát ghi lỗi kèm mã tin kịch bản, vẫn tiêm các tin sau theo đúng nhịp, trạng thái
   phát lại đếm đúng số lỗi và lệnh chạy phát lại từ dòng lệnh kết thúc với mã khác 0.

---

### User Story 2 — Chạy không mạng, lặp lại được và an toàn khi bấm lại [GĐ0] (Ưu tiên story: Cao)

**Vai trò người dùng**: người điều khiển demo (`quan_tri`); người đánh giá (nội bộ)

Hội trường không có mạng đáng tin, nên demo phải chạy đúng như lúc tập: hai lần phát cho cùng chuỗi tin. Khi người
điều khiển lỡ bấm hai lần, bấm dừng rồi bấm lại, hay đã gửi tin thử trước khi phát, hệ thống từ chối rõ ràng bằng
tiếng Việt thay vì chạy hai lượt chồng nhau, làm hỏng dữ liệu demo hay làm thời điểm trong nhật ký đi lùi.

**Vì sao ưu tiên này**: điều kiện qua GĐ0 của đề án là "lát cắt chạy đầu–cuối 3 lần liên tiếp không lỗi; chế độ
OFFLINE chạy khi rút mạng". Phiên đối chiếu ngày 10/12/2026 tái hiện được hai lượt phát cùng sống sau khi dừng rồi
bấm lại, và dữ liệu demo hỏng khi phát lần hai.

**Kiểm thử độc lập**: chặn mọi kết nối mạng trong tiến trình kiểm thử, phát S1 hai lần trên hai kho mới và so hai
chuỗi tin; thử bấm chồng, dừng rồi bấm lại, phát trên kho đã dùng.

**Kịch bản chấp nhận**:

1. **AC-F04-02** — **Given** cùng kịch bản và cùng hạt giống ngẫu nhiên, **When** phát hai lần, **Then** hai chuỗi
   `RawMessage` giống hệt nhau, trừ mã phiên (tiêu chí 2 của danh mục).
2. **AC-F04-03** — **Given** máy không có mạng, **When** phát S1, **Then** trình phát chạy hết kịch bản không lỗi (tiêu chí 3 của
   danh mục).
3. **AC-F04-09** — **Given** đang phát S1, **When** người điều khiển yêu cầu phát thêm một lượt (cùng hay khác kịch
   bản), **Then** yêu cầu bị từ chối với lời báo "đang phát lại một kịch bản khác" và lượt đang chạy không bị ảnh
   hưởng.
4. **AC-F04-10** — **Given** đang phát và cổng tiếp nhận đang xử lý một tin chậm, **When** người điều khiển bấm dừng
   rồi bấm bắt đầu ngay, **Then** lệnh dừng chỉ báo "đã dừng" khi lượt cũ đã ngừng hẳn (nếu chưa thì báo "chưa dừng
   xong"), không lúc nào có hai lượt cùng tiêm tin và không tin nào bị tiêm hai lần.
5. **AC-F04-11** — **Given** kho đã nhận tin của một lượt phát trước, hoặc nhật ký đã có bản ghi mang thời điểm muộn
   hơn giờ gốc của kịch bản (ví dụ một tin thử gửi qua form lúc 08:00 ngày 12/12/2026), **When** yêu cầu phát S1,
   **Then** hệ thống từ chối với lời hướng dẫn "Kho đã có dữ liệu, phát lại sẽ làm đồng hồ lùi. Khởi động lại máy
   chủ để diễn tập sạch", kho tin và nhật ký không đổi. Dòng sổ sách và dòng đăng nhập mang giờ máy thì không tính. Bàn trực vừa
   làm mới, để trống bao lâu cũng phải phát được.

---

### User Story 3 — Số đo từ phát lại trung thực về tập dữ liệu [GĐ0] (Ưu tiên story: Trung bình)

**Vai trò người dùng**: người đánh giá (Vai C, Vai E); trưởng nhóm làm slide và báo cáo (Vai A)

Slide và báo cáo Vòng Loại có thể trích số đo trên S1. S1 đã dùng để chỉnh quy tắc và nhãn chưa có người rà, nên
mọi bảng chỉ số phải tự ghi điều đó. Kịch bản phải qua bộ kiểm định dạng và dữ liệu cá nhân tổng hợp ở mỗi lần tích
hợp. Lượt phát hết S1 đồng thời là thanh an toàn: hệ thống không được tự hạ một ca P1.

**Vì sao ưu tiên này**: trình bày mục tiêu như kết quả là rủi ro uy tín lớn nhất trước hội đồng (AG8; issue #13
mục 8: "các số đo hiện có chỉ là số trên tập phát triển S1… Trên slide phải ghi đúng như vậy"). Lỗi tự hạ P1 là một
trong ba lỗi an toàn phải sửa trước 16:00 ngày 11/12; lượt phát S1 là nơi bắt hồi quy rộng nhất.

**Kiểm thử độc lập**: chạy lệnh phát lại có in chỉ số trên S1 và đọc khóa vai trò tập, trạng thái rà nhãn, câu cảnh
báo; chạy bộ kiểm kịch bản; quét nhật ký sau lượt phát S1.

**Kịch bản chấp nhận**:

1. **AC-F04-12** — **Given** S1 có trạng thái rà nhãn "chưa rà" và đã dùng để chỉnh quy tắc, **When** chạy lệnh phát
   lại có in chỉ số, **Then** bảng chỉ số có tên kịch bản, vai trò tập "phát triển", trạng thái rà nhãn "chưa rà" và
   câu "Số trên tập phát triển, nhãn chưa rà; không dùng làm kết quả"; kịch bản không khai vai trò tập thì bị coi là
   tập phát triển.
2. **AC-F04-13** — **Given** thư mục kịch bản S1 (60–80 tin có nhãn vàng), **When** chạy bộ kiểm kịch bản trong kiểm
   thử tự động và ở mỗi lần tích hợp, **Then** có 0 lỗi định dạng, 0 số điện thoại ngoài dạng 0900000xxx, 0 email
   ngoài miền ví dụ, mỗi tin có đúng một nhãn và phân bố nằm trong mục tiêu của quy trình tạo kịch bản.
3. **AC-F04-14** — **Given** một lượt phát hết S1 bằng bộ quy tắc, **When** quét nhật ký quyết định, **Then** không có
   sự vụ nào bị hệ thống đưa từ P1 xuống mức khác mà không có bản ghi đổi mức của người `[Mục tiêu]`. Kiểm thử này
   đỏ cho tới khi lỗi "xếp lại tự hạ P1" được sửa (F11, F01, F18).

---

### User Story 4 — Bộ chấm so đầu ra với nhãn [GĐ1] (Ưu tiên story: Cao)

**Vai trò người dùng**: người đánh giá (Vai C); giám khảo Chung kết xem bảng chỉ số

Sau mỗi lượt phát, bộ chấm so đầu ra của hệ thống với nhãn vàng và sinh một bảng chỉ số máy đọc được: F1 từng
trường trích xuất, precision và recall của gộp trùng, tỷ lệ phân loại thiếu P1, số ca thật bị hạ mức vì bị nghi là
giả. Mức ưu tiên được chấm tại thời điểm tin đến, đúng định nghĩa nhãn, không phải trạng thái cuối sau khi phát hết.

**Vì sao ưu tiên này**: F24 (bộ khung đánh giá) và mọi con số của Chung kết dùng bộ chấm này. Chỉ số an toàn của
issue #13 mục 8 (recall P1, số ca thật bị hạ mức vì nghi giả) chỉ có khi bộ chấm đo đúng.

**Kiểm thử độc lập**: chấm một kịch bản nhỏ dựng tay có đáp án biết trước cho từng chỉ số.

**Kịch bản chấp nhận**:

1. **AC-F04-04** — **Given** đầu ra pipeline và tệp nhãn (GĐ1), **When** chạy bộ chấm, **Then** sinh bảng chỉ số dạng
   JSON gồm F1 từng trường, precision và recall gộp, tỷ lệ phân loại thiếu P1 (tiêu chí 4 của danh mục).
2. **AC-F04-15** — **Given** một sự vụ được xếp P2 khi tin đầu đến rồi được nâng lên P1 sau tin thứ ba, **When** chấm
   nhãn "mức tại thời điểm tin đến", **Then** bộ chấm dùng mức của sự vụ ngay sau khi từng tin được xử lý, không dùng
   mức cuối cùng; bảng chỉ số ghi rõ cách chấm và kèm cả số theo trạng thái cuối để so.
3. **AC-F04-16** — **Given** tập có tin thật (nhãn không phải tin sai hay lỗi thời) mà hệ thống xếp thấp hơn nhãn
   vàng trong khi gắn cờ nghi ngờ (chia sẻ lại, đã an toàn, tin cậy thấp), **When** chạy bộ chấm, **Then** bảng chỉ
   số có số ca thật bị hạ mức vì bị nghi là giả kèm danh sách mã tin (mục tiêu bằng 0 `[Mục tiêu]`), cùng danh sách
   tin có trong kịch bản mà không có nhãn hoặc không được tiêm.

---

### User Story 5 — Bộ kịch bản S1–S4 có nhãn đủ và tập giữ riêng [GĐ1] (Ưu tiên story: Cao)

**Vai trò người dùng**: người gán nhãn (nội bộ, Vai E); người đánh giá (Vai C)

Đội có thêm S2 lũ sau bão Yagi ở Bắc Bộ 9/2024, S3 lũ miền Trung 10/2025, S4 ngập Hà Nội 9/2025, tạo theo quy trình tạo
kịch bản của dự án. Nhãn vàng có thêm mã hộ để F09 đo được lỗi gộp nhầm hai hộ cùng thôn. Mã hộ trong nhãn chưa nối với
sổ trạng thái hộ (issue #13 mục 6.1, chờ quyết). S1 là tập phát triển, S3 là tập hiệu chuẩn, S2 và S4 là tập giữ riêng:
được đóng băng và chỉ đo đúng một lần, sau lần chỉnh luật cuối cùng. S2 phải có tin sai cài sẵn và hai người gán nhãn độc
lập.

**Chất lượng nhãn đến ngày 24/12/2026**: nhãn của S1, S2, S3, S4 được gán với sự trợ giúp của AI và chưa có người thứ hai
rà. Chưa có hệ số đồng thuận Cohen's kappa cho kịch bản nào.

**Đã đổi so với bản 10/12/2026**: bản đó ghi S2 Thái Nguyên 10/2025, S3 Yagi 9/2024, S4 TP.HCM 9/2026 theo đề án D1. Ba
kịch bản có thật trong kho khác về sự kiện; không tài liệu nào trong kho ghi lý do đổi (`research.md` R9).

**Vì sao ưu tiên này**: số đo Chung kết chỉ có giá trị trên tập chưa dùng để chỉnh (issue #13 mục 8; hiến pháp
nguyên tắc XI: tập đóng băng không được dùng để chỉnh lời nhắc).

**Kiểm thử độc lập**: chạy bộ kiểm kịch bản và kiểm sổ đóng băng trên từng thư mục kịch bản, không cần hệ thống chạy.

**Kịch bản chấp nhận**:

1. **AC-F04-17** — **Given** nhãn vàng của S1 và S3, **When** kiểm, **Then** mỗi tin có mã hộ bên cạnh mã cụm trùng; hai
   tin của hai hộ khác nhau trong cùng một thôn mang hai mã hộ khác nhau; tin chung không gắn với hộ nào có mã hộ rỗng kèm
   ghi chú lý do. Luật "chỉ tự gộp khi trùng số **và** cùng hộ hoặc vị trí gần" (issue #13 mục 6.2) được kiểm trên bàn trực
   với một số điện thoại báo cho hai hộ. *(Vai A quyết ngày 31/12/2026: S2 và S4 đã đóng băng nên không thêm mã hộ, và không
   thêm tin mới vào S1, S3; giới hạn này phải nói cạnh con số.)*
2. **AC-F04-18** — **Given** S2 dùng làm tập giữ riêng, **When** đóng băng, **Then** S2 có tin sai có chủ đích
   (nhãn không ghi loại, Vai A chấp nhận giới hạn này ngày 31/12/2026), hai người gán nhãn độc lập với hệ số đồng thuận Cohen's kappa được
   ghi, băm của tệp tin và tệp nhãn được ghi vào sổ đóng băng trước lần đo chính thức duy nhất, lần đo đó chạy sau thay
   đổi luật cuối cùng, và bộ chấm từ chối chấm khi băm lệch với sổ. S4 cũng là tập giữ riêng và theo cùng cách đóng băng.
   *(Bản 10/12/2026 đòi ghi băm "trước khi ai chỉnh quy tắc hay lời nhắc". Điều đó không xảy ra: S2 và S4 đã đo thăm dò
   hai lần ngày 17/12/2026 và luật được chỉnh sau đó. Câu mới theo giao thức đánh giá Vai A duyệt ngày 24/12/2026,
   mục 2.1.)*
3. **AC-F04-19** — **Given** bốn kịch bản S1 Đông Đắk Lắk 11/2025, S2 Yagi Bắc Bộ 9/2024, S3 lũ miền Trung 10/2025, S4
   ngập Hà Nội 9/2025, **When** kiểm, **Then** tổng cộng 300–1.000 tin có nhãn `[Mục tiêu]`, mỗi kịch bản qua bộ kiểm với 0 lỗi và
   trình phát chạy hết từng kịch bản khi không có mạng.

---

### User Story 6 — Điều khiển buổi diễn tập: tạm dừng, tua, phiên mới [GĐ1] (Ưu tiên story: Trung bình)

**Vai trò người dùng**: người điều khiển demo và người điều phối diễn tập trên bàn (`quan_tri`); người chỉ huy
(`chi_huy`) tham gia diễn tập

Trong buổi diễn tập hay phần hỏi đáp, người điều khiển tạm dừng để giải thích một sự vụ, tua tới lúc cao điểm của
đêm lũ, rồi mở phiên diễn tập mới mà không phải khởi động lại máy chủ. Sau khi phát xong, đồng hồ hệ thống chạy tiếp
theo thời gian thực. Chỉ quản trị viên điều khiển được phát lại, và chỉ khi hệ thống đang ở chế độ diễn tập.

**Vì sao ưu tiên này**: mô tả F04 có "tạm dừng và tua"; bảng giai đoạn chỉ đòi "S1, 60–80 tin, 1x–600x" ở GĐ0 nên
phần điều khiển này thuộc GĐ1. Ở thí điểm, phát lại vào kho có dữ liệu thật sẽ làm nhiễu hàng đợi thật.

**Kiểm thử độc lập**: điều khiển trình phát qua lệnh trên một kịch bản nhỏ, đếm tin đã tiêm và đọc đồng hồ, nhật ký.

**Kịch bản chấp nhận**:

1. **AC-F04-20** — **Given** đang phát S1 ở 60x, **When** tạm dừng 5 phút rồi chạy tiếp, **Then** trong lúc dừng không
   tin nào được tiêm và đồng hồ kịch bản đứng yên; sau khi chạy tiếp, tin kế tiếp đến sau đúng khoảng cách còn lại;
   không tin nào bị tiêm hai lần hay bị bỏ.
2. **AC-F04-21** — **Given** đang phát hoặc đang tạm dừng ở 21:00 ngày 19/11/2025 giờ kịch bản, **When** tua tới 04:00
   ngày 20/11/2025, **Then** mọi tin có giờ trước 04:00 chưa được tiêm sẽ được tiêm ngay theo đúng thứ tự (không tin
   nào bị bỏ), đồng hồ kịch bản tới 04:00 rồi phát tiếp theo nhịp; yêu cầu tua lùi bị từ chối kèm hướng dẫn mở phiên
   diễn tập mới.
3. **AC-F04-22** — **Given** lượt phát vừa xong, tin cuối ở 05:20 ngày 21/11/2025 giờ kịch bản, **When** 10 phút thời
   gian thực trôi qua, **Then** đồng hồ hệ thống chỉ 05:30 cùng ngày: chạy tiếp 1x từ giờ kịch bản cuối, không đứng
   yên và không nhảy về giờ thật.
4. **AC-F04-23** — **Given** người gọi không có vai `chi_huy` hay `quan_tri` (Vai A chốt 16/12/2026), hoặc hệ thống không ở chế độ diễn tập (kho có dữ liệu
   không phải tổng hợp), **When** yêu cầu bắt đầu, tạm dừng, tua hay dừng phát lại, **Then** yêu cầu bị từ chối và
   nhật ký ghi lần từ chối kèm vai trò người gọi.
5. **AC-F04-24** — **Given** một phiên diễn tập đã phát xong, **When** quản trị viên mở phiên diễn tập mới, **Then**
   nhật ký phiên cũ được lưu trữ nguyên vẹn và vẫn kiểm chứng được, kho sự vụ trống, số thứ tự sự kiện gửi bàn trực
   không quay về 0 (bàn trực đang mở vẫn nhận tiếp) và bản ghi đầu của phiên mới ghi mã phiên cũ.
6. **AC-F04-25** — **Given** cổng tiếp nhận xử lý chậm hơn nhịp tin (ví dụ mô hình chạy trực tiếp mất 5 giây mỗi tin
   ở 600x), **When** phát, **Then** không tin nào bị bỏ hay đảo thứ tự, trạng thái phát lại hiển thị độ trễ lớn nhất
   so với lịch và bảng chỉ số ghi số tin trễ quá 1 giây `[Mục tiêu]`.

---

### Trường hợp biên (Edge Cases)

- Tin không dấu, teencode, giọng địa phương ("tui", "ghe", "giùm") hay tên huyện, tỉnh trước 1/7/2025: trình phát
  chuyển nguyên văn (AC-F04-06); chuẩn hóa thuộc F06, đổi tên đơn vị thuộc F08.
- Tin có số điện thoại tổng hợp 0900000xxx: cổng tiếp nhận che như số thật, `RawMessage` chỉ có khóa liên lạc
  (AC-F04-05). Số máy bàn hay số viết tách nhóm bị bỏ sót khi che là lỗi của cổng (F05, F06), không phải của trình
  phát; bộ kiểm kịch bản vẫn chặn mọi số ngoài dạng 0900000xxx trong tệp.
- Hai tin cùng độ lệch thời gian: thứ tự theo mã tin kịch bản, ổn định giữa các lần phát (AC-F04-02).
- Tệp kịch bản thiếu, một dòng hỏng, thiếu trường văn bản, mã tin trùng: từ chối nạp cả kịch bản và báo dòng lỗi;
  không phát nửa chừng. Độ lệch âm hay không phải số nguyên cũng bị từ chối.
- Tin vượt giới hạn độ dài hay rỗng: cổng từ chối, trình phát ghi lỗi tin đó và phát tiếp (AC-F04-08). Cổng xử lý
  tin quá dài thế nào để không mất tin là việc của F05.
- Cổng tiếp nhận chậm hơn nhịp (mô hình chạy trực tiếp, máy yếu): không bỏ, không đảo; độ trễ cộng dồn được báo
  (AC-F04-25). Ở GĐ0, demo dùng kết quả lưu sẵn hoặc bộ quy tắc nên nhịp giữ được.
- Bấm dừng khi một tin đang xử lý: tin đó xử lý xong, không tin nào bị tiêm hai lần (AC-F04-10).
- Phát có giới hạn số tin rồi muốn phát tiếp phần còn lại: GĐ0 không hỗ trợ (lượt mới bị từ chối vì kho đã dùng,
  AC-F04-11); GĐ1 dùng tạm dừng và chạy tiếp (AC-F04-20).
- Giám khảo nhắn một tin trực tiếp giữa lúc phát: tin trực tiếp nhận giờ của đồng hồ kịch bản; thời điểm trong nhật
  ký không lùi.
- Đội gửi tin thử qua form trước khi phát: lượt phát bị từ chối vì đồng hồ sẽ lùi (AC-F04-11); quy trình demo ghi
  "khởi động lại máy chủ, phát lại trước, tin trực tiếp sau".
- Máy chủ khởi động lại giữa buổi: kho bộ nhớ mất, coi như phiên mới (kho bền của F03 T017 thì phiên và giờ kịch bản
  còn nguyên, lượt phát dở không tự chạy tiếp); bàn trực phải tải lại để nhận lại luồng sự
  kiện (lỗi nối lại thuộc F12).
- Máy chủ bật chế độ ghi nhật ký ra tệp: khởi động lại không làm sạch nhật ký nên lượt phát vẫn bị từ chối
  (AC-F04-11); quy trình demo giữ chế độ mặc định không ghi tệp, lời từ chối nhắc điều này.
- Người chỉ huy duyệt điều động cho một sự vụ phát lại: thẻ nhiệm vụ và báo cáo nhanh sinh ra mang nhãn diễn tập
  (F15, F17); trình phát không tự duyệt hay gửi gì.
- Tốc độ trên 600x (tới 100.000x, dùng cho kiểm thử nhanh): được phép nhưng không cam kết độ lệch mỗi tin. Tốc độ
  ≤ 0 hoặc giới hạn số tin ≤ 0: lệnh điều khiển bị từ chối (lệnh dòng lệnh hiện nhận giới hạn 0 và không phát tin
  nào; GĐ1 thống nhất cách từ chối).
- Kịch bản có nhãn chưa rà hoặc đã dùng để chỉnh: bộ chấm vẫn chạy nhưng bảng chỉ số ghi rõ (AC-F04-12).
- Tọa độ nhãn hay tin ngoài địa bàn vận hành: trình phát không lọc; validator vị trí (F01, F08) hỏi lại; bộ kiểm
  kịch bản cảnh báo.
- Vùng ngập tổng hợp đặt quanh tâm xã tự tạo bằng chứng cho chính sự vụ (F10): bộ chấm không tính loại bằng chứng
  này là nguồn độc lập khi báo cáo chỉ số kiểm chứng (GĐ1, phối hợp F10, F24).
- Sự vụ phát lại có tin phản hồi người dân: tin nằm trong hộp thư đi nội bộ, mang kênh `replay`, không bao giờ gửi
  ra kênh thật (AC-F04-05).

## Yêu cầu (Requirements) *(bắt buộc)*

### Yêu cầu chức năng (Functional Requirements)

- **FR-001**: Hệ thống PHẢI đọc một kịch bản gồm tệp tin (mỗi dòng một tin), tệp nhãn vàng và tệp mô tả (giờ gốc,
  múi giờ, hạt giống, trạng thái rà nhãn, vai trò tập), và tiêm từng tin theo thứ tự độ lệch thời gian, hòa thì
  theo mã tin kịch bản (AC-F04-01, AC-F04-02)
- **FR-002**: Hệ thống PHẢI hỗ trợ tốc độ 1x–600x; ở 60x mỗi tin lệch ≤ 1 giây thời gian thực so với lịch
  `[Mục tiêu]` (AC-F04-01)
- **FR-003**: Trình phát PHẢI tiêm qua đúng cổng tiếp nhận mà các kênh khác dùng, với kênh `replay` và mã tin kịch
  bản làm tham chiếu nguồn; KHÔNG ĐƯỢC gọi thẳng một bước xử lý hay gán trạng thái sự vụ (AC-F04-05)
- **FR-004**: Trình phát KHÔNG ĐƯỢC sửa văn bản tin (dấu, teencode, tên đơn vị cũ) (AC-F04-06)
- **FR-005**: Trong lúc phát, đồng hồ hệ thống PHẢI là giờ kịch bản: giờ gốc cộng độ lệch của tin vừa tiêm; sau mỗi
  tin trình phát gọi phép kiểm theo thời gian I4 và I5 (AC-F04-07). Cập nhật 24/12/2026 (Claude, Minh chưa rà): khi
  phát theo tốc độ, giữa hai tin đồng hồ chạy theo lịch, không vượt giờ của tin chưa tiêm và không lùi, để thao tác của
  người giữa hai tin mang đúng giờ (`backend/tests/test_replay_clock.py`); phát hết ngay một lượt thì đồng hồ vẫn chỉ
  nhảy theo tin như trước
- **FR-006**: Một tin lỗi KHÔNG ĐƯỢC làm dừng lượt phát; lỗi được ghi kèm mã tin kịch bản, đếm trong trạng thái phát
  lại, và lệnh dòng lệnh trả mã khác 0 khi có lỗi (AC-F04-08)
- **FR-007**: Hai lượt phát cùng kịch bản trên hai kho mới PHẢI cho cùng chuỗi `RawMessage`, trừ mã tin và mã phiên;
  phần ngẫu nhiên (nếu có) chỉ lấy từ hạt giống của kịch bản (AC-F04-02)
- **FR-008**: Trình phát và mọi thứ nó cần (kịch bản, dữ liệu tham chiếu, bộ chấm) PHẢI chạy khi không có mạng
  (AC-F04-03, AC-F04-19)
- **FR-009**: KHÔNG ĐƯỢC có hai lượt phát cùng tiêm tin; yêu cầu phát khi đang phát hoặc khi lượt cũ chưa ngừng hẳn bị
  từ chối; lệnh dừng chỉ báo "đã dừng" khi lượt đã ngừng hẳn (AC-F04-09, AC-F04-10)
- **FR-010**: Hệ thống PHẢI từ chối bắt đầu phát khi kho đã có tin của lượt phát trước hoặc khi giờ gốc của kịch bản
  sớm hơn thời điểm bản ghi nhật ký mới nhất; lời từ chối bằng tiếng Việt, kho và nhật ký không đổi (AC-F04-11)
- **FR-011**: Mọi bảng chỉ số PHẢI ghi tên kịch bản, vai trò tập (phát triển, hiệu chuẩn, giữ riêng), trạng thái rà
  nhãn và câu cảnh báo khi là tập phát triển hoặc nhãn chưa rà; thiếu vai trò thì coi là tập phát triển (AC-F04-12)
- **FR-012**: Mỗi kịch bản PHẢI qua bộ kiểm kịch bản (định dạng, chỉ dữ liệu cá nhân tổng hợp, một nhãn mỗi tin,
  phân bố) trong kiểm thử tự động và ở mỗi lần tích hợp (AC-F04-13, AC-F04-19)
- **FR-013**: Lượt phát hết S1 PHẢI được kiểm tự động rằng không có lần hệ thống hạ P1 mà không có bản ghi đổi mức
  của người (AC-F04-14)
- **FR-014**: (GĐ1) Bộ chấm PHẢI sinh bảng chỉ số máy đọc được gồm F1 từng trường trích xuất (nhóm dễ tổn thương,
  hiểm họa, số người, xu hướng nước, người báo là nạn nhân, xã mới), precision và recall gộp trùng theo cặp, recall
  và precision P1 theo tin và theo sự vụ, tỷ lệ phân loại thiếu P1 (AC-F04-04)
- **FR-015**: (GĐ1) Bộ chấm PHẢI chấm mức ưu tiên tại thời điểm tin đến bằng ảnh chụp mức của sự vụ sau từng tin, và
  ghi kèm số theo trạng thái cuối để so (AC-F04-15)
- **FR-016**: (GĐ1) Bộ chấm PHẢI báo số ca thật bị hạ mức vì bị nghi là giả kèm mã tin, và liệt kê tin thiếu nhãn
  hay không được tiêm (AC-F04-16)
- **FR-017**: (GĐ1) Nhãn vàng của S1 và S3 PHẢI có mã hộ cạnh mã cụm trùng và mức khẩn thật, và PHẢI có ca hai hộ
  cùng thôn; ca một số điện thoại báo cho nhiều hộ PHẢI có kiểm thử ở bàn trực (AC-F04-17)
- **FR-018**: (GĐ1) Tập giữ riêng S2 PHẢI có tin sai có chủ đích và hai người gán nhãn độc lập có kappa. Băm của S2 và S4
  PHẢI có trong sổ đóng băng trước lần đo chính thức duy nhất; bộ chấm và lệnh phát lại PHẢI từ chối khi băm lệch hoặc khi
  tập giữ riêng chưa có trong sổ (AC-F04-18). Màn Diễn tập (`/api/replay`, `/api/replay/start`) không liệt kê và không
  phát tập giữ riêng, vì xem tin trước lần đo là hỏng tập đó
- **FR-019**: (GĐ1) Bộ kịch bản S1–S4 PHẢI có tổng 300–1.000 tin có nhãn `[Mục tiêu]` (AC-F04-19)
- **FR-020**: (GĐ1) Trình phát PHẢI tạm dừng và chạy tiếp được mà không tiêm trùng hay bỏ tin (AC-F04-20)
- **FR-021**: (GĐ1) Trình phát PHẢI tua tới một mốc giờ kịch bản bằng cách tiêm ngay mọi tin trước mốc theo thứ tự;
  KHÔNG ĐƯỢC bỏ tin; tua lùi bị từ chối (AC-F04-21)
- **FR-022**: (GĐ1) Sau khi phát xong, đồng hồ hệ thống PHẢI chạy tiếp 1x từ giờ kịch bản cuối (AC-F04-22); dừng sớm cũng vậy, từ giờ
  lúc dừng (24/12/2026, Claude, Minh chưa rà)
- **FR-023**: (GĐ1) Lệnh điều khiển phát lại PHẢI đòi vai `chi_huy` hoặc `quan_tri` và chế độ diễn tập; lần từ chối được ghi nhật
  ký (AC-F04-23)
- **FR-024**: (GĐ1) Hệ thống PHẢI mở được phiên diễn tập mới: lưu trữ nhật ký cũ còn kiểm chứng được, kho trống, số
  thứ tự sự kiện không quay về 0 (AC-F04-24)
- **FR-025**: (GĐ1) Trạng thái phát lại PHẢI có độ trễ lớn nhất so với lịch và số tin trễ quá 1 giây `[Mục tiêu]`
  (AC-F04-25)
- **FR-026**: Mọi kịch bản KHÔNG ĐƯỢC chứa dữ liệu cá nhân thật: số điện thoại chỉ dạng 0900000xxx, email chỉ miền ví
  dụ, tên người chỉ là cách gọi kèm chữ cái đầu, tọa độ là tâm xã cộng nhiễu (AC-F04-13, AC-F04-18)

### Thực thể chính (Key Entities)

- **Kịch bản phát lại**: một thư mục gồm tệp tin, tệp nhãn vàng, tệp mô tả và bảng dữ liệu (datasheet). Tệp mô tả
  có mã kịch bản, giờ gốc, múi giờ, hạt giống, danh sách xã, trạng thái rà nhãn và (mới) vai trò tập.
- **Tin kịch bản**: mã tin kịch bản, độ lệch thời gian (giây, ≥ 0), kênh gốc mô phỏng, loại người gửi, văn bản, tệp
  đính kèm giữ chỗ. Khi tiêm thành `RawMessage` với kênh `replay` và tham chiếu nguồn là mã tin kịch bản.
- **Nhãn vàng**: theo mã tin; mã cụm trùng (mã sự vụ vàng), mức khẩn thật P1/P2/P3, nhóm dễ tổn thương, hiểm họa, số
  người, xu hướng nước, người báo là nạn nhân, tên đơn vị cũ và mới, mã xã mới, tọa độ, cờ tin sai hay lỗi thời,
  thẻ đặc điểm; (mới, GĐ1) mã hộ.
- **Lượt phát lại (phiên)**: kịch bản, tốc độ, giới hạn số tin, số tin đã tiêm, giờ kịch bản hiện tại, lỗi; (GĐ1)
  mã phiên, trạng thái tạm dừng, độ trễ lớn nhất.
- **Bảng chỉ số**: kết quả của bộ chấm, chỉ chứa mã tin kịch bản và số; kèm vai trò tập và trạng thái rà nhãn.
- **Sổ đóng băng** (GĐ1): băm của tệp tin và tệp nhãn của mỗi tập giữ riêng, ghi trước khi chỉnh.

## Hợp đồng dữ liệu vào/ra

| Hướng | Hợp đồng | Trường dùng tới | Validator ngữ nghĩa cần có |
|---|---|---|---|
| Vào | Tin kịch bản (mới) — một dòng của tệp tin | mã tin, độ lệch, kênh gốc mô phỏng, loại người gửi (`SenderKind`), văn bản, tệp đính kèm | Mã tin duy nhất; độ lệch là số nguyên ≥ 0; văn bản khác rỗng; loại người gửi thuộc tập đã định; số điện thoại chỉ dạng 0900000xxx |
| Vào | Nhãn vàng (mới) — một dòng của tệp nhãn | mã tin, mã cụm trùng, mức khẩn, nhóm dễ tổn thương, hiểm họa, số người, xu hướng nước, xã mới, tọa độ, cờ tin sai; GĐ1: mã hộ | Mỗi tin đúng một nhãn; giá trị thuộc các tập đã định của miền; tin trùng trỏ tới tin có cùng mã cụm; nhãn P1 phải có hiểm họa tính mạng |
| Vào | Tệp mô tả kịch bản (mới) | giờ gốc có múi giờ, hạt giống, trạng thái rà nhãn, vai trò tập, số tin mục tiêu | Giờ gốc phải có múi giờ; vai trò tập thiếu thì coi là phát triển |
| Ra | `RawMessage` | kênh = `replay` (`Channel`), giờ nhận, văn bản (đã che số ở cổng), loại người gửi, khóa liên lạc, tham chiếu nguồn = mã tin kịch bản | Do cổng tiếp nhận kiểm (F01, F05): giờ nhận có múi giờ, văn bản 1–4000 ký tự, không có số thô |
| Ra | `DecisionLogEntry` | bản ghi nhận tin (kênh, mã tin kịch bản, số chỗ đã che); GĐ1: bản ghi bắt đầu, dừng, tua, phiên mới, từ chối | Thời điểm không lùi trong một phiên; không chứa văn bản tin gốc hay số điện thoại |
| Ra | Bảng chỉ số (mới) | kịch bản, vai trò tập, trạng thái rà nhãn, cách chấm, các chỉ số, danh sách mã tin lỗi hay bị bỏ sót | Chỉ chứa mã tin kịch bản và số; tỷ lệ nằm trong [0, 1]; kịch bản giữ riêng có băm khớp sổ |
| Đọc | `Incident`, `TriageDecision`, `ExtractedRequest` | mức, cờ từ chối tự quyết, các trường đã trích, nguồn kết quả | Chỉ đọc để chấm; bộ chấm không ghi gì vào kho |

## Trạng thái nghiệp vụ chạm tới

Trình phát không tự đổi trạng thái sự vụ. Mỗi tin nó tiêm khởi đầu luồng của cổng tiếp nhận (F05) và đồ thị xử lý
(F03); mọi chuyển trạng thái đi qua hàm chuyển trung tâm của máy trạng thái (F01).

| Từ | Sang | Tác nhân được phép | Ghi chú |
|---|---|---|---|
| (tin mới) | `RECEIVED` rồi theo luồng `NORMALISED` → `CLUSTERED` → `UNCONFIRMED` → `TRIAGED`, hoặc `NEED_INFO`, `REVIEW` | hệ thống: cổng tiếp nhận và đồ thị xử lý, khi trình phát tiêm tin | Trình phát chỉ gọi cổng; không gọi thẳng bước nào (AG5) |
| `TRIAGED` | `STALE` | hệ thống, qua phép kiểm I5 trình phát gọi sau mỗi tin | Sự vụ chỉ do người thân báo, quá hạn theo đồng hồ kịch bản |
| (không đổi trạng thái) | cảnh báo P1 quá hạn | hệ thống, qua phép kiểm I4 sau mỗi tin | Một bản ghi cảnh báo cho mỗi sự vụ |

## Bất biến liên quan

| Mã | Tính năng giữ bất biến thế nào | Kịch bản chứng minh |
|---|---|---|
| AG6 | Chỉ dữ liệu tổng hợp trong kịch bản; số điện thoại 0900000xxx vẫn được cổng che như số thật nên không số nào đi ra ngoài; bộ kiểm kịch bản chặn số và email có dáng thật | AC-F04-05, AC-F04-13, AC-F04-18 |
| AG7 | Phát hết S1 khi không có mạng; kết quả mang nhãn nguồn `rules`, `cached` hoặc `live` do các bước sau gắn; bộ chấm đếm theo nguồn | AC-F04-03, AC-F04-19 |
| AG5 | Tiêm qua cổng tiếp nhận, không gọi thẳng bước xử lý, không gán trạng thái | AC-F04-05 |
| AG8 | Bảng chỉ số tự ghi vai trò tập và trạng thái rà nhãn; ngưỡng gắn `[Mục tiêu]` | AC-F04-12, AC-F04-16 |
| AG4, I3 | Lượt phát S1 là thanh kiểm: không có lần hệ thống hạ P1 | AC-F04-14 |
| I4, I5 | Phép kiểm theo thời gian chạy sau mỗi tin theo đồng hồ kịch bản | AC-F04-07 |
| I7 | Mỗi tin tiêm có đúng một bản ghi nhận tin; thời điểm nhật ký không lùi; phiên mới giữ nhật ký cũ kiểm chứng được | AC-F04-05, AC-F04-11, AC-F04-24 |

## Vai trò của LLM

Tính năng không dùng LLM.

- Trình phát và bộ chấm là mã tất định; không có bước nào nhờ mô hình đếm, chấm hay so nhãn.
- Khi các bước sau (F07) dùng mô hình, trình phát chỉ chuyển tin; lượt phát với mô hình cục bộ cũng là cách làm nóng
  bộ đệm kết quả cho demo không mạng. Bộ chấm đếm số tin theo nguồn kết quả (`rules`, `cached`, `live`).
- Khi mô hình chậm hay hỏng, trình phát không bỏ tin và không đảo thứ tự (AC-F04-25); xử lý lỗi mô hình thuộc F03, F07.

## Hành động có hậu quả và người phê duyệt

Trình phát không sinh tác dụng phụ ra ngoài hệ thống: không gửi tin, không giao đội, không xuất báo cáo. Nó đưa tin
tổng hợp vào kho, nên ở thí điểm phải được giới hạn như một thao tác quản trị.

| Hành động | Vai trò phê duyệt | Điểm dừng chờ duyệt | Mã luật chính sách | Bản ghi nhật ký |
|---|---|---|---|---|
| Bắt đầu, dừng lượt phát lại | GĐ0: người điều khiển demo trên máy chủ chỉ nghe ở máy cục bộ, chưa kiểm vai; GĐ1: `quan_tri` (F26) | trước khi lượt bắt đầu; bị từ chối khi kho đã dùng hoặc đồng hồ sẽ lùi | Không có (không phải tác dụng phụ ra ngoài) | GĐ0: bản ghi nhận tin cho từng tin; GĐ1: bản ghi bắt đầu, dừng và từ chối (mới) |
| Tạm dừng, chạy tiếp, tua (GĐ1) | `quan_tri` | trước khi lệnh có hiệu lực | Không có | bản ghi tạm dừng, chạy tiếp, tua (mới) |
| Mở phiên diễn tập mới (GĐ1) | `quan_tri` | xác nhận hai bước trên màn Diễn tập | Không có | bản ghi đóng phiên cũ (băm đầu chuỗi) và mở phiên mới |
| Tin phản hồi người dân sinh ra từ sự vụ phát lại | Không ai: không gửi ra ngoài | tin dừng ở hộp thư đi nội bộ, mang kênh `replay` | POL-002 (mẫu tin) vẫn áp dụng như mọi tin | bản ghi tin đi như hiện nay |

## Hành vi theo chế độ vận hành

| Chế độ | Hành vi | Nhãn hiển thị |
|---|---|---|
| ONLINE | Phát như thường. Nếu bước trích xuất gọi mô hình đám mây, văn bản tổng hợp vẫn qua che số và POL-003; bước vị trí có thể gọi dịch vụ địa chỉ trực tuyến (đang làm ở nhánh khác, ghi ở mục Hiện trạng) cho từng tin phát lại, tốn hạn mức và gửi địa chỉ tổng hợp ra ngoài, nên buổi demo và lượt đo chạy ở OFFLINE; độ lệch nhịp có thể lớn hơn vì gọi mạng và được báo ở trạng thái (GĐ1) | `live` hoặc `cached` cho kết quả mô hình; nhãn chế độ `ONLINE` |
| DEGRADED | Phát như thường; các bước nặng tắt theo thứ tự định sẵn (F19); trình phát không đổi nhịp, không bỏ tin | `cached` hoặc `rules`; nhãn chế độ `DEGRADED` |
| OFFLINE | Phát hết S1 không lỗi khi không có mạng; kết quả lấy từ bộ đệm hoặc bộ quy tắc; bộ chấm chạy cục bộ | `cached` hoặc `rules`; nhãn chế độ `OFFLINE` luôn hiển thị |

## Dữ liệu cá nhân

| Trường | Là dữ liệu cá nhân? | Nơi lưu | Ai được xem | Có đi ra ngoài hệ thống? |
|---|---|---|---|---|
| Văn bản tin kịch bản | Không: tổng hợp, tên người chỉ là cách gọi kèm chữ cái đầu ("chị H.") | tệp kịch bản trong kho mã | cả đội; BTC khi kiểm mã | Có: kho mã nộp cho BTC, dữ liệu theo CC BY 4.0 |
| Số điện thoại tổng hợp trong tin | Có dáng dữ liệu cá nhân, xử lý như thật | tệp kịch bản; sau cổng chỉ nằm ở kho dữ liệu cá nhân, tham chiếu bằng khóa liên lạc | bàn trực, đội được giao | Không (sau cổng) |
| Tọa độ trong nhãn vàng | Không: tâm xã cũ cộng nhiễu ≤ 1,5 km | tệp nhãn | cả đội | Có, cùng kho mã |
| Mã hộ trong nhãn (GĐ1) | Không: mã tổng hợp | tệp nhãn | cả đội | Có, cùng kho mã |
| Bảng chỉ số | Không: chỉ mã tin kịch bản và số | tệp kết quả của lần chạy | cả đội; slide, báo cáo | Có, khi trích vào báo cáo |
| Tin thật của người dân | Có | Không bao giờ nằm trong kịch bản; dữ liệu thật sau này (nếu có) không đặt trong kho mã | — | Không |

## Tiêu chí thành công (Success Criteria) *(bắt buộc)*

### Kết quả đo được (Measurable Outcomes)

- **SC-001**: 100% tin của S1 được tiêm đúng thứ tự, mỗi tin lệch ≤ 1 giây thời gian thực ở 60x trên laptop demo
  [Mục tiêu]
- **SC-002**: 3 lượt phát S1 liên tiếp khi rút mạng, mỗi lượt 0 lỗi tiêm và chuỗi tin giống hệt nhau trừ mã tin
  [Mục tiêu]
- **SC-003**: 0 lần có hai lượt phát cùng tiêm tin và 0 lần thời điểm nhật ký đi lùi trong buổi demo và trong bộ
  kiểm thử [Mục tiêu]
- **SC-004**: 100% bảng chỉ số in ra có vai trò tập và trạng thái rà nhãn; 0 con số từ S1 trên slide thiếu dòng "tập
  phát triển, nhãn chưa rà" [Mục tiêu]
- **SC-005**: 0 lần hệ thống tự hạ P1 trong một lượt phát S1, sau khi lỗi xếp lại được sửa [Mục tiêu]
- **SC-006**: (GĐ1) bộ chấm cho đúng đáp án đã biết trên 100% chỉ số của kịch bản kiểm thử dựng tay; chấm S1 xong
  ≤ 60 giây trên laptop demo [Mục tiêu]
- **SC-007**: (GĐ1) S1–S4 có tổng 300–1.000 tin có nhãn (đếm ngày 24/12/2026: 414 tin), S2 có kappa được công bố (chưa có)
  và băm trong sổ đóng băng trước lần đo chính thức duy nhất [Mục tiêu]
- **SC-008**: 0 số điện thoại hay email có dáng thật trong mọi kịch bản, theo bộ kiểm kịch bản [Mục tiêu]

## Phụ thuộc

- F01 — Lõi miền: hợp đồng `RawMessage`, kênh `replay`, máy trạng thái, phép kiểm I4 và I5 (bắt buộc).
- F05 — Cổng tiếp nhận đa kênh: che số, khóa liên lạc, khóa idempotency, mã phiếu (bắt buộc). Spec F05 đang làm,
  chưa lên kho chung; F04 dùng cổng hiện có và không đặc tả lại cổng.
- F16 — Phản hồi người dân (đang làm): tin phản hồi của sự vụ phát lại mang kênh `replay` nên không bao giờ đi ra
  kênh thật khi F16 nối kênh (AC-F04-05).
- F03 — Đồ thị xử lý (PR #7): nhận tin từ cổng; tác vụ định kỳ gọi I4, I5 khi không phát lại.
- F02 — Nhật ký quyết định: thời điểm không lùi trong một lần phát (tiêu chí số 11 của F02); kiểm toán bất biến
  trên nhật ký sau phát S1 ở GĐ1 (tiêu chí số 16 của F02), bộ chấm dùng lại khi có.
- F11 — Xếp ưu tiên: sửa lỗi xếp lại tự hạ P1; AC-F04-14 là thanh hồi quy trên S1.
- F24 — Bộ khung đánh giá: dùng bộ chấm và tập giữ riêng S2, S4; giữ giao thức đánh giá và sổ đóng băng (F04 chỉ đọc sổ);
  TTO, baseline người, pass^5 thuộc F24.
- F26 — Xác thực và phân quyền (PR #11): vai `chi_huy` hoặc `quan_tri` cho lệnh điều khiển phát lại (AC-F04-23).
- F12 — Bàn trực: màn Diễn tập, nối lại luồng sự kiện sau khi máy chủ khởi động lại.
- F15 — Thẻ nhiệm vụ cho đội (PR #8): thẻ sinh từ sự vụ phát lại phải mang nhãn diễn tập; F04 không gửi thẻ, việc
  gửi vẫn chờ người chỉ huy duyệt.
- F17 — Báo cáo nhanh và bản xuất cảnh báo chuẩn (PR #9): báo cáo lập trong lúc phát lại phải ghi nguồn là kịch
  bản tổng hợp và mang trạng thái diễn tập, không phải tình hình thật.
- F19 — Chế độ vận hành (PR #10): nhãn chế độ; thứ tự xuống cấp.
- F07 — Trích xuất có bộ đệm: lượt phát với mô hình cục bộ làm nóng bộ đệm.
- F09, F10 — Gộp trùng và kiểm chứng: mã hộ trong nhãn (GĐ1) đo lỗi gộp nhầm hai hộ cùng thôn và lỗi gộp theo một
  số điện thoại báo cho nhiều hộ (F09). Đếm nguồn độc lập theo người quan sát gốc (F10) cần thêm một trường nhãn
  "người quan sát gốc"; mã hộ không đủ. F10 đặt yêu cầu cho trường này, F04 thêm vào định dạng nhãn khi F10 chốt
  (GĐ1, câu hỏi mở số 8).
- Spec do người khác giữ (chỉ tham chiếu, không đặc tả lại ở đây; theo #2): F03 — PR #7 (nhánh `spec/F03-supervisor-graph`); F15 — PR #8 (nhánh `spec/F15-team-task-cards`); F17 — PR #9 (nhánh `spec/F17-sitrep-cap-export`); F19 — PR #10 (nhánh `spec/F19-operating-modes`); F26 — PR #11 (nhánh `spec/F26-auth-rbac`); F05, F16 — spec do Tiến làm, chưa có trên GitHub.

## Ngoài phạm vi

- Sửa các lỗi an toàn của lõi: xếp lại tự hạ P1 (F11), sự vụ kẹt sau `ESCALATED` (F01, F13), hai P2 chiếm chỗ một P1
  khi thiếu đội (F14). F04 chỉ cung cấp lượt phát S1 làm thanh kiểm.
- Kênh thật và gửi tin thật cho người dân (F05, F16); luật chính sách mới (F18).
- TTO, baseline người, pass^5, khoảng tin cậy bootstrap, phân tích điểm hỏng đầu tiên (F24).
- Diễn tập trên bàn có chấm điểm và bản sao số cấp xã (F35, GĐ2+).
- Giọng nói và ảnh trong kịch bản (F20, F21).
- Tác vụ định kỳ gọi I4, I5 khi không phát lại (F03).
- Nền bản đồ, gom cụm sự vụ chồng nhau, khóa khung nhìn (F12).
- Thay vùng ngập tổng hợp bằng lớp ngập thật và đa giác xã (F10, F22).
- Gợi ý địa chỉ và vị trí ứng viên trực tuyến cho bước vị trí: việc đang làm ở nhánh khác (ghi ở mục Hiện trạng);
  F04 không làm lại phần đó, kịch bản vẫn chạy bằng bộ giải địa chỉ cục bộ khi không có mạng.
- Sửa quy trình tạo kịch bản của dự án; F04 dùng quy trình đó như hiện có.

## Giả định (Assumptions)

- Demo 12/12 chạy theo thứ tự: khởi động lại máy chủ, phát S1 trước, tin trực tiếp của giám khảo sau; trưởng nhóm
  xác nhận (câu hỏi mở số 1).
- GĐ0 dùng kho trong bộ nhớ; khởi động lại máy chủ là cách duy nhất để có phiên sạch cho tới khi có AC-F04-24.
- 60x là tốc độ đo của AC-F04-01 (báo cáo mục 10.1). Tốc độ trình diễn chưa chốt: khung demo ở dàn ý báo cáo mục
  10.1 dài 2 phút (1:50–3:50), trong khi tin đầu của S1 ở phút 26 giờ kịch bản; ở 60x, 2 phút chỉ có 3 tin vào bàn
  trực, ở 600x có khoảng 57 tin (đếm từ tệp tin S1 ngày 10/12/2026). Màn Diễn tập đã có nút 60x, 600x, 2000x và mặc
  định 600x. Độ lệch ≤ 1 giây chỉ cam kết ở 60x (câu hỏi mở số 2).
- S1 là tập phát triển: đã dùng để chỉnh quy tắc, nhãn do mô hình đề xuất, chưa có người rà (`datasheet.md` mục 8 và
  9; khai báo AI). Số trên S1 không được trình bày như kết quả.
- Bản 10/12/2026 giả định S2 là Thái Nguyên 10/2025 theo đề án D1, cộng các mẫu tin sai có chủ đích theo issue #13 mục
  6.2; S3, S4 theo đề án. Kịch bản tạo ngày 17/12/2026 khác: S2 Yagi Bắc Bộ 9/2024, S3 lũ miền Trung 10/2025, S4 ngập Hà
  Nội 9/2025. Đề án D1 chưa sửa theo.
- Spec F05 (cổng tiếp nhận) đang làm, chưa có trên kho chung; cổng hiện có trong mã là điểm tiêm duy nhất.
- Người cụ thể cho từng vai do trưởng nhóm phân; tasks chỉ ghi vai.

### Câu hỏi mở cho trưởng nhóm (Vai A)

Mỗi câu có giá trị mặc định để đội làm tiếp nếu chưa có trả lời.

1. Thứ tự demo 12/12: khởi động lại máy chủ, phát S1 trước, tin trực tiếp của giám khảo sau, không gửi tin thử qua
   form trước khi phát (AC-F04-11 sẽ từ chối vì đồng hồ lùi). Mặc định: đồng ý, ghi vào quy trình demo ở
   `quickstart.md`.
2. Tốc độ trình diễn trên sân khấu: 60x gần như không có tin trong 2 phút. Mặc định: phát ở 600x (khoảng 57 tin
   trong 2 phút, S1 hết sau khoảng 3,5 phút); đo và báo độ trễ ở 600x trên laptop demo (T051); AC-F04-01 vẫn đo ở 60x.
3. Tin phát lại mang kênh "Phát lại" thay vì Zalo, SMS, tổng đài (T010), làm đổi lời dẫn kịch bản demo 8 bước (#1).
   Mặc định: hiển thị "Phát lại (mô phỏng Zalo…)", giữ kênh gốc trong tệp kịch bản.
4. Tập giữ riêng S2: ai là người gán nhãn thứ hai độc lập và ngày đóng băng. **Trả lời một phần ngày 24/12/2026**: S2 và S4
   đã đóng băng, chỉ đo đúng một lần sau lần chỉnh luật cuối; người gán nhãn thứ hai chưa có (T032). Mặc định của bản 10/12
   (thống nhất với F24 khi tích hợp ngày 10/12): Vai E sinh và gán lần một, Vai D gán lần hai (không chỉnh quy tắc), Vai A giải bất đồng; đóng băng trong tuần 20–26/12, trước mọi lần chỉnh quy tắc
   cho Chung kết.
5. Tạm dừng, tua, đồng hồ chạy tiếp sau khi phát xong và cờ làm nóng bộ đệm (đang khai mà không dùng) dời sang GĐ1.
   Mặc định: GĐ1; bảng giai đoạn chỉ đòi S1, 60–80 tin, 1x–600x ở GĐ0.
6. Chỉ vai `quan_tri` được điều khiển phát lại và chỉ ở chế độ diễn tập (AC-F04-23, cần F26). Mặc định: có, làm ở
   GĐ1; GĐ0 máy chủ chỉ nghe ở máy cục bộ.
7. Tổng cỡ bộ S1–S4 cho Chung kết (đề án ghi 300–1.000 tin). **Đã rõ**: 77 + 109 + 120 + 108 = 414 tin (đếm 24/12/2026). Mặc định: khoảng 300 tin (S2–S4 mỗi kịch bản khoảng 75
   tin) `[Mục tiêu]`.
8. Trường nhãn "người quan sát gốc" cho F10 (đếm nguồn độc lập theo gốc, issue #13 mục 6.2). Mặc định: F10 chốt định
   nghĩa trong GĐ1, F04 thêm trường vào nhãn S2–S4 khi sinh. *Hiện trạng 24/12/2026*: bộ kiểm nhận hai trường tùy chọn
   `observer_id` và `source_kind`, nhưng chưa kịch bản nào có; S2, S4 đã đóng băng nên không thêm được nữa.
9. Thanh kiểm AC-F04-14 (hệ thống không tự hạ P1 trên S1) chạy với xfail strict cho tới khi F11 sửa lỗi xếp lại.
   Mặc định: đồng ý; khi F11 sửa xong, xfail tự báo và được gỡ.

## Hiện trạng (đối chiếu mã ngày 10/12/2026, commit f79e2cc)

Đối chiếu bằng cách đọc mã và kiểm thử ở `backend/` và `data/` (giống commit f79e2cc), cộng một lần chạy
`python data/tools/check_scenario.py data/scenarios/S1-dong-dak-lak-2025-11` (ĐẠT, 0 lỗi). Không chạy bộ kiểm thử
(máy thiếu bộ nhớ). Các con số độ lệch và độ tất định của phiên đối chiếu độc lập ngày 10/12/2026 chỉ dùng làm gợi
ý, không làm bằng chứng.
Gợi ý địa chỉ trực tuyến cho bước vị trí: đang làm — nhánh feat/goong-geo; không đối chiếu ở đây và F04 không phụ
thuộc vào nhánh đó. Khi nhánh đó được gộp, lượt phát ở ONLINE sẽ gọi dịch vụ địa chỉ trực tuyến cho từng tin (tốn
hạn mức), nên demo và lượt đo chạy OFFLINE (mục Hành vi theo chế độ vận hành).

| AC-ID | Trạng thái | Bằng chứng (tệp:dòng, tên kiểm thử) | Việc còn lại |
|---|---|---|---|
| AC-F04-01 | Đạt | `backend/tests/test_replay_runner.py::test_s1_order_and_schedule_at_60x_virtual_clock` (77 tin đúng thứ tự, chờ đúng độ lệch / 60 trên đồng hồ ảo); `backend/tests/test_replay_runner.py::test_injection_lateness_under_one_second` (thời gian thực, `max_lag_s` ≤ 1 giây) (đối chiếu 18/12/2026, Claude, Minh chưa rà) | — |
| AC-F04-02 | Đạt | `backend/tests/test_replay_runner.py::test_two_runs_yield_identical_raw_messages` (đối chiếu 18/12/2026, Claude, Minh chưa rà) | — |
| AC-F04-03 | Đạt | `backend/tests/test_replay_runner.py::test_s1_replays_with_network_blocked` (0 lần thử kết nối ra ngoài máy) (đối chiếu 18/12/2026, Claude, Minh chưa rà) | — |
| AC-F04-04 | Đạt | `backend/tests/test_replay_eval.py::test_report_has_per_field_f1_and_p1_undertriage`; `backend/tests/test_replay_eval.py::test_field_f1_known_answers_on_eight_messages` (sáu trường, tỷ lệ phân loại thiếu P1); `backend/tests/test_replay.py::test_replay_and_evaluate_small_scenario` (đối chiếu 24/12/2026, Claude, Minh chưa rà) | — |
| AC-F04-05 | Đạt | `backend/tests/test_replay_runner.py::test_injected_messages_use_replay_channel_and_gate` (kênh `replay`, kênh gốc ở `origin_channel`, tin phản hồi cũng mang `replay`); `backend/tests/test_replay_runner.py::test_injected_messages_pass_the_intake_gate`; `backend/src/cuunan/comms/delivery.py` không giao tin kênh `replay` (đối chiếu 18/12/2026, Claude, Minh chưa rà) | — |
| AC-F04-06 | Đạt | `backend/tests/test_replay_runner.py::test_field_text_is_injected_verbatim` (đối chiếu 18/12/2026, Claude, Minh chưa rà) | — |
| AC-F04-07 | Đạt | `backend/tests/test_replay_runner.py::test_s1_order_and_schedule_at_60x_virtual_clock` (giờ nhận từng tin bằng giờ gốc cộng độ lệch); `backend/tests/test_replay.py::test_replay_and_evaluate_small_scenario` (đồng hồ 18:40) (đối chiếu 18/12/2026, Claude, Minh chưa rà) | — |
| AC-F04-08 | Đạt | `backend/tests/test_replay_runner.py::test_bad_message_is_logged_and_run_continues` (đối chiếu 18/12/2026, Claude, Minh chưa rà) | — |
| AC-F04-09 | Đạt | `backend/tests/test_api.py::test_second_replay_start_is_a_conflict` (409); `backend/src/cuunan/replay/runner.py:49-51`; `backend/src/cuunan/api/main.py:278-285` | — |
| AC-F04-10 | Đạt | `backend/tests/test_replay_runner.py::test_stop_then_start_never_runs_two_threads`; `backend/tests/test_replay_runner.py::test_stop_answers_stopping_through_the_api` (cờ dừng riêng cho từng lượt, không bao giờ hai luồng) (đối chiếu 24/12/2026, Claude, Minh chưa rà) | — |
| AC-F04-11 | Đạt | Phần máy chủ xong: `backend/tests/test_replay_runner.py::test_start_refused_on_used_store_or_backward_clock` (từ chối khi kho đã có lượt cũ hoặc giờ gốc sớm hơn bản ghi mới nhất), `backend/tests/test_replay_runner.py::test_stop_answers_stopping_through_the_api` (lệnh dừng báo chưa dừng xong), `backend/tests/test_replay_runner.py::test_a_desk_left_idle_after_the_reset_can_still_start_the_replay` (25/12: để trống 30 giây sau khi làm mới từng bị 409); trên màn hình: ca "phat lan hai bi tu choi, lam moi thi phat lai duoc" `web/e2e/dien-tap.spec.ts` (02/01/2027, Claude, Minh chưa rà) | — |
| AC-F04-12 | Đạt | `backend/tests/test_replay.py::test_report_states_dataset_role_and_label_review`; `backend/tests/test_replay.py::test_report_without_declared_role_counts_as_development_set`; `backend/src/cuunan/replay/evaluate.py` `dataset_header` (đối chiếu 24/12/2026, Claude, Minh chưa rà) | — |
| AC-F04-13 | Đạt | `backend/tests/test_scenario_files.py::test_s1_passes_scenario_checker`; `.github/workflows/ci.yml` có bước chạy bộ kiểm cho mọi thư mục trong `data/scenarios/` (đối chiếu 24/12/2026, Claude, Minh chưa rà) | — |
| AC-F04-14 | Đạt | `backend/tests/test_replay.py::test_s1_replay_has_no_system_p1_downgrade` (đối chiếu 18/12/2026) | T017 |
| AC-F04-15 | Đạt | `backend/tests/test_replay_eval.py::test_scoring_uses_priority_at_arrival`; `backend/src/cuunan/replay/runner.py` `Arrival`, `_snapshot` | T022, T025 |
| AC-F04-16 | Đạt | `backend/tests/test_replay_eval.py::test_report_counts_true_cases_downgraded_as_suspected_false`; `backend/src/cuunan/replay/evaluate.py` `downgraded_as_suspect` | T023, T026 |
| AC-F04-17 | Đạt | `backend/tests/test_scenario_files.py::test_labels_have_household_id` (mọi nhãn S1 và S3 có mã hộ, hai hộ cùng thôn hay phường khác mã, mã rỗng luôn kèm lý do); `data/tools/check_scenario.py` báo lỗi khi thiếu; `backend/tests/test_household_pairs.py::test_the_desk_keeps_two_houses_and_the_ledger_says_why_without_the_number` (một số điện thoại báo hai hộ) | Giới hạn: S2, S4 không có mã hộ (0 trên 217 nhãn, đã đóng băng; Vai A quyết giữ nguyên 31/12/2026). Mã hộ do AI gán, chưa có người thứ hai rà |
| AC-F04-18 | Một phần | Có: S2 và S4 khớp sổ `eval/FROZEN.md` lập ngày 24/12/2026 (`backend/tests/test_scenario_files.py::test_held_out_scenarios_match_the_register`); lệnh phát lại và bộ chấm từ chối khi lệch sổ hoặc chưa có trong sổ, màn Diễn tập không liệt kê và không phát hai tập này (`backend/tests/test_replay_rehearsal_api.py::test_a_held_out_scenario_cannot_be_started`, `backend/tests/test_replay_frozen.py::test_scorer_refuses_when_a_held_out_file_differs_from_the_register`, `backend/tests/test_replay_frozen.py::test_command_stops_before_replaying_a_changed_held_out_set`, `backend/tests/test_replay_frozen.py::test_unregistered_held_out_set_is_refused`); S2 có 8 tin sai. Giới hạn Vai A chấp nhận 31/12/2026: nhãn không ghi loại của từng tin sai. Chưa có: người gán nhãn thứ hai và kappa (T032). Nhãn do AI gán, chưa có người thứ hai rà. Trước khi đóng băng, S2 và S4 đã đo thăm dò hai lần ngày 17/12/2026 (`eval/PROTOCOL.md` mục 7.1) và luật được chỉnh sau đó (24/12/2026, Claude, Minh chưa rà) | T032 |
| AC-F04-19 | Một phần | Bốn kịch bản có mặt, 77 + 109 + 120 + 108 = 414 tin, bộ kiểm 0 lỗi ở cả bốn (`backend/tests/test_scenario_files.py::test_s1_to_s4_sizes_and_checker`); S1 và S3 phát hết khi chặn mạng (`backend/tests/test_replay_runner.py::test_s1_replays_with_network_blocked`, `backend/tests/test_replay_runner.py::test_s3_replays_with_network_blocked`). Chưa có kiểm thử phát hết S2, S4 khi chặn mạng: hai tập này chỉ được chạy ở lần đo duy nhất (`eval/PROTOCOL.md` mục 2.1) (24/12/2026, Claude, Minh chưa rà) | T031, T035 |
| AC-F04-20 | Đạt | `backend/tests/test_replay_rehearsal.py::test_pause_resume_no_duplicate_no_loss`; `backend/tests/test_replay_rehearsal_api.py::test_pause_resume_through_the_api` (màn Diễn tập T042, T049 là việc giao diện riêng) | T036, T043 |
| AC-F04-21 | Đạt | `backend/tests/test_replay_rehearsal.py::test_seek_forward_injects_skipped_messages_in_order`; `backend/tests/test_replay_rehearsal_api.py::test_seek_forward_and_refuse_backward` | T037, T044 |
| AC-F04-22 | Đạt | `backend/tests/test_replay_rehearsal.py::test_clock_keeps_running_after_end`; `backend/tests/test_replay_rehearsal.py::test_periodic_tick_sees_the_clock_after_the_end` (tác vụ I4 của F03 thấy đồng hồ chạy, thêm 18/12/2026) | T038, T045 |
| AC-F04-23 | Đạt | `backend/tests/test_replay_rehearsal_api.py::test_denied_control_is_logged` (sai vai); `backend/tests/test_replay_rehearsal_api.py::test_control_outside_rehearsal_is_refused_and_logged` (không ở chế độ diễn tập); `backend/tests/test_api.py::test_second_replay_start_is_a_conflict` chạy với cả `chi_huy` và `quan_tri` | T039, T046 |
| AC-F04-24 | Đạt | `backend/tests/test_replay_rehearsal.py::test_new_session_archives_previous_ledger` | T040, T047 |
| AC-F04-25 | Đạt | `backend/tests/test_replay_rehearsal.py::test_status_reports_max_lag_when_gate_is_slow` (trạng thái); `backend/tests/test_replay_runner.py::test_paced_cli_replay_reports_lag` (bảng chỉ số). Ngưỡng 1 giây là `[Mục tiêu]` | T041, T048 |
