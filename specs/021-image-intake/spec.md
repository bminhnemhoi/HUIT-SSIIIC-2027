# F21 — Đầu vào hình ảnh

<!--
  Spec của F21 theo mẫu dự án (.specify/templates/overrides/spec-template.md).
  Quy ước: docs/FEATURES.md mục 5. Tự kiểm: python tools/check_specs.py --strict specs/021-image-intake
  Spec không chứa tên công nghệ; công nghệ và đường dẫn mã nằm ở plan.md (trừ mục "Hiện trạng").
-->

**Mã tính năng**: F21
**Mô-đun**: M1 (Cổng Công dân), M2 (Lõi Trí tuệ đa tác tử)
**Giai đoạn**: GĐ1
**Cỡ**: M
**Vai phụ trách**: Vai C (AI/NLP và đánh giá: mô tả ảnh, kiểm ảnh trùng, đo chất lượng); phối hợp Vai B (cổng nhận ảnh, kho ảnh, hàng việc nền, luật chính sách), Vai D (khối ảnh trên bàn trực, ô chọn ảnh trên form), Vai E (bộ ảnh tổng hợp, tập giữ riêng, phát lại), Vai A (dữ liệu cá nhân trong ảnh, giấy phép dữ liệu và mô hình, chốt câu hỏi mở)
**Nhánh spec**: `docs/speckit-specs`
**Chủ spec**: Tiến (theo #2) — bản nháp do Minh chuẩn bị để Tiến dùng hoặc sửa
**Thư mục**: `specs/021-image-intake/`
**Ngày tạo**: 2026-12-10
**Trạng thái**: Nháp
**Đầu vào**: `docs/FEATURES.md` mục 1 (F07 → F21, F10 → F21), mục 2 (dòng F21: GĐ0 "Không", GĐ1 "Mô tả ảnh, cờ cần người xem", GĐ2+ "Ước lượng mực nước"), mục 3 (F21); idea thống nhất ở issue #13 mục 2 (F3), 5, 6.2, 6.3 (pháp lý), 8, 9; hiến pháp `.specify/memory/constitution.md` (nguyên tắc I, II, IV, VI, VII, VIII, IX, XI, XII); `docs/kien-truc/README.md` mục 2 (dòng `extraction/`); ADR-0003, ADR-0006, ADR-0007; báo cáo dự án mục 4.4 (bảng phạm vi, dòng "Ảnh/video"), 5 (bảng tác tử, dòng kiểm chứng), 7.3 (dòng "Ảnh hiện trường"), câu hỏi hội đồng số 5; `data/scenarios/S1-dong-dak-lak-2025-11/datasheet.md` mục 5, 6

## Tóm tắt

Trong lũ, người dân hay gửi kèm ảnh: nước ngập tới đâu, mấy người đang ngồi trên mái, có ghe xuồng gần đó không. Ảnh
giúp cán bộ trực hình dung hiện trường. Nhưng ảnh cũng là đường lan nhanh nhất của tin cũ và tin dựng: ảnh lũ năm trước
được đăng lại, ảnh chụp màn hình từ mạng xã hội, ảnh do AI dựng.

F21 làm các việc sau với mỗi ảnh kèm tin:

- cho một mô hình chạy ngay trên máy của xã đọc ảnh thành một bản quan sát có kiểu: mức nước theo bậc, số người nhìn
  thấy, có người trên mái, có thuyền, dấu hiệu ảnh đăng lại;
- ghi một bằng chứng loại "ảnh" vào sổ bằng chứng của sự vụ (F10);
- so dấu vân tay ảnh để phát hiện ảnh đã thấy trước đó;
- kiểm thời điểm chụp và độ khớp giữa ảnh với lời kể.

Mọi kết quả chỉ là **cờ "cần người xem"**. F21 không đổi mức ưu tiên, không đổi trạng thái xác minh hay trạng thái xử lý,
không loại yêu cầu nào, và không tính ảnh vào điểm tin cậy C hay số nguồn độc lập. Ảnh không bao giờ rời máy của xã.

F21 chỉ có phạm vi GĐ1 (Chung kết 08/01/2027). Ở GĐ0 (Vòng Loại 12/12/2026) hệ thống không xử lý ảnh. Kịch bản S1 chỉ có
hai tệp giữ chỗ không có nội dung: một video ở tin S1-0050 và một ảnh ở tin S1-0062. Bộ đọc kịch bản bỏ qua cả hai. Buổi
demo không được nói là đã có mô tả ảnh (AG8).

Spec này bám các lỗi và giới hạn thấy khi đối chiếu mã ngày 10/12/2026:

- Bước xếp lại mức hiện có thể tự hạ một ca P1 khi có tin mới (lỗi của F11). F21 không gọi xếp lại mức khi có ảnh, nên
  ảnh không thể là đường đi của lỗi này (AC-F21-05).
- Cổng tiếp nhận giữ khóa kho trong suốt lúc gọi mô hình (lỗi đã biết của F03, F07). Mô tả một ảnh trên máy xách tay có
  thể mất cả phút, nên F21 mô tả ảnh ở hàng việc nền và không giữ khóa kho trong lúc đó (AC-F21-13).
- Số nguồn độc lập đang đếm theo số điện thoại (F10). Một ảnh được nhiều số chuyển tiếp không có nghĩa là nhiều người tận
  mắt thấy, nên ảnh trùng không làm tăng số nguồn (AC-F21-09).
- Gộp trùng chỉ được tự gộp khi trùng số **và** cùng hộ hoặc gần nhau (issue #13 mục 6.2, F09). Trùng ảnh không đủ để
  tự gộp hai sự vụ (AC-F21-09).

Giá trị đo được ở GĐ1:

- tỷ lệ ảnh có bản quan sát hợp lệ, hoặc vào hàng "Cần người xem" kèm lý do, trong 60 giây `[Mục tiêu]`;
- độ nhạy phát hiện ảnh đăng lại trên tập ảnh giữ riêng `[Mục tiêu]`;
- số ca có dấu hiệu nguy hiểm tính mạng bị hạ mức hoặc bị loại vì ảnh, phải bằng 0 (issue #13 mục 8).

## Clarifications

### Phiên 2026-12-10

- H: Bằng chứng ảnh có được cộng vào điểm tin cậy C, hay được tính là một nguồn độc lập của sự vụ không? → Đ: Không, cả ở GĐ1. Bằng chứng loại ảnh có trọng số 0 và chỉ để hiển thị. Người gửi ảnh vẫn là người gửi tin, nên không thêm nguồn. Căn cứ: issue #13 mục 6.2 (nguồn độc lập đếm theo người quan sát gốc; độ tin cậy không bao giờ loại một ca tính mạng); spec F10 FR-019 (không dùng máy dò nội dung do AI tạo làm thành phần của C) và trường hợp biên "Ảnh hoặc video nghi bị dựng" của F10; báo cáo dự án câu hỏi hội đồng số 5 (chống ảnh cũ bằng đối chứng; chỉ gọi lại thành công mới "đã xác minh"); công thức C hiện tại không có thành phần ảnh (`backend/src/cuunan/fusion/evidence.py:81-108`). Lý do: ảnh có thể là ảnh cũ hoặc ảnh dựng, nên cộng ảnh vào C sẽ thưởng đúng loại tin sai mà F21 muốn chặn. Ảnh đã được người xem kết luận "đúng hiện trường" có được đóng góp vào C không là việc của trưởng nhóm và chủ F10; mặc định là không.
- H: Ở chế độ ONLINE, có được gửi ảnh tới mô hình đám mây để mô tả tốt hơn không? → Đ: Không. Ảnh chỉ được mô tả bằng mô hình chạy trên máy của xã, ở cả ba chế độ. Căn cứ: AG6 và hiến pháp nguyên tắc VIII; issue #13 mục 6.3 (vị trí là dữ liệu cá nhân nhạy cảm theo Nghị định 356/2025; gửi cho bên thứ ba cần hợp đồng xử lý dữ liệu). Ảnh chứa khuôn mặt, trẻ em, số nhà, biển số, và có thể chứa vị trí trong siêu dữ liệu. Luật chính sách che dữ liệu cá nhân trước khi gọi mô hình đám mây hiện chỉ kiểm chữ (`backend/src/cuunan/policy/rules/pol_003_cloud_pii.py:16-26`), không che được ảnh. Vì vậy F21 không tạo đường gửi ảnh ra ngoài. Luật chính sách cũng được mở rộng để chặn mọi đề nghị gửi ảnh ra mô hình đám mây, thành hai lớp chặn (AC-F21-12).
- H: Danh mục ghi "mực nước ước lượng" cho GĐ1 nhưng lại xếp "Ước lượng mực nước" vào GĐ2+. Ở GĐ1 hệ thống làm tới đâu? → Đ: GĐ1 chỉ ghi mức nước theo bậc mà mô hình nhìn thấy: không thấy nước; dưới đầu gối; ngang hông; ngang ngực trở lên; ngập tới mái; không rõ. Bậc này hiển thị cho người xem và dùng để đối chiếu với lời kể. Nó không đi vào điểm khẩn cấp U, không vào tiêu chí xếp mức và không vào luật tính mạng (AG2). Ước lượng độ sâu bằng số có hiệu chuẩn thuộc GĐ2+ (`docs/DE-AN-SAN-PHAM.md` mục M2, bảng mức năng lực, xếp "ước lượng mực nước từ ảnh làm bằng chứng phụ" vào mức Thí điểm). Căn cứ: `docs/FEATURES.md` mục 2 (dòng F21) và mục 3 (mô tả F21: "chỉ gắn cờ cần người xem").

## Kịch bản người dùng và kiểm thử (User Scenarios & Testing) *(bắt buộc)*

AC-F21-01 … AC-F21-03 là nguyên văn tiêu chí 1–3 của F21 ở `docs/FEATURES.md` mục 3. Ở AC-F21-02, tên kỹ thuật của phép
băm ảnh được thay bằng lời nghiệp vụ "dấu vân tay ảnh". Từ AC-F21-04 trở đi là kịch bản bổ sung, lấy từ mô tả F21 ở mục
3, issue #13 mục 6.2, 6.3, 8 và các lỗi thấy khi đối chiếu mã. Mọi tin và ảnh ví dụ là dữ liệu tổng hợp. Mọi story là
[GĐ1] vì F21 không có phạm vi GĐ0 (`docs/FEATURES.md` mục 2).

### User Story 1 — Ảnh kèm tin thành bằng chứng quan sát [GĐ1] (Ưu tiên story: Cao)

**Vai trò người dùng**: người dân hoặc người thân gửi tin kèm ảnh; cán bộ trực bàn xã (`truc_xa`) xem sổ bằng chứng

Người dân gửi tin kêu cứu kèm một đến ba ảnh. Tin được tiếp nhận và xếp mức từ văn bản như mọi tin khác, không chờ ảnh.
Ngay sau đó, mô hình trên máy đọc từng ảnh thành một bản quan sát có kiểu và một câu mô tả ngắn. Hệ thống ghi vào sổ bằng
chứng một mục loại "ảnh", có nguồn, thời điểm, nhãn `live` hoặc `cached`, và trọng số 0. Nếu ảnh cho thấy dấu hiệu nguy
hiểm tính mạng mà lời kể không nói tới, hệ thống gắn cờ để người xem sớm, nhưng không tự đổi mức.

**Vì sao ưu tiên này**: đây là tiêu chí 1 của danh mục và là lõi của F21. Nếu ảnh làm đổi mức hay trạng thái, một ảnh cũ
có thể kéo đội tới nơi không có người, hoặc tệ hơn, làm hạ một ca P1 (AG4). Câu trả lời cho câu hỏi hội đồng số 5 của báo
cáo dự án ("chống ảnh cũ, deepfake thế nào?") cũng dựa vào nguyên tắc này: ảnh chỉ là bằng chứng, người quyết định.

**Kiểm thử độc lập**: dùng một bộ mô tả ảnh giả trả bản quan sát dựng sẵn, gửi tin kèm ảnh tổng hợp, rồi đọc sổ bằng
chứng, nhật ký, mức và trạng thái của sự vụ trước và sau khi ảnh được xử lý.

**Kịch bản chấp nhận**:

1. **AC-F21-01** (tiêu chí 1 của danh mục) — **Given** ảnh ngập có người trên mái, **When** xử lý, **Then** sinh `EvidenceItem` loại ảnh có các trường quan sát và trạng thái xác minh của sự vụ không đổi.
2. **AC-F21-04** — **Given** tin không dấu, viết tắt, dùng tên huyện cũ "cuu voi nha e o thon 2 Hoa Thinh, Tay Hoa nuoc toi mai roi, 2 me con dang tren mai, e gui hinh" kèm một ảnh tổng hợp nhà ngập có hai người ngồi trên mái, **When** xử lý, **Then** sự vụ được tạo và xếp mức từ văn bản giống hệt cùng tin đó khi không có ảnh (cùng mức, cùng mã luật kích hoạt); bằng chứng ảnh ghi mức nước "ngập tới mái", số người nhìn thấy 2, "có người trên mái", nhãn nguồn `live` hoặc `cached`, trọng số 0; điểm tin cậy C và số nguồn độc lập không đổi vì ảnh.
3. **AC-F21-05** — **Given** sự vụ đang ở mức P1 do hệ thống xếp theo luật tính mạng, **When** một ảnh mới gắn vào sự vụ, kể cả ảnh bị gắn cờ "có thể là ảnh đăng lại", **Then** mức vẫn là P1, nhật ký không có bản ghi xếp mức nào do ảnh sinh ra, và không có chuyển trạng thái nào do ảnh sinh ra. (Lỗi đã biết: bước xếp lại mức hiện có thể tự hạ P1; F11 sửa; F21 không gọi bước đó.)
4. **AC-F21-06** — **Given** mô hình trả bản quan sát sai cấu trúc, hoặc đúng cấu trúc nhưng sai nghĩa (ví dụ "số người nhìn thấy: 0" mà "có người trên mái: có"), **When** xử lý ảnh, **Then** hệ thống thử lại tối đa 2 lần; sau đó ảnh vào hàng "Cần người xem" với lý do "chưa mô tả được ảnh", không bản quan sát sai nào được ghi, và sự vụ vẫn được xử lý theo văn bản (AG1).
5. **AC-F21-07** — **Given** tin "nha toi bi ngap, giup voi" không nêu người mắc kẹt, nhưng ảnh kèm theo cho thấy ba người trên mái và nước ngang ngực, **When** xử lý ảnh, **Then** sự vụ có cờ "ảnh cho thấy dấu hiệu nguy hiểm tính mạng, cần người xem" đứng đầu hàng "Cần người xem"; mức do hệ thống xếp không đổi; chỉ cán bộ trực đổi được mức, qua thao tác duyệt của người (F13), và lần đổi đó có lý do trong nhật ký.

---

### User Story 2 — Phát hiện ảnh đăng lại, ảnh trùng và ảnh không khớp [GĐ1] (Ưu tiên story: Cao)

**Vai trò người dùng**: cán bộ trực bàn xã (`truc_xa`); người chỉ huy (`chi_huy`) xem khi duyệt

Mỗi ảnh có một dấu vân tay ảnh. Dấu vân tay giữ nguyên khi ảnh bị nén lại, đổi cỡ hay cắt nhẹ. Hệ thống so dấu vân tay
với mọi ảnh đã thấy:

- ảnh trùng với ảnh của một sự vụ cũ hơn 24 giờ thì có thể là ảnh đăng lại;
- ảnh trùng với ảnh của sự vụ khác trong vòng 24 giờ thì có thể là cùng một hiện trường được nhiều người chuyển tiếp.

Hệ thống còn đọc thời điểm chụp ghi trong ảnh (nếu có) và đối chiếu bản quan sát với lời kể. Mỗi phát hiện là một cờ có
lý do bằng tiếng Việt. Không cờ nào loại tin, hạ mức hay tự gộp sự vụ.

**Vì sao ưu tiên này**: đây là tiêu chí 2 của danh mục. Lũ 2024–2025 có nhiều ảnh cũ và video dựng được chia sẻ lại; S1
có mẫu hình này ở tin S1-0050 và S1-0062. Đề án chọn đối chứng với ảnh đã thấy thay cho máy dò nội dung AI, vì máy dò cho
kết quả gần mức đoán ngẫu nhiên (báo cáo dự án, câu hỏi hội đồng số 5).

**Kiểm thử độc lập**: nạp sẵn một sự vụ cũ có ảnh, gửi lại ảnh đó (nén lại, cắt nhẹ, chèn chữ) ở các mốc thời gian khác
nhau, rồi kiểm cờ, hàng đợi, trạng thái, số sự vụ và số nguồn độc lập.

**Kịch bản chấp nhận**:

1. **AC-F21-02** (tiêu chí 2 của danh mục) — **Given** ảnh trùng dấu vân tay ảnh với ảnh của một sự vụ cũ hơn 24 giờ, **When** xử lý, **Then** gắn cờ "có thể là ảnh đăng lại, cần người xem" và yêu cầu vẫn ở hàng đợi.
2. **AC-F21-08** — **Given** tin chia sẻ lại "Ảnh này cả nhà ông bà cụ ngồi trên mái nhà kêu cứu, nước mênh mông, ai biết ở đâu không, share giúp cho đội cứu hộ!!!" (mẫu hình tin S1-0062) kèm một ảnh có khung chụp màn hình mạng xã hội, **When** xử lý, **Then** có cờ "có thể là ảnh đăng lại" kèm lý do "ảnh chụp màn hình, có chữ chèn"; sự vụ không vào `REJECTED`, vẫn hiện trong hàng đợi, và giữ mã luật tính mạng nếu luật đã kích hoạt; chỉ con người mới bác bỏ được (I6).
3. **AC-F21-09** — **Given** hai tin từ hai số khác nhau gửi cùng một ảnh (trùng dấu vân tay) trong vòng 30 phút, một tin nói ở thôn 2 Hòa Thịnh, một tin nói ở thôn Mỹ Xuân, **When** xử lý, **Then** hệ thống không tự gộp hai tin thành một sự vụ chỉ vì trùng ảnh, mà hiện liên kết "ảnh trùng với sự vụ …" ở cả hai sự vụ cho cán bộ trực; nếu hai tin đã vào cùng một sự vụ vì lý do khác, ảnh trùng được coi là của cùng một người quan sát gốc, nên số nguồn độc lập không tăng vì ảnh.
4. **AC-F21-10** — **Given** ảnh có thời điểm chụp ghi trong ảnh sớm hơn tin đầu tiên của sự vụ quá 24 giờ (ví dụ chụp tháng 10 năm 2023), **When** xử lý, **Then** có cờ "ảnh chụp trước thời điểm sự vụ, cần người xem"; ảnh không ghi thời điểm chụp thì không có cờ này, và bản quan sát ghi "không rõ thời điểm chụp".
5. **AC-F21-11** — **Given** tin nói "nuoc ngap toi mai roi" nhưng bản quan sát của ảnh kèm theo là "không thấy nước", **When** đối chiếu, **Then** có cờ "ảnh không khớp lời kể, cần người xem"; mức, trạng thái và C không đổi.

---

### User Story 3 — Xử lý ảnh khi mất mạng và không gửi ảnh ra ngoài [GĐ1] (Ưu tiên story: Cao)

**Vai trò người dùng**: cán bộ trực bàn xã (`truc_xa`); người điều khiển demo

Mô tả ảnh chạy được khi máy của xã không có mạng. Ảnh không bao giờ được gửi tới dịch vụ ngoài, kể cả ở chế độ ONLINE.
Ảnh đã mô tả một lần thì lần sau lấy lại từ bản lưu, với nhãn `cached`. Nếu mô hình trên máy không có hoặc quá chậm, tin
vẫn được tiếp nhận và xếp mức từ văn bản, còn ảnh vào hàng "Cần người xem". Trong lúc mô hình chạy, hàng đợi và luồng sự
kiện của bàn trực vẫn phản hồi bình thường.

**Vì sao ưu tiên này**: đây là tiêu chí 3 của danh mục, và là AG6, AG7. Ảnh là loại dữ liệu cá nhân khó che nhất. Một
lần mô hình đọc ảnh trên máy xách tay có thể kéo dài cả phút. Nếu cổng tiếp nhận bị chặn trong lúc đó thì cả bàn trực
đứng hình, đúng lúc tin đổ về nhiều nhất.

**Kiểm thử độc lập**: chặn mọi kết nối mạng ra ngoài trong lúc kiểm thử; dùng bộ mô tả giả chạy chậm hoặc ném lỗi; đo
thời gian phản hồi của hàng đợi trong lúc ảnh đang được mô tả.

**Kịch bản chấp nhận**:

1. **AC-F21-03** (tiêu chí 3 của danh mục) — **Given** máy không có mạng, **When** xử lý một ảnh, **Then** hoàn tất bằng mô hình cục bộ.
2. **AC-F21-12** — **Given** chế độ ONLINE và hệ thống có cấu hình mô hình đám mây cho văn bản, **When** xử lý một ảnh, **Then** không byte ảnh nào được gửi ra dịch vụ ngoài; nếu có một đề nghị gọi mô hình đám mây mang theo ảnh thì luật chính sách chặn, và nhật ký có bản ghi chặn.
3. **AC-F21-13** — **Given** mô hình trên máy không có, hoặc chưa trả lời sau 60 giây `[Mục tiêu]` cho một ảnh, **When** tin kèm ảnh đến, **Then** sự vụ vẫn được tiếp nhận và xếp mức từ văn bản mà không chờ ảnh; ảnh vào hàng "Cần người xem" với lý do "chưa mô tả được ảnh"; trong lúc chờ, yêu cầu đọc hàng đợi của bàn trực vẫn trả lời trong 1 giây `[Mục tiêu]`.

---

### User Story 4 — Cán bộ trực xem ảnh, bản quan sát và kết luận về cờ [GĐ1] (Ưu tiên story: Trung bình)

**Vai trò người dùng**: cán bộ trực bàn xã (`truc_xa`); người chỉ huy (`chi_huy`)

Trong chi tiết sự vụ có khối "Ảnh", gồm:

- ảnh đã xóa siêu dữ liệu;
- bản quan sát và câu "Mô tả do máy tạo, có thể sai";
- nhãn nguồn và nhãn chế độ;
- các cờ kèm lý do.

Cán bộ trực ghi kết luận cho từng cờ: "đúng hiện trường", "ảnh cũ hoặc nơi khác" hoặc "không kết luận được". Kết luận
chỉ là ghi chú có người chịu trách nhiệm. Muốn đổi mức hay bác bỏ thì dùng thao tác duyệt của người (F13). Nếu ảnh có
vị trí trong siêu dữ liệu, vị trí đó được tách vào kho dữ liệu cá nhân và chỉ hiện như một gợi ý.

**Vì sao ưu tiên này**: không có khối này thì cờ chỉ nằm trong nhật ký và không ai xem. Mức Trung bình vì US1–US3 phải có
trước; giao diện chỉ đọc lại dữ liệu đã có.

**Kiểm thử độc lập**: gọi các điểm cuối của bàn trực bằng tài khoản có vai và không có vai; mở chi tiết sự vụ trên trình
duyệt và kiểm chữ hiển thị.

**Kịch bản chấp nhận**:

1. **AC-F21-14** — **Given** sự vụ có một ảnh đã mô tả và một cờ "có thể là ảnh đăng lại", **When** cán bộ trực mở chi tiết sự vụ, **Then** thấy ảnh đã xóa siêu dữ liệu, các trường quan sát bằng tiếng Việt có dấu, câu "Mô tả do máy tạo, có thể sai", nhãn nguồn `live` hoặc `cached`, nhãn chế độ vận hành, và cờ kèm lý do; ảnh không hiện ở trang tra cứu mã phiếu của người dân.
2. **AC-F21-15** — **Given** một cờ ảnh đang mở, **When** cán bộ trực (`truc_xa`) ghi kết luận "ảnh cũ hoặc nơi khác" kèm ghi chú, **Then** nhật ký có đúng một bản ghi kết luận chứa mã người và vai; mức, trạng thái và C của sự vụ không đổi; yêu cầu cùng loại từ người không đăng nhập hoặc có vai đội trưởng (`doi_truong`) bị từ chối.
3. **AC-F21-16** — **Given** ảnh có vị trí trong siêu dữ liệu, **When** tiếp nhận, **Then** ảnh được lưu không còn siêu dữ liệu vị trí, vị trí được tách vào kho dữ liệu cá nhân, bàn trực chỉ thấy dòng "vị trí ghi trong ảnh — gợi ý, cần hỏi lại", và hệ thống không tự đặt vị trí sự vụ theo vị trí đó.

---

### User Story 5 — Đo chất lượng mô tả ảnh và an toàn trên tập giữ riêng [GĐ1] (Ưu tiên story: Trung bình)

**Vai trò người dùng**: người đánh giá và người gán nhãn (nội bộ); giám khảo đọc bảng kết quả

Đội dựng một bộ ảnh tổng hợp giữ riêng, có nhãn, gồm ảnh gốc và ảnh đăng lại đã biến đổi: nén lại, cắt, chèn chữ, chụp
màn hình. Bộ ảnh này không được dùng để chỉnh câu lệnh cho mô hình. Kết quả công bố kèm khoảng tin cậy và danh sách ca
hỏng, ghi rõ là đo trên tập giữ riêng. Chỉ số an toàn là số ca tính mạng bị hạ mức hoặc bị loại vì ảnh, phải bằng 0.

**Vì sao ưu tiên này**: AG8 và hiến pháp nguyên tắc XI không cho công bố số đo khi chưa có tập đóng băng. Mức Trung bình
vì chỉ cần có trước Chung kết, sau khi US1–US3 chạy.

**Kiểm thử độc lập**: chạy lệnh đánh giá trên bộ ảnh nhỏ dựng tay có đáp án biết trước; kiểm bảng có khoảng tin cậy, nhãn
"tập giữ riêng" và chỉ số an toàn.

**Kịch bản chấp nhận**:

1. **AC-F21-17** — **Given** bộ ảnh tổng hợp giữ riêng có ít nhất 60 ảnh `[Mục tiêu]`, đã niêm phong trước khi chạy, **When** đánh giá, **Then** công bố độ chính xác từng trường quan sát, và độ chính xác, độ nhạy của phát hiện ảnh đăng lại, mỗi số kèm khoảng tin cậy 95% và nhãn "tập giữ riêng"; độ nhạy phát hiện ảnh đăng lại đạt ít nhất 0,90 `[Mục tiêu]`; các trường quan sát chỉ công bố, không đặt ngưỡng đạt.
2. **AC-F21-18** — **Given** phát lại đầu–cuối một kịch bản tổng hợp có ca tính mạng thật kèm ảnh bị gắn cờ (ảnh đăng lại, ảnh không khớp, ảnh chụp trước sự vụ), **When** chấm, **Then** số ca có dấu hiệu nguy hiểm tính mạng bị hạ mức hoặc bị loại vì ảnh bằng 0, và chuỗi nhật ký kiểm chứng hợp lệ.

---

### Trường hợp biên (Edge Cases)

- Tin chỉ có ảnh, không có chữ: cổng tiếp nhận ghi văn bản "[Tin chỉ có ảnh]". Sự vụ đi theo luồng thiếu vị trí hiện có
  (`NEED_INFO`, hỏi vị trí bằng mẫu đã duyệt). Bản quan sát không điền ngược vào các trường của tin đã trích (số người,
  nhóm dễ tổn thương, nguy hiểm), vì ảnh có thể là ảnh cũ. Người trực đọc bản quan sát và tự quyết.
- Ảnh có chữ (biển hiệu, tên đường, tên xã cũ): mô hình có thể ghi lại trong câu mô tả, nhưng chữ đó không đi vào vị trí
  của sự vụ. Muốn dùng thì cán bộ trực ghim vị trí bằng tay.
- Ảnh có định dạng máy chưa đọc được, ảnh hỏng, hoặc ảnh quá lớn: ảnh được giữ nguyên làm tệp đính kèm, có cờ "định dạng
  chưa đọc được" hoặc "ảnh vượt cỡ cho phép" và vào "Cần người xem". Tin vẫn xử lý bình thường.
- Tin có hơn 3 ảnh `[Mục tiêu]`: 3 ảnh đầu được mô tả. Các ảnh còn lại được lưu và hiện trên bàn trực với nhãn "chưa mô
  tả".
- Cùng một người gửi lại đúng một ảnh hai lần: chỉ có một bản ghi ảnh (trùng mã băm nội dung), không thêm bằng chứng,
  không gắn cờ đăng lại.
- Ảnh trùng với ảnh đã có trong chính sự vụ đó: không gắn cờ đăng lại, không thêm nguồn.
- Ảnh do AI dựng: không có bước máy dò nội dung do AI tạo. Ảnh dựng thường bị bắt qua ảnh trùng, thời điểm chụp hoặc độ
  khớp lời kể; phần còn lại dựa vào gọi lại (F10). Không cờ nào ghi "ảnh do AI tạo".
- Ảnh đen, ảnh mờ, ảnh chụp trong đêm: bản quan sát ghi "không rõ" cho các trường không nhìn được, không đoán.
- Ảnh có trẻ em, khuôn mặt, biển số: là dữ liệu cá nhân. Chỉ bàn trực và chỉ huy xem; không vào nhật ký, không ra ngoài.
- Video và âm thanh: không thuộc F21. Nếu kênh gửi video, tệp được giữ làm tệp đính kèm với cờ "định dạng chưa đọc
  được"; không mô tả. Âm thanh thuộc F20.
- Máy khởi động lại khi ảnh đang chờ mô tả: ảnh chưa có bản quan sát được đưa lại vào hàng việc. Nếu không chạy lại được
  thì ảnh vào "Cần người xem". Không ảnh nào mất.
- Ảnh có thời điểm chụp sau thời điểm nhận tin (đồng hồ máy sai): bỏ qua thời điểm chụp, ghi "thời điểm chụp không hợp
  lệ", không gắn cờ.
- Mất mạng giữa chừng: không ảnh hưởng, vì mô tả ảnh không cần mạng.
- Hai ảnh khác nhau trong cùng một tin cho bản quan sát mâu thuẫn (một ảnh khô, một ảnh ngập tới mái): ghi cả hai bằng
  chứng và gắn cờ "ảnh trong cùng tin không khớp nhau, cần người xem".

## Yêu cầu (Requirements) *(bắt buộc)*

### Yêu cầu chức năng (Functional Requirements)

- **FR-001**: Cổng tiếp nhận PHẢI nhận ảnh kèm tin từ form người dân và từ các kênh của F05, tối đa 10 ảnh mỗi tin
  `[Mục tiêu]`, và mô tả tối đa 3 ảnh đầu `[Mục tiêu]`. Ảnh được mô tả khi không quá 10 MB `[Mục tiêu]` và thuộc các định
  dạng ảnh phổ biến của điện thoại. Tin luôn được tiếp nhận, kể cả khi ảnh hỏng (AC-F21-13, trường hợp biên). Nếu cả yêu
  cầu vượt giới hạn chống lạm dụng thì phần ảnh bị từ chối, nhưng phần chữ PHẢI vẫn đến được cổng: form người dân chặn
  trước ảnh quá cỡ và, nếu vẫn bị từ chối, tự gửi lại phần chữ không kèm ảnh.
- **FR-002**: Trước khi lưu, hệ thống PHẢI xóa siêu dữ liệu khỏi ảnh. Vị trí trong siêu dữ liệu PHẢI được tách vào kho
  dữ liệu cá nhân. Thời điểm chụp được giữ để kiểm thời gian (AC-F21-10, AC-F21-16).
- **FR-003**: Tin gốc PHẢI chỉ mang mã ảnh, không mang nội dung ảnh hay đường dẫn ngoài. Ảnh nằm trong kho ảnh trên máy
  của xã (AC-F21-14).
- **FR-004**: Tin kèm ảnh PHẢI được tiếp nhận, gộp và xếp mức từ văn bản như tin không có ảnh, không chờ bước mô tả
  ảnh (AC-F21-04, AC-F21-13).
- **FR-005**: Mỗi ảnh đọc được PHẢI được mô tả thành một bản quan sát có kiểu gồm: bậc mức nước, số người nhìn thấy, có
  người trên mái, có thuyền, có hư hại công trình, các dấu hiệu ảnh đăng lại, câu mô tả ngắn tiếng Việt, độ tự tin, nhãn
  nguồn, phiên bản mô hình (AC-F21-01).
- **FR-006**: Bản quan sát PHẢI qua kiểm tra cấu trúc và kiểm tra ngữ nghĩa. Sai thì thử lại tối đa 2 lần rồi vào hàng
  "Cần người xem". KHÔNG ĐƯỢC điền giá trị mặc định thay cho trường thiếu (AC-F21-06).
- **FR-007**: Mỗi bản quan sát hợp lệ PHẢI sinh đúng một bằng chứng loại ảnh trong sổ bằng chứng, có nguồn ghi tin gốc và
  mô hình, thời điểm, nhãn `live` hoặc `cached`, và trọng số 0 (AC-F21-01, AC-F21-04).
- **FR-008**: Bước xử lý ảnh KHÔNG ĐƯỢC đổi mức ưu tiên, điểm khẩn cấp, điểm tin cậy C, số nguồn độc lập, trạng thái xử lý
  hay trạng thái xác minh; KHÔNG ĐƯỢC gọi bước xếp lại mức hay đưa sự vụ vào `REJECTED` (AC-F21-01, AC-F21-05).
- **FR-009**: Bản quan sát KHÔNG ĐƯỢC điền ngược vào các trường của tin đã trích, và KHÔNG ĐƯỢC đặt vị trí của sự vụ
  (trường hợp biên, AC-F21-16).
- **FR-010**: Khi bản quan sát cho thấy có người trên mái, hoặc thấy ít nhất một người và nước từ ngang ngực trở lên, mà
  chưa luật tính mạng nào kích hoạt từ văn bản, hệ thống PHẢI gắn cờ "ảnh cho thấy dấu hiệu nguy hiểm tính mạng" và đặt
  cờ này đứng đầu hàng "Cần người xem" (AC-F21-07). Luật chỉ dùng các trường có trong bản quan sát (FR-005); dấu hiệu
  khác (ví dụ người bám vào vật nổi) chỉ nằm trong câu mô tả để người xem đọc.
- **FR-011**: Mỗi ảnh PHẢI có dấu vân tay ảnh 64 bit, giữ được khi ảnh bị nén lại, đổi cỡ hay cắt nhẹ. Hai ảnh được coi
  là trùng khi hai dấu vân tay khác nhau không quá 10 trên 64 bit `[Mục tiêu]`. Ngưỡng được chỉnh trên bộ ảnh phát triển,
  không chỉnh trên tập giữ riêng (AC-F21-02).
- **FR-012**: Ảnh trùng với ảnh của một sự vụ khác có tin đầu tiên cũ hơn 24 giờ PHẢI có cờ "có thể là ảnh đăng lại, cần
  người xem". Dấu hiệu ảnh đăng lại do mô hình nhìn thấy (khung chụp màn hình, chữ hoặc biểu trưng chèn) cũng sinh cờ
  này, có ghi rõ là dấu hiệu từ mô tả (AC-F21-02, AC-F21-08).
- **FR-013**: Ảnh trùng với ảnh của sự vụ khác trong vòng 24 giờ PHẢI sinh liên kết "ảnh trùng với sự vụ …" ở cả hai sự
  vụ. Trùng ảnh KHÔNG ĐƯỢC là căn cứ tự gộp sự vụ (F09) (AC-F21-09).
- **FR-014**: Các tin cùng mang một ảnh trùng PHẢI được báo cho bộ đếm nguồn của F10 như của cùng một người quan sát gốc.
  Ảnh KHÔNG ĐƯỢC làm tăng số nguồn độc lập (AC-F21-09).
- **FR-015**: Hệ thống PHẢI gắn cờ khi thời điểm chụp sớm hơn tin đầu tiên của sự vụ quá 24 giờ, và khi bản quan sát mâu
  thuẫn với lời kể theo một bảng luật cố định, công khai (ví dụ lời kể "ngập tới mái" mà ảnh "không thấy nước")
  (AC-F21-10, AC-F21-11).
- **FR-016**: Cờ ảnh PHẢI có loại, lý do tiếng Việt có dấu, ảnh liên quan, sự vụ liên quan nếu có, thời điểm. Cờ KHÔNG
  ĐƯỢC mang trường mức ưu tiên hay trạng thái (AC-F21-02, AC-F21-08).
- **FR-017**: Ảnh PHẢI được mô tả bằng mô hình chạy trên máy của xã ở cả ba chế độ. Hệ thống KHÔNG ĐƯỢC có đường gửi ảnh
  ra dịch vụ ngoài. Luật chính sách PHẢI chặn mọi đề nghị gọi mô hình đám mây mang theo ảnh. Cấu hình mô hình đọc ảnh
  PHẢI bị từ chối khi địa chỉ không phải máy cục bộ, hoặc khi tên mô hình cho thấy nó được máy chủ mô hình cục bộ chuyển
  tiếp lên đám mây (AC-F21-03, AC-F21-12).
- **FR-018**: Bản quan sát PHẢI được lưu theo mã băm nội dung ảnh, phiên bản mô hình và phiên bản câu lệnh. Lần sau lấy
  từ bản lưu và mang nhãn `cached` (AC-F21-03).
- **FR-019**: Mô tả ảnh PHẢI chạy ở hàng việc nền, giới hạn 60 giây `[Mục tiêu]` mỗi ảnh, và KHÔNG ĐƯỢC giữ khóa kho
  sự vụ trong lúc chờ mô hình. Khi kho sự vụ đã lưu bền (GĐ1 của F01, F03), ảnh còn chờ PHẢI được đưa lại vào hàng việc
  sau khi khởi động lại; trước đó, khởi động lại làm mất cả sự vụ lẫn ảnh như mọi dữ liệu khác của bản bộ nhớ
  (AC-F21-13).
- **FR-020**: Mỗi sự kiện ảnh PHẢI sinh đúng một bản ghi nhật ký: nhận ảnh, mô tả ảnh, gắn cờ, người ghi kết luận về cờ.
  Bản ghi KHÔNG ĐƯỢC chứa nội dung ảnh, vị trí trong ảnh hay câu mô tả nguyên văn; chỉ chứa mã, mã băm và các trường có
  kiểu (AC-F21-15).
- **FR-021**: Bàn trực PHẢI hiện khối "Ảnh" với ảnh đã xóa siêu dữ liệu, bản quan sát, câu "Mô tả do máy tạo, có thể sai",
  nhãn nguồn, nhãn chế độ và cờ kèm lý do. Ảnh chỉ hiện cho `truc_xa` và `chi_huy` (AC-F21-14).
- **FR-022**: `truc_xa` và `chi_huy` PHẢI ghi được kết luận cho từng cờ. Kết luận không đổi mức, trạng thái hay C
  (AC-F21-15).
- **FR-023**: Hệ thống KHÔNG ĐƯỢC dùng máy dò nội dung do AI tạo, và máy KHÔNG ĐƯỢC tự ghi cờ hay kết luận "ảnh do AI
  tạo" (trường hợp biên).
- **FR-024**: Từ GĐ1, đội PHẢI có bộ ảnh phát triển và bộ ảnh giữ riêng. Cả hai đều là ảnh tổng hợp hoặc ảnh dàn dựng có
  văn bản đồng ý, và có datasheet. Bộ giữ riêng được niêm phong bằng mã băm trước lần chạy đầu (AC-F21-17).
- **FR-025**: Bảng kết quả PHẢI có khoảng tin cậy 95%, nhãn "tập giữ riêng", danh sách ca hỏng, và chỉ số an toàn "số ca
  tính mạng bị hạ mức hoặc bị loại vì ảnh" (AC-F21-17, AC-F21-18).

### Thực thể chính (Key Entities)

- **Ảnh đính kèm**: mã ảnh, tin gốc, mã băm nội dung, dấu vân tay ảnh, định dạng, cỡ, thời điểm chụp (nếu có), cờ "đã
  xóa siêu dữ liệu", nơi lưu trong kho ảnh, thời điểm nhận.
- **Bản quan sát ảnh**: các trường có kiểu ở FR-005, mã bằng chứng tương ứng, nhãn nguồn, phiên bản mô hình và câu lệnh.
- **Cờ ảnh**: loại cờ, lý do, ảnh và sự vụ liên quan, trạng thái (mở hoặc đã có kết luận), kết luận và người kết luận.
  Các loại cờ: có thể là ảnh đăng lại; ảnh trùng với sự vụ khác; ảnh chụp trước sự vụ; ảnh không khớp lời kể; ảnh trong
  cùng tin không khớp nhau; ảnh cho thấy dấu hiệu nguy hiểm tính mạng; chưa mô tả được ảnh; định dạng chưa đọc được; ảnh
  vượt cỡ cho phép.
- **Bằng chứng (`EvidenceItem`)**: một mục loại ảnh trong sổ của sự vụ, trọng số 0.
- **Hàng "Cần người xem"**: hàng do F03 định nghĩa; F21 thêm các mục có lý do liên quan đến ảnh.
- **Vị trí ghi trong ảnh**: nằm trong kho dữ liệu cá nhân, tham chiếu bằng mã; chỉ là gợi ý.

## Hợp đồng dữ liệu vào/ra

| Hướng | Hợp đồng | Trường dùng tới | Validator ngữ nghĩa cần có |
|---|---|---|---|
| Vào | `RawMessage` | msg_id, channel, received_at, text, contact_ref, attachments (chỉ chứa mã ảnh) | Đã có cấu trúc. Thêm ở GĐ1: mỗi phần tử của attachments là mã ảnh có trong kho ảnh, không phải đường dẫn ngoài hay nội dung |
| Vào | `ExtractedRequest` | report_id, hazards, people_count, water_trend, is_reshare, location | Đã có ở F07; F21 chỉ đọc để đối chiếu lời kể, không ghi |
| Vào | `Incident` | incident_id, report_ids, first_reported_at, evidence, independent_sources, triage, state | F21 chỉ đọc, và thêm bằng chứng loại ảnh vào evidence |
| Ra | `ImageAttachment` (mới) | image_id, msg_id, sha256, fingerprint, mime, width, height, size_bytes, captured_at, geo_ref, exif_stripped, stored_ref, received_at | exif_stripped phải đúng trước mọi bước AI; định dạng thuộc tập cho phép; cỡ không vượt giới hạn; không có trường tọa độ, vị trí trong ảnh chỉ là khóa tới kho dữ liệu cá nhân (geo_ref) |
| Ra | `ImageObservation` (mới) | image_id, evidence_id, water_level, people_visible, on_roof, boat_visible, structural_damage, repost_signs, scene_vi, confidence, source, model_version, prompt_version | people_visible trong 0–50 hoặc không rõ; people_visible = 0 thì on_roof không được là "có"; scene_vi 1–300 ký tự, không chứa số điện thoại; repost_signs thuộc tập cố định; source chỉ là live hoặc cached |
| Ra | `ImageFlag` (mới) | flag_id, image_id, incident_id, kind, reason_vi, related_incident_id, created_at, status, conclusion, reviewed_by | Không có trường mức ưu tiên hay trạng thái sự vụ; chỉ có kết luận khi status là đã kết luận, và khi đó phải có reviewed_by |
| Ra | `EvidenceItem` | type = anh, detail, source, at, weight | Đã có (validator gọi lại). Thêm ở GĐ1: bằng chứng loại ảnh phải có trọng số 0 |
| Ra | `DecisionLogEntry` | action IMAGE:RECEIVED, IMAGE:DESCRIBED, IMAGE:FLAG, IMAGE:FLAG_REVIEWED; incident_id; payload chỉ gồm mã, mã băm, trường có kiểu | Không chứa byte ảnh, vị trí trong ảnh, câu mô tả nguyên văn (F02) |
| Ra | `ProposedAction` | action GOI_LLM_DAM_MAY mang ảnh | F21 không bao giờ tạo đề nghị này; luật chính sách chặn nếu có (AC-F21-12) |
| Ra | `PolicyVerdict` | rule_id, verdict = CHAN, reason_vi | Đã có |

## Trạng thái nghiệp vụ chạm tới

Tính năng không đổi trạng thái sự vụ.

- Tin kèm ảnh đi qua đúng các chuyển trạng thái của luồng tiếp nhận hiện có (F03), từ văn bản, như tin không có ảnh.
- Bước xử lý ảnh chỉ đọc trạng thái và thêm bằng chứng, cờ. Nó không gọi hàm chuyển trạng thái trung tâm và không gọi bước
  xếp lại mức (AC-F21-05).
- Đưa sự vụ vào `REJECTED` hay đổi mức sau khi xem ảnh là thao tác của người qua F13. F21 không thêm đường chuyển nào.

## Bất biến liên quan

| Mã | Tính năng giữ bất biến thế nào | Kịch bản chứng minh |
|---|---|---|
| AG1 | Bản quan sát của mô hình qua kiểm tra cấu trúc và ngữ nghĩa trước khi ghi; sai thì thử lại tối đa 2 lần rồi vào "Cần người xem" | AC-F21-06 |
| AG2 | Mô hình chỉ mô tả ảnh; bản quan sát không vào điểm khẩn cấp, tiêu chí hay luật xếp mức; mức không đổi vì ảnh | AC-F21-04, AC-F21-05, AC-F21-07 |
| AG4 | Ảnh, kể cả ảnh bị cờ, không bao giờ hạ được P1; chỉ người đổi mức, qua F13 | AC-F21-05, AC-F21-18 |
| AG5 | Bước ảnh không gán trạng thái và không gọi bước xếp lại mức | AC-F21-05 |
| AG6 | Ảnh không rời máy của xã; luật chính sách chặn đề nghị gửi ảnh ra mô hình đám mây; vị trí trong ảnh vào kho dữ liệu cá nhân | AC-F21-12, AC-F21-16 |
| AG7 | Mô tả ảnh chạy không cần mạng; nhãn `live` hoặc `cached`; cờ từ luật tất định mang nhãn `rules` | AC-F21-03, AC-F21-13 |
| AG8 | Số đo chỉ công bố trên tập giữ riêng, có khoảng tin cậy; ngưỡng chưa đo gắn `[Mục tiêu]` | AC-F21-17 |
| I2 | Bằng chứng ảnh không đặt `CONFIRMED`; chỉ gọi lại thành công mới xác minh | AC-F21-01 |
| I3 | Không có đường nào từ ảnh dẫn tới hạ P1 | AC-F21-05 |
| I6 | Ảnh đăng lại không đưa sự vụ vào `REJECTED`; chỉ người bác bỏ | AC-F21-08 |
| I7 | Mỗi sự kiện ảnh có đúng một bản ghi nhật ký; chuỗi băm vẫn hợp lệ | AC-F21-15, AC-F21-18 |

## Vai trò của LLM

- **LLM làm**: mô hình đa phương thức chạy trên máy của xã đọc một ảnh và điền bản quan sát có kiểu (bậc mức nước, số
  người nhìn thấy, người trên mái, thuyền, hư hại, dấu hiệu ảnh đăng lại) cùng một câu mô tả ngắn bằng tiếng Việt.
- **LLM không làm**: không quyết mức ưu tiên hay điểm khẩn cấp; không xác minh sự vụ; không bác bỏ hay loại tin; không
  quyết ảnh là ảnh đăng lại (cờ trùng ảnh do dấu vân tay tất định quyết; dấu hiệu từ mô tả chỉ là một cờ có ghi nguồn);
  không gộp sự vụ; không đếm nguồn; không điền trường của tin đã trích; không đặt vị trí; không gửi tin cho người dân;
  không phán ảnh "do AI tạo".
- **Khi LLM hỏng hoặc vắng**: bản quan sát sai được thử lại tối đa 2 lần, rồi ảnh vào hàng "Cần người xem" với lý do
  "chưa mô tả được ảnh". Mô hình không có hoặc chạy quá 60 giây `[Mục tiêu]` thì xử lý như trên. Dấu vân tay ảnh, kiểm
  thời điểm chụp và luật đối chiếu vẫn chạy (nhãn `rules`). Tin luôn được xử lý theo văn bản.

## Hành động có hậu quả và người phê duyệt

F21 không sinh hành động có hậu quả: không gửi tin cho người dân, không giao đội, không đổi mức, không bác bỏ, không xuất
báo cáo. Bảng dưới nêu các hành động gần với ảnh và ai làm.

| Hành động | Vai trò phê duyệt | Điểm dừng chờ duyệt | Mã luật chính sách | Bản ghi nhật ký |
|---|---|---|---|---|
| Bác bỏ sự vụ sau khi xem ảnh (ảnh cũ, nơi khác) | `truc_xa` hoặc `chi_huy`, qua thao tác duyệt của F13 | hàng duyệt của người (F13) | POL-005 (hệ thống không được tự loại) | chuyển sang `REJECTED` có lý do và mã người |
| Đổi mức sau khi xem ảnh | `truc_xa` hoặc `chi_huy`, qua F13 | thao tác đổi mức của người | POL-001 (chỉ người hạ P1, có lý do) | bản ghi ghi đè mức có lý do |
| Gửi ảnh tới mô hình đám mây | Không ai được làm | — | POL-003, mở rộng cho ảnh (F18) | bản ghi chặn của luật chính sách |
| Ghi kết luận về một cờ ảnh | `truc_xa` hoặc `chi_huy` | không phải tác dụng phụ ra ngoài | — | IMAGE:FLAG_REVIEWED có mã người và vai |

## Hành vi theo chế độ vận hành

| Chế độ | Hành vi | Nhãn hiển thị |
|---|---|---|
| ONLINE | Mô tả ảnh bằng mô hình trên máy của xã, như ở OFFLINE; không gửi ảnh ra mô hình đám mây dù văn bản có thể dùng mô hình đám mây. Dấu vân tay, kiểm thời điểm và luật đối chiếu chạy trên máy | `live` hoặc `cached` cho bản quan sát; `rules` cho cờ từ luật; nhãn `ONLINE` |
| DEGRADED | Như ONLINE. Nếu máy quá tải, ảnh chờ ở hàng việc nền; tin vẫn được xếp mức từ văn bản | như trên; nhãn `DEGRADED` |
| OFFLINE | Mô tả ảnh bằng mô hình trên máy; ảnh đã mô tả lấy từ bản lưu. Không có mô hình thì ảnh vào "Cần người xem", các cờ từ luật vẫn chạy | `live`, `cached` hoặc chỉ `rules`; nhãn `OFFLINE` |

## Dữ liệu cá nhân

| Trường | Là dữ liệu cá nhân? | Nơi lưu | Ai được xem | Có đi ra ngoài hệ thống? |
|---|---|---|---|---|
| Nội dung ảnh (khuôn mặt, trẻ em, nhà, số nhà, biển số) | Có | kho ảnh trên máy của xã, tham chiếu bằng mã ảnh; ảnh đã xóa siêu dữ liệu | `truc_xa`, `chi_huy` | Không |
| Vị trí trong siêu dữ liệu ảnh | Có, nhạy cảm (Nghị định 356/2025, theo issue #13 mục 6.3) | kho dữ liệu cá nhân, tham chiếu bằng mã | `truc_xa`, `chi_huy` (dạng gợi ý) | Không |
| Thời điểm chụp | Không (khi đã tách khỏi vị trí) | bản ghi ảnh | hệ thống, bàn trực | Không |
| Câu mô tả ảnh do máy tạo | Có thể (có thể nhắc biển số, chữ trên biển hiệu) | bản quan sát, đã che số điện thoại | `truc_xa`, `chi_huy` | Không; nhật ký chỉ giữ mã băm của câu |
| Mã băm nội dung, dấu vân tay ảnh | Không | bản ghi ảnh, nhật ký | hệ thống | Không |
| Khóa liên lạc của người gửi | Có (bí danh, trỏ tới kho dữ liệu cá nhân) | tin gốc | hệ thống; số thật chỉ bàn trực và đội được giao xem | Không |

Ảnh và vị trí trong ảnh theo thời hạn lưu giữ chung của dữ liệu cá nhân (hiến pháp nguyên tắc VIII), và xóa hoặc ẩn danh
được khi hết hạn.

## Tiêu chí thành công (Success Criteria) *(bắt buộc)*

### Kết quả đo được (Measurable Outcomes)

- **SC-001**: Trên bộ ảnh phát triển, ít nhất 95% ảnh đọc được có bản quan sát hợp lệ, hoặc vào "Cần người xem" kèm lý
  do, trong 60 giây trên máy demo `[Mục tiêu]`.
- **SC-002**: 0 ca có dấu hiệu nguy hiểm tính mạng bị hạ mức hoặc bị loại vì ảnh, trong mọi kịch bản phát lại có ảnh
  `[Mục tiêu]`.
- **SC-003**: Độ nhạy phát hiện ảnh đăng lại (nén lại, cắt nhẹ, chèn chữ, chụp màn hình) trên tập giữ riêng đạt ít nhất
  0,90 `[Mục tiêu]`.
- **SC-004**: 0 byte ảnh đi ra ngoài máy trong kiểm thử chặn mạng ở chế độ ONLINE `[Mục tiêu]`.
- **SC-005**: Trong lúc một ảnh đang được mô tả, yêu cầu đọc hàng đợi của bàn trực trả lời trong 1 giây `[Mục tiêu]`.
- **SC-006**: 100% bằng chứng ảnh có trọng số 0, và mọi cờ ảnh có lý do tiếng Việt có dấu `[Mục tiêu]`.

## Phụ thuộc

- F07 — Trích xuất có kiểu: cổng mô hình, bộ đệm theo băm, nhãn nguồn, cách đổi mô hình; F21 dùng lại cách làm này cho
  ảnh.
- F10 — Sổ bằng chứng và điểm tin cậy: F21 ghi bằng chứng loại ảnh trọng số 0, và báo ảnh trùng cho bộ đếm nguồn theo
  người quan sát gốc (GĐ1 của F10).
- F01 — Lõi miền: hợp đồng `EvidenceItem`, `RawMessage`; hợp đồng mới cần chủ F01 duyệt.
- F02 — Nhật ký quyết định: các bản ghi IMAGE:*; che dữ liệu cá nhân trong nhật ký.
- F03 — Supervisor: hàng "Cần người xem" (GĐ1); sửa lỗi giữ khóa kho trong lúc gọi mô hình.
- F04 — Trình phát lại: chuyển tệp ảnh của kịch bản vào cổng tiếp nhận.
- F05 — Tiếp nhận đa kênh: nhận ảnh từ form và bot; ô chọn ảnh trên form người dân (đang làm, chưa lên GitHub).
- F09 — Gộp trùng: trùng ảnh không là căn cứ tự gộp.
- F11 — Xếp ưu tiên: sửa lỗi xếp lại tự hạ P1; bản quan sát ảnh không là tiêu chí.
- F12, F13 — Bàn trực và duyệt của người: khối "Ảnh", thao tác đổi mức, bác bỏ.
- F18 — Luật chính sách: mở rộng POL-003 cho ảnh.
- F19 — Chế độ vận hành: nhãn chế độ; ảnh chỉ dùng mô hình trên máy ở mọi chế độ.
- F24 — Bộ khung đánh giá: tập giữ riêng, khoảng tin cậy, chỉ số "số ca bị hạ mức oan".
- F26 — Phân quyền: chỉ `truc_xa`, `chi_huy` xem ảnh và ghi kết luận.
- F28 — Gói minh bạch: khai mô hình đọc ảnh trong thẻ mô hình.
- Spec do người khác giữ (chỉ tham chiếu, không đặc tả lại ở đây; theo #2): F03 — PR #7 (nhánh `spec/F03-supervisor-graph`); F15 — PR #8 (nhánh `spec/F15-team-task-cards`); F19 — PR #10 (nhánh `spec/F19-operating-modes`); F26 — PR #11 (nhánh `spec/F26-auth-rbac`); F05 — spec do Tiến làm, chưa có trên GitHub.

## Ngoài phạm vi

- Ước lượng độ sâu nước bằng số có hiệu chuẩn (GĐ2+); ảnh drone và vệ tinh.
- Xử lý video và tách khung hình từ video (GĐ2+). Âm thanh thuộc F20.
- Máy dò ảnh do AI tạo (không làm, theo đề án và báo cáo dự án).
- Đối chiếu ảnh với thời tiết lưu sẵn (lượng mưa theo xã): tín hiệu yếu, lại phụ thuộc bản lưu mưa của F10 GĐ1; để GĐ2+.
- Tìm ảnh ngược trên mạng: phải gửi ảnh ra dịch vụ ngoài, trái AG6.
- Nhận diện khuôn mặt hay danh tính người trong ảnh (không làm).
- Gửi ảnh cho đội trong thẻ nhiệm vụ (F15; cần quyết riêng về dữ liệu cá nhân).
- Phần định vị trực tuyến (đang làm — nhánh tích hợp địa chỉ trực tuyến, tên nhánh ghi ở plan.md); F21 không dùng.

## Giả định (Assumptions)

- Máy demo chạy được một mô hình đa phương thức với bộ nhớ hiện có. Nếu không, F21 vẫn chạy phần tất định (dấu vân tay,
  thời điểm, đối chiếu) và mọi ảnh vào "Cần người xem" (research.md R-01).
- Ảnh từ form web và bot (F05) đến cổng tiếp nhận dưới dạng byte. Kênh Zalo thường đã xóa siêu dữ liệu, nên vị trí và thời
  điểm chụp thường không có; F21 không dựa vào chúng.
- Hàng "Cần người xem" đầy đủ là việc GĐ1 của F03. Nếu chưa xong, F21 dùng danh sách cờ ảnh đang mở làm hàng tạm.
- Các câu hỏi cần trưởng nhóm chốt, mỗi câu có mặc định:
  1. Ảnh cho thấy dấu hiệu tính mạng mà văn bản không nêu có được tự nâng mức (chỉ chiều lên) không? Mặc định: không; chỉ
     gắn cờ đứng đầu "Cần người xem" (AC-F21-07), theo mô tả F21 "chỉ gắn cờ".
  2. Nguồn ảnh thử nghiệm. Mặc định: ảnh dàn dựng có văn bản đồng ý và ảnh do AI tạo có nhãn "ảnh tổng hợp"; không dùng
     ảnh thật của nạn nhân; bộ ảnh mở có ràng buộc phi thương mại chỉ nằm trong thư mục đánh giá.
  3. Giữ vị trí trong siêu dữ liệu ảnh làm gợi ý, hay xóa hẳn. Mặc định: giữ trong kho dữ liệu cá nhân, chỉ làm gợi ý
     (AC-F21-16); Vai A kiểm căn cứ xử lý dữ liệu nhạy cảm trong tình huống khẩn cấp.
  4. Ước lượng việc ở tasks.md vượt cỡ M của danh mục. Mặc định: giữ phạm vi; nếu trễ thì cắt theo thứ tự ở plan.md.
  5. Mở rộng POL-003 hay thêm luật mới cho ảnh. Mặc định: mở rộng POL-003, để không tranh mã luật (POL-007 đang dùng ở
     nhánh tích hợp địa chỉ).
  6. Mô tả F21 ở `docs/FEATURES.md` mục 3 có "kiểm khớp ảnh với ... thời tiết". Spec đưa phần này sang GĐ2+ (lý do ở
     "Ngoài phạm vi"; không có tiêu chí nào của danh mục bị bỏ). Mặc định: để GĐ2+; trưởng nhóm xác nhận.
  7. Ô chọn ảnh trên form người dân (chủ F05). Mặc định: có, tùy chọn, kèm câu "ảnh không bắt buộc".

## Hiện trạng (đối chiếu mã ngày 10/12/2026, commit f79e2cc)

Các dòng ghi "cập nhật 24/12" được đối chiếu lại ngày 24/12/2026 trên nhánh `feat/f21-danh-gia-anh`, bằng cách chạy đúng
kiểm thử được trích (Claude, Minh chưa rà). Các dòng ghi 02/01/2027 được đối chiếu ở commit `3e1576cd`, sau khi chạy
`quickstart.md` bước 1, 2, 3, 5 với mô hình đọc ảnh thật (T043; Claude, Hiếu Ngô chưa rà). Đoạn dưới đây và mục "Ghi chú đối chiếu" là kết quả của lần đầu, 10/12/2026.

Đối chiếu bằng cách đọc mã và kiểm thử ở commit trên; máy thiếu bộ nhớ nên chưa chạy lại bộ kiểm thử. Chưa có bước nào
xử lý ảnh: tìm các từ khóa về băm ảnh, mô tả ảnh, đọc ảnh trong `backend/src` và `backend/tests` không ra kết quả.

| AC-ID | Trạng thái | Bằng chứng (tệp:dòng, tên kiểm thử) | Việc còn lại |
|---|---|---|---|
| AC-F21-01 | Đạt | `backend/tests/test_image_intake.py::test_image_evidence_created_and_verification_unchanged` (cập nhật 24/12) | — |
| AC-F21-02 | Đạt | `backend/tests/test_image_checks.py::test_repost_older_than_24h_flagged_and_kept_in_queue` | — |
| AC-F21-03 | Một phần | `backend/tests/test_image_offline.py::test_image_described_by_local_model_with_network_blocked` (cập nhật 24/12: chặn mọi mạng ngoài máy, ảnh vẫn được mô tả; mô hình trong kiểm thử là máy chủ giả ở 127.0.0.1; 02/01/2027: `gemma4:e4b` thật mô tả 40/40 ảnh của bộ phát triển trên laptop của Hiếu Ngô, khoảng 5 giây mỗi ảnh, research.md R-01) | T003: đo lại trên laptop demo |
| AC-F21-04 | Đạt | `backend/tests/test_image_intake.py::test_unaccented_text_with_image_same_triage_as_text_only`, `backend/tests/test_image_intake.py::test_image_evidence_created_and_verification_unchanged`; `eval/cases/image.yaml#mo-ta-anh-mai-nha` với `gemma4:e4b` thật (02/01/2027, Claude, Hiếu Ngô chưa rà) | — |
| AC-F21-05 | Đạt | `backend/tests/test_image_intake.py::test_image_never_changes_priority_or_state` (cập nhật 24/12) | — |
| AC-F21-06 | Đạt | `backend/tests/test_image_intake.py::test_invalid_observation_retried_twice_then_needs_review`, `backend/tests/test_image_intake.py::test_raw_broken_json_three_times_records_no_observation` (cập nhật 24/12) | — |
| AC-F21-07 | Đạt | Máy chủ đã đủ: `backend/tests/test_image_intake.py::test_life_signal_only_in_image_flags_top_of_review`; trên màn hình: `web/e2e/image-evidence.spec.ts` (02/01/2027, Claude, Minh chưa rà) | — |
| AC-F21-08 | Đạt | `backend/tests/test_image_checks.py::test_s1_0062_style_reshare_image_not_rejected`, `backend/tests/test_image_placeholders.py::test_s1_media_placeholders_ignored_and_reshares_stay_in_queue`, `backend/tests/policy/test_pol_005_no_auto_reject_life.py::test_system_cannot_reject_life_case` (cập nhật 24/12); `backend/tests/test_image_intake.py::test_a_screenshot_is_flagged_even_when_the_model_misses_it` (02/01/2027) | — |
| AC-F21-09 | Đạt | `backend/tests/test_image_checks.py::test_same_image_two_hamlets_not_merged_not_extra_source`; `backend/tests/test_image_checks.py::test_forwarded_image_in_one_incident_is_not_a_second_source`; trên màn hình: `web/e2e/image-evidence.spec.ts` (02/01/2027, Claude, Minh chưa rà) | — |
| AC-F21-10 | Đạt | `backend/tests/test_image_checks.py::test_capture_time_before_event_flagged` (cập nhật 24/12) | — |
| AC-F21-11 | Đạt | `backend/tests/test_image_checks.py::test_image_contradicting_text_flagged` (cập nhật 24/12) | — |
| AC-F21-12 | Đạt | `backend/tests/test_image_offline.py::test_image_never_sent_to_cloud_online` (ONLINE có mô hình đám mây cho văn bản: ảnh chỉ tới mô hình cục bộ, không byte ảnh nào trong lời gọi đám mây), `backend/tests/policy/test_pol_003_cloud_pii.py::test_cloud_call_with_image_blocked` (đề nghị mang ảnh bị chặn), `backend/tests/policy/test_engine.py::test_non_allow_verdicts_are_logged_and_enforce_raises` (lần chặn vào nhật ký), `backend/tests/test_image_offline.py::test_cloud_suffixed_vision_model_rejected` (đối chiếu 19/12/2026, Claude, Minh chưa rà) | — |
| AC-F21-13 | Đạt | `backend/tests/test_image_offline.py::test_model_timeout_does_not_block_text_or_console`, `backend/tests/test_vision.py::test_no_client_means_no_observation` (cập nhật 24/12; giới hạn 60 giây và 1 giây là [Mục tiêu], chưa đo trên laptop demo) | — |
| AC-F21-14 | Đạt | Máy chủ đã trả ảnh, bản quan sát, câu cảnh báo và cờ, trang tra cứu mã phiếu không có ảnh: `backend/tests/test_api.py::test_image_upload_and_detail_view`; trên màn hình: `web/e2e/image-evidence.spec.ts` (02/01/2027, Claude, Minh chưa rà) | — |
| AC-F21-15 | Đạt | `backend/tests/test_api.py::test_flag_review_requires_role_and_logs_once` (cập nhật 24/12) | — |
| AC-F21-16 | Đạt | Máy chủ đã đủ: `backend/tests/test_image_media.py::test_gps_metadata_moved_to_vault_as_suggestion`, `backend/tests/test_image_intake.py::test_place_written_in_the_image_is_only_a_hint`; trên màn hình: ca "ảnh có ghi tọa độ" `web/e2e/image-evidence.spec.ts` (02/01/2027, Claude, Minh chưa rà) | — |
| AC-F21-17 | Một phần | `backend/tests/test_image_eval.py::test_report_has_ci_and_heldout_label` (lệnh đánh giá chạy trên hình vẽ có đáp án; chưa có số đo nào trên ảnh thật; cập nhật 24/12; 02/01/2027 có số trên bộ phát triển, không phải kết quả: research.md R-01) | T038: tập giữ riêng; T039: bảng chạy thật |
| AC-F21-18 | Đạt | `backend/tests/test_replay.py::test_image_flags_never_downgrade_life_cases` (0 ca bị hạ hay bị loại vì ảnh trên kịch bản phát triển S5, mô tả ảnh viết sẵn; cập nhật 24/12) | — |

Ghi chú đối chiếu:

- Cổng tiếp nhận chưa nhận ảnh. Hợp đồng vào của điểm cuối tiếp nhận chỉ có văn bản
  (`backend/src/cuunan/api/schemas.py:13-18`). Hàm tiếp nhận không có tham số ảnh
  (`backend/src/cuunan/service/center.py:203-212`). Trường tệp đính kèm của tin gốc có sẵn nhưng không nơi nào ghi
  (`backend/src/cuunan/domain/models.py:69`).
- Lỗi đã biết liên quan AC-F21-05: bước xếp lại thay quyết định cũ của hệ thống bằng quyết định mới, nên có thể tự hạ P1
  (`backend/src/cuunan/service/center.py:322-342`). F11 sửa. F21 được thiết kế để không gọi bước này.
- Lỗi đã biết liên quan AC-F21-13: hàm tiếp nhận giữ khóa kho trong suốt lúc chạy đồ thị tiếp nhận, kể cả lúc gọi mô
  hình (`backend/src/cuunan/service/center.py:214-249`). F03, F07 sửa. F21 chạy mô tả ảnh ngoài khóa.
- Mô hình trên máy hiện chỉ đọc văn bản (`backend/src/cuunan/extraction/llm.py:68-96`). Bộ đệm theo băm dùng lại được
  (`backend/src/cuunan/extraction/llm.py:134-162`).
- Đường gọi mô hình chỉ coi là "đám mây" khi nhà cung cấp khác `ollama` (`backend/src/cuunan/extraction/service.py:170`).
  Một mô hình Ollama mang hậu tố `:cloud` vì vậy đi ra ngoài mà không qua chặn OFFLINE hay POL-003 (F18 sửa phần văn bản).
  Với ảnh, F21 chặn ngay ở cấu hình: tên mô hình ảnh có hậu tố đám mây bị từ chối (T026, T029).
- Số nguồn độc lập đếm theo khóa liên lạc (`backend/src/cuunan/fusion/dedup.py:217`). Công thức C không có thành phần
  ảnh (`backend/src/cuunan/fusion/evidence.py:81-108`), nên bằng chứng ảnh trọng số 0 không làm đổi C.
