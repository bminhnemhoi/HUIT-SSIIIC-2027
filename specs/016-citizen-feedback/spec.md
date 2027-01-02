# F16 — Phản hồi người dân: mã phiếu và trạng thái

<!--
  Spec của F16 theo mẫu dự án (.specify/templates/overrides/spec-template.md).
  Quy ước: docs/FEATURES.md mục 5. Tự kiểm: python tools/check_specs.py --strict specs/016-citizen-feedback
  Spec không chứa tên công nghệ; công nghệ và đường dẫn mã nằm ở plan.md (trừ mục "Hiện trạng").
-->

**Mã tính năng**: F16
**Mô-đun**: M1 (Cổng công dân)
**Giai đoạn**: GĐ0 + GĐ1
**Cỡ**: S
**Vai phụ trách**: Vai B (gửi tin, định tuyến câu trả lời, luồng đóng phiếu); phối hợp Vai D (trang tra cứu mã), Vai E (kiểm thử, bản giả lập kênh), Vai A (duyệt câu chữ mẫu tin, căn cứ xử lý dữ liệu)
**Nhánh spec**: `spec/F16-citizen-feedback`
**Thư mục**: `specs/016-citizen-feedback/`
**Ngày tạo**: 2026-12-10
**Trạng thái**: Nháp
**Chủ spec**: Tiến (theo #2)
**Đầu vào**: `docs/FEATURES.md` mục 1, 2 và 3 (F16); hiến pháp `.specify/memory/constitution.md` (nguyên tắc I, V, VI, VII, VIII, XII); bản idea thống nhất #13 (mục 6.3 "lần cuối thấy"); biên bản #2 (cải tiến R2-5: hỏi phần trăm pin, hướng dẫn trong lúc chờ); giả định về F16 trong các spec đã viết: F01 (PR #17), F18 (PR #19), F04, F08, F09, F14, F20, F23 (PR #20), F05 (PR #23)

## Tóm tắt

F16 lo mọi tin hệ thống gửi cho người dân sau khi tin của họ đã vào cổng (F05), và mọi câu người dân trả lời lại. Người
dân không thấy bàn trực, nên tin trạng thái là cách duy nhất họ biết lời kêu cứu đã đi tới đâu. Sai một câu có thể khiến
họ bỏ chỗ trú hoặc ngồi chờ một đội chưa lên đường. F16 giữ ba nguyên tắc:

1. chỉ gửi theo mẫu đã duyệt, luôn có nhãn tin tự động và số 112;
2. không hứa giờ đến khi đội chưa lên đường;
3. không lộ thông tin của người khác hay trạng thái nội bộ.

GĐ0 (Vòng Loại 12/12/2026, đóng băng mã 16:00 11/12) đã có các mẫu tin, việc gửi qua cổng chính sách POL-002 và trang tra
cứu mã. Việc GĐ0 là bịt ba chỗ hở so với danh mục:

- mẫu "đã giao đội" đang hứa "dự kiến tới trong khoảng {eta} phút" ngay khi chỉ huy duyệt, lúc đội chưa nhận lệnh;
- người báo không có cách nào trả lời "đã an toàn" để đóng phiếu (tiêu chí 4);
- tin "đội đang tới" và trang tra cứu chưa có kiểm thử khẳng định đúng tiêu chí 1 và 3.

GĐ1 (Chung kết 08/01/2027) thêm:

- định tuyến câu trả lời ngắn ("CON", "AN TOAN", phần trăm pin) về đúng sự vụ của người gửi, không qua bước gộp trùng;
- mỗi người báo nhận tin của chính mình, với mã của mình;
- tin "đã xác minh", "đang phân công lại", và tin "đội đang tới" có giờ đến ước lượng (chỉ sau khi đội lên đường);
- hàng đợi tin ra có thử lại và chống gửi trùng;
- bản tin không dấu cho SMS, mẫu tin của nhà cung cấp nhắn tin (qua lớp kết nối có bản giả lập);
- hướng dẫn trong lúc chờ, hỏi phần trăm pin, ghi "lần cuối thấy";
- bộ mẫu tin thành dữ liệu có phiên bản và người duyệt; chặn dò mã phiếu.

## Clarifications

### Phiên 2026-12-10

- H: Ai được đóng phiếu bằng câu "đã an toàn"? → Đ: Chỉ người báo của chính sự vụ đó: người giữ mã phiếu (trang tra cứu)
  hoặc người gửi từ khóa liên lạc đã báo sự vụ (bot, SMS, GĐ1). Bản 10/12 cho câu trả lời đóng thẳng sự vụ đang ở `STALE`;
  từ 16/12/2026 (quyết định Vai A) lời báo chỉ đưa sự vụ vào danh sách gọi lại, cán bộ trực xác nhận rồi mới đóng. Ở trạng thái
  khác, câu "đã an toàn" không tự đóng: GĐ1 ghi thành bằng chứng và đưa sự vụ vào hàng chờ duyệt để cán bộ gọi lại. Lý do:
  một sự vụ đang được xử lý có thể còn người khác kẹt cùng nhà; đóng nhầm là bỏ sót người.
- H: Ở GĐ0, người dân trả lời bằng đường nào? → Đ: Bằng hai nút trên trang tra cứu mã ("Tôi đã an toàn", "Tôi vẫn còn
  nguy hiểm"), gắn với mã phiếu. Không dựa vào việc nhắn lại một tin mới: tin "da an toan roi" không có vị trí có thể
  không được gộp vào đúng sự vụ theo quy tắc gộp của F09, rồi thành một sự vụ mới. Định tuyến câu trả lời qua bot và SMS
  là việc GĐ1.
- H: Mẫu "đã giao đội" nói gì khi không còn giờ đến? → Đ: "Mã {ticket}: đã phân công đội cứu hộ. Hệ thống sẽ nhắn khi đội
  lên đường. Giữ pin điện thoại." (bản 2, Vai A duyệt 02/01/2027; bản 1 có thêm "Ở nơi cao") Giờ đến chỉ xuất hiện sau `EN_ROUTE`, ghi rõ là ước lượng (GĐ1). Luật chặn
  giờ đến trước `EN_ROUTE` là POL-009 của F18; F16 chốt câu chữ, F18 chặn.
- H: Tin "đã xác minh" gửi lúc nào? → Đ: GĐ1, khi sự vụ sang `CONFIRMED` (gọi lại thành công theo F10). Không gửi khi sự vụ
  chỉ có nhiều nguồn: "đã xác minh" phải đúng nghĩa đã có người kiểm.

### Phiên 2026-12-19

Vai A trả lời qua phiên Claude ngày 19/12/2026; Claude ghi lại.

- H: Câu hướng dẫn trong lúc chờ nói gì? → Đ: Duyệt nguyên văn: "Mã {ticket}: trong lúc chờ, hãy lên chỗ cao nhất an
  toàn, giữ pin điện thoại, báo hiệu bằng vật sáng màu hoặc đèn." Gửi sau tin xác nhận khi sự vụ có dấu hiệu nguy hiểm
  tính mạng.
- H: Câu hỏi pin và ngưỡng "pin yếu"? → Đ: "Mã {ticket}: pin điện thoại của bạn còn bao nhiêu phần trăm? Trả lời một số,
  ví dụ 30." Cờ pin yếu khi pin ≤ 20% `[Mục tiêu]`; hỏi tối đa một lần mỗi sự vụ; mức ưu tiên không đổi.
- H: Bản SMS viết thế nào? → Đ: Đúng câu có dấu đã duyệt, bỏ dấu, kết bằng "Tin tu dong. Khan cap goi 112.".
- H: Mười mẫu đang chạy có cần sửa chữ không? → Đ: Không. Ghi vào bộ mẫu là bản 1, người duyệt `vai_a`, ngày 19/12/2026.
- H: Câu hỏi pin gửi cho ai? → Đ (Vai A duyệt 22/12/2026): chỉ theo tin do chính người gặp nạn gửi
  (`sender_kind = nan_nhan`) qua kênh trả lời được. Người thân báo hộ vẫn nhận câu hướng dẫn để nhắn lại cho người đang kẹt, nhưng pin máy của họ không
  phải "lần cuối thấy" của người gặp nạn.

### Phiên 2026-12-24

Vai A trả lời qua phiên Claude tối 24/12/2026; Claude ghi lại.

- H: Câu hướng dẫn trong lúc chờ khuyên "lên chỗ cao nhất an toàn". Người bị sạt lở hay cần cấp cứu có nhận câu đó không? →
  Đ: Không gửi `HUONG_DAN_CHO` khi sự vụ chỉ có luật sạt lở hoặc cấp cứu. Câu chữ đã duyệt giữ nguyên, ca ngập vẫn nhận.

Cách xử lý ca có nhiều dấu hiệu cùng lúc ở research R-12 (Claude chọn theo hướng an toàn, Minh chưa rà).

## Kịch bản người dùng và kiểm thử (User Scenarios & Testing) *(bắt buộc)*

Vai trò: người dân, người thân báo hộ. Cán bộ trực bàn xã (`truc_xa`) chỉ thấy kết quả trên bàn trực. Mọi tin, mã phiếu
và số điện thoại là dữ liệu tổng hợp.

### User Story 1 — Tin trạng thái đúng lúc, không hứa giờ đến [GĐ0] (Ưu tiên story: Cao)

**Vai trò người dùng**: người dân, người thân báo hộ

Người đang chờ cần biết đội đã được phân công chưa và đã lên đường chưa. Một con số phút đưa ra khi đội chưa nhận lệnh có
thể khiến họ rời chỗ trú để ra đón, hoặc mất niềm tin khi quá giờ mà không ai tới.

**Vì sao ưu tiên này**: tiêu chí 1 và 2 của danh mục; luồng demo hiện tại đang gửi giờ đến ngay khi chỉ huy duyệt.

**Kiểm thử độc lập**: cho một sự vụ đi tới `ASSIGNED` rồi `EN_ROUTE` qua các lệnh của người; đọc hộp thư đi và nhật ký.

**Kịch bản chấp nhận**:

1. **AC-F16-01** (tiêu chí 1 của danh mục) — **Given** sự vụ chuyển sang `EN_ROUTE`, **When** hệ thống phản hồi, **Then** người báo nhận tin theo mẫu trong ≤ 60 giây `[Mục tiêu]` kèm mã phiếu và nhãn tin tự động.
2. **AC-F16-02** (tiêu chí 2) — **Given** sự vụ chưa ở `EN_ROUTE`, **When** mẫu tin có khe giờ đến, **Then** Policy chặn và không gửi.
3. **AC-F16-05** — **Given** chỉ huy duyệt giao đội (sự vụ sang `ASSIGNED`), **When** hệ thống phản hồi, **Then** người báo nhận mẫu "đã phân công đội cứu hộ, hệ thống sẽ nhắn khi đội lên đường", không có con số phút nào.
4. **AC-F16-06** — **Given** sự vụ đến từ trình phát lại (kênh `replay`), **When** hệ thống tạo tin phản hồi, **Then** tin chỉ nằm trong hộp thư đi với kênh `replay` và không bao giờ được giao cho bộ nối kênh thật.

---

### User Story 2 — Tra cứu mã phiếu [GĐ0] (Ưu tiên story: Cao)

**Vai trò người dùng**: người dân, người thân báo hộ

Người thân ở xa không nhận được tin qua kênh của người bị nạn, nên họ mở trang tra cứu và nhập mã.

**Vì sao ưu tiên này**: tiêu chí 3; trang tra cứu là kênh duy nhất chạy được trong demo OFFLINE cho người dân.

**Kiểm thử độc lập**: gọi điểm tra cứu với mã có thật, mã viết thường, mã không có.

**Kịch bản chấp nhận**:

1. **AC-F16-03** (tiêu chí 3) — **Given** người dân nhập mã phiếu ở form web, **When** tra cứu, **Then** thấy trạng thái hiện tại bằng tiếng Việt và không thấy thông tin của người khác: trả lời chỉ gồm mã, trạng thái công khai và giờ cập nhật; không có vị trí, số người, mức ưu tiên, tên đội hay nội dung tin.
2. **AC-F16-07** — **Given** mã viết thường hoặc có khoảng trắng hai đầu, **When** tra cứu, **Then** vẫn ra đúng sự vụ; mã không có thì nhận "Không tìm thấy mã này" bằng tiếng Việt.

---

### User Story 3 — Người báo trả lời "đã an toàn" để đóng phiếu [GĐ0] (Ưu tiên story: Cao)

**Vai trò người dùng**: người dân, người thân báo hộ

Sự vụ do người thân báo hộ mà lâu không có xác nhận mới thì sang `STALE`, hệ thống hỏi "còn nguy hiểm không". Người báo
cần trả lời được, để đội không chạy tới một nơi đã không còn ai, và để sự vụ thật sự còn nguy hiểm quay lại hàng đợi.

**Vì sao ưu tiên này**: tiêu chí 4; đây là cách chính để bớt "tin cũ vẫn lan" mà đề án nêu ở bài toán số 2.

**Kiểm thử độc lập**: đưa một sự vụ người thân báo hộ sang `STALE`, gọi điểm trả lời theo mã phiếu với từng câu trả lời.

**Kịch bản chấp nhận**:

1. **AC-F16-04** (tiêu chí 4) — **Given** sự vụ ở `STALE`, **When** người báo trả lời "an toàn", **Then** sự vụ vẫn ở `STALE`, hiện trong danh sách gọi lại với cờ "người dân báo an toàn" và người báo được biết cán bộ xã sẽ gọi lại; sự vụ chỉ sang `RESOLVED` khi cán bộ trực gọi lại và xác nhận (quyết định Vai A 16/12/2026: người dân báo, cán bộ trực đóng).
2. **AC-F16-08** — **Given** sự vụ ở `STALE`, **When** người báo trả lời "vẫn còn nguy hiểm", **Then** sự vụ quay lại `TRIAGED` và vào lại hàng đợi với mức ưu tiên được xếp lại.
3. **AC-F16-09** — **Given** một câu trả lời "an toàn" gửi kèm mã không có, hoặc tới sự vụ không ở `STALE`, **When** hệ thống xử lý, **Then** không sự vụ nào bị đóng; người dân nhận câu "Cảm ơn, cán bộ xã sẽ gọi lại để xác nhận" khi sự vụ đang được xử lý, hoặc "Không tìm thấy mã này" khi mã không có.
4. **AC-F16-10** — **Given** người báo đã trả lời "an toàn" và cán bộ trực gọi lại xác nhận, **When** sự vụ sang `RESOLVED`, **Then** nhật ký có bản ghi lời báo với tác nhân là người dân theo mã phiếu và bản ghi chuyển trạng thái với tác nhân là cán bộ trực, và người báo nhận mẫu "đã ghi nhận bạn an toàn".
5. **AC-F16-25** [GĐ1] — **Given** sự vụ đã `RESOLVED`, **When** người giữ mã phiếu trả lời "vẫn còn nguy hiểm", **Then** sự vụ cũ giữ nguyên, một tin mới (chữ của tin gốc, mở đầu bằng mã phiếu cũ) vào hàng tiếp nhận và được xếp mức như tin thường; mã phiếu cũ từ đó tra ra sự vụ mới; bấm nhiều lần vẫn là một tin.
6. **AC-F16-26** [GĐ1] — **Given** tin đã có mã phiếu mà sự vụ chưa lập xong, **When** người giữ mã trả lời, **Then** câu trả lời được ghi nhận, không báo "không tìm thấy mã"; lời báo "an toàn" thành cờ gọi lại khi sự vụ lập xong; hai câu trái nhau thì câu sau thắng.

---

### User Story 4 — Câu trả lời ngắn về đúng sự vụ, mỗi người báo nhận tin của mình [GĐ1] (Ưu tiên story: Cao)

**Vai trò người dùng**: người dân, người thân báo hộ

Qua bot hay SMS, người dân trả lời bằng vài chữ: "CON", "an toan roi", "30%". Những câu này không có vị trí, nên không
được để bước gộp trùng tự đoán chúng thuộc sự vụ nào. Ba người con báo cho một bà cụ thì cả ba cần biết đội đã tới chưa.

**Vì sao ưu tiên này**: không có định tuyến thì câu trả lời ngắn thành sự vụ rác ở `NEED_INFO`, hoặc không đóng được phiếu.

**Kiểm thử độc lập**: tạo sự vụ có ba người báo qua bot giả lập; gửi câu trả lời ngắn từ từng khóa liên lạc; đọc hộp thư đi.

**Kịch bản chấp nhận**:

1. **AC-F16-11** — **Given** ba người báo một sự vụ qua ba khóa liên lạc, **When** sự vụ đổi trạng thái công khai, **Then** mỗi người nhận một tin qua kênh của mình, mang mã phiếu của chính mình.
2. **AC-F16-12** — **Given** một khóa liên lạc có sự vụ đang mở mà hệ thống vừa hỏi lại, **When** khóa đó gửi "CON", "con nguy hiem", "AN TOAN", "an toan roi" hoặc một số phần trăm, **Then** câu được ghi là câu trả lời của sự vụ đó, không đi qua bước gộp trùng và không tạo sự vụ mới; câu không khớp mẫu trả lời thì đi vào cổng như một tin mới.
3. **AC-F16-13** — **Given** khóa liên lạc có hai sự vụ đang mở, **When** gửi "AN TOAN", **Then** hệ thống hỏi lại kèm hai mã phiếu để người gửi chọn, không tự đóng sự vụ nào.
4. **AC-F16-14** — **Given** sự vụ đang xử lý (không ở `STALE`), **When** người báo trả lời "an toàn", **Then** sự vụ không đóng; nó mang bằng chứng "người dân báo đã an toàn" và vào hàng chờ duyệt để cán bộ gọi lại xác nhận.
5. **AC-F16-15** — **Given** sự vụ sang `CONFIRMED` sau khi gọi lại thành công, **When** hệ thống phản hồi, **Then** người báo nhận mẫu "cán bộ xã đã xác minh yêu cầu"; sự vụ chỉ có nhiều nguồn mà chưa gọi lại thì không nhận mẫu này.
6. **AC-F16-16** — **Given** đội báo không tiếp cận được (sự vụ qua `BLOCKED` về hàng đợi), **When** hệ thống phản hồi, **Then** người báo nhận mẫu "đang phân công lại đội", không có giờ đến.

---

### User Story 5 — Tin đi tới nơi dù kênh chập chờn, không gửi trùng [GĐ1] (Ưu tiên story: Trung bình)

**Vai trò người dùng**: người dân, người thân báo hộ

Kênh nhắn tin có thể lỗi tạm thời; SMS là đường còn lại khi mạng dữ liệu yếu. Người dân không được nhận cùng một tin ba
lần, cũng không được mất tin "đội đang tới".

**Vì sao ưu tiên này**: tăng độ tin cậy của tin trạng thái, nhưng demo không phụ thuộc vào nó, nên mức Trung bình.

**Kiểm thử độc lập**: chạy hàng đợi tin ra với bộ nối giả lập lỗi tạm thời, rồi lỗi hẳn; với kênh SMS giả lập.

**Kịch bản chấp nhận**:

1. **AC-F16-17** — **Given** bộ nối kênh lỗi tạm thời hai lần, **When** gửi tin "đội đang tới", **Then** tin được thử lại và tới nơi đúng một lần; mỗi lần đổi trạng thái công khai sinh tối đa một tin cho mỗi người báo.
2. **AC-F16-18** — **Given** người báo dùng kênh SMS, **When** gửi bất kỳ mẫu nào, **Then** bản tin là chữ không dấu, dài tối đa 160 ký tự, vẫn có mã phiếu và "112".
3. **AC-F16-19** — **Given** mẫu tin của nhà cung cấp nhắn tin chưa được duyệt hoặc bộ nối báo lỗi hẳn, **When** gửi, **Then** tin rơi về SMS nếu người báo có số; bàn trực thấy tin "chưa gửi được" khi không còn đường nào.

---

### User Story 6 — Hướng dẫn trong lúc chờ, hỏi pin, "lần cuối thấy" [GĐ1] (Ưu tiên story: Trung bình)

**Vai trò người dùng**: người dân, người thân báo hộ

Thời gian chờ đội có thể kéo dài nhiều giờ. Một câu hướng dẫn ngắn đã duyệt giúp người đang kẹt giữ an toàn và giữ pin
điện thoại. Biết pin còn bao nhiêu giúp bàn trực ưu tiên gọi lại trước khi máy tắt.

**Vì sao ưu tiên này**: cải tiến R2-5 đã chốt ở #2 và mục 6.3 của #13; không đổi mức ưu tiên nên mức Trung bình.

**Kiểm thử độc lập**: gửi tin có dấu hiệu nguy hiểm qua bot giả lập; trả lời câu hỏi pin; đọc hộp thư đi và chi tiết sự vụ.

**Kịch bản chấp nhận**:

1. **AC-F16-20** — **Given** sự vụ mới có luật tính mạng về ngập hay mắc kẹt và không có dấu hiệu sạt lở (đổi 24/12/2026, research R-12), **When** đã gửi tin xác nhận, **Then** người báo nhận mẫu hướng dẫn trong lúc chờ đã duyệt (lên chỗ cao, giữ pin, báo hiệu bằng vật sáng màu hoặc đèn), không có lời khuyên ngoài mẫu.
2. **AC-F16-21** — **Given** hệ thống hỏi "pin điện thoại còn bao nhiêu phần trăm", **When** người báo trả lời "15%", **Then** sự vụ ghi "lần cuối thấy" gồm giờ, phần trăm pin và vị trí nếu có; bàn trực thấy cờ "pin yếu" khi pin ≤ 20% `[Mục tiêu]`; mức ưu tiên không đổi.
3. **AC-F16-22** — **Given** người báo không trả lời câu hỏi pin, **When** quá 10 phút `[Mục tiêu]`, **Then** hệ thống không hỏi lại lần hai trong cùng sự vụ.

---

### User Story 7 — Bộ mẫu tin có phiên bản và người duyệt, chặn dò mã [GĐ1] (Ưu tiên story: Trung bình)

**Vai trò người dùng**: người dân; trưởng nhóm duyệt câu chữ (Vai A)

Câu chữ gửi người dân là cam kết của xã. Mỗi lần đổi câu phải có người duyệt và phải biết tin đã gửi dùng bản nào. Trang
tra cứu mở công khai nên phải chặn người thử hàng loạt mã.

**Vì sao ưu tiên này**: minh bạch theo Luật AI 134/2025 về nội dung do hệ thống tạo; không chặn demo nên mức Trung bình.

**Kiểm thử độc lập**: nạp bộ mẫu có một mẫu chưa duyệt; gửi; đọc nhật ký. Gọi tra cứu 30 lần trong một phút từ một thiết bị.

**Kịch bản chấp nhận**:

1. **AC-F16-23** — **Given** bộ mẫu có một mẫu chưa ghi người duyệt, **When** hệ thống định gửi mẫu đó, **Then** cổng chính sách trả "hỏi người" và tin không đi; mẫu đã duyệt thì nhật ký của tin ghi mã mẫu và phiên bản mẫu.
2. **AC-F16-24** — **Given** một thiết bị tra cứu hơn 10 mã khác nhau trong một phút `[Mục tiêu]`, **When** tra tiếp, **Then** nhận "Bạn tra cứu quá nhiều lần, thử lại sau ít phút. Khẩn cấp gọi 112." và không có trạng thái nào được trả trong thời gian khóa.

---

### Trường hợp biên (Edge Cases)

- **Sự vụ không có mã phiếu** (chưa tạo xong): không gửi tin nào; tin đầu tiên luôn là tin xác nhận của F05.
- **Người báo không để lại liên lạc** (form web không số): tin vẫn vào hộp thư đi để bàn trực thấy; người báo xem trạng
  thái qua trang tra cứu.
- **Sự vụ bị gộp vào sự vụ khác**: tra cứu mã cũ ra trạng thái của sự vụ đích (F05 biên nhận, GĐ1); GĐ0 mã cũ vẫn trỏ
  sự vụ cũ đã đóng vì gộp.
- **Sự vụ bị tách** (F09): GĐ0 người báo tin bị tách nhận mã mới bằng mẫu xác nhận; GĐ1 mã đi theo tin nên không cần mã mới.
- **Trả lời "an toàn" sau khi sự vụ đã `RESOLVED`**: không đổi gì, trả "Đã ghi nhận bạn an toàn trước đó".
- **Trả lời "còn nguy hiểm" sau khi sự vụ đã `RESOLVED`**: sự vụ đã đóng không mở lại được (trạng thái cuối theo F01);
  câu trả lời đi vào cổng như một tin mới và bàn trực thấy liên kết tới sự vụ cũ (AC-F16-25).
- **Trả lời "còn nguy hiểm" sau khi sự vụ bị bác bỏ (`REJECTED`)**: sự vụ về lại hàng chờ, như khi có tin mới mâu thuẫn
  với quyết định bác bỏ (I6).
- **Hai câu trả lời trái nhau trong một phút** ("an toàn" rồi "còn nguy hiểm"): câu sau thắng nếu sự vụ chưa đóng; nếu
  đã đóng thì tạo tin mới như trên.
- **Tin của sự vụ phát lại**: luôn kênh `replay`, không ra kênh thật (F04).
- **Mẫu thiếu khe hoặc thừa khe**: không gửi, ghi lỗi; không bao giờ gửi chuỗi chưa điền.
- **Giờ trên bàn trực và trên tin khác nhau**: tin không ghi giờ tuyệt đối; trang tra cứu ghi giờ cập nhật của máy chủ.
- **Tên sản phẩm trong dòng tin tự động**: dùng tên sản phẩm đã chốt; trong lúc hiến pháp chưa đổi tên, giữ chỗ giữ tên.

## Yêu cầu (Requirements) *(bắt buộc)*

### Yêu cầu chức năng (Functional Requirements)

- **FR-001** [GĐ0]: Mọi tin gửi người dân PHẢI dùng mẫu đã duyệt, có mã phiếu, nhãn tin tự động và số 112, và PHẢI đi qua
  cổng chính sách trước khi vào hộp thư đi (AC-F16-01, AC-F16-05).
- **FR-002** [GĐ0]: Tin có giờ đến KHÔNG ĐƯỢC gửi khi sự vụ chưa ở `EN_ROUTE`; mẫu "đã giao đội" KHÔNG ĐƯỢC có khe giờ đến
  (AC-F16-02, AC-F16-05).
- **FR-003** [GĐ0]: Tin của sự vụ phát lại KHÔNG ĐƯỢC giao cho bộ nối kênh thật (AC-F16-06).
- **FR-004** [GĐ0]: Tra cứu mã phiếu PHẢI chỉ trả mã, trạng thái công khai tiếng Việt và giờ cập nhật; PHẢI chấp nhận mã viết
  thường và khoảng trắng hai đầu (AC-F16-03, AC-F16-07).
- **FR-005** [GĐ0]: Người giữ mã phiếu PHẢI trả lời được "an toàn" hoặc "còn nguy hiểm" từ trang tra cứu. Ở `STALE`, "an
  toàn" được ghi vào nhật ký với tác nhân là người dân theo mã phiếu và đưa sự vụ vào danh sách gọi lại, cán bộ trực xác
  nhận thì mới sang `RESOLVED`; "còn nguy hiểm" đưa về `TRIAGED` qua hàm chuyển trung tâm. Câu trả lời của người dân không
  tự đóng sự vụ nào (AC-F16-04, AC-F16-08, AC-F16-09, AC-F16-10).
- **FR-006** [GĐ1]: Câu trả lời ngắn từ khóa liên lạc có sự vụ đang mở PHẢI được định tuyến về sự vụ đó, không qua bước gộp
  trùng; khi khóa có nhiều sự vụ mở, PHẢI hỏi lại thay vì đoán (AC-F16-12, AC-F16-13).
- **FR-007** [GĐ1]: Mỗi người báo PHẢI nhận tin trạng thái qua kênh của mình với mã phiếu của mình (AC-F16-11).
- **FR-008** [GĐ1]: Câu "an toàn" tới sự vụ không ở `STALE` PHẢI thành bằng chứng và đưa sự vụ vào hàng chờ duyệt, không
  đóng sự vụ (AC-F16-14).
- **FR-009** [GĐ1]: Hệ thống PHẢI gửi mẫu "đã xác minh" khi sự vụ sang `CONFIRMED` và mẫu "đang phân công lại" khi sự vụ qua
  `BLOCKED`; tin "đội đang tới" có giờ đến chỉ sau `EN_ROUTE`, ghi rõ là ước lượng (AC-F16-15, AC-F16-16).
- **FR-010** [GĐ1]: Tin ra PHẢI đi qua hàng đợi có thử lại, khóa chống gửi trùng theo người báo, sự vụ, mẫu và trạng thái;
  khi kênh chính lỗi hẳn PHẢI rơi về SMS nếu có số (AC-F16-17, AC-F16-19).
- **FR-011** [GĐ1]: Bản tin cho SMS PHẢI là chữ không dấu, tối đa 160 ký tự, giữ mã phiếu và "112" (AC-F16-18).
- **FR-012** [GĐ1]: Hệ thống PHẢI gửi mẫu hướng dẫn trong lúc chờ cho sự vụ có luật tính mạng về ngập hay mắc kẹt, KHÔNG
  gửi khi chỉ có sạt lở hay cấp cứu hoặc khi có dấu hiệu sạt lở (Vai A chốt 24/12/2026, research R-12); hỏi phần trăm pin tối đa một lần mỗi sự vụ, và ghi "lần cuối thấy" (giờ, pin, vị trí nếu có) mà không đổi mức ưu tiên (AC-F16-20,
  AC-F16-21, AC-F16-22).
- **FR-013** [GĐ1]: Bộ mẫu tin PHẢI có mã mẫu, phiên bản và người duyệt; mẫu chưa duyệt thì cổng chính sách trả "hỏi người";
  nhật ký mỗi tin ghi mã và phiên bản mẫu (AC-F16-23).
- **FR-014** [GĐ1]: Trang tra cứu PHẢI giới hạn số lần tra theo thiết bị để chặn dò mã (AC-F16-24).

### Thực thể chính (Key Entities)

- **Tin cho người dân (`CitizenMessage`)**: mã phiếu, khóa liên lạc, kênh, mã mẫu, nội dung tiếng Việt, nhãn tin tự động.
- **Mẫu tin (`MessageTemplate`) (mới), GĐ1**: mã mẫu, phiên bản, câu chữ có dấu, câu chữ không dấu cho SMS, danh sách khe,
  trạng thái được phép gửi, người duyệt, ngày duyệt.
- **Câu trả lời của người dân (`CitizenReply`) (mới)**: mã phiếu hoặc khóa liên lạc, loại câu trả lời (an toàn, còn nguy
  hiểm, phần trăm pin, chọn mã), giờ nhận, kênh.
- **Lần cuối thấy (`LastSeen`) (mới), GĐ1**: giờ, phần trăm pin, vị trí nếu có, nguồn; gắn với sự vụ, F38 dùng cho sổ hộ.
- **Lượt gửi (`DeliveryAttempt`) (mới), GĐ1**: tin, kênh, số lần thử, kết quả, khóa chống gửi trùng.

## Hợp đồng dữ liệu vào/ra

| Hướng | Hợp đồng | Trường dùng | Kiểm tra ngữ nghĩa |
|---|---|---|---|
| Vào | `Incident` | `state`, `ticket_code`, `requests[].contact_ref`, `requests[].channel` | Không gửi khi chưa có mã phiếu |
| Vào | `CitizenReply` (mới) | mã phiếu hoặc khóa liên lạc, loại, giờ, kênh | Loại thuộc tập cố định; phần trăm pin trong [0, 100] |
| Ra | `CitizenMessage` | `template_id`, `ticket_code`, `channel`, `contact_ref`, `body_vi`, `automated` | Chỉ mẫu đã duyệt; có nhãn tin tự động; không có khe giờ đến trước `EN_ROUTE` |
| Ra | `ProposedAction` | `action = GUI_TIN_DAN`, payload có mã mẫu, trạng thái sự vụ, danh sách khe | Đi qua cổng chính sách trước khi vào hộp thư đi |
| Ra | `PolicyVerdict` | `rule_id` (POL-002, POL-009), `verdict` | Chỉ `CHO_PHEP` mới vào hộp thư đi |
| Ra | `DecisionLogEntry` | `OUTBOX` (đã có), `STATE` khi người dân đóng hoặc mở lại phiếu, `CITIZEN:REPLY` (mới) | Không chứa số điện thoại thô |

## Trạng thái nghiệp vụ chạm tới

| Từ | Sang | Ai được làm | Ghi chú |
|---|---|---|---|
| `STALE` | `RESOLVED` | cán bộ trực hoặc người chỉ huy, sau khi gọi lại | Người dân trả lời "an toàn" chỉ đưa sự vụ vào danh sách gọi lại (AC-F16-04); đúng bảng chuyển của F01 |
| `STALE` | `TRIAGED` | người dân giữ mã phiếu hoặc khóa liên lạc của người báo | Câu trả lời "còn nguy hiểm" (AC-F16-08) |

F16 không đổi trạng thái nào khác; mọi tin trạng thái khác chỉ đọc trạng thái do F01, F13, F14, F15 đổi.

## Bất biến liên quan

| Mã | Cách F16 giữ | Kịch bản kiểm |
|---|---|---|
| AG3 | Mọi tin ra dùng mẫu đã duyệt và đi qua cổng chính sách POL-002, POL-009 | AC-F16-01, AC-F16-02, AC-F16-23 |
| AG6 | Tin và nhật ký chỉ mang khóa liên lạc, không mang số thô; tra cứu không trả thông tin người khác | AC-F16-03 |
| AG7 | Trang tra cứu và hai nút trả lời chạy OFFLINE; tin phát lại không ra kênh thật | AC-F16-06 |
| AG8 | Ngưỡng thời gian, pin, số lần tra chưa đo đều gắn nhãn mục tiêu | AC-F16-01, AC-F16-21, AC-F16-24 |
| I5 | Sự vụ báo hộ sang `STALE` được hỏi lại; câu trả lời của người báo đóng hoặc mở lại đúng đường | AC-F16-04, AC-F16-08 |
| I7 | Đóng và mở lại phiếu đi qua hàm chuyển trung tâm, có tác nhân | AC-F16-10 |

## Vai trò của LLM

- **LLM làm gì**: không gì. Tin gửi đi là mẫu điền khe; câu trả lời ngắn được nhận bằng quy tắc.
- **LLM KHÔNG làm gì**: không soạn tin cho người dân, không đọc câu trả lời để quyết đóng phiếu.
- **Khi LLM lỗi hoặc chậm**: F16 không bị ảnh hưởng.

## Hành động có hậu quả và người phê duyệt

| Hành động | Ai đề xuất | Ai phê duyệt | Luật chính sách | Ghi nhật ký |
|---|---|---|---|---|
| Gửi tin trạng thái cho người dân | hệ thống | Không cần, mẫu đã duyệt sẵn (Vai A duyệt bộ mẫu) | POL-002, POL-009 | `OUTBOX` |
| Báo an toàn ở `STALE` | người dân | Chính người báo (giữ mã hoặc khóa liên lạc) | — | `CITIZEN:REPLY` với tác nhân người dân |
| Đóng phiếu sau khi gọi lại (`STALE` → `RESOLVED`) | cán bộ trực, người chỉ huy | — | — | `STATE` với tác nhân cán bộ |
| Mở lại sự vụ khi người dân báo còn nguy hiểm (`STALE` → `TRIAGED`) | người dân | Chính người báo | — | `STATE` với tác nhân người dân |
| Đổi câu chữ một mẫu tin (GĐ1) | người viết mẫu | Vai A | POL-002 | Phiên bản mẫu trong tệp dữ liệu và trong `OUTBOX` |

## Hành vi theo chế độ vận hành

| Chế độ | Hành vi |
|---|---|
| ONLINE | Tin đi qua kênh của người báo; SMS dự phòng (GĐ1); trang tra cứu và hai nút trả lời chạy. |
| DEGRADED | Tin vào hàng đợi tin ra và thử lại có lùi (GĐ1); trang tra cứu vẫn chạy. |
| OFFLINE | Tin vào hộp thư đi để bàn trực thấy, không giao cho bộ nối kênh; trang tra cứu và hai nút trả lời chạy trên máy cục bộ. |

## Dữ liệu cá nhân

| Trường | Có phải dữ liệu cá nhân? | Lưu ở đâu | Ai được xem | Gửi ra nước ngoài? |
|---|---|---|---|---|
| Khóa liên lạc trong tin ra | Có thể (trỏ tới số thật) | Hộp thư đi, hàng đợi tin ra | Bộ nối kênh khi gửi | Chỉ qua bộ nối của kênh người dân đã dùng |
| Mã phiếu | Không tự thân; là khóa để xem trạng thái | Sự vụ, biên nhận | Người giữ mã | Không |
| Phần trăm pin, "lần cuối thấy" | Có, vị trí là dữ liệu nhạy cảm (theo #13 mục 6.3) | Sự vụ | Bàn trực, đội được giao | Không |
| Câu trả lời của người dân | Có thể | Nhật ký (`CITIZEN:REPLY` chỉ ghi loại, không ghi nguyên văn) | Bàn trực | Không |

## Tiêu chí thành công (Success Criteria) *(bắt buộc)*

### Kết quả đo được (Measurable Outcomes)

- **SC-001**: Khi phát lại S1 có lệnh duyệt và đội bấm "Nhận", 0 tin có số phút được gửi trước `EN_ROUTE` [Mục tiêu].
- **SC-002**: 100% sự vụ `EN_ROUTE` có tin "đội đang tới" trong hộp thư đi trong ≤ 60 giây [Mục tiêu].
- **SC-003**: Trả lời tra cứu không chứa trường nào ngoài mã, trạng thái công khai và giờ cập nhật [Mục tiêu].
- **SC-004** [GĐ1]: Trên bộ 30 câu trả lời ngắn tổng hợp, 100% được định tuyến đúng sự vụ hoặc được hỏi lại; 0 câu tạo sự
  vụ mới [Mục tiêu].
- **SC-005** [GĐ1]: Với bộ nối giả lập lỗi tạm thời 20% lượt gửi, 100% tin "đội đang tới" tới nơi đúng một lần [Mục tiêu].
- **SC-006** [GĐ1]: 100% bản tin SMS của mọi mẫu ≤ 160 ký tự, không dấu [Mục tiêu].

## Phụ thuộc

- F01 — Lõi miền: bảng chuyển `STALE → RESOLVED`, `STALE → TRIAGED`; hàm chuyển trung tâm (PR #17, nhánh `spec/F01-domain-state-machine`).
- F05 — Cổng tiếp nhận: mẫu xác nhận `TIEP_NHAN`, biên nhận từng lần tiếp nhận (GĐ1), bộ nối kênh và bản giả lập (PR #23, nhánh `spec/F05-multichannel-intake`).
- F18 — Luật chính sách: POL-002 (mẫu đã duyệt), POL-009 (không hứa giờ đến trước `EN_ROUTE`) (PR #19, nhánh `spec/F18-policy-guardian`).
- F03 — Bộ điều phối: thứ tự các bước trước khi gửi tin (PR #7, nhánh `spec/F03-supervisor-graph`).
- F04 — Trình phát lại: tin phản hồi của sự vụ phát lại mang kênh `replay` (PR #20).
- F09 — Gộp trùng: tách cụm và mã phiếu mới ở GĐ0 (PR #20).
- F10 — Bằng chứng: gọi lại thành công là căn cứ của "đã xác minh" (PR #20).
- F13 — Duyệt và ghi đè: hàng chờ duyệt nhận sự vụ có câu "an toàn" ở GĐ1 (PR #20).
- F14, F15 — Điều động, thẻ nhiệm vụ: các mốc `ASSIGNED`, `EN_ROUTE`, `BLOCKED` (PR #20; F15 ở PR #8).
- F23 — Tuyến tránh ngập: giờ đến ước lượng chỉ dùng sau `EN_ROUTE` (PR #20).
- F38 — Người không lên tiếng: dùng "lần cuối thấy" cho sổ trạng thái hộ (GĐ1, PR #22 thêm vào danh mục).
- Spec do người khác giữ (chỉ tham chiếu, không đặc tả lại ở đây; theo #2): F03 — PR #7 (nhánh `spec/F03-supervisor-graph`); F15 — PR #8 (nhánh `spec/F15-team-task-cards`).

## Ngoài phạm vi

- Tin xác nhận khi tiếp nhận và mã phiếu (F05); F16 chỉ dùng mẫu đó.
- Tài khoản Zalo chính thức, duyệt mẫu tin chủ động với nhà cung cấp, ứng dụng nhỏ trong Zalo (F30, GĐ2+). F16 GĐ1 chỉ có
  lớp kết nối và bản giả lập cho mẫu tin nhà cung cấp.
- Điểm danh an toàn hàng loạt do người có thẩm quyền kích hoạt (F32) và sổ trạng thái hộ (F38).
- Trợ lý trò chuyện phía người dân (F42, GĐ2+). F16 không trả lời tự do.
- Phát cảnh báo cho toàn dân: không làm (đề án mục 3.1).

## Giả định (Assumptions)

- Ngưỡng "pin yếu" mặc định 20%; Vai A chốt ở GĐ1.
- Khung giờ chờ trả lời câu hỏi pin mặc định 10 phút; không hỏi lại lần hai.
- Từ khóa trả lời: "CON", "con nguy hiem", "van con", "AN TOAN", "an toan", "da an toan", "an toan roi", thêm các câu Q5 ở research.md R-14; phần trăm pin dạng
  "15", "15%", "pin 15". Vai A duyệt danh sách ở GĐ1.
- Bản tin SMS dùng chung mẫu với bản có dấu, sinh bằng cách bỏ dấu và rút gọn đã duyệt sẵn, không cắt giữa câu.
- Tên sản phẩm trong dòng tin tự động đổi theo PR sửa hiến pháp (đổi tên); F16 không tự đổi.

## Hiện trạng (đối chiếu mã ngày 10/12/2026, commit c100e01)

Cập nhật 22/12/2026 (T054, Claude, Minh chưa rà): đối chiếu lại các dòng GĐ0 trên commit `929f23f` của `feat/khung-du-an`, chạy lại các kiểm thử bằng chứng (đều xanh). Các dòng GĐ1 đã đối chiếu ngày 19/12/2026.


| AC-ID | Trạng thái | Bằng chứng (tệp:dòng, tên kiểm thử) | Việc còn lại |
|---|---|---|---|
| AC-F16-01 | Đạt | Đội bấm "Nhận" thì tin `DOI_DANG_DEN` vào hộp thư đi ngay, mang mã phiếu của người báo: `backend/tests/test_citizen_feedback.py::test_en_route_message_sent` (đối chiếu 22/12/2026) | — |
| AC-F16-02 | Đạt | POL-009 chặn tin có khe giờ đến khi sự vụ chưa `EN_ROUTE` và ghi `POLICY:CHAN`: `backend/tests/policy/test_pol_009_no_eta_before_en_route.py::test_eta_before_en_route_blocked`; tin `DA_GIAO_DOI` lúc `ASSIGNED` không có số phút, đội bấm "Nhận" mới có `DOI_DANG_DEN`: `::test_no_eta_promise_before_en_route` (xanh trên fe1e9d8, 17/12) | — |
| AC-F16-03 | Đạt | Trả lời tra cứu chỉ có mã, trạng thái công khai và giờ cập nhật: `backend/tests/test_api.py::test_ticket_reply_has_only_public_fields` (đối chiếu 22/12/2026) | — |
| AC-F16-04 | Đạt | `backend/tests/test_citizen_feedback.py::test_citizen_safe_reply_on_stale_waits_for_callback` | T015, T020 |
| AC-F16-05 | Đạt | Tin `DA_GIAO_DOI` lúc `ASSIGNED` không có số phút; POL-009 chặn khe giờ đến trước `EN_ROUTE`: `backend/tests/test_citizen_feedback.py::test_assigned_message_has_no_eta`; đo lại R-07: 0 tin có số phút trước `EN_ROUTE` (đối chiếu 22/12/2026) | — |
| AC-F16-06 | Đạt | Tin của sự vụ phát lại chỉ nằm trong hộp thư đi, không giao cho bộ nối: `backend/tests/test_citizen_feedback.py::test_replay_messages_not_deliverable`; hàng đợi tin ra ghi sẵn `da_gui`: `backend/tests/test_outbound_queue.py::test_replay_messages_are_never_sent` (đối chiếu 22/12/2026) | — |
| AC-F16-07 | Đạt | Mã viết thường hoặc có khoảng trắng vẫn ra đúng sự vụ; mã không có trả câu tiếng Việt: `backend/tests/test_api.py::test_ticket_lookup_normalises_and_404_vi` (đối chiếu 22/12/2026) | — |
| AC-F16-08 | Đạt | `backend/tests/test_citizen_feedback.py::test_citizen_danger_reply_requeues_stale` | T016, T020 |
| AC-F16-09 | Đạt | Phía máy chủ: câu "an toàn" không đóng sự vụ nào, mã không có hoặc sự vụ không ở `STALE` thì người dân nhận câu trả về: `backend/tests/test_citizen_feedback.py::test_safe_reply_never_closes_active_incident`, `backend/tests/test_api.py::test_reply_endpoint_contract`; phía trang web: `web/e2e/citizen-reply.spec.ts` đã có trên nhánh tích hợp (đối chiếu 22/12/2026); Cập nhật 25/12 (Claude, Minh chưa rà): phía trang web, gồm câu báo lỗi có 112 khi mất mạng: `web/e2e/citizen-reply.spec.ts` | — |
| AC-F16-10 | Đạt | `backend/tests/test_citizen_feedback.py::test_citizen_safe_reply_on_stale_waits_for_callback` | T015, T020 |
| AC-F16-11 | Đạt | `backend/tests/test_citizen_feedback.py::test_each_reporter_gets_own_message`; mã của từng người báo giữ qua khởi động lại: `backend/tests/test_restart_resume.py::test_reporters_keep_their_ticket_codes_after_a_restart` (đối chiếu 19/12/2026, Claude, Minh chưa rà) | — |
| AC-F16-12 | Đạt | `backend/tests/test_reply_router.py::test_short_reply_routed_not_fused`; `backend/tests/test_reply_router.py::test_new_flood_report_is_not_a_short_reply` (đối chiếu 19/12/2026, Claude, Minh chưa rà) | — |
| AC-F16-13 | Đạt | `backend/tests/test_reply_router.py::test_two_open_incidents_ask_to_choose` chạy với bộ mẫu thật: Vai A duyệt `CHON_MA` ngày 19/12/2026; kiểm thử vẫn giữ đường mẫu chưa duyệt thì bộ định tuyến báo lỗi (đối chiếu 19/12/2026, Claude, Minh chưa rà) | — |
| AC-F16-14 | Đạt | `backend/tests/test_reply_router.py::test_safe_reply_on_active_goes_to_review`; `backend/tests/test_reply_router.py::test_safe_reply_while_team_en_route_flags_a_callback` (đối chiếu 19/12/2026, Claude, Minh chưa rà) | — |
| AC-F16-15 | Đạt | `backend/tests/test_citizen_feedback.py::test_confirmed_and_blocked_messages`; `backend/tests/test_citizen_feedback.py::test_multiple_sources_without_callback_do_not_send_confirmed`; `DA_XAC_MINH` đã duyệt trong bộ mẫu (19/12/2026), kiểm thử không còn duyệt tạm (đối chiếu 19/12/2026, Claude, Minh chưa rà) | — |
| AC-F16-16 | Đạt | `backend/tests/test_citizen_feedback.py::test_confirmed_and_blocked_messages`; mẫu không có số phút: `backend/tests/test_feedback_templates.py::test_status_templates_fill_only_the_ticket`; `PHAN_CONG_LAI` đã duyệt trong bộ mẫu (19/12/2026) (đối chiếu 19/12/2026, Claude, Minh chưa rà) | — |
| AC-F16-17 | Đạt | Bản bộ nhớ: thử lại có lùi, khóa chống gửi trùng, tới nơi đúng một lần (`backend/tests/test_outbound_queue.py::test_transient_failure_retried_once_delivered`); kho SQLite giữ hàng đợi qua lần tắt máy. Bản Postgres: tiến trình gửi dừng giữa chừng rồi chạy lại, mỗi tin tới nơi đúng một lần (`backend/tests/test_outbound_queue_pg.py::test_outbox_survives_restart_pg`); hai tiến trình không lấy cùng một dòng (`backend/tests/test_outbound_queue_pg.py::test_a_claim_is_atomic_and_skips_locked_rows_pg`). Đo SC-005: research.md R-11 (đối chiếu 22/12/2026, Claude, Minh chưa rà) | Tin vào hàng cùng giao dịch với lần đổi trạng thái của sự vụ: chờ kho sự vụ trên Postgres (F27) |
| AC-F16-18 | Đạt | `backend/tests/test_templates.py::test_every_template_sms_fits_160_ascii`; bộ nối SMS gửi bản này (`test_fallback_to_sms_then_undelivered`). Cách làm bản SMS Vai A duyệt ngày 19/12/2026; bộ nạp bộ mẫu từ chối bản SMS khác câu đã duyệt | T035, T040 |
| AC-F16-19 | Đạt | Rơi về SMS khi có số, `chua_gui_duoc` và `OUTBOX:FAILED` khi không (`backend/tests/test_outbound_queue.py::test_fallback_to_sms_then_undelivered`); bàn trực đọc `GET /api/outbox/delivery`. Giao diện `web/e2e/outbox-delivery.spec.ts` (30/12/2026). Dữ liệu giao hàng mô phỏng. | — |
| AC-F16-20 | Đạt | `backend/tests/test_citizen_feedback.py::test_wait_guidance_after_ack_for_life_threat`; không có dấu hiệu thì không gửi: `test_no_wait_guidance_without_life_threat` (đối chiếu 19/12/2026, Claude, Minh chưa rà); sạt lở, cấp cứu: `test_high_ground_advice_only_for_flood_without_landslide_signs` (24/12/2026, Claude, Minh chưa rà) | — |
| AC-F16-21 | Đạt | Câu trả lời "15%" ghi "lần cuối thấy" (giờ, pin), giao diện sự vụ có `last_seen.low_battery` khi pin ≤ 20%, mức ưu tiên và điểm không đổi: `backend/tests/test_reply_router.py::test_battery_reply_sets_last_seen_not_priority`; giữ qua lần khởi động: `backend/tests/store/test_store_contract.py::test_last_seen_keeps_one_row_per_incident` (đối chiếu 19/12/2026, Claude, Minh chưa rà). Giao diện giờ và pin: `web/e2e/detail-marks.spec.ts` (máy chủ thật, 02/01/2027, Claude, Minh chưa rà). | — |
| AC-F16-22 | Đạt | `backend/tests/test_citizen_feedback.py::test_battery_asked_at_most_once` (đối chiếu 19/12/2026, Claude, Minh chưa rà) | — |
| AC-F16-23 | Đạt | Bộ mẫu `data/reference/mau-tin-nguoi-dan.toml` có phiên bản và người duyệt; mẫu thiếu người duyệt thì POL-002 trả "hỏi người", hộp thư đi không có tin: `backend/tests/test_templates.py::test_unapproved_template_needs_human`; bản ghi `OUTBOX` có `template_version`: `test_approved_template_logs_id_and_version`; khác phiên bản đã duyệt: `backend/tests/policy/test_pol_002_citizen_template.py::test_message_from_another_template_version_needs_human` (đối chiếu 19/12/2026, Claude, Minh chưa rà) | — |
| AC-F16-24 | Đạt | `backend/tests/test_ticket_ratelimit.py::test_ticket_bruteforce_locked` (T050, T053 của hieuhcod0904) (đối chiếu 19/12/2026, Claude, Minh chưa rà) | — |
| AC-F16-25 | Đạt | Cập nhật 25/12 (Claude, Minh chưa rà): `backend/tests/test_citizen_feedback.py::test_still_in_danger_after_closing_opens_a_new_incident`, `backend/tests/test_citizen_feedback.py::test_pressing_still_in_danger_twice_makes_one_new_message`, `backend/tests/test_citizen_feedback.py::test_new_message_is_read_like_the_original`; trên trình duyệt với máy chủ thật: `web/e2e/citizen-reply-closed.spec.ts` | — |
| AC-F16-26 | Đạt | Cập nhật 25/12 (Claude, Minh chưa rà): `backend/tests/test_citizen_feedback.py::test_reply_before_the_incident_exists_is_kept`, `backend/tests/test_citizen_feedback.py::test_last_of_two_opposite_replies_wins`, `backend/tests/test_restart_resume.py::test_a_safe_reply_given_while_waiting_survives_a_restart` | — |

Ghi chú đối chiếu:

- Đọc mã ở `backend/` và `web/` của nhánh `speckit/nen-mau-va-linter` (commit c100e01). Không chạy kiểm thử trong phiên
  viết spec.
- `backend/tests/policy/test_pol_002_citizen_template.py::test_template_slots_enforced` dùng khe `eta` của `DA_GIAO_DOI`;
  khi bỏ khe này phải đổi kiểm thử sang một mẫu khác có khe.
- F18 (PR #19) đã nhận phần sửa dùng chung: F18-T021 viết kiểm thử `test_no_eta_promise_before_en_route`, F18-T023 thêm
  POL-009 và bỏ khe giờ đến khỏi `DA_GIAO_DOI`, ghi rõ "câu chữ mẫu do F16 chốt". F16 không làm lại hai việc này; F16 chỉ
  chốt câu chữ (mục Clarifications) và kiểm thử mẫu mới (xem tasks.md).
