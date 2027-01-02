# F38 — Người không lên tiếng: sổ trạng thái hộ, hàng rà soát, bản đồ im lặng

<!--
  Spec của F38 theo mẫu dự án (.specify/templates/overrides/spec-template.md).
  Quy ước: docs/FEATURES.md mục 5. Tự kiểm: python tools/check_specs.py --strict specs/038-silent-households
  Spec không chứa tên công nghệ; công nghệ và đường dẫn mã nằm ở plan.md (trừ mục "Hiện trạng").
-->

**Mã tính năng**: F38
**Mô-đun**: M3 (Bàn điều hành)
**Giai đoạn**: GĐ1
**Cỡ**: L
**Vai phụ trách**: Vai D (lớp bản đồ im lặng, phối hợp hiển thị với F12); phối hợp Vai B (sổ hộ, hàng rà soát, sự vụ kiểm tra, độ phủ), Vai E (sổ hộ mẫu S1, kiểm thử), Vai A (căn cứ xử lý dữ liệu nhạy cảm, hạn hiệu lực)
**Nhánh spec**: `spec/F38-silent-households`
**Thư mục**: `specs/038-silent-households/`
**Ngày tạo**: 2026-12-10
**Trạng thái**: Nháp
**Chủ spec**: Tiến (theo #2)
**Đầu vào**: `docs/FEATURES.md` mục 3 (F38, gộp F39 "thẻ nhà mẫu"); hiến pháp `.specify/memory/constitution.md` (nguyên tắc I, III, IV, VI, VII, VIII); issue #6 (người không lên tiếng); bản idea thống nhất #13 mục 6.1 và mục 8 (độ phủ); spec F12 (PR #20) User Story 5; spec F16 (PR #24) "lần cuối thấy"; tài liệu tổng thể `docs/tong-the/` (PR #22)

## Tóm tắt

Người mất sóng, hết pin, người già không biết nhắn tin thường là ca nặng nhất, nhưng một hệ thống chỉ bắt đầu từ tin nhắn
không biết họ tồn tại. F38 bắt đầu từ **danh sách hộ** mà xã đã có (hộ phải di dời trong phương án ứng phó, người già,
người khuyết tật) và giữ một quy tắc: **im lặng không được tính là an toàn**.

F38 làm năm việc, đều ở GĐ1 (Chung kết 08/01/2027):

1. **Sổ trạng thái hộ**: mỗi hộ trong vùng nguy hiểm có một trạng thái, kèm nguồn, người ghi, thời điểm và hạn hiệu lực;
   mặc định là "chưa rõ".
2. **Hàng rà soát riêng**: hộ trong vùng ngập còn "chưa rõ" hoặc "mất liên lạc", xếp theo thứ tự của #13 mục 6.1, tách khỏi
   hàng sự vụ; người quyết định mới tạo sự vụ kiểm tra.
3. **Độ phủ**: số hộ đã rõ tình trạng trên số hộ trong vùng ngập, đặt cạnh thước đo thời gian đến khi có người nhận
   trách nhiệm.
4. **Bản đồ im lặng hai tầng**: tầng vùng (ô đông nhà trong vùng ngập mà gần như không có tin, không cần sổ hộ) và tầng hộ.
5. **Gắn sự vụ với hộ** và nhận trạng thái từ tổ trưởng, điểm sơ tán, sự vụ đã đóng.

Ngày 12/12 chỉ trình bày trên slide (phương án A của #13 mục 11, mặc định của F12). Nếu nhóm chọn phương án B, xem mục Giả
định. Danh sách hộ thật của xã và tổ trưởng đăng nhập riêng là việc sau Chung kết. Mọi dữ liệu hộ ở GĐ1 là tổng hợp.

## Clarifications

### Phiên 2026-12-10

- H: Hộ "ở lại, an toàn" quá hạn thì về trạng thái nào? → Đ: "Mất liên lạc", theo #6, #13 mục 6.1 và tiêu chí 2 của User Story 5 trong F12. Mục danh
  mục F38 trước đây ghi "chưa rõ" đã được sửa theo (PR #22). Lý do: hộ đã từng báo rồi im là dấu hiệu xấu hơn hộ chưa bao
  giờ báo, và phải vào hàng rà soát.
- H: Hàng rà soát có tự sinh sự vụ không? → Đ: Không. Mỗi dòng chỉ gợi ý "gọi xác minh" hoặc "đi kiểm tra". Cán bộ trực
  hoặc người chỉ huy bấm "đi kiểm tra" thì hệ thống tạo một sự vụ kiểm tra; sự vụ này đi qua máy trạng thái, được xếp ưu
  tiên bằng chính bộ quy tắc của F11 trên dữ kiện của hộ, và chỉ có lệnh điều đội khi người chỉ huy duyệt.
- H: Trạng thái nào được tính là "đã rõ" trong độ phủ? → Đ: "Đã sơ tán", "ở lại, an toàn" còn hạn, "cần hỗ trợ", "đã kiểm
  tra". "Chưa rõ" và "mất liên lạc" là chưa rõ. "Cần hỗ trợ" tính là đã rõ vì xã đã biết hộ cần gì và đã có sự vụ.
- H: Gắn một sự vụ với một hộ khi nào? → Đ: Khi tọa độ sự vụ cách nhà dưới 100 m `[Mục tiêu]`, hoặc cùng thôn và trùng khóa
  hộ (theo #13 mục 6.1). Có hai hộ trở lên khớp, hoặc không khớp chắc chắn, thì hệ thống đưa danh sách hộ gần nhất để người
  chọn; không tự ghép.
- H: Ô lưới tầng vùng dùng số nhà lấy từ đâu ở GĐ1? → Đ: Từ lớp số nhà theo ô, sinh tổng hợp cho S1 cùng sổ hộ mẫu, gắn
  nhãn "tổng hợp". Lớp dữ liệu nhà thật chỉ dùng khi đã kiểm giấy phép (plan.md, research.md R-05).
- H: Trợ lý đồng hành của F42 (GĐ2+) muốn thêm nguồn trạng thái `thiet_bi`, gắn đăng ký người thân với hộ và hiện "lần cuối thấy"
  của người thân; F38 có nhận không? → Đ: Nhận, với ba điều kiện giữ đúng FR-002 và AC-F38-08. (1) Nguồn `thiet_bi` chỉ ghi
  `mat_lien_lac`, và chỉ khi trạng thái hiện tại của hộ là `chua_ro` hoặc `o_lai_an_toan`; không bao giờ đổi `da_so_tan`,
  `da_kiem_tra` hay `can_ho_tro` (AC-F38-15, và hộ đang có sự vụ mở giữ "cần hỗ trợ"). Thiết bị không trả lời là dấu hiệu mất liên
  lạc, không phải bằng chứng an toàn hay nguy hiểm. (2) Đăng ký người thân chỉ gắn với một hộ khi khóa liên lạc của đăng ký trùng
  đúng một hộ trong sổ, như FR-011: không chắc thì không gắn; gắn không đổi trạng thái hộ và hàng rà soát không hiện hộ có người
  theo dõi hay không. (3) "Lần cuối thấy" do người thân báo là bằng chứng mềm chưa xác minh: chi tiết hộ chỉ hiện giờ và cách liên
  lạc, ghi rõ "người thân báo", không hiện ghi chú; nó không đổi trạng thái, không vào tập "đã rõ" của độ phủ và không đặt lại số
  phút im lặng, để tin kể lại không làm hộ im lặng tụt xuống hàng rà soát. Thiết kế và việc thuộc F42 (F42-T018); kiểm thử cũ của
  F38 phải vẫn xanh. Căn cứ: Tiến hỏi ở PR #52 (F42, câu Q7); FR-002, FR-011, AC-F38-08, AC-F38-15.

## Kịch bản người dùng và kiểm thử (User Scenarios & Testing) *(bắt buộc)*

Vai trò: cán bộ trực bàn xã (`truc_xa`), người chỉ huy (`chi_huy`), tổ trưởng hoặc trưởng thôn (qua cán bộ trực ở GĐ1).
Mọi hộ, tên thôn và số điện thoại là dữ liệu tổng hợp.

### User Story 1 — Sổ trạng thái hộ, im lặng không phải an toàn [GĐ1] (Ưu tiên story: Cao)

**Vai trò người dùng**: cán bộ trực, người chỉ huy

Khi có cảnh báo, xã cần biết hộ nào trong vùng nguy hiểm đã rõ tình trạng. Hộ không nhắn gì không được hiện ra như hộ an
toàn.

**Vì sao ưu tiên này**: tiêu chí 1 của danh mục; mọi phần khác của F38 dựa trên sổ hộ.

**Kiểm thử độc lập**: nạp sổ hộ mẫu S1 và lớp vùng ngập; đọc trạng thái mọi hộ khi chưa có tin nào.

**Kịch bản chấp nhận**:

1. **AC-F38-01** (tiêu chí 1 của danh mục) — **Given** sổ hộ mẫu S1 và một lớp vùng ngập, **When** mở hàng rà soát, **Then** mọi hộ trong vùng ngập chưa có tin, trả lời hay dấu kiểm tra nào đều có mặt với trạng thái "chưa rõ"; không hộ nào được tính là an toàn chỉ vì không lên tiếng.
2. **AC-F38-07** — **Given** một hộ đổi trạng thái, **When** hệ thống ghi, **Then** bản ghi có trạng thái mới, nguồn (người dân trả lời, tổ trưởng xác nhận, điểm danh sơ tán, đội đánh dấu, sự vụ đã đóng, hết hạn), người ghi, thời điểm, hạn hiệu lực nếu có; lịch sử chỉ ghi thêm và mỗi lần đổi có một bản ghi nhật ký.
3. **AC-F38-08** — **Given** sổ hộ chứa cờ người không tự di chuyển được, người sống một mình, trẻ sơ sinh, nhà một tầng, **When** hiển thị một hộ, **Then** chỉ hiện mã hộ, thôn, các cờ và số người; tên người và số điện thoại không hiện trên hàng rà soát hay bản đồ.

---

### User Story 2 — Hàng rà soát riêng, đúng thứ tự [GĐ1] (Ưu tiên story: Cao)

**Vai trò người dùng**: cán bộ trực

Cán bộ cần biết gọi ai trước. Hàng rà soát không được chen vào hàng sự vụ, để những ca kêu cứu thật không bị đẩy xuống.

**Vì sao ưu tiên này**: tiêu chí 2; thứ tự quyết định ai được kiểm tra trước trong vài giờ đầu.

**Kiểm thử độc lập**: sổ hộ tổng hợp có bốn hộ trong vùng ngập theo bốn tiêu chí xếp; đọc kết quả hàng rà soát và hàng sự
vụ.

**Kịch bản chấp nhận**:

1. **AC-F38-02** (tiêu chí 2) — **Given** hàng rà soát có hộ chưa rõ, **When** hiển thị cùng hàng đợi sự vụ, **Then** hai hàng tách biệt và không dòng rà soát nào chen vào giữa các sự vụ P1, P2, P3.
2. **AC-F38-09** — **Given** bốn hộ trong vùng ngập ở "chưa rõ" hoặc "mất liên lạc": hộ A có người không tự di chuyển được, hộ B có người sống một mình, hộ C nhà một tầng, hộ D im lặng lâu nhất, **When** tính hàng rà soát, **Then** thứ tự là A, B, C, D; hai hộ bằng nhau ở mọi tiêu chí thì xếp theo mã hộ để kết quả không đổi giữa các lần tính.
3. **AC-F38-10** — **Given** một dòng rà soát, **When** hiển thị, **Then** dòng có lý do xếp (các cờ, thời gian im lặng), gợi ý "gọi xác minh" khi hộ có khóa liên lạc hoặc "đi kiểm tra" khi không có, và không có nút nào gửi tin hay điều đội trực tiếp.

---

### User Story 3 — Đi kiểm tra một hộ qua cổng duyệt [GĐ1] (Ưu tiên story: Cao)

**Vai trò người dùng**: cán bộ trực, người chỉ huy

Khi một hộ nằm liệt im lặng trong vùng ngập, xã cần cử người tới. Việc cử người phải đi đúng đường như mọi sự vụ: có mức ưu
tiên do quy tắc, có người chỉ huy duyệt, có nhật ký.

**Vì sao ưu tiên này**: tiêu chí 3; không có đường này thì hàng rà soát chỉ là danh sách để đọc.

**Kiểm thử độc lập**: chọn "đi kiểm tra" cho một hộ; theo sự vụ kiểm tra qua đề xuất điều động và duyệt.

**Kịch bản chấp nhận**:

1. **AC-F38-03** (tiêu chí 3) — **Given** cán bộ chọn "đi kiểm tra" cho một hộ, **When** xác nhận, **Then** hệ thống tạo một sự vụ kiểm tra đi qua máy trạng thái và cổng duyệt như mọi sự vụ khác, có một bản ghi nhật ký, và không lệnh điều đội nào được tạo trước khi người chỉ huy duyệt.
2. **AC-F38-11** — **Given** sự vụ kiểm tra được tạo cho một hộ có người không tự di chuyển được, ở "mất liên lạc", trong vùng ngập, **When** xếp ưu tiên, **Then** mức ưu tiên do bộ quy tắc xếp ưu tiên quyết từ dữ kiện của hộ, kèm lý do; F38 không tự đặt mức; sự vụ mang nhãn "kiểm tra hộ" trên hàng đợi và trỏ về hộ.
3. **AC-F38-12** — **Given** hộ đã có một sự vụ kiểm tra đang mở, **When** cán bộ chọn "đi kiểm tra" lần nữa, **Then** hệ thống mở sự vụ đang có, không tạo sự vụ thứ hai.
4. **AC-F38-13** — **Given** đội đánh dấu "đã kiểm tra" từng nhà trên thẻ nhiệm vụ hoặc báo đã đưa người ra an toàn, **When** sự vụ kiểm tra đóng, **Then** hộ chuyển sang "đã kiểm tra" với nguồn "đội đánh dấu"; đội báo không tiếp cận được thì hộ giữ trạng thái cũ và sự vụ quay lại hàng đợi theo F14.
5. **AC-F38-26** — **Given** đội trưởng của đội được giao ghi "đã kiểm tra" cho hộ H-0007 trên thẻ nhiệm vụ của F15, **When** F15 gọi F38, **Then** sổ hộ có đúng một sự kiện `da_kiem_tra`, nguồn "đội đánh dấu", người ghi là mã đội trưởng đó, kèm sự vụ của thẻ; sự kiện chỉ do `record_status` của dịch vụ sổ hộ ghi, và mã của F15 không có đường nào khác để ghi hay sửa sổ hộ.
6. **AC-F38-27** — **Given** đội T-02 được giao sự vụ chứa hộ H-0007, **When** đội trưởng của đội T-03, cán bộ trực hoặc người của một đội đã bị thu hồi thẻ ghi "đã kiểm tra" cho H-0007 qua F15, **Then** bị từ chối, sổ hộ không đổi và nhật ký ghi lý do từ chối (sai vai hoặc sai đội); chỉ `doi_truong` của T-02 ghi được.
7. **AC-F38-28** — **Given** đội trưởng T-02 đã ghi "đã kiểm tra" cho H-0007 trên một thẻ, **When** ghi lần nữa cho cùng hộ và cùng thẻ, hoặc sự vụ kiểm tra đóng với kết quả "đội đánh dấu đã kiểm tra" sau đó, **Then** sổ hộ và nhật ký không có sự kiện thứ hai cho hộ đó; lần ghi lặp trả lại trạng thái hiện tại thay vì lỗi.
8. **AC-F38-29** — **Given** hộ H-0007 và H-0009 cùng gắn với sự vụ kiểm tra INC-0412, đội trưởng T-02 đã ghi "đã kiểm tra" cho H-0007 trên thẻ và chưa ghi H-0009, **When** INC-0412 bị bác bỏ, **Then** H-0009 về "chưa rõ" còn H-0007 giữ "đã kiểm tra" nguồn "đội đánh dấu"; sổ hộ không có sự kiện mới cho H-0007 và lịch sử cũ của H-0007 giữ nguyên.

---

### User Story 4 — Hạn hiệu lực và trạng thái theo sự vụ [GĐ1] (Ưu tiên story: Cao)

**Vai trò người dùng**: cán bộ trực

Một hộ báo "ổn" lúc 18:00 chỉ được coi là an toàn tới 00:00. Một hộ có sự vụ đang mở cần hiện là "cần hỗ trợ" cho tới khi
sự vụ đóng.

**Vì sao ưu tiên này**: tiêu chí 4; không có hạn thì độ phủ đẹp giả khi nước vẫn lên.

**Kiểm thử độc lập**: đặt hộ "ở lại, an toàn" rồi tua đồng hồ quá hạn; gắn và đóng sự vụ theo từng cách.

**Kịch bản chấp nhận**:

1. **AC-F38-04** (tiêu chí 4) — **Given** trạng thái "ở lại, an toàn" của một hộ đã quá hạn hiệu lực mà không có tin mới, **When** hết hạn, **Then** hộ chuyển sang "mất liên lạc" và vào hàng rà soát.
2. **AC-F38-14** — **Given** một sự vụ được gắn với hộ, **When** sự vụ còn mở, **Then** hộ ở "cần hỗ trợ"; **When** sự vụ đóng vì đội đưa người ra an toàn, **Then** hộ sang "đã kiểm tra"; **When** sự vụ đóng vì gọi lại hoặc người dân báo đã an toàn, **Then** hộ sang "ở lại, an toàn" với hạn hiệu lực mới; **When** sự vụ bị bác bỏ, **Then** hộ về "chưa rõ", trừ hộ đã có dấu "đã kiểm tra" của đội gắn với sự vụ đó (AC-F38-29).
3. **AC-F38-15** — **Given** hộ ở "đã sơ tán", **When** chưa hết đợt, **Then** hộ không hết hạn; trạng thái chỉ đổi khi có bằng chứng mới hoặc khi người chỉ huy đóng đợt.

---

### User Story 5 — Độ phủ đứng cạnh thước đo chính [GĐ1] (Ưu tiên story: Cao)

**Vai trò người dùng**: người chỉ huy

Người chỉ huy cần một con số cho biết xã đã nắm được bao nhiêu hộ trong vùng ngập, để không yên tâm sớm khi hàng sự vụ
trống.

**Vì sao ưu tiên này**: tiêu chí 5; độ phủ là chỉ số cạnh thước đo chính ở #13 mục 8.

**Kiểm thử độc lập**: sổ hộ tổng hợp 100 hộ trong vùng ngập ở các trạng thái đã biết; đọc kết quả tính.

**Kịch bản chấp nhận**:

1. **AC-F38-05** (tiêu chí 5) — **Given** 100 hộ trong vùng ngập, trong đó 60 hộ đã rõ tình trạng, **When** hiển thị ô độ phủ, **Then** ô ghi 60% kèm số tuyệt đối 60/100 và thời điểm tính.
2. **AC-F38-16** — **Given** lớp vùng ngập đổi (vùng mở rộng), **When** tính lại, **Then** mẫu số đổi theo số hộ trong vùng mới, các hộ mới vào vùng ở "chưa rõ", và độ phủ không bao giờ vượt 100%.
3. **AC-F38-17** — **Given** sổ hộ chưa được nạp, **When** hiển thị ô độ phủ, **Then** ô ghi "Chưa có sổ hộ" thay vì 0% hay 100%.

---

### User Story 6 — Bản đồ im lặng hai tầng [GĐ1] (Ưu tiên story: Trung bình)

**Vai trò người dùng**: cán bộ trực, người chỉ huy

Có nơi xã chưa có danh sách hộ. Một ô đông nhà trong vùng ngập mà không có tin nào trong nhiều giờ đáng để hỏi.

**Vì sao ưu tiên này**: tiêu chí 6; tầng vùng chạy được cả khi chưa có sổ hộ. Không đổi mức ưu tiên sự vụ nào, nên mức
Trung bình.

**Kiểm thử độc lập**: lớp số nhà theo ô tổng hợp, lớp vùng ngập, một tập tin có vị trí; đọc các ô được tô.

**Kịch bản chấp nhận**:

1. **AC-F38-06** (tiêu chí 6) — **Given** một ô lưới có ≥ 30 nhà trong vùng ngập và 0 tin trong 6 giờ `[Mục tiêu]`, **When** tính tầng vùng, **Then** ô được tô là "vùng im lặng" kèm số nhà và thời điểm, và không hành động nào được tạo tự động.
2. **AC-F38-18** — **Given** tầng hộ được bật, **When** hiển thị bản đồ, **Then** mỗi hộ trong vùng ngập, và mỗi hộ nằm ngoài ảnh vệ tinh (chưa biết có ngập, chú giải đếm riêng), là một điểm tô theo trạng thái; hộ "chưa rõ" và "mất liên lạc" nổi hơn hộ đã rõ; ở mức thu nhỏ cả xã, các điểm gom cụm nhưng cụm có hộ "mất liên lạc" có người không tự di chuyển được vẫn hiện riêng.
3. **AC-F38-19** — **Given** cán bộ chọn một vùng im lặng, **When** bấm "đề nghị khảo sát vùng", **Then** hệ thống tạo một sự vụ kiểm tra ở tâm ô với độ phân giải cấp thôn/tổ và bán kính 142 m (nửa đường chéo ô; Vai A chọn ngày 22/12/2026 thay cho mức "vùng" riêng), đi theo đúng đường của AC-F38-03.

---

### User Story 7 — Gắn sự vụ với hộ, không tự ghép khi không chắc [GĐ1] (Ưu tiên story: Trung bình)

**Vai trò người dùng**: cán bộ trực

Tin "me toi o thon 3" từ người con cần được gắn với đúng nhà, để hộ đó thôi "chưa rõ" và để đội thấy các cờ của hộ.

**Vì sao ưu tiên này**: gắn đúng thì độ phủ và hàng rà soát phản ánh tin đã nhận; gắn sai thì một hộ kẹt bị coi là đã có
người lo, nên phải để người quyết khi không chắc.

**Kiểm thử độc lập**: sự vụ có tọa độ gần một hộ, gần hai hộ, và chỉ có tên thôn; đọc kết quả gắn.

**Kịch bản chấp nhận**:

1. **AC-F38-20** — **Given** sự vụ có tọa độ cách đúng một hộ dưới 100 m `[Mục tiêu]` và không hộ nào khác trong khoảng đó, **When** hệ thống xử lý, **Then** sự vụ được gắn với hộ đó và hộ sang "cần hỗ trợ".
2. **AC-F38-21** — **Given** sự vụ khớp hai hộ trở lên, hoặc chỉ có tên thôn mà không trùng khóa hộ, **When** hệ thống xử lý, **Then** không gắn; bàn trực thấy tối đa 5 hộ gần nhất để cán bộ chọn, và lần chọn được ghi nhật ký.
3. **AC-F38-22** — **Given** cán bộ gỡ một lần gắn sai, **When** xác nhận, **Then** hộ về trạng thái trước lần gắn và bản ghi nhật ký có lý do.
4. **AC-F38-30** (thêm 25/12/2026) — **Given** tin ghi số nhà nhưng tọa độ mới là tâm xã, hoặc máy định vị sai số trên 100 m, **When** hệ thống xử lý, **Then** không hộ nào bị gắn tự động vì ở gần điểm đó, ô lưới chứa điểm đó không được tính là đã có tin, và bàn trực vẫn chọn hộ bằng tay được.

---

### User Story 8 — Ghi tình trạng hộ từ tổ trưởng và điểm sơ tán [GĐ1] (Ưu tiên story: Trung bình)

**Vai trò người dùng**: cán bộ trực

Phần lớn hộ thôi "chưa rõ" nhờ tổ trưởng gọi điện và cán bộ điểm danh ở điểm sơ tán, không nhờ tin nhắn. Bàn trực cần ghi
nhanh được các kết quả đó.

**Vì sao ưu tiên này**: không có đường ghi này thì độ phủ chỉ tăng nhờ sự vụ, không phản ánh việc thật của xã.

**Kiểm thử độc lập**: ghi trạng thái cho một hộ và cho nhiều hộ cùng lúc; đọc sổ hộ, nhật ký và độ phủ.

**Kịch bản chấp nhận**:

1. **AC-F38-23** — **Given** cán bộ trực ghi "tổ trưởng gọi được, ở lại an toàn" cho một hộ, **When** lưu, **Then** hộ sang "ở lại, an toàn" với nguồn "tổ trưởng xác nhận", người ghi là cán bộ trực, hạn 6 giờ `[Mục tiêu]`.
2. **AC-F38-24** — **Given** cán bộ điểm sơ tán nhập danh sách mã hộ đã có mặt, **When** lưu, **Then** các hộ sang "đã sơ tán"; mã hộ không có trong sổ được trả lại để kiểm, không hộ nào bị bỏ qua lặng lẽ.
3. **AC-F38-25** — **Given** một người không có vai `truc_xa` hay `chi_huy`, **When** ghi trạng thái hộ qua điểm ghi của F38, **Then** bị từ chối; đường ghi "đã kiểm tra" của `doi_truong` qua F15 là đường riêng, theo AC-F38-26 đến AC-F38-28.

---

### Trường hợp biên (Edge Cases)

- **Hộ nằm trên ranh vùng ngập**: tính theo vị trí nhà; nhà đúng trên ranh tính là trong vùng (thận trọng).
- **Hộ không có tọa độ, chỉ có thôn**: vẫn vào sổ; tính là trong vùng ngập khi tâm thôn nằm trong vùng; bản đồ hiện ở tâm thôn
  với ghi chú "vị trí theo thôn".
- **Nhiều hộ cùng một nhà** (nhiều thế hệ đăng ký riêng): mỗi hộ một dòng; gắn sự vụ theo AC-F38-21 (người chọn).
- **Hai nguồn trái nhau trong vài phút** (tổ trưởng báo an toàn, người thân báo không gọi được): nguồn mới hơn thắng, trừ
  khi nguồn mới là "an toàn" mà hộ đang có sự vụ mở; khi đó hộ giữ "cần hỗ trợ" và bàn trực thấy cảnh báo mâu thuẫn.
- **Đợt kết thúc**: người chỉ huy đóng đợt; sổ hộ giữ lịch sử, trạng thái mới về "chưa rõ" ở đợt sau.
- **Hàng rà soát rất dài** (vài trăm hộ): hàng phân trang và giữ thứ tự; độ phủ vẫn tính trên toàn bộ.
- **Tin không có vị trí**: không vào tầng vùng; không gắn hộ.
- **Đồng hồ phát lại tua nhanh**: hạn hiệu lực tính theo đồng hồ của hệ thống (giờ kịch bản khi phát lại).
- **Chế độ OFFLINE**: toàn bộ tính toán chạy trên máy cục bộ; lớp nền bản đồ ngoại tuyến của F12.

## Yêu cầu (Requirements) *(bắt buộc)*

### Yêu cầu chức năng (Functional Requirements)

- **FR-001** [GĐ1]: Hệ thống PHẢI giữ sổ trạng thái hộ với sáu trạng thái: chưa rõ (mặc định), đã sơ tán, ở lại an toàn (có
  hạn), cần hỗ trợ, mất liên lạc, đã kiểm tra; mỗi lần đổi có nguồn, người ghi, thời điểm, hạn nếu có; lịch sử chỉ ghi
  thêm (AC-F38-01, AC-F38-07).
- **FR-002** [GĐ1]: Hộ không có bằng chứng KHÔNG ĐƯỢC tính là an toàn; hộ ở lại an toàn quá hạn PHẢI chuyển sang mất liên
  lạc (AC-F38-01, AC-F38-04).
- **FR-003** [GĐ1]: Hàng rà soát PHẢI gồm hộ trong vùng ngập ở chưa rõ hoặc mất liên lạc, xếp theo người không tự di chuyển
  được, người sống một mình, nhà một tầng, im lặng lâu nhất, rồi mã hộ; PHẢI tách khỏi hàng sự vụ (AC-F38-02, AC-F38-09).
  Khi lớp ngập là ảnh vệ tinh có vùng phủ, hộ nằm ngoài ảnh đứng cuối hàng với nhãn nói rõ là chưa biết (theo FR-002; thêm
  02/01/2027, Claude, Minh chưa rà).
- **FR-004** [GĐ1]: Hàng rà soát KHÔNG ĐƯỢC tự tạo sự vụ, gửi tin hay điều đội; mỗi dòng chỉ gợi ý (AC-F38-10).
- **FR-005** [GĐ1]: "Đi kiểm tra" và "đề nghị khảo sát vùng" PHẢI tạo đúng một sự vụ kiểm tra cho mỗi hộ hoặc ô, đi qua máy
  trạng thái, xếp ưu tiên bằng bộ quy tắc của F11 và cổng duyệt điều động của F14 (AC-F38-03, AC-F38-11, AC-F38-12, AC-F38-19).
- **FR-006** [GĐ1]: Trạng thái hộ PHẢI đi theo sự vụ gắn với hộ: cần hỗ trợ khi sự vụ mở; đã kiểm tra, ở lại an toàn hoặc
  chưa rõ theo cách sự vụ đóng (AC-F38-13, AC-F38-14).
- **FR-007** [GĐ1]: Đã sơ tán KHÔNG ĐƯỢC hết hạn trong đợt (AC-F38-15).
- **FR-008** [GĐ1]: Độ phủ PHẢI bằng số hộ đã rõ trên số hộ trong vùng ngập, kèm số tuyệt đối và thời điểm; PHẢI tính lại khi
  vùng ngập đổi; PHẢI ghi "Chưa có sổ hộ" khi sổ trống (AC-F38-05, AC-F38-16, AC-F38-17).
- **FR-009** [GĐ1]: Tầng vùng PHẢI tô ô có số nhà trong vùng ngập từ ngưỡng trở lên mà không có tin có vị trí trong khung giờ;
  KHÔNG ĐƯỢC tạo hành động tự động (AC-F38-06).
- **FR-010** [GĐ1]: Tầng hộ PHẢI tô theo trạng thái; khi gom cụm, hộ mất liên lạc có người không tự di chuyển được PHẢI hiện
  riêng (AC-F38-18).
- **FR-011** [GĐ1]: Hệ thống PHẢI gắn sự vụ với hộ chỉ khi khớp đúng một hộ theo khoảng cách hoặc khóa hộ; không chắc thì để
  người chọn; gỡ gắn PHẢI khôi phục trạng thái trước (AC-F38-20, AC-F38-21, AC-F38-22).
- **FR-015** [GĐ1]: Gắn hộ tự động và tầng vùng im lặng PHẢI xét sai số của tọa độ, không xét nhãn số nhà hay thôn trong tin (AC-F38-30).
- **FR-012** [GĐ1]: Cán bộ trực và người chỉ huy PHẢI ghi được trạng thái hộ từ tổ trưởng và điểm sơ tán, từng hộ hoặc theo
  danh sách mã hộ; vai khác bị từ chối (AC-F38-23, AC-F38-24, AC-F38-25).
- **FR-013** [GĐ1]: Hàng rà soát và bản đồ KHÔNG ĐƯỢC hiện tên người hay số điện thoại của hộ (AC-F38-08).
- **FR-014** [GĐ1]: F15 là người ghi thứ hai của sổ hộ, chỉ cho trạng thái `da_kiem_tra` nguồn `doi_danh_dau`. Hệ thống PHẢI
  giữ ba ràng buộc: (1) F15 chỉ gọi `record_status` qua giao diện công khai của dịch vụ sổ hộ, không ghi hay sửa sổ trực tiếp;
  (2) chỉ `doi_truong` của đúng đội được giao sự vụ chứa hộ đó ghi được, vai hoặc đội khác bị từ chối và ghi lý do; (3) ghi
  "đã kiểm tra" hai lần cho cùng một hộ trên cùng một thẻ KHÔNG ĐƯỢC tạo sự kiện thứ hai (AC-F38-26, AC-F38-27, AC-F38-28).

### Thực thể chính (Key Entities)

- **Hộ (`Household`) (mới)**: mã hộ, mã xã, thôn, vị trí và độ phân giải, số người, các cờ (người không tự di chuyển được,
  người sống một mình, trẻ sơ sinh, nhà một tầng), khóa liên lạc, nguồn danh sách, đợt.
- **Trạng thái hộ (`HouseholdStatus`) (mới)**: mã hộ, trạng thái, nguồn, người ghi, thời điểm, hạn hiệu lực, sự vụ gắn kèm.
- **Ô lưới im lặng (`SilenceCell`) (mới)**: mã ô, số nhà trong vùng ngập, số tin có vị trí trong khung giờ, thời điểm tính,
  nhãn nguồn của lớp số nhà.
- **Độ phủ (`Coverage`) (mới)**: số hộ đã rõ, số hộ trong vùng ngập, tỉ lệ, thời điểm tính, phiên bản lớp vùng ngập.

## Hợp đồng dữ liệu vào/ra

| Hướng | Hợp đồng | Trường dùng | Kiểm tra ngữ nghĩa |
|---|---|---|---|
| Vào | `Household` (mới) | mã hộ, vị trí, cờ, khóa liên lạc | Mã hộ duy nhất trong xã; vị trí trong hộp giới hạn Việt Nam; không có tên, số thô |
| Vào | `VerifiedIncident` | vị trí, độ phân giải, trạng thái, cách đóng | Chỉ gắn khi khớp đúng một hộ |
| Vào | Lớp vùng ngập | đa giác, phiên bản | Đa giác hợp lệ; có nhãn nguồn |
| Ra | `HouseholdStatus` (mới) | trạng thái, nguồn, người ghi, hạn | Trạng thái thuộc tập sáu giá trị; hạn bắt buộc với ở lại an toàn |
| Ra | `EvidenceItem` | loại "hồ sơ hộ" gắn vào sự vụ kiểm tra | Mang cờ của hộ, không mang tên |
| Ra | `ProposedAction` | tạo sự vụ kiểm tra | Có tác nhân là người |
| Ra | `DecisionLogEntry` | `HOUSEHOLD:STATUS`, `HOUSEHOLD:LINK`, `HOUSEHOLD:UNLINK`, `HOUSEHOLD:CHECK_REQUESTED` (mới) | Không chứa tên, số thô |

## Trạng thái nghiệp vụ chạm tới

| Từ | Sang | Ai được làm | Ghi chú |
|---|---|---|---|
| (sự vụ kiểm tra mới) | `RECEIVED` → … → `TRIAGED` | hệ thống, sau khi người bấm "đi kiểm tra" | Đi qua máy trạng thái như sự vụ từ tin nhắn (AC-F38-03) |

F38 không thêm trạng thái sự vụ mới; trạng thái hộ là một vòng đời riêng, không thuộc máy trạng thái sự vụ của F01.

## Bất biến liên quan

| Mã | Cách F38 giữ | Kịch bản kiểm |
|---|---|---|
| AG2 | Sự vụ kiểm tra được xếp ưu tiên bằng quy tắc của F11; điều đội do bộ giải và người chỉ huy | AC-F38-11 |
| AG3 | Hàng rà soát không gửi tin, không điều đội; mọi hành động có người bấm | AC-F38-03, AC-F38-10 |
| AG6 | Sổ hộ chỉ mang khóa liên lạc; không tên, không số trên giao diện và nhật ký | AC-F38-08 |
| AG7 | Toàn bộ chạy trên máy cục bộ ở OFFLINE | AC-F38-01 |
| AG8 | Ngưỡng khoảng cách, số nhà, khung giờ, hạn hiệu lực gắn nhãn mục tiêu; lớp số nhà tổng hợp có nhãn | AC-F38-06 |
| I7 | Sự vụ kiểm tra đi qua hàm chuyển trung tâm, có nhật ký | AC-F38-03 |

## Vai trò của LLM

- **LLM làm gì**: không gì. Sổ hộ, hàng rà soát, độ phủ, tầng vùng và việc gắn hộ đều bằng quy tắc và phép tính hình học.
- **LLM KHÔNG làm gì**: không xếp hàng rà soát, không quyết hộ nào an toàn, không tự ghép sự vụ với hộ.
- **Khi LLM lỗi hoặc chậm**: F38 không bị ảnh hưởng.

## Hành động có hậu quả và người phê duyệt

| Hành động | Ai đề xuất | Ai phê duyệt | Luật chính sách | Ghi nhật ký |
|---|---|---|---|---|
| Tạo sự vụ kiểm tra một hộ hoặc một ô | `truc_xa` hoặc `chi_huy` (bấm "đi kiểm tra") | Chính người bấm; điều đội sau đó cần `chi_huy` (F14) | POL-004 cho điều đội | `HOUSEHOLD:CHECK_REQUESTED` và bản ghi chuyển trạng thái |
| Ghi trạng thái hộ từ tổ trưởng hoặc điểm sơ tán | `truc_xa`, `chi_huy` | Chính người ghi | — | `HOUSEHOLD:STATUS` |
| Ghi "đã kiểm tra" một hộ từ thẻ nhiệm vụ (qua F15) | `doi_truong` của đúng đội được giao sự vụ chứa hộ | Chính người ghi | — | `HOUSEHOLD:STATUS`; từ chối ghi lý do |
| Gắn hoặc gỡ gắn sự vụ với hộ bằng tay | `truc_xa`, `chi_huy` | Chính người làm | — | `HOUSEHOLD:LINK`, `HOUSEHOLD:UNLINK` |
| Đóng đợt (đặt lại sổ hộ cho đợt mới) | `chi_huy` | `chi_huy` | — | `HOUSEHOLD:EPISODE_CLOSED` |

## Hành vi theo chế độ vận hành

| Chế độ | Hành vi |
|---|---|
| ONLINE | Đầy đủ: sổ hộ, hàng rà soát, độ phủ, hai tầng bản đồ, gắn hộ. |
| DEGRADED | Như ONLINE; hết hạn và tầng vùng vẫn tính theo đồng hồ hệ thống. |
| OFFLINE | Như ONLINE trên máy cục bộ; lớp nền bản đồ ngoại tuyến của F12; sổ hộ nạp từ tệp cục bộ. |

## Dữ liệu cá nhân

| Trường | Có phải dữ liệu cá nhân? | Lưu ở đâu | Ai được xem | Gửi ra nước ngoài? |
|---|---|---|---|---|
| Cờ người không tự di chuyển được, người sống một mình, trẻ sơ sinh | Có, dữ liệu sức khỏe và hoàn cảnh nhạy cảm | Kho sổ hộ của xã | `truc_xa`, `chi_huy`; đội được giao thấy cờ của hộ trong nhiệm vụ | Không |
| Vị trí nhà | Có | Kho sổ hộ của xã | `truc_xa`, `chi_huy`, đội được giao | Không |
| Khóa liên lạc của hộ | Có thể (trỏ tới số thật trong kho riêng) | Kho sổ hộ | Hệ thống khi gọi xác minh | Không |
| Tên chủ hộ, số điện thoại thô | Có | Không lưu ở GĐ1 (sổ tổng hợp); GĐ2+ nằm trong kho dữ liệu cá nhân, không vào sổ hộ | — | Không |

## Tiêu chí thành công (Success Criteria) *(bắt buộc)*

### Kết quả đo được (Measurable Outcomes)

- **SC-001**: Trên sổ hộ mẫu S1, 100% hộ trong vùng ngập không có bằng chứng ở "chưa rõ" hoặc "mất liên lạc"; 0 hộ được tính
  an toàn vì im lặng [Mục tiêu].
- **SC-002**: Ô độ phủ khớp 100% với phép đếm độc lập trên sổ hộ tổng hợp [Mục tiêu] (cùng chỉ số độ phủ của F12).
- **SC-003**: Thứ tự hàng rà soát giống hệt nhau qua 10 lần tính trên cùng dữ liệu [Mục tiêu].
- **SC-004**: Trên bộ 40 sự vụ tổng hợp có vị trí, 0 lần gắn sai hộ tự động; mọi ca không chắc đều để người chọn [Mục tiêu].
- **SC-005**: Tính hàng rà soát, độ phủ và tầng vùng cho 2.000 hộ và 500 ô trong ≤ 1 giây trên laptop demo [Mục tiêu].
- **SC-006**: Trong kịch bản phát lại S1 có sổ hộ, bàn trực cho thấy ít nhất một hộ "mất liên lạc" có người không tự di chuyển
  được đứng đầu hàng rà soát trước khi có tin kêu cứu nào về hộ đó [Mục tiêu].

## Phụ thuộc

- F01 — Lõi miền: sự vụ, hàm chuyển trung tâm, `EvidenceItem` (PR #17, nhánh `spec/F01-domain-state-machine`).
- F02 — Nhật ký quyết định: thêm các bản ghi `HOUSEHOLD:*` vào danh mục (PR #18, nhánh `spec/F02-decision-ledger`).
- F08 — Vị trí: tâm thôn, độ phân giải (PR #20).
- F10 — Bằng chứng: loại bằng chứng "hồ sơ hộ" (PR #20).
- F11 — Xếp ưu tiên: xếp sự vụ kiểm tra từ dữ kiện hộ, gồm luật mất liên lạc với người khó tự sơ tán (PR #20).
- F12 — Bàn trực: thẻ "Rà soát hộ", ô độ phủ, lớp bản đồ (User Story 5 của F12; PR #20).
- F13 — Duyệt: chọn hộ khi gắn không chắc (PR #20).
- F14 — Điều động: đề xuất và duyệt cho sự vụ kiểm tra (PR #20).
- F15 — Thẻ nhiệm vụ: người ghi thứ hai của sổ hộ, qua nút "Đã kiểm tra" từng nhà (PR #8, nhánh `spec/F15-team-task-cards`;
  research R8, `POST /api/cards/{card_id}/households/{household_id}/checked`). Chủ spec F38 đã đồng ý trên PR #8 (Tiến,
  chủ spec, 11/12), kèm ba ràng buộc ghi ở FR-014: chỉ gọi `record_status` qua giao diện công khai; chỉ `doi_truong` của
  đúng đội được giao ghi được; ghi lặp cho cùng hộ và cùng thẻ không tạo sự kiện thứ hai.
- F16 — Phản hồi người dân: "lần cuối thấy" dùng làm bằng chứng cho hộ (PR #24, nhánh `spec/F16-citizen-feedback`).
- F22 — Lớp nguy cơ theo xã: vùng ngập theo thời gian (PR #20).
- F26 — Phân quyền: vai `truc_xa`, `chi_huy` (PR #11, nhánh `spec/F26-auth-rbac`).
- F32 — Điểm danh an toàn: ghi trạng thái hộ qua F38 (chưa có spec; `docs/FEATURES.md` mục 3 trên PR #22).
- F40 — Sa bàn 3D: dùng cùng sổ hộ để đếm nhà bị ảnh hưởng (chưa có spec; PR #22).
- Việc nhờ F15: `data-model.md` mục 8 của F15 bỏ `chi_huy` khỏi nút "Đã kiểm tra" trên thẻ, hoặc chuyển `chi_huy` sang điểm ghi của F38 (F38 không sửa spec F15).
- Việc nhờ F26: thêm dòng quyền cho `doi_truong` ghi "đã kiểm tra" hộ của đội mình qua F15 (F38 không sửa spec F26).
- Spec do người khác giữ (chỉ tham chiếu, không đặc tả lại ở đây; theo #2): F15 — PR #8 (nhánh `spec/F15-team-task-cards`); F26 — PR #11 (nhánh `spec/F26-auth-rbac`).

## Ngoài phạm vi

- Thẻ "Rà soát hộ" và ô độ phủ trên bàn trực: giao diện thuộc F12 (User Story 5); F38 cung cấp dữ liệu và lớp bản đồ im
  lặng.
- Nhập danh sách hộ thật của xã, tổ trưởng đăng nhập riêng trên điện thoại, đối chiếu danh sách trợ cấp: sau Chung kết, cần
  hồ sơ đánh giá tác động xử lý dữ liệu cá nhân và thư đồng ý của xã (`docs/tong-the/05-lo-trinh.md`).
- Hỏi han hàng loạt các hộ ("Ổn / Cần giúp / Đã sơ tán"): F32. F38 chỉ nhận kết quả.
- Trợ lý đồng hành, vòng người thân, cảm biến trên app: F42 và GĐ2+.
- Độ cao nền nhà để mô phỏng nước dâng: F40.

## Giả định (Assumptions)

- Hạn hiệu lực "ở lại, an toàn" mặc định 6 giờ, khoảng cách gắn hộ 100 m, ngưỡng tầng vùng 30 nhà và 6 giờ; Vai A chốt ở
  GĐ1 sau khi hỏi cán bộ xã.
- Ô lưới tầng vùng có cạnh khoảng 170–200 m `[Mục tiêu]`, đủ nhỏ để một đội đi bộ khảo sát được.
- Sổ hộ mẫu S1 có khoảng 150 hộ tổng hợp quanh các đa giác ngập tổng hợp của S1, tỉ lệ cờ người yếu thế lấy theo thứ tự
  độ lớn hợp lý, gắn nhãn "tổng hợp", không mô phỏng một xã thật.
- Nếu nhóm chọn phương án B cho 12/12 (#13 mục 11): làm trước User Story 1, 2 và 5 ở dạng tối thiểu, Vai A cắt việc khác
  của Vai B và Vai D; spec này khi đó đổi thêm story [GĐ0] và cần sửa phạm vi GĐ0 ở `docs/FEATURES.md` mục 2.
- Tên sản phẩm đổi theo PR sửa hiến pháp; F38 không tự đổi.

## Hiện trạng (đối chiếu mã ngày 18/12/2026, commit dde81ce)

Cập nhật 18/12/2026 (Claude, Minh chưa rà): sổ hộ, hàng rà soát, độ phủ và đề nghị kiểm tra đã có từ F12 (T043, T046, T047, ở `backend/src/cuunan/domain/households.py` và `backend/src/cuunan/service/households.py`, không phải gói `households/` như plan.md dự kiến). F38 xây tiếp trên đó: hộp giới hạn Việt Nam, đợt, lịch sử, sự kiện hết hạn trong `tick`, chỉ mục lưới 200 m (`backend/src/cuunan/geo/grid.py`), độ phủ tính lại khi lớp ngập đổi, điểm bản đồ hộ, đóng đợt.

| AC-ID | Trạng thái | Bằng chứng (tệp:dòng, tên kiểm thử) | Việc còn lại |
|---|---|---|---|
| AC-F38-01 | Đạt | `backend/tests/test_households_status.py::test_silent_household_is_unknown_not_safe` (18/12/2026) | — |
| AC-F38-02 | Đạt | `backend/tests/test_households_api.py::test_review_queue_separate_from_incidents` (18/12/2026) | — |
| AC-F38-03 | Đạt | `backend/tests/test_households_check.py::test_check_incident_goes_through_gates` (18/12/2026); `backend/tests/test_households_check.py::test_check_incident_priority_from_rules` (kênh `ra_soat`, 22/12/2026) | Loại bằng chứng hồ sơ hộ: T022, chờ chủ F10 (#210) |
| AC-F38-04 | Đạt | `backend/tests/test_households_status.py::test_safe_expires_to_lost_contact` (18/12/2026) | — |
| AC-F38-05 | Đạt | `backend/tests/test_households_coverage.py::test_coverage_counts_known_over_in_flood` (18/12/2026) | — |
| AC-F38-06 | Đạt | `backend/tests/test_households_silence.py::test_silent_cell_flagged_no_action`; `backend/tests/test_households_silence.py::test_silence_cells_api` (18/12/2026): máy chủ tính ô im lặng, không tạo hành động; trên màn hình: ca "tang ho va vung im lang tren ban do" `web/e2e/households.spec.ts` (02/01/2027, Claude, Minh chưa rà) | — |
| AC-F38-07 | Đạt | `backend/tests/test_households_status.py::test_status_event_append_only_and_logged` (18/12/2026) | — |
| AC-F38-08 | Đạt | `backend/tests/test_households_api.py::test_household_views_hide_identity` (18/12/2026) | — |
| AC-F38-09 | Đạt | `backend/tests/test_households_review.py::test_review_order_matches_issue_13` (18/12/2026) | — |
| AC-F38-10 | Đạt | `backend/tests/test_households_review.py::test_review_row_has_reason_and_suggestion_only` (18/12/2026) | — |
| AC-F38-11 | Đạt | `backend/tests/test_households_check.py::test_check_incident_priority_from_rules` (18/12/2026) | — |
| AC-F38-12 | Đạt | `backend/tests/test_households_check.py::test_second_check_reuses_open_incident` (18/12/2026) | — |
| AC-F38-13 | Đạt | `backend/tests/test_households_check.py::test_check_resolution_updates_household`; `backend/tests/test_households_check.py::test_close_after_card_mark_adds_no_second_event` (18/12/2026) | — |
| AC-F38-14 | Đạt | `backend/tests/test_households_sync.py::test_household_follows_linked_incident` (18/12/2026) | — |
| AC-F38-15 | Đạt | `backend/tests/test_households_status.py::test_evacuated_does_not_expire_in_episode` (18/12/2026) | — |
| AC-F38-16 | Đạt | `backend/tests/test_households_coverage.py::test_coverage_recomputes_on_flood_change` (18/12/2026) | — |
| AC-F38-17 | Đạt | `backend/tests/test_households_coverage.py::test_coverage_without_registry` (18/12/2026) | — |
| AC-F38-18 | Đạt | `backend/src/cuunan/api/routes_households.py:46` (tầng hộ) và `backend/src/cuunan/api/routes_households.py:148` (tầng vùng): máy chủ có dữ liệu cho hai tầng (18/12/2026); trên màn hình: ca "tang ho va vung im lang tren ban do" `web/e2e/households.spec.ts` (02/01/2027, Claude, Minh chưa rà) | — |
| AC-F38-19 | Đạt | `backend/tests/test_households_check.py::test_survey_cell_creates_area_check` (18/12/2026): máy chủ tạo sự vụ khảo sát ở tâm ô, kênh `ra_soat`, `thon_to` với bán kính 142 m (Q7, 22/12/2026); sự vụ mang xã của ô và chỉ cán bộ xã đó đề nghị được (`backend/tests/test_geo_boundaries.py::test_area_check_carries_its_commune_and_stays_in_scope`, 23/12/2026); trên màn hình: ca "tang ho va vung im lang tren ban do" `web/e2e/households.spec.ts` (02/01/2027, Claude, Minh chưa rà) | — |
| AC-F38-20 | Đạt | `backend/tests/test_households_link.py::test_link_single_household_within_radius`; `backend/tests/test_households_link.py::test_repin_links_household` (18/12/2026) | — |
| AC-F38-21 | Đạt | `backend/tests/test_households_link.py::test_ambiguous_link_left_to_human` (18/12/2026): máy chủ không gắn, trả tối đa 5 ứng viên, gắn tay có nhật ký; trên màn hình: ca "chon ho cho su vu khi gan khong chac" `web/e2e/households.spec.ts` (02/01/2027, Claude, Minh chưa rà) | — |
| AC-F38-22 | Đạt | `backend/tests/test_households_link.py::test_unlink_restores_previous_state` (18/12/2026): máy chủ gỡ gắn và khôi phục; trên màn hình: ca "chon ho cho su vu khi gan khong chac" `web/e2e/households.spec.ts` (02/01/2027, Claude, Minh chưa rà) | — |
| AC-F38-23 | Đạt | `backend/tests/test_households_api.py::test_record_status_from_team_leader` (18/12/2026): điểm ghi của máy chủ; trên màn hình: ca "ghi tinh trang mot ho" `web/e2e/households.spec.ts` (02/01/2027, Claude, Minh chưa rà) | — |
| AC-F38-24 | Đạt | `backend/tests/test_households_api.py::test_bulk_evacuation_reports_unknown_ids` (18/12/2026): điểm ghi theo danh sách; trên màn hình: ca "dan danh sach ma ho" `web/e2e/households.spec.ts` (02/01/2027, Claude, Minh chưa rà) | — |
| AC-F38-25 | Đạt | `backend/tests/test_households_api.py::test_status_write_requires_role` (18/12/2026) | — |
| AC-F38-26 | Đạt | `backend/tests/test_households_card_check.py::test_card_mark_uses_record_status_only`; `backend/tests/test_card_household_check.py::test_team_marks_household_checked` (18/12/2026) | — |
| AC-F38-27 | Đạt | `backend/tests/test_households_card_check.py::test_only_assigned_team_leader_can_mark`; `backend/tests/test_card_household_check.py::test_other_team_cannot_mark`; `backend/tests/test_card_household_check.py::test_revoked_card_cannot_mark` (18/12/2026) | — |
| AC-F38-28 | Đạt | `backend/tests/test_households_card_check.py::test_repeat_mark_adds_no_second_event`; `backend/tests/test_households_card_check.py::test_mark_after_close_returns_current_state`; `backend/tests/test_households_card_check.py::test_record_status_keys_team_check_by_household_and_incident`; `backend/tests/test_households_check.py::test_close_after_card_mark_adds_no_second_event` (18/12/2026) | — |
| AC-F38-29 | Đạt | `backend/tests/test_households_sync.py::test_rejected_incident_keeps_card_checked_state` (18/12/2026) | — |
| AC-F38-30 | Đạt | `backend/tests/test_households_link.py::test_a_household_near_a_point_that_is_not_the_house_is_left_alone`; `backend/tests/test_households_silence.py::test_a_message_placed_at_the_commune_centre_does_not_end_the_silence` (25/12, Claude, Minh chưa rà) | — |

Ghi chú đối chiếu:

- Đọc mã ở `backend/` và `web/` của commit c100e01 (nền của nhánh `docs/tong-the`). Không có mã nào về hộ; mọi AC là "Chưa".
- Đa giác ngập của S1 là tổng hợp quanh tâm đơn vị cũ (thuộc tính `note` trong `data/reference/flood_zones.geojson`), nên
  sổ hộ mẫu phải đặt hộ quanh các đa giác này và cũng gắn nhãn tổng hợp.
