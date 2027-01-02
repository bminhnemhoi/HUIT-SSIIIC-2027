# F19 — Chế độ vận hành ONLINE, DEGRADED, OFFLINE

**Mã tính năng**: F19
**Mô-đun**: M2, M3
**Giai đoạn**: GĐ0 + GĐ1
**Cỡ**: M
**Vai phụ trách**: Vai B (Backend và điều phối), phối hợp Frontend và bản đồ
**Nhánh spec**: `spec/F19-operating-modes`
**Thư mục**: `specs/019-operating-modes/`
**Ngày tạo**: 10/12/2026
**Trạng thái**: Nháp
**Người soạn**: Hiếu Yuto (@yuutosolonely), chủ spec theo #13 mục 10; bản nháp do trợ lý AI soạn, PR #10
**Đầu vào**: `docs/FEATURES.md` mục 3, F19; hiến pháp `.specify/memory/constitution.md` (nguyên tắc VII, VIII); ADR-0006; `docs/kien-truc/README.md` mục 7

## Tóm tắt

Hệ thống có một trạng thái chế độ vận hành toàn cục: ONLINE, DEGRADED hoặc OFFLINE. Mỗi chế độ quy định mô hình trích xuất (đám mây hay cục bộ), nguồn dữ liệu môi trường (trực tiếp hay lưu sẵn) và các kênh còn dùng, theo thứ tự xuống cấp định sẵn, với nhãn chế độ luôn hiện trên giao diện. Ở GĐ0 lát cắt demo chạy trọn khi rút mạng; ở GĐ1 người có thẩm quyền đổi chế độ bằng công tắc tay và hệ thống tự phát hiện mất kết nối. Dịch vụ bên thứ ba (gợi ý địa chỉ, thời gian di chuyển) chỉ chạy ở ONLINE.

## Clarifications

### Phiên 2026-12-10

Ba câu dưới đây là giả định mặc định chốt khi lập plan, theo chỉ định của Tiến ở #2 (làm plan ngay, chỗ spec cần sửa
thì sửa trong cùng PR). Tiến hoặc Minh đổi được bằng góp ý trên PR #10; đổi thì sửa research.md mục R1 và các việc liên
quan trong tasks.md. Ngày 11/12 Tiến đã xác nhận cả ba câu với vai chủ spec, không đổi; câu 3 chốt sau khi T005 có
số đo ([PR #10](https://github.com/bminhnemhoi/HUIT-SSIIIC-2027/pull/10#issuecomment-7596345321)).

- H: Ai được đổi chế độ, theo hướng nào? → Đ: Phương án B. Hạ chế độ (ONLINE → DEGRADED → OFFLINE) là hướng an toàn vì
  bớt đường dữ liệu đi ra ngoài: `truc_xa`, `chi_huy`, `quan_tri` được hạ. Nâng chế độ mở đường gửi văn bản đã che lên
  đám mây nên chỉ `chi_huy` hoặc `quan_tri` được nâng. `doi_truong` không đổi chế độ. Tác nhân hệ thống chỉ được hạ
  (GĐ1, User Story 4). Mọi lần đổi cần lý do. Căn cứ: AG3, AG6; vai `truc_xa`, `chi_huy`, `doi_truong` mà các spec
  F01, F02, F18 đang dùng; mã vai có sẵn ở `backend/src/cuunan/domain/enums.py:124-128`.
- H: DEGRADED ở GĐ0 nghĩa là gì? → Đ: Phương án A. GĐ0 giữ như mã hiện tại: mô hình đám mây nhỏ sau khi che, không
  leo lên mô hình lớn, dữ liệu môi trường lưu sẵn. Phân đường theo độ dài tin (đám mây cho tin ngắn, cục bộ cho phần
  còn lại) làm ở GĐ1 (User Story 5), ngưỡng chọn bằng số đo. Căn cứ: README mục 8.1 D8 (demo 12/12 chạy OFFLINE nên
  DEGRADED không xuất hiện trong buổi demo); chưa có số đo độ dài tin.
- H: Nếu mô hình cục bộ không đạt 60 giây mỗi tin trên laptop demo thì sao? → Đ: Mô hình ghim theo D5 của README
  (mô hình nhỏ; mô hình lớn hơn chỉ khi laptop có từ 16 GB RAM). Nếu tin chưa có trong bộ đệm vẫn quá 60 giây thì áp
  phương án B: giữ mô hình, nói rõ tốc độ khi trình diễn và chỉ chạy 1 đến 2 tin trực tiếp, các tin còn lại lấy từ bộ
  đệm có nhãn `cached`. Căn cứ: ADR-0006; README mục 8.1 D5.
- H: Khi hệ thống đã tự hạ về OFFLINE thì nhịp kiểm tra kết nối có chạy tiếp không? → Đ: Có, nếu chính nhịp kiểm tra
  đã hạ chế độ; nếu người chọn OFFLINE thì không. Nhịp này chỉ tới địa chỉ kiểm tra đã cấu hình, không mang dữ liệu nào,
  và là kết nối ra ngoài duy nhất được phép ở OFFLINE. Căn cứ: Tiến hỏi ở PR #38 (F34, câu Q3); không dò tiếp thì hệ
  thống không bao giờ biết đã có lại mạng, và đề nghị nâng lại của AC-F19-14 không xảy ra được.
- H: Công tắc chế độ có nhận tác nhân hệ thống `drill-script` của phòng diễn tập (F35) không? → Đ: Nhận, chỉ khi chạy ở
  phòng diễn tập (`run_mode == drill`): được hạ và giữ chế độ, không được nâng. Nâng chế độ luôn do người, và đó chính là
  việc học viên cần tập; kịch bản muốn có lại mạng thì tiêm qua hàm dò giả (T022) để bàn trực đề nghị nâng. Ngoài phòng
  diễn tập, tác nhân này bị chặn ở mọi hướng. Căn cứ: Tiến hỏi ở PR #39 (F35, T003, T044); AC-F19-14.
- H: Ở OFFLINE, các kênh GĐ2+ chạy hoàn toàn trong mạng của xã có được dùng không? → Đ: Được. SMS qua modem cục bộ của
  nút biên xã (F30, F34) và tổng đài nội bộ cùng mạng với hệ thống (F31) là thiết bị trong mạng của xã, không phải kết
  nối Internet, nên không trái FR-005. Kênh đi qua Internet (tài khoản nhắn tin chính thức, nhà cung cấp SMS, tổng đài ở
  xa) dừng nhận và gửi; tin ra ở trạng thái "chờ gửi". Ở DEGRADED, hàng gửi ưu tiên tin của sự vụ P1 (F30) và bot thoại
  giảm số phiên theo năng lực máy (F31). Căn cứ: Tiến hỏi ở PR #35 (F30) và #36 (F31).

## Kịch bản người dùng và kiểm thử (User Scenarios & Testing) *(bắt buộc)*

### User Story 1 — Bàn trực chạy hết kịch bản khi rút mạng [GĐ0] (Ưu tiên story: Cao)

**Vai trò người dùng**: người điều khiển demo; cán bộ trực bàn xã (`truc_xa`)

Trong buổi demo, mạng hội trường có thể chập chờn. Người điều khiển demo rút mạng và kịch bản vẫn chạy hết, trung thực về nguồn của từng kết quả.

**Vì sao ưu tiên này**: Bất biến AG7 và nguyên tắc VII: lát cắt demo phải chạy đầu–cuối khi không có mạng. Đây là điểm thuyết phục nhất về tính sẵn sàng cho vùng lũ.

**Kiểm thử độc lập**: Bật OFFLINE, chặn mọi kết nối ra ngoài, phát S1, rồi duyệt từng kết quả để xem nhãn.

**Kịch bản chấp nhận**:

1. **AC-F19-01** — **Given** bật OFFLINE và rút mạng, **When** phát S1 đầu–cuối, **Then** lát cắt chạy hết không lỗi và mọi kết quả mô hình mang nhãn `cached`, `live` hoặc `rules`.
2. **AC-F19-04** — **Given** OFFLINE, **When** hệ thống chạy, **Then** không có kết nối nào tới dịch vụ ngoài mạng nội bộ được thiết lập (kiểm bằng cách chặn mạng và đếm lời gọi), trừ nhịp kiểm tra kết nối khi chính nhịp này đã hạ chế độ (FR-005).
3. **AC-F19-05** — **Given** mạng bị rút giữa chừng khi đang chạy ONLINE, **When** một lời gọi mô hình đám mây thất bại, **Then** tin không bị mất, hệ thống rơi về mô hình cục bộ hoặc bộ quy tắc, nhãn nguồn phản ánh đúng đường đã dùng và việc rơi được ghi nhật ký.

---

### User Story 2 — Tin chưa có trong bộ đệm vẫn xử lý được khi OFFLINE [GĐ0] (Ưu tiên story: Cao)

**Vai trò người dùng**: người điều khiển demo; giám khảo (nhắn thử)

Giám khảo nhắn một tin mới chưa từng có trong bộ đệm khi đang OFFLINE. Hệ thống phải xử lý được bằng mô hình cục bộ và nói rõ đó là kết quả trực tiếp, chậm hơn.

**Vì sao ưu tiên này**: Đây là khoảnh khắc "giám khảo nhắn một tin" của buổi demo; nếu hệ thống chỉ trả kết quả lưu sẵn thì mất tính thuyết phục.

**Kiểm thử độc lập**: Ở OFFLINE, gửi một tin chưa có trong bộ đệm trên máy demo, đo thời gian và kiểm tra nhãn.

**Kịch bản chấp nhận**:

1. **AC-F19-02** — (tiêu chí gốc 2 của F19) **Given** OFFLINE và một tin chưa có trong bộ đệm, **When** tin đến, **Then** được trích xuất bằng mô hình cục bộ trong ≤ 60 giây `[Mục tiêu]` và giao diện hiện nhãn `live` cùng `OFFLINE`.
2. **AC-F19-11** — **Given** mô hình cục bộ không khả dụng hoặc quá thời gian, **When** tin đến, **Then** hệ thống rơi về bộ quy tắc, nhãn là `rules`, tin vẫn vào hàng đợi và có ghi lý do.
3. **AC-F19-12** — **Given** một tin đã được xử lý bằng mô hình cục bộ, **When** cùng nội dung tới lần hai, **Then** kết quả lấy từ bộ đệm với nhãn `cached`.
4. **AC-F19-13** — **Given** tin viết không dấu hoặc dùng tên xã cũ trước 1/7/2025 chưa có trong bộ đệm ("cuu voi nuoc len toi mai nha"), **When** tin đến ở OFFLINE, **Then** vẫn được xử lý theo AC-F19-02 hoặc AC-F19-11 và không bị bỏ.

---

### User Story 3 — Người có thẩm quyền đổi chế độ bằng công tắc tay [GĐ1] (Ưu tiên story: Cao)

**Vai trò người dùng**: người chỉ huy (`chi_huy`); quản trị viên (`quan_tri`); cán bộ trực bàn xã (`truc_xa`, chỉ được hạ chế độ theo làm rõ 1)

Cán bộ có thẩm quyền hoặc người điều khiển demo đổi chế độ khi cần, thấy ngay kết quả trên giao diện, và việc đổi được ghi lại.

**Vì sao ưu tiên này**: Đổi chế độ thay đổi dữ liệu có đi ra ngoài hay không (ONLINE cho phép gửi văn bản đã che lên đám mây), nên không thể để chỉ là một biến cấu hình sửa tay. Story này để GĐ1: buổi demo 12/12 chạy cố định ở OFFLINE (README mục 8.1 D8) và các việc trước giờ đóng băng mã đã kín (README mục 4.1).

**Kiểm thử độc lập**: Đổi chế độ từ giao diện bằng các tài khoản vai trò khác nhau, kiểm tra quyền, nhãn trên giao diện và nhật ký.

**Kịch bản chấp nhận**:

1. **AC-F19-06** — **Given** hệ thống đang chạy ở một chế độ, **When** người có quyền đổi sang chế độ khác, **Then** nhãn chế độ trên mọi màn hình cập nhật ≤ 2 giây `[Mục tiêu]` và nhật ký có đúng một bản ghi gồm ai đổi, từ chế độ nào sang chế độ nào, lúc nào.
2. **AC-F19-07** — **Given** người không có quyền đổi chế độ, **When** cố đổi, **Then** bị từ chối, chế độ không đổi, nhật ký ghi lần thử. Quyền theo hướng đổi ở làm rõ 1.
3. **AC-F19-08** — **Given** đổi sang OFFLINE khi đang có tin chờ gọi mô hình đám mây, **When** chế độ đổi, **Then** các tin đó không bị mất mà được xử lý bằng đường còn dùng được ở OFFLINE.
4. **AC-F19-09** — **Given** hai người đổi chế độ gần như cùng lúc, **When** cả hai lệnh tới, **Then** kết quả cuối cùng rõ ràng, cả hai lần đổi đều có bản ghi nhật ký.
5. **AC-F19-10** — **Given** khởi động lại hệ thống, **When** hệ thống lên, **Then** chế độ khởi đầu là chế độ cấu hình mặc định (OFFLINE), không phải chế độ cuối cùng trước khi tắt, và nhãn hiển thị đúng.

---

### User Story 4 — Tự chuyển chế độ khi mất kết nối [GĐ1] (Ưu tiên story: Trung bình)

**Vai trò người dùng**: cán bộ trực bàn xã (`truc_xa`); người chỉ huy (`chi_huy`)

Ở Chung kết, hệ thống tự phát hiện mất mạng và hạ chế độ, không đợi người bấm, và không "nhấp nháy" khi mạng chập chờn.

**Vì sao ưu tiên này**: Cần cho kịch bản diễn tập rút mạng ở Chung kết, nhưng không chặn demo 12/12.

**Kiểm thử độc lập**: Giả lập mất kết nối ra ngoài và theo dõi chế độ cùng nhật ký.

**Kịch bản chấp nhận**:

1. **AC-F19-03** — (tiêu chí gốc 3 của F19) **Given** nhịp kiểm tra kết nối thất bại ba lần liên tiếp ở GĐ1, **When** hệ thống phát hiện, **Then** tự chuyển sang DEGRADED hoặc OFFLINE và ghi nhật ký.
2. **AC-F19-14** — **Given** mạng chập chờn (lúc có lúc mất), **When** nhịp kiểm tra thay đổi liên tục, **Then** hệ thống không đổi chế độ liên tục; chỉ quay lại chế độ cao hơn sau một khoảng ổn định đã cấu hình và có người xác nhận.
3. **AC-F19-15** — **Given** hệ thống tự hạ chế độ, **When** bàn trực nhìn giao diện, **Then** thấy rõ chế độ hiện tại, lý do và thời điểm chuyển.

---

### User Story 5 — DEGRADED có hành vi rõ ràng [GĐ1] (Ưu tiên story: Trung bình)

**Vai trò người dùng**: cán bộ trực bàn xã (`truc_xa`)

Khi mạng yếu (chỉ có 4G), hệ thống dùng đám mây cho phần nhẹ và cục bộ cho phần còn lại, thay vì "tất cả hoặc không gì".

**Vì sao ưu tiên này**: Phản ánh đúng thực tế vùng lũ; nhưng cần số đo để chọn ngưỡng.

**Kiểm thử độc lập**: Ở DEGRADED, gửi cả tin ngắn và tin dài, kiểm tra tin nào đi đường nào.

**Kịch bản chấp nhận**:

1. **AC-F19-16** — **Given** DEGRADED, **When** có tin ngắn và tin dài, **Then** mỗi tin đi đúng đường theo ngưỡng độ dài ở làm rõ 2 và nhãn nguồn phản ánh đúng.

---

### User Story 6 — Dịch vụ bên thứ ba chỉ chạy ở ONLINE [GĐ1] (Ưu tiên story: Trung bình)

**Vai trò người dùng**: cán bộ trực bàn xã (`truc_xa`); người dân (gõ địa chỉ trên biểu mẫu)

Gợi ý địa chỉ và tính thời gian di chuyển bằng dịch vụ của bên thứ ba chỉ được gọi khi chế độ là ONLINE; ở DEGRADED và OFFLINE hệ thống dùng dữ liệu tính sẵn.

**Vì sao ưu tiên này**: Mục này nằm trong kế hoạch chung (idea thống nhất #13 mục 6.3 và 10: dịch vụ định vị chỉ chạy ở ONLINE, demo 12/12 vẫn tắt). Giữ đúng AG6 và AG7: không gửi dữ liệu cá nhân thật ra ngoài và demo chạy được khi không có mạng.

**Kiểm thử độc lập**: Bật từng chế độ, gõ một địa chỉ và yêu cầu tính thời gian di chuyển, đếm số lời gọi ra ngoài.

**Kịch bản chấp nhận**:

1. **AC-F19-17** — **Given** chế độ DEGRADED hoặc OFFLINE, **When** có yêu cầu gợi ý địa chỉ hoặc tính thời gian di chuyển, **Then** không có lời gọi nào tới dịch vụ bên thứ ba và hệ thống dùng dữ liệu tính sẵn.
2. **AC-F19-18** — **Given** chế độ ONLINE và dịch vụ bên thứ ba chưa được bật trong cấu hình, **When** có yêu cầu như trên, **Then** vẫn không có lời gọi nào (mặc định tắt; demo 12/12 tắt), và gợi ý vị trí chỉ là ứng viên để cán bộ chọn, hệ thống không tự áp.

---

### Trường hợp biên (Edge Cases)

- Cấu hình yêu cầu ONLINE nhưng không có khóa hay máy khách đám mây: hệ thống chạy như không có mô hình đám mây, nhãn chế độ nói rõ "ONLINE (không có mô hình đám mây)", không im lặng giả vờ ONLINE.
- Bộ đệm bị lỗi thời sau khi đổi lời nhắc hoặc mô hình: không dùng nhầm kết quả cũ; khóa bộ đệm đổi theo phiên bản (đã có theo ADR-0006).
- Chuyển OFFLINE đúng lúc quá tải: hệ thống được phép chậm hơn nhưng KHÔNG ĐƯỢC bỏ tin và KHÔNG ĐƯỢC tắt bất biến an toàn.
- Mô hình cục bộ chạy quá chậm trên máy yếu (demo): hệ thống hiển thị thời gian chờ ước tính thay vì treo giao diện.
- Văn bản có số điện thoại hoặc email lọt qua bước che ở ONLINE: Policy chặn lời gọi đám mây và tin rơi về bộ quy tắc (đã có POL-003); mọi chế độ đều giữ nguyên quy tắc này.
- Người dùng tưởng nhãn `cached` là kết quả trực tiếp: giao diện PHẢI phân biệt rõ `live`, `cached`, `rules` bằng chữ, không chỉ bằng màu.

## Yêu cầu (Requirements) *(bắt buộc)*

### Yêu cầu chức năng (Functional Requirements)

- **FR-001**: Hệ thống PHẢI có một trạng thái chế độ vận hành toàn cục, một trong ONLINE, DEGRADED, OFFLINE, và mọi thành phần PHẢI đọc cùng một giá trị. (AC-F19-01)
- **FR-002**: Mỗi chế độ PHẢI quy định rõ mô hình trích xuất được dùng, nguồn dữ liệu môi trường (trực tiếp hay lưu sẵn) và các kênh còn dùng, theo bảng "Hành vi theo chế độ vận hành"; thứ tự xuống cấp PHẢI định sẵn và theo kiến trúc. (AC-F19-05, AC-F19-16)
- **FR-003**: Ở GĐ1, một người có thẩm quyền PHẢI đổi được chế độ bằng công tắc tay trên giao diện và qua giao diện lập trình, không cần khởi động lại. (AC-F19-06)
- **FR-004**: Mỗi lần đổi chế độ (tay hay tự động) PHẢI sinh đúng một bản ghi nhật ký chứa chế độ cũ, chế độ mới, người hoặc tác nhân đổi và lý do; đổi chế độ được coi là hành động có hậu quả và PHẢI đi qua cổng chính sách. Quyền theo hướng đổi ở làm rõ 1. (AC-F19-06, AC-F19-07, AC-F19-09)
- **FR-005**: Ở OFFLINE hệ thống KHÔNG ĐƯỢC thiết lập kết nối nào ra ngoài mạng nội bộ, trừ nhịp kiểm tra kết nối không mang dữ liệu khi chính nhịp này đã hạ chế độ (người chọn OFFLINE thì không có cả nhịp này); PHẢI chạy trọn lát cắt S1 bằng mô hình cục bộ, bộ đệm và bộ quy tắc. (AC-F19-01, AC-F19-04)
- **FR-006**: Mọi kết quả của mô hình PHẢI mang nhãn nguồn `live`, `cached` hoặc `rules` và mọi màn hình PHẢI hiện nhãn chế độ toàn cục; nhãn PHẢI bằng chữ, nhìn thấy được. (AC-F19-02, AC-F19-12)
- **FR-007**: Chế độ KHÔNG ĐƯỢC làm tắt bất biến an toàn: phê duyệt của người, cổng chính sách, nhật ký chuỗi băm và việc không gửi dữ liệu cá nhân thô ra bên ngoài PHẢI đúng ở cả ba chế độ.
- **FR-008**: Khi lời gọi mô hình đám mây thất bại, hệ thống KHÔNG ĐƯỢC bỏ tin; PHẢI rơi về đường còn dùng được theo thứ tự định sẵn và ghi nhật ký lý do. (AC-F19-05, AC-F19-11)
- **FR-009**: Khi chế độ đổi, các tin đã nhận nhưng chưa xử lý xong PHẢI được xử lý tiếp theo chế độ mới; tin đã xử lý không bị xử lý lại. (AC-F19-08)
- **FR-010**: Khi khởi động, chế độ PHẢI là chế độ cấu hình mặc định; nhãn PHẢI phản ánh đúng chế độ hiệu lực, kể cả khi chế độ được yêu cầu không đạt được (ví dụ thiếu mô hình đám mây). (AC-F19-10)
- **FR-011**: Ở GĐ1, hệ thống PHẢI tự phát hiện mất kết nối bằng nhịp kiểm tra và tự hạ chế độ sau ba lần thất bại liên tiếp; PHẢI có cơ chế chống đổi liên tục và việc quay lại chế độ cao hơn PHẢI do người xác nhận. [GĐ1] (AC-F19-03, AC-F19-14, AC-F19-15)
- **FR-012**: Bộ đệm kết quả mô hình PHẢI có thể dựng sẵn từ một lần chạy có mô hình thật, lưu cùng bộ dữ liệu demo (chỉ chứa dữ liệu tổng hợp, không dữ liệu cá nhân) và PHẢI mang nhãn rõ khi dùng. (AC-F19-12)
- **FR-013**: Mọi chỉ tiêu số trong spec này gắn nhãn `[Mục tiêu]` cho tới khi đo trên máy demo và tập kiểm thử đóng băng (AG8). (AC-F19-02)
- **FR-014**: Dịch vụ của bên thứ ba (gợi ý địa chỉ, tính thời gian di chuyển) PHẢI chỉ được gọi ở ONLINE và chỉ khi được bật trong cấu hình (mặc định tắt); ở DEGRADED và OFFLINE PHẢI dùng dữ liệu tính sẵn; kết quả gợi ý vị trí chỉ là ứng viên để cán bộ chọn. [GĐ1] (AC-F19-17, AC-F19-18)
- **FR-015**: Chế độ hiệu lực tại mọi bản ghi nhật ký PHẢI suy ra được từ chuỗi: một bản ghi khi khởi động và một bản ghi cho mỗi lần đổi; bản ghi trích xuất PHẢI mang chế độ đã dùng. Phần ghi chế độ vào nhật ký mà F02 để lại cho F19 nằm ở yêu cầu này. [GĐ1] (AC-F19-06, AC-F19-10)

### Thực thể chính (Key Entities)

- **Chế độ vận hành**: giá trị toàn cục (ONLINE, DEGRADED, OFFLINE), cùng thời điểm và nguyên nhân của lần đổi gần nhất.
- **Lần đổi chế độ**: bản ghi ai đổi, từ gì sang gì, vì sao, tay hay tự động.
- **Nhịp kiểm tra kết nối** (GĐ1): chuỗi kết quả kiểm tra liên tiếp dùng để quyết định hạ chế độ.
- **Bộ đệm kết quả mô hình**: kết quả trích xuất đã có, khóa theo phiên bản lời nhắc, mô hình và văn bản đã che.

## Hợp đồng dữ liệu vào/ra

| Hướng | Hợp đồng | Trường dùng tới | Validator ngữ nghĩa cần có |
|---|---|---|---|
| Vào | `RawMessage` | văn bản đã che, kênh | không còn số điện thoại hay email thô trước khi gọi đám mây |
| Ra | `ExtractedRequest` | nhãn nguồn (`live`, `cached`, `rules`), mô hình, lỗi nếu rơi đường | nhãn nguồn phản ánh đúng đường đã dùng |
| Ra | `TriageDecision` | nhãn nguồn của kết quả | như trên |
| Vào | `ProposedAction` | loại `GOI_LLM_DAM_MAY`, tác nhân, nội dung | chỉ được phép ở ONLINE và DEGRADED sau khi che |
| Vào | `ProposedAction` (loại mới `DOI_CHE_DO`, GĐ1) | tác nhân, vai, chế độ cũ và mới, lý do | POL-013: quyền theo hướng đổi (làm rõ 1), lý do bắt buộc |
| Ra | `PolicyVerdict` | POL-003, kết luận | chặn thì tin rơi về quy tắc |
| Ra | `DecisionLogEntry` | lần đổi chế độ, lần rơi đường | đúng một bản ghi cho mỗi lần đổi |
| Ra | Lần đổi chế độ (mới, GĐ1) | chế độ cũ và mới, người đổi, lý do | chỉ vai trò được phép (làm rõ 1); đổi kiểu so rồi đặt theo chế độ cũ |

## Trạng thái nghiệp vụ chạm tới

Tính năng không đổi trạng thái sự vụ.

Tính năng quản lý một trạng thái toàn cục (chế độ vận hành) và ảnh hưởng tới đường xử lý của bước trích xuất.

## Bất biến liên quan

| Mã | Tính năng giữ bất biến thế nào | Kịch bản chứng minh |
|---|---|---|
| AG6 | Không gửi dữ liệu cá nhân thật ra bên ngoài; OFFLINE không có kết nối ngoài; dịch vụ bên thứ ba chỉ ở ONLINE | AC-F19-04, AC-F19-17 |
| AG7 | Demo chạy được khi không có mạng; mọi kết quả có nhãn `live`, `cached` hoặc `rules` | AC-F19-01, AC-F19-02 |
| AG3 | Đổi chế độ là hành động có hậu quả, đi qua cổng chính sách và có người chịu trách nhiệm | AC-F19-06, AC-F19-07 |
| AG8 | Mọi số chưa đo gắn nhãn `[Mục tiêu]` | AC-F19-02 |

## Vai trò của LLM

- **LLM làm**: trích xuất trường có kiểu, theo đường do chế độ quy định (đám mây ở ONLINE và DEGRADED, cục bộ hoặc bộ đệm ở OFFLINE); đầu ra qua kiểm tra cấu trúc và ngữ nghĩa (F03).
- **LLM không làm**: không quyết định đổi chế độ (người hoặc nhịp kiểm tra tất định); không chọn mô hình nhỏ hay lớn (ngưỡng tin cậy và chế độ do mã quyết định).
- **Khi LLM hỏng hoặc vắng**: rơi về bộ quy tắc, nhãn `rules`, ghi lý do; tin vẫn vào hàng đợi.

## Hành động có hậu quả và người phê duyệt

| Hành động | Vai trò phê duyệt | Điểm dừng chờ duyệt | Mã luật chính sách | Bản ghi nhật ký |
|---|---|---|---|---|
| Đổi chế độ bằng tay (loại hành động mới `DOI_CHE_DO`, GĐ1) | Hạ: `truc_xa`, `chi_huy`, `quan_tri`; nâng: `chi_huy`, `quan_tri` (làm rõ 1) | Người thao tác chính là bên quyết, có hộp xác nhận và ô lý do | POL-013 (mới, số tạm theo sổ `docs/POLICY.md`) | `MODE:DOI`: người đổi, chế độ cũ và mới, lý do |
| Gọi mô hình đám mây (`GOI_LLM_DAM_MAY`), ở ONLINE và DEGRADED | Tự động sau khi che dữ liệu cá nhân | Không cần | POL-003 | kết luận của luật |
| Tự hạ chế độ (GĐ1) | Tác nhân hệ thống chỉ được hạ; nâng lại do `chi_huy` hoặc `quan_tri` | Có khi nâng lại | POL-013 | `MODE:DOI` với lý do "tự phát hiện mất kết nối" |

## Hành vi theo chế độ vận hành

| Chế độ | Hành vi | Nhãn hiển thị |
|---|---|---|
| ONLINE | Mô hình đám mây nhỏ sau khi che dữ liệu cá nhân; ca khó lên mô hình lớn; có mô hình cục bộ làm dự phòng. Dữ liệu môi trường trực tiếp hoặc lưu sẵn. Mọi kênh. Dịch vụ bên thứ ba chỉ khi được bật (GĐ1) | ONLINE; `live` / `cached` / `rules` |
| DEGRADED | Theo làm rõ 2 (GĐ0: như ONLINE nhưng không leo lên mô hình lớn; GĐ1: đám mây cho tin ngắn, phần còn lại cục bộ). Dữ liệu môi trường lưu sẵn. Kênh nhắn tin nếu có, biểu mẫu cục bộ. Từ GĐ2+: hàng gửi ưu tiên tin của sự vụ P1 (F30); bot thoại giảm số phiên (F31) | DEGRADED; `live` / `cached` / `rules` |
| OFFLINE | Mô hình cục bộ, bộ đệm, bộ quy tắc; không gọi đám mây. Dữ liệu môi trường lưu sẵn. Biểu mẫu cục bộ, trình phát lại. Từ GĐ2+: SMS qua modem cục bộ của nút biên (F30, F34), bot thoại khi tổng đài cùng mạng của xã (F31); kênh qua Internet dừng, tin ra chờ gửi | OFFLINE luôn hiển thị; `live` / `cached` / `rules` |

Thứ tự hy sinh khi quá tải hoặc xuống cấp theo kiến trúc: tắt bước viết lý do dài; giảm tỷ lệ lên mô hình lớn; gộp lô trích xuất; dùng mô hình cục bộ cho phần vượt trần. Bất biến không bao giờ bị tắt.

## Dữ liệu cá nhân

| Trường | Là dữ liệu cá nhân? | Nơi lưu | Ai được xem | Có đi ra ngoài hệ thống? |
|---|---|---|---|---|
| Chế độ hiện tại và lịch sử đổi | Không | Nhật ký | bàn trực, chỉ huy, quản trị | Không |
| Văn bản gửi mô hình đám mây | Có thể | Không lưu thêm | hệ thống | Chỉ văn bản đã che số điện thoại và email, ở ONLINE và DEGRADED; POL-003 chặn nếu còn |
| Bộ đệm kết quả mô hình | Không được chứa dữ liệu cá nhân | Cục bộ, khóa theo băm văn bản đã che | hệ thống | Không; trong repo chỉ chứa dữ liệu tổng hợp |
| Địa chỉ người dân gõ gửi dịch vụ bên thứ ba (GĐ1) | Có | Không lưu | hệ thống | Chỉ ở ONLINE khi được bật; cần hợp đồng xử lý dữ liệu trước khi dùng dữ liệu thật (#13 mục 6.3) |

## Tiêu chí thành công (Success Criteria) *(bắt buộc)*

### Kết quả đo được (Measurable Outcomes)

- **SC-001**: 100% kết quả mô hình trong lần phát S1 ở OFFLINE mang một trong ba nhãn nguồn, và kịch bản chạy hết không lỗi khi mạng bị chặn. [Mục tiêu]
- **SC-002**: 0 kết nối ra ngoài mạng nội bộ ở OFFLINE trong lần chạy S1 với mạng bị chặn. [Mục tiêu]
- **SC-003**: 100% lần đổi chế độ có đúng một bản ghi nhật ký và chuỗi băm còn hợp lệ. [Mục tiêu]
- **SC-004**: Nhãn chế độ trên giao diện cập nhật ≤ 2 giây sau khi đổi. [Mục tiêu]
- **SC-005**: Tin chưa có trong bộ đệm ở OFFLINE được trích xuất bằng mô hình cục bộ ≤ 60 giây trên máy demo, đo thật trước 12/12; nếu không đạt thì áp dụng làm rõ 3. [Mục tiêu]
- **SC-006**: 0 tin bị mất khi đổi chế độ giữa lúc đang xử lý (bộ ca có ít nhất 20 tin chạy qua một lần đổi chế độ). [Mục tiêu]

## Phụ thuộc

- F07 — Trích xuất có kiểu, bộ đệm và nhãn nguồn
- F12 — Giao diện bàn trực (nhãn chế độ, công tắc)
- F18 — Policy Guardian
- F02 — Nhật ký chuỗi băm
- F26 — Vai trò để phân quyền đổi chế độ
- F08 — Cổng vị trí (cho dịch vụ bên thứ ba ở ONLINE, GĐ1)
- Cung cấp nền cho F34

## Ngoài phạm vi

- Nút biên cấp xã và chuyển chế độ phân tán (F34, GĐ2+).
- Nguồn dữ liệu môi trường trực tiếp (F22, GĐ1); ở GĐ0 mọi dữ liệu môi trường đều lưu sẵn.
- Giọng nói ngoại tuyến (F20, GĐ1).
- Cách cài trình chạy mô hình cục bộ và dựng bộ đệm: thuộc plan và tasks.

## Giả định (Assumptions)

- Chế độ mặc định khi khởi động là OFFLINE (đúng cấu hình hiện có), vì đây là chế độ an toàn nhất về dữ liệu.
- Hợp đồng `ProposedAction` hiện chưa có loại hành động cho việc đổi chế độ; thêm loại mới là thay đổi hợp đồng dữ liệu và PHẢI cập nhật kiểm thử hợp đồng và mọi bên tiêu thụ trong cùng thay đổi (nguyên tắc II). Việc này làm ở plan, phối hợp F01 và F18.
- Dữ liệu môi trường (lớp ngập, mưa) ở GĐ0 đều là dữ liệu lưu sẵn, nên khác biệt giữa "trực tiếp" và "lưu sẵn" của nguồn môi trường chưa có tác động thực tế ở 12/12.
- Kênh nhắn tin thuộc F05 (Tiến làm chủ); spec này chỉ yêu cầu hệ thống biết kênh nào còn dùng theo chế độ.
- Theo #13 mục 6.3, phần dịch vụ bên thứ ba (US 6) nằm ở nhánh tích hợp bản đồ (PR #16), gộp sau 12/12 theo D8; chỉ chạy ở ONLINE, mặc định tắt và demo 12/12 vẫn tắt. Mã trên nhánh khung dự án chưa có phần này (đã đối chiếu ngày 10/12/2026).
- Phụ thuộc bên ngoài phải có bản giả lập đi kèm; giao diện ghi rõ "mô phỏng" khi dùng bản giả lập (luật chung của kế hoạch, #2 mục A5).
- Việc dựng bộ đệm cho demo (FR-012) chạy một lần trên máy có mô hình cục bộ; cách chạy thuộc plan và tasks.
- Tiêu chí chấp nhận gốc của F19 trong `docs/FEATURES.md` được dùng nguyên (AC-F19-01 đến AC-F19-03); chỉ được bổ sung (AC-F19-17 và AC-F19-18 theo kế hoạch chung #13).

## Hiện trạng (đối chiếu mã ngày 10/12/2026, commit f79e2cc)

**Chạy quickstart GĐ1 ngày 24/12/2026 ở commit `9937839b`** (Claude, Minh chưa rà), ở mức API trên máy chủ thật: bước 4 đạt (đổi OFFLINE sang DEGRADED, một bản ghi `MODE:DOI`); bước 5 đạt (403, chế độ giữ nguyên, `POLICY:CHAN` của POL-013); bước 6 đạt (một 200, một 409, có `MODE:XUNG_DOT`); bước 7 đạt phần máy chủ (dò lỗi ba lần thì về OFFLINE, tắt mô phỏng thì không tự nâng, sau khoảng ổn định mới đề nghị nâng; đo với nhịp dò 1 giây và khoảng ổn định 1 phút). Chuỗi nhật ký hợp lệ sau mỗi bước. Chưa kiểm trên màn hình: nhãn đổi trong 2 giây; màn Diễn tập chưa có công tắc mô phỏng.

Đối chiếu bằng cách đọc mã, chạy 229 bài kiểm thử backend và phát lại S1 ở OFFLINE trên `feat/khung-du-an`. Cột "Việc còn lại" trỏ tới mã việc trong `tasks.md`.

| AC-ID | Trạng thái | Bằng chứng (tệp:dòng, tên kiểm thử) | Việc còn lại |
|---|---|---|---|
| AC-F19-01 | Đạt | Cập nhật 25/12 (Claude, Minh chưa rà): `backend/tests/test_mode_offline_s1.py::test_s1_offline_no_network` (S1 trọn, mọi kết nối ra ngoài bị chặn; lượt rút mạng thật là F27 T033) | — |
| AC-F19-02 | Chưa | `backend/src/cuunan/replay/cli.py:30` (có tùy chọn làm nóng bộ đệm) | T004, T005: kiểm thử mô hình cục bộ và đo trên laptop demo. T005 đóng không đo (Hiếu Ngô, 03/01/2027), số giây trên laptop demo chưa có |
| AC-F19-03 | Đạt | `backend/tests/test_mode_monitor.py::test_three_failures_downgrade_to_offline`; `backend/tests/test_mode_monitor.py::test_a_probe_that_raises_counts_as_a_failure` (ba lần lỗi liên tiếp thì hạ về OFFLINE, nhật ký `MODE:DOI` loại `tu_dong`, tác nhân `system:mode-monitor`) | — |
| AC-F19-04 | Đạt | Cập nhật 25/12 (Claude, Minh chưa rà): `backend/tests/test_mode_offline_s1.py::test_offline_opens_no_external_connection`, `backend/tests/test_extraction_service.py::test_cloud_llm_not_called_offline` | — |
| AC-F19-05 | Đạt | Cập nhật 25/12 (Claude, Minh chưa rà): `backend/tests/test_mode_cloud_failure.py::test_cloud_failure_mid_run_keeps_message` | — |
| AC-F19-06 | Đạt | `backend/tests/test_mode_api.py::test_commander_changes_mode_with_exactly_one_ledger_entry`; `backend/tests/test_mode_state.py::test_a_change_logs_one_entry_with_the_masked_reason_and_emits_one_event` (nhật ký một bản ghi, sự kiện `mode.changed`); trên màn hình: ca "doi co ly do, nhan doi trong 2 giay o moi ban truc" `web/e2e/mode-switch.spec.ts` (02/01/2027, Claude, Minh chưa rà) | — |
| AC-F19-07 | Đạt | `backend/tests/policy/test_pol_013_mode_change.py::test_direction_matrix`; `backend/tests/test_mode_api.py::test_desk_officer_cannot_raise_the_mode`; `backend/tests/test_mode_api.py::test_team_lead_cannot_change_the_mode`; `backend/tests/test_mode_state.py::test_refused_change_is_logged_by_the_gate_and_changes_nothing` | — |
| AC-F19-08 | Đạt | `backend/tests/test_mode_inflight.py::test_switch_to_offline_keeps_pending`; `backend/tests/test_mode_inflight.py::test_no_new_cloud_call_leaves_after_the_switch`; `backend/tests/test_mode_inflight.py::test_reports_follow_the_running_mode` | — |
| AC-F19-09 | Đạt | `backend/tests/test_mode_state.py::test_concurrent_switches_exactly_one_wins`; `backend/tests/test_mode_state.py::test_concurrent_transitions_are_logged_in_the_order_they_happened`; `backend/tests/test_mode_api.py::test_stale_from_mode_is_a_conflict_and_is_recorded` | — |
| AC-F19-10 | Đạt | `backend/tests/test_restart_resume.py::test_mode_returns_to_the_configured_one_after_restart`; `backend/tests/test_mode_state.py::test_startup_writes_exactly_one_startup_entry_and_a_restart_returns_to_config` | — |
| AC-F19-11 | Đạt | `backend/tests/test_extraction_service.py::test_llm_failure_falls_back_to_rules`; `backend/src/cuunan/extraction/service.py:191` | — |
| AC-F19-12 | Đạt | `backend/tests/test_extraction_service.py::test_live_then_cached` | — |
| AC-F19-13 | Đạt | Cập nhật 25/12 (Claude, Minh chưa rà): `backend/tests/test_mode_unaccented.py::test_unaccented_old_commune_offline_not_dropped` | — |
| AC-F19-14 | Đạt | `backend/tests/test_mode_monitor.py::test_flapping_no_oscillation_no_auto_upgrade`; `backend/tests/test_mode_monitor.py::test_suggestion_is_withdrawn_when_the_network_drops_again_and_cleared_by_a_change`; `backend/tests/test_mode_monitor.py::test_mode_view_shows_the_suggestion` (không đổi liên tục, không tự nâng, chỉ đề nghị nâng sau khoảng ổn định); trên màn hình: ca "mo phong mat mang" `web/e2e/mode-auto.spec.ts` (02/01/2027, Claude, Minh chưa rà) | — |
| AC-F19-15 | Đạt | Trên màn hình: ca "mo phong mat mang" `web/e2e/mode-auto.spec.ts` (02/01/2027, Claude, Minh chưa rà) | — |
| AC-F19-16 | Đạt | `backend/tests/test_mode_degraded.py::test_degraded_routes_by_length`; `backend/tests/test_mode_degraded.py::test_degraded_long_message_without_local_model_uses_rules`; `backend/tests/test_mode_degraded.py::test_a_local_client_that_runs_remotely_is_not_local`; ngưỡng 280 có số đo ở research.md R6 (18/12/2026) | T023, T024 (GĐ1) |
| AC-F19-17 | Đạt | `backend/tests/test_mode_geo_gate.py::test_no_geo_call_outside_online`, `::test_suggestions_outside_online_are_local_candidates_only`, `::test_lowering_the_mode_at_runtime_stops_the_very_next_call`, `::test_lowering_the_mode_before_a_dispatch_keeps_travel_times_local` | T026, T027 (19/12/2026) |
| AC-F19-18 | Đạt | `backend/tests/test_mode_geo_gate.py::test_online_geo_disabled_by_default` (đối chứng: `::test_online_with_the_service_enabled_does_call_it`) | T026, T027 (19/12/2026) |

### Đối chiếu chi tiết

| Đã có | Còn thiếu so với tiêu chí chấp nhận |
|---|---|
| Ba chế độ được định nghĩa; chế độ đọc từ cấu hình lúc khởi động, **mặc định OFFLINE** | **Không có công tắc lúc đang chạy.** Muốn đổi chế độ phải sửa cấu hình và khởi động lại |
| Giao diện hiện nhãn chế độ (OFFLINE) và dòng "Mô hình: không dùng mô hình, chỉ bộ quy tắc" ở thanh trạng thái (`web/src/components/app-header.tsx:25`) | Không có điều khiển nào để đổi chế độ trên giao diện; không có bản ghi nhật ký khi chế độ đổi |
| Chế độ chỉ tác động ở hai chỗ: OFFLINE chặn mọi lời gọi mô hình đám mây (rơi về bộ quy tắc, ghi lý do); chỉ ONLINE mới được leo lên mô hình lớn khi độ tin cậy thấp | **DEGRADED chưa có hành vi riêng**: hiện chỉ là "không phải ONLINE". Bảng chế độ trong tài liệu kiến trúc (đám mây cho văn bản ngắn, phần còn lại cục bộ, dữ liệu lưu sẵn) chưa được hiện thực |
| Mọi kết quả trích xuất mang nhãn nguồn `live`, `cached` hoặc `rules` và nhãn này hiện ở dữ liệu sự vụ | **Chưa có bộ đệm kết quả mô hình dựng sẵn cho demo**: thư mục `data/cache` chưa tồn tại, nên OFFLINE hiện chỉ cho kết quả `rules`. Tạo bộ đệm cần chạy mô hình cục bộ qua lệnh phát lại với tùy chọn làm nóng bộ đệm |
| Chính sách POL-003 chặn số điện thoại và email chưa che trước khi gọi mô hình đám mây; kiểm thử "không gọi đám mây khi OFFLINE" đã có | Chưa có kiểm thử chạy cả kịch bản S1 với mạng bị chặn ở phía hệ thống; chưa đo tin chưa có trong bộ đệm được xử lý bằng mô hình cục bộ trong bao lâu |
| Phát lại S1 ở OFFLINE chạy hết, nhật ký hợp lệ | Máy phát triển chưa cài trình chạy mô hình cục bộ; mô hình cục bộ chính thức (theo ADR-0006) chưa được kéo về; thời gian 20 đến 40 giây mỗi tin trong ADR mới là ước tính chưa đo |
