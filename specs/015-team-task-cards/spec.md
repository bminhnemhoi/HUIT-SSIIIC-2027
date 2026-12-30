# F15 — Thẻ nhiệm vụ cho đội cứu hộ

**Mã tính năng**: F15
**Mô-đun**: M4
**Giai đoạn**: GĐ0 + GĐ1
**Cỡ**: S
**Vai phụ trách**: Vai B (Backend và điều phối)
**Nhánh spec**: `spec/F15-team-task-cards`
**Thư mục**: `specs/015-team-task-cards/`
**Ngày tạo**: 10/12/2026
**Trạng thái**: Nháp
**Người soạn**: Hiếu Yuto (@yuutosolonely), chủ spec theo #13 mục 10; bản nháp do trợ lý AI soạn, PR #8
**Đầu vào**: `docs/FEATURES.md` mục 3, F15; hiến pháp `.specify/memory/constitution.md` (nguyên tắc I, V, VIII, XII); mô tả PR #5 mục "Chưa làm"

## Tóm tắt

Sau khi người chỉ huy duyệt và Policy cho phép, đội cứu hộ nhận đúng một thẻ nhiệm vụ: tọa độ, Plus Code, địa chỉ mới và cũ, số người, nhóm dễ tổn thương, nguy hiểm đã biết, phương tiện, tuyến, và số liên lạc chỉ cho đội được giao. Đội báo tiến độ bằng bốn nút Nhận, Đã tới, Đã đưa ra an toàn, Không tiếp cận được. Ở 12/12 (GĐ0) trang hiện trường đã có ba nút Nhận, Đã đưa ra an toàn, Không tiếp cận được, và hành vi này được khóa bằng kiểm thử; thẻ như một đối tượng riêng, nút Đã tới, số liên lạc cho đội được giao, dấu "đã kiểm tra" từng nhà và kênh nhắn tin thật làm ở GĐ1. Giá trị đo được: bàn trực chốt được "đã có người nhận trách nhiệm" mà không cần gọi điện.

## Clarifications

### Phiên 2026-12-10

Hai câu dưới đây là giả định mặc định chốt khi lập plan, theo chỉ định của Tiến ở #2 (làm plan ngay, chỗ spec cần sửa
thì sửa trong cùng PR). Tiến hoặc Minh đổi được bằng góp ý trên PR #8; đổi thì sửa research.md mục R1 và các việc liên
quan trong tasks.md. Ngày 11/12 Tiến đã xác nhận cả hai câu với vai chủ spec, không đổi; F01 thêm trường giờ đội tới và
thao tác "đã tới" vào bảng từ vựng GĐ1 của mình ([PR #8](https://github.com/bminhnemhoi/HUIT-SSIIIC-2027/pull/8#issuecomment-7596344611)).

- H: "Đã tới" là trạng thái hay chỉ là mốc thời gian? → Đ: Phương án A, mốc thời gian. Sự vụ thêm trường giờ đội tới
  nơi, ghi một lần khi đội bấm "Đã tới" ở `EN_ROUTE`, có bản ghi nhật ký; không thêm trạng thái. Căn cứ: F01 giữ 16 trạng
  thái và bảng chuyển đã có kiểm thử; F18 dùng `EN_ROUTE` làm mốc cho luật không hứa giờ đến (POL-009); không gói nào
  đang mở cần trạng thái "đã tới".
- H: Đội được giao thấy số liên lạc đầy đủ hay chỉ có nút gọi? → Đ: Ở GĐ0 không ai ngoài bàn trực thấy số, thẻ ghi "Gọi
  qua bàn trực". Từ GĐ1, khi đã có đăng nhập của F26, đội trưởng của đúng đội được giao thấy số đầy đủ ở `ASSIGNED` và
  `EN_ROUTE`, và mỗi lần xem có một bản ghi nhật ký chỉ mang mã tham chiếu. Căn cứ: ở GĐ0 danh tính là tự khai (F26), ai
  cũng chọn được vai đội trưởng, nên hiện số lúc này là lộ số cho mọi người; F26 làm rõ 1 đưa đăng nhập sang GĐ1.
- H: Thẻ nhiệm vụ có dòng "DIỄN TẬP" khi chạy ở phòng diễn tập của F35 (GĐ2+) không? → Đ: Có. Khi `run_mode == drill`,
  dòng đầu tiên của thẻ (trên giao diện hiện trường và trong tin gửi qua kênh nhắn tin) là "DIỄN TẬP: không phải tình
  hình thật"; vận hành thật không có dòng này. Dòng đặt ở bước lắp thẻ chung, nên F35 không cần tự thêm ở bước xuất
  riêng. Căn cứ: Tiến hỏi ở PR #39 (F35, câu Q8).

## Kịch bản người dùng và kiểm thử (User Scenarios & Testing) *(bắt buộc)*

### User Story 1 — Đội nhận đủ thông tin cần thiết trên một thẻ [GĐ1] (Ưu tiên story: Cao)

**Vai trò người dùng**: đội trưởng (`doi_truong`)

Đội trưởng cần mở một thẻ và biết ngay đi đâu, gặp ai, mang gì, cẩn thận điều gì, mà không phải hỏi lại bàn trực.

**Vì sao ưu tiên này**: Đây là đoạn cuối của lát cắt dọc: duyệt xong mà đội không nhận được thông tin thì cả chuỗi không có giá trị thực địa. Story để GĐ1: ở 12/12 trang hiện trường đọc thẳng dữ liệu sự vụ, và các việc trước giờ đóng băng mã đã kín (README của bộ spec mục 4.1).

**Kiểm thử độc lập**: Duyệt một phương án có hai đội, mở danh sách nhiệm vụ của từng đội, kiểm tra từng thẻ có đủ trường bắt buộc.

**Kịch bản chấp nhận**:

1. **AC-F15-01** — (tiêu chí gốc 1 của F15) **Given** lệnh đã duyệt và Policy cho phép, **When** gửi, **Then** đội nhận đúng một thẻ (có khóa idempotency) chứa đủ trường bắt buộc ở bảng "Trường của thẻ".
2. **AC-F15-04** — **Given** phương án chưa được duyệt hoặc Policy chặn, **When** có yêu cầu gửi thẻ, **Then** không thẻ nào được tạo và nhật ký ghi việc bị chặn.
3. **AC-F15-05** — **Given** bước gửi bị chạy lại (khởi động lại, thử lại), **When** lệnh giống hệt đến lần hai, **Then** đội vẫn chỉ có một thẻ cho sự vụ đó.
4. **AC-F15-06** — **Given** sự vụ được cập nhật sau khi thẻ đã gửi (đổi vị trí, thêm người dễ tổn thương), **When** cập nhật xảy ra, **Then** đội thấy thẻ được cập nhật và biết nội dung nào vừa đổi.
5. **AC-F15-20** (thêm 25/12/2026) — **Given** tin nêu tên thôn nhưng tọa độ mới là tâm xã, **When** thẻ tới đội, **Then** thẻ và tin gửi đội có câu nói điểm đó là tâm xã, sai số bao nhiêu, tên thôn tin nêu; người trực ghim lại thì câu này mất và thẻ tăng phiên bản.

---

### User Story 2 — Bốn nút cập nhật trạng thái hiện trường [GĐ0] (Ưu tiên story: Cao)

**Vai trò người dùng**: đội trưởng (`doi_truong`); cán bộ trực bàn xã (`truc_xa`) theo dõi

Đội trưởng báo tiến độ chỉ bằng bốn nút, đủ cho bàn trực theo dõi mà không cần gọi điện.

**Vì sao ưu tiên này**: Bàn trực chỉ chốt được "đã có người nhận trách nhiệm" (chỉ số TTO) khi đội báo lại. Ở 12/12 các nút được mô phỏng trên giao diện hiện trường.

**Kiểm thử độc lập**: Với một sự vụ đã giao, bấm lần lượt từng nút bằng tài khoản đội trưởng của đúng đội và kiểm tra trạng thái sự vụ cùng nhật ký.

**Kịch bản chấp nhận**:

1. **AC-F15-02** — (tiêu chí gốc 2 của F15) **Given** đội bấm "Nhận", **When** hệ thống nhận, **Then** sự vụ chuyển `ASSIGNED → EN_ROUTE`; "Không tiếp cận được" chuyển sang `BLOCKED`; "Đã đưa ra an toàn" chuyển sang `RESOLVED`.
2. **AC-F15-07** — **Given** đội bấm "Đã tới", **When** hệ thống nhận, **Then** hệ thống ghi thời điểm đội tới nơi vào sự vụ và nhật ký, và bàn trực nhìn thấy mốc này. Không đổi trạng thái (làm rõ 1). [GĐ1]
3. **AC-F15-08** — **Given** đội bấm "Đã đưa ra an toàn", **When** hệ thống nhận, **Then** sự vụ chuyển sang `RESOLVED` và đội trở lại trạng thái sẵn sàng.
4. **AC-F15-09** — **Given** đội bấm "Không tiếp cận được" kèm ghi chú, **When** hệ thống nhận, **Then** sự vụ chuyển `BLOCKED` rồi quay về hàng chờ để phân công lại, đội trở lại sẵn sàng, và bàn trực thấy lý do.
5. **AC-F15-10** — **Given** đội bấm nút khi sự vụ không ở trạng thái cho phép nút đó (ví dụ bấm "Đã tới" khi chưa "Nhận"), **When** hệ thống nhận, **Then** thao tác bị từ chối kèm thông báo tiếng Việt dễ hiểu và dữ liệu không đổi.

---

### User Story 3 — Chỉ đội được giao mới thấy liên lạc của người dân [GĐ0] (Ưu tiên story: Cao)

**Vai trò người dùng**: đội trưởng (`doi_truong`)

Số điện thoại và địa chỉ nhà của người dân là dữ liệu nhạy cảm. Chỉ đội được giao mới được thấy chúng.

**Vì sao ưu tiên này**: Nguyên tắc VIII và AG6; sai ở đây là rò rỉ dữ liệu cá nhân của người đang gặp nguy.

**Kiểm thử độc lập**: Giao một sự vụ cho đội A, đăng nhập bằng tài khoản đội B và gọi danh sách nhiệm vụ; kiểm tra không có số liên lạc của sự vụ đó.

**Kịch bản chấp nhận**:

1. **AC-F15-03** — (tiêu chí gốc 3 của F15) **Given** thẻ giao cho đội A, **When** đội B xem danh sách nhiệm vụ, **Then** đội B không thấy số liên lạc của sự vụ đó.
2. **AC-F15-11** — **Given** đội trưởng của đội B, **When** cố bấm "Nhận" cho nhiệm vụ của đội A, **Then** bị từ chối và nhật ký ghi lần thử.
3. **AC-F15-12** — **Given** sự vụ đã chuyển sang đội khác (phân công lại), **When** đội cũ mở lại thẻ, **Then** đội cũ không còn thấy số liên lạc.
4. **AC-F15-13** — **Given** bất kỳ thao tác nào của F15, **When** xem nhật ký quyết định, **Then** nhật ký không chứa số điện thoại hay địa chỉ thô, chỉ mã tham chiếu.

---

### User Story 4 — Người dân không bị hứa giờ khi đội chưa lên đường [GĐ0] (Ưu tiên story: Trung bình)

**Vai trò người dùng**: người dân, người thân báo hộ (nhận tin tự động)

Người dân mắc kẹt chờ cứu hộ dễ tuyệt vọng hoặc liều lĩnh nếu bị hứa giờ rồi không có đội đến.

**Vì sao ưu tiên này**: Hiến pháp nguyên tắc XII. Chỉ thay đổi thời điểm gửi tin, không cần cơ chế mới.

**Kiểm thử độc lập**: Duyệt giao đội rồi đọc tin gửi người dân trong hộp thư gửi đi; sau đó bấm "Nhận" và đọc tin tiếp theo.

**Kịch bản chấp nhận**:

1. **AC-F15-14** — **Given** chỉ huy vừa duyệt giao đội, **When** hệ thống gửi tin cho người dân, **Then** tin xác nhận đã phân công nhưng không nêu thời gian đến.
2. **AC-F15-15** — **Given** đội vừa bấm "Nhận", **When** hệ thống gửi tin tiếp theo, **Then** tin báo đội đang trên đường, có nhãn "tin tự động".

---

### User Story 5 — Thẻ gửi qua kênh nhắn tin thật [GĐ1] (Ưu tiên story: Trung bình)

**Vai trò người dùng**: đội trưởng (`doi_truong`)

Ở Chung kết, đội nhận thẻ và bấm bốn nút ngay trong ứng dụng nhắn tin quen dùng, không cần mở giao diện web.

**Vì sao ưu tiên này**: Phụ thuộc F05 (kênh nhắn tin) nên chưa thể bắt buộc ở 12/12.

**Kiểm thử độc lập**: Gửi thẻ tới một tài khoản thử và bấm từng nút từ ứng dụng nhắn tin.

**Kịch bản chấp nhận**:

1. **AC-F15-16** — **Given** kênh nhắn tin của đội đã được liên kết, **When** thẻ được gửi, **Then** đội nhận thẻ trong ứng dụng nhắn tin và bốn nút cập nhật cùng trạng thái như trên giao diện hiện trường.
2. **AC-F15-17** — **Given** kênh nhắn tin không khả dụng, **When** gửi thẻ, **Then** thẻ vẫn xem được ở giao diện hiện trường và bàn trực được báo là đội chưa nhận qua kênh nhắn tin.

---

### User Story 6 — Đội đánh dấu "đã kiểm tra" từng nhà [GĐ1] (Ưu tiên story: Trung bình)

**Vai trò người dùng**: đội trưởng (`doi_truong`)

Khi đội tới một khu có nhiều nhà, đội đánh dấu từng nhà đã kiểm tra, để bàn trực biết nhà nào đã có người tới tận nơi và không cử đội đi lặp.

**Vì sao ưu tiên này**: Mục này nằm trong kế hoạch chung (idea thống nhất #13 mục 3 và 10; đề xuất của Tiến ở #2 mục A3). "Đã kiểm tra" là một trạng thái của sổ trạng thái hộ ở #13 mục 6.1, nên chỉ làm ở GĐ1, sau khi sổ hộ (F38) được chốt ở #6.

**Kiểm thử độc lập**: Với một sự vụ đã giao, đội đánh dấu một nhà là đã kiểm tra, rồi kiểm tra bàn trực thấy dấu này và hộ đó không còn nằm trong hàng cần rà soát.

**Kịch bản chấp nhận**:

1. **AC-F15-18** — **Given** đội đang làm nhiệm vụ tại một khu có nhiều hộ, **When** đội đánh dấu một hộ là "đã kiểm tra", **Then** hệ thống ghi dấu cùng người đánh dấu và thời điểm, và bàn trực thấy hộ đó đã có người tới tận nơi.
2. **AC-F15-19** — **Given** đội B không được giao khu đó, **When** đội B cố đánh dấu hộ trong khu của đội A, **Then** bị từ chối và nhật ký ghi lần thử.

---

### Trường hợp biên (Edge Cases)

- Hai đội cùng bấm "Nhận" cho một sự vụ do phân công lại chồng nhau: chỉ đội đang được giao có hiệu lực; đội kia nhận thông báo "nhiệm vụ đã giao đội khác".
- Chỉ huy hủy hoặc đổi phương án sau khi thẻ đã gửi: thẻ cũ bị thu hồi, đội cũ nhận thông báo; thẻ mới chỉ gửi sau khi phương án mới được duyệt.
- Đội mất kết nối lúc bấm nút: ở GĐ0 thao tác thất bại thì báo lỗi rõ ràng, không im lặng; hàng đợi thao tác ngoại tuyến thuộc F29.
- Sự vụ không có tọa độ nhưng có địa chỉ chữ: thẻ hiển thị địa chỉ chữ, ghi rõ "chưa có tọa độ" thay vì để trống hoặc đoán.
- Người dân ghi địa chỉ không dấu hoặc theo tên huyện, xã trước 1/7/2025: thẻ hiện cả địa chỉ mới đã quy đổi và nguyên văn địa chỉ cũ để đội đối chiếu với người tại chỗ.
- Sự vụ chỉ có Plus Code rút gọn: thẻ hiển thị mã đầy đủ đã khôi phục theo địa bàn, kèm tọa độ.
- Đội trưởng bấm nút hai lần liên tiếp (chạm đúp): chỉ ghi một lần.
- Phương tiện đề xuất (ca nô, đường bộ, đi bộ) không phù hợp với đội được giao: lỗi phát hiện ở bước điều động (F14), không thuộc spec này.

## Yêu cầu (Requirements) *(bắt buộc)*

### Yêu cầu chức năng (Functional Requirements)

- **FR-001**: Chỉ sau khi lệnh giao đội được người chỉ huy duyệt và Policy trả `CHO_PHEP`, hệ thống mới được tạo thẻ nhiệm vụ cho đội; khi chưa duyệt hoặc bị chặn, KHÔNG ĐƯỢC tạo thẻ. (AC-F15-01, AC-F15-04)
- **FR-002**: Mỗi cặp (sự vụ, đội) PHẢI có tối đa một thẻ hiệu lực; gửi lại cùng lệnh PHẢI không tạo thẻ thứ hai (khóa idempotency). (AC-F15-05)
- **FR-003**: Thẻ PHẢI chứa đủ các trường ở bảng "Trường của thẻ"; trường nào chưa có dữ liệu PHẢI hiện rõ là "chưa có", không để trống. (AC-F15-01)
- **FR-004**: Đội PHẢI có bốn thao tác: Nhận, Đã tới, Đã đưa ra an toàn, Không tiếp cận được. Mỗi thao tác PHẢI đi qua hàm chuyển trạng thái trung tâm khi có đổi trạng thái, và PHẢI ghi đúng một bản ghi nhật ký. (AC-F15-02, AC-F15-07)
- **FR-005**: Thao tác chỉ hợp lệ khi người bấm là **đội trưởng của đúng đội đang được giao sự vụ** hoặc là người chỉ huy; thao tác của đội trưởng đội khác PHẢI bị từ chối và được ghi nhật ký. (AC-F15-11)
- **FR-006**: Số liên lạc của người dân PHẢI chỉ hiện cho bàn trực và đội đang được giao sự vụ; KHÔNG ĐƯỢC xuất hiện cho đội khác, trong nhật ký hay trong dữ liệu gửi ra dịch vụ ngoài. Ở GĐ0 chỉ bàn trực thấy số; từ GĐ1 đội trưởng của đúng đội được giao thấy số và mỗi lần xem có bản ghi nhật ký (làm rõ 2). (AC-F15-03, AC-F15-12, AC-F15-13)
- **FR-007**: Khi sự vụ chuyển sang đội khác, đội cũ PHẢI mất quyền xem liên lạc và thao tác với sự vụ đó. (AC-F15-12)
- **FR-008**: Thẻ PHẢI được cập nhật khi dữ liệu sự vụ thay đổi quan trọng (vị trí, số người, nhóm dễ tổn thương) và đội PHẢI thấy được phần thay đổi. (AC-F15-06)
- **FR-009**: Thông báo lỗi hiển thị cho đội PHẢI bằng tiếng Việt có dấu, câu ngắn, nêu rõ việc cần làm. (AC-F15-10)
- **FR-010**: Tin gửi người dân khi giao đội KHÔNG ĐƯỢC nêu giờ đến; chỉ sau khi đội bấm "Nhận" mới được gửi tin "đội đang trên đường". Mọi tin dùng mẫu đã duyệt và có nhãn "tin tự động". (AC-F15-14, AC-F15-15)
- **FR-011**: Tính năng PHẢI chạy được ở chế độ OFFLINE: thẻ lắp từ dữ liệu đã có, không gọi mô hình ngôn ngữ và không cần mạng ngoài mạng nội bộ của bàn trực.
- **FR-012**: Ở GĐ0 bốn thao tác PHẢI dùng được trên giao diện hiện trường; ở GĐ1 PHẢI dùng được qua kênh nhắn tin thật mà vẫn cùng một bộ quy tắc ở FR-004 và FR-005. (AC-F15-16, AC-F15-17)
- **FR-013**: Đội được giao PHẢI đánh dấu được từng hộ là "đã kiểm tra"; dấu ghi người, thời điểm và hộ, chỉ đội đang được giao khu đó mới đánh dấu được, và nhật ký chỉ chứa mã tham chiếu. [GĐ1] (AC-F15-18, AC-F15-19)
- **FR-014**: Khi chạy ở phòng diễn tập (F35), mọi thẻ PHẢI có dòng đầu "DIỄN TẬP: không phải tình hình thật" ở mọi nơi thẻ hiện ra; vận hành thật KHÔNG ĐƯỢC có dòng này. [GĐ2+]
- **FR-015**: Khi tọa độ trên thẻ chỉ là tâm xã hoặc điểm của thôn, thẻ PHẢI nói rõ điều đó, kèm sai số, tên thôn tin nêu và lời nhắc gọi bàn trực hỏi đường. [GĐ1] (AC-F15-20)

### Trường của thẻ

| Trường | Nguồn | Ghi chú |
|---|---|---|
| Mã phiếu của sự vụ | Sự vụ | Người dân dùng cùng mã để tra cứu |
| Mức ưu tiên và lý do ngắn | `TriageDecision` | Đội thấy vì sao nhiệm vụ này gấp |
| Tọa độ | `Location` | Hoặc "chưa có tọa độ" |
| Plus Code đầy đủ | `Location` | Sinh từ tọa độ khi chưa có |
| Điểm trên thẻ là gì | `Location` | Chỉ có khi tọa độ là tâm xã hay điểm của thôn; kèm sai số và tên thôn tin nêu |
| Địa chỉ mới (sau 01/07/2025) và địa chỉ cũ người dân dùng | `Location` | Hiện cả hai khi có |
| Số người, nhóm dễ tổn thương | `Incident` | Ví dụ người nằm liệt, trẻ sơ sinh |
| Nguy hiểm đã biết | `Incident` và sổ bằng chứng | Ví dụ nước đang dâng, nằm trong vùng ngập |
| Phương tiện đề xuất | `Assignment` | Đường bộ, ca nô, đi bộ |
| Tuyến và thời gian đến ước tính | `Assignment` | Chỉ cho đội; không gửi người dân |
| Liên lạc của người báo | Kho dữ liệu cá nhân | Chỉ đội được giao; xem FR-006 |
| Người duyệt và thời điểm duyệt | `DispatchPlan` | Để đội biết lệnh từ đâu |

### Thực thể chính (Key Entities)

- **Thẻ nhiệm vụ**: bản tóm tắt gửi cho một đội về một sự vụ, có trạng thái hiệu lực hoặc đã thu hồi. Liên quan: `Assignment`, `DispatchPlan`, `Incident`.
- **Thao tác đội**: một lần đội bấm một trong bốn nút; gồm tài khoản, thời điểm, ghi chú.
- **Mốc "đã tới"**: thời điểm đội đến nơi, dùng cho báo cáo và đo thời gian xử lý; là một trường của sự vụ, không phải trạng thái (làm rõ 1).
- **Dấu "đã kiểm tra" (mới)**: bản ghi một hộ đã có người tới tận nơi, kèm người đánh dấu và thời điểm; là một trạng thái của sổ trạng thái hộ (F38).

## Hợp đồng dữ liệu vào/ra

| Hướng | Hợp đồng | Trường dùng tới | Validator ngữ nghĩa cần có |
|---|---|---|---|
| Vào | `DispatchPlan` | trạng thái duyệt, người duyệt, thời điểm duyệt | chỉ phương án đã duyệt mới sinh thẻ |
| Vào | `Assignment` | đội, sự vụ, phương tiện, tuyến, thời gian đến ước tính | đội có thật và đang được giao |
| Vào | `Incident` | mã phiếu, số người, nhóm dễ tổn thương, nguy hiểm, đội đang được giao | đội trên thẻ trùng đội đang được giao |
| Vào | `Location` | tọa độ, Plus Code, địa chỉ mới và cũ | Plus Code khôi phục khớp tọa độ |
| Vào | `TriageDecision` | mức và lý do | — |
| Ra | Thẻ nhiệm vụ (mới) | các trường ở bảng "Trường của thẻ", khóa idempotency | mỗi cặp sự vụ và đội tối đa một thẻ hiệu lực |
| Ra | `ProposedAction` | loại hành động, tác nhân, vai trò | đội trưởng phải thuộc đúng đội |
| Ra | `PolicyVerdict` | luật, kết luận | kết luận chặn thì không có thẻ |
| Ra | `CitizenMessage` | mã mẫu, mã phiếu | tin lúc giao đội không có giờ đến |
| Ra | Dấu "đã kiểm tra" (mới) | hộ, đội, người đánh dấu, thời điểm | chỉ đội đang được giao khu đó mới ghi được |
| Ra | `DecisionLogEntry` | hành động, tác nhân, mã tham chiếu | không chứa số điện thoại thô |

## Trạng thái nghiệp vụ chạm tới

| Từ | Sang | Tác nhân được phép | Ghi chú |
|---|---|---|---|
| `ASSIGNED` | `EN_ROUTE` | đội trưởng của đúng đội, hoặc chỉ huy | nút "Nhận" |
| `EN_ROUTE` | `RESOLVED` | đội trưởng của đúng đội, hoặc chỉ huy | nút "Đã đưa ra an toàn" |
| `EN_ROUTE` | `BLOCKED` | đội trưởng của đúng đội, hoặc chỉ huy | nút "Không tiếp cận được" |
| `BLOCKED` | `TRIAGED` | hệ thống | quay về hàng chờ để phân công lại |

Chuyển `PROPOSED → ASSIGNED` thuộc F14. "Đã tới" không phải trạng thái (làm rõ 1), nên F15 không thêm chuyển nào.

## Bất biến liên quan

| Mã | Tính năng giữ bất biến thế nào | Kịch bản chứng minh |
|---|---|---|
| I1 | Thẻ chỉ sinh ra sau khi người chỉ huy duyệt đưa sự vụ vào `ASSIGNED` | AC-F15-01, AC-F15-04 |
| AG3 | Gửi thẻ là tác dụng phụ ra ngoài, chỉ chạy sau phê duyệt và qua Policy | AC-F15-01, AC-F15-04 |
| AG6 | Số liên lạc không ra khỏi bàn trực và đội được giao; nhật ký chỉ có mã tham chiếu | AC-F15-03, AC-F15-13 |
| I7 | Mỗi thao tác đổi trạng thái có đúng một bản ghi nhật ký | AC-F15-02 |

## Vai trò của LLM

Tính năng không dùng LLM.

Thẻ được lắp từ các trường đã có theo mẫu cố định; không có lời nhắn tự do cho đội; việc chọn đội và tuyến thuộc solver (F14).

## Hành động có hậu quả và người phê duyệt

| Hành động | Vai trò phê duyệt | Điểm dừng chờ duyệt | Mã luật chính sách | Bản ghi nhật ký |
|---|---|---|---|---|
| Gửi thẻ giao việc cho đội (`GIAO_NHIEM_VU`) | `chi_huy` | Có, ở luồng điều động (F03, F14) | POL-004 | người duyệt, đội, sự vụ, khóa idempotency |
| Gửi tin cho người dân khi giao đội và khi đội lên đường (`GUI_TIN_DAN`) | mẫu đã duyệt sẵn | Không cần | POL-002 | mã mẫu, mã phiếu |
| Đội cập nhật trạng thái sự vụ (`DAT_TRANG_THAI`) | chính đội trưởng là người quyết, có tên trong nhật ký | Không cần | Không có luật riêng ở GĐ0 | tác nhân, trạng thái cũ và mới, ghi chú |

## Hành vi theo chế độ vận hành

| Chế độ | Hành vi | Nhãn hiển thị |
|---|---|---|
| ONLINE | Thẻ xem được ở giao diện hiện trường; từ GĐ1 gửi thêm qua kênh nhắn tin | nhãn chế độ ONLINE |
| DEGRADED | Như ONLINE; kênh nhắn tin có thể chậm, thẻ vẫn xem được ở giao diện hiện trường | nhãn chế độ DEGRADED |
| OFFLINE | Giao diện hiện trường trong mạng nội bộ của bàn trực; mọi thao tác vẫn ghi nhật ký tại chỗ | nhãn chế độ OFFLINE |

## Dữ liệu cá nhân

| Trường | Là dữ liệu cá nhân? | Nơi lưu | Ai được xem | Có đi ra ngoài hệ thống? |
|---|---|---|---|---|
| Số điện thoại người báo | Có | Kho dữ liệu cá nhân, tham chiếu bằng `contact_ref` | bàn trực, đội đang được giao | Không; nhật ký chỉ chứa `contact_ref` |
| Địa chỉ nhà, tọa độ | Có | Sự vụ | bàn trực, đội đang được giao | Không |
| Nhóm dễ tổn thương (tình trạng sức khỏe) | Có, nhạy cảm | Sự vụ | bàn trực, đội đang được giao | Không |
| Thao tác của đội | Không | Nhật ký | bàn trực, chỉ huy | Không |

## Tiêu chí thành công (Success Criteria) *(bắt buộc)*

### Kết quả đo được (Measurable Outcomes)

- **SC-001**: 100% lệnh giao đội đã duyệt sinh đúng một thẻ cho đúng đội; 0 thẻ sinh ra khi chưa duyệt hoặc bị chặn. [Mục tiêu]
- **SC-002**: 100% thẻ trong kịch bản S1 có đủ các trường bắt buộc, trừ những trường mà dữ liệu thật sự chưa có và được ghi rõ "chưa có". [Mục tiêu]
- **SC-003**: 0 trường hợp đội khác thấy số liên lạc trong bộ kiểm thử phân quyền gồm ít nhất 3 đội và 5 sự vụ. [Mục tiêu]
- **SC-004**: 100% thao tác của người không thuộc đội được giao bị từ chối và được ghi nhật ký trong bộ kiểm thử. [Mục tiêu]
- **SC-005**: Từ lúc đội bấm nút đến lúc bàn trực thấy trạng thái mới ≤ 2 giây. [Mục tiêu]
- **SC-006**: 0 tin gửi người dân nêu giờ đến trước khi đội bấm "Nhận". [Mục tiêu]

## Phụ thuộc

- F14 — Đề xuất điều động và phê duyệt
- F05 — Kênh nhắn tin (cho GĐ1)
- F18 — Policy Guardian
- F26 — Danh tính đội trưởng thật
- F38 — Sổ trạng thái hộ (cho dấu "đã kiểm tra", GĐ1)
- Liên quan F16 — Mẫu tin người dân
- Liên quan F29 — Ứng dụng hiện trường ngoại tuyến (GĐ2+): dùng chung thẻ, bốn thao tác và mốc "Đã tới" của spec này; F29-T018 tách phần hiển thị thẻ thành thành phần dùng chung, không đổi trường của thẻ

## Ngoài phạm vi

- Chọn đội, chọn tuyến và tuyến tránh vùng ngập (F14, F23).
- Nội dung mẫu tin gửi người dân (F16); spec này chỉ quy định thời điểm gửi.
- Ứng dụng hiện trường và hàng đợi thao tác ngoại tuyến (F29, GĐ2+).
- Đăng nhập thật của đội trưởng (F26).
- Sổ trạng thái hộ, hàng rà soát và chỉ số độ phủ (F38); F15 chỉ cung cấp thao tác đánh dấu từ phía đội.

## Giả định (Assumptions)

- Ở GĐ0 đội trưởng đăng nhập bằng tài khoản demo gắn với một đội cố định; đăng nhập thật thuộc F26.
- Kênh nhắn tin thuộc F05 (Tiến làm chủ); spec này chỉ yêu cầu thẻ xem được ở giao diện hiện trường cho 12/12.
- Phụ thuộc bên ngoài (kênh nhắn tin) phải có bản giả lập đi kèm; giao diện ghi rõ "mô phỏng" khi dùng bản giả lập, để không ai hiểu là đã nối với kênh thật (luật chung của kế hoạch, #2 mục A5).
- Dấu "đã kiểm tra" từng nhà (US 6) ghi vào sổ trạng thái hộ của F38 (PR #25), vốn đã có trạng thái `da_kiem_tra` và nguồn `doi_danh_dau` dành cho dấu của đội; F15 không giữ bản sao trạng thái hộ.
- Quy tắc chọn đội và tuyến thuộc F14; F15 chỉ nhận kết quả đã duyệt.
- Tuyến ở GĐ0 là đường dẫn hoặc ảnh tĩnh tính sẵn; tuyến tránh vùng ngập thuộc F23.
- Mẫu tin gửi người dân thuộc F16; F15 chỉ quy định thời điểm gửi (FR-010).
- Tiêu chí chấp nhận gốc của F15 trong `docs/FEATURES.md` được dùng nguyên (AC-F15-01 đến AC-F15-03); chỉ được bổ sung (AC-F15-04 trở đi, trong đó AC-F15-18 và AC-F15-19 theo kế hoạch chung #13).

## Hiện trạng (đối chiếu mã ngày 23/12/2026, commit 6815f6e)

Chỉ các dòng ghi "cập nhật 22/12", "23/12" được đối chiếu lại gần đây; các dòng khác giữ kết quả của lần 18/12/2026, `9116a33`.

Đối chiếu bằng cách đọc mã và chạy luồng giao đội qua giao diện lập trình trên `feat/khung-du-an`: đề xuất phương án, từ chối khi cán bộ trực tự duyệt, chỉ huy duyệt. Cột "Việc còn lại" trỏ tới mã việc trong `tasks.md`.

| AC-ID | Trạng thái | Bằng chứng (tệp:dòng, tên kiểm thử) | Việc còn lại |
|---|---|---|---|
| AC-F15-01 | Đạt | `backend/tests/test_task_cards.py::test_card_created_once_after_approval`; gửi qua kênh: `backend/tests/test_team_channel.py::test_card_reaches_the_team_after_approval` (đối chiếu 24/12, Claude, Minh chưa rà) | — |
| AC-F15-02 | Đạt | `backend/tests/test_team_buttons.py::test_accept_resolve_block_paths`; `backend/tests/test_center_flow.py::test_full_rescue_flow` (cập nhật 23/12, Claude, Minh chưa rà) | — |
| AC-F15-03 | Đạt | `backend/tests/test_contact_assigned_team.py::test_other_team_cannot_see_contact`; `backend/tests/test_team_cards_api.py::test_other_team_is_refused_and_recorded`; `backend/tests/test_contact_visibility.py::test_other_team_never_sees_contact` (cập nhật 23/12, Claude, Minh chưa rà) | — |
| AC-F15-04 | Đạt | `backend/tests/test_task_cards.py::test_no_card_when_blocked`; `backend/tests/test_center_flow.py::test_full_rescue_flow` (cập nhật 23/12, Claude, Minh chưa rà) | — |
| AC-F15-05 | Đạt | `backend/tests/test_task_card_idempotency.py::test_rerun_keeps_one_card` (cập nhật 23/12, Claude, Minh chưa rà) | — |
| AC-F15-06 | Đạt | `backend/tests/test_task_card_updates.py::test_card_shows_changed_fields` (cập nhật 23/12, Claude, Minh chưa rà) | — |
| AC-F15-07 | Đạt | `backend/tests/test_team_arrived.py::test_arrived_records_time_without_state_change`; bàn trực thấy giờ tới: `web/e2e/field-card.spec.ts` (cập nhật 23/12, Claude, Minh chưa rà) | — |
| AC-F15-08 | Đạt | `backend/tests/test_center_flow.py::test_full_rescue_flow` (đội về "sẵn sàng"); `backend/src/cuunan/service/center.py:751-752` | — |
| AC-F15-09 | Đạt | `backend/tests/test_team_buttons.py::test_accept_resolve_block_paths` (cập nhật 23/12, Claude, Minh chưa rà) | — |
| AC-F15-10 | Đạt | `backend/tests/test_team_arrived.py::test_double_tap_once`; `backend/tests/test_team_arrived.py::test_wrong_state_message_vi` (cập nhật 23/12, Claude, Minh chưa rà) | — |
| AC-F15-11 | Đạt | `backend/tests/test_team_scope_buttons.py::test_other_team_leader_cannot_accept` (chế độ đăng nhập; ở chế độ demo đội là do người gọi tự khai) (cập nhật 23/12, Claude, Minh chưa rà); đội hỗ trợ khai mã đội chính: `backend/tests/test_team_scope_support.py::test_support_leader_cannot_press_as_the_lead_team` (30/12, Claude, Hiếu chưa rà) | — |
| AC-F15-12 | Đạt | `backend/tests/test_contact_assigned_team.py::test_old_team_loses_contact`; `backend/tests/test_team_cards_api.py::test_revoked_card_is_only_a_notice` (cập nhật 23/12, Claude, Minh chưa rà) | — |
| AC-F15-13 | Đạt | `backend/tests/test_center_flow.py::test_raw_phone_never_stored_outside_vault` (nhật ký không chứa số điện thoại) | — |
| AC-F15-14 | Đạt | `backend/tests/policy/test_pol_009_no_eta_before_en_route.py::test_eta_before_en_route_blocked`; `backend/tests/policy/test_pol_009_no_eta_before_en_route.py::test_no_eta_promise_before_en_route`; `backend/tests/test_team_citizen_messages.py::test_on_the_way_only_after_accept` (cập nhật 23/12, Claude, Minh chưa rà) | — |
| AC-F15-15 | Đạt | `backend/tests/test_team_citizen_messages.py::test_on_the_way_only_after_accept` (cập nhật 23/12, Claude, Minh chưa rà) | — |
| AC-F15-16 | Đạt | `backend/tests/test_team_channel.py::test_channel_replies_use_same_rules` (bản mô phỏng); `backend/tests/test_team_channel_adapter.py::test_channel_replies_use_same_rules` (bộ nối Telegram trên máy chủ Bot API giả, chưa thử với Telegram thật) (24/12, Claude, Minh chưa rà) | — |
| AC-F15-17 | Đạt | `backend/tests/test_team_channel.py::test_channel_down_flags_console` (24/12, Claude, Minh chưa rà): máy chủ báo cờ cho bàn trực. Giao diện `web/e2e/field-card.spec.ts` (30/12/2026). Dữ liệu tổng hợp, giả lập riêng phản hồi kênh lỗi. | — |
| AC-F15-18 | Đạt | `backend/tests/test_card_household_check.py::test_team_marks_household_checked` (18/12/2026): máy chủ ghi dấu qua sổ hộ F38. Giao diện `web/e2e/field-card.spec.ts` (30/12/2026). Dữ liệu tổng hợp, giả lập riêng phản hồi kênh lỗi. | — |
| AC-F15-19 | Đạt | `backend/tests/test_card_household_check.py::test_other_team_cannot_mark`; `backend/tests/test_card_household_check.py::test_revoked_card_cannot_mark` (18/12/2026); `backend/tests/test_team_scope_support.py::test_support_leader_cannot_use_the_lead_card_for_households` (30/12/2026) | — |
| AC-F15-20 | Đạt | `backend/tests/test_place_note.py::test_the_team_reads_what_the_point_is_and_which_hamlet_was_named`, `::test_a_pin_from_the_desk_takes_the_note_off_the_card` (25/12, Claude, Minh chưa rà) | — |

### Đối chiếu chi tiết

| Đã có | Còn thiếu so với tiêu chí chấp nhận |
|---|---|
| Sau khi chỉ huy duyệt, sự vụ sang `ASSIGNED`, đội chuyển sang "đang làm nhiệm vụ", người dân nhận tin báo đội đã được phân công | Đã có thẻ nhiệm vụ (T004 đến T007): tọa độ, Plus Code, địa chỉ mới và cũ, nhóm dễ tổn thương, có số liên lạc hay không. Trang hiện trường chưa hiện đủ trường (T008) |
| Bốn nút của đội: Nhận → `EN_ROUTE`; Đã tới ghi `arrived_at`, không đổi trạng thái; Đã đưa ra an toàn → `RESOLVED`; Không tiếp cận được → `BLOCKED` rồi về `TRIAGED` để phân công lại. Mỗi thao tác có bản ghi nhật ký; chỉ đội trưởng hoặc chỉ huy được bấm | — |
| Kiểm tra sự vụ có đúng đang giao cho đội được nêu | Đã có từ F26 T010 ở chế độ đăng nhập: đội lấy từ tài khoản. Ở chế độ demo đội là do người gọi tự khai |
| Plus Code đọc được khi người dân gửi mã vào; thẻ có Plus Code sinh từ tọa độ (`backend/src/cuunan/geo/pluscode.py`, T004) | — |
| Số điện thoại nằm ở kho riêng, mọi nơi chỉ thấy `contact_ref`; giao diện chỉ biết "có liên lạc hay không" | Máy chủ đã có `GET /api/cards/{card_id}/contact` (T018, 23/12/2026); còn nút "Xem số" trên trang hiện trường (T020) |
| Trang "Hiện trường" trên giao diện web có nút Nhận, Đã tới, báo an toàn, không tiếp cận được; thẻ có khóa chống lặp (T002, T005); gửi được qua bot Telegram của đội (T025, tắt mặc định) | Bàn trực chưa hiện cờ "đội chưa nhận qua kênh nhắn tin" và nhãn "mô phỏng" (T026) |

**Phát hiện chéo cho F16 (Tiến).** Mẫu tin gửi người dân lúc giao đội đang hứa "dự kiến tới trong khoảng N phút" ngay khi đội được phân công, trước khi đội bấm Nhận. Hiến pháp nguyên tắc XII quy định tin gửi người dân "không hứa giờ đến khi đội chưa lên đường". F15 quy định thời điểm (FR-010); nội dung mẫu thuộc F16.
