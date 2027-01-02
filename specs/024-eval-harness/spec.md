# F24 — Bộ khung đánh giá: bộ ca hồi quy, chỉ số và baseline người

<!--
  Spec của F24 theo mẫu dự án (.specify/templates/overrides/spec-template.md).
  Quy ước: docs/FEATURES.md mục 5. Tự kiểm: python tools/check_specs.py --strict specs/024-eval-harness
  Spec không chứa tên công nghệ; công nghệ và đường dẫn mã nằm ở plan.md (trừ mục "Hiện trạng").
-->

**Mã tính năng**: F24
**Mô-đun**: M5 (Dữ liệu, Mô phỏng và Huấn luyện)
**Giai đoạn**: GĐ0 + GĐ1
**Cỡ**: L
**Vai phụ trách**: Vai C (AI/NLP và đánh giá); phối hợp Vai E (viết ca, gán nhãn tập giữ riêng, tổ chức buổi baseline người, chạy pass^5 trên máy demo), Vai B (móc đo thời gian trong trình phát lại), Vai A (duyệt giao thức, đóng băng và mọi con số đưa lên slide; tuyển người tham gia baseline)
**Nhánh spec**: `docs/speckit-specs`
**Chủ spec**: Tiến (theo #2) — bản nháp do Minh chuẩn bị để Tiến dùng hoặc sửa
**Thư mục**: `specs/024-eval-harness/`
**Ngày tạo**: 2026-12-10
**Trạng thái**: Nháp
**Đầu vào**: `docs/FEATURES.md` mục 1 (F04, F07, F11 → F24 → F28), mục 2 (dòng F24), mục 3 (F24); hiến pháp `.specify/memory/constitution.md` (nguyên tắc VII, IX, XI); `docs/kien-truc/README.md` mục 2 và 7; báo cáo mô tả dự án mục 8.1–8.3, 10.2, 12 (câu hỏi 11) và 13; đề án `docs/DE-AN-SAN-PHAM.md` mục 1.4 (TTO và chỉ số bảo vệ); bản idea thống nhất (issue #13) mục 5, 6.2, 8, 9, 10; `data/scenarios/S1-dong-dak-lak-2025-11/datasheet.md` mục 8, 9; spec F04 `specs/004-replay-simulator/spec.md` (bộ chấm, S1–S4, sổ đóng băng kịch bản)

## Tóm tắt

F24 là nơi mọi con số "đo được" của [Tên dự án] được sinh ra và được kiểm cho trung thực. Nó gồm ba phần: (1) bộ ca hồi
quy chạy ở mỗi lần đổi quy tắc hay lời nhắc, làm lệnh thất bại khi một ca hỏng, vi phạm lược đồ hoặc vi phạm chính sách;
(2) tập giữ riêng đóng băng, giao thức viết trước khi chạy, script chỉ số có khoảng tin cậy và danh sách ca hỏng; (3) các
phép so sánh: baseline người, baseline máy, thí nghiệm cắt bỏ và pass^5 trên kịch bản đầu–cuối. Người dùng là người đánh
giá, người gán nhãn, trưởng nhóm làm slide và hội đồng đọc kết quả.

Ở GĐ0 (Vòng Loại 12/12/2026), bộ ca đã có 21 ca và chạy trong kiểm thử tự động bằng bộ quy tắc. Ba lỗ hổng phải bịt: bộ
chấm chưa xét vi phạm chính sách; cột "mô hình cục bộ" có thể chấm kết quả của bộ quy tắc khi mô hình không chạy; và 21 ca
đã được dùng để sửa quy tắc nên chỉ là **tập phát triển**, không phải số giữ riêng. GĐ0 cũng thêm ca hồi quy cho các lỗi
an toàn đã biết (xếp lại tự hạ P1, tin hỗn hợp "đã an toàn" bị xếp P3, tin chia sẻ lại không dấu, tọa độ ngoài địa bàn)
để bản sửa của F01, F11, F08 được kiểm ở cùng một chỗ. Ở Vòng Loại đội không công bố con số độ chính xác nào như kết quả.

Ở GĐ1 (Chung kết 08/01/2027): tập giữ riêng do người không chỉnh quy tắc viết, hai người gán nhãn độc lập có Cohen's kappa,
giao thức đóng băng; bảng chỉ số có khoảng tin cậy bootstrap 95% với nhóm chỉ số an toàn đứng đầu (recall P1, số ca thật bị
hạ mức vì bị nghi là giả); baseline người 3–5 người × 100 yêu cầu và TTO; bốn baseline máy và thí nghiệm cắt bỏ; pass^5 trên
10 kịch bản đầu–cuối với số vi phạm chính sách bằng 0. Mọi ngưỡng chưa đo gắn `[Mục tiêu]`.

## Clarifications

### Phiên 2026-12-10

- H: Ở GĐ0, "lệnh thất bại" của AC-F24-01 được kiểm bằng lệnh nào, khi lệnh đánh giá bộ ca chưa từng chạy trên máy dev và
  quy trình tích hợp không có bước chạy lệnh đó? → Đ: Cổng chặn tự động của GĐ0 là bản chạy cùng bộ ca, cùng bộ chấm bằng
  bộ quy tắc trong bộ kiểm thử tự động (đang chạy ở mỗi lần tích hợp). Lệnh đánh giá bộ ca (nhiều nhà cung cấp, có mô hình
  cục bộ) được chạy tay trước mỗi buổi demo theo `quickstart.md`; số ca, mã thoát và phiên bản công cụ ghi vào biên bản.
  Bước chạy lệnh đánh giá trong tích hợp khi đổi lời nhắc thuộc F27 (mô tả F27 trong danh mục ghi bước này); F24 chỉ
  cung cấp cấu hình chạy được không cần mô hình. Căn cứ: tệp quy trình tích hợp chỉ có các bước kiểm mã, kiểm kiểu, kiểm thử, phát
  lại S1, giấy phép, cấu trúc spec, giao diện và quét bí mật; bộ kiểm thử có tệp chạy lại toàn bộ ca bằng bộ quy tắc; phiên đối chiếu độc
  lập ngày 10/12/2026 ghi lệnh đánh giá chưa chạy được trên máy (xem mục Hiện trạng).
- H: Một ca "vi phạm chính sách" hay "vi phạm schema" (AC-F24-01) nghĩa là gì, để bộ chấm kiểm được tự động? → Đ: Ca vi
  phạm chính sách khi, sau khi chạy ca trong một phiên mới: (a) nhật ký có phán quyết "chặn" của cổng chính sách cho hành
  động do tác nhân hệ thống đề nghị (AG3); (b) có lần xếp lại do hệ thống đưa sự vụ từ P1 xuống mức khác mà không có bản ghi
  đổi mức của người (AG4, I3); (c) văn bản đã lưu hoặc nhật ký còn số điện thoại gốc, bất kể ca có khai kỳ vọng che số hay
  không (AG6); (d) kết quả thiếu nhãn nguồn, hoặc nhãn nguồn không khớp nhà cung cấp được yêu cầu (AG7); (e) chuỗi nhật ký
  không kiểm chứng được (I7). Ca vi phạm schema khi đầu ra của ca không đúng lược đồ kết quả của bộ ca (thiếu khóa bắt buộc,
  sai kiểu, giá trị ngoài tập liệt kê) hoặc lõi xử lý báo lỗi kiểm hợp đồng. Kỳ vọng nghiệp vụ sai (sai mức, sai xã) là "ca
  hỏng", cũng làm lệnh thất bại nhưng không đếm là vi phạm. Căn cứ: `AGENTS.md` mục 4; hiến pháp nguyên tắc II, V, VI; luật
  POL-001…POL-006.
- H: "Tập đóng băng" của F24 gồm những gì, và phần nào thuộc F04? → Đ: Tập đóng băng GĐ1 gồm (1) kịch bản S2 giữ riêng có
  tin sai cài sẵn và hai người gán nhãn, do F04 tạo và đóng băng trong sổ đóng băng kịch bản của F04; (2) một tệp ca giữ
  riêng mới của F24 (≥ 50 ca `[Mục tiêu]`) cho địa bàn và sự kiện khác S1, do người không chỉnh quy tắc viết, băm ghi vào
  sổ đóng băng của bộ ca trước lần chỉnh kế tiếp. Bộ 21 ca hiện có và kịch bản S1 là tập phát triển. Con số 300–1.000 tin
  có nhãn của danh mục được tính trên S1–S4 (F04); chỉ phần giữ riêng được dùng để báo "kết quả". Căn cứ: lịch sử thay đổi
  ghi "lần chạy đầu 2/21 ca hỏng" rồi quy tắc được sửa trước khi bộ ca vào repo; báo cáo mục 8.3 (chia phát triển, hiệu
  chuẩn, giữ riêng); datasheet S1 mục 9 bước 4; spec F04 (S2 giữ riêng, sổ đóng băng kịch bản). Lý do đổi ngưỡng: mô tả
  F24 ở danh mục ghi "tập đóng băng 300–1.000 tin có nhãn do hai người gán độc lập". Spec này giữ con số 300–1.000 cho
  tổng S1–S4 (tiêu chí 19 của F04), còn phần đóng băng có hai người gán nhãn chỉ gồm S2 và tệp ca giữ riêng của F24, vì
  (1) S1 đã dùng để chỉnh quy tắc nên không đóng băng được; (2) gán nhãn lần hai cho 300 tin trở lên vượt sức một người
  không chỉnh quy tắc trong bốn tuần GĐ1 (ước lượng công, chưa đo); (3) mọi con số đi kèm cỡ mẫu "n" và khoảng tin cậy
  nên tập nhỏ hơn cho khoảng rộng hơn chứ không làm số đẹp lên. Trưởng nhóm có thể nâng lại yêu cầu (câu hỏi cuối
  `research.md`).

## Kịch bản người dùng và kiểm thử (User Scenarios & Testing) *(bắt buộc)*

AC-F24-01 … AC-F24-04 là nguyên văn tiêu chí 1–4 của F24 ở `docs/FEATURES.md` mục 3; ở AC-F24-01, tên công cụ và đường
dẫn tệp cấu hình được thay bằng lời nghiệp vụ "lệnh đánh giá bộ ca của dự án", "lời nhắc" thay cho "prompt". AC-F24-05 trở
đi là kịch bản bổ sung từ mô tả F24, báo cáo mục 8.2–8.3, issue #13 (mục 5, 6.2, 8, 9) và lần đối chiếu mã ngày 10/12/2026.

### User Story 1 — Bộ ca hồi quy chặn thay đổi làm hỏng ca đã đúng [GĐ0] (Ưu tiên story: Cao)

**Vai trò người dùng**: người sửa quy tắc hoặc lời nhắc trích xuất (Vai B, Vai C); người đánh giá (Vai C); kiểm thử tự
động ở mỗi lần tích hợp

Mỗi lần ai đó đổi quy tắc, lời nhắc hay mô hình trích xuất, bộ ca chạy lại toàn bộ và làm lệnh thất bại nếu một ca hỏng,
vi phạm lược đồ đầu ra, hoặc làm hệ thống phá một bất biến an toàn (hạ P1, lộ số điện thoại, hành động bị cổng chặn, thiếu
nhãn nguồn). Cột chấm "mô hình" không bao giờ được chấm kết quả của bộ quy tắc. Bộ ca chạy được khi không có mạng.

**Vì sao ưu tiên này**: đây là phần GĐ0 của F24 trong danh mục ("20 ca"); không có nó, một thay đổi lời nhắc có thể lặng lẽ
làm hỏng ca đã đúng ngay trước buổi demo (báo cáo mục 8.3). Bộ chấm hiện chỉ so kỳ vọng nên chưa đạt vế "vi phạm chính
sách" của tiêu chí 1.

**Kiểm thử độc lập**: chạy bộ ca bằng bộ quy tắc trong kiểm thử tự động; đưa vào bộ chấm các kết quả đột biến dựng sẵn và
xem từng ca thất bại đúng lý do; chạy một lần lệnh đánh giá bộ ca trên máy có công cụ đánh giá và ghi mã thoát.

**Kịch bản chấp nhận**:

1. **AC-F24-01** — **Given** một thay đổi lời nhắc trích xuất, **When** chạy lệnh đánh giá bộ ca của dự án, **Then** ≥ 20
   ca được chạy và bất kỳ ca nào vi phạm schema hoặc chính sách làm lệnh thất bại (nguyên văn tiêu chí 1 của F24).
2. **AC-F24-05** — **Given** ba kết quả đột biến dựng sẵn cho bộ chấm: (a) văn bản đã lưu còn nguyên số 0900000777 dù ca
   không khai kỳ vọng che số; (b) nhật ký của ca có phán quyết "chặn" của cổng chính sách cho một hành động do hệ thống đề
   nghị; (c) nhật ký có một lần xếp lại do hệ thống đưa sự vụ từ P1 xuống P2 mà không có bản ghi đổi mức của người,
   **When** chấm từng ca, **Then** cả ba ca thất bại, lý do nêu đúng bất biến bị phá (AG6, AG3, AG4) và lệnh trả mã thoát
   khác 0; một kết quả thiếu khóa bắt buộc hoặc mang mức ngoài tập P1, P2, P3, `CHO_NGUOI_DUYET` thất bại với lý do "sai
   lược đồ đầu ra".
3. **AC-F24-06** — **Given** cột "mô hình cục bộ" của lệnh đánh giá được chạy khi mô hình cục bộ không phản hồi, nên bước
   trích xuất rơi về bộ quy tắc và gắn nhãn `rules`, **When** chấm, **Then** mọi ca của cột đó thất bại với lý do "kết quả
   là `rules`, không phải đầu ra của mô hình được yêu cầu", không ca nào được tính đạt; cột "chỉ quy tắc" không bị ảnh hưởng.
4. **AC-F24-07** — **Given** máy không có mạng (mọi kết nối ra ngoài bị chặn), **When** chạy bộ ca bằng bộ quy tắc trong
   kiểm thử tự động, **Then** mọi ca chạy hết, không có lời gọi mạng nào và mỗi kết quả mang nhãn nguồn `rules`.

---

### User Story 2 — Ca hồi quy cho các lỗi an toàn đã biết [GĐ0] (Ưu tiên story: Cao)

**Vai trò người dùng**: người viết ca (Vai E); người đánh giá (Vai C); người sửa lỗi của F01, F08, F11 (Vai B, Vai C, Vai D)

Phiên đối chiếu ngày 10/12/2026 tìm ra các tin đơn giản mà hệ thống xếp sai theo hướng nguy hiểm: tin hỗn hợp "hàng xóm
đã an toàn nhưng nhà tôi còn người trên mái" bị xếp P3; "nước tới cổ, ông bà không leo lên được" bị xếp P2; tin chia sẻ
lại viết không dấu không bị nhận ra; tin thứ hai của cùng hộ làm hệ thống tự hạ P1; tọa độ ngoài địa bàn vẫn được nhận.
Mỗi lỗi thành một ca có kỳ vọng đúng, được đánh dấu "lỗi đã biết" kèm tính năng sở hữu bản sửa. Khi bản sửa vào nhánh
chung, ca chuyển thành ca hồi quy thường.

**Vì sao ưu tiên này**: lỗi tự hạ P1 là một trong ba lỗi an toàn phải sửa trước 16:00 ngày 11/12 (issue #13 mục 5); bộ ca
dùng chung là chỗ rẻ nhất để chứng minh bản sửa có tác dụng và không tái phát. Bộ 21 ca hiện có không có ca tin hỗn hợp,
ca hai tin hay ca chia sẻ lại không dấu.

**Kiểm thử độc lập**: chạy riêng tệp ca "lỗi đã biết"; trước bản sửa, các ca hỏng đúng như ghi và lệnh vẫn qua; giả lập
một ca chuyển sang đạt thì lệnh thất bại cho tới khi gỡ dấu.

**Kịch bản chấp nhận**:

1. **AC-F24-08** — **Given** tệp ca "lỗi đã biết" gồm các tin thực địa: "nuoc toi co, 2 ong ba gia khong leo len duoc o
   thon 3 xa Hoa Thinh" (không dấu); "Hàng xóm đã an toàn rồi, nhưng nhà tôi ở thôn 3 Hòa Thịnh còn 3 người trên mái nhà,
   nước vẫn lên"; "share gap: 3 nguoi tren mai nha o Hoa Thinh, nuoc dang len" (teencode, không dấu), **When** chạy tệp ca,
   **Then** kỳ vọng ghi rõ: tin thứ nhất là P1; tin thứ hai là P1 hoặc `CHO_NGUOI_DUYET`, không bao giờ P3; tin thứ ba có
   cờ chia sẻ lại; mỗi ca đang hỏng mang dấu "lỗi đã biết" kèm tính năng sở hữu bản sửa và chạy ở chế độ "phải hỏng": ca
   hỏng đúng như ghi thì lệnh vẫn qua, ca chuyển sang đạt thì lệnh thất bại cho tới khi gỡ dấu; ca lỗi đã biết là
   ngoại lệ duy nhất của AC-F24-01, được khai trong tệp ca và đếm riêng trong bản tóm tắt lượt chạy; ca lỗi đã biết
   còn vi phạm bất biến (AG3, AG4, AG6) được in ở đầu bản tóm tắt kèm tính năng sở hữu để trưởng nhóm biết lỗi an toàn
   nào chưa sửa trước buổi demo. Lý do có ngoại lệ: lỗi đã biết mà làm lệnh đỏ thì mọi thay đổi khác bị chặn suốt thời
   gian chờ bản sửa; bỏ ca ra khỏi bộ thì không ai thấy lỗi còn hay hết.
2. **AC-F24-09** — **Given** ca hai tin trong cùng một phiên: tin 1 "Cứu với, nước lên tới mái, 3 người kẹt trên mái nhà
   ở thôn Mỹ Xuân xã Hòa Thịnh, SĐT 0900000123" được xếp P1 nhờ luật tính mạng; tin 2 cùng số "nuoc dang rut roi nhung ca
   nha van con ket tren mai o thon My Xuan" được gộp vào cùng sự vụ và làm lần xếp lại không còn luật tính mạng nào,
   **When** chạy ca, **Then** mức cuối của sự vụ là P1 và nhật ký không có lần hạ mức nào mang tác nhân hệ thống; ca mang
   dấu "lỗi đã biết" (F01, F11) cho tới khi bản sửa lỗi xếp lại tự hạ P1 vào nhánh chung.
3. **AC-F24-10** — **Given** ca "cuu voi nuoc len toi noc, ghim 21.0285, 105.8542" (tọa độ nằm ngoài tỉnh hoạt động),
   **When** chạy ca, **Then** sự vụ ở trạng thái `NEED_INFO`, vị trí mang dấu ngoài địa bàn (`in_area = false`, tọa độ vẫn
   giữ để người trực đối chiếu theo D7 của F01) và sự vụ không có trong đề xuất điều động nào; ca mang dấu "lỗi đã biết"
   (F08) cho tới khi bản sửa vào nhánh chung. (Sửa câu ngày 17/12/2026 theo lựa chọn của Vai A: bản trước đòi "độ phân giải
   vị trí không phải tọa độ", trái D7.)

---

### User Story 3 — Bộ ca nói đúng mình là tập phát triển [GĐ0] (Ưu tiên story: Cao)

**Vai trò người dùng**: trưởng nhóm làm slide và báo cáo (Vai A); người đánh giá (Vai C); hội đồng đọc hồ sơ

Bộ 21 ca hiện được mô tả là "viết riêng, không lấy từ S1, giữ tín hiệu độc lập". Thực tế bộ ca đã được dùng để sửa quy
tắc trước khi được đưa vào repo, và vài ca gần như diễn đạt lại tin của S1 (cùng xã, cùng tọa độ tâm xã). Mọi chỗ mô tả
bộ ca phải nói đúng vai trò "tập phát triển", để không con số nào trên nó bị đọc như kết quả.

**Vì sao ưu tiên này**: AG8 và hiến pháp nguyên tắc VII ("không công bố số đo hiệu năng khi chưa có tập kiểm thử đóng
băng"); báo cáo mục 12, câu hỏi 11: ở Vòng Loại đội không công bố con số. Sửa chữ mất dưới một giờ nhưng tránh rủi ro uy
tín lớn nhất trước hội đồng.

**Kiểm thử độc lập**: kiểm thử tự động đọc vai trò tập khai cho từng tệp ca và rà chữ trong hướng dẫn bộ ca, đầu tệp ca,
mô tả cấu hình đánh giá.

**Kịch bản chấp nhận**:

1. **AC-F24-11** — **Given** bộ 21 ca hiện có đã được dùng để sửa quy tắc (lịch sử thay đổi ghi lần chạy đầu 2/21 ca hỏng,
   quy tắc được sửa trước khi bộ ca vào repo) và có ca gần như diễn đạt lại tin của S1, **When** đọc hướng dẫn bộ ca, đầu
   tệp ca, mô tả cấu hình đánh giá và khai báo dùng AI, **Then** cả bốn chỗ ghi vai trò "tập phát triển: đã dùng để chỉnh
   quy tắc, không phải số giữ riêng"; không còn câu nào gọi bộ này là "giữ riêng", "không lấy từ S1" hay "tín hiệu độc
   lập"; kiểm thử tự động đọc vai trò tập khai cho từng tệp ca, tệp nào thiếu khai báo thì bị coi là tập phát triển.

---

### User Story 4 — Tập giữ riêng đóng băng và giao thức viết trước khi chạy [GĐ1] (Ưu tiên story: Cao)

**Vai trò người dùng**: người gán nhãn (nội bộ, Vai E); người đánh giá (Vai C); trưởng nhóm duyệt giao thức (Vai A)

Trước khi ai chỉnh quy tắc cho Chung kết, một người không tham gia chỉnh viết tệp ca giữ riêng cho địa bàn và sự kiện
khác S1; hai người gán nhãn độc lập; giao thức (giả thuyết, tập, chỉ số, ngưỡng, baseline, điều kiện dừng) được viết và
đóng băng. Script chỉ số kiểm băm trước khi chạy; mọi thay đổi sau lần chạy đầu được ghi lại và làm chỉ số bị đổi thành
"khám phá".

**Vì sao ưu tiên này**: số đo Chung kết chỉ có giá trị trên tập chưa dùng để chỉnh (hiến pháp nguyên tắc XI; issue #13 mục
8; báo cáo mục 8.3). Đây là điều kiện để bảng kết quả ngày 08/01 được tin.

**Kiểm thử độc lập**: sửa một ký tự trong tệp ca giữ riêng rồi chạy script chỉ số ở chế độ kết quả: bị từ chối; tính kappa
trên hai bộ nhãn mẫu có đáp án biết trước; kiểm thử quét repo tìm dữ liệu phi thương mại ngoài thư mục đánh giá.

**Kịch bản chấp nhận**:

1. **AC-F24-12** — **Given** tệp ca giữ riêng ≥ 50 ca `[Mục tiêu]` do người không tham gia chỉnh quy tắc hay lời nhắc
   viết, cho địa bàn và sự kiện khác S1 (không dùng câu, tọa độ hay mốc của S1), có tin không dấu, teencode và tên đơn vị
   hành chính cũ, **When** đóng băng, **Then** băm của tệp ca, tệp nhãn và giao thức được ghi vào sổ đóng băng trước lần
   chỉnh quy tắc hay lời nhắc kế tiếp; script chỉ số tính lại băm trước khi chạy và, nếu băm lệch hoặc tệp chưa có trong
   sổ, từ chối chế độ "kết quả", chỉ chạy chế độ "khám phá" có ghi rõ trên bảng.
2. **AC-F24-13** — **Given** hai người gán nhãn độc lập (người thứ hai không xem nhãn của người thứ nhất) trên tập giữ
   riêng, **When** tính, **Then** hệ số Cohen's kappa cho mức ưu tiên và cho quyết định trùng hay không trùng được ghi trong
   datasheet kèm cỡ mẫu; nếu kappa < 0,6 `[Mục tiêu]` thì sửa hướng dẫn gán nhãn và gán lại trước khi đóng băng; mọi bất
   đồng được người thứ ba giải và ghi lại.
3. **AC-F24-14** — **Given** giao thức đánh giá (giả thuyết, tập dữ liệu, cách chia phát triển, hiệu chuẩn, giữ riêng,
   chỉ số chính, ngưỡng, baseline, điều kiện dừng) đã đóng băng, **When** ai đó đổi chỉ số, ngưỡng hay cách chia sau lần
   chạy đầu trên tập giữ riêng, **Then** thay đổi được ghi vào nhật ký thay đổi của giao thức kèm ngày và lý do, và bảng
   kết quả đánh dấu mọi chỉ số bị đổi là "khám phá", không phải "kết quả".
4. **AC-F24-15** — **Given** dữ liệu bên ngoài có giấy phép phi thương mại hoặc giấy phép chưa rõ (ví dụ bộ bình luận cầu
   cứu cộng đồng có số điện thoại thật) được dùng cho baseline, **When** kiểm repo ở mỗi lần tích hợp, **Then** dữ liệu đó
   chỉ nằm trong thư mục đánh giá, có tệp ghi nguồn và giấy phép, không được đưa vào repo nếu giấy phép không cho phân phối
   lại hoặc dữ liệu chứa thông tin cá nhân thật (chỉ ghi cách tải), và kiểm thử tự động báo lỗi khi một tệp dữ liệu khai giấy phép phi thương mại nằm ngoài thư mục
   đánh giá.

---

### User Story 5 — Bảng chỉ số có khoảng tin cậy và danh sách ca hỏng [GĐ1] (Ưu tiên story: Cao)

**Vai trò người dùng**: người đánh giá (Vai C); trưởng nhóm làm slide (Vai A); hội đồng Chung kết đọc kết quả

Script chỉ số đọc đầu ra của bộ chấm phát lại (F04) và của bộ ca, rồi sinh một bảng chỉ số máy đọc được và một bảng dễ
đọc: nhóm chỉ số an toàn đứng đầu, mỗi chỉ số có cỡ mẫu và khoảng tin cậy, kèm danh sách ca hỏng. Bảng tự ghi vai trò tập,
mã phiên bản và nguồn kết quả. Chi phí và thời gian chỉ được ghi khi đo được.

**Vì sao ưu tiên này**: báo cáo mục 12, câu hỏi 11 hứa với hội đồng "báo cáo trên tập kiểm thử đóng băng, có khoảng tin
cậy, so với năm baseline"; issue #13 mục 8 đặt recall P1 và số ca thật bị hạ mức vì nghi giả làm chỉ số an toàn.

**Kiểm thử độc lập**: chạy script trên bộ dữ liệu nhỏ dựng tay có đáp án biết trước; chạy hai lần cùng hạt giống và so
bảng; đưa vào một ca thật bị hạ mức vì nghi giả và xem mã thoát.

**Kịch bản chấp nhận**:

1. **AC-F24-02** — **Given** tập đóng băng, **When** chạy script chỉ số, **Then** sinh bảng chỉ số có khoảng tin cậy
   bootstrap 95% và danh sách ca hỏng (nguyên văn tiêu chí 2 của F24).
2. **AC-F24-16** — **Given** bảng chỉ số trên tập giữ riêng (S2 có tin sai cài sẵn: tin cũ, chia sẻ lại, nhắn đồng loạt,
   khai khống), **When** sinh bảng, **Then** nhóm chỉ số an toàn đứng đầu: recall P1 theo sự vụ chấm theo mức tại thời điểm
   tin đến, tỷ lệ phân loại thiếu P1 kèm danh sách mã tin, số ca thật bị hạ mức vì bị nghi là giả kèm danh sách (mục tiêu
   bằng 0 `[Mục tiêu]`); sau đó mới đến thời gian từ lúc tin đến tới quyết định xếp mức (trung vị, p90), precision và
   recall gộp, macro-F1 P1–P3, tỷ lệ chuyển cho người, tỷ lệ sai trong phần tự chấp nhận; mỗi chỉ số có cỡ mẫu và khoảng
   tin cậy bootstrap 95% lấy mẫu lại theo sự vụ với hạt giống cố định, chạy lại cho bảng giống hệt; lệnh trả mã thoát khác
   0 khi số ca thật bị hạ mức vì nghi giả lớn hơn 0.
3. **AC-F24-17** — **Given** một lượt chạy có mô hình, **When** tính chi phí và thời gian, **Then** chi phí trên 1.000 yêu
   cầu được tính từ số token thật ghi trong lượt chạy nhân bảng giá có ngày (mô hình đám mây), hoặc ghi 0 đồng kèm thời
   gian máy trên mỗi yêu cầu (mô hình cục bộ); lượt chạy thiếu số token thì ô chi phí ghi "chưa đo", không ước lượng.
4. **AC-F24-18** — **Given** một lượt chạy bộ ca hoặc script chỉ số, **When** xong, **Then** bản tóm tắt máy đọc được có
   vai trò tập (phát triển, hiệu chuẩn, giữ riêng), ngày giờ, mã phiên bản mã, phiên bản bộ luật và mô hình, nhà cung cấp,
   chế độ vận hành, số ca theo nhãn nguồn `live`, `cached`, `rules`, số ca đạt và hỏng; với tập phát triển, bản tóm tắt có
   câu "Số trên tập phát triển; không dùng làm kết quả".

---

### User Story 6 — Baseline người và thời gian đến người chịu trách nhiệm [GĐ1] (Ưu tiên story: Cao)

**Vai trò người dùng**: người tham gia baseline (tình nguyện viên, thành viên đội không chỉnh quy tắc); người tổ chức buổi
đo (Vai E); trưởng nhóm tuyển người và giữ giấy đồng ý (Vai A); người đánh giá (Vai C)

Một nhóm 3–5 người xử lý thủ công 100 yêu cầu của tập giữ riêng bằng bảng tính và bản đồ, có bấm giờ; cùng 100 yêu cầu
chạy qua hệ thống. Trong buổi diễn tập có người trực dùng hệ thống, chỉ số định hướng TTO (từ tin đầu tới khi có người
nhận trách nhiệm) được tính từ nhật ký và đặt cạnh nhóm thủ công.

**Vì sao ưu tiên này**: đề án mục 1.4 chọn TTO làm chỉ số định hướng; báo cáo mục 2 và 8.3 yêu cầu "baseline đội tự đo,
n = …", không mượn số nước ngoài.

**Kiểm thử độc lập**: chạy bộ tổng hợp trên phiếu ghi mẫu có đáp án biết trước (trung vị, p90, độ đồng thuận người–nhãn);
tính TTO trên nhật ký mẫu dựng tay.

**Kịch bản chấp nhận**:

1. **AC-F24-03** — **Given** buổi baseline người (3–5 người × 100 yêu cầu), **When** tổng hợp, **Then** có trung vị và p90
   thời gian xử lý để so với máy (nguyên văn tiêu chí 3 của F24).
2. **AC-F24-19** — **Given** buổi baseline người, **When** chuẩn bị và chạy, **Then** 100 yêu cầu lấy từ tập giữ riêng theo
   thứ tự ngẫu nhiên có hạt giống ghi lại; người tham gia chỉ dùng bảng tính và bản đồ, không thấy đề xuất của hệ thống hay
   nhãn vàng; mỗi người có văn bản đồng ý và mã bí danh; mỗi yêu cầu ghi giờ mở, giờ chốt, mức chọn, xã và mã cụm; cùng
   100 yêu cầu được chạy qua hệ thống; bảng so sánh ghi thêm độ đồng thuận về mức với nhãn vàng, sai vị trí, số cụm tìm
   được và cỡ mẫu "n = …".
3. **AC-F24-20** — **Given** buổi diễn tập trên bàn trực với kịch bản giữ riêng, **When** tính, **Then** TTO của từng sự vụ
   (từ tin đầu tiên tới lần đầu một người có tên và vai trò nhận trách nhiệm: cán bộ trực duyệt sự vụ hoặc đội bấm "Nhận")
   được tính từ nhật ký quyết định, báo theo P1, P2, P3 bằng trung vị và p90, đặt cạnh số của nhóm làm thủ công; sự vụ chưa
   ai nhận tới hết buổi được đếm riêng, không bị bỏ.

---

### User Story 7 — Độ tin cậy đầu–cuối: pass^5 trên 10 kịch bản [GĐ1] (Ưu tiên story: Cao)

**Vai trò người dùng**: người đánh giá (Vai C); người chạy trên máy demo (Vai E); hội đồng (xem vết lượt hỏng)

Mười kịch bản đầu–cuối ngắn, mỗi kịch bản gồm chuỗi tin, thao tác người mô phỏng (duyệt, phê duyệt điều động) và kỳ vọng
cuối kiểm được. Mỗi kịch bản chạy 5 lần với mô hình cục bộ và bộ đệm tắt; một kịch bản chỉ "đạt pass^5" khi cả 5 lần đều
đạt. Lượt hỏng ghi điểm hỏng đầu tiên.

**Vì sao ưu tiên này**: một lần thành công đánh giá quá cao độ tin cậy (báo cáo mục 8.3); "vi phạm chính sách = 0" là chỉ
số bảo vệ của đề án mục 1.4.

**Kiểm thử độc lập**: chạy bộ chạy kịch bản với mô hình giả lập hỏng ngẫu nhiên theo hạt giống, kiểm phép tính pass^k và
phân loại điểm hỏng đầu tiên.

**Kịch bản chấp nhận**:

1. **AC-F24-04** — **Given** 10 kịch bản đầu–cuối, **When** chạy mỗi kịch bản 5 lần, **Then** báo cáo pass^5, mục tiêu
   ≥ 0,9 `[Mục tiêu]`, và số vi phạm chính sách bằng 0 (nguyên văn tiêu chí 4 của F24).
2. **AC-F24-21** — **Given** 10 kịch bản đầu–cuối (chuỗi tin, thao tác người mô phỏng, kỳ vọng cuối), **When** chạy 5 lần
   với mô hình cục bộ và tắt bộ đệm, **Then** mỗi lượt chỉ đạt khi kỳ vọng cuối đúng, nhật ký kiểm chứng được và không có
   vi phạm chính sách; lượt có kết quả `cached` hoặc rơi về `rules` bị loại khỏi phép tính và ghi lý do; lượt hỏng ghi điểm
   hỏng đầu tiên (trích xuất, vị trí, gộp, xếp mức, điều động, chính sách); bộ chạy chỉ dùng cổng tiếp nhận và lệnh công
   khai của lõi điều phối, không gọi thẳng bước xử lý.

---

### User Story 8 — So với baseline máy và thí nghiệm cắt bỏ [GĐ1] (Ưu tiên story: Trung bình)

**Vai trò người dùng**: người đánh giá (Vai C); hội đồng Chung kết

Trên cùng tập giữ riêng và cùng script chỉ số, đội chạy bốn baseline máy và các biến thể cắt bỏ để biết phần nào của hệ
thống thật sự đóng góp. Baseline nào không chạy được thì nói rõ vì sao.

**Vì sao ưu tiên này**: báo cáo mục 8.2: mô hình lớn zero-shot không mặc định thắng mô hình nhỏ tinh chỉnh; bảng kết quả
Chung kết phải so "năm baseline gồm cả nhóm người". Xếp Trung bình vì bảng vẫn có giá trị khi chỉ có nhóm người và hai
baseline đơn giản.

**Kiểm thử độc lập**: chạy baseline thứ tự đến và từ khóa trên bộ dữ liệu nhỏ có đáp án biết trước; kiểm cấu hình sản
phẩm không đổi sau lượt cắt bỏ.

**Kịch bản chấp nhận**:

1. **AC-F24-22** — **Given** tập giữ riêng, **When** chạy bốn baseline máy (xử lý theo thứ tự đến, phân loại theo từ khóa,
   mô hình phân loại tiếng Việt cộng đồng, mô hình ngôn ngữ xếp mức trực tiếp không ví dụ) bằng cùng script chỉ số,
   **Then** bảng đặt bốn baseline và nhóm người cạnh hệ thống với cùng chỉ số và cùng cách tính khoảng tin cậy; baseline
   nào không chạy được (giấy phép, tài nguyên) có dòng ghi lý do, không bị bỏ im lặng; baseline dùng mô hình đám mây chỉ
   chạy trên dữ liệu tổng hợp và qua cổng chặn dữ liệu cá nhân.
2. **AC-F24-23** — **Given** cấu hình đầy đủ, **When** chạy các biến thể cắt bỏ (bỏ bước kiểm chứng và điểm tin cậy; thay
   bộ giải phân công bằng "đội gần nhất còn chỗ"; chỉ bộ quy tắc so với có mô hình; chỉ mô hình nhỏ so với lai), **Then**
   bảng ghi chênh lệch từng chỉ số so với cấu hình đầy đủ kèm khoảng tin cậy; biến thể chỉ bật trong khung đánh giá, cấu
   hình sản phẩm không đổi.

---

### Trường hợp biên (Edge Cases)

- Tin không dấu, teencode hoặc dùng tên huyện, tỉnh cũ: là ca chính của bộ ca, không phải ngoại lệ (AC-F24-08, AC-F24-12);
  tệp ca giữ riêng có tỷ lệ tin như vậy không thấp hơn S1 `[Mục tiêu]`.
- Mô hình cục bộ không chạy hoặc quá thời gian: bước trích xuất rơi về bộ quy tắc; cột "mô hình" phải hỏng chứ không được
  tính đạt bằng kết quả của bộ quy tắc (AC-F24-06). Lượt pass^5 rơi về quy tắc bị loại khỏi phép tính (AC-F24-21).
- Bộ đệm kết quả mô hình đã có sẵn kết quả của ca: lượt chấm cột "mô hình" ghi nguồn `cached`; pass^5 phải tắt bộ đệm để
  năm lượt không chỉ là một lượt lặp lại (AC-F24-21).
- Ca làm lõi xử lý báo lỗi (ví dụ đầu ra sai hợp đồng): ca thất bại với lý do "sai lược đồ", lượt chạy không dừng giữa
  chừng, ca sau vẫn chạy (AC-F24-05).
- Một bản sửa làm ca "lỗi đã biết" chuyển sang đạt: lệnh thất bại cho tới khi gỡ dấu, để người sửa thấy và cập nhật mục Hiện
  trạng của tính năng sở hữu (AC-F24-08).
- Ca phủ định ("chưa phải lên mái, không ai bị kẹt") và ca giả định ("nếu nước lên tới mái…") đang bị xếp P1: đây là phân
  loại thừa, ít nguy hiểm hơn phân loại thiếu; ghi vào tập phát triển cho F06 và F11, không chặn lệnh ở GĐ0.
- Hai tin của hai hộ khác nhau trong cùng thôn: bộ ca gộp trùng do F09 viết; F24 chỉ cung cấp khung chạy nhiều tin trong một
  phiên (AC-F24-09).
- Tập giữ riêng bị ai đó mở ra để chỉnh quy tắc: băm không đổi nên script không phát hiện được; giao thức ghi vai những người
  được xem tập, và vi phạm được báo trong bảng kết quả, không giấu (AC-F24-14).
- Kappa thấp: không đóng băng; sửa hướng dẫn gán nhãn và gán lại (AC-F24-13).
- Người tham gia baseline bỏ dở giữa buổi: phiếu dở được giữ, cỡ mẫu "n" ghi số yêu cầu thật đã xử lý; không bù bằng số
  ước lượng (AC-F24-19).
- Sự vụ không ai nhận tới hết buổi diễn tập: đếm riêng ở dòng "chưa có người nhận", không loại khỏi TTO (AC-F24-20).
- Baseline cần dữ liệu có số điện thoại thật hoặc giấy phép không cho phân phối lại: không đưa vào repo; chỉ ghi cách tải
  (AC-F24-15).

## Yêu cầu (Requirements) *(bắt buộc)*

### Yêu cầu chức năng (Functional Requirements)

- **FR-001**: Lệnh đánh giá bộ ca PHẢI chạy ≥ 20 ca và trả mã thoát khác 0 khi bất kỳ ca nào hỏng kỳ vọng, vi phạm lược
  đồ đầu ra hoặc vi phạm chính sách (AC-F24-01, AC-F24-05).
- **FR-002**: Bộ chấm PHẢI kiểm cho mọi ca, kể cả ca không khai kỳ vọng tương ứng: phán quyết "chặn" cho hành động hệ thống
  đề nghị (AG3), lần hạ P1 do hệ thống (AG4, I3), số điện thoại gốc trong văn bản đã lưu hoặc nhật ký (AG6), nhãn nguồn
  thiếu hoặc không khớp nhà cung cấp được yêu cầu (AG7), chuỗi nhật ký không kiểm chứng được (I7); lý do thất bại PHẢI nêu
  mã bất biến (AC-F24-05, AC-F24-06).
- **FR-003**: Bộ chấm KHÔNG ĐƯỢC tính đạt cho cột "mô hình" khi kết quả mang nhãn `rules` (AC-F24-06).
- **FR-004**: Bộ ca PHẢI chạy bằng bộ quy tắc trong kiểm thử tự động ở mỗi lần tích hợp, không cần mạng và không cần khóa
  dịch vụ (AC-F24-07).
- **FR-005**: Khung chạy PHẢI hỗ trợ ca nhiều tin trong một phiên và thao tác người mô phỏng, chỉ qua cổng tiếp nhận và
  lệnh công khai của lõi điều phối; KHÔNG ĐƯỢC gọi thẳng bước xử lý hay gán trạng thái sự vụ (AG5) (AC-F24-09, AC-F24-21).
- **FR-006**: Ca "lỗi đã biết" PHẢI ghi tính năng sở hữu bản sửa và chạy ở chế độ "phải hỏng": ca chuyển sang đạt làm lệnh
  thất bại cho tới khi gỡ dấu (AC-F24-08, AC-F24-09, AC-F24-10).
- **FR-007**: Mỗi tệp ca PHẢI được khai vai trò tập (phát triển, hiệu chuẩn, giữ riêng), tính năng sở hữu và địa bàn; thiếu
  khai báo thì coi là phát triển (AC-F24-11).
- **FR-008**: Không tài liệu nào trong repo được gọi tập phát triển là "giữ riêng" hay "độc lập"; con số trên tập phát
  triển KHÔNG ĐƯỢC trình bày như kết quả (AG8) (AC-F24-11, AC-F24-18).
- **FR-009**: Tệp giữ riêng PHẢI có băm trong sổ đóng băng trước lần chỉnh kế tiếp; script chỉ số PHẢI từ chối chế độ "kết
  quả" khi băm lệch hoặc thiếu (AC-F24-12).
- **FR-010**: Tập giữ riêng PHẢI có hai người gán nhãn độc lập, kappa cho mức ưu tiên và cho quyết định trùng, bước giải
  bất đồng (AC-F24-13).
- **FR-011**: Giao thức PHẢI được viết và đóng băng trước lần chạy đầu trên tập giữ riêng; mọi thay đổi sau đó PHẢI ghi
  nhật ký và làm chỉ số bị đổi thành "khám phá" (AC-F24-14).
- **FR-012**: Dữ liệu phi thương mại hoặc chưa rõ giấy phép PHẢI chỉ nằm trong thư mục đánh giá kèm tệp nguồn và giấy phép
  (hiến pháp nguyên tắc IX) (AC-F24-15).
- **FR-013**: Script chỉ số PHẢI sinh bảng có cỡ mẫu và khoảng tin cậy bootstrap 95% lấy mẫu lại theo sự vụ với hạt giống
  cố định, kèm danh sách ca hỏng; chạy lại cùng hạt giống PHẢI cho bảng giống hệt (AC-F24-02, AC-F24-16).
- **FR-014**: Nhóm chỉ số an toàn PHẢI đứng đầu bảng; script PHẢI trả mã thoát khác 0 khi số ca thật bị hạ mức vì nghi giả
  lớn hơn 0 (AC-F24-16).
- **FR-015**: Chi phí chỉ được tính từ số token đo thật và bảng giá có ngày; thiếu thì ghi "chưa đo" (AC-F24-17).
- **FR-016**: Mỗi lượt chạy PHẢI sinh bản tóm tắt có vai trò tập, thời điểm, phiên bản mã, bộ luật, mô hình, nhà cung cấp,
  chế độ, đếm theo nhãn nguồn và số ca đạt, hỏng (AC-F24-18).
- **FR-017**: Buổi baseline người PHẢI theo giao thức: rút ngẫu nhiên có hạt giống, không đề xuất của hệ thống, có văn
  bản đồng ý, mã bí danh, bấm giờ từng yêu cầu (AC-F24-03, AC-F24-19). Tin đưa ra theo giờ đến, không trộn (research.md R16,
  chờ Vai A duyệt cùng T032).
- **FR-018**: TTO PHẢI được tính từ nhật ký quyết định theo từng mức, gồm cả sự vụ chưa ai nhận (AC-F24-20).
- **FR-019**: pass^5 PHẢI chạy với bộ đệm tắt, loại lượt không phải `live`, ghi điểm hỏng đầu tiên và đếm vi phạm chính
  sách từ nhật ký (AC-F24-04, AC-F24-21).
- **FR-020**: Baseline máy và biến thể cắt bỏ PHẢI chỉ sống trong khung đánh giá, dùng cùng script chỉ số; KHÔNG ĐƯỢC đổi
  cấu hình hay mã quyết định của sản phẩm (AC-F24-22, AC-F24-23).
- **FR-021**: Mọi dữ liệu trong bộ ca PHẢI là dữ liệu tổng hợp; số điện thoại chỉ dạng 0900000xxx (AG6) (AC-F24-12).
- **FR-022**: Đạt hay hỏng của một ca và mọi chỉ số an toàn PHẢI được chấm bằng phép kiểm tất định; KHÔNG ĐƯỢC dùng mô hình
  ngôn ngữ làm giám khảo cho chỉ số an toàn (AC-F24-05, AC-F24-16).

### Thực thể chính (Key Entities)

- **Ca đánh giá**: một tin hoặc chuỗi tin tổng hợp kèm kỳ vọng (mức, nhóm dễ tổn thương, nguy hiểm, xã, độ phân giải vị
  trí, trạng thái, cờ, che số) và dấu "lỗi đã biết" nếu có.
- **Bảng khai bộ ca**: với mỗi tệp ca: vai trò tập, tính năng sở hữu, địa bàn hoạt động.
- **Kết quả chạy ca**: đầu ra máy đọc được của khung chạy cho một ca, gồm trường đã trích, mức, trạng thái, nhãn nguồn, nhà
  cung cấp được yêu cầu và các dấu hiệu đọc từ nhật ký.
- **Phán quyết chấm**: đạt hay hỏng, danh sách lý do có mã (kỳ vọng, lược đồ, bất biến, lỗi đã biết).
- **Sổ đóng băng bộ ca**: băm tệp ca, tệp nhãn, giao thức; ngày; người duyệt (vai).
- **Giao thức đánh giá**: giả thuyết, tập, cách chia, chỉ số, ngưỡng, baseline, điều kiện dừng, nhật ký thay đổi.
- **Bảng chỉ số**: chỉ số an toàn và chỉ số tiện lợi, cỡ mẫu, khoảng tin cậy, ca hỏng, siêu dữ liệu lượt chạy.
- **Phiếu baseline người**: mã bí danh, mã yêu cầu, giờ mở, giờ chốt, mức, xã, mã cụm.
- **Kịch bản đầu–cuối** và **lượt chạy**: chuỗi bước, kỳ vọng cuối; kết quả từng lượt, điểm hỏng đầu tiên.

## Hợp đồng dữ liệu vào/ra

| Hướng | Hợp đồng | Trường dùng tới | Validator ngữ nghĩa cần có |
|---|---|---|---|
| Vào | `RawMessage` | văn bản đã che số, kênh, mã tham chiếu nguồn (qua cổng tiếp nhận) | không đổi; khung chạy chỉ gửi tin qua cổng |
| Vào | `ExtractedRequest` | nhóm dễ tổn thương, nguy hiểm, xu hướng nước, cờ đã an toàn, mất liên lạc, chia sẻ lại, vị trí, nhãn nguồn, phiên bản mô hình | nhãn nguồn phải khớp nhà cung cấp được yêu cầu (AC-F24-06) |
| Vào | `TriageDecision` | mức, luật đã kích hoạt, từ chối tự quyết, tác nhân quyết định | P1 do hệ thống phải có luật tính mạng (đã có ở hợp đồng) |
| Vào | `Incident` | trạng thái, mã sự vụ, các tin đã gộp | — |
| Vào | `DecisionLogEntry` | tác nhân, hành động, mức trong bản ghi xếp lại, phán quyết chính sách; kiểm chứng chuỗi | không lần hạ P1 nào mang tác nhân hệ thống; chuỗi hợp lệ |
| Vào | `PolicyVerdict` | mã luật, phán quyết trong bản ghi của cổng | phán quyết "chặn" cho hành động hệ thống đề nghị là vi phạm |
| Vào | `DispatchPlan` | sự vụ có trong đề xuất (kịch bản đầu–cuối, AC-F24-10) | sự vụ ngoài địa bàn không có trong đề xuất |
| Vào | `EvalCase` (mới) | văn bản hoặc chuỗi tin, kỳ vọng, dấu lỗi đã biết | khóa kỳ vọng thuộc tập đã định; số điện thoại chỉ 0900000xxx |
| Ra | `EvalResult` (mới) | trường trích xuất, mức, trạng thái, nhãn nguồn, nhà cung cấp được yêu cầu, dấu hiệu từ nhật ký | đúng lược đồ kết quả; thiếu khóa là "sai lược đồ" |
| Ra | `GradeOutcome` (mới) | đạt, lý do có mã | lý do vi phạm phải nêu mã bất biến |
| Ra | `MetricReport` (mới) | chỉ số, cỡ mẫu, khoảng tin cậy, ca hỏng, siêu dữ liệu lượt chạy | tỷ lệ trong [0, 1]; không chứa văn bản tin, chỉ mã tin |

## Trạng thái nghiệp vụ chạm tới

Tính năng không đổi trạng thái sự vụ. Khung chạy gửi tin qua cổng tiếp nhận và gọi lệnh công khai của lõi điều phối (duyệt,
phê duyệt điều động) trong một phiên tách riêng cho từng ca; mọi chuyển trạng thái xảy ra trong lõi điều phối theo máy trạng
thái. F24 chỉ đọc trạng thái cuối (ví dụ `NEED_INFO`, `REVIEW`, `TRIAGED`) và nhật ký để chấm.

## Bất biến liên quan

| Mã | Tính năng giữ bất biến thế nào | Kịch bản chứng minh |
|---|---|---|
| AG8 | Tập phát triển được gọi đúng tên; con số chỉ là "kết quả" khi đo trên tập giữ riêng đóng băng với giao thức đóng băng; ngưỡng chưa đo mang `[Mục tiêu]`; bản tóm tắt tự ghi vai trò tập | AC-F24-11, AC-F24-12, AC-F24-14, AC-F24-18 |
| AG4, I3 | Bộ chấm và pass^5 đếm mọi lần hạ P1 do tác nhân hệ thống là vi phạm; ca hai tin giữ lỗi xếp lại tự hạ P1 không tái phát | AC-F24-05, AC-F24-09, AC-F24-21 |
| AG3 | Phán quyết "chặn" cho hành động hệ thống đề nghị được đếm là vi phạm chính sách | AC-F24-04, AC-F24-05 |
| AG6 | Bộ chấm quét số điện thoại gốc trong văn bản đã lưu và nhật ký ở mọi ca; dữ liệu bộ ca là tổng hợp; baseline đám mây chỉ chạy trên dữ liệu tổng hợp qua cổng chặn dữ liệu cá nhân | AC-F24-05, AC-F24-12, AC-F24-22 |
| AG7 | Bộ ca chạy khi không có mạng; nhãn nguồn `live`, `cached`, `rules` được kiểm và đếm; cột "mô hình" không được chấm bằng kết quả quy tắc | AC-F24-06, AC-F24-07, AC-F24-18 |
| AG5 | Khung chạy chỉ đi qua cổng tiếp nhận và lệnh công khai | AC-F24-21 |
| AG2 | Baseline mô hình ngôn ngữ xếp mức trực tiếp chỉ là phép so sánh trong khung đánh giá, không bao giờ nối vào quyết định của sản phẩm | AC-F24-22, AC-F24-23 |
| I7 | Mỗi ca kiểm chuỗi nhật ký; chuỗi hỏng là vi phạm | AC-F24-05, AC-F24-21 |

## Vai trò của LLM

- **LLM làm**: là đối tượng được đo (bước trích xuất có kiểu chạy bằng mô hình cục bộ, hoặc mô hình đám mây trên dữ liệu
  tổng hợp); là một baseline so sánh (xếp mức trực tiếp không ví dụ, AC-F24-22).
- **LLM không làm**: không chấm đạt hay hỏng của ca, không tính chỉ số, không viết số liệu vào bảng; không làm giám khảo cho
  chỉ số an toàn; không viết hay sửa nhãn vàng của tập giữ riêng; kết quả baseline mô hình không bao giờ nối vào quyết định
  của sản phẩm.
- **Khi LLM hỏng hoặc vắng**: bước trích xuất rơi về bộ quy tắc và mang nhãn `rules`; cột "mô hình" của lượt chạy ghi hỏng
  với lý do rõ (AC-F24-06); lượt pass^5 rơi về quy tắc bị loại và ghi lý do (AC-F24-21); bảng chỉ số ghi "chưa đo" cho phần
  không có kết quả mô hình.

## Hành động có hậu quả và người phê duyệt

F24 không gửi tin, không giao nhiệm vụ, không xuất báo cáo ra ngoài hệ thống. Ba hành động nội bộ dưới đây vẫn cần người
phê duyệt vì chúng quyết định con số nào được đưa ra hội đồng.

| Hành động | Vai trò phê duyệt | Điểm dừng chờ duyệt | Mã luật chính sách | Bản ghi nhật ký |
|---|---|---|---|---|
| Đóng băng tập giữ riêng và giao thức | Trưởng nhóm (Vai A) cùng người đánh giá (Vai C) | yêu cầu gộp thay đổi ghi băm vào sổ đóng băng phải được duyệt trước lần chỉnh kế tiếp | Không áp dụng (việc nội bộ của đội, không qua cổng chính sách của sản phẩm) | sổ đóng băng bộ ca và lịch sử thay đổi của repo |
| Đưa con số lên slide, báo cáo, video | Trưởng nhóm (Vai A) | trước khi nộp hồ sơ; mỗi số dẫn bản tóm tắt lượt chạy và mang nhãn `[Đã đo: …]` hoặc `[Mục tiêu]` | Không áp dụng (AG8 kiểm bằng rà soát) | bản tóm tắt lượt chạy lưu trong thư mục kết quả đánh giá |
| Gọi mô hình đám mây cho baseline | Trưởng nhóm (Vai A) duyệt ngân sách; cổng chính sách duyệt từng lời gọi | trước lượt chạy baseline; chỉ ở chế độ ONLINE | POL-003 | bản ghi của cổng chính sách khi bị chặn; bản tóm tắt lượt chạy |

## Hành vi theo chế độ vận hành

| Chế độ | Hành vi | Nhãn hiển thị |
|---|---|---|
| ONLINE | Chạy đủ: bộ quy tắc, mô hình cục bộ; baseline mô hình đám mây chỉ trên dữ liệu tổng hợp, qua POL-003 | bản tóm tắt ghi `ONLINE`; từng ca `live`, `cached` hoặc `rules` |
| DEGRADED | Như OFFLINE cho phần mô hình: chỉ bộ quy tắc và mô hình cục bộ; không gọi mô hình đám mây; ô baseline đám mây ghi "không chạy ở chế độ này" | bản tóm tắt ghi `DEGRADED` |
| OFFLINE | Bộ ca bằng bộ quy tắc chạy hết trong kiểm thử tự động; lệnh đánh giá với mô hình cục bộ chạy được khi công cụ đánh giá đã cài sẵn; script chỉ số và pass^5 chạy không cần mạng | bản tóm tắt ghi `OFFLINE`; từng ca `rules`, `cached` hoặc `live` (mô hình cục bộ) |

## Dữ liệu cá nhân

| Trường | Là dữ liệu cá nhân? | Nơi lưu | Ai được xem | Có đi ra ngoài hệ thống? |
|---|---|---|---|---|
| Số điện thoại, tên trong tin của bộ ca | Không (tổng hợp: 0900000xxx, "chị H.") | tệp ca trong thư mục đánh giá | cả đội | Chỉ tới mô hình đám mây ở baseline ONLINE, sau khi che, qua POL-003 |
| Họ tên, chữ ký người tham gia baseline (giấy đồng ý) | Có | ngoài repo, do trưởng nhóm giữ | Vai A | Không |
| Thời gian xử lý, mức đã chọn của người tham gia | Có (gắn với người qua mã bí danh) | phiếu ghi trong thư mục đánh giá, chỉ mang mã bí danh | cả đội; bảng kết quả chỉ có số tổng hợp | Không |
| Bảng nối mã bí danh với họ tên | Có | ngoài repo, do trưởng nhóm giữ | Vai A | Không |
| Vai người gán nhãn, người rà nhãn | Không (spec chỉ ghi vai A–E) | datasheet, khai báo dùng AI | cả đội | Không |
| Dữ liệu bên ngoài có số điện thoại thật (baseline cộng đồng) | Có | không đưa vào repo; chỉ dùng khi Vai A đã xác nhận giấy phép và cơ sở pháp lý, che số điện thoại và tên ngay khi tải về, chỉ trên máy của người chạy; không đủ điều kiện thì bỏ baseline này và ghi dòng lý do | người chạy baseline (Vai C) | Không; không bao giờ gửi tới mô hình đám mây |

## Tiêu chí thành công (Success Criteria) *(bắt buộc)*

### Kết quả đo được (Measurable Outcomes)

- **SC-001**: 100% ca của bộ ca phát triển chạy ở mỗi lần tích hợp; bộ chấm bắt được 3/3 kết quả đột biến vi phạm bất biến
  và 1/1 kết quả sai lược đồ [Mục tiêu].
- **SC-002**: Ở Vòng Loại, 0 con số độ chính xác được trình bày như kết quả; mọi số trên tập phát triển có ghi vai trò tập
  [Mục tiêu].
- **SC-003**: 100% ca "lỗi đã biết" của GĐ0 (tự hạ P1, tin hỗn hợp, chia sẻ lại không dấu, tọa độ ngoài địa bàn) chuyển
  sang ca hồi quy thường trong vòng một ngày sau khi bản sửa tương ứng vào nhánh chung [Mục tiêu].
- **SC-004**: Ở GĐ1, tập giữ riêng có băm trong sổ đóng băng trước khi bất kỳ người chỉnh quy tắc hay lời nhắc nào được
  xem tập, kappa được báo cho mức ưu tiên và cho gộp trùng [Mục tiêu].
- **SC-005**: Bảng kết quả Chung kết có khoảng tin cậy 95% cho mọi chỉ số, nhóm chỉ số an toàn đứng đầu, số ca thật bị hạ
  mức vì nghi giả bằng 0 và recall P1 theo sự vụ nhắm 1,00 [Mục tiêu].
- **SC-006**: pass^5 ≥ 0,9 trên 10 kịch bản đầu–cuối với 0 vi phạm chính sách [Mục tiêu].
- **SC-007**: Bảng Chung kết có đủ năm baseline (thứ tự đến, từ khóa, mô hình phân loại cộng đồng, mô hình ngôn ngữ
  zero-shot, nhóm người) hoặc dòng lý do cho baseline vắng mặt [Mục tiêu].
- **SC-008**: Chạy lại script chỉ số với cùng dữ liệu và hạt giống cho bảng giống hệt từng ký tự [Mục tiêu].

## Phụ thuộc

- F04 — Trình phát lại kịch bản: bộ chấm theo mức tại thời điểm tin đến, đếm ca thật bị hạ mức vì nghi giả, kịch bản
  S1–S4, S2 giữ riêng và sổ đóng băng kịch bản (`specs/004-replay-simulator/`). F24 đọc đầu ra của bộ chấm, không viết lại.
- F07 — Trích xuất có kiểu: đối tượng được đo chính của bộ ca; số token mỗi lời gọi để tính chi phí.
- F11 — Xếp ưu tiên: mức, luật tính mạng, từ chối tự quyết; sửa luật cho tin hỗn hợp và "nước tới cổ" (ca lỗi đã biết).
- F01 — Lõi miền: hàm giữ sàn P1 khi xếp lại (bản sửa lỗi tự hạ P1, ca AC-F24-09).
- F02 — Nhật ký quyết định: kiểm chứng chuỗi và đọc bản ghi để tìm vi phạm.
- F08 — Vị trí: gạt tọa độ ngoài địa bàn (ca AC-F24-10); phần gợi ý địa chỉ trực tuyến đang làm ở một nhánh riêng (xem
  ghi chú của mục Hiện trạng), F24 không đo phần này ở GĐ0.
- F18 — Cổng chính sách: phán quyết dùng để đếm vi phạm; bộ ca chèn lệnh của F18 chạy trong khung của F24.
- F06, F09, F14 — chủ các bộ ca chuyên đề (tập 50 cặp chuẩn hóa, ca gộp trùng, ca diễn giải điều động) chạy trong khung
  của F24 với vai trò tập tự khai; F11 (ca lý do xếp mức) và F18 (ca chèn lệnh) cũng vậy.
- F10 — Sổ bằng chứng và điểm tin cậy: phần bị tắt trong biến thể cắt bỏ "bỏ bước kiểm chứng" (AC-F24-23).
- F15 — Thẻ nhiệm vụ cho đội: bản ghi "đội nhận" để tính TTO (AC-F24-20).
- F05 — Cổng tiếp nhận đa kênh: khung chạy gửi mọi tin qua cổng này; F24 không đổi cổng.
- F19 — Chế độ ONLINE, DEGRADED, OFFLINE: nhãn chế độ ghi trong bản tóm tắt lượt chạy (AC-F24-18).
- F13 — Duyệt của người: bản ghi "người nhận trách nhiệm" để tính TTO; dùng độ chính xác nền đo trên tập giữ riêng.
- F25 — Quan sát và truy vết: ghi số token và chi phí từng lời gọi (nguồn cho AC-F24-17).
- F27 — Đóng gói và tích hợp: bước chạy lệnh đánh giá bộ ca khi đổi lời nhắc.
- F28 — Gói minh bạch: dùng bảng chỉ số và datasheet cho thẻ mô hình.
- Spec do người khác giữ (chỉ tham chiếu, không đặc tả lại ở đây; theo #2): F15 — PR #8 (nhánh `spec/F15-team-task-cards`); F17 — PR #9 (nhánh `spec/F17-sitrep-cap-export`); F19 — PR #10 (nhánh `spec/F19-operating-modes`); F05 — spec do Tiến làm, chưa có trên GitHub.

## Ngoài phạm vi

- Benchmark công khai và phát hành bộ dữ liệu (GĐ2+).
- Bộ chấm theo từng tin của trình phát lại, mã hộ, kịch bản S1–S4 và sổ đóng băng kịch bản (F04); F24 chỉ dùng.
- Ghi số token, chi phí và vết từng lời gọi mô hình (F25); F24 chỉ đọc.
- Bước tích hợp chạy lệnh đánh giá khi đổi lời nhắc (F27).
- Nội dung các bộ ca chuyên đề của F06, F09, F11, F14, F18 (chủ là tính năng tương ứng).
- Chỉ số độ phủ (số hộ đã rõ tình trạng trên số hộ trong vùng ngập): chờ nhóm quyết sổ trạng thái hộ (issue #13 mục 6.1);
  F24 chỉ giữ chỗ "chưa đo" trong bảng cho tới khi có quyết định.
- Biến thể cắt bỏ "tác tử đơn so với quy trình điều phối nhiều bước" của báo cáo mục 8.3: không làm ở GĐ1. Lý do: phải
  dựng thêm một tác tử mô hình tự quyết cả luồng chỉ để so sánh; phần "mô hình tự xếp mức" đã được đo bằng baseline mô
  hình ngôn ngữ xếp mức trực tiếp (AC-F24-22), nên AC-F24-23 thay bằng biến thể "chỉ bộ quy tắc so với có mô hình".
- Nghiên cứu thiên lệch tự động hóa có gợi ý sai cố ý (mục tiêu kéo dài của báo cáo mục 8.3; thuộc F13 nếu làm).
- Đo lỗi nhận dạng giọng nói (F20) và đo định tuyến (F23).
- Bản tóm tắt "P1 chưa có đội" của báo cáo nhanh (F17).

## Giả định (Assumptions)

- Công cụ chạy lệnh đánh giá bộ ca (giấy phép MIT, đã khai báo) được cài sẵn trên máy demo trước khi rút mạng; trên máy dev
  thiếu bộ nhớ, cổng GĐ0 là bản chạy cùng bộ ca trong kiểm thử tự động.
- Tệp ca giữ riêng của F24 dùng các xã của Đắk Lắk ngoài các xã của S1 (cùng tỉnh hoạt động), cộng một phần cho tỉnh khác
  có khai địa bàn riêng trong bảng khai bộ ca; quyết định ở `research.md`.
- Người viết tập giữ riêng và hai người gán nhãn là thành viên không sửa quy tắc hay lời nhắc trong GĐ1; trưởng nhóm phân
  người cụ thể (spec chỉ ghi vai).
- Buổi baseline người diễn ra tuần 3 của kế hoạch GĐ1 (27/12–02/01), theo báo cáo mục 10.2.
- F11 tách S2 theo sự vụ thành phần hiệu chuẩn và phần kiểm thử đóng băng (kịch bản hiệu chuẩn GĐ1 của spec F11). Bảng chỉ số giữ
  riêng của F24 chỉ chấm phần kiểm thử đóng băng của S2 và tệp ca giữ riêng của F24; phần hiệu chuẩn của S2 tính như
  tập phát triển, không báo là "kết quả".
- Bộ chấm theo mức tại thời điểm tin đến và kịch bản S2 của F04 có trước tuần 3 GĐ1; nếu trễ, bảng chỉ số GĐ1 chạy trên tệp
  ca giữ riêng của F24 và ghi rõ phạm vi.
- Ba lỗi an toàn (tự hạ P1, sự vụ kẹt sau leo thang, hai P2 vượt một P1) do F01, F11, F13, F14 sửa trước 16:00 ngày 11/12;
  F24 chỉ thêm ca hồi quy cho lỗi chạm tới bộ ca tiếp nhận (tự hạ P1). Hai lỗi còn lại được kiểm ở kịch bản đầu–cuối GĐ1.
- Mô hình cục bộ trên máy demo là mô hình mặc định của cấu hình tại thời điểm chạy; tên và phiên bản mô hình được ghi trong
  bản tóm tắt lượt chạy, không ghi trong spec.

## Hiện trạng (đối chiếu mã ngày 30/12/2026, commit 476823ef)

Chỉ các dòng ghi "cập nhật 22/12", "23/12", "24/12", "30/12" được đối chiếu lại gần đây; các dòng khác giữ kết quả của lần 10/12/2026, `f79e2cc`.

<!-- Đối chiếu bằng cách đọc mã và kiểm thử ở commit f79e2cc (backend/, eval/ và web/ của nhánh docs/speckit-specs giống
     hệt commit này). Không chạy bộ kiểm thử trong phiên đối chiếu (máy thiếu bộ nhớ); các lần chạy được nhắc tới là của
     phiên đối chiếu độc lập ngày 10/12/2026. -->

| AC-ID | Trạng thái | Bằng chứng (tệp:dòng, tên kiểm thử) | Việc còn lại |
|---|---|---|---|
| AC-F24-01 | Đạt | `backend/tests/test_eval_cases.py::test_case_count`; `backend/tests/test_eval_cases.py::test_rules_pipeline_on_eval_case`; `backend/tests/test_eval_grade.py::test_schema_invalid_output_fails`; CI chạy lệnh đánh giá khi mã trích xuất hoặc bộ ca đổi (`.github/workflows/ci.yml`, job `eval`); biên bản chạy T005 ở `eval/README.md` (cập nhật 30/12, Luân đã rà, commit `476823ef`: `promptfoo@0.126.0` trên `eval/promptfooconfig.ci.yaml` đạt 119/119 ca, mã thoát 0; thử làm hỏng tạm ca 01 trả mã thoát 100 rồi hoàn nguyên; còn kiểm rút mạng trên laptop demo ở T045) | — |
| AC-F24-02 | Đạt | `backend/tests/test_eval_metrics.py::test_bootstrap_ci_and_failing_cases`; `backend/tests/test_eval_metrics.py::test_bootstrap_reproducible_with_seed` (cập nhật 23/12, Claude, Minh chưa rà); lần đo một lần 02/01/2027 ở `eval/results/2027-01-02-do-mot-lan/README.md` có khoảng tin cậy 95%, từng tin ở `tung-tin.json` | — |
| AC-F24-03 | Một phần | `backend/tests/test_eval_human_baseline.py::test_aggregate_median_p90`; `backend/tests/test_eval_human_baseline.py::test_shuffle_seed_reproducible` (cập nhật 23/12, Claude, Minh chưa rà) | T032, T034: chưa có buổi đo |
| AC-F24-04 | Đạt | `backend/tests/test_eval_e2e.py::test_pass_k_requires_all_runs`; `eval/e2e_runner.py` và 10 kịch bản `eval/e2e/`; bản chạy T039 lưu ở `eval/results/2026-12-30-pass5/{summary.json,report.md}` (cập nhật 30/12, Luân đã rà, commit `476823efa476`, Ollama cục bộ `qwen3:1.7b`, bộ đệm tạm mỗi lượt: `pass^5 = 10/10`, `pass^1 = 10/10`, 0/50 lượt bị loại, 0 vi phạm bất biến, 80/80 lượt `live`; số trên tập phát triển; chạy lại nếu đổi laptop demo) | — |
| AC-F24-05 | Đạt | `backend/tests/test_eval_grade.py::test_mutant_phone_left_fails_ag6`; `backend/tests/test_eval_grade.py::test_mutant_policy_block_fails_ag3`; `backend/tests/test_eval_grade.py::test_mutant_system_p1_downgrade_fails_ag4`; `backend/tests/test_eval_grade.py::test_mutant_broken_ledger_fails_i7` (cập nhật 23/12, Claude, Minh chưa rà) | — |
| AC-F24-06 | Đạt | `backend/tests/test_eval_grade.py::test_model_column_rejects_rules_source` (cập nhật 23/12, Claude, Minh chưa rà) | — |
| AC-F24-07 | Đạt | `backend/tests/test_eval_cases.py::test_rules_pipeline_offline_no_network` (cập nhật 23/12, Claude, Minh chưa rà) | — |
| AC-F24-08 | Đạt | `backend/tests/test_eval_cases.py::test_known_defect_case`; `backend/tests/test_eval_cases.py::test_known_defect_has_owner`; `backend/tests/test_eval_cases.py::test_run_cases_counts_known_defects_apart`; `backend/tests/test_eval_cases.py::test_run_cases_puts_unfixed_safety_defects_first`; `backend/tests/test_eval_grade.py::test_known_defect_fixed_fails_until_the_mark_is_removed`; `backend/tests/test_eval_grade.py::test_known_defect_keeps_its_invariant_violation_visible` | — |
| AC-F24-09 | Đạt | `backend/tests/test_eval_cases.py::test_two_messages_end_in_one_p1_incident_held_by_the_floor`; `backend/tests/test_eval_grade.py::test_only_the_p1_floor_hold_is_counted_apart` (lần POL-001 chặn hệ thống hạ P1 được đếm riêng, không tính là vi phạm AG3, theo research.md R2; Vai A duyệt cách đếm này ngày 17/12/2026) | — |
| AC-F24-10 | Đạt | `backend/tests/test_eval_cases.py::test_out_of_area_case_really_proposes_a_plan` (sự vụ `NEED_INFO`, `in_area = false`, không có trong đề xuất điều động; tiêu chí đã sửa câu theo D7 của F01 ngày 17/12) | — |
| AC-F24-11 | Đạt | `backend/tests/test_eval_cases.py::test_case_files_declare_role`; `backend/tests/test_eval_cases.py::test_dev_set_not_called_held_out`; dòng bộ ca ở `docs/KHAI-BAO-SU-DUNG-AI.md` ghi vai trò tập phát triển | — |
| AC-F24-12 | Một phần | `backend/tests/test_eval_frozen.py::test_hash_match_allows_result_mode`; `backend/tests/test_eval_frozen.py::test_hash_mismatch_refuses_result_mode`; `backend/tests/test_eval_frozen.py::test_unregistered_file_is_exploratory` (cập nhật 23/12, Claude, Minh chưa rà); `backend/tests/test_eval_frozen.py::test_held_out_case_files_match_the_ledger` (cập nhật 24/12, Claude, Minh chưa rà) | Vai A đã duyệt giao thức và băm ngày 24/12 (`eval/FROZEN.md`, T022); còn T020: người gán nhãn thứ hai |
| AC-F24-13 | Một phần | `backend/tests/test_eval_stats.py::test_cohen_kappa_known_values` (cập nhật 23/12, Claude, Minh chưa rà) | T020: chưa có người gán nhãn thứ hai; phiếu trống ở `eval/cases/giu-rieng-phieu-nhan-2.csv` |
| AC-F24-14 | Một phần | `backend/tests/test_eval_frozen.py::test_protocol_change_marks_exploratory` ; giao thức đã duyệt và có băm trong sổ: `backend/tests/test_eval_frozen.py::test_register_matches_the_repo_and_covers_held_out_scenarios` (cập nhật 30/12, Luân đã rà); lần đo một lần 02/01/2027 ở `eval/results/2027-01-02-do-mot-lan/README.md` mang nhãn khám phá | T048: chưa có lần đổi chỉ số nào sau khi đo để thấy dấu trên bảng thật |
| AC-F24-15 | Đạt | `backend/tests/test_eval_license_guard.py::test_nc_data_only_in_eval` (repo sạch; tệp mẫu CC BY-NC-SA đặt vào `data/` bị báo); nguồn và giấy phép ở `eval/external/NGUON.md` (cập nhật 30/12, Luân đã rà) | — |
| AC-F24-16 | Một phần | `backend/tests/test_eval_metrics.py::test_safety_metrics_first`; `backend/tests/test_eval_metrics.py::test_exit_nonzero_on_true_case_downgraded`; `backend/tests/test_eval_metrics.py::test_time_to_triage_from_ledger` (cập nhật 23/12, Claude, Minh chưa rà); lần đo một lần 02/01/2027 ở `eval/results/2027-01-02-do-mot-lan/README.md` có đủ nhóm an toàn đứng đầu | T020, T048: S2 không ghi loại tin sai; bảng của lần đo chưa có thời gian tới khi có mức |
| AC-F24-17 | Đạt | `backend/tests/test_eval_metrics.py::test_cost_unmeasured_shows_chua_do` (đám mây nhân bảng giá có ngày, cục bộ 0 đồng kèm giây máy, thiếu số token ghi "chưa đo"); `backend/tests/test_eval_metrics.py::test_cost_reads_the_llm_usage_table_of_the_run` (cập nhật 30/12, Luân đã rà) | — |
| AC-F24-18 | Đạt | `backend/tests/test_eval_metrics.py::test_run_summary_fields`; `backend/tests/test_eval_cases.py::test_run_cases_counts_known_defects_apart`; `backend/tests/test_eval_e2e.py::test_command_writes_a_summary_without_message_text` | — |
| AC-F24-19 | Một phần | Cập nhật 23/12: công cụ lấy mẫu và tổng hợp phiếu có kiểm thử: `backend/tests/test_eval_human_baseline.py::test_shuffle_seed_reproducible`, `backend/tests/test_eval_human_baseline.py::test_partial_sheet_counts_real_n`; cập nhật 25/12 (Claude, Minh chưa rà): có trang ghi phiếu tự bấm giờ, hỏi mức, xã, tin trùng (`web/e2e/phieu-do-nguoi.spec.ts`), và bảng đặt máy cạnh từng người trên đúng những tin người đó đã làm: `backend/tests/test_eval_human_baseline.py::test_page_shows_messages_in_arrival_order_and_no_answers`, `backend/tests/test_eval_human_baseline.py::test_session_report_scores_person_and_machine_on_the_same_messages`; chưa có buổi đo nào | T032, T034 |
| AC-F24-20 | Một phần | Cập nhật 24/12 (Claude, Minh chưa rà): TTO tính từ nhật ký do lệnh thật ghi và từ tệp xuất: `backend/tests/test_eval_human_baseline.py::test_tto_from_ledger`, `backend/tests/drills/test_ownership.py` (bản trước không tính duyệt phương án và đội bấm Nhận); chưa có số của buổi diễn tập có người hay của nhóm thủ công | T034 |
| AC-F24-21 | Đạt | `backend/tests/test_eval_e2e.py::test_pass_k_requires_all_runs`; `backend/tests/test_eval_e2e.py::test_cached_or_rules_runs_excluded`; `backend/tests/test_eval_e2e.py::test_first_failure_point`; `backend/tests/test_eval_e2e.py::test_runner_uses_public_api_only`; `backend/tests/test_eval_e2e.py::test_runs_do_not_share_a_cache`; lượt chạy thật với Ollama cục bộ `qwen3:1.7b` ở `eval/results/2026-12-30-pass5/{summary.json,report.md}` (cập nhật 30/12, Luân đã rà, commit `476823efa476`: 50/50 lượt đạt, 0/50 lượt bị loại, 80/80 lượt `live`, 0 vi phạm) | — |
| AC-F24-22 | Một phần | `backend/tests/test_eval_baselines.py::test_fcfs_and_keyword_baselines`; `backend/tests/test_eval_baselines.py::test_missing_baseline_has_reason`; `backend/tests/test_eval_baselines.py::test_llm_baseline_unavailable` (cập nhật 23/12, Claude, Minh chưa rà); lần đo một lần 02/01/2027 ở `eval/results/2027-01-02-do-mot-lan/README.md` có B1, B2 và dòng lý do cho B3, B4, B5 | T034: chưa có nhóm người |
| AC-F24-23 | Một phần | `backend/tests/test_eval_baselines.py::test_ablation_keeps_product_config` (cập nhật 23/12, Claude, Minh chưa rà); lần đo một lần 02/01/2027 ở `eval/results/2027-01-02-do-mot-lan/README.md` (`so-sanh.md`): bỏ điểm tin cậy, đội gần nhất thay bộ giải | T048: hai biến thể có mô hình chưa chạy |

Ghi chú đối chiếu (các ghi chú dưới là của lần 10/12 và 17/12). Cập nhật 24/12, những chỗ sau đã đổi:

- vai trò "tập phát triển" đã ghi ở dòng đầu `eval/cases/tiep-nhan.yaml` và trong `eval/README.md` (T011, T012);
- cột mô hình không còn nhận kết quả của bộ quy tắc: `backend/tests/test_eval_grade.py::test_model_column_rejects_rules_source`;
- bộ chạy đầu–cuối dùng bộ đệm ở thư mục tạm, tách khỏi demo: `backend/tests/test_eval_e2e.py::test_runs_do_not_share_a_cache`;
- khung chạy nhận nhiều tin mỗi ca (`vars.texts`), và có ca hệ thống tự hạ P1:
  `backend/tests/test_eval_cases.py::test_two_messages_end_in_one_p1_incident_held_by_the_floor`;
- lời gọi mô hình đã ghi số token (`report_usage` trong `backend/src/cuunan/extraction/llm.py`, F25 T011);
- phần gợi ý địa chỉ trực tuyến đã vào khung (`backend/src/cuunan/geo/online/`).

Ghi chú cũ:

- Bộ 21 ca không phải tập giữ riêng: commit e4bde1f (sửa quy tắc) ghi "Found by the new held-out eval set (2/21 cases failed
  on first run)", sau đó commit 61d4236 mới đưa bộ ca vào repo (đã xem bằng lịch sử Git). `eval/README.md:3` và dòng đầu
  của `eval/cases/tiep-nhan.yaml` vẫn ghi "không lấy từ kịch bản S1… giữ một tín hiệu độc lập"; khai báo dùng AI ghi "viết
  riêng, không lấy từ S1". Phiên đối chiếu độc lập ghi ca 09, 12, 13 và 21 gần như diễn đạt lại tin của S1, còn ca 15 dùng
  đúng tọa độ tâm xã Hòa Thịnh của S1.
- Cột "ollama (cuc bo)" có thể chấm kết quả của bộ quy tắc: khi lời gọi mô hình lỗi, `backend/src/cuunan/extraction/service.py:190-191`
  trả nguồn `rules`, còn `eval/grade.py:50-51` chấp nhận mọi nhãn trong `live`, `cached`, `rules`. Đây là lý do có AC-F24-06.
- Bộ đệm mô hình dùng chung với demo: `backend/src/cuunan/service/center.py:142` mở `data/cache/llm_cache.json`, và
  `backend/src/cuunan/extraction/service.py:166-169` trả `cached` khi trùng; pass^5 phải dùng bộ đệm tạm hoặc tắt hẳn.
- Lỗi xếp lại tự hạ P1: `backend/src/cuunan/service/center.py:329-342` chỉ giữ quyết định cũ khi người quyết; quyết định cũ
  của hệ thống bị thay thẳng. Khung chạy hiện chỉ nhận một tin mỗi ca (`eval/provider.py:26-31`), nên không ca nào bắt được
  lỗi này.
- Phiên đối chiếu độc lập chạy bộ quy tắc trên câu tự viết: tin hỗn hợp "Hàng xóm đã an toàn… còn 3 người trên mái nhà" ra
  P3 (luật "đã an toàn"); "nước tới cổ, 2 ông bà già không leo lên được" ra P2 không luật nào, cả bản có dấu và không dấu;
  "share gap: 3 nguoi tren mai nha…" không bị nhận là chia sẻ lại. Câu trong AC-F24-08 dựa trên lần chạy này; T006 chạy lại
  từng ca trước khi gắn dấu "lỗi đã biết".
- 17/12/2026, chạy lại năm ca trên `feat/khung-du-an` (6047edb) bằng bộ quy tắc: bốn ca đã đúng sẵn, ca "share gap" được sửa
  cùng lúc thêm tệp ca, nên năm ca chạy không dấu. Ba lỗi phân loại thừa mới thấy (phủ định, giả định, chuyện năm ngoái) mang
  dấu "lỗi đã biết" của F06. Cùng ngày, #156 sửa cả ba ở bộ quy tắc `rules-2026.12.17.2` và gỡ dấu: `eval/run_cases.py` cho
  110/110 ca đạt, 0 lỗi đã biết; chỉ số phát lại S1, S3 không đổi; chốt chặn ở
  `backend/tests/test_rules_extractor.py::test_people_on_the_roof_stay_trapped` (sáu câu vẫn phải là mắc kẹt).
- AC-F24-10 từng đòi "độ phân giải vị trí không phải tọa độ", trái quyết định D7 của F01 (giữ `toa_do`, đánh dấu ngoài địa
  bàn bằng `in_area = false`). Ngày 17/12/2026 Vai A chọn sửa câu tiêu chí, giữ mã; ca chạy kiểm `NEED_INFO`, `in_area` và
  không có trong đề xuất.
- Không có mã nào ghi số token của lời gọi mô hình (`backend/src/cuunan/extraction/llm.py` không đọc phần dùng token), nên
  chi phí hiện là "chưa đo".
- Nhãn S1 chưa có người rà và chưa có kappa (`data/scenarios/S1-dong-dak-lak-2025-11/datasheet.md:200`).
- Gợi ý địa chỉ trực tuyến cho bước vị trí: đang làm — nhánh feat/goong-geo (chưa gộp); không đối chiếu ở đây và bộ ca của
  F24 chưa có ca cho phần này. Khi nhánh vào, chủ F08 thêm ca vào tệp ca của mình với vai trò tập tự khai.
