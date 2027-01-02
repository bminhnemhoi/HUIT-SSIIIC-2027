# F11 — Xếp ưu tiên: quy tắc, đa tiêu chí, sàn P1 và từ chối

<!--
  Spec của F11 theo mẫu dự án (.specify/templates/overrides/spec-template.md).
  Quy ước: docs/FEATURES.md mục 5. Tự kiểm: python tools/check_specs.py --strict specs/011-triage-scoring
  Spec không chứa tên công nghệ; công nghệ và đường dẫn mã nằm ở plan.md (trừ mục "Hiện trạng").
-->

**Mã tính năng**: F11
**Mô-đun**: M2 (Lõi Trí tuệ đa tác tử)
**Giai đoạn**: GĐ0 + GĐ1
**Cỡ**: M
**Vai phụ trách**: Vai C (AI/NLP và đánh giá); phối hợp Vai E (kiểm thử, phát lại S1, đo trước và sau), Vai B (điểm gọi xếp lại và vòng kiểm tra định kỳ trong bộ điều phối), Vai D (nhãn nguồn của lý do trên bàn trực, GĐ1), Vai A (duyệt ngưỡng θ1 và các câu hỏi mở)
**Chủ spec**: Tiến (theo #2) — bản nháp do Minh chuẩn bị để Tiến dùng hoặc sửa
**Nhánh spec**: `docs/speckit-specs`
**Thư mục**: `specs/011-triage-scoring/`
**Ngày tạo**: 2026-12-10
**Trạng thái**: Nháp
**Đầu vào**: `docs/FEATURES.md` mục 1 (phụ thuộc), mục 2 (dòng F11), mục 3 (F11); hiến pháp `.specify/memory/constitution.md` (nguyên tắc I, II, IV, VI, VII); ADR-0003; đề án `docs/DE-AN-SAN-PHAM.md` mục 5.3 và 5.4; `docs/kien-truc/README.md` mục 6 và 7; bản idea thống nhất (issue #13) mục 5, 6.2, 8, 9, 10

## Tóm tắt

F11 quyết định mức ưu tiên của mỗi sự vụ bằng luật và công thức công khai, không để mô hình ngôn ngữ quyết.
Luật tính mạng `R_TINH_MANG_*` đặt sàn P1; điểm khẩn cấp U (0–100) tính từ sáu tiêu chí có trọng số minh
họa; tính khả thi A tách khỏi U để ca thiếu vị trí được hỏi lại chứ không bị đẩy xuống đáy; độ tin cậy C chỉ
dùng để sắp thứ tự gọi lại và không bao giờ làm rơi một ca có dấu hiệu nguy hiểm tính mạng. Khi không đủ chắc,
hệ thống từ chối tự quyết (`CHO_NGUOI_DUYET`) và đưa sự vụ vào hàng chờ người duyệt. Người dùng là cán bộ trực
bàn xã và người chỉ huy, những người đọc lý do để duyệt, sửa hay ghi đè.

Ở GĐ0 (Vòng Loại 12/12/2026), luật, công thức và sàn P1 đã chạy trong mã. Còn thiếu: ngưỡng θ1 (U cao mà không
có luật tính mạng thì phải chờ người), kiểm thử tự động cho tiêu chí 1 và 2, và lỗi đã biết "hệ thống tự hạ P1
khi xếp lại" (F01 sửa, F11 kiểm lại). Ở GĐ1 (Chung kết 08/01/2027) thêm lý do do mô hình viết có trích mã bằng
chứng, từ chối có hiệu chuẩn trên tập giữ riêng, phân tích độ nhạy trọng số và chấm lại theo thời gian chờ.
Giá trị đo được: recall P1 theo sự vụ, số ca thật bị hạ mức vì bị nghi là giả, tỷ lệ chuyển cho người; tất cả
gắn nhãn [Mục tiêu] cho tới khi đo trên tập giữ riêng.

## Clarifications

### Phiên 2026-12-10

- H: θ1 và θ2 lấy giá trị nào ở GĐ0, và đặt ở đâu? → Đ: θ2 = 40, đúng ngưỡng P2 đang dùng trong mã, để kết quả
  phát lại hiện có không đổi ở biên P2/P3. θ1 = 65 là giá trị khởi đầu minh họa. Khi không có luật tính mạng,
  U ≥ 65 chỉ xảy ra khi tin có nguy hiểm cao (nước đang lên hoặc mắc kẹt) cộng thêm nhóm dễ tổn thương, nhiều
  người hoặc chờ lâu, đúng vùng "gần P1" mà đề án muốn người xem; ca nước đang lên không có người dễ tổn thương
  cho U khoảng 48–50 và vẫn là P2. Cả hai là tham số cấu hình theo địa bàn, phải thỏa θ2 < θ1 ≤ 100, và được
  ghi vào bản ghi xếp mức của nhật ký cùng phiên bản mô hình chấm. Hiệu chuẩn thật ở GĐ1 (User Story 4 và 5).
  Căn cứ: đề án mục 5.3 ("P2 nếu U ≥ θ2"; "θ1, θ2 hiệu chuẩn ở thí điểm"); ADR-0003; `docs/kien-truc/README.md`
  mục 3 (ngưỡng θ1, θ2 thuộc cấu hình); hiến pháp nguyên tắc IV (ngưỡng và phiên bản ghi kèm mỗi quyết định).
  Vai A xác nhận giá trị trước Chung kết.
- H: Ở GĐ0 có cần đường lý do do mô hình ngôn ngữ viết không? → Đ: Không. Lát cắt Vòng Loại chạy OFFLINE nên lý
  do luôn sinh theo mẫu từ các luật đã kích hoạt, mang nhãn `rules`. Cổng kiểm `evidence_ids` và bước viết lý do
  bằng mô hình làm ở GĐ1 (User Story 3); AC-F11-04 vì vậy thuộc story GĐ1. Căn cứ: `docs/FEATURES.md` mục 2 (cột
  GĐ0 của F11: "Luật + công thức + sàn P1, ngưỡng đơn giản"); ADR-0003 ("Ở OFFLINE, lý do sinh theo mẫu");
  `docs/kien-truc/README.md` mục 7 (khi xuống cấp, tắt bước viết lý do dài trước tiên).
- H: F11 có tự sửa lỗi "xếp lại tự hạ P1" không? → Đ: Không làm lại. F01 làm hàm giữ sàn P1 và sửa điểm gọi xếp
  lại trong bộ điều phối; F18 nối cổng chính sách để lần hệ thống đề nghị hạ P1 có bản ghi chặn. F11 định nghĩa
  hành vi mong đợi ở AC-F11-06 và kiểm lại sau khi hai phần đó được gộp. Căn cứ:
  `specs/001-domain-state-machine/research.md` mục R-05 (phối hợp với F11); `specs/018-policy-guardian/spec.md`
  mục Phụ thuộc; issue #13 mục 5 và mục 10.

## Kịch bản người dùng và kiểm thử (User Scenarios & Testing) *(bắt buộc)*

AC-F11-01 … AC-F11-04 là nguyên văn tiêu chí 1–4 của F11 ở `docs/FEATURES.md` mục 3. AC-F11-05 trở đi là kịch
bản bổ sung từ mô tả F11, ADR-0003, đề án mục 5.3–5.4, issue #13 (mục 5, 6.2, 8) và lần đối chiếu mã ngày
10/12/2026.

### User Story 1 — Sàn P1 có lý do và công bằng giữa các cách viết [GĐ0] (Ưu tiên story: Cao)

**Vai trò người dùng**: cán bộ trực bàn xã (`truc_xa`); người chỉ huy (`chi_huy`) đọc lý do

Mỗi tin kêu cứu, sau khi được trích trường và gộp thành sự vụ, phải nhận một mức ưu tiên có lý do bằng tiếng
Việt: luật tính mạng nào đã kích hoạt, U bao nhiêu, từng tiêu chí bao nhiêu, độ tin cậy C, vị trí ở cấp nào.
Ca có dấu hiệu nguy hiểm tính mạng luôn là P1, kể cả khi tin viết không dấu, thiếu vị trí, độ tin cậy thấp hay
có tin mới gộp vào sau đó.

**Vì sao ưu tiên này**: "ưu tiên có lý do" là một trong năm thứ không bao giờ cắt khỏi GĐ0 (danh mục mục 2;
báo cáo mục 10.1). Bỏ sót P1 là lỗi an toàn nặng nhất; issue #13 mục 8 đặt recall P1 là chỉ số an toàn.

**Kiểm thử độc lập**: đưa từng tin tổng hợp qua bước tiếp nhận ở chế độ OFFLINE, đọc mức, `rule_hits`,
`criteria` và lý do của sự vụ; không cần bàn trực hay đội.

**Kịch bản chấp nhận**:

1. **AC-F11-01** — **Given** sự vụ "nước lên tới mái, ban đêm, có trẻ sơ sinh", **When** chấm, **Then** `category = P1`, `rule_hits` chứa ít nhất một `R_TINH_MANG_*` và `criteria` có đủ sáu tiêu chí.
2. **AC-F11-02** — **Given** hai tin có cùng giá trị trường nhưng một tin viết không dấu, **When** chấm, **Then** U và `category` của hai tin giống hệt nhau (kiểm tra công bằng).
3. **AC-F11-05** — **Given** sự vụ có luật `R_TINH_MANG_*` kích hoạt nhưng độ tin cậy C thấp (ví dụ C = 0,05) và độ tin cậy trích xuất thấp, **When** chấm, **Then** `category = P1`, `abstained = false`, và lý do ghi "độ tin cậy thấp: giữ P1, xác minh song song" (gọi lại, hỏi tổ trưởng) thay vì chờ xác minh xong mới đề xuất đội (issue #13 mục 6.2: độ tin cậy không bao giờ làm rơi ca nguy hiểm tính mạng).
4. **AC-F11-06** — **Given** sự vụ đã được hệ thống xếp P1 nhờ luật mắc kẹt khi nước lên, **When** gộp thêm tin không dấu cùng số liên lạc và cùng thôn "nuoc dang rut roi nhung ca nha van con ket tren mai o thon My Xuan" khiến lần xếp lại không còn luật tính mạng nào kích hoạt, **Then** mức vẫn là P1, trạng thái sự vụ không đổi, lý do ghi hệ thống đề xuất hạ mức và chờ người quyết, và nhật ký không có lần hạ mức nào mang tác nhân hệ thống (phần sửa thuộc F01 và F18; F11 kiểm lại).
5. **AC-F11-07** — **Given** tin khẩn "cứu với nước lên nhanh quá có em bé 2 tháng" không có vị trí nên tính khả thi A thấp, **When** chấm, **Then** `category = P1` (A không làm đổi mức hay U), sự vụ vào `NEED_INFO` và người dân nhận mẫu tin xác nhận rồi mẫu tin hỏi vị trí.

---

### User Story 2 — Ngưỡng từ chối: ca khẩn không có luật tính mạng chờ người [GĐ0] (Ưu tiên story: Cao)

**Vai trò người dùng**: cán bộ trực bàn xã (`truc_xa`) xử lý hàng chờ duyệt; người chỉ huy (`chi_huy`)

Khi U cao mà không luật tính mạng nào kích hoạt, hệ thống không tự xếp P2 mà đưa sự vụ vào hàng chờ duyệt với
gợi ý "xem xét P1", để người trực gọi lại và chọn mức. Khi sự vụ chỉ có tin chia sẻ lại mang dấu hiệu tính
mạng, hệ thống cũng chờ người xác minh nguồn nhưng không bao giờ tự loại sự vụ. Mọi ngưỡng dùng để quyết được
ghi vào nhật ký để kiểm tra lại được.

**Vì sao ưu tiên này**: ngưỡng từ chối là phần "ngưỡng đơn giản" của GĐ0 và là tiêu chí 3 của danh mục. Lần đối
chiếu mã ngày 10/12 cho thấy tin "nước đang lên, 12 người, 4 đứa nhỏ" ra P2 với U = 65,5 mà không ai xem.

**Kiểm thử độc lập**: chấm các sự vụ tổng hợp có U ở hai phía θ1 và θ2; kiểm mức, cờ từ chối, trạng thái
`REVIEW`, hàng chờ duyệt và dữ liệu kèm của bản ghi xếp mức trong nhật ký.

**Kịch bản chấp nhận**:

1. **AC-F11-03** — **Given** U ≥ θ1 mà không luật tính mạng nào kích hoạt, **When** chấm, **Then** `category = CHO_NGUOI_DUYET`, `abstained = true` và sự vụ vào `REVIEW` (tiêu chí 3 của danh mục).
2. **AC-F11-08** — **Given** tin không dấu dùng tên huyện cũ "nuoc len 4 tac, nha 3 nguoi o thon My Xuan xa Hoa Thinh huyen Tay Hoa" không có luật tính mạng, dữ liệu trích xuất chắc chắn và U < θ1, **When** chấm, **Then** U ≥ θ2 cho `category = P2`, U < θ2 cho `category = P3`; và bản ghi xếp mức trong nhật ký ghi θ1, θ2, phiên bản bộ luật và phiên bản mô hình chấm đã dùng.
3. **AC-F11-09** — **Given** tin chia sẻ lại "Mọi người xem video này, ông cụ ngồi trên nóc nhà kêu cứu ở Hòa Thịnh, nước cuồn cuộn. Share mạnh!" là tin duy nhất của sự vụ, **When** chấm, **Then** `category = CHO_NGUOI_DUYET`, `abstained = true`, `rule_hits` vẫn giữ luật `R_TINH_MANG_*` đã kích hoạt cùng mã tin lan truyền, sự vụ vào `REVIEW` và nằm trong hàng chờ duyệt; **When** tác nhân hệ thống đề nghị bác bỏ một sự vụ có luật tính mạng, **Then** bị chặn, chỉ người duyệt đổi mức hoặc bác bỏ.

---

### User Story 3 — Lý do do mô hình viết phải trích bằng chứng [GĐ1] (Ưu tiên story: Trung bình)

**Vai trò người dùng**: cán bộ trực bàn xã (`truc_xa`), người chỉ huy (`chi_huy`); người đánh giá (nội bộ)

Ở ONLINE, một mô hình ngôn ngữ được viết lý do dễ đọc hơn mẫu. Lý do đó chỉ là lời giải thích: phải trích mã
bằng chứng có thật trong sự vụ, không được đổi mức, và khi sai thì bị thay bằng lý do theo mẫu. Người đọc luôn
biết lý do do ai viết.

**Vì sao ưu tiên này**: tiêu chí 4 của danh mục và ADR-0003; không cần cho demo OFFLINE nên để GĐ1.

**Kiểm thử độc lập**: dùng lý do giả lập của mô hình (đúng, sai mã bằng chứng, không trích mã) cho một quyết
định đã có; kiểm lý do cuối, nhãn nguồn và mức.

**Kịch bản chấp nhận**:

1. **AC-F11-04** — **Given** LLM viết lý do không trích `evidence_ids` hợp lệ, **When** kiểm tra, **Then** lý do bị thay bằng lý do theo mẫu từ các luật đã kích hoạt và `category` không đổi (tiêu chí 4 của danh mục).
2. **AC-F11-10** — **Given** cùng một sự vụ và hai lý do khác nhau do mô hình viết, cả hai trích mã bằng chứng hợp lệ, **When** chấm và gắn lý do, **Then** `category`, U, `rule_hits` và `abstained` giống hệt nhau; lý do không bao giờ là đầu vào của bước quyết định mức.
3. **AC-F11-11** — **Given** chế độ OFFLINE hoặc DEGRADED, **When** chấm, **Then** lý do là lý do theo mẫu mang nhãn `rules`, bước viết lý do bằng mô hình không chạy, còn mức và U giống hệt khi chấm ở ONLINE với cùng dữ liệu.

---

### User Story 4 — Từ chối có hiệu chuẩn trên tập giữ riêng [GĐ1] (Ưu tiên story: Trung bình)

**Vai trò người dùng**: người đánh giá (nội bộ); cán bộ trực (`truc_xa`) nhận hàng chờ duyệt

Ngưỡng chuyển cho người được hiệu chuẩn trên một tập có nhãn tách riêng, để trong phần hệ thống tự chấp nhận
tỷ lệ sai không vượt mức đặt trước. Khi bộ hiệu chuẩn cho tập dự đoán có từ hai mức trở lên, hệ thống chờ
người. Tỷ lệ chuyển cho người luôn được báo cáo cạnh độ chính xác.

**Vì sao ưu tiên này**: cột GĐ1 của danh mục ("Conformal"); đề án mục 5.4. Cần tập S2 giữ riêng (F24).

**Kiểm thử độc lập**: chạy bộ hiệu chuẩn trên một tập tổng hợp nhỏ có nhãn; kiểm cách tách tập, ngưỡng sinh ra
và báo cáo; chấm sự vụ có tập dự đoán nhiều mức.

**Kịch bản chấp nhận**:

1. **AC-F11-12** — **Given** S3 làm tập hiệu chuẩn, tách theo sự vụ, và S2, S4 là tập giữ riêng chỉ đo một lần (Vai A quyết 31/12/2026), **When** đo trên tập giữ riêng, **Then** trong các sự vụ hệ thống tự chấp nhận, tỷ lệ sai mức ≤ 5% [Mục tiêu], và báo cáo ghi kèm tỷ lệ chuyển cho người, số ca và khoảng tin cậy.
2. **AC-F11-13** — **Given** sự vụ không có luật tính mạng mà tập dự đoán của bộ hiệu chuẩn chứa từ hai mức trở lên, **When** chấm, **Then** `category = CHO_NGUOI_DUYET` và `abstained = true`; **Given** sự vụ có luật tính mạng, **Then** vẫn P1 bất kể tập dự đoán.

---

### User Story 5 — Phân tích độ nhạy trọng số [GĐ1] (Ưu tiên story: Trung bình)

**Vai trò người dùng**: người đánh giá (nội bộ); trưởng nhóm (Vai A) trình bày trước hội đồng

Trọng số hiện là minh họa. Trước Chung kết, đội phải chỉ ra mức ưu tiên đổi bao nhiêu khi trọng số đổi, và
khẳng định sàn P1 không phụ thuộc trọng số.

**Vì sao ưu tiên này**: cột GĐ1 của danh mục ("độ nhạy trọng số"); ADR-0003 mục Hệ quả.

**Kiểm thử độc lập**: chạy công cụ độ nhạy trên một tập sự vụ tổng hợp cố định; kiểm bảng kết quả.

**Kịch bản chấp nhận**:

1. **AC-F11-14** — **Given** trọng số khởi đầu và một tập sự vụ có nhãn, **When** đổi từng trọng số ±10% và ±20% [Mục tiêu] rồi chuẩn hóa lại tổng bằng 1, **Then** báo cáo số sự vụ đổi mức theo từng tiêu chí và từng hướng đổi (P2↔P3, P2↔`CHO_NGUOI_DUYET`), và không sự vụ P1 nào mất mức P1.

---

### User Story 6 — Chấm lại theo thời gian chờ [GĐ1] (Ưu tiên story: Thấp)

**Vai trò người dùng**: cán bộ trực bàn xã (`truc_xa`)

Sự vụ P3 hay P2 không được bị bỏ quên: thời gian chờ là một tiêu chí của U, nên vòng kiểm tra định kỳ phải tính
lại U, chỉ được nâng mức, không bao giờ hạ và không đụng quyết định của người.

**Vì sao ưu tiên này**: đề án mục 5.3 điểm 3; hiện U chỉ được tính lại khi có tin mới. Giá trị thấp hơn các
story khác vì sự vụ chờ lâu đã có cảnh báo riêng cho P1 (I4) và chuyển `STALE` cho tin báo hộ (I5).

**Kiểm thử độc lập**: tua đồng hồ kịch bản, chạy vòng kiểm tra định kỳ, đọc mức và nhật ký.

**Kịch bản chấp nhận**:

1. **AC-F11-15** — **Given** sự vụ P3 do hệ thống xếp, không có tin mới trong 6 giờ [Mục tiêu], **When** vòng kiểm tra định kỳ chạy, **Then** U được tính lại với thời gian chờ mới; nếu U đạt θ2 thì sự vụ lên P2 kèm một bản ghi xếp mức; mức không bao giờ bị hạ; sự vụ có quyết định của người giữ nguyên mức; nếu mức không đổi thì không ghi thêm bản ghi.

---

### Trường hợp biên (Edge Cases)

- Tin không dấu, teencode hoặc dùng tên huyện, tỉnh trước 1/7/2025: bước chuẩn hóa và trích xuất (F06, F07) đưa
  về cùng giá trị trường; F11 chỉ đọc trường nên U và mức phải giống hệt (AC-F11-02). Lỗi nằm ở trích xuất thì
  sửa ở F06, F07, không bù trong F11.
- U đúng bằng θ1: tính là "U ≥ θ1", nên chờ người (AC-F11-03). U đúng bằng θ2: P2.
- Cấu hình sai (θ1 ≤ θ2, hoặc ngoài khoảng 0–100): hệ thống từ chối khởi động với thông báo tiếng Việt, không âm
  thầm dùng giá trị mặc định.
- Sự vụ có cả tin kêu cứu và tin "đã an toàn": giữ P1 nếu có luật tính mạng, lý do nhắc gọi lại; không có luật
  tính mạng thì chờ người. Sự vụ chỉ gồm tin "đã an toàn": P3 theo dõi, không đề xuất đội, không chạy nhánh θ1.
- Tin chia sẻ lại gộp với một tin trực tiếp: sự vụ không còn "chỉ có tin chia sẻ lại", luật tính mạng đặt P1
  như thường.
- Sự vụ không có vị trí: vẫn chấm và giữ P1 nếu có luật tính mạng; sự vụ ở `NEED_INFO` cho tới khi có vị trí
  (AC-F11-07). U không phụ thuộc vị trí.
- Bằng chứng "trong vùng ngập" hiện đến từ đa giác tổng hợp đặt quanh tâm xã (F10): luật dựa trên "đang ở trong
  vùng nước" có thể kích hoạt nhờ dữ liệu tổng hợp. Khi F10 thay lớp ngập thật, chạy lại thanh an toàn S1 và
  ghi số luật kích hoạt trước và sau (GĐ1).
- Tiêu chí tính mạng chưa tính yếu tố "ban đêm" dù đề án có nêu: AC-F11-01 vẫn đạt nhờ luật trẻ sơ sinh trong
  vùng nước. Việc thêm yếu tố này được xét trong phân tích độ nhạy (GĐ1); không đổi công thức trước giờ đóng băng.
- Số người rất lớn (điểm sơ tán, nhóm trên 50 người): tiêu chí số người bão hòa ở 1; tin chỉ xin nhu yếu phẩm
  vẫn P3 nếu không có nhóm dễ tổn thương.
- Người trực đã xếp mức: lần xếp lại do tin mới không được ghi đè xuống mức thấp hơn; chỉ được nâng lên P1 khi
  tin mới kích hoạt luật tính mạng. Lưu ý mã hiện tại: lần xếp lại nâng lại P1 mỗi khi kết quả chấm là P1, kể cả khi
  luật tính mạng đó đã có lúc người hạ mức có lý do (nghiêng về an toàn nhưng làm mất quyết định của người). Hành vi
  này thuộc F13 (duyệt và ghi đè); F11 không đổi trước giờ đóng băng.
- Sự vụ đã qua `TRIAGED` (đã đề xuất, đã giao đội) mà lần xếp lại cho U ≥ θ1 hoặc rơi vào nhánh từ chối: mức hiển
  thị đổi sang `CHO_NGUOI_DUYET` nhưng trạng thái giữ nguyên, không vào `REVIEW`, không rút đội (đúng cách mã hiện
  tại xử lý các nhánh từ chối khác). Kiểm trong T011.
- Mất mạng giữa chừng: chấm không cần mạng. Ở GĐ1, nếu bước viết lý do bằng mô hình lỗi hoặc quá hạn thì dùng
  lý do theo mẫu, mức không đổi.
- Đầu ra trích xuất sai cấu trúc không tới được F11 (bị giữ ở hàng "Cần người xem" của F07).

## Yêu cầu (Requirements) *(bắt buộc)*

### Yêu cầu chức năng (Functional Requirements)

- **FR-001**: Hệ thống PHẢI xếp P1 cho mọi sự vụ có ít nhất một luật `R_TINH_MANG_*` kích hoạt trên các tin chưa báo an toàn, bất kể U, độ tin cậy C, tính khả thi A hay độ tin cậy trích xuất; ngoại lệ chỉ gồm sự vụ chỉ có tin chia sẻ lại (FR-010) và quyết định của người (đổi mức có lý do hoặc bác bỏ, qua F13), mà lần xếp lại của hệ thống không được ghi đè xuống (AC-F11-01, AC-F11-05).
- **FR-002**: Hệ thống PHẢI tính U = 100 × (0,30 tính mạng + 0,20 dễ tổn thương + 0,15 thời gian chờ + 0,15 nguy cơ xấu đi + 0,10 số người + 0,10 cô lập), mỗi tiêu chí chuẩn hóa về 0–1, ghi đủ sáu tiêu chí vào `TriageDecision` và công khai trọng số cho người kiểm tra trên giao diện (AC-F11-01).
- **FR-003**: Luật và công thức KHÔNG ĐƯỢC đọc văn bản tự do, văn phong, dấu, kênh gửi hay việc người báo là người thân; chỉ đọc các trường đã trích và bằng chứng (AC-F11-02).
- **FR-004**: Khi U ≥ θ1 mà không luật tính mạng nào kích hoạt, hệ thống PHẢI xếp `CHO_NGUOI_DUYET`, đặt `abstained = true`, ghi lý do có gợi ý "xem xét P1", và sự vụ đang ở `TRIAGED` PHẢI vào `REVIEW` cùng hàng chờ duyệt; sự vụ đã qua `TRIAGED` (đã đề xuất hay đã giao đội) giữ trạng thái, không bị rút đội (AC-F11-03).
- **FR-005**: Khi không có luật tính mạng và không từ chối, hệ thống PHẢI xếp P2 nếu U ≥ θ2 và P3 nếu ngược lại; sự vụ chỉ gồm tin "đã an toàn" và sự vụ chỉ xin nhu yếu phẩm không có nhóm dễ tổn thương là P3; tin mâu thuẫn, độ tin cậy trích xuất thấp hoặc C < 0,25 khi không có luật tính mạng thì `CHO_NGUOI_DUYET` (AC-F11-08).
- **FR-006**: θ1 và θ2 PHẢI là tham số cấu hình thỏa θ2 < θ1 ≤ 100; mỗi bản ghi xếp mức trong nhật ký PHẢI ghi θ1, θ2, phiên bản bộ luật và phiên bản mô hình chấm; đổi giá trị mặc định của ngưỡng hay trọng số PHẢI đổi phiên bản mô hình chấm (AC-F11-08).
- **FR-007**: Độ tin cậy C KHÔNG ĐƯỢC làm hạ mức hay loại một sự vụ có luật tính mạng; C chỉ dùng để sắp thứ tự gọi lại và hiển thị; với P1 có C thấp, lý do PHẢI nhắc xác minh song song (AC-F11-05).
- **FR-008**: Lần xếp lại do hệ thống KHÔNG ĐƯỢC hạ một sự vụ đang P1; mức thấp hơn do công thức đề xuất chỉ được ghi là đề xuất chờ người quyết (hàm giữ sàn thuộc F01, cổng chặn thuộc F18) (AC-F11-06).
- **FR-009**: Tính khả thi A PHẢI tính tách khỏi U; A thấp kích hoạt hỏi lại người dân, KHÔNG ĐƯỢC làm đổi mức, đổi U hay đẩy sự vụ xuống đáy hàng đợi (AC-F11-07).
- **FR-010**: Sự vụ chỉ có tin chia sẻ lại mà có luật tính mạng PHẢI vào `CHO_NGUOI_DUYET`, giữ mã luật tính mạng để người duyệt thấy; hệ thống KHÔNG ĐƯỢC tự bác bỏ sự vụ có luật tính mạng (AC-F11-09).
- **FR-011**: Lý do PHẢI bằng tiếng Việt có dấu, tối đa 800 ký tự, nêu mức, các luật đã kích hoạt, U, từng tiêu chí, C và cấp vị trí; KHÔNG ĐƯỢC chứa số điện thoại, họ tên hay địa chỉ chi tiết của người dân (AC-F11-01, AC-F11-11).
- **FR-012**: Từ GĐ1, lý do do mô hình viết PHẢI trích ít nhất một mã bằng chứng và mọi mã trích phải thuộc sự vụ; sai thì thay bằng lý do theo mẫu và ghi một bản ghi nhật ký; lý do KHÔNG ĐƯỢC là đầu vào của bước quyết định mức (AC-F11-04, AC-F11-10).
- **FR-013**: Lý do PHẢI mang nhãn nguồn (`rules` cho lý do theo mẫu; `live` hoặc `cached` cho lý do do mô hình viết); ở OFFLINE và DEGRADED chỉ dùng lý do theo mẫu (AC-F11-11).
- **FR-014**: Từ GĐ1, ngưỡng hiệu chuẩn PHẢI tính trên S3, không bao giờ trên tập giữ riêng, và báo cáo kèm tỷ lệ chuyển cho người; Chung kết không bật ngưỡng này (Vai A quyết 31/12/2026). Khi bật, tập dự đoán có từ hai mức trở lên thì `CHO_NGUOI_DUYET`; sàn P1 luôn đứng trước (AC-F11-12, AC-F11-13).
- **FR-015**: Từ GĐ1, đội PHẢI có công cụ phân tích độ nhạy trọng số cho biết số sự vụ đổi mức theo từng tiêu chí, và chứng minh sàn P1 không phụ thuộc trọng số (AC-F11-14).
- **FR-016**: Từ GĐ1, vòng kiểm tra định kỳ PHẢI chấm lại sự vụ do hệ thống xếp để cập nhật thời gian chờ; chỉ được nâng mức, không đụng quyết định của người, chỉ ghi bản ghi khi mức đổi (AC-F11-15).
- **FR-017**: F11 KHÔNG ĐƯỢC tự đổi trạng thái sự vụ ngoài hai chuyển (`UNCONFIRMED` hoặc `CONFIRMED`) sang `TRIAGED` và `TRIAGED` sang `REVIEW`, cả hai qua hàm chuyển trung tâm; mỗi lần chấm sinh đúng một bản ghi xếp mức trong nhật ký (AC-F11-03, AC-F11-08).

### Thực thể chính (Key Entities)

- **`Incident` (vai trò `VerifiedIncident`)**: sự vụ đã gộp. F11 đọc các trường đã trích (nguy hiểm, nhóm dễ tổn
  thương, xu hướng nước, số người, cấp vị trí), các tin đã trích (cờ "đã an toàn", "chia sẻ lại", "mất liên lạc",
  độ tin cậy trích xuất, có khóa liên lạc hay không), bằng chứng và C; F11 ghi trường quyết định.
- **`TriageDecision`**: quyết định mức gồm U, C, A, sáu tiêu chí, mức, cờ từ chối, mã luật đã kích hoạt, lý do, mã
  bằng chứng, phiên bản bộ luật và mô hình chấm, tác nhân quyết, lý do ghi đè của người.
- **Luật tính mạng**: tám luật `R_TINH_MANG_*` là hàm thuần trên các trường của sự vụ; mã luật phụ (tin báo an
  toàn, tin lan truyền, thiếu vị trí, chỉ nhu yếu phẩm) chỉ để giải thích.
- **Ngưỡng θ1, θ2**: tham số cấu hình theo địa bàn, ghi trong nhật ký.
- **Lý do do mô hình viết (GĐ1)**: văn bản, mã bằng chứng được trích, nhãn nguồn; chỉ là lời giải thích.

## Hợp đồng dữ liệu vào/ra

| Hướng | Hợp đồng | Trường dùng tới | Validator ngữ nghĩa cần có |
|---|---|---|---|
| Vào | `Incident` (vai trò `VerifiedIncident`) | hazards, vulnerable, water_trend, people_count, location.resolution, evidence, credibility, first_reported_at, requests | Sự vụ đã qua gộp và sổ bằng chứng (F09, F10); không trường văn bản tự do nào được đọc |
| Vào | `ExtractedRequest` (trong sự vụ) | says_already_safe, is_reshare, contact_lost, extraction_confidence, contact_ref (chỉ biết có hay không) | Đã qua validator của F07: có ít nhất một nguy hiểm, tọa độ trong địa bàn |
| Vào | `EvidenceItem` | evidence_id, type (vùng ngập, gọi lại) | Kết quả gọi lại nhất quán với loại bằng chứng (đã có) |
| Ra | `TriageDecision` | urgency, credibility, actionability, criteria (sáu khóa), category, abstained, rule_hits, rationale_vi, evidence_ids, ruleset_version, model_version, decided_by, override_reason | Mức P1 do hệ thống đặt phải có luật tính mạng; đã từ chối thì mức phải là chờ người duyệt; quyết định của người phải có lý do (đã có). Đủ sáu tiêu chí được bảo đảm bằng kiểm thử của F11 (AC-F11-01), không thêm validator vào hợp đồng chung trước giờ đóng băng |
| Ra | `DecisionLogEntry` (hành động xếp mức) | category, urgency, credibility, credibility_parts, rule_hits, abstained, decided_by, model_version; thêm theta1, theta2 | Dữ liệu kèm không chứa dữ liệu cá nhân thô |
| Ra | `ProposedAction` | F11 không sinh trực tiếp; đề nghị hạ mức khi xếp lại do phần của F01 và F18 gửi qua cổng | Luật POL-001 chặn tác nhân hệ thống |
| Ra (GĐ1) | `TriageRationale` (mới) | text_vi, cited_evidence_ids, source, model_version | Mã bằng chứng được trích khác rỗng và thuộc sự vụ; tối đa 800 ký tự; không có dáng số điện thoại |
| Ra (GĐ1) | `ConformalThresholds` (mới) | phiên bản, tập hiệu chuẩn, mức sai cho phép, ngưỡng theo mức | Phần hiệu chuẩn và phần kiểm thử không chung sự vụ |

## Trạng thái nghiệp vụ chạm tới

| Từ | Sang | Tác nhân được phép | Ghi chú |
|---|---|---|---|
| `UNCONFIRMED` hoặc `CONFIRMED` | `TRIAGED` | hệ thống (bộ điều phối, ngay sau khi chấm) | Qua hàm chuyển trung tâm; một bản ghi đổi trạng thái kèm bản ghi xếp mức |
| `TRIAGED` | `REVIEW` | hệ thống, khi `abstained = true` | Mở hàng chờ duyệt; bộ điều phối dừng chờ người |
| `REVIEW` | `TRIAGED` hoặc `REJECTED` | người (`truc_xa`, `chi_huy`) qua F13 | F11 chỉ cung cấp đề xuất; bác bỏ sự vụ có luật tính mạng chỉ người làm được (POL-005) |
| `NEED_INFO` | không đổi | — | F11 vẫn chấm để P1 không bị mất trong lúc chờ vị trí |
| `TRIAGED` (P1) | không đổi khi xếp lại | — | Giữ sàn P1: không chuyển trạng thái, không hạ mức (F01, F18) |

## Bất biến liên quan

| Mã | Tính năng giữ bất biến thế nào | Kịch bản chứng minh |
|---|---|---|
| AG2 | Mức do luật và công thức quyết; mô hình ngôn ngữ chỉ viết lý do (GĐ1), lý do không là đầu vào quyết định | AC-F11-02, AC-F11-04, AC-F11-10 |
| AG4 | Hệ thống không hạ P1 khi xếp lại, kể cả khi C giảm; chỉ người có vai trò hạ P1, có lý do và bản ghi | AC-F11-05, AC-F11-06 |
| I3 | Sàn P1 từ luật tính mạng; sự vụ tính mạng không bao giờ bị hệ thống tự loại, kể cả khi chỉ có tin chia sẻ lại | AC-F11-01, AC-F11-06, AC-F11-09 |
| I4 | P1 được nhận ra ngay lần chấm đầu (kể cả khi thiếu vị trí) để đồng hồ T phút bắt đầu; ca "gần P1" đứng ngay sau P1 trong hàng đợi | AC-F11-01, AC-F11-07, AC-F11-03 |
| I6 | Hệ thống không bác bỏ; chỉ người đưa sự vụ vào `REJECTED` | AC-F11-09 |
| I7 | Mỗi lần chấm sinh một bản ghi xếp mức; mỗi chuyển trạng thái đi qua hàm chuyển trung tâm | AC-F11-08 |
| AG1 | Lý do do mô hình viết qua hợp đồng và validator trước khi lưu (GĐ1) | AC-F11-04 |
| AG6 | Bước viết lý do không gửi dữ liệu cá nhân thô ra mô hình đặt ở nước ngoài (GĐ1) | AC-F11-11 |
| AG7 | Chấm chạy OFFLINE; lý do có nhãn nguồn | AC-F11-11 |
| AG8 | Trọng số, θ1, θ2 là giá trị minh họa; mọi chỉ tiêu gắn [Mục tiêu] | AC-F11-12, AC-F11-14 |

## Vai trò của LLM

- **LLM làm**: (GĐ1, chỉ ở ONLINE) viết lý do tiếng Việt dễ đọc cho một quyết định đã có, bắt buộc trích mã bằng
  chứng của sự vụ. Gián tiếp: các trường F11 đọc do bước trích xuất (F07) điền, có thể bằng mô hình, và đã qua hợp
  đồng cùng validator.
- **LLM không làm**: không quyết mức, không tính U, không chọn luật, không đặt cờ từ chối, không đổi trạng thái,
  không bác bỏ, không gửi tin. Văn bản lý do không bao giờ được đọc lại làm đầu vào quyết định.
- **Khi LLM hỏng hoặc vắng**: lý do sai cấu trúc, trích mã bằng chứng không có, quá hạn, hoặc đang ở OFFLINE hay
  DEGRADED thì dùng lý do theo mẫu từ các luật đã kích hoạt (nhãn `rules`); mức không đổi; lần thay được ghi nhật
  ký. Không đưa sự vụ vào hàng "Cần người xem" chỉ vì lý do hỏng, vì quyết định mức vẫn hợp lệ.

## Hành động có hậu quả và người phê duyệt

| Hành động | Vai trò phê duyệt | Điểm dừng chờ duyệt | Mã luật chính sách | Bản ghi nhật ký |
|---|---|---|---|---|
| Xếp mức P1, P2, P3 hoặc chờ người duyệt | Không cần duyệt: là đề xuất nội bộ, chưa ra ngoài; người trực xem và sửa qua F13 | — | — | Bản ghi xếp mức mỗi lần chấm |
| Đưa sự vụ vào hàng chờ duyệt | Hệ thống tự làm; người quyết ở hàng chờ | Điểm dừng của đồ thị duyệt (F03, F13) | — | Bản ghi đổi trạng thái `TRIAGED` sang `REVIEW` |
| Hạ mức P1 | `truc_xa` hoặc `chi_huy`, có lý do; F11 không bao giờ làm | Trước khi đổi mức | POL-001 | Bản ghi ghi đè mức (tác nhân, vai trò, mức cũ, mức mới, lý do) |
| Bác bỏ sự vụ có luật tính mạng | Chỉ người (`truc_xa`, `chi_huy`) | Hàng chờ duyệt | POL-005 | Bản ghi đổi trạng thái sang `REJECTED` |
| Gửi dữ liệu tới mô hình đặt ở nước ngoài để viết lý do (GĐ1) | Không có người duyệt; chỉ được khi văn bản đã che và chế độ là ONLINE | Trước lần gọi | POL-003 | Lần chặn |
| Đề xuất điều động dựa trên mức | `chi_huy` (F14) | Trước khi giao đội | POL-004 | Thuộc F14 |

## Hành vi theo chế độ vận hành

| Chế độ | Hành vi | Nhãn hiển thị |
|---|---|---|
| ONLINE | Luật và công thức chạy cục bộ như mọi chế độ. GĐ1: bước viết lý do bằng mô hình được bật; đầu vào chỉ gồm trường đã trích, mã luật và mã bằng chứng; gọi ra ngoài chỉ sau khi che dữ liệu cá nhân và qua POL-003; sai thì dùng lý do theo mẫu | Mức: `rules`. Lý do: `live`, `cached` hoặc `rules` |
| DEGRADED | Chấm giống hệt ONLINE; bước viết lý do bằng mô hình là thứ tắt đầu tiên khi xuống cấp, dùng lý do theo mẫu | Mức và lý do: `rules`; nhãn chế độ `DEGRADED` |
| OFFLINE | Chấm giống hệt; lý do theo mẫu; không gọi mạng nào. Đây là chế độ của demo Vòng Loại | Mức và lý do: `rules`; nhãn chế độ `OFFLINE` |

## Dữ liệu cá nhân

| Trường | Là dữ liệu cá nhân? | Nơi lưu | Ai được xem | Có đi ra ngoài hệ thống? |
|---|---|---|---|---|
| Nhóm dễ tổn thương (trẻ sơ sinh, người nằm liệt, thai phụ, bệnh nền) | Có, là thông tin sức khỏe | Trường của sự vụ; mã luật trong nhật ký | Bàn trực, chỉ huy, đội được giao | Không. GĐ1: chỉ gửi dạng mã nhóm, không kèm danh tính, sau khi che và qua POL-003 |
| Vị trí (xã, thôn, tọa độ) | Có (tọa độ là dữ liệu nhạy cảm) | Trường của sự vụ | Bàn trực, đội được giao | Không; F11 chỉ đọc cấp vị trí |
| Có hay không có khóa liên lạc (để tính A) | Không: F11 chỉ biết khóa tồn tại, không đọc số | Kho dữ liệu cá nhân riêng, tham chiếu bằng `contact_ref` | Bàn trực, đội được giao | Không |
| Số người | Không (số đếm) | Trường của sự vụ | Bàn trực, chỉ huy | Không |
| Lý do tiếng Việt | Không được chứa tên, số điện thoại, địa chỉ chi tiết | Quyết định của sự vụ; nhật ký chỉ ghi mã luật và số | Bàn trực, chỉ huy | Không |
| Văn bản tin gốc | Có | Kho riêng ở cổng tiếp nhận (F05) | F11 không đọc | Không |

## Tiêu chí thành công (Success Criteria) *(bắt buộc)*

### Kết quả đo được (Measurable Outcomes)

- **SC-001**: Recall P1 theo sự vụ trên tập giữ riêng S2 bằng 1,00 [Mục tiêu]. Chưa đạt: 19/22 [Đã đo: một lần, 02/01/2027, `eval/results/2027-01-02-do-mot-lan.md`; nhãn do AI gán, chưa có người thứ hai rà]. Số trên S1 chỉ là số của tập phát triển (S1 đã dùng để chỉnh luật, nhãn chưa có người rà), không trình bày như kết quả.
- **SC-002**: Số sự vụ P1 thật bị hạ mức vì bị nghi là giả trên S2 có tin sai có chủ đích bằng 0 [Mục tiêu]. Sự vụ P1 thật chỉ có tin chia sẻ lại mà hệ thống xếp `CHO_NGUOI_DUYET` (FR-010) được đếm và báo cáo riêng cạnh chỉ số này cho tới khi trưởng nhóm quyết câu hỏi ở mục Giả định; không được loại khỏi mẫu số để chỉ số đẹp hơn.
- **SC-003**: 100% cặp tin có dấu và không dấu trong bộ kiểm công bằng cho cùng U và cùng mức [Mục tiêu].
- **SC-004**: 100% quyết định P1 của hệ thống có ít nhất một luật tính mạng và đủ sáu tiêu chí [Mục tiêu].
- **SC-005**: Trước giờ đóng băng 16:00 ngày 11/12/2026, tỷ lệ chuyển cho người và độ khớp mức trên S1 được đo trước và sau khi bật θ1 và ghi lại; recall P1 không đổi [Mục tiêu].
- **SC-006**: GĐ1: trong phần hệ thống tự chấp nhận trên tập giữ riêng S2 và S4, tỷ lệ sai mức ≤ 5% [Mục tiêu], báo cáo kèm tỷ lệ chuyển cho người. Chưa đạt: cấu hình đang chạy sai 42,5% ở S2 và 34,9% ở S4, chuyển người 20,2% và 41,7% [Đã đo: như SC-001; phần conformal ở research.md R-09].
- **SC-007**: GĐ1: 100% lý do do mô hình viết đi qua cổng kiểm mã bằng chứng; 0 lần đổi mức do văn bản lý do [Mục tiêu].
- **SC-008**: Chấm một sự vụ không cần mạng và mất không quá 50 ms trên laptop demo [Mục tiêu].

## Phụ thuộc

- F10 — Sổ bằng chứng và điểm tin cậy: cung cấp C, mã bằng chứng và bằng chứng vùng ngập (bắt buộc).
- F22 — Lớp dự báo nguy cơ theo xã (tùy chọn): từ GĐ1 thay tiêu chí "nguy cơ xấu đi" đang lấy từ xu hướng nước trong tin.
- F01 — Lõi miền: hợp đồng `TriageDecision`, validator sàn P1, hàm chuyển trung tâm; hàm giữ sàn P1 khi xếp lại và sửa điểm gọi (sửa lỗi đã biết, F11 kiểm lại).
- F18 — Lá chắn chính sách: POL-001 (chỉ người hạ P1), POL-003 (che dữ liệu trước khi gọi ra ngoài), POL-005 (không tự bác bỏ ca tính mạng); nối cổng vào lần giữ sàn P1.
- F06, F07 — Chuẩn hóa và trích xuất: điều kiện để kiểm tra công bằng có nghĩa.
- F09 — Gộp trùng: tin chia sẻ lại và tin trực tiếp gộp đúng sự vụ.
- F03 — Bộ điều phối (PR #7): nút xếp mức trong đồ thị tiếp nhận và điểm dừng của đồ thị duyệt; tham chiếu, không đặc tả lại.
- Tính năng dùng kết quả của F11: F12 (hàng đợi P1, rồi `CHO_NGUOI_DUYET`, P2, P3; trong cùng mức U giảm dần), F13 (duyệt và ghi đè), F14 (điểm ưu tiên trong bộ giải điều động; lỗi "hai ca P2 vượt một ca P1" do F14 sửa), F17 (báo cáo nhanh đếm P1; PR #9), F24 (tập giữ riêng S2, bộ chấm, chỉ số an toàn).
- Spec do người khác giữ (chỉ tham chiếu, không đặc tả lại ở đây; theo #2): F03 — PR #7 (nhánh `spec/F03-supervisor-graph`); F17 — PR #9 (nhánh `spec/F17-sitrep-cap-export`); F05 — spec do Tiến làm, chưa có trên GitHub.

## Ngoài phạm vi

- Sửa điểm gọi xếp lại trong bộ điều phối và cổng chặn hạ P1 (F01, F18); F11 chỉ kiểm lại.
- Giao diện hàng đợi, bảng bằng chứng, nút đổi mức (F12, F13); đánh giá độc lập trước khi thấy đề xuất AI và nút
  dừng đề xuất AI (F13, GĐ1).
- Điểm ưu tiên trong bộ giải điều động (F14).
- Sổ trạng thái hộ và hàng rà soát "người không lên tiếng" (issue #13 mục 6.1, đang **Chờ quyết**): đó là hàng riêng,
  không trộn với hàng sự vụ và không tự sinh sự vụ P1; F11 không chấm hộ.
- Đếm nguồn độc lập theo người quan sát gốc, nhãn "đồng loạt", thang xác minh (F10, F09).
- Chuyển nhu cầu đến đúng cơ quan (issue #13 mục 6.5): F11 không định tuyến cơ quan.
- Kịch bản S2 có tin sai có chủ đích và bộ chấm (F24); F11 chỉ định nghĩa chỉ số an toàn của mình.
- Trọng số AHP cùng cán bộ, bộ phân loại học có giám sát làm đầu vào (GĐ2+).

## Giả định (Assumptions)

- Trọng số và ngưỡng (θ1 = 65, θ2 = 40) là giá trị khởi đầu minh họa, chưa hiệu chuẩn; mọi lần trình bày ghi rõ như
  vậy. Vai A chốt giữ các giá trị này cho Chung kết ngày 31/12/2026 (ADR-0003).
- Đầu vào của F11 là sự vụ đã qua hợp đồng và validator của F07, F09, F10; F11 không kiểm lại văn bản gốc.
- Sự vụ chỉ có tin chia sẻ lại mang dấu hiệu tính mạng giữ hành vi hiện tại (`CHO_NGUOI_DUYET`, đứng ngay sau P1, mã
  luật tính mạng hiển thị, không bao giờ tự bác bỏ), khớp nhãn vàng của S1 và ca 10 của bộ ca tiếp nhận. Bảng ở
  issue #13 mục 6.2 ghi "vẫn P1" cho ca tính mạng có độ tin cậy thấp; điểm này đã chuyển cho trưởng nhóm quyết, mặc
  định giữ hành vi hiện tại tới khi có quyết định.
- Đồng hồ là đồng hồ của kịch bản khi phát lại; thời gian chờ tính theo đồng hồ đó.
- Gợi ý địa chỉ cấp thôn và vị trí ứng viên để cán bộ chọn chỉ chạy ở ONLINE, đang làm — nhánh tích hợp địa chỉ trực tuyến (tên nhánh ghi ở plan.md). Khi gộp,
  vị trí tốt hơn làm tăng A nhưng không đổi U hay mức; F11 không phụ thuộc phần này.
- Vùng ngập hiện là dữ liệu tổng hợp (F10); thanh an toàn S1 hiện dựa một phần vào bằng chứng vùng ngập đó.
- Không thêm phụ thuộc mới ở GĐ0.

## Hiện trạng (đối chiếu mã ngày 23/12/2026, commit 6815f6e)

Chỉ các dòng ghi "cập nhật 22/12", "23/12" được đối chiếu lại gần đây; các dòng khác giữ kết quả của lần 10/12/2026, `f79e2cc`.

Mã nguồn `backend/` không đổi giữa f79e2cc và đầu nhánh `docs/speckit-specs` (chỉ thêm kiểm thử của bộ kiểm spec).
Đối chiếu bằng cách đọc mã và kiểm thử. Kết quả chạy tay của lần đối chiếu độc lập ngày 10/12 chỉ dùng làm gợi ý,
không tính là bằng chứng "Đạt".

| AC-ID | Trạng thái | Bằng chứng (tệp:dòng, tên kiểm thử) | Việc còn lại |
|---|---|---|---|
| AC-F11-01 | Đạt | `backend/tests/test_triage.py::test_newborn_roof_night_is_p1_with_six_criteria`; `backend/tests/test_triage.py::test_life_rules_set_p1_floor` (cập nhật 23/12, Claude, Minh chưa rà) | — |
| AC-F11-02 | Đạt | `backend/tests/test_triage.py::test_diacritics_do_not_change_urgency_or_category`; `backend/tests/test_rules_extractor.py::test_diacritics_do_not_change_findings` (cập nhật 23/12, Claude, Minh chưa rà) | — |
| AC-F11-03 | Đạt | `backend/tests/test_triage.py::test_high_urgency_without_life_rule_abstains`; `backend/tests/test_center_flow.py::test_high_urgency_message_goes_to_review` (cập nhật 23/12, Claude, Minh chưa rà) | — |
| AC-F11-04 | Đạt | Cập nhật 23/12: `backend/tests/test_triage_rationale.py::test_invalid_evidence_ids_fall_back_to_template` | — |
| AC-F11-05 | Đạt | `backend/tests/test_triage.py::test_low_credibility_life_case_keeps_p1_and_asks_parallel_verification`; `backend/tests/test_triage.py::test_p1_floor_holds_even_with_low_confidence_and_credibility` (cập nhật 23/12, Claude, Minh chưa rà) | — |
| AC-F11-06 | Đạt | `backend/tests/test_center_flow.py::test_retriage_never_lowers_system_p1`; `backend/tests/test_center_flow.py::test_system_retriage_cannot_downgrade_p1` (cập nhật 23/12, Claude, Minh chưa rà) | — |
| AC-F11-07 | Đạt | `backend/tests/test_center_flow.py::test_unlocated_life_case_is_need_info_but_still_p1` (P1, `NEED_INFO`, mẫu TIEP_NHAN rồi HOI_VI_TRI); A tách khỏi U `backend/src/cuunan/triage/scoring.py:179-189`, U không dùng A `backend/src/cuunan/triage/scoring.py:198-199`; thứ tự hàng đợi không dùng A `backend/src/cuunan/triage/scoring.py:274-279`; chuyển `NEED_INFO` `backend/src/cuunan/service/center.py:297-299` | — |
| AC-F11-08 | Đạt | Cập nhật 23/12: `backend/tests/test_triage.py::test_theta2_boundary_and_thresholds_logged`, `backend/tests/test_api.py::test_meta_exposes_triage_thresholds` | — |
| AC-F11-09 | Đạt | `backend/tests/test_triage.py::test_reshare_with_life_signal_goes_to_human_not_p1`; `backend/tests/test_center_flow.py::test_review_flow_human_decides`; `backend/tests/test_center_flow.py::test_review_reject_requires_human`; `backend/tests/policy/test_pol_005_no_auto_reject_life.py::test_system_cannot_reject_life_case`; nhánh `backend/src/cuunan/triage/scoring.py:222-225`; chuyển `REVIEW` `backend/src/cuunan/service/center.py:362-365` | — |
| AC-F11-10 | Đạt | Cập nhật 23/12: `backend/tests/test_triage_rationale.py::test_rationale_text_never_changes_category` | — |
| AC-F11-11 | Đạt | Cập nhật 23/12: `backend/tests/test_triage_rationale.py::test_offline_uses_template_rationale_with_rules_label`; trên màn hình: ca "AC-F11-11" cho ba nguồn `web/e2e/detail-marks.spec.ts` (02/01/2027, Claude, Minh chưa rà) | — |
| AC-F11-12 | Một phần | `backend/tests/test_triage_conformal.py::test_calibration_split_is_disjoint_and_reports_handoff_rate` (cập nhật 23/12, Claude, Minh chưa rà) | Đã áp lên lần đo duy nhất (T029, research R-09): sai 5/14 trong phần tự nhận, mục tiêu 5% không đạt. Cần tập hiệu chuẩn lớn hơn và nhãn có người rà |
| AC-F11-13 | Đạt | Cập nhật 23/12, với ngưỡng giả định: `backend/tests/test_triage_conformal.py::test_multi_label_prediction_set_abstains`, `backend/tests/test_triage_conformal.py::test_center_uses_calibrated_thresholds_when_the_file_exists`, `backend/tests/test_triage_conformal.py::test_life_rule_still_wins_in_the_center` (ngưỡng đo trên S3 để ở `eval/results/`, không bật ở Chung kết theo Vai A ngày 31/12/2026, nên hệ thống chạy bằng θ1, θ2) | — |
| AC-F11-14 | Đạt | Cập nhật 31/12: `backend/tests/test_triage_sensitivity.py::test_weight_perturbation_never_loses_p1`, `backend/tests/test_triage_sensitivity.py::test_baseline_is_exactly_what_the_scorer_decides`; bảng S1 và S3 ở research R-10 | — |
| AC-F11-15 | Đạt | `backend/tests/test_center_flow.py::test_tick_rescores_waiting_time_only_upward`; `backend/tests/test_center_flow.py::test_tick_rescoring_never_lowers_the_level`; `backend/tests/test_center_flow.py::test_tick_rescoring_scores_and_logs_like_ingest` (cập nhật 23/12, Claude, Minh chưa rà) | — |
