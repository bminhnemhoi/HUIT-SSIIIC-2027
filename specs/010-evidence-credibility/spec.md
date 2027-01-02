# F10 — Sổ bằng chứng và điểm tin cậy

<!--
  Spec của F10 theo mẫu dự án (.specify/templates/overrides/spec-template.md).
  Quy ước: docs/FEATURES.md mục 5. Tự kiểm: python tools/check_specs.py --strict specs/010-evidence-credibility
  Spec không chứa tên công nghệ; công nghệ và đường dẫn mã nằm ở plan.md (trừ mục "Hiện trạng").
-->

**Mã tính năng**: F10
**Mô-đun**: M2 (Lõi Trí tuệ đa tác tử)
**Giai đoạn**: GĐ0 + GĐ1
**Cỡ**: M
**Vai phụ trách**: Vai C (AI/NLP và đánh giá: công thức điểm tin cậy, đếm nguồn); phối hợp Vai B (lõi điều phối, lệnh ghi gọi lại, điểm cuối), Vai D (nhãn xác minh trên bàn trực), Vai E (lớp ngập, dữ liệu mưa, kiểm thử phát lại), Vai A (giấy phép dữ liệu, dữ liệu cá nhân, chốt câu hỏi mở)
**Nhánh spec**: `docs/speckit-specs`
**Chủ spec**: Tiến (theo #2) — bản nháp do Minh chuẩn bị để Tiến dùng hoặc sửa
**Thư mục**: `specs/010-evidence-credibility/`
**Ngày tạo**: 2026-12-10
**Trạng thái**: Nháp
**Đầu vào**: `docs/FEATURES.md` mục 1, 2 và 3 (F10); idea thống nhất ở issue #13 mục 2 (F3), 6.2, 6.3, 8, 9, 10; hiến pháp `.specify/memory/constitution.md` (nguyên tắc I, II, III, IV, VI, VII, VIII, XI, XII); `docs/kien-truc/README.md` mục 5, 6; ADR-0001, ADR-0003, ADR-0006, ADR-0008; báo cáo dự án mục 5 (ví dụ sổ bằng chứng), 6.3, 10.1, 10.2; `data/scenarios/S1-dong-dak-lak-2025-11/datasheet.md` mục 6, 8

## Tóm tắt

Mỗi sự vụ có một sổ bằng chứng. Mỗi mục trong sổ có loại, mô tả, nguồn và thời điểm, ví dụ: một tin báo, vị trí nằm
trong vùng ngập đã lưu, một kết quả gọi lại. Từ sổ đó hệ thống tính điểm tin cậy C (0–1) theo một công thức công khai.
C chỉ dùng để sắp thứ tự gọi lại và để hiển thị. C không bao giờ hạ mức hay loại một ca có dấu hiệu nguy hiểm tính
mạng, vì mức nguy hiểm và độ tin cậy là hai trục tách nhau (issue #13 mục 6.2). Chỉ một cuộc gọi lại thành công mới
đánh dấu sự vụ "đã xác minh" (I2). Hệ thống không dùng máy dò nội dung do AI tạo.

Ở GĐ0 (Vòng Loại 12/12/2026), F10 sửa bốn chỗ mà phiên đối chiếu mã ngày 10/12 phát hiện:

- Lớp ngập dùng cho demo là 10 đa giác tổng hợp đặt quanh tâm xã, nên tự cộng điểm tin cậy cho chính các sự vụ đó.
  Bằng chứng từ lớp này phải ghi rõ "lớp ngập tổng hợp, minh họa" và không được tính vào C.
- Ca P1 có C thấp chỉ hiện "Đã xếp mức", không có nhãn "chưa xác minh". Gọi lại thành công cũng không bao giờ đưa sự vụ
  vào trạng thái xác minh, vì bước xếp mức đã chạy trước. Cần một nhãn xác minh hiện riêng, tách khỏi trạng thái xử lý.
- Một lần gọi "chưa liên lạc được" xóa phần điểm của lần xác nhận trước. Không nghe máy không có nghĩa là tin giả.
- Tin chia sẻ lại từ số khác được đếm là nguồn độc lập.

Ở GĐ1 (Chung kết 08/01/2027), F10 làm các việc sau:

- đếm nguồn theo người quan sát gốc: tin trùng chữ tính một nguồn, người thân ở xa là nguồn gián tiếp, có nhãn
  "đồng loạt";
- dùng lớp ngập thật EMSR848 và dữ liệu mưa, cả hai lưu sẵn trên máy;
- dựng lại bằng chứng vùng ngập khi vị trí sự vụ đổi;
- thêm thang xác minh bốn bước và lịch sử nguồn (cờ "số từng báo sai", không chặn số);
- thêm danh sách cần gọi lại sắp theo C.

Giá trị đo được:

- số sự vụ được cộng điểm tin cậy nhờ lớp ngập tổng hợp, từ 44/59 xuống 0;
- tỷ lệ ca tính mạng giữ P1 với mọi giá trị C;
- tỷ lệ sự vụ mở chưa gọi lại có nhãn "chưa xác minh".

Phần lớn mã nền đã có: sổ bằng chứng, công thức C, kiểm I2 ở hàm chuyển trạng thái. Việc còn lại chủ yếu là sửa nguồn,
nhãn và quy tắc đếm.

## Clarifications

### Phiên 2026-12-10

- H: Trong luồng thật, sự vụ được xếp mức ngay sau khi gộp. Khi cán bộ gọi lại thì sự vụ đã ở `TRIAGED`, không còn ở `UNCONFIRMED`. Vậy AC-F10-03 ("sự vụ chuyển `UNCONFIRMED → CONFIRMED`") áp dụng thế nào, và "đã xác minh" hiển thị ra sao? → Đ: Kiến trúc chỉ cho vào `CONFIRMED` từ `UNCONFIRMED` (`docs/kien-truc/README.md` mục 5, bảng 24 chuyển). Báo cáo dự án mục 6.3 coi gọi lại là "bước duy nhất được phép đặt trạng thái đã xác minh". Ví dụ sổ bằng chứng ở mục 5 của báo cáo ghi trạng thái xác minh cạnh điểm tin cậy, không thay cho bước xử lý. Vì vậy F10 làm hai việc. Một: giữ nguyên văn AC-F10-03 cho trường hợp gọi lại đến trước bước xếp mức; lần chuyển này phải chạy đúng và có bản ghi. Hai: thêm "nhãn xác minh" tách khỏi trạng thái xử lý (AC-F10-08, AC-F10-09). Nhãn lấy từ kết quả gọi lại có thông tin gần nhất và hiện ở mọi trạng thái. F10 không thêm chuyển trạng thái mới, vì bảng chuyển thuộc F01. Có thêm đường `TRIAGED → CONFIRMED` hay không là việc trưởng nhóm và chủ F01 quyết; mặc định là không thêm.
- H: Sự vụ đã được xác nhận bằng gọi lại, sau đó một lần gọi khác "chưa liên lạc được". Xác nhận cũ còn tính không? → Đ: Còn. Issue #13 mục 6.2 ghi "không nghe máy không có nghĩa là tin giả, vì người báo có thể đã hết pin". Spec của F13 cũng để câu hỏi này cho F10. Phần gọi lại của C và nhãn xác minh lấy theo lần gọi lại có thông tin gần nhất, tức là "còn nguy hiểm", "sai thông tin" hoặc "đã an toàn". Lần "chưa liên lạc được" không làm giảm C và không xóa nhãn. Nếu sau đó có lần "sai thông tin" thì nhãn đổi và C giảm, nhưng mức P1 không bị hạ (AC-F10-10).
- H: Trước khi có lớp ngập thật, làm gì với bằng chứng vùng ngập từ lớp tổng hợp: bỏ hẳn, giữ nguyên, hay giữ mà không tính? → Đ: Giữ bằng chứng, ghi nguồn bằng tiếng Việt là "lớp ngập tổng hợp, minh họa — không phải ranh ngập thật", đặt trọng số 0 và không tính vào thành phần khớp hiểm họa của C (AC-F10-05). Căn cứ: AG8 (không trình bày số minh họa như số thật); issue #13 mục 6.3 (44/59 sự vụ của S1 tự xác nhận) và mục 9 (lớp thật để GĐ1); datasheet S1 mục 8. Luật tính mạng dùng bằng chứng vùng ngập để xét "đang ở trong vùng nước" thuộc F11 và giữ nguyên ở GĐ0. Lý do: bỏ đi có thể làm sót P1 ngay trước giờ đóng băng mã, còn xếp thừa P1 là hướng an toàn. Khi có lớp thật, F11 chạy lại thanh an toàn S1. Điểm này nằm trong danh sách chờ trưởng nhóm xác nhận.
- H: Issue #13 mục 6.2 ghi "dữ liệu khách quan (vùng ngập, trạm đo) được tính là một nguồn độc lập". Công thức C đã có thành phần khớp hiểm họa riêng. Vậy có cộng thêm dữ liệu khách quan vào số nguồn độc lập không? → Đ: Không cộng hai lần. Dữ liệu khách quan lưu sẵn (lớp ngập quan trắc, GĐ1 thêm mưa) được tính như một nguồn độc lập qua thành phần khớp hiểm họa (trọng số 0,20, gần bằng một nguồn thêm). Số nguồn độc lập hiển thị chỉ đếm người báo. Lớp tổng hợp không phải dữ liệu khách quan nên không được tính (AC-F10-05). Cách hiểu này nằm trong danh sách chờ trưởng nhóm xác nhận (câu 7 ở mục Giả định).

## Kịch bản người dùng và kiểm thử (User Scenarios & Testing) *(bắt buộc)*

AC-F10-01 … AC-F10-04 là nguyên văn tiêu chí 1–4 của F10 ở `docs/FEATURES.md` mục 3. Từ AC-F10-05 trở đi là kịch bản
bổ sung. Các kịch bản này lấy từ phạm vi GĐ0 và GĐ1 của danh mục, từ issue #13 mục 6.2, 6.3, 9, 10, và từ các lỗi
thấy khi đối chiếu mã. Mọi tin ví dụ là dữ liệu tổng hợp.

### User Story 1 — Bằng chứng vùng ngập trung thực khi lớp ngập chỉ là minh họa [GĐ0] (Ưu tiên story: Cao)

**Vai trò người dùng**: cán bộ trực bàn xã (`truc_xa`) và người chỉ huy (`chi_huy`) đọc sổ bằng chứng; người điều
khiển demo và giám khảo xem điểm tin cậy

Lớp ngập của bản demo là 10 đa giác tổng hợp đặt quanh tâm các xã cũ. Phần lớn sự vụ lại có tọa độ là tâm xã, nên hầu
hết đều "nằm trong vùng ngập" và tự được cộng điểm tin cậy. Sau bản sửa, cán bộ trực vẫn thấy vị trí rơi vào vùng nào.
Nhưng sổ ghi rõ đây là dữ liệu minh họa, và điểm tin cậy không tăng vì nó.

**Vì sao ưu tiên này**: AG8 cấm trình bày số minh họa như kết quả. Ở S1, 44/59 sự vụ có bằng chứng vùng ngập từ lớp
tổng hợp, nên điểm C trên màn hình demo đang bị đẩy lên bởi chính dữ liệu đội tự vẽ. Nếu giám khảo hỏi "C này từ đâu
ra", đội phải trả lời được.

**Kiểm thử độc lập**: đưa một tin có tọa độ nằm trong một đa giác tổng hợp vào lõi điều phối, rồi đọc sổ bằng chứng
và các thành phần của C. Sau đó phát lại S1 bằng bộ quy tắc và so trước, sau.

**Kịch bản chấp nhận**:

1. **AC-F10-05** — **Given** lớp ngập đang dùng là dữ liệu tổng hợp và tin không dấu "nuoc len toi mai roi, nha o thon My Xuan, Hoa Thinh, Tay Hoa co 3 nguoi" có vị trí rơi vào một đa giác của lớp đó, **When** dựng sổ bằng chứng, **Then** có bằng chứng loại `vung_ngap` với nguồn ghi bằng tiếng Việt "lớp ngập tổng hợp, minh họa — không phải ranh ngập thật", trọng số 0, và thành phần khớp hiểm họa của C bằng 0.
2. **AC-F10-06** — **Given** phát lại toàn bộ kịch bản S1 (tập phát triển, nhãn chưa rà) bằng bộ quy tắc với lớp ngập tổng hợp, **When** so sổ bằng chứng và mức của từng sự vụ trước và sau bản sửa, **Then** không sự vụ nào có thành phần khớp hiểm họa lớn hơn 0 nhờ lớp tổng hợp; không sự vụ P1 nào đổi mức; mọi thay đổi mức khác chỉ theo hướng chuyển cho người duyệt và được liệt kê; và tỷ lệ không bỏ sót P1 không giảm.

---

### User Story 2 — Ca nguy hiểm tính mạng luôn ở hàng đợi và có nhãn xác minh [GĐ0] (Ưu tiên story: Cao)

**Vai trò người dùng**: cán bộ trực bàn xã (`truc_xa`), người chỉ huy (`chi_huy`)

Nạn nhân nhắn tin không dấu, pin còn 5%, và không ai gọi lại được. Điểm tin cậy thấp vì chỉ có một nguồn. Sự vụ vẫn
là P1, vẫn đứng đầu hàng đợi, và mang nhãn "chưa xác minh" cạnh trạng thái xử lý. Nhờ nhãn này cán bộ biết cần xác
minh song song: gọi lại, hỏi tổ trưởng, nhờ đội gần nhất ghé qua. Cán bộ không phải chờ xác minh xong mới điều đội.
Khi đã gọi lại xác nhận, nhãn đổi thành "đã xác minh bằng gọi lại", ở bất kỳ bước xử lý nào.

**Vì sao ưu tiên này**: đây là tiêu chí 4 của danh mục, và là nguyên tắc "độ tin cậy không bao giờ loại một ca nguy
hiểm tính mạng" ở issue #13 mục 6.2. Ảnh chụp bàn trực trong phiên đối chiếu cho thấy ca P1 có C = 0,35 chỉ mang nhãn
"Đã xếp mức".

**Kiểm thử độc lập**: tiếp nhận tin, đọc hàng đợi qua giao diện lập trình và trên bàn trực; ghi gọi lại rồi đọc lại.

**Kịch bản chấp nhận**:

1. **AC-F10-04** (tiêu chí 4 của danh mục) — **Given** sự vụ có dấu hiệu nguy hiểm tính mạng và C thấp, **When** hiển thị, **Then** sự vụ vẫn ở hàng đợi với nhãn "chưa xác minh", không bị loại.
2. **AC-F10-07** — **Given** sự vụ từ tin không dấu của nạn nhân pin yếu "Cuu voi. 2 me con dang ngoi tren mai nha, nuoc ngap het nha roi. Hoa Thinh gan cho. Dt con 5% pin" có luật tính mạng kích hoạt, **When** điểm tin cậy C lần lượt là 0; 0,05; 0,24; 0,25; 0,5 và 0,95, **Then** mức luôn là P1, hệ thống không từ chối tự quyết, và sự vụ đứng trước mọi sự vụ không phải P1 trong hàng đợi.
3. **AC-F10-08** — **Given** sự vụ đã có kết quả gọi lại "còn nguy hiểm" và đang ở bất kỳ bước xử lý nào (đã xếp mức, đề xuất điều động, đã giao đội), **When** cán bộ xem hàng đợi và chi tiết, **Then** nhãn "đã xác minh bằng gọi lại" thay cho "chưa xác minh"; nếu lần gọi lại có thông tin gần nhất là "sai thông tin" thì nhãn là "gọi lại báo sai thông tin".

---

### User Story 3 — Chỉ gọi lại thành công mới xác minh sự vụ [GĐ0] (Ưu tiên story: Cao)

**Vai trò người dùng**: cán bộ trực bàn xã (`truc_xa`) ghi kết quả gọi lại; người chỉ huy (`chi_huy`) xem

Cán bộ trực gọi lại người báo và ghi kết quả. Chỉ kết quả "còn nguy hiểm" do người ghi mới xác minh được sự vụ. Điểm
tin cậy cao đến đâu cũng không thay được bước này. Giao diện không hứa đổi trạng thái khi hệ thống không đổi. Một lần
gọi không được không xóa xác nhận đã có.

**Vì sao ưu tiên này**: đây là tiêu chí 2 và 3 của danh mục, và là bất biến I2. Khi đối chiếu mã, đội thấy lời nhắc
trên bàn trực hứa "chuyển sự vụ sang Đã xác minh", nhưng trong luồng thật việc đó không xảy ra. Đội cũng thấy một lần
"chưa liên lạc được" làm C tụt về mức như chưa gọi.

**Kiểm thử độc lập**: gọi lệnh ghi gọi lại trên sự vụ ở các trạng thái khác nhau, rồi đọc trạng thái, C, nhãn xác
minh và nhật ký.

**Kịch bản chấp nhận**:

1. **AC-F10-02** (tiêu chí 2 của danh mục) — **Given** C = 0,95 nhưng chưa có gọi lại, **When** yêu cầu chuyển sang `CONFIRMED`, **Then** bị từ chối (I2).
2. **AC-F10-03** (tiêu chí 3 của danh mục) — **Given** cán bộ trực ghi kết quả gọi lại thành công, **When** lưu, **Then** sự vụ chuyển `UNCONFIRMED → CONFIRMED` và nhật ký có bản ghi.
3. **AC-F10-09** — **Given** sự vụ đã xếp mức (trường hợp thường gặp, vì bước xếp mức chạy ngay sau khi gộp) từ tin người thân không dấu "Nha ba ngoai em o thon My Xuan, Hoa Thinh, Tay Hoa dang ket tren mai, ba 85 tuoi liet. Em o Sai Gon ko lien lac dc", **When** cán bộ trực ghi "còn nguy hiểm" kèm ghi chú "còn kẹt", **Then** C tăng đúng phần gọi lại của công thức (0,30, trừ khi đã chạm trần 1); mức không bị hạ; nhật ký có một bản ghi gọi lại mang mã người gọi; không lần chuyển trạng thái nào bị từ chối; và lời nhắc cạnh ô ghi kết quả không hứa một lần đổi trạng thái mà hệ thống không làm.
4. **AC-F10-10** — **Given** sự vụ P1 đã có gọi lại "còn nguy hiểm", **When** lần gọi sau ghi "chưa liên lạc được", **Then** C không giảm và nhãn "đã xác minh bằng gọi lại" giữ nguyên; **When** sau đó có lần gọi ghi "sai thông tin", **Then** nhãn đổi sang "gọi lại báo sai thông tin", C giảm theo phần gọi lại của công thức, và mức P1 không tự hạ.

---

### User Story 4 — Tin chia sẻ lại không được đếm là nguồn độc lập [GĐ0] (Ưu tiên story: Trung bình)

**Vai trò người dùng**: cán bộ trực bàn xã (`truc_xa`) đọc số nguồn và điểm tin cậy

Một bài kêu cứu được chia sẻ lại từ số khác hiện được đếm như một nhân chứng mới. Vì vậy C tăng mà không có thêm ai
thực sự thấy sự việc. Tin chia sẻ lại vẫn được gộp vào sự vụ và vẫn hiện trong sổ, nhưng không cộng vào số nguồn độc
lập.

**Vì sao ưu tiên này**: báo cáo mục 6.3 định nghĩa nguồn độc lập là "không tính tin chia sẻ lại". Cờ chia sẻ lại đã được
trích ở F07, nên bản sửa nhỏ. Lỗi này không đổi mức của sự vụ nào, vì C không quyết mức. Nếu thiếu giờ, đây là story
đầu tiên được chuyển sang GĐ1.

**Kiểm thử độc lập**: tạo sự vụ từ một tin trực tiếp, gộp thêm một tin chia sẻ lại từ số khác, rồi đọc số nguồn, sổ
bằng chứng và C.

**Kịch bản chấp nhận**:

1. **AC-F10-11** — **Given** sự vụ có tin trực tiếp "Nhà tui ở thôn 2 xã Hòa Mỹ nước lên tới mái rồi, có 4 người", và 15 phút sau một tin chia sẻ lại từ số khác "mn share giup: nha o thon 2 Hoa My nuoc len toi mai, 4 nguoi ket!!!" được gộp vào, **When** đếm nguồn độc lập, **Then** số nguồn độc lập vẫn là 1, bằng chứng tin báo của tin sau ghi "chia sẻ lại, không tính là nguồn độc lập", và C không tăng vì tin đó.

---

### User Story 5 — Đếm nguồn theo người quan sát gốc [GĐ1] (Ưu tiên story: Trung bình)

**Vai trò người dùng**: cán bộ trực bàn xã (`truc_xa`) đọc số nguồn; người đánh giá đo trên kịch bản giữ riêng

Hiện nay mỗi số điện thoại được đếm là một nguồn. Năm số mới cùng gửi một nội dung, hay ba người thân cùng nghe tin từ
một người, đều làm điểm tin cậy tăng như thể có nhiều nhân chứng. GĐ1 đếm theo người thực sự thấy sự việc:

- Nguồn trực tiếp: người tự báo, người đang ở tại chỗ, đội cứu hộ.
- Nguồn gián tiếp: người thân ở xa.
- Tin trùng chữ: gộp thành một nguồn.
- Tin "đồng loạt": nhiều số mới cùng gửi một nội dung trong vài phút. Các tin này được gắn nhãn và không cộng điểm.

**Vì sao ưu tiên này**: issue #13 mục 6.2 và mục 10 giao việc này cho F10, còn mục 9 xếp nó vào GĐ1. Cần dấu vân tay
văn bản của F06 (GĐ1) và trường nhãn người quan sát gốc trong kịch bản giữ riêng.

**Kiểm thử độc lập**: tạo sự vụ từ các tổ hợp tin (trực tiếp, người thân, trùng chữ, đồng loạt), rồi đọc số nguồn,
thành phần nguồn độc lập của C và cờ.

**Kịch bản chấp nhận**:

1. **AC-F10-12** — **Given** ba người thân ở xa dùng ba số khác nhau báo cùng một hộ và không ai ở tại chỗ, **When** đếm nguồn, **Then** sổ ghi ba nguồn gián tiếp và thành phần nguồn độc lập của C không vượt mức của hai nguồn; **When** chính nạn nhân nhắn thêm từ số của mình, **Then** sổ có một nguồn trực tiếp và thành phần này được tính đủ.
2. **AC-F10-13** — **Given** hai số khác nhau gửi cùng một nội dung, một bản có dấu "Cứu với, nhà ông Tư thôn Phú Thứ nước lên tới nóc" và một bản không dấu "cuu voi, nha ong Tu thon Phu Thu nuoc len toi noc", **When** đếm nguồn, **Then** hai tin được tính là một nguồn, ghi lý do "tin trùng chữ".
3. **AC-F10-14** — **Given** trong 10 phút có từ 3 số chưa từng gửi tin trong đợt cùng gửi một nội dung (ngưỡng đặt tay, công khai), **When** đếm nguồn, **Then** các tin này mang nhãn "đồng loạt" và không cộng vào số nguồn; sự vụ vẫn ở hàng đợi, mức không bị hạ vì nhãn này, và người duyệt thấy nhãn cùng số tin.
4. **AC-F10-22** — **Given** một sự vụ đã có tin dài từ 20 từ và một số khác gửi bản chép của tin đó, sửa vài chữ, thêm đầu đuôi hay đảo vế câu, **When** đếm nguồn, **Then** hai tin được tính là một nguồn, ghi lý do `trung_chu`, và mức không đổi; **When** hai tin khác một con số (số người, tuổi, số nhà) hoặc nêu hai người khác nhau, **Then** vẫn là hai nguồn.

---

### User Story 6 — Lớp ngập thật, dữ liệu mưa lưu sẵn và bằng chứng theo vị trí mới [GĐ1] (Ưu tiên story: Trung bình)

**Vai trò người dùng**: cán bộ trực bàn xã (`truc_xa`) và người chỉ huy (`chi_huy`) đọc sổ bằng chứng; Vai E chuẩn bị
dữ liệu lưu sẵn

Lớp minh họa được thay bằng sản phẩm bản đồ ngập vệ tinh EMSR848, tải về và lưu sẵn trên máy. Lớp này phủ vùng Tuy Hòa
cũ, theo ảnh radar ngày 20/11/2025. Hệ thống thêm lượng mưa 6 giờ theo xã, cũng lưu sẵn. Mỗi bằng chứng ghi rõ là bản
lưu, kèm thời điểm lưu và nơi cấp dữ liệu. Ngoài vùng phủ của lớp, hệ thống không kết luận gì. Khi cán bộ ghim vị trí
chính xác, bằng chứng vùng ngập được dựng lại theo điểm mới.

**Vì sao ưu tiên này**: đây là tiêu chí 1 của danh mục và việc của tuần 2 trong báo cáo mục 10.2. Issue #13 mục 9 xếp
việc thay dữ liệu vào GĐ1. Sản phẩm chưa được tải và chưa được kiểm giấy phép. Ngoài ra, đổi lớp trước giờ đóng băng
mã sẽ làm đổi thanh an toàn S1 của F11.

**Kiểm thử độc lập**: nạp một lớp quan trắc nhỏ và một bản lưu mưa nhỏ trong thư mục tạm, dựng sổ cho các điểm trong
và ngoài vùng phủ, rồi ghim lại vị trí và đọc sổ.

**Kịch bản chấp nhận**:

1. **AC-F10-01** (tiêu chí 1 của danh mục) — **Given** sự vụ có tọa độ nằm trong đa giác ngập EMSR848 lưu sẵn, **When** dựng sổ bằng chứng, **Then** có `EvidenceItem` loại `vung_ngap` ghi nguồn là bản lưu.
2. **AC-F10-15** — **Given** lượng mưa 6 giờ lưu sẵn của xã chứa sự vụ vượt ngưỡng cấu hình, **When** dựng sổ, **Then** có bằng chứng loại `mua` ghi nguồn là bản lưu và thời điểm lưu; **When** bản lưu không phủ thời điểm nhận tin, **Then** không sinh bằng chứng mưa.
3. **AC-F10-16** — **Given** vị trí sự vụ nằm ngoài vùng phủ của lớp ngập lưu sẵn, **When** dựng sổ, **Then** không sinh bằng chứng vùng ngập và cũng không sinh bằng chứng nào nói "không ngập" (thiếu dữ liệu không phải bằng chứng phủ định).
4. **AC-F10-21** — **Given** sự vụ có bằng chứng vùng ngập dựng từ tâm xã, **When** cán bộ trực ghim vị trí chính xác nằm ngoài mọi vùng ngập, **Then** bằng chứng cũ được đánh dấu "thay bởi vị trí ghim" và không còn tính vào C; **When** sự vụ trước đó thiếu vị trí và điểm ghim nằm trong vùng ngập, **Then** sổ có bằng chứng vùng ngập cho điểm ghim; mức P1 không tự hạ khi bằng chứng cũ bị thay.

---

### User Story 7 — Thang xác minh, lịch sử nguồn và thứ tự gọi lại [GĐ1] (Ưu tiên story: Thấp)

**Vai trò người dùng**: cán bộ trực bàn xã (`truc_xa`); người chỉ huy (`chi_huy`) duyệt; tổ trưởng, trưởng thôn và đội
cứu hộ là người cung cấp xác nhận tại chỗ

Tin chỉ có một người báo được xác minh theo bốn bước:

1. Máy tự kiểm.
2. Gọi lại với bốn câu cố định.
3. Hỏi người tại chỗ.
4. Có người đến tận nơi. Với ca có dấu hiệu tính mạng, bước này chạy song song ngay từ đầu.

Mỗi bước để lại một mục trong sổ. Số liên lạc từng báo sai bị gắn cờ cho người duyệt xem, nhưng không bị chặn. Cán bộ
trực có một danh sách cần gọi lại, trong đó ca nào ít chắc chắn nhất thì đứng trước trong cùng mức.

**Vì sao ưu tiên này**: issue #13 mục 6.2 (thang xác minh, số từng báo sai) và danh mục F10 ở GĐ1 ("gọi lại, lịch sử
nguồn"). Đây cũng là chỗ C được dùng đúng vai trò: sắp thứ tự gọi lại. Ưu tiên thấp hơn US5, US6 vì bàn trực đã ghi
được gọi lại ở GĐ0.

**Kiểm thử độc lập**: ghi gọi lại có bốn câu trả lời, ghi xác nhận của người tại chỗ, cho một số liên lạc báo sai rồi
báo tin mới, sau đó đọc sổ, cờ, nhãn xác minh và danh sách cần gọi lại.

**Kịch bản chấp nhận**:

1. **AC-F10-17** — **Given** cán bộ trực mở ô ghi kết quả gọi lại, **When** ghi, **Then** có bốn câu cố định (ai đang gặp nạn; ở đâu, theo mốc gần nhà; mấy người; nguy hiểm gì ngay lúc này) cùng kết quả; câu trả lời được lưu trong bằng chứng gọi lại, số điện thoại bị che khi ghi nhật ký; chọn "chưa liên lạc được" thì không phải trả lời bốn câu.
2. **AC-F10-18** — **Given** tổ trưởng xác nhận qua điện thoại, hoặc đội cứu hộ báo về từ hiện trường, **When** cán bộ ghi, **Then** sổ có bằng chứng "người tại chỗ xác nhận" hoặc "đội hiện trường", được tính là một nguồn trực tiếp; nhưng sự vụ không mang nhãn "đã xác minh bằng gọi lại" và không vào trạng thái xác minh (I2).
3. **AC-F10-19** — **Given** một số liên lạc từng có kết quả gọi lại "sai thông tin" trong đợt, **When** số đó gửi tin mới "nha t o thon 3 Hoa Thinh nuoc len r cuu vs", **Then** sự vụ mang cờ "số từng báo sai" mà chỉ người duyệt thấy; số không bị chặn, tin không bị bỏ, mức không bị hạ vì cờ, hệ thống không tự bác bỏ, và tin của số đó không cộng vào nguồn độc lập.
4. **AC-F10-20** — **Given** hàng đợi có nhiều sự vụ mở chưa xác minh, **When** cán bộ trực mở danh sách cần gọi lại, **Then** danh sách xếp theo mức (P1, chờ người duyệt, P2, P3); trong cùng mức, sự vụ có C thấp hơn đứng trước; cùng C thì sự vụ chờ lâu hơn đứng trước. Sự vụ đã xác minh bằng gọi lại không nằm trong danh sách, và thứ tự hàng đợi sự vụ chính không đổi.

---

### Trường hợp biên (Edge Cases)

- Tin không dấu, teencode ("mn", "cuu vs", "r") hoặc tên huyện, tỉnh trước ngày 1/7/2025 ("Tay Hoa", "Phu Yen"): sổ
  bằng chứng và C không phụ thuộc cách viết. Tin trùng chữ có dấu và không dấu tính là một nguồn (AC-F10-13). Vị trí
  theo tên cũ được đổi sang xã mới trước khi xét vùng ngập (F08).
- Sự vụ chỉ có tin chia sẻ lại nhưng mang dấu hiệu tính mạng, ví dụ "Mọi người xem video này, ông cụ ngồi trên nóc nhà
  kêu cứu ở Hòa Thịnh… Share mạnh!": F10 đếm 0 nguồn độc lập. F11 đưa sự vụ vào hàng chờ người duyệt và giữ mã luật
  tính mạng. Sự vụ không bị loại.
- Tin đồn diện rộng ("Nghe noi dap thuy dien tren nguon sap vo…"): không phải sự vụ cứu người, nên F10 không chấm khác
  đi. Việc chuyển tin này cho cán bộ thông tin xã thuộc mục 6.5 của issue #13 (Ngoài phạm vi).
- Ảnh hoặc video nghi bị dựng: không có bước máy dò nội dung do AI tạo. F21 chỉ gắn cờ "cần người xem" cho ảnh. Không
  có bằng chứng nào làm giảm C vì "nghi do AI tạo".
- Thiếu tệp lớp ngập hoặc tệp rỗng: không sinh bằng chứng vùng ngập, C không có phần khớp hiểm họa, hệ thống không lỗi.
  Trang sức khỏe hệ thống cho biết chưa có lớp ngập.
- Vị trí mới chỉ ở cấp xã hoặc thôn, tức là tâm đơn vị: ở GĐ1, bằng chứng vùng ngập theo vị trí gần đúng chỉ ghi "theo
  vị trí gần đúng" và không cộng vào C. Chỉ vị trí biết được tới 100 m mới được tính đủ (đổi 23/12/2026:
  trước đó là "cấp tọa độ hoặc số nhà", nhưng số nhà trong tin mang tọa độ tâm xã). Quy tắc này chặn việc tự
  xác nhận, kể cả khi đã có lớp thật.
- Gọi lại nhiều lần đều "chưa liên lạc được": C không giảm, nhãn vẫn "chưa xác minh". Từ GĐ1, bàn trực hiện số lần gọi
  không được. Hệ thống không bao giờ đóng sự vụ vì gọi không được.
- Gọi lại "đã an toàn": sự vụ đóng theo F13. C được tính lại và giữ trong sổ để giải trình.
- Một số liên lạc của tình nguyện viên báo cho nhiều hộ: nguồn được đếm riêng trong từng sự vụ. Cờ "số từng báo sai"
  (GĐ1) gắn theo số nên có thể hiện ở nhiều sự vụ. Cờ chỉ để người duyệt xem, không đổi mức.
- Tin mới của cùng hộ đến sau khi đã xác minh: bằng chứng tin báo được thêm, nhãn xác minh giữ nguyên.
- Mất mạng giữa chừng: F10 không cần mạng ở chế độ nào. Dữ liệu ngập và mưa là bản lưu nằm sẵn trên máy.
- Hai cán bộ cùng ghi gọi lại cho một sự vụ: các lệnh chạy lần lượt. Nhãn và C lấy theo lần gọi có thông tin gần nhất,
  tính theo thời điểm ghi.

## Yêu cầu (Requirements) *(bắt buộc)*

### Yêu cầu chức năng (Functional Requirements)

- **FR-001**: Hệ thống PHẢI dựng cho mỗi sự vụ một sổ bằng chứng tất định. Mỗi mục có loại, mô tả tiếng Việt, nguồn,
  thời điểm và trọng số đóng góp vào C. Mục gọi lại có thêm kết quả gọi lại (AC-F10-01, AC-F10-05).
- **FR-002**: Hệ thống PHẢI tính C theo công thức công khai: C bằng 0,20 + 0,30 × nguồn độc lập + 0,20 × khớp hiểm họa
  + 0,15 × nhất quán nội tại + 0,30 × gọi lại − 0,30 × mâu thuẫn, rồi giới hạn trong [0; 1]. Các trọng số này là trọng
  số minh họa, đặt tay. Mỗi lần tính, các thành phần PHẢI được ghi vào bản ghi xếp mức của nhật ký (AC-F10-05,
  AC-F10-09).
- **FR-003**: C KHÔNG ĐƯỢC dùng để hạ mức, loại, bác bỏ hay chặn đề xuất điều động một sự vụ có luật tính mạng kích
  hoạt. C chỉ dùng để sắp thứ tự gọi lại và để hiển thị. Với sự vụ không có luật tính mạng, C thấp chỉ được dùng để
  chuyển sự vụ cho người duyệt (F11), không được dùng để loại (AC-F10-04, AC-F10-07, AC-F10-20).
- **FR-004**: Bằng chứng vùng ngập từ lớp tổng hợp PHẢI ghi nguồn "lớp ngập tổng hợp, minh họa — không phải ranh ngập
  thật", có trọng số 0 và KHÔNG ĐƯỢC cộng vào C. Chỉ lớp quan trắc lưu sẵn, có ghi nguồn cấp, mới được tính
  (AC-F10-05, AC-F10-06, AC-F10-01).
- **FR-005**: Hệ thống PHẢI cấp cho mỗi sự vụ một nhãn xác minh, tách khỏi trạng thái xử lý. Nhãn có bốn giá trị:
  "chưa xác minh", "đã xác minh bằng gọi lại", "gọi lại báo sai thông tin", "gọi lại: đã an toàn". Nhãn lấy theo lần
  gọi lại có thông tin gần nhất. Nhãn PHẢI hiện ở hàng đợi và ở chi tiết, trong mọi trạng thái (AC-F10-04, AC-F10-08).
- **FR-006**: Chỉ kết quả gọi lại "còn nguy hiểm" do người ghi mới được đặt nhãn "đã xác minh bằng gọi lại" và mới đưa
  được sự vụ chưa xác minh sang trạng thái xác minh. Điểm C, xác nhận của người tại chỗ hay báo cáo của đội đều không
  thay được bước này (I2) (AC-F10-02, AC-F10-03, AC-F10-18).
- **FR-007**: Thành phần gọi lại của C PHẢI lấy theo lần gọi lại có thông tin gần nhất. Kết quả "chưa liên lạc được"
  KHÔNG ĐƯỢC làm giảm C và KHÔNG ĐƯỢC xóa nhãn xác minh (AC-F10-10).
- **FR-008**: Ghi gọi lại trên sự vụ đã xếp mức PHẢI thêm một bằng chứng và đúng một bản ghi nhật ký mang mã người gọi,
  rồi tính lại C. Việc ghi KHÔNG ĐƯỢC hạ mức. Giao diện KHÔNG ĐƯỢC hứa một lần đổi trạng thái mà hệ thống không làm
  (AC-F10-09).
- **FR-009**: Tin chia sẻ lại KHÔNG ĐƯỢC tính là nguồn độc lập. Bằng chứng tin báo của tin đó PHẢI ghi rõ lý do
  (AC-F10-11).
- **FR-010**: Từ GĐ1, hệ thống PHẢI đếm nguồn theo người quan sát gốc. Nguồn trực tiếp là người tự báo, người tại chỗ
  và đội cứu hộ. Nguồn gián tiếp là người thân. Khi chỉ có nguồn gián tiếp, thành phần nguồn độc lập không vượt mức của
  hai nguồn (AC-F10-12).
- **FR-011**: Các tin trùng chữ PHẢI được tính là một nguồn, so sau khi bỏ dấu và chuẩn hóa (AC-F10-13).
  Trong cùng một sự vụ, tin chép lại rồi sửa vài chữ cũng PHẢI được tính là một nguồn (AC-F10-22, research.md R-11).
- **FR-012**: Nhiều số chưa từng gửi tin trong đợt mà cùng gửi một nội dung trong một khoảng ngắn PHẢI được gắn nhãn
  "đồng loạt" và không cộng vào số nguồn. Ngưỡng nằm trong cấu hình và được công khai. Nhãn KHÔNG ĐƯỢC chặn số, bỏ tin
  hay hạ mức (AC-F10-14).
- **FR-013**: Từ GĐ1, bằng chứng vùng ngập PHẢI đến từ lớp quan trắc lưu sẵn và ghi nguồn cấp, thời điểm ảnh, câu ghi
  công. Bằng chứng chỉ được tính đủ khi bán kính bất định của vị trí không quá 100 m. Ngoài vùng phủ của lớp, hệ thống không sinh
  bằng chứng nào, kể cả bằng chứng phủ định (AC-F10-01, AC-F10-16).
- **FR-014**: Từ GĐ1, hệ thống PHẢI sinh bằng chứng mưa từ bản lưu lượng mưa 6 giờ theo xã khi lượng mưa vượt ngưỡng
  cấu hình. Bằng chứng ghi nguồn là bản lưu và thời điểm lưu (AC-F10-15).
- **FR-015**: Khi vị trí sự vụ đổi (người ghim, hoặc gộp tin có vị trí tốt hơn), bằng chứng vùng ngập PHẢI được dựng
  lại theo vị trí mới. Bằng chứng cũ được đánh dấu là đã thay, không bị xóa (AC-F10-21).
- **FR-016**: Từ GĐ1, mỗi bước của thang xác minh PHẢI để lại một mục trong sổ. Lệnh ghi gọi lại có bốn câu cố định.
  Với ca có luật tính mạng, đề xuất điều động KHÔNG ĐƯỢC chờ xác minh xong (AC-F10-17, AC-F10-18).
- **FR-017**: Số liên lạc từng có kết quả "sai thông tin" trong đợt PHẢI được gắn cờ "số từng báo sai", và chỉ người
  duyệt thấy cờ này. Hệ thống KHÔNG ĐƯỢC chặn số, bỏ tin, hạ mức hay tự bác bỏ vì cờ (AC-F10-19).
- **FR-018**: Hệ thống PHẢI cung cấp danh sách cần gọi lại gồm các sự vụ mở chưa xác minh. Danh sách sắp theo mức, rồi
  theo C tăng dần, rồi theo thời gian chờ giảm dần. Hàng đợi sự vụ chính không đổi thứ tự (AC-F10-20).
- **FR-019**: Hệ thống KHÔNG ĐƯỢC dùng máy dò nội dung do AI tạo làm bằng chứng hay làm thành phần của C.
- **FR-020**: Sổ bằng chứng và C PHẢI được tính tất định, không gọi mạng, và cho cùng kết quả ở ba chế độ vận hành
  (AC-F10-06).
- **FR-021**: Từ GĐ1, F10 PHẢI định nghĩa trường nhãn "người quan sát gốc" và "loại nguồn" cho các kịch bản giữ riêng,
  để bộ chấm đo được cách đếm nguồn (AC-F10-12).

### Thực thể chính (Key Entities)

- **Bằng chứng (`EvidenceItem`)**: một mục trong sổ. Mục có loại (tin báo, vùng ngập, mưa, gọi lại, nhất quán nội tại,
  ảnh, đội hiện trường, mâu thuẫn; GĐ1 thêm người tại chỗ), mô tả, nguồn, thời điểm, kết quả gọi lại (chỉ loại gọi lại)
  và trọng số đóng góp vào C.
- **Sự vụ đã kiểm chứng (`Incident`)**: giữ sổ bằng chứng, số nguồn độc lập và C. Từ GĐ0 có thêm nhãn xác minh, tính
  từ sổ.
- **Tin đã trích (`ExtractedRequest`)**: cấp các cờ "chia sẻ lại", "đã an toàn", "mất liên lạc", loại người báo, khóa
  liên lạc đã che và thời điểm nhận.
- **Nhãn xác minh**: một trong bốn giá trị ở FR-005, tính từ các bằng chứng gọi lại.
- **Phân loại nguồn (GĐ1)**: mỗi tin là nguồn trực tiếp, nguồn gián tiếp hoặc không tính, kèm lý do (chia sẻ lại, trùng
  chữ, đồng loạt, số từng báo sai).
- **Lớp ngập lưu sẵn**: tập vùng ngập. Mỗi vùng có mã, loại nguồn (tổng hợp hay quan trắc), nguồn cấp, cấp độ sâu và
  thời điểm ảnh. Cả lớp có một vùng phủ.
- **Bản lưu lượng mưa (GĐ1)**: lượng mưa theo xã và theo khoảng 6 giờ, có thời điểm lưu và nguồn cấp.

## Hợp đồng dữ liệu vào/ra

| Hướng | Hợp đồng | Trường dùng tới | Validator ngữ nghĩa cần có |
|---|---|---|---|
| Vào | `ExtractedRequest` | report_id, channel, received_at, sender_kind, reporter_is_victim, is_reshare, says_already_safe, contact_ref (chỉ khóa đã che), location | Đã có ở F07: có ít nhất một nguy hiểm; nạn nhân không thể vừa mắc kẹt vừa đã an toàn |
| Vào | `Location` | lat, lon, resolution, commune_code | Đã có ở F01, F08: tọa độ trong khung lãnh thổ; vị trí cấp tọa độ phải có tọa độ |
| Vào | `CallbackResult` | xac_nhan, da_an_toan, chua_lien_lac_duoc, sai_thong_tin | Đã có |
| Ra | `EvidenceItem` | evidence_id, type, detail, source, at, callback_result, weight | Đã có: chỉ loại gọi lại mới có kết quả gọi lại và loại này bắt buộc có. Thêm ở GĐ0: trọng số bằng 0 khi nguồn là lớp tổng hợp |
| Ra | `EvidenceType` | thêm giá trị người tại chỗ (GĐ1) | Bảng liệt kê ở lược đồ lưu trữ khớp với giá trị trong mã (GĐ1, cần chủ F01 duyệt) |
| Ra | `Incident` | evidence, independent_sources, credibility | C trong [0; 1]; số nguồn độc lập ≥ 0 |
| Ra | `VerificationStatus` (mới) | chua_xac_minh, da_xac_minh, goi_lai_bao_sai, da_an_toan | Tính từ bằng chứng gọi lại, không ai đặt tay được |
| Ra | `SourceTally` (mới), GĐ1 | số nguồn trực tiếp, số nguồn gián tiếp, danh sách tin không tính kèm lý do | Tổng nguồn bằng số khóa người quan sát khác nhau; tin chia sẻ lại không bao giờ được tính |
| Ra | `SourceFlag` (mới), GĐ1 | loại cờ (đồng loạt, số từng báo sai), các tin liên quan, thời điểm | Cờ không mang trường mức hay trạng thái |
| Ra | `CallbackAnswers` (mới), GĐ1 | ai, ở đâu, mấy người, nguy hiểm gì | Bắt buộc khi kết quả là xác nhận hoặc sai thông tin; số người từ 1 đến 500 |
| Ra | `DecisionLogEntry` | bản ghi gọi lại; bản ghi xếp mức có các thành phần của C; GĐ1 thêm bản ghi cờ nguồn và thay bằng chứng | Không chứa số điện thoại thô (F02) |

## Trạng thái nghiệp vụ chạm tới

F10 không thêm chuyển trạng thái nào, và nhãn xác minh không phải trạng thái xử lý. Các lần chuyển dưới đây đã có
sẵn; F10 dựa vào chúng.

| Từ | Sang | Tác nhân được phép | Ghi chú |
|---|---|---|---|
| `CLUSTERED` | `UNCONFIRMED` | hệ thống | sau khi dựng sổ bằng chứng |
| `UNCONFIRMED` | `CONFIRMED` | người ghi gọi lại "còn nguy hiểm" | I2; chỉ chạy khi gọi lại đến trước bước xếp mức (AC-F10-03) |
| `CONFIRMED` | `TRIAGED` | hệ thống | bước xếp mức chạy ngay sau |
| `TRIAGED` | `REVIEW` | người ghi gọi lại "sai thông tin" | thuộc F13; F10 chỉ đổi nhãn xác minh và C |
| `STALE` | `TRIAGED` | người ghi gọi lại "còn nguy hiểm" | thuộc F13 |

## Bất biến liên quan

| Mã | Tính năng giữ bất biến thế nào | Kịch bản chứng minh |
|---|---|---|
| I2 | Chỉ gọi lại "còn nguy hiểm" do người ghi mới xác minh sự vụ; C, người tại chỗ hay đội đều không thay được | AC-F10-02, AC-F10-03, AC-F10-18 |
| AG2 | C do công thức tất định tính, không qua mô hình ngôn ngữ; C không quyết mức của ca có luật tính mạng | AC-F10-07, AC-F10-04 |
| I3 | Ca tính mạng không bao giờ bị hạ hay loại vì C thấp, vì gọi không được, vì cờ nguồn hay vì bằng chứng vùng ngập bị thay | AC-F10-04, AC-F10-07, AC-F10-10, AC-F10-14, AC-F10-21 |
| I6 | Cờ "số từng báo sai" không làm hệ thống tự bác bỏ sự vụ | AC-F10-19 |
| I7 | Mỗi lần gọi lại, mỗi chuyển trạng thái, mỗi cờ có đúng một bản ghi | AC-F10-03, AC-F10-09 |
| AG7 | Sổ bằng chứng chạy không cần mạng; dữ liệu ngập và mưa là bản lưu có ghi thời điểm | AC-F10-01, AC-F10-15 |
| AG8 | Lớp minh họa được ghi rõ là tổng hợp và không cộng điểm | AC-F10-05, AC-F10-06 |
| AG6 | Câu trả lời gọi lại được che số điện thoại trước khi ghi nhật ký; khóa nguồn chỉ dùng khóa liên lạc đã che | AC-F10-17 |

## Vai trò của LLM

- **LLM làm**: không bước nào của F10 gọi mô hình ngôn ngữ. F10 chỉ đọc các cờ "chia sẻ lại", "đã an toàn", "mất liên
  lạc" và loại người báo trong tin đã trích (F07). Các cờ này do mô hình điền sau khi qua schema và validator, hoặc do
  bộ quy tắc điền.
- **LLM không làm**: không tính C, không đếm nguồn, không gắn nhãn "đồng loạt" hay "số từng báo sai", không đặt nhãn xác
  minh, không đóng vai máy dò nội dung do AI tạo.
- **Khi LLM hỏng hoặc vắng**: F10 chạy như cũ trên cờ của bộ quy tắc (nhãn nguồn `rules`). C và sổ bằng chứng không
  phụ thuộc việc có hay không có mô hình.

## Hành động có hậu quả và người phê duyệt

F10 không gửi tin ra ngoài, không chặn số, không giao đội. Các hành động dưới đây chỉ đổi thông tin bên trong hệ thống.

| Hành động | Vai trò phê duyệt | Điểm dừng chờ duyệt | Mã luật chính sách | Bản ghi nhật ký |
|---|---|---|---|---|
| Đánh dấu sự vụ đã xác minh bằng gọi lại | `truc_xa` hoặc `chi_huy`; người ghi kết quả chính là người quyết | không có điểm dừng riêng, vì đây là lệnh của người | không có luật riêng; chặn ở hàm chuyển trạng thái (I2) | bản ghi gọi lại; thêm bản ghi chuyển `UNCONFIRMED → CONFIRMED` nếu có |
| Ghi "sai thông tin", khiến sự vụ vào hàng chờ duyệt | người ghi là `truc_xa` hoặc `chi_huy`; người duyệt bác bỏ cuối cùng (F13) | hàng chờ duyệt của F13 | POL-005 (hệ thống không tự bác bỏ) | bản ghi gọi lại; bản ghi chuyển `TRIAGED → REVIEW` |
| Gắn cờ "đồng loạt" hoặc "số từng báo sai" (GĐ1) | không cần duyệt, vì cờ chỉ hiện cho người duyệt và không đổi mức hay trạng thái | — | POL-005 | một bản ghi cho mỗi cờ |
| Ghi xác nhận của người tại chỗ (GĐ1) | `truc_xa` hoặc `chi_huy` | lệnh của người | không có luật riêng | một bản ghi xác nhận tại chỗ |

## Hành vi theo chế độ vận hành

| Chế độ | Hành vi | Nhãn hiển thị |
|---|---|---|
| ONLINE | Giống OFFLINE: sổ bằng chứng và C được tính trên máy từ dữ liệu lưu sẵn; không tải dữ liệu ngập hay mưa trực tiếp khi đang vận hành. Vị trí ứng viên trực tuyến (đang làm ở nhánh tích hợp địa chỉ trực tuyến) chỉ đổi vị trí sự vụ khi cán bộ chọn; khi đó bằng chứng vùng ngập được dựng lại (GĐ1) | bằng chứng ghi "bản lưu" kèm thời điểm; nhãn chế độ do F19 |
| DEGRADED | Như ONLINE. Nếu mô hình ngôn ngữ chậm, cờ "chia sẻ lại" lấy từ bộ quy tắc; C không đổi cách tính | như trên; nhãn nguồn của tin là `rules` hoặc `cached` |
| OFFLINE | Chạy đủ; đây là chế độ của demo 12/12. Lớp ngập, bản lưu mưa (GĐ1) và công thức đều nằm trên máy | như trên |

## Dữ liệu cá nhân

| Trường | Là dữ liệu cá nhân? | Nơi lưu | Ai được xem | Có đi ra ngoài hệ thống? |
|---|---|---|---|---|
| Khóa liên lạc dùng để đếm nguồn | Có (bí danh, trỏ tới kho dữ liệu cá nhân) | tin đã trích; số thật nằm trong kho dữ liệu cá nhân | hệ thống; số thật chỉ bàn trực và đội được giao xem được | Không |
| Khóa người quan sát gốc (GĐ1) | Có (bí danh, tạo từ khóa liên lạc và dấu vân tay văn bản) | phân loại nguồn của sự vụ | hệ thống; người duyệt thấy loại nguồn, không thấy khóa | Không |
| Ghi chú gọi lại và bốn câu trả lời | Có thể (tên, tình trạng sức khỏe) | sổ bằng chứng; nhật ký chỉ giữ bản đã che (F02) | bàn trực, người chỉ huy, đội được giao | Không |
| Cờ "số từng báo sai" (GĐ1) | Có (hồ sơ hành vi của một số liên lạc) | cờ nguồn của sự vụ, chỉ trong đợt; xóa cùng dữ liệu đợt | người duyệt (`truc_xa`, `chi_huy`) | Không |
| Tọa độ sự vụ dùng để xét vùng ngập | Có, nhạy cảm (vị trí của người) | sự vụ | bàn trực, đội được giao | Không; phép xét điểm trong vùng chạy trên máy |
| Lớp ngập, lượng mưa lưu sẵn | Không | dữ liệu tham chiếu trên máy | mọi người dùng | Không |

## Tiêu chí thành công (Success Criteria) *(bắt buộc)*

### Kết quả đo được (Measurable Outcomes)

- **SC-001**: Trên S1 phát lại bằng bộ quy tắc, số sự vụ được cộng điểm tin cậy nhờ lớp ngập tổng hợp bằng 0 [Mục
  tiêu]. Trước khi sửa, 44/59 sự vụ có bằng chứng vùng ngập từ lớp này [Đã đo: phát lại S1 trong phiên đối chiếu độc
  lập ngày 10/12/2026; S1 là tập phát triển, nhãn chưa rà].
- **SC-002**: 100% sự vụ có luật tính mạng giữ mức P1 với mọi giá trị C trong tập kiểm thử, và không sự vụ nào bị loại
  khỏi hàng đợi vì C [Mục tiêu].
- **SC-003**: 100% sự vụ đang mở chưa có gọi lại xác nhận hiện nhãn "chưa xác minh" trên hàng đợi và chi tiết, và 100%
  sự vụ đã gọi lại xác nhận hiện "đã xác minh bằng gọi lại" [Mục tiêu].
- **SC-004**: Trên kịch bản giữ riêng S2 có tin sai có chủ đích, số ca thật bị hạ mức hay bị loại vì độ tin cậy thấp
  bằng 0 [Mục tiêu] (đo cùng F11, F24).
- **SC-005**: Trên S2, số nguồn độc lập hệ thống đếm khớp nhãn người quan sát gốc ở ít nhất 90% sự vụ [Mục tiêu].
- **SC-006**: Trên S2, ít nhất 90% nhóm tin "đồng loạt" có chủ đích được gắn nhãn, và không quá 2% tin trực tiếp thật
  bị gắn nhầm "đồng loạt" [Mục tiêu].
- **SC-007**: Cùng một lượt phát S1 cho cùng C ở mọi sự vụ khi chạy ở ONLINE, DEGRADED và OFFLINE (sai khác 0) [Mục
  tiêu].

## Phụ thuộc

- F09 — Gộp trùng và gộp cụm (bắt buộc): F10 dựng sổ cho sự vụ đã gộp và dùng thuộc tính của từng tin mà F09 giữ
  nguyên. Dòng đếm nguồn độc lập hiện nằm trong hàm hợp nhất của bộ gộp; F10 thay dòng đó bằng hàm của mình. Spec F09
  đã ghi rõ F09 không sửa dòng này.
- F01 — Lõi miền: hợp đồng `EvidenceItem`, `Incident`, máy trạng thái và I2. Giá trị loại bằng chứng mới ở GĐ1 cần chủ
  F01 duyệt.
- F02 — Nhật ký quyết định: bản ghi gọi lại, bản ghi xếp mức có thành phần C; che chữ tự do (ghi chú gọi lại) trước khi
  ghi.
- F03 — Bộ điều phối tất định (spec chính ở PR #7): bước dựng sổ nằm trong nút gộp của luồng tiếp nhận.
- F06 — Chuẩn hóa văn bản: dấu vân tay văn bản để nhận tin trùng chữ và tin đồng loạt (GĐ1).
- F07 — Trích xuất có kiểu: các cờ chia sẻ lại, đã an toàn, mất liên lạc, và loại người báo.
- F08 — Chuẩn hóa vị trí: tọa độ và cấp vị trí dùng để xét vùng ngập.
- F11 — Xếp ưu tiên: dùng C và bằng chứng vùng ngập; giữ sàn P1 bất kể C; chạy lại thanh an toàn S1 khi có lớp ngập
  thật. Mỗi lần ghi gọi lại hay ghim vị trí đều xếp lại sự vụ. Vế "mức P1 không tự hạ" ở AC-F10-10 và AC-F10-21 vì
  vậy dựa vào bản sửa lỗi an toàn GĐ0 "xếp lại tự hạ P1" (F01 viết hàm giữ sàn, F11 kiểm ở kịch bản số 6 của spec F11). F10 không sửa
  lại lỗi đó.
- F12 — Bàn trực xã: hiện nhãn xác minh, sổ bằng chứng, và nhãn nguồn của lớp ngập trên bản đồ.
- F13 — Duyệt, sửa và ghi đè: lệnh ghi gọi lại, hàng chờ duyệt khi "sai thông tin", đóng sự vụ khi "đã an toàn".
- F15 — Thẻ nhiệm vụ (spec chính ở PR #8): đội báo về từ hiện trường, dấu "đã kiểm tra" từng nhà (GĐ1).
- F18 — Lá chắn chính sách: POL-005 cấm hệ thống tự loại sự vụ.
- F04, F24 — Trình phát lại và bộ khung đánh giá: S1 làm thanh hồi quy; S2 có tin sai có chủ đích và trường nhãn người
  quan sát gốc (GĐ1).
- F21 — Đầu vào hình ảnh (GĐ1): dùng sổ bằng chứng cho ảnh, không dùng máy dò nội dung do AI tạo.
- F26 — Xác thực và phân quyền (spec chính ở PR #11): chỉ `truc_xa` và `chi_huy` được ghi gọi lại và xác nhận tại chỗ.
- F05, F16 (chủ Tiến, đang làm): kênh tin và phản hồi người dân; F10 không phụ thuộc trực tiếp, chỉ dùng tin đã trích.
- Spec do người khác giữ (chỉ tham chiếu, không đặc tả lại ở đây; theo #2): F03 — PR #7 (nhánh `spec/F03-supervisor-graph`); F15 — PR #8 (nhánh `spec/F15-team-task-cards`); F19 — PR #10 (nhánh `spec/F19-operating-modes`); F26 — PR #11 (nhánh `spec/F26-auth-rbac`); F05, F16 — spec do Tiến làm, chưa có trên GitHub.

## Ngoài phạm vi

- Thêm chuyển trạng thái mới vào máy trạng thái, ví dụ từ đã xếp mức sang đã xác minh: thuộc F01, chờ trưởng nhóm
  quyết.
- Sửa luật tính mạng dùng bằng chứng vùng ngập để xét "đang ở trong vùng nước": thuộc F11. F10 chỉ đổi trọng số trong
  C.
- Vẽ lớp ngập và chú giải nguồn trên bản đồ: thuộc F12. F10 cung cấp loại nguồn của từng vùng.
- Chuyển tin đồn diện rộng cho cán bộ thông tin xã, và chuyển nhu cầu đến đúng cơ quan (issue #13 mục 6.5): chưa có
  spec.
- Sổ trạng thái hộ, hàng rà soát, và đối chiếu mâu thuẫn với sổ hộ ở bước máy tự kiểm (issue #13 mục 6.1, đang chờ
  quyết). Nếu nhóm chốt, F10 thêm bằng chứng mâu thuẫn "sổ hộ ghi đã sơ tán" theo cùng nguyên tắc "hỏi lại ngay, không
  bác tin". Khai khống để nhận cứu trợ (đối chiếu sổ hộ, tổ trưởng xác nhận) cũng chờ quyết định này; đây là việc của
  nhu cầu cứu trợ, không phải ca cứu người.
- Nhận diện tin nhắc mốc thời gian cũ: cần F07 trích thêm mốc thời gian. Khi F07 có trường này, F10 sẽ ghi thành bằng
  chứng mâu thuẫn.
- Ảnh vệ tinh trực tiếp, cảm biến, trạm đo mực nước trực tiếp (GĐ2+).
- Máy dò nội dung do AI tạo (không làm ở giai đoạn nào).
- Che chữ tự do trước khi ghi nhật ký: thuộc F02. F10 chỉ kiểm lại với ghi chú gọi lại.
- Dấu "đã kiểm tra" từng nhà trên thẻ nhiệm vụ: thuộc F15.
- Gợi ý địa chỉ và vị trí ứng viên trực tuyến: đang làm ở nhánh tích hợp địa chỉ trực tuyến (tên nhánh ghi ở plan.md).
  F10 không làm lại.

## Giả định (Assumptions)

- Bước xếp mức tiếp tục chạy ngay sau bước gộp, nên hầu hết lần gọi lại đến khi sự vụ đã xếp mức. Nhãn xác minh là cách
  hiển thị chính; trạng thái `CONFIRMED` chỉ xuất hiện khi gọi lại đến trước.
- Trọng số của C là trọng số minh họa, đặt tay và công khai. Trọng số không được hiệu chỉnh trên S1, vì S1 là tập phát
  triển. Nếu GĐ1 đổi trọng số thì phải ghi lý do và chạy lại thanh an toàn.
- Sản phẩm EMSR848 có vùng quan sát Tuy Hòa phủ vùng S1 (Hòa Thịnh, Tuy Hòa, Hòa Hiệp), theo siêu dữ liệu đọc ngày
  10/12/2026. Dữ liệu chưa được tải. Vai A cần xác nhận điều khoản dùng và câu ghi công trước khi đưa dữ liệu vào repo.
- Dữ liệu mưa lưu sẵn cho cửa sổ 19–21/11/2025 lấy được từ một nguồn dữ liệu thời tiết mở có giấy phép ghi công. Nguồn
  cụ thể ghi ở research.md.
- Trường nhãn "người quan sát gốc" được thêm vào S2–S4 khi F04 sinh kịch bản. Định nghĩa trường thuộc F10.
- Các câu hỏi chờ trưởng nhóm, mỗi câu có mặc định để không chặn GĐ0:
  1. Có thêm đường chuyển từ đã xếp mức sang đã xác minh không? Mặc định: không thêm; dùng nhãn xác minh.
  2. Khi chỉ có người thân báo, thành phần nguồn độc lập có bị giới hạn ở mức hai nguồn không? Mặc định: có.
  3. Ngưỡng "đồng loạt" là bao nhiêu? Mặc định: từ 3 số mới, cùng dấu vân tay, trong 10 phút.
  4. Có giữ bằng chứng vùng ngập tổng hợp trong luật tính mạng ở demo GĐ0 không? Mặc định: giữ, và người thuyết trình
     nói rõ lớp là tổng hợp.
  5. Cờ "số từng báo sai" được lưu bao lâu? Mặc định: chỉ trong đợt; Vai A rà căn cứ xử lý.
  6. Dùng sản phẩm EMSR848 nào? Mặc định: chỉ sản phẩm phân định ngập từ ảnh radar vệ tinh mở ngày 20/11/2025.
  7. Dữ liệu khách quan có được cộng vào số nguồn độc lập ngoài thành phần khớp hiểm họa không? Mặc định: không cộng
     hai lần; tính qua thành phần khớp hiểm họa (Clarifications).

## Hiện trạng (đối chiếu mã ngày 23/12/2026, commit 6815f6e)

**Chạy quickstart bước 1, 2, 4 ngày 24/12/2026 ở commit `9937839b`** (Claude, Minh chưa rà), chế độ OFFLINE: bộ backend đầy đủ 4508 đạt, 29 bỏ qua, 11 xfail [Đã đo: 24/12/2026]; phát lại S1 ở `research.md` R-07; trên máy chủ thật, ca pin yếu có vùng ngập minh họa trọng số 0, gọi lại "còn nguy hiểm" tăng C từ 0,65 lên 0,95 (ca này có nhiều nguồn), "chưa liên lạc được" giữ nguyên. **Chưa đạt trên màn hình**: hàng đợi và thẻ chi tiết không có chip nhãn xác minh (T011 còn mở). Bước 4.5 (rút cáp) không làm. S1 là tập phát triển, nhãn chưa rà.

Chỉ các dòng ghi "cập nhật 22/12", "23/12" được đối chiếu lại gần đây; các dòng khác giữ kết quả của lần 10/12/2026, `f79e2cc`.

Đối chiếu bằng cách đọc mã và kiểm thử ở commit trên. Máy thiếu bộ nhớ nên chưa chạy lại bộ kiểm thử. Các số "đã đo"
lấy từ phiên đối chiếu độc lập ngày 10/12/2026.

| AC-ID | Trạng thái | Bằng chứng (tệp:dòng, tên kiểm thử) | Việc còn lại |
|---|---|---|---|
| AC-F10-01 | Một phần | `backend/tests/test_evidence.py::test_observed_flood_layer_evidence_names_cached_source` (lớp quan trắc dựng: ghi bản lưu, nguồn cấp, giờ ảnh); `backend/tests/test_center_flow.py::test_full_rescue_flow` (đối chiếu 24/12, Claude, Minh chưa rà). `data/reference/flood_zones.geojson` vẫn chỉ có đa giác tổng hợp, chưa có bản lưu EMSR848 | T030: tạo bản lưu EMSR848 |
| AC-F10-02 | Đạt | `backend/src/cuunan/domain/state_machine.py:66-68` chỉ đọc bằng chứng gọi lại thành công (`backend/src/cuunan/domain/models.py:218-223`), không đọc C; `backend/tests/test_state_machine.py::test_i2_confirmed_requires_successful_callback` | — |
| AC-F10-03 | Đạt | `backend/tests/test_center_flow.py::test_callback_before_triage_confirms` (cập nhật 23/12, Claude, Minh chưa rà) | — |
| AC-F10-04 | Đạt | `backend/tests/test_api.py::test_queue_marks_unverified_life_case` (cập nhật 23/12, Claude, Minh chưa rà); trên màn hình: ca "ca P1 chua xac minh" `web/e2e/evidence.spec.ts` (02/01/2027, Claude, Minh chưa rà) | — |
| AC-F10-05 | Đạt | `backend/tests/test_evidence.py::test_synthetic_flood_zone_labelled_and_not_counted`; `backend/tests/test_replay.py::test_s1_no_credit_from_synthetic_flood_layer` | T004, T005, T006 (22/12/2026) |
| AC-F10-06 | Đạt | `backend/tests/test_replay.py::test_s1_no_credit_from_synthetic_flood_layer`, `::test_s1_synthetic_flood_layer_never_lowers_a_level_and_only_raises_to_p1`; số đo trước và sau ở `research.md` R-07 [Đã đo: 22/12/2026] | T001, T005 |
| AC-F10-07 | Đạt | `backend/tests/test_triage.py::test_life_case_stays_p1_for_any_credibility` (cập nhật 23/12, Claude, Minh chưa rà) | — |
| AC-F10-08 | Đạt | `backend/tests/test_evidence.py::test_verification_status_uses_latest_informative_callback`; `backend/tests/test_api.py::test_verification_mark_after_confirmed_callback` (cập nhật 23/12, Claude, Minh chưa rà); trên màn hình: ca "ca P1 chua xac minh" `web/e2e/evidence.spec.ts` (02/01/2027, Claude, Minh chưa rà) | — |
| AC-F10-09 | Đạt | `backend/tests/test_center_flow.py::test_callback_on_triaged_marks_verified_without_transition` (cập nhật 23/12, Claude, Minh chưa rà); trên màn hình: ca "ca P1 chua xac minh" `web/e2e/evidence.spec.ts` (02/01/2027, Claude, Minh chưa rà) | — |
| AC-F10-10 | Đạt | `backend/tests/test_evidence.py::test_unreachable_after_confirmed_keeps_credibility` | T015, T017 (22/12/2026) |
| AC-F10-11 | Đạt | `backend/tests/test_evidence.py::test_reshare_not_counted_as_independent_source` | T019, T020 (22/12/2026) |
| AC-F10-12 | Đạt | `backend/tests/test_sources.py::test_relatives_only_capped_at_two_sources` | — |
| AC-F10-13 | Đạt | `backend/tests/test_sources.py::test_identical_text_counts_once`; `backend/tests/test_sources.py::test_detail_says_why_a_message_did_not_add_a_source` (lý do nằm ở `source_tally.excluded` của chi tiết sự vụ; tin dưới 6 từ, không tính nhãn hệ thống và số điện thoại, không so trùng chữ) | — |
| AC-F10-14 | Đạt | `backend/tests/test_sources.py::test_burst_from_new_numbers_labelled_dong_loat` (cập nhật 24/12, Claude, Minh chưa rà) | Nhãn trên bàn trực (Vai D) |
| AC-F10-15 | Đạt | `backend/tests/test_evidence.py::test_cached_rain_evidence`; `backend/tests/test_evidence.py::test_center_keeps_rain_evidence_right_through_intake_and_pin` (dữ liệu dựng); `backend/tests/test_cache_rainfall.py`; `backend/tests/test_observed_flood_layer.py` (mưa thật của S1, Open-Meteo; 31/12/2026, Claude, Minh chưa rà) | Kịch bản khác S1 chưa có bảng mưa |
| AC-F10-16 | Đạt | `backend/tests/test_evidence.py::test_outside_layer_coverage_no_flood_evidence` ; `backend/tests/test_observed_flood_layer.py::test_households_outside_the_image_wait_at_the_end_of_the_review_queue`; chi tiết sự vụ ghi "Không có ảnh vệ tinh ở vị trí này" (`flood_note`) (điểm ngoài vùng phủ không có bằng chứng vùng ngập, cũng không có bằng chứng phủ định; đối chiếu 24/12, Claude, Minh chưa rà) | — |
| AC-F10-17 | Đạt | `backend/tests/test_api.py::test_callback_with_four_questions` (cập nhật 23/12, Claude, Minh chưa rà); trên màn hình: ca "ca P1 chua xac minh" `web/e2e/evidence.spec.ts` (02/01/2027, Claude, Minh chưa rà) | — |
| AC-F10-18 | Đạt | `backend/tests/test_evidence.py::test_on_site_confirmation_counts_direct_not_confirmed`; `backend/tests/test_evidence.py::test_team_report_counts_as_direct_source_not_confirmation`; `backend/tests/test_evidence.py::test_the_team_button_safe_is_a_field_report` (đội bấm "Đã đưa ra an toàn"); `backend/tests/test_evidence.py::test_one_team_is_one_source_whoever_writes_it_down` (cập nhật 24/12, Claude, Minh chưa rà) | Màn hình: chưa có lựa chọn "đội cứu hộ" (Vai D) |
| AC-F10-19 | Một phần | `backend/tests/test_center_flow.py::test_number_with_false_history_flagged_not_blocked` (cập nhật 24/12, Claude, Minh chưa rà) | T045: nhãn trên bàn trực (Vai D); cờ tắt mặc định tới khi Vai A rà căn cứ (research.md R-09) |
| AC-F10-20 | Đạt | `backend/tests/test_api.py::test_callback_queue_order` (cập nhật 23/12, Claude, Minh chưa rà); trên màn hình: ca "danh sach can goi lai" `web/e2e/evidence.spec.ts` (02/01/2027, Claude, Minh chưa rà) | — |
| AC-F10-21 | Đạt | `backend/tests/test_center_flow.py::test_pin_location_refreshes_flood_evidence` (ghim ra ngoài vùng ngập: bằng chứng cũ "đã thay bởi vị trí ghim", trọng số 0, C giảm, P1 giữ), `backend/tests/test_center_flow.py::test_pin_into_flood_zone_adds_evidence` (thiếu vị trí, ghim vào vùng ngập: có bằng chứng mới) (đối chiếu 19/12/2026, Claude, Minh chưa rà) | — |
| AC-F10-22 | Đạt | `backend/tests/test_sources.py::test_a_copy_with_a_few_words_changed_adds_no_source`; `backend/tests/test_sources.py::test_another_witness_still_counts`; `backend/tests/test_sources.py::test_neighbours_describing_the_same_flood_are_not_copies` (01/01/2027, Claude, Minh chưa rà) | Chưa đo trên S2 (SC-005, SC-006) |

Ghi chú đối chiếu (có trích đường dẫn và tên mã):

- Tổng: 1 Đạt, 8 Một phần, 12 Chưa.
- AC-F10-02 được chấm Đạt vì hai lý do. Kiểm thử `test_i2_confirmed_requires_successful_callback` chứng minh lần chuyển
  sang `CONFIRMED` bị từ chối khi chưa có gọi lại thành công. Còn hàm kiểm I2 (`backend/src/cuunan/domain/state_machine.py:66-68`)
  không đọc C, nên giá trị C = 0,95 không đổi được kết quả. Kiểm thử không đặt C = 0,95 tường minh.
- AC-F10-06: phiên đối chiếu ngày 10/12 phát lại S1 và thấy 44/59 sự vụ có bằng chứng `vung_ngap` từ lớp tổng hợp. Lớp
  này có 10 đa giác, mỗi đa giác 13 đỉnh, thuộc tính `source` là `synthetic` (`data/reference/flood_zones.geojson`;
  datasheet S1 mục 8). Bằng chứng này cộng 0,20 vào C (`backend/src/cuunan/fusion/evidence.py:85`). Nó còn làm luật
  tính mạng "trong vùng nước" kích hoạt (`backend/src/cuunan/triage/scoring.py:58-66`); phần đó thuộc F11. Bỏ 0,20 có
  thể đẩy sự vụ có bằng chứng mâu thuẫn xuống dưới ngưỡng 0,25 của nhánh từ chối (`backend/src/cuunan/triage/scoring.py:230`).
  Khi đó sự vụ chuyển cho người duyệt, và AC-F10-06 yêu cầu liệt kê các ca này.
- AC-F10-08: `Incident.has_successful_callback` (`backend/src/cuunan/domain/models.py:218-223`) trả đúng khi lịch sử có
  bất kỳ lần xác nhận nào, kể cả khi lần sau báo "sai thông tin". Hàm này đủ cho I2 nhưng không dùng được làm nhãn hiển
  thị. `incident_view` (`backend/src/cuunan/service/views.py:10-46`) chưa có trường nhãn xác minh.
- AC-F10-09: phiên đối chiếu tự chạy `record_callback(XAC_NHAN)` và thấy C tăng từ 0,55 lên 0,85 nhưng trạng thái vẫn
  là `TRIAGED`, vì `backend/src/cuunan/service/center.py:546` chỉ chuyển trạng thái khi sự vụ đang ở `UNCONFIRMED`.
- AC-F10-10: `credibility()` lấy kết quả của lần gọi lại cuối cùng (`backend/src/cuunan/fusion/evidence.py:87-91`). Vì
  vậy một lần "chưa liên lạc được" sau khi đã xác nhận làm phần gọi lại rơi từ 1 về 0, và C giảm 0,30.
- AC-F10-11 đến AC-F10-14: số nguồn độc lập được đếm theo khóa liên lạc, hoặc theo mã tin nếu không có khóa, ở
  `backend/src/cuunan/fusion/dedup.py:217`. Tin chia sẻ lại cũng được tính, dù cờ `is_reshare` đã được trích
  (`backend/src/cuunan/domain/models.py:126`) và đã có kiểm thử ở `backend/tests/test_rules_extractor.py::test_contact_lost_and_reshare_flags`.
  `backend/tests/test_dedup.py::test_merge_keeps_best_location_and_union_of_groups` khẳng định hai số là hai nguồn.
  Bằng chứng tin báo không ghi tin nào là chia sẻ lại (`backend/src/cuunan/fusion/evidence.py:25-32`). Sự vụ mới tạo
  từ một tin luôn có số nguồn mặc định là 1 (`backend/src/cuunan/domain/models.py:208`; `new_incident` ở
  `backend/src/cuunan/fusion/dedup.py:224-237` không đặt trường này), kể cả khi tin đó là chia sẻ lại. T020 sửa cả hai chỗ.
- Vế "mức P1 không tự hạ" ở AC-F10-10 và AC-F10-21: `_retriage` thay cả quyết định cũ của hệ thống bằng quyết định
  mới (`backend/src/cuunan/service/center.py:328-342`), nên P1 do hệ thống xếp có thể bị hạ khi luật tính mạng thôi
  kích hoạt. Đây là lỗi an toàn GĐ0 do F01 và F11 sửa (kịch bản số 6 của spec F11); F10 chỉ kiểm lại ở T015 và T028.
- AC-F10-15, AC-F10-18 (đối chiếu 24/12): `mua` do `sync_rain_evidence` sinh, `doi_hien_truong` do `on_site_evidence` sinh,
  đều ở `backend/src/cuunan/fusion/evidence.py`. Báo cáo của đội vào sổ theo hai đường: cán bộ ghi lời đội báo về, hoặc
  đội bấm "Đã đưa ra an toàn". "Đã tới" và "Không tiếp cận được" không sinh bằng chứng, vì đội chưa nói đã thấy ai.
- AC-F10-19, AC-F10-20: chưa có lịch sử theo số liên lạc. Thứ tự hàng đợi chỉ dùng mức và U, không dùng C
  (`backend/src/cuunan/triage/scoring.py:274-279`). Chưa có danh sách cần gọi lại.
- AC-F10-21: `set_location` (`backend/src/cuunan/service/center.py:570-598`) đổi vị trí và xếp lại, nhưng không dựng lại
  bằng chứng vùng ngập. Ngoài ra `evidence_for_report` chỉ thêm bằng chứng vùng ngập khi sự vụ chưa có bằng chứng loại
  này (`backend/src/cuunan/fusion/evidence.py:37`).
- Nguồn của bằng chứng nhất quán nội tại ghi tên một thư viện (`backend/src/cuunan/fusion/evidence.py:55`). T006 đổi
  sang lời nghiệp vụ.
- Ghi chú gọi lại được ghi nguyên văn vào nhật ký (`backend/src/cuunan/service/center.py:535-543`). Việc che thuộc F02;
  T049 của F10 chỉ kiểm lại.
- Kiểm tra quyền: lệnh ghi gọi lại cần danh tính và vai trò (`backend/tests/test_api.py::test_actions_need_identity_and_role`),
  nhưng chưa giới hạn vai trò nào được ghi. Phần này thuộc F26.
- Gợi ý địa chỉ, vị trí ứng viên cho cán bộ chọn và lớp địa lý trực tuyến: đang làm — nhánh feat/goong-geo, chưa vào
  nhánh chung. F10 không làm trùng. Khi nhánh đó cho cán bộ chọn vị trí, AC-F10-21 áp dụng như với ghim tay.
