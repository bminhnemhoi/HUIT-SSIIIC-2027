# F28 — Gói minh bạch và tuân thủ

<!--
  Spec của F28 theo mẫu dự án (.specify/templates/overrides/spec-template.md).
  Quy ước: docs/FEATURES.md mục 5. Tự kiểm: python tools/check_specs.py --strict specs/028-transparency-pack
  Spec không chứa tên công nghệ; công nghệ và đường dẫn mã nằm ở plan.md (trừ mục "Hiện trạng").
-->

**Mã tính năng**: F28
**Mô-đun**: M7 (Lớp Tin cậy: quản trị, an toàn, tuân thủ)
**Giai đoạn**: GĐ1
**Cỡ**: M
**Vai phụ trách**: Vai A (trưởng nhóm, sản phẩm, pháp lý: DPIA, hồ sơ tự phân loại, chính sách lưu giữ, khai báo AI, duyệt ngoại lệ giấy phép và mọi con số đưa vào thẻ mô hình); phối hợp Vai B (lệnh sinh gói, đọc nhật ký, bước kiểm trong quy trình tích hợp), Vai C (thẻ mô hình, số đo từ bộ khung đánh giá), Vai E (datasheet, kiểm thử của gói), Vai D (ghi công nền bản đồ, phụ thuộc của bàn trực)
**Chủ spec**: Tiến (theo #2) — bản nháp do Minh chuẩn bị để Tiến dùng hoặc sửa
**Nhánh spec**: `docs/speckit-specs`
**Thư mục**: `specs/028-transparency-pack/`
**Ngày tạo**: 2026-12-10
**Trạng thái**: Nháp
**Đầu vào**: `docs/FEATURES.md` mục 1 (F02, F18, F24 → F28), mục 2 (dòng F28: GĐ0 "Không"; GĐ1 "Thẻ mô hình, datasheet, nháp DPIA"; GĐ2+ "Hồ sơ tự phân loại AI hoàn chỉnh"), mục 3 (F28); hiến pháp `.specify/memory/constitution.md` (nguyên tắc I, VI, VII, VIII, IX, X, XI); ADR-0007 (giấy phép), ADR-0008 (nhật ký); `docs/kien-truc/README.md` mục 2, 7, 8; đề án `docs/DE-AN-SAN-PHAM.md` mục M7 và 9.1 (ma trận tuân thủ); báo cáo dự án mục 9.3, 9.6, 10.2 và 13; bản idea thống nhất (issue #13) mục 5, 6.2, 6.3 (pháp lý về vị trí và bên thứ ba), 8, 9, 10 (dòng F28: khai báo dịch vụ bản đồ trong nước; hợp đồng xử lý dữ liệu); `docs/KHAI-BAO-SU-DUNG-AI.md`; `data/scenarios/S1-dong-dak-lak-2025-11/datasheet.md`; danh sách lỗi đã biết ngày 10/12/2026

## Tóm tắt

F28 gom các hồ sơ chứng minh [Tên dự án] làm đúng điều nó nói, ở dạng người ngoài đội kiểm được: bảng phụ thuộc kèm
giấy phép SPDX cho từng gói; thẻ mô hình; datasheet cho từng bộ dữ liệu; bản nháp đánh giá tác động xử lý dữ liệu cá
nhân (DPIA); bản nháp hồ sơ tự phân loại AI theo Luật Trí tuệ nhân tạo 134/2025/QH15; chính sách lưu giữ; và khai báo sử
dụng AI. Người dùng là trưởng nhóm (Vai A) khi BTC kiểm mã nguồn hay giám khảo hỏi về pháp lý, hội đồng giám khảo, và cơ
quan đối tác thí điểm (Ban Chỉ huy Phòng thủ dân sự xã). Phần nào sinh được thì sinh tự động từ tệp khóa phụ thuộc, từ
nhật ký quyết định (`DecisionLogEntry`, chỉ đọc) và từ bảng chỉ số của bộ khung đánh giá (F24), để hồ sơ không lệch khỏi
mã. Phần còn lại viết tay nhưng có bước kiểm tự động: mọi trường dữ liệu có dòng trong DPIA, mọi con số trong thẻ mô hình
có nguồn, mọi bộ dữ liệu có datasheet, khai báo AI khớp với mã.

F28 chỉ có phạm vi GĐ1 (Chung kết 08/01/2027): `docs/FEATURES.md` mục 2 ghi GĐ0 "Không", nên spec không có story [GĐ0].
Riêng khai báo sử dụng AI hiện có ba câu sai với mã (mục Hiện trạng), trong khi thể lệ cho BTC quyền kiểm mã và việc
dùng AI. Vì vậy `tasks.md` có ba việc nhỏ trước 16:00 ngày 11/12/2026 ở phase Chuẩn bị: viết kiểm thử đối chiếu khai báo
với mã, sửa các câu sai, và một trang mục lục ghi trung thực những gì đã có và những gì để GĐ1.

Đối chiếu mã ngày 10/12/2026 (commit f79e2cc): đã có khai báo AI với bảng phụ thuộc viết tay gộp theo nhóm; bước kiểm
giấy phép trong quy trình tích hợp chặn gói cấm ở nhóm sản phẩm (F27 sở hữu bước này); datasheet của kịch bản S1; nhật
ký ghi phiên bản bộ quy tắc trên mọi bản ghi và phiên bản mô hình trên bản ghi trích xuất, xếp mức. Chưa có: bảng phụ thuộc đủ mọi gói với mã SPDX, thẻ
mô hình, DPIA, hồ sơ tự phân loại, chính sách lưu giữ, datasheet cho dữ liệu tham chiếu và tệp ca đánh giá. Giá trị đo
được: tỷ lệ gói có mã SPDX, số con số trong thẻ mô hình thiếu nguồn, số trường dữ liệu chưa có dòng trong DPIA, số luồng
dữ liệu cá nhân thật ra nước ngoài; mọi ngưỡng gắn `[Mục tiêu]`.

## Clarifications

### Phiên 2026-12-10

- H: Tiêu chí 1 đòi "bảng phụ thuộc kèm giấy phép SPDX cho mọi gói trong `backend/` và `web/`, không gói nào thuộc nhóm
  bị cấm". "Mọi gói" gồm những gói nào, mã SPDX lấy ở đâu khi gói không khai mã chuẩn, và "không gói nào bị cấm" xét
  cho nhóm nào? → Đ: "Mọi gói" là mọi gói trong hai tệp khóa phụ thuộc (máy chủ và bàn trực), kể cả phụ thuộc bắc cầu,
  chia ba nhóm: sản phẩm (đi vào bản chạy), tùy chọn (nhóm mở rộng mô hình đám mây của máy chủ) và phát triển (chỉ trên
  máy lập trình và quy trình tích hợp). Mã SPDX lấy từ biểu thức giấy phép khai trong siêu dữ liệu của gói; gói chỉ khai
  nhãn phân loại hay văn bản tự do thì đổi sang mã SPDX qua một bảng ánh xạ viết tay do Vai A duyệt; không ánh xạ được
  thì ghi "chưa xác định" và xếp vào nhóm cần duyệt, không đoán. "Không gói nào thuộc nhóm bị cấm" xét cho nhóm sản phẩm
  và nhóm tùy chọn theo ADR-0007; nhóm phát triển vẫn liệt kê để minh bạch nhưng công cụ phát triển không đi vào sản phẩm
  nên không chặn (ADR-0007, mục "Ngoại lệ có điều kiện"). Ảnh dịch vụ hạ tầng không phải "gói": bảng giấy phép ảnh do F27
  làm (tiêu chí 15 của F27); trọng số mô hình khai ở thẻ mô hình. Căn cứ: ADR-0007; báo cáo dự án mục 13 ("Bảng giấy phép
  phụ thuộc… không còn AGPL/GPL/NC"); bộ kiểm giấy phép và bước tích hợp hiện có chỉ xét nhóm sản phẩm, không kèm nhóm
  tùy chọn (mục Hiện trạng).
- H: Tiêu chí 3 đòi DPIA ghi "luồng dữ liệu ra nước ngoài (bằng 0)". Đếm cái gì, khi đã có những kênh chỉ chạy ở ONLINE:
  mô hình ngôn ngữ đám mây (máy chủ ở nước ngoài) và dịch vụ bản đồ, địa chỉ trong nước có máy chủ ở Việt Nam và
  Singapore (đang làm — nhánh tích hợp bản đồ, tên nhánh ở plan.md)? → Đ: Con số bằng 0 là số luồng mang **dữ liệu cá nhân thật** tới máy chủ
  ngoài lãnh thổ Việt Nam, xét ở cả ONLINE, DEGRADED và OFFLINE. DPIA vẫn liệt kê **mọi** kênh ra khỏi máy chủ có thể có,
  kể cả kênh chỉ mang văn bản đã che hoặc dữ liệu tổng hợp, với chế độ bật, nơi đặt máy chủ nhận, dữ liệu đi qua, biện
  pháp chặn và kiểm thử chứng minh. Kênh nào có thể mang dữ liệu cá nhân thật ra nước ngoài thì mặc định tắt và chỉ dùng
  dữ liệu tổng hợp cho tới khi đơn vị sử dụng ký hợp đồng xử lý dữ liệu và hồ sơ chuyển dữ liệu ra nước ngoài. Căn cứ:
  đề án mục 9.1 (che dữ liệu cá nhân trước mọi dịch vụ nước ngoài nên không phát sinh chuyển dữ liệu cá nhân) và chỉ số
  "0 bản ghi dữ liệu cá nhân thô gửi tới API nước ngoài"; issue #13 mục 6.3 (Luật 91/2025/QH15 Điều 37 khoản 2 điểm a;
  Nghị định 356/2025/NĐ-CP Điều 7 khoản 1); hiến pháp nguyên tắc VIII; AG6.
- H: Tiêu chí 2 đòi mọi con số trong thẻ mô hình "hoặc là kết quả đo trên tập đóng băng có dẫn nguồn, hoặc mang nhãn
  `[Mục tiêu]`". "Con số" gồm những gì, và số đo trên tập phát triển S1 có được ghi vào thẻ không? → Đ: "Con số" là mọi
  số đo chất lượng, an toàn, thời gian hay chi phí (tỷ lệ, recall, số ca bị hạ oan, thời gian xử lý, chi phí trên một
  nghìn yêu cầu). Số mô tả (phiên bản, ngày, cỡ tập, số tham số mô hình) không phải số đo nhưng vẫn phải đúng và có nguồn.
  Số đo trên tập phát triển S1 **không** được ghi vào thẻ mô hình, vì S1 đã dùng để chỉnh quy tắc và nhãn chưa có người
  rà (issue #13 mục 8; datasheet S1 mục 8); chỗ của nó là báo cáo phát triển mang câu "Số trên tập phát triển; không dùng
  làm kết quả" (F24). "Dẫn nguồn" là trỏ tới bảng chỉ số chế độ "kết quả" của bộ khung đánh giá, có băm tập trong sổ đóng
  băng. Căn cứ: hiến pháp nguyên tắc VII và XI; AG8; spec F24 (vai trò tập, chế độ "kết quả" và "khám phá", sổ đóng băng).

## Kịch bản người dùng và kiểm thử (User Scenarios & Testing) *(bắt buộc)*

AC-F28-01 … AC-F28-03 là nguyên văn tiêu chí 1–3 của F28 ở `docs/FEATURES.md` mục 3. AC-F28-04 trở đi là kịch bản bổ
sung từ mô tả F28 ("sinh tự động phần làm được: bảng phụ thuộc, phiên bản luật và mô hình lấy từ nhật ký"), từ đề án mục
9.1, từ issue #13 (mục 6.3 và dòng F28 ở mục 10) và từ các khoảng hở đã thấy khi đối chiếu mã ngày 10/12/2026.

### User Story 1 — Bảng phụ thuộc kèm giấy phép SPDX, sinh tự động [GĐ1] (Ưu tiên story: Cao)

**Vai trò người dùng**: trưởng nhóm (Vai A) khi BTC hoặc giám khảo kiểm mã nguồn; người duyệt yêu cầu gộp mã; cơ quan đối tác thí điểm

Trưởng nhóm chạy một lệnh, trên máy không có mạng, để sinh bảng phụ thuộc cho máy chủ và bàn trực. Bảng có một dòng cho
mỗi gói trong tệp khóa phụ thuộc, ghi mã SPDX, nhóm và phân loại theo chính sách giấy phép. Gói cần duyệt có lý do và vai
đã duyệt. Bảng được cam kết vào repo; mỗi yêu cầu gộp mã đổi phụ thuộc mà quên sinh lại bảng thì bước kiểm đỏ.

**Vì sao ưu tiên này**: BTC có quyền kiểm mã nguồn và vi phạm giấy phép là rủi ro bị loại (hiến pháp nguyên tắc IX,
ADR-0007). Bảng viết tay hiện nay gộp theo nhóm, không đủ mọi gói và dễ lệch với tệp khóa.

**Kiểm thử độc lập**: chạy lệnh sinh trên tệp khóa và danh sách giấy phép mẫu nhỏ khi mạng bị chặn; so số dòng với số gói;
đổi một phiên bản trong tệp khóa mẫu rồi chạy bước kiểm lệch.

**Kịch bản chấp nhận**:

1. **AC-F28-01** (tiêu chí 1 của danh mục) — **Given** repo ở mốc 08/01/2027, **When** rà soát, **Then** có bảng phụ thuộc kèm giấy phép SPDX cho
   mọi gói trong `backend/` và `web/`, không gói nào thuộc nhóm bị cấm.
2. **AC-F28-04** — **Given** máy đã cài đủ phụ thuộc của máy chủ và bàn trực và mạng ngoài bị chặn, **When** chạy lệnh
   sinh bảng phụ thuộc, **Then** bảng có đúng một dòng cho mỗi gói trong hai tệp khóa phụ thuộc (kể cả phụ thuộc bắc cầu,
   nhóm phát triển và nhóm tùy chọn mô hình đám mây); mỗi dòng ghi tên, phiên bản, nhóm, mã SPDX, nguồn của mã SPDX, phân
   loại theo chính sách giấy phép (cho phép, cần duyệt, cấm, chưa xác định) và ghi chú nền tảng nếu gói chỉ cài trên một
   hệ điều hành; lệnh không mở kết nối mạng nào, và hai lần chạy liên tiếp cho cùng nội dung từng byte.
3. **AC-F28-05** — **Given** một gói chỉ khai giấy phép bằng nhãn phân loại không chuẩn (ví dụ "BSD License") hoặc bằng
   đoạn văn bản tự do, **When** sinh bảng phụ thuộc, **Then** mã SPDX lấy từ bảng ánh xạ đã được Vai A duyệt, kèm nguồn
   "ánh xạ"; nếu bảng ánh xạ không có thì ghi "chưa xác định" và xếp gói vào nhóm cần duyệt, không bao giờ tự xếp là cho
   phép.
4. **AC-F28-06** — **Given** bảng phụ thuộc đã cam kết trong repo, **When** một yêu cầu gộp mã thêm, bỏ hoặc nâng phiên
   bản một gói mà không sinh lại bảng, **Then** bước kiểm bảng thất bại, nêu tên gói lệch và lệnh để sinh lại.
5. **AC-F28-07** — **Given** một gói nhóm sản phẩm thuộc nhóm cần duyệt (ví dụ hai gói gián tiếp đang dùng giấy phép
   MPL-2.0), **When** sinh bảng, **Then** dòng của gói ghi lý do dùng và vai đã duyệt lấy từ danh sách ngoại lệ đã duyệt;
   gói cần duyệt hoặc chưa xác định mà chưa có lý do thì bước kiểm thất bại.

---

### User Story 2 — Thẻ mô hình có số đo dẫn nguồn và phiên bản lấy từ nhật ký [GĐ1] (Ưu tiên story: Cao)

**Vai trò người dùng**: hội đồng giám khảo; trưởng nhóm (Vai A); người đánh giá (Vai C)

Thẻ mô hình mô tả mọi thành phần ra quyết định hay hỗ trợ quyết định: bộ trích xuất quy tắc, mô hình ngôn ngữ cục bộ, mô
hình đám mây tùy chọn, công thức xếp mức, bộ giải điều động, bộ luật chính sách. Phần phiên bản sinh tự động từ nhật ký
quyết định của lượt đo hay lượt demo. Phần kết quả chỉ nhận số đo trên tập đóng băng, có dẫn nguồn tới bảng chỉ số của bộ
khung đánh giá; còn lại là ngưỡng mang `[Mục tiêu]`. Thẻ ghi giới hạn và ca hỏng ngay cạnh kết quả tốt.

**Vì sao ưu tiên này**: "Không trình bày mục tiêu như kết quả" là AG8, và là rủi ro uy tín lớn nhất trước hội đồng
(hiến pháp nguyên tắc VII). Máy demo hiện chạy một mô hình cục bộ khác mô hình đã chốt, nên thẻ phải ghi đúng mô hình thật.

**Kiểm thử độc lập**: sinh bảng phiên bản từ một nhật ký mẫu nhỏ; chạy bước kiểm thẻ trên một thẻ mẫu có một dòng dẫn
nguồn sai và một dòng thiếu nhãn.

**Kịch bản chấp nhận**:

1. **AC-F28-02** (tiêu chí 2 của danh mục) — **Given** thẻ mô hình, **When** rà soát, **Then** mọi con số hoặc là kết quả đo trên tập đóng băng có
   dẫn nguồn, hoặc mang nhãn `[Mục tiêu]`.
2. **AC-F28-08** — **Given** nhật ký quyết định hợp lệ của một lượt phát lại S1 có bản ghi trích xuất, xếp mức và chặn
   chính sách, và một bản ghi gọi lại có ghi chú tự do chứa số 0900000123, **When** chạy lệnh sinh bảng phiên bản,
   **Then** bảng liệt kê mọi phiên bản bộ quy tắc, phiên bản mô hình (bộ trích xuất quy tắc, công thức xếp mức, mô hình
   ngôn ngữ nếu có) và phiên bản bộ luật chính sách có trong nhật ký, kèm số bản ghi, thời điểm đầu, thời điểm cuối và
   đầu chuỗi băm đã kiểm; đầu ra không chứa nội dung tải trọng nào (không có chuỗi 0900000123); phiên bản bộ luật chỉ khai
   trong mã mà chưa thấy trong nhật ký được ghi riêng với nhãn "khai trong mã, chưa thấy trong nhật ký"; nhật ký đứt
   chuỗi thì lệnh dừng, báo số thứ tự đứt và không sinh bảng.
3. **AC-F28-09** — **Given** thẻ mô hình có một dòng chỉ số dẫn nguồn là bảng chỉ số chạy trên tập phát triển S1, hoặc
   bảng chỉ số ở chế độ khám phá, hoặc tệp đã không còn khớp băm trong sổ đóng băng, **When** chạy bước kiểm thẻ mô hình,
   **Then** bước kiểm thất bại và nêu số dòng; chỉ chấp nhận nguồn là bảng chỉ số chế độ "kết quả" của bộ khung đánh
   giá, có băm tập trong sổ đóng băng và giá trị trong thẻ khớp giá trị trong bảng.
4. **AC-F28-10** — **Given** cấu hình demo dùng một mô hình ngôn ngữ cục bộ khác mô hình đã chốt trong hiến pháp (mô hình
   đã chốt chưa được kéo về máy), **When** rà soát thẻ mô hình, **Then** thẻ ghi đúng mô hình thật được dùng ở từng lượt
   đo và ở buổi demo (tên, phiên bản, giấy phép, nơi chạy, nhãn nguồn `live`, `cached` hay `rules`); mô hình chưa dùng ghi
   "chưa dùng"; mô hình đám mây ghi "tùy chọn, chỉ ở ONLINE, tắt trong demo"; thẻ có mục mục đích dùng, cách dùng ngoài
   phạm vi, giới hạn (chất lượng trên tiếng Việt thực địa chưa đo) và ca hỏng đã biết, gồm ba lỗi an toàn đã biết ngày
   10/12/2026 (hệ thống tự hạ P1 khi xếp lại; sự vụ P1 kẹt sau khi leo thang; hai ca P2 chiếm chỗ một ca P1 khi thiếu đội)
   kèm trạng thái sửa ở F11, F01, F13 và F14.

---

### User Story 3 — Bản nháp DPIA: trường dữ liệu cá nhân, cơ sở pháp lý, thời hạn lưu, luồng ra nước ngoài [GĐ1] (Ưu tiên story: Cao)

**Vai trò người dùng**: trưởng nhóm (Vai A); cơ quan đối tác thí điểm (Trưởng Ban Chỉ huy Phòng thủ dân sự xã, với tư cách bên kiểm soát dữ liệu khi vận hành thật); hội đồng giám khảo

Trưởng nhóm soạn bản nháp DPIA theo cấu trúc hồ sơ đánh giá tác động của Nghị định 356/2025/NĐ-CP. DPIA có bảng mọi
trường dữ liệu (lấy từ hợp đồng dữ liệu, kiểm tự động để không sót trường mới), cơ sở pháp lý xử lý trong tình huống
khẩn cấp, thời hạn lưu, ai được xem, và bảng mọi kênh ra khỏi máy chủ theo từng chế độ vận hành. Khoảng hở đã biết
(che dữ liệu cá nhân chưa đủ, nhật ký còn ghi dữ liệu có thể là cá nhân) được ghi là rủi ro mở, không bị giấu.

**Vì sao ưu tiên này**: tiếp nhận số điện thoại, vị trí và tình trạng sức khỏe trong lúc khẩn cấp là hợp pháp theo Luật
91/2025/QH15 Điều 19, nhưng không bao gồm lưu vô thời hạn hay tái sử dụng (báo cáo dự án mục 9.6). Báo cáo mục 13 và đề án
mục 9.1 hứa bản nháp DPIA ở Chung kết; giám khảo doanh nghiệp sẽ hỏi.

**Kiểm thử độc lập**: bước kiểm DPIA đọc danh mục trường của hợp đồng dữ liệu và danh sách mô-đun gọi mạng trong mã, rồi
đối chiếu với DPIA; thêm một trường giả vào hợp đồng mẫu làm bước kiểm đỏ.

**Kịch bản chấp nhận**:

1. **AC-F28-03** (tiêu chí 3 của danh mục) — **Given** bản nháp DPIA, **When** rà soát, **Then** liệt kê mọi trường PII, cơ sở pháp lý xử lý, thời
   hạn lưu và luồng dữ liệu ra nước ngoài (bằng 0).
2. **AC-F28-11** — **Given** danh mục trường của các hợp đồng dữ liệu đang có (`RawMessage`, `ExtractedRequest`,
   `Location`, `Incident`, `Team`, `CitizenMessage` và các hợp đồng còn lại), của các lược đồ đầu vào mà cổng tiếp nhận
   và bàn trực nhận từ người (tin gửi tới kèm số điện thoại thô, lý do đổi mức, ghi chú gọi lại, ghi chú khi ghim vị trí,
   ghi chú cập nhật của đội, ghi chú khi duyệt phương án) và của kho dữ liệu cá nhân (số thật), **When** chạy bước kiểm
   DPIA, **Then** mỗi trường có đúng một dòng trong DPIA, xếp là dữ liệu cá nhân, dữ liệu cá nhân nhạy cảm hay không phải
   dữ liệu cá nhân; vị trí chính xác của người (Nghị định 356/2025/NĐ-CP Điều 4 khoản 1 điểm h theo issue #13 mục 6.3,
   mức thứ cấp), tình trạng sức khỏe và nhóm dễ tổn thương được xếp là nhạy cảm; ô ghi chú tự do được xếp là có thể chứa
   dữ liệu cá nhân; thêm một trường vào hợp đồng hay lược đồ đầu vào mà chưa thêm dòng DPIA làm bước kiểm thất bại.
3. **AC-F28-12** — **Given** ba cấu hình: mặc định OFFLINE; ONLINE có mô hình ngôn ngữ đám mây; ONLINE có dịch vụ bản đồ
   và địa chỉ trong nước (đang làm — nhánh tích hợp bản đồ), **When** rà soát mục luồng dữ liệu ra ngoài của DPIA,
   **Then** mỗi kênh ra khỏi máy chủ có chế độ bật, nơi đặt máy chủ nhận, dữ liệu đi qua, biện pháp chặn (luật chính
   sách, mặc định tắt) và kiểm thử chứng minh; kênh của thư viện phụ trợ có thể gửi vết chạy ra dịch vụ nước ngoài được
   liệt kê với trạng thái "tắt mặc định"; số luồng mang dữ liệu cá nhân thật ra nước ngoài là 0 ở cả ba chế độ; mọi
   mô-đun trong mã máy chủ có gọi mạng ra ngoài đều có dòng trong bảng (kiểm tự động).
4. **AC-F28-13** — **Given** chế độ ONLINE có mô hình đám mây và một tin tổng hợp không dấu "cuu voi, nuoc ngap toi mai
   roi, nha ong Nguyen Van T. o thon 3, goi so may ban nha" kèm một số máy bàn dạng tổng hợp theo quy ước kiểm thử của
   F18, **When** rà soát DPIA, **Then** DPIA ghi rõ khoảng hở đã biết (bước che hiện chỉ bắt số di động, chưa bắt số máy
   bàn và họ tên; việc sửa thuộc F06 và F18); kết luận "0 luồng dữ liệu cá nhân thật ra nước ngoài" dựa trên việc mô hình
   đám mây tắt mặc định và chỉ dùng dữ liệu tổng hợp cho tới khi khoảng hở đóng; DPIA không được ghi "đã che hết" khi
   kiểm thử của khoảng hở còn đỏ.
5. **AC-F28-14** — **Given** nhật ký quyết định chỉ ghi thêm và không xóa được, **When** rà soát DPIA và chính sách lưu
   giữ, **Then** cả hai ghi nhật ký giữ bao lâu, nhật ký chỉ được chứa băm và khóa tham chiếu, và liệt kê là rủi ro mở
   mọi chỗ mã còn ghi dữ liệu có thể là cá nhân vào nhật ký (ghi chú tự do khi gọi lại, ghi chú khi duyệt phương án, lý
   do tự do khi người duyệt đổi mức, tọa độ khi ghim vị trí) kèm việc sửa thuộc F02; rủi ro chỉ được đóng khi kiểm thử tương ứng của F02 xanh.

---

### User Story 4 — Bản nháp hồ sơ tự phân loại AI và chính sách lưu giữ [GĐ1] (Ưu tiên story: Trung bình)

**Vai trò người dùng**: trưởng nhóm (Vai A); cơ quan đối tác thí điểm; hội đồng giám khảo

Trưởng nhóm soạn bản nháp hồ sơ tự phân loại theo Luật Trí tuệ nhân tạo 134/2025/QH15, lập kế hoạch như thể hệ thống thuộc
nhóm rủi ro cao (đề án mục 9.1, báo cáo mục 9.6), và chính sách lưu giữ cho từng loại dữ liệu. Mỗi căn cứ pháp lý ghi mức
chắc chắn của nguồn (đã đọc văn bản gốc hay mới đọc bản tóm tắt thứ cấp).

**Vì sao ưu tiên này**: báo cáo mục 13 đặt "bản nháp hồ sơ tự phân loại AI và DPIA; chính sách lưu giữ" vào danh sách
trước 08/01/2027. Ưu tiên trung bình vì phần đánh giá sự phù hợp và hồ sơ hoàn chỉnh thuộc GĐ2+.

**Kiểm thử độc lập**: bước kiểm cấu trúc đọc hai tài liệu và báo mục thiếu; đối chiếu danh sách loại dữ liệu của chính
sách lưu giữ với danh sách kho trong thiết kế lưu trữ.

**Kịch bản chấp nhận**:

1. **AC-F28-15** — **Given** bản nháp hồ sơ tự phân loại, **When** rà soát, **Then** hồ sơ nêu mức rủi ro tự xếp và lý
   do; căn cứ (điều khoản của luật và văn bản hướng dẫn về danh mục rủi ro cao) kèm mức chắc chắn của nguồn; các biện
   pháp giám sát của con người, mỗi biện pháp dẫn tới kịch bản chấp nhận hoặc kiểm thử đang có (người duyệt mọi lệnh điều
   động, chỉ người hạ P1, nhật ký chuỗi băm, nhãn tin tự động); và việc còn phải xác minh (phụ lục ngành của văn bản
   hướng dẫn) ghi "chưa xác minh", không viết như điều đã chắc chắn.
2. **AC-F28-16** — **Given** chính sách lưu giữ, **When** rà soát, **Then** mỗi loại dữ liệu (tin gốc, kho dữ liệu cá
   nhân, sự vụ, nhật ký quyết định, bộ đệm kết quả mô hình, bản ghi phát lại, dữ liệu đánh giá, tài khoản người dùng) có
   thời hạn lưu gắn `[Mục tiêu]` hoặc căn cứ pháp lý, cách xóa hoặc ẩn danh khi hết hạn, và chỗ thực thi trong thiết kế
   lưu trữ; loại nào chưa có cơ chế xóa thì ghi "chưa thực thi" kèm tính năng chịu trách nhiệm.

---

### User Story 5 — Datasheet cho mọi bộ dữ liệu và ghi công nguồn bên thứ ba [GĐ1] (Ưu tiên story: Trung bình)

**Vai trò người dùng**: người đánh giá (Vai C) và người gán nhãn (Vai E); hội đồng giám khảo; cơ quan đối tác thí điểm

Mỗi bộ dữ liệu trong thư mục dữ liệu và thư mục đánh giá có datasheet theo cùng một khung. Nguồn dữ liệu bên thứ ba (nền
bản đồ, lớp ngập, đa giác xã) có giấy phép, câu ghi công và nơi hiển thị ghi công.

**Vì sao ưu tiên này**: mô tả F28 ghi "datasheet bộ dữ liệu"; đề án mục 8 hứa bộ dữ liệu kèm datasheet. Hiện chỉ kịch bản
S1 có datasheet; dữ liệu tham chiếu (trong đó có vùng ngập tổng hợp đang tự sinh bằng chứng) chưa có.

**Kiểm thử độc lập**: bước kiểm liệt kê mọi bộ dữ liệu trong hai thư mục và báo bộ thiếu datasheet hoặc thiếu mục.

**Kịch bản chấp nhận**:

1. **AC-F28-17** — **Given** mọi bộ dữ liệu trong thư mục dữ liệu và thư mục đánh giá (kịch bản phát lại S1 và các kịch
   bản GĐ1, danh sách đội, đa giác vùng ngập, bảng bí danh địa danh, tệp ca đánh giá), **When** chạy bước kiểm datasheet,
   **Then** mỗi bộ có datasheet đủ mục: mục đích, nguồn và mẫu hình, cách sinh, dữ liệu tổng hợp hay thật, quy ước dữ liệu
   cá nhân, trạng thái rà nhãn (nhãn do AI đề xuất mà chưa có người rà thì ghi đúng như vậy), vai trò trong đánh giá (phát
   triển, hiệu chuẩn, giữ riêng), giấy phép, giới hạn; datasheet của bảng bí danh ghi rõ các biến thể tên cũ, không dấu,
   viết tắt như "xa Hoa Thinh huyen Tay Hoa"; datasheet của vùng ngập ghi đây là đa giác tổng hợp đặt quanh tâm xã nên tự
   sinh bằng chứng cho chính sự vụ (44/59 sự vụ của S1 [Đã đo: phiên triển khai ngày 10/12/2026, issue #13 mục 6.3]) cho
   tới khi F10 thay bằng lớp ngập thật.
2. **AC-F28-18** — **Given** nền bản đồ và các lớp dữ liệu bên thứ ba (dữ liệu bản đồ mở cộng đồng theo giấy phép ODbL;
   lớp ngập vệ tinh EMSR848 và đa giác xã theo CC BY-IGO khi F10 và F08 thay dữ liệu ở GĐ1), **When** rà soát gói minh
   bạch, **Then** mỗi nguồn có giấy phép, câu ghi công theo đúng yêu cầu của nguồn và nơi câu ghi công hiển thị trên giao
   diện; gói ghi rủi ro nền bản đồ mở cộng đồng hiển thị sai chủ quyền Hoàng Sa, Trường Sa cùng biện pháp khóa khung nhìn
   trong Đắk Lắk (biện pháp thuộc F12).

---

### User Story 6 — Khai báo sử dụng AI và phụ thuộc khớp với mã [GĐ1] (Ưu tiên story: Cao)

**Vai trò người dùng**: trưởng nhóm (Vai A) khi trả lời BTC về việc dùng công cụ AI và phụ thuộc (thể lệ Điều 2.4 và 6); thành viên mở yêu cầu gộp mã thêm phụ thuộc

Khai báo sử dụng AI là tài liệu đội nộp và trả lời khi được hỏi. Một bước kiểm tự động đối chiếu khai báo với mã: phụ thuộc
nào mã dùng thì phải có dòng, dòng nào nói gói "dùng ở" đâu thì chỗ đó phải dùng thật. Dịch vụ bên thứ ba mới (dịch vụ bản
đồ và địa chỉ trong nước, đang làm — nhánh tích hợp bản đồ) có dòng khai báo và dòng DPIA ngay khi được gộp.

**Vì sao ưu tiên này**: khai báo đang có câu sai với mã (mục Hiện trạng); một câu sai trước BTC làm mất tin cậy của cả bộ
hồ sơ. Phần sửa các câu sai đã biết làm trước 16:00 ngày 11/12/2026 (phase Chuẩn bị của `tasks.md`), story này lo phần tự
động hóa và cập nhật cho GĐ1.

**Kiểm thử độc lập**: kiểm thử đọc tệp khai báo, tệp khai phụ thuộc của máy chủ và bàn trực, và danh sách gói mà mã máy
chủ nhập; đỏ khi một gói được nhập mà không khai, hoặc khi khai "dùng ở" một thư mục không nhập gói đó.

**Kịch bản chấp nhận**:

1. **AC-F28-19** — **Given** khai báo sử dụng AI ở commit đóng băng mã, **When** kiểm tự động đối chiếu với mã, **Then**
   mọi phụ thuộc trực tiếp của máy chủ và bàn trực, và mọi gói bên thứ ba mà mã máy chủ nhập trực tiếp, có dòng trong mục
   phụ thuộc; không dòng nào nói một gói "dùng ở" một thư mục mà thư mục đó không nhập gói; các câu sai đã biết ngày
   10/12/2026 đã được sửa: gói lưu điểm khôi phục bền của bộ điều phối được khai "dùng" trong khi mã dùng điểm khôi phục
   trong bộ nhớ; số ca kiểm thử ghi cứng đã cũ; câu nói kiểm cú pháp lược đồ cơ sở dữ liệu bằng một thư viện không có trong
   tệp khóa.
2. **AC-F28-20** — **Given** phần dịch vụ bản đồ và địa chỉ trong nước (đang làm — nhánh tích hợp bản đồ) được gộp vào
   nhánh tích hợp, **When** rà soát khai báo AI và DPIA, **Then** khai báo có dòng dịch vụ ghi điều khoản sử dụng, nơi
   đặt máy chủ (Việt Nam và Singapore theo issue #13 mục 6.3), dữ liệu gửi đi, chỉ bật ở ONLINE và luật chính sách áp
   dụng; DPIA ghi phải có hợp đồng xử lý dữ liệu với nhà cung cấp trước khi gửi dữ liệu thật (Luật 91/2025/QH15 Điều 37
   khoản 2 điểm a; Nghị định 356/2025/NĐ-CP Điều 7 khoản 1) và tới lúc đó chỉ gửi dữ liệu tổng hợp; bước kiểm tự động đỏ
   khi mã có mô-đun gọi dịch vụ này mà khai báo hoặc DPIA chưa có dòng tương ứng.

---

### Trường hợp biên (Edge Cases)

- Gói khai giấy phép kép "MIT OR GPL-2.0": chọn nhánh cho phép, bảng ghi rõ nhánh đã chọn; biểu thức "AND" có một nhánh
  cấm thì cả gói bị xếp cấm.
- Gói chỉ cài trên một hệ điều hành (gói vòng lặp sự kiện không có trên hệ điều hành của máy lập trình, gói tô màu dòng
  lệnh chỉ có trên hệ điều hành đó):
  vẫn có dòng, ghi chú nền tảng; máy sinh bảng không cài gói đó thì lấy giấy phép từ bảng ánh xạ hoặc ghi "chưa xác
  định".
- Gói có trong máy nhưng không có trong tệp khóa (cài tay để thử): không vào bảng; bảng chỉ dựa trên tệp khóa.
- Nhật ký rỗng, hoặc chưa bật lưu bền nên không có tệp nhật ký: bảng phiên bản ghi "chưa có nhật ký lưu bền" và chỉ liệt
  kê phiên bản khai trong mã, mỗi dòng mang nhãn "khai trong mã, chưa thấy trong nhật ký".
- Nhật ký có bản ghi bị sửa hoặc bị xóa: lệnh dừng, báo số thứ tự đứt đầu tiên, không sinh bảng nửa vời (AC-F28-08).
- Tải trọng nhật ký có ghi chú tự do không dấu như "goi lai cho ba T. so 0900000123 o thon 3": lệnh sinh không đọc phần
  này; DPIA ghi chỗ đó là rủi ro mở cho tới khi F02 che xong (AC-F28-14).
- Mô hình đổi giữa hai lượt đo: thẻ ghi từng phiên bản với lượt đo của nó; số đo của phiên bản cũ không được gán cho
  phiên bản mới.
- Bảng chỉ số "kết quả" chưa có vào ngày rà (F24 chưa chạy xong tập giữ riêng): mục kết quả của thẻ chỉ có ngưỡng mang
  `[Mục tiêu]` và câu "chưa đo trên tập đóng băng", không lấy số S1 thay vào.
- Văn bản pháp luật mới chỉ đọc qua bản tóm tắt thứ cấp (đánh dấu [S] trong báo cáo dự án): hồ sơ ghi mức chắc chắn
  "thứ cấp", không viết như đã đối chiếu bản gốc.
- Tin và tài liệu dùng tên đơn vị hành chính cũ (huyện Tây Hòa, tỉnh Phú Yên trước 1/7/2025): datasheet và DPIA ghi tên
  địa danh là dữ liệu mô tả vị trí, không phải dữ liệu định danh người, trừ khi đi kèm số nhà hay tọa độ hộ.
- Sinh gói khi mạng bị chặn: mọi lệnh vẫn chạy; lệnh nào cần tra mạng thì bị coi là lỗi thiết kế.
- Hai người cùng sửa khai báo AI trong ngày đóng băng (mọi spec đều có việc khai báo AI): bước kiểm đối chiếu chạy lại sau
  mỗi lần gộp, nên xung đột nội dung lộ ra ở yêu cầu gộp sau.

## Yêu cầu (Requirements) *(bắt buộc)*

### Yêu cầu chức năng (Functional Requirements)

- **FR-001**: Hệ thống PHẢI sinh được bảng phụ thuộc có đúng một dòng cho mỗi gói trong tệp khóa phụ thuộc của máy chủ và
  của bàn trực, gồm nhóm sản phẩm, nhóm tùy chọn và nhóm phát triển (AC-F28-01, AC-F28-04)
- **FR-002**: Mã SPDX PHẢI lấy từ biểu thức giấy phép khai trong siêu dữ liệu của gói; không có thì lấy từ bảng ánh xạ đã
  được Vai A duyệt; không có nữa thì ghi "chưa xác định". Hệ thống KHÔNG ĐƯỢC tự đoán giấy phép là cho phép (AC-F28-05)
- **FR-003**: Lệnh sinh gói KHÔNG ĐƯỢC mở kết nối mạng; mọi thông tin giấy phép lấy từ tệp khóa và siêu dữ liệu đã cài
  trên máy (AC-F28-04)
- **FR-004**: Nhóm sản phẩm và nhóm tùy chọn KHÔNG ĐƯỢC có gói thuộc nhóm cấm của ADR-0007; gói cần duyệt hoặc chưa xác
  định PHẢI có lý do và vai duyệt trong danh sách ngoại lệ, thiếu thì bước kiểm thất bại (AC-F28-01, AC-F28-07)
- **FR-005**: Mỗi yêu cầu gộp mã PHẢI chạy bước kiểm bảng phụ thuộc có lệch với tệp khóa không; lệch thì thất bại, nêu tên
  gói và lệnh sinh lại (AC-F28-06)
- **FR-006**: Hệ thống PHẢI sinh được bảng phiên bản (bộ quy tắc, mô hình, bộ luật chính sách) từ nhật ký quyết định, sau
  khi đã kiểm toàn chuỗi băm; chuỗi đứt thì dừng và báo số thứ tự đứt (AC-F28-08)
- **FR-007**: Lệnh sinh bảng phiên bản KHÔNG ĐƯỢC chép nội dung tải trọng của bản ghi nhật ký; chỉ đọc số thứ tự, thời
  điểm, loại hành động, phiên bản bộ quy tắc, phiên bản mô hình và khóa phiên bản bộ luật trong tải trọng (AC-F28-08)
- **FR-008**: Mỗi số đo trong thẻ mô hình PHẢI dẫn nguồn tới bảng chỉ số chế độ "kết quả" có băm tập trong sổ đóng băng
  và có giá trị khớp, hoặc PHẢI mang `[Mục tiêu]`; số đo trên tập phát triển KHÔNG ĐƯỢC có trong thẻ; bước kiểm tự động
  thất bại khi vi phạm (AC-F28-02, AC-F28-09)
- **FR-009**: Thẻ mô hình PHẢI ghi đúng mô hình thật đã dùng ở từng lượt đo và ở buổi demo, ghi "chưa dùng" cho mô hình
  chưa dùng, ghi mô hình đám mây là tùy chọn chỉ ở ONLINE, và có mục mục đích dùng, cách dùng ngoài phạm vi, giới hạn,
  ca hỏng đã biết (AC-F28-10)
- **FR-010**: DPIA PHẢI có đúng một dòng cho mỗi trường của mỗi hợp đồng dữ liệu, của mỗi lược đồ đầu vào nhận dữ liệu
  do người nhập (kể cả số điện thoại thô trước khi vào kho dữ liệu cá nhân) và của kho dữ liệu cá nhân, ghi loại (cá nhân, cá nhân nhạy cảm,
  không phải cá nhân), mục đích, cơ sở pháp lý, nơi lưu, thời hạn lưu, ai được xem và có ra khỏi hệ thống không; bước
  kiểm tự động thất bại khi thiếu trường (AC-F28-03, AC-F28-11)
- **FR-011**: DPIA PHẢI liệt kê mọi kênh ra khỏi máy chủ theo từng chế độ vận hành, với nơi đặt máy chủ nhận, dữ liệu
  đi qua, biện pháp chặn và kiểm thử chứng minh; số luồng mang dữ liệu cá nhân thật ra nước ngoài PHẢI bằng 0; bước kiểm
  tự động thất bại khi một mô-đun gọi mạng ra ngoài chưa có dòng (AC-F28-03, AC-F28-12)
- **FR-012**: DPIA và chính sách lưu giữ PHẢI ghi mọi khoảng hở đã biết là rủi ro mở, với tính năng chịu trách nhiệm sửa,
  và KHÔNG ĐƯỢC tuyên bố đã che hết hay nhật ký sạch khi kiểm thử tương ứng của tính năng đó còn đỏ (AC-F28-13,
  AC-F28-14)
- **FR-013**: Hồ sơ tự phân loại PHẢI nêu mức rủi ro tự xếp, căn cứ kèm mức chắc chắn của nguồn, biện pháp giám sát của con
  người dẫn tới kịch bản chấp nhận hoặc kiểm thử, và việc còn phải xác minh (AC-F28-15)
- **FR-014**: Chính sách lưu giữ PHẢI có thời hạn, cách xóa hoặc ẩn danh, và chỗ thực thi cho từng loại dữ liệu; loại chưa
  có cơ chế xóa ghi "chưa thực thi" (AC-F28-14, AC-F28-16)
- **FR-015**: Mỗi bộ dữ liệu trong thư mục dữ liệu và thư mục đánh giá PHẢI có datasheet đủ mục; bước kiểm tự động báo
  bộ thiếu (AC-F28-17)
- **FR-016**: Mỗi nguồn dữ liệu bên thứ ba PHẢI có giấy phép, câu ghi công và nơi hiển thị ghi công; rủi ro chủ quyền của
  nền bản đồ mở cộng đồng PHẢI được ghi cùng biện pháp (AC-F28-18)
- **FR-017**: Khai báo sử dụng AI PHẢI khớp với mã: mọi phụ thuộc trực tiếp và mọi gói bên thứ ba mà mã máy chủ nhập có
  dòng; dòng "dùng ở" phải đúng; bước kiểm tự động chạy ở mỗi yêu cầu gộp mã (AC-F28-19)
- **FR-018**: Khi một dịch vụ bên thứ ba mới được gộp vào mã, khai báo và DPIA PHẢI có dòng tương ứng trong cùng yêu cầu
  gộp mã; dịch vụ có thể nhận dữ liệu cá nhân thật PHẢI ghi điều kiện hợp đồng xử lý dữ liệu (AC-F28-12, AC-F28-20)
- **FR-019**: Gói minh bạch KHÔNG ĐƯỢC chứa dữ liệu cá nhân của người dân; chỉ chứa tên trường, số đếm tổng hợp và dữ
  liệu tổng hợp (AC-F28-08, AC-F28-11)
- **FR-020**: Mọi văn bản pháp luật được trích PHẢI ghi số hiệu, điều khoản và mức chắc chắn của nguồn (đã đọc bản gốc,
  hay thứ cấp) (AC-F28-03, AC-F28-15, AC-F28-20)
- **FR-021**: Một lệnh PHẢI sinh lại mọi phần tự động của gói (bảng phụ thuộc, bảng phiên bản) và chạy mọi bước kiểm của
  gói ở chế độ OFFLINE (AC-F28-04, AC-F28-08)

### Thực thể chính (Key Entities)

- **Dòng phụ thuộc**: hệ sinh thái (máy chủ hay bàn trực), tên, phiên bản, nhóm, mã SPDX, nguồn mã SPDX, phân loại, ghi chú
  nền tảng, lý do và vai duyệt nếu cần duyệt.
- **Bảng ánh xạ giấy phép**: chuỗi giấy phép không chuẩn → mã SPDX; vai duyệt; ngày duyệt.
- **Dòng phiên bản**: loại (bộ quy tắc, mô hình, bộ luật), giá trị, số bản ghi, thời điểm đầu và cuối, nguồn (nhật ký hay
  khai trong mã), đầu chuỗi băm của nhật ký đã kiểm.
- **Thẻ mô hình**: các thành phần; mỗi thành phần có mục đích, đầu vào và đầu ra, phiên bản, giấy phép, nơi chạy; bảng chỉ
  số có cột nguồn; mục giới hạn và ca hỏng.
- **Dòng trường dữ liệu của DPIA**: hợp đồng và trường, loại dữ liệu, mục đích, cơ sở pháp lý, nơi lưu, thời hạn lưu, ai
  được xem, có ra khỏi hệ thống không.
- **Kênh ra ngoài**: tên, mô-đun trong mã, chế độ bật, nơi đặt máy chủ nhận, dữ liệu đi qua, biện pháp chặn, kiểm thử,
  trạng thái.
- **Rủi ro mở**: mô tả, tính năng chịu trách nhiệm, kiểm thử đóng rủi ro, trạng thái.
- **Quy tắc lưu giữ**: loại dữ liệu, thời hạn, căn cứ, cách xóa, chỗ thực thi, trạng thái thực thi.
- **Datasheet**: bộ dữ liệu, các mục bắt buộc, vai trò trong đánh giá, giấy phép.
- **Dòng khai báo**: ngày, công cụ, phần việc, mức độ, người rà, kiểm thử; dòng phụ thuộc: gói, phiên bản, giấy phép, dùng
  ở đâu, lý do.

## Hợp đồng dữ liệu vào/ra

| Hướng | Hợp đồng | Trường dùng tới | Validator ngữ nghĩa cần có |
|---|---|---|---|
| Vào | `DecisionLogEntry` | `seq`, `at`, `action`, `actor_kind`, `ruleset_version`, `model_version`, `prev_hash`, `hash`; trong tải trọng chỉ khóa `policy_version` | Kiểm toàn chuỗi băm trước khi đọc; đứt chuỗi thì dừng; không đọc khóa nào khác của tải trọng |
| Vào (chỉ lược đồ, không đọc dữ liệu) | `RawMessage`, `ExtractedRequest`, `Location`, `EvidenceItem`, `Incident`, `TriageDecision` | danh sách tên trường | Mỗi trường có đúng một dòng trong DPIA |
| Vào (chỉ lược đồ, không đọc dữ liệu) | `Team`, `DispatchPlan`, `Assignment`, `CitizenMessage`, `ProposedAction`, `PolicyVerdict`, `DecisionLogEntry` | danh sách tên trường | Mỗi trường có đúng một dòng trong DPIA |
| Vào (chỉ lược đồ, không đọc dữ liệu) | Lược đồ đầu vào của cổng tiếp nhận và bàn trực (tin gửi tới, đổi mức, gọi lại, ghim vị trí, cập nhật của đội, duyệt hàng xem xét, duyệt phương án) và kho dữ liệu cá nhân; không phải hợp đồng miền, tên lớp ở plan.md | danh sách tên trường | Mỗi trường có đúng một dòng trong DPIA; số điện thoại thô và ô ghi chú tự do không được xếp "không phải dữ liệu cá nhân" |
| Vào | Bảng chỉ số của bộ khung đánh giá (mới, do F24 định nghĩa) | chế độ chạy, vai trò tập, băm tệp, tên và giá trị chỉ số | Chỉ chấp nhận chế độ "kết quả", băm khớp sổ đóng băng |
| Vào | Tệp khóa phụ thuộc và siêu dữ liệu giấy phép đã cài | tên, phiên bản, nhóm, giấy phép | Số dòng bảng bằng số gói trong tệp khóa |
| Ra | Bảng phụ thuộc và bảng phiên bản (mới, tệp sinh tự động có bản đọc được bằng máy) | như mục Thực thể chính | Sinh lại hai lần cho cùng nội dung từng byte |
| Ra | Thẻ mô hình, DPIA, hồ sơ tự phân loại, chính sách lưu giữ, datasheet (mới, tài liệu viết tay có bước kiểm) | như mục Thực thể chính | Bước kiểm cấu trúc và kiểm đối chiếu mã của từng tài liệu |

## Trạng thái nghiệp vụ chạm tới

Tính năng không đổi trạng thái sự vụ. F28 chỉ đọc nhật ký quyết định (tệp nhật ký lưu bền hoặc tệp xuất của F02) và lược
đồ hợp đồng dữ liệu; không ghi bản ghi nhật ký nào, không gọi máy trạng thái, không sinh `ProposedAction`.

## Bất biến liên quan

| Mã | Tính năng giữ bất biến thế nào | Kịch bản chứng minh |
|---|---|---|
| AG8 | Mọi số đo trong thẻ mô hình có nguồn chế độ "kết quả" trên tập đóng băng hoặc mang `[Mục tiêu]`; số trên tập phát triển không vào thẻ; hồ sơ pháp lý ghi mức chắc chắn của nguồn; khoảng hở ghi là rủi ro mở, không giấu | AC-F28-02, AC-F28-09, AC-F28-13, AC-F28-15 |
| AG6 | DPIA liệt kê mọi kênh ra ngoài và chứng minh 0 luồng dữ liệu cá nhân thật ra nước ngoài; kênh có thể mang dữ liệu thật thì mặc định tắt tới khi có hợp đồng xử lý dữ liệu | AC-F28-03, AC-F28-12, AC-F28-20 |
| AG7 | Lệnh sinh và mọi bước kiểm của gói chạy được khi không có mạng; thẻ mô hình ghi nhãn nguồn `live`, `cached`, `rules` của từng thành phần | AC-F28-04, AC-F28-10 |
| I7 | Bảng phiên bản chỉ đọc nhật ký sau khi đã kiểm chuỗi; không ghi, không sửa bản ghi nào; chuỗi đứt thì dừng | AC-F28-08 |

## Vai trò của LLM

Tính năng không dùng LLM.

Gói minh bạch mô tả các mô hình ngôn ngữ mà tính năng khác dùng (trích xuất ở F07, giọng nói ở F20, ảnh ở F21) nhưng lệnh
sinh gói và các bước kiểm không gọi mô hình nào, kể cả để viết hay tóm tắt. Văn bản của gói được trợ lý lập trình AI hỗ trợ
soạn phải ghi vào khai báo sử dụng AI và được Vai A rà trước khi nộp hay gửi ra ngoài đội.

## Hành động có hậu quả và người phê duyệt

| Hành động | Vai trò phê duyệt | Điểm dừng chờ duyệt | Mã luật chính sách | Bản ghi nhật ký |
|---|---|---|---|---|
| Nộp hoặc gửi gói minh bạch ra ngoài đội (BTC, giám khảo, cơ quan đối tác) | Trưởng nhóm (Vai A) | trước khi nộp hay gửi; mọi bước kiểm của gói phải xanh | Không áp dụng: việc của đội, không đi qua cổng chính sách của sản phẩm | lịch sử thay đổi của repo và dòng trong khai báo AI |
| Duyệt ngoại lệ cho gói cần duyệt hoặc chưa xác định giấy phép | Trưởng nhóm (Vai A) | trong yêu cầu gộp mã thêm hoặc nâng gói | Không áp dụng: danh sách ngoại lệ của bộ kiểm giấy phép | dòng ngoại lệ có lý do, vai và ngày; lịch sử repo |
| Ghi một số đo vào mục kết quả của thẻ mô hình | Vai A cùng người đánh giá (Vai C) | sau khi bảng chỉ số chế độ "kết quả" có băm trong sổ đóng băng | Không áp dụng | dòng trong thẻ trỏ tới bảng chỉ số và sổ đóng băng |
| Bật một kênh có thể đưa dữ liệu cá nhân thật ra ngoài máy chủ (mô hình đám mây với dữ liệu thật; dịch vụ bản đồ và địa chỉ trong nước, đang làm — nhánh tích hợp bản đồ) | Đơn vị sử dụng (Trưởng Ban Chỉ huy Phòng thủ dân sự xã) ký hợp đồng xử lý dữ liệu; Vai A xác nhận DPIA đã cập nhật | trước khi đổi cấu hình vận hành thật (GĐ2+); trong cuộc thi chỉ dữ liệu tổng hợp | POL-003 (mô hình đám mây); POL-007 (đang làm — nhánh tích hợp bản đồ) | bản ghi chặn chính sách trong nhật ký quyết định |
| Ký DPIA và hồ sơ tự phân loại, thông báo cơ quan có thẩm quyền | Đơn vị sử dụng và nhà cung cấp; Vai A chuẩn bị bản nháp | trước vận hành thật (GĐ2+, ngoài phạm vi F28) | Không áp dụng | — |

## Hành vi theo chế độ vận hành

| Chế độ | Hành vi | Nhãn hiển thị |
|---|---|---|
| ONLINE | Lệnh sinh và bước kiểm chạy như OFFLINE, không tra mạng. DPIA mô tả các kênh chỉ có ở chế độ này: mô hình ngôn ngữ đám mây (tùy chọn, văn bản đã che, qua POL-003) và dịch vụ bản đồ, địa chỉ trong nước (đang làm — nhánh tích hợp bản đồ); thẻ mô hình ghi kết quả từng mô hình theo chế độ của lượt đo | Thẻ mô hình ghi chế độ và nhãn nguồn `live`, `cached`, `rules` của từng lượt đo |
| DEGRADED | Như ONLINE; DPIA ghi kênh nào còn bật khi mạng yếu (mô hình đám mây cho văn bản ngắn) và kênh nào tắt | Như ONLINE |
| OFFLINE | Chế độ mặc định của demo và của lệnh sinh: mọi lệnh và bước kiểm chạy đủ khi mạng bị chặn; DPIA ghi ở chế độ này không có kênh nào ra ngoài máy chủ | Thẻ mô hình ghi lượt đo OFFLINE (mô hình cục bộ, bộ đệm, bộ quy tắc) |

## Dữ liệu cá nhân

| Trường | Là dữ liệu cá nhân? | Nơi lưu | Ai được xem | Có đi ra ngoài hệ thống? |
|---|---|---|---|---|
| Danh mục trường dữ liệu trong DPIA | Không (chỉ tên trường và loại, không có giá trị) | thư mục tài liệu minh bạch trong repo | công khai trong repo | Có, khi đội nộp gói (không chứa giá trị) |
| Phiên bản và số đếm đọc từ nhật ký | Không (không đọc tải trọng, trừ khóa phiên bản bộ luật) | bảng phiên bản trong thư mục tài liệu minh bạch | công khai trong repo | Có, khi nộp gói |
| Số đo trong thẻ mô hình | Không (số tổng hợp trên dữ liệu tổng hợp) | thẻ mô hình | công khai trong repo | Có, khi nộp gói |
| Ví dụ trong datasheet | Không (dữ liệu tổng hợp: số 0900000xxx, tên dạng "ông T.", tọa độ là tâm xã cộng nhiễu) | datasheet | công khai trong repo | Có, khi nộp gói |
| Tên người rà soát trong khai báo AI | Có (dữ liệu của thành viên đội, không phải của người dân) | khai báo sử dụng AI | công khai trong repo | Có, khi nộp; chỉ ghi khi thành viên đồng ý, nếu không thì ghi vai |

## Tiêu chí thành công (Success Criteria) *(bắt buộc)*

### Kết quả đo được (Measurable Outcomes)

- **SC-001**: Ở mốc 08/01/2027, 100% gói trong hai tệp khóa phụ thuộc có dòng trong bảng phụ thuộc với mã SPDX hoặc nhãn
  "chưa xác định" có ngoại lệ đã duyệt, và 0 gói nhóm sản phẩm hay nhóm tùy chọn thuộc nhóm cấm [Mục tiêu]
- **SC-002**: 0 số đo trong thẻ mô hình vừa thiếu nguồn chế độ "kết quả" vừa thiếu nhãn mục tiêu, theo bước kiểm tự
  động [Mục tiêu]
- **SC-003**: 100% trường của các hợp đồng dữ liệu có dòng trong DPIA, và 0 luồng dữ liệu cá nhân thật ra nước ngoài ở cả
  ba chế độ vận hành [Mục tiêu]
- **SC-004**: Lệnh sinh toàn bộ phần tự động của gói chạy xong trong ≤ 60 giây trên laptop demo khi mạng bị chặn, và hai
  lần chạy liên tiếp cho kết quả giống nhau từng byte [Mục tiêu]
- **SC-005**: Trước 16:00 ngày 11/12/2026, khai báo sử dụng AI không còn câu nào trong ba câu sai đã biết, và kiểm thử đối
  chiếu khai báo với mã xanh ở commit đóng băng [Mục tiêu]
- **SC-006**: 100% bộ dữ liệu trong thư mục dữ liệu và thư mục đánh giá có datasheet đủ mục ở mốc 08/01/2027 [Mục tiêu]
- **SC-007**: Trước buổi Chung kết, Vai A trả lời được mọi câu hỏi pháp lý trong bộ hỏi–đáp giả (báo cáo dự án mục 12)
  bằng cách chỉ tới một mục cụ thể của gói, ghi trong biên bản tập [Mục tiêu]

## Phụ thuộc

- F02 — Nhật ký quyết định chuỗi băm (bắt buộc): bảng phiên bản đọc nhật ký và hàm kiểm chuỗi; tệp xuất nhật ký ở GĐ1;
  sửa dữ liệu có thể là cá nhân trong nhật ký (ghi chú, tọa độ) là việc của F02, DPIA chỉ ghi rủi ro.
- F18 — Policy-as-code (bắt buộc): bảng luật và phiên bản bộ luật cho thẻ mô hình và DPIA; sửa khoảng hở che số máy bàn và
  họ tên trước khi gọi mô hình đám mây; luật cho dịch vụ bản đồ và địa chỉ trong nước (đang làm — nhánh tích hợp bản đồ).
- F24 — Bộ khung đánh giá (bắt buộc): bảng chỉ số chế độ "kết quả", sổ đóng băng, vai trò tập; thẻ mô hình chỉ dẫn nguồn
  tới đây.
- F27 — Đóng gói, triển khai và CI: bước kiểm giấy phép chặn gói cấm trong quy trình tích hợp, sửa phân loại giấy phép,
  bảng giấy phép ảnh dịch vụ hạ tầng; F28 thêm bước kiểm bảng phụ thuộc và kiểm gói vào cùng quy trình, phối hợp với F27.
- F03 — Supervisor (chủ spec khác, PR nháp #7): cách lưu điểm khôi phục của bộ điều phối quyết định câu khai báo đúng.
- F06 — Chuẩn hóa văn bản tiếng Việt: che số điện thoại khi tiếp nhận (khoảng hở số máy bàn và họ tên).
- F07 — Trích xuất có kiểu: mô hình ngôn ngữ, bộ đệm, phiên bản lời nhắc cho thẻ mô hình.
- F08 — Vị trí: đa giác xã; dịch vụ bản đồ và địa chỉ trong nước đang làm — nhánh tích hợp bản đồ.
- F10 — Sổ bằng chứng: thay vùng ngập tổng hợp bằng lớp ngập vệ tinh có ghi nguồn.
- F11, F01, F13, F14 — ba lỗi an toàn đã biết ghi ở mục ca hỏng của thẻ mô hình.
- F12 — Bàn trực: ghi công nền bản đồ trên giao diện, khóa khung nhìn trong Đắk Lắk.
- F17 — Báo cáo nhanh và bản tin CAP (chủ spec khác, PR nháp #9): kênh xuất dữ liệu ra cơ quan khác ghi trong DPIA.
- F19 — Chế độ vận hành (chủ spec khác, PR nháp #10): kênh nào bật ở chế độ nào.
- F20, F21 — giọng nói và ảnh (GĐ1): trường dữ liệu và mô hình mới vào DPIA, thẻ mô hình.
- F25 — Quan sát và truy vết: vết chạy lưu ở đâu, có ra ngoài không.
- F26 — Xác thực và phân quyền (chủ spec khác, PR nháp #11): tài khoản người dùng trong chính sách lưu giữ.
- F05, F16 — kênh tiếp nhận và phản hồi người dân (chủ spec khác, đang làm): kênh nhắn tin bên thứ ba trong DPIA; nút gửi
  vị trí của người dân, độ chính xác và "lần cuối thấy" (giờ, vị trí, phần trăm pin) theo issue #13 mục 6.3 là trường dữ
  liệu cá nhân nhạy cảm, vào DPIA qua bước kiểm tự động khi được gộp.
- Spec do người khác giữ (chỉ tham chiếu, không đặc tả lại ở đây; theo #2): F03 — PR #7 (nhánh `spec/F03-supervisor-graph`); F17 — PR #9 (nhánh `spec/F17-sitrep-cap-export`); F19 — PR #10 (nhánh `spec/F19-operating-modes`); F26 — PR #11 (nhánh `spec/F26-auth-rbac`); F05, F16 — spec do Tiến làm, chưa có trên GitHub.

## Ngoài phạm vi

- Hồ sơ tự phân loại hoàn chỉnh, đánh giá sự phù hợp, thông báo cơ quan có thẩm quyền và ký hồ sơ (GĐ2+, theo
  `docs/FEATURES.md` mục 2).
- Tư vấn pháp lý chính thức; gói chỉ là bản nháp của đội, ghi rõ như vậy.
- Chọn giấy phép cho chính mã nguồn của dự án (ADR riêng theo ADR-0007).
- Bước chặn giấy phép trong quy trình tích hợp, sửa bộ phân loại giấy phép và bảng giấy phép ảnh dịch vụ (F27).
- Sửa che dữ liệu cá nhân (F06, F18) và sửa dữ liệu cá nhân trong nhật ký (F02); F28 chỉ ghi rủi ro và chỉ tới kiểm thử.
- Tập đóng băng, script chỉ số, buổi baseline người (F24); kịch bản S2 (F04).
- Thay vùng ngập, đa giác xã (F10, F08); ghi công trên giao diện và khóa khung nhìn bản đồ (F12).
- Phần tích hợp dịch vụ bản đồ và địa chỉ trong nước (đang làm — nhánh tích hợp bản đồ); F28 không làm lại, chỉ khai báo khi
  được gộp.
- Báo cáo công bằng theo quý, quy trình xử lý sự cố, hồ sơ cấp độ an toàn hệ thống thông tin (đề án mục 9; GĐ2+).
- Sổ trạng thái hộ và hàng rà soát hộ im lặng (issue #13 mục 6.1, đang "Chờ quyết"); nếu đội chốt đưa vào GĐ1, DPIA thêm
  dòng cho trường của sổ hộ theo bước kiểm tự động.

## Giả định (Assumptions)

- Tên gói và nhóm phụ thuộc lấy từ hai tệp khóa đang có; giấy phép lấy từ siêu dữ liệu của gói đã cài trên máy chạy lệnh
  (máy đã cài đủ cả nhóm tùy chọn và nhóm phát triển). Không tra cứu trên mạng.
- Bộ khung đánh giá (F24) có bảng chỉ số chế độ "kết quả" trên tập giữ riêng trước buổi Chung kết; nếu chưa có thì thẻ
  mô hình chỉ có ngưỡng mang `[Mục tiêu]`.
- Thời hạn lưu cụ thể chưa được đội chốt: chính sách dùng giá trị mặc định mang `[Mục tiêu]` (dữ liệu cá nhân xóa 30 ngày
  sau khi đóng sự vụ; nhật ký giữ 12 tháng với khóa tham chiếu thay cho định danh, theo đề án mục 9.1) cho tới khi Vai A
  chốt với cố vấn pháp lý.
- Hồ sơ tự phân loại lập kế hoạch như rủi ro cao (đề án mục 9.1); phụ lục ngành của văn bản hướng dẫn chưa được đối chiếu
  bản gốc và được ghi "chưa xác minh".
- Trong cuộc thi mọi dữ liệu là tổng hợp; mô hình đám mây và dịch vụ bản đồ, địa chỉ trong nước chỉ bật ở ONLINE, demo
  12/12/2026 chạy OFFLINE.
- Phần dịch vụ bản đồ và địa chỉ trong nước đang làm — nhánh tích hợp bản đồ; F28 khai báo khi nhánh được gộp, không làm lại.
- Mọi spec đều có việc cập nhật khai báo AI; bước kiểm đối chiếu của F28 làm lưới an toàn cho các lần sửa đó.

## Hiện trạng (đối chiếu mã ngày 10/12/2026, commit f79e2cc)

Đọc mã và kiểm thử ở nhánh `docs/speckit-specs` (mã `backend/`, `tools/`, `infra/`, `data/` giống hệt f79e2cc; riêng
`docs/KHAI-BAO-SU-DUNG-AI.md` có thêm một dòng ở dòng 24 và `.github/workflows/ci.yml` có thêm job `specs` sau f79e2cc, nên
số dòng của hai tệp này theo bản trên nhánh). Không chạy bộ kiểm thử trên máy đối chiếu; trạng thái dựa trên đọc mã và tên
kiểm thử. Không AC nào được ghi "Đạt" vì F28 chưa có tệp nào của gói minh bạch.

Cập nhật 23/12/2026 (Claude, Minh chưa rà): chỉ các dòng AC-F28-13, AC-F28-15 tới AC-F28-20 được đối chiếu lại trên `feat/f28-tu-phan-loai`, `feat/f28-khai-bao-khop-ma` và `feat/f28-ghi-cong-rui-ro`; các dòng khác vẫn là ảnh chụp ngày 10/12.

Cập nhật 23/12/2026 lần hai (Claude, F28 T070, Minh chưa rà): dòng AC-F28-02, AC-F28-08, AC-F28-09, AC-F28-10 được đối chiếu lại trên `becbe71`. Bước 1 đến 6 của `quickstart.md` xanh khi socket bị chặn trong tiến trình Python; lệnh `check` thoát 0.

| AC-ID | Trạng thái | Bằng chứng (tệp:dòng, tên kiểm thử) | Việc còn lại |
|---|---|---|---|
| AC-F28-01 | Đạt | Vai A duyệt mọi ánh xạ và ngoại lệ qua câu hỏi ngày 23/12/2026, chưa tự đọc tệp giấy phép. `docs/minh-bach/phu-thuoc.md`: 92 gói Python và 715 gói Node, mỗi gói một mã SPDX (GSAP mang `LicenseRef-GSAP-Standard-No-Charge`), 0 cấm, 0 chưa xác định. `backend/tests/test_transparency_pack.py::test_dependency_table_covers_lockfiles`, `backend/tests/test_check_licenses.py::test_classify`; job "giấy phép phụ thuộc" chặn gói cấm ở nhóm sản phẩm kể cả nhóm tùy chọn (`--all-extras`) | — |
| AC-F28-02 | Đạt | Vai A, Vai C chưa rà. `docs/minh-bach/the-mo-hinh.md` mục 5: sáu dòng chỉ số đều là ngưỡng mang nhãn `[Mục tiêu]`, chưa có số đo nào; lệnh `check --only model-card` buộc dòng không có nguồn phải mang nhãn này. `backend/tests/test_transparency_pack.py::test_model_card_sections` (thẻ thật qua bước kiểm), `backend/tests/test_transparency_pack.py::test_model_card_numbers_sourced` (dòng thiếu nhãn bị báo); cố ý bỏ yêu cầu nhãn thì kiểm thử đỏ (23/12/2026) | T026 khi F24 có bảng chế độ kết quả; Vai A duyệt thẻ (T025) |
| AC-F28-03 | Một phần | Vai A chưa rà. `docs/minh-bach/dpia.md` liệt kê mọi trường dữ liệu cá nhân (`backend/tests/test_transparency_pack.py::test_dpia_covers_every_contract_field`); cơ sở pháp lý nêu Điều của văn bản đã ghi mức chắc chắn ở `tu-phan-loai-ai.md` (`backend/tests/test_transparency_pack.py::test_dpia_legal_basis_cites_articles_from_read_sources`); thời hạn lưu theo `chinh-sach-luu-giu.md`; luồng mang dữ liệu cá nhân thật ra nước ngoài bằng 0 (`backend/tests/test_transparency_pack.py::test_dpia_outbound_channels_zero_real_pii`) | Vai A duyệt DPIA (T034) |
| AC-F28-04 | Đạt | Vai A chưa rà. Lệnh `deps` sinh một dòng cho mỗi gói của `backend/uv.lock` và `web/pnpm-lock.yaml`, kể cả nhóm phát triển và tùy chọn, có cột nền tảng; chạy khi socket bị chặn trong 0,17–0,23 giây, hai lần cho cùng byte (23/12/2026). `backend/tests/test_transparency_pack.py::test_dependency_table_covers_lockfiles`, `backend/tests/test_transparency_pack.py::test_deps_offline_deterministic` | — |
| AC-F28-05 | Đạt | Vai A chưa rà. Nhãn không chuẩn và văn bản tự do không được đoán: mã SPDX lấy từ `docs/minh-bach/giay-phep-anh-xa.json` (Vai A ký 23/12/2026) với nguồn "ánh xạ", không có thì "chưa xác định". `backend/tests/test_transparency_pack.py::test_unknown_license_not_guessed` | — |
| AC-F28-06 | Đạt | Minh chưa rà. Lệnh `check --only deps` báo "LỆCH" kèm tên gói, phiên bản cũ và mới, và lệnh sinh lại; job "giấy phép phụ thuộc" của CI chạy bước này (T017): run 51167317553 đỏ khi bảng lệch, run 51167628275 xanh khi khớp. `backend/tests/test_transparency_pack.py::test_table_drift_detected` | — |
| AC-F28-07 | Đạt | Vai A chưa rà. 31 gói cần duyệt; mỗi gói nhóm sản phẩm ghi lý do và vai duyệt lấy từ danh sách ngoại lệ (certifi, tqdm, 14 gói sharp, gsap, @gsap/react); thiếu lý do thì lệnh thoát 2. `backend/tests/test_transparency_pack.py::test_review_packages_need_reason` | — |
| AC-F28-08 | Đạt | Vai A chưa rà. Lệnh `versions` (T023) kiểm cả chuỗi băm trước khi sinh `docs/minh-bach/phien-ban.md`. Bảng có bộ quy tắc, mô hình, bộ luật, số bản ghi, thời điểm đầu, cuối và băm bản ghi cuối; phiên bản chỉ khai trong mã có nhãn riêng; tải trọng không được chép. Chạy ngày 23/12/2026 trên kho SQLite 654 bản ghi của một lượt phát lại S1: 0,81 giây, không có chuỗi `0900000`. `backend/tests/test_transparency_pack.py::test_versions_from_ledger_no_payload`, `backend/tests/test_transparency_pack.py::test_broken_ledger_stops`, `backend/tests/test_transparency_pack.py::test_broken_sqlite_ledger_stops`, `backend/tests/test_transparency_pack.py::test_versions_reads_sqlite_store` | — |
| AC-F28-09 | Đạt | Vai A, Vai C chưa rà. Bước kiểm thẻ mô hình (`model_card_problems` trong `tools/transparency_pack.py`) chỉ nhận nguồn `report.json#<chỉ số>` khi đủ bốn điều: chế độ `ket-qua`; tập `giu-rieng` hoặc `hieu-chuan`; băm khớp `eval/FROZEN.md`; giá trị khớp. Mỗi lỗi nêu số dòng và lệnh thoát 6. Kiểm thử: `backend/tests/test_transparency_pack.py::test_model_card_numbers_sourced` (cố ý phá mã ngày 23/12/2026: bỏ kiểm chế độ hay bỏ yêu cầu nhãn thì kiểm thử đỏ; bỏ riêng kiểm tập phát triển thì dòng đó vẫn bị chặn ở bước kiểm vai trò tập) | Vai C đánh dấu T024 |
| AC-F28-10 | Một phần | Vai A chưa duyệt. `docs/minh-bach/the-mo-hinh.md` (cập nhật 24/12, Claude, Minh chưa rà) ghi cấu hình Chung kết là chỉ quy tắc, đúng `infra/offline/demo.env`; `qwen3:1.7b` tắt ở Chung kết, `gemma4:e4b` "chưa dùng", mô hình đám mây "tùy chọn, chỉ ở ONLINE, tắt trong demo"; bảng các lượt đo kèm nhãn nguồn; đủ 14 luật chính sách; ba lỗi an toàn ngày 10/12/2026 kèm trạng thái sửa và kiểm thử. Bằng chứng: `backend/tests/test_transparency_pack.py::test_model_card_matches_final_config_rules_and_tests`, `test_model_card_sections` | T025 (còn phần Vai A duyệt) |
| AC-F28-11 | Đạt | Vai A chưa rà. Lệnh `check --only dpia` đọc 13 hợp đồng miền, các lược đồ đầu vào và kho dữ liệu cá nhân; mỗi trường đúng một dòng và đúng loại (T030, T035). `backend/tests/test_transparency_pack.py::test_dpia_covers_every_contract_field`, `backend/tests/test_transparency_pack.py::test_dpia_field_check_reports_missing_and_misclassified` | — |
| AC-F28-12 | Đạt | Vai A chưa rà. Mục "Luồng dữ liệu ra ngoài" của `docs/minh-bach/dpia.md` có chế độ bật, nơi đặt máy chủ nhận, dữ liệu đi qua, biện pháp chặn, kiểm thử và số bản ghi thật ra nước ngoài (0) cho từng kênh, gồm mô hình đám mây, Goong (T037) và vết chạy OpenTelemetry tắt mặc định; mô-đun gọi mạng chưa có dòng làm lệnh thoát mã 7. `backend/tests/test_transparency_pack.py::test_dpia_outbound_channels_zero_real_pii` | — |
| AC-F28-13 | Một phần | Vai A chưa rà. DPIA R1 trích tin mẫu của AC-F28-13, ghi khoảng hở che họ tên còn mở và không ghi "đã che hết"; che số máy bàn đã có ở POL-003. `backend/tests/test_transparency_pack.py::test_dpia_open_risks_not_closed_without_test`, `backend/tests/policy/test_pol_003_cloud_pii.py::test_unmasked_phone_blocked` | Bộ che họ tên đầy đủ (F06); Vai A duyệt DPIA (T034) |
| AC-F28-14 | Đạt | Vai A chưa rà. DPIA R2 liệt kê bốn chỗ ghi chữ tự do và tọa độ vào nhật ký, giao F02, trạng thái mở; nhật ký giữ 12 tháng ở cả DPIA và `chinh-sach-luu-giu.md` (Vai A duyệt thời hạn 23/12/2026). `backend/tests/test_transparency_pack.py::test_retention_and_ledger_risks_listed`, `backend/tests/test_transparency_pack.py::test_dpia_open_risks_and_ledger_listed`, `backend/tests/test_transparency_pack.py::test_dpia_open_risks_not_closed_without_test` | Vai A rà phạm vi che của R2 rồi mới đóng (F02) |
| AC-F28-15 | Đạt | Vai A duyệt mức rủi ro cao ngày 23/12/2026 qua câu hỏi, chưa tự rà văn bản luật. `docs/minh-bach/tu-phan-loai-ai.md`: mức tự xếp và lý do; 27 dòng căn cứ của sáu văn bản (23 dòng gốc từ toàn văn Luật 134/2025/QH15 và Luật 91/2025/QH15, 4 dòng thứ cấp); 8 biện pháp giám sát dẫn tới AC hoặc kiểm thử có thật; mục Việc chưa xác minh. `backend/tests/test_transparency_pack.py::test_self_classification_sections` | Vai A duyệt mức tự xếp; đọc bản gốc Nghị định 142/2026/NĐ-CP, phụ lục Quyết định 33/2026/QĐ-TTg, Nghị định 356/2025/NĐ-CP, Nghị định 53/2022/NĐ-CP |
| AC-F28-16 | Đạt | Vai A duyệt ngày 23/12/2026 năm thời hạn (30 ngày cho tin gốc, kho dữ liệu cá nhân, âm thanh; 12 tháng cho nhật ký và cho phản ánh về dữ liệu cá nhân), các thời hạn khác chưa duyệt. `docs/minh-bach/chinh-sach-luu-giu.md`: mười một loại dữ liệu, mỗi loại có thời hạn `[Mục tiêu]`, cách xóa hoặc ẩn danh, chỗ thực thi và trạng thái; chín loại ghi chưa thực thi hoặc thực thi một phần. `backend/tests/test_transparency_pack.py::test_retention_policy_covers_data_classes` | Vai A chốt thời hạn; tác vụ xóa theo hạn chưa có tính năng nhận (F05, F03 đề xuất) |
| AC-F28-17 | Đạt | Vai A chưa rà. Datasheet cho mọi kịch bản, `data/reference/datasheet.md`, `eval/cases/datasheet.md`; nhãn kịch bản chưa được hai người rà. `backend/tests/test_transparency_pack.py::test_datasheet_for_every_dataset` | Rà nhãn hai người (F24) |
| AC-F28-18 | Một phần | Vai D, Vai A chưa rà. Cập nhật 24/12 (Claude): `docs/minh-bach/ghi-cong.md` có dòng cho mọi nguồn mà giao diện nhắc tên, gồm các nguồn của hai màn 3D (EMSR848, Sentinel-2, GLO-30, Overture, Meta và WRI, WorldCover, Esri, GFM, GDACS); `web/public/geo3d/NOTICE.md` ghi nguồn từng tệp; điều khoản chưa ai đọc ghi rõ là chưa đọc. Mục rủi ro chủ quyền trỏ tới khung cắt nền và nhãn hai quần đảo, nêu phần còn hở của F12 T032. `backend/tests/test_transparency_pack.py::test_attribution_sources_listed`, `backend/tests/test_transparency_pack.py::test_every_source_on_screen_has_an_attribution_row`, `backend/tests/test_transparency_pack.py::test_geo3d_notice_names_every_file` | T055: trang Toàn quốc chưa ghi công Open-Meteo, chưa ghi ảnh đã cắt, chưa ghi nguồn hình tỉnh (Vai D); T074: bốn khoảng hở của hai màn 3D (Vai D) |
| AC-F28-19 | Đạt | Vai A chưa rà. `backend/tests/test_khai_bao.py`: mọi phụ thuộc trực tiếp (cả nhóm tùy chọn và nhóm dev của hai phía) và mọi gói mà `backend/src/cuunan` nhập có dòng ở mục 4; dòng "dùng ở" khớp mã nhập; số ca kiểm thử kèm commit. Ba câu sai đã biết ngày 10/12 đã sửa (pglast trả 0 dòng). `backend/tests/test_khai_bao.py::test_direct_dependencies_are_declared`, `backend/tests/test_khai_bao.py::test_imported_packages_are_declared`, `backend/tests/test_khai_bao.py::test_declared_usage_matches_imports` | Đối chiếu lại ở commit đóng băng mã 5/1/2027 |
| AC-F28-20 | Đạt | Vai A chưa rà. Dòng Goong của khai báo mục 4 có điều khoản, máy chủ (theo issue #13, chưa xác minh với Goong), dữ liệu gửi đi, chế độ, POL-007; DPIA ghi điều kiện hợp đồng (Luật 91/2025/QH15 Điều 37 khoản 2 điểm a). `backend/tests/test_khai_bao.py::test_outbound_services_declared`, `backend/tests/test_transparency_pack.py::test_dpia_outbound_channels_zero_real_pii` | Xác minh vị trí máy chủ với Goong; đọc bản gốc Nghị định 356/2025/NĐ-CP Điều 7 |
