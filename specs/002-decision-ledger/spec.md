# F02 — Nhật ký quyết định chỉ ghi thêm, nối chuỗi băm

**Mã tính năng**: F02
**Mô-đun**: M7 (Lớp Tin cậy)
**Giai đoạn**: GĐ0 + GĐ1
**Cỡ**: S
**Vai phụ trách**: Vai B (backend và điều phối); phối hợp Vai E (kiểm thử, kho lưu bền), Vai C (che dữ liệu cá nhân), Vai D (giao diện), Vai A (pháp lý)
**Chủ spec**: Minh (theo #2)
**Nhánh spec**: `docs/speckit-specs`
**Thư mục**: `specs/002-decision-ledger/`
**Ngày tạo**: 2026-12-10
**Trạng thái**: Nháp
**Đầu vào**: `docs/FEATURES.md` mục 3, F02 (cùng dòng F02 ở mục 2 và sơ đồ phụ thuộc mục 1); hiến pháp `.specify/memory/constitution.md` nguyên tắc I, V, VI, VIII; ADR-0005, ADR-0008; `docs/kien-truc/README.md` mục 6

## Tóm tắt

Nhật ký quyết định là phần "hệ thống chứng minh" của [Tên dự án]. Mọi chuyển trạng thái, đề xuất của
hệ thống, phê duyệt, ghi đè và kết quả chặn của cổng chính sách được ghi thành một bản ghi chỉ ghi thêm;
mỗi bản ghi chứa băm của bản ghi trước, nên mọi lần sửa, xóa hay chèn đều bị phép kiểm chứng phát hiện và
chỉ ra vị trí. GĐ0 (Vòng Loại 12/12/2026) chốt bốn việc: kho lưu bền chặn sửa và xóa; bản ghi phê duyệt có
người duyệt và băm đầu vào; nhật ký không chứa dữ liệu cá nhân thô; thời điểm lấy từ một đồng hồ chung. GĐ1
(Chung kết 08/01/2027) thêm xuất nhật ký, công cụ kiểm chứng độc lập cho giám khảo, phép kiểm toán bất
biến trên nhật ký và kho thí điểm nhiều người dùng. Giá trị đo được: mọi lần can thiệp trong bộ kiểm thử bị
phát hiện đúng vị trí, và thời gian ghi trung vị ≤ 5 ms [Mục tiêu].

## Clarifications

### Phiên 2026-12-10

- H: "Vị trí 50" ở AC-F02-01 đếm từ 0 hay từ 1, và phép kiểm chứng báo vị trí bằng gì? → Đ: Vị trí là số
  thứ tự của bản ghi (`seq`), đếm từ 0, đúng con số ở cột "#" của bảng nhật ký trên bàn trực. "Bản ghi thứ
  50" ở AC-F02-01 là bản ghi có số thứ tự 50. Phép kiểm chứng trả kết quả có cấu trúc: hợp lệ hay không, số
  thứ tự đứt đầu tiên, loại lỗi (sai số thứ tự, sai liên kết với bản ghi trước, sai băm), số bản ghi và đầu
  chuỗi (FR-003).
- H: Nhật ký không xóa được, vậy xử lý dữ liệu cá nhân thế nào: lý do, ghi chú do người gõ tự do, và tọa độ
  khi người trực ghim vị trí? → Đ: Không ghi dữ liệu cá nhân thô vào nhật ký (hiến pháp nguyên tắc VI và
  VIII). Chữ tự do được che trước khi ghi: số điện thoại thành "[SĐT]", tên người đứng sau danh xưng thành
  "[TÊN]"; việc che không bao giờ làm mất bản ghi. Bản ghi ghim vị trí chỉ ghi mức phân giải, mã xã và băm
  vị trí có muối riêng của nơi triển khai; tọa độ đầy đủ nằm ở kho sự vụ và theo chính sách lưu giữ (FR-009,
  FR-010). Lý do: dữ liệu vị trí của cá nhân là dữ liệu nhạy cảm, còn nhật ký phải giữ ít nhất 12 tháng và
  không xóa được.
- H: `approver_id` và `inputs_hash` là trường riêng của bản ghi hay chỉ nằm trong phần nội dung, và hành
  động nào bắt buộc có? → Đ: Là hai trường riêng của `DecisionLogEntry`, như ADR-0008 liệt kê, để kho thí
  điểm có cột tương ứng và phép kiểm toán đọc thẳng được. Bắt buộc có `approver_id` trùng mã người quyết khi
  tác nhân là người và hành động là: duyệt hoặc từ chối kế hoạch điều động, chuyển sự vụ sang `ASSIGNED`
  hoặc `REJECTED`, đổi mức ưu tiên, xuất nhật ký. Bắt buộc có `inputs_hash` với đề xuất và quyết định về kế
  hoạch điều động (cùng một giá trị, để chứng minh thứ được duyệt chính là thứ được đề xuất) và với lần đổi
  mức (băm quyết định mức bị ghi đè). Trường để trống không đưa vào dạng chuẩn hóa, nên chuỗi ghi trước thay
  đổi vẫn kiểm chứng được (FR-001, FR-002, FR-007, FR-008).

## Kịch bản người dùng và kiểm thử (User Scenarios & Testing) *(bắt buộc)*

### User Story 1 — Nhật ký chỉ ghi thêm, tự phát hiện mọi lần sửa hoặc xóa [GĐ0] (Ưu tiên story: Cao)

**Vai trò người dùng**: quản trị viên (`quan_tri`) kiểm chứng chuỗi; người chỉ huy (`chi_huy`) và giám khảo xem kết quả; người điều khiển demo

Mỗi quyết định được ghi thêm vào cuối chuỗi và không sửa, xóa được ở kho lưu. Khi có người can thiệp thẳng
vào kho (sửa một trường, xóa hay chèn một bản ghi), phép kiểm chứng chỉ ra số thứ tự đứt đầu tiên và thanh
trạng thái của bàn trực đổi từ "Nhật ký hợp lệ" sang "Nhật ký: chuỗi băm lỗi". Tắt máy rồi mở lại, chuỗi
được nạp lại nguyên vẹn và ghi tiếp đúng chỗ.

**Vì sao ưu tiên này**: nhật ký là một trong năm thứ không bao giờ cắt khỏi GĐ0 (`docs/FEATURES.md` mục 2).
Không có nó thì hệ thống không chứng minh được ai đã quyết điều gì.

**Kiểm thử độc lập**: dựng nhật ký tổng hợp 100 bản ghi trong kho lưu bền, can thiệp thẳng vào kho rồi chạy
phép kiểm chứng; không cần luồng tiếp nhận hay điều động.

**Kịch bản chấp nhận**:

1. **AC-F02-01** — **Given** nhật ký 100 bản ghi hợp lệ, **When** sửa một trường của bản ghi thứ 50 trong
   kho lưu, **Then** `verify()` báo lỗi và chỉ đúng vị trí 50. (Nguyên văn tiêu chí 1 của F02.)
2. **AC-F02-02** — **Given** kho lưu bền của nhật ký trên máy demo, **When** chạy lệnh sửa hoặc xóa trên
   bảng nhật ký, **Then** lệnh bị từ chối. (Tiêu chí 2 của F02; chỉ thay tên công nghệ của kho và của
   lệnh bằng lời nghiệp vụ.)
3. **AC-F02-04** — **Given** 1.000 lần ghi liên tiếp trên laptop demo, **When** đo, **Then** thời gian ghi
   trung vị ≤ 5 ms `[Mục tiêu]`. (Nguyên văn tiêu chí 4 của F02.)
4. **AC-F02-05** — **Given** nhật ký 100 bản ghi hợp lệ trong kho lưu, **When** xóa bản ghi có số thứ tự 50,
   hoặc chèn một bản ghi giả vào giữa chuỗi mà không tính lại các bản ghi phía sau, **Then** phép kiểm chứng
   báo lỗi, chỉ ra số thứ tự đứt đầu tiên (50 với ca xóa), và cờ nhật ký trên bàn trực chuyển sang "chuỗi
   băm lỗi".
5. **AC-F02-06** — **Given** máy chủ demo đang ghi nhật ký vào kho lưu bền và đã có 30 bản ghi, **When**
   tiến trình bị tắt đột ngột rồi khởi động lại, **Then** nhật ký nạp lại đủ 30 bản ghi, phép kiểm chứng báo
   hợp lệ trước khi nhận ghi mới, và bản ghi kế tiếp mang số thứ tự 30, nối đúng đầu chuỗi cũ.
6. **AC-F02-07** — **Given** một tin kêu cứu hợp lệ đi hết luồng tiếp nhận, **When** đếm bản ghi chuyển
   trạng thái của sự vụ, **Then** số bản ghi đúng bằng số chuyển thành công (I7); **Given** toàn bộ kịch bản
   S1 đã phát lại, **When** chạy phép kiểm chứng, **Then** chuỗi hợp lệ.

---

### User Story 2 — Ghi rõ ai quyết định gì, không lộ dữ liệu cá nhân [GĐ0] (Ưu tiên story: Cao)

**Vai trò người dùng**: người chỉ huy (`chi_huy`) duyệt điều động; cán bộ trực bàn xã (`truc_xa`) đổi mức, gọi lại, ghim vị trí; giám khảo và người đánh giá đọc nhật ký

Khi người duyệt kế hoạch, đổi mức hay bác bỏ sự vụ, bản ghi cho biết ai quyết, theo phiên bản bộ quy tắc
nào, dựa trên đầu vào nào (qua băm), mà không chứa số điện thoại, họ tên hay tọa độ thô, kể cả khi người
trực gõ những thứ đó vào ô lý do. Mọi bản ghi lấy thời điểm từ cùng một đồng hồ, kể cả khi phát lại kịch
bản.

**Vì sao ưu tiên này**: AG3 và AG4 đòi ghi lại mọi phê duyệt và ghi đè; giám khảo sẽ đọc bảng nhật ký
trong buổi demo; nhật ký không xóa được, nên dữ liệu cá nhân đã lọt vào là không gỡ ra được nữa.

**Kiểm thử độc lập**: chạy luồng tiếp nhận, đề xuất, duyệt trên dữ liệu tổng hợp, rồi đọc các bản ghi phê
duyệt, đổi mức, ghim vị trí và bản ghi chặn của cổng chính sách.

**Kịch bản chấp nhận**:

1. **AC-F02-03** — **Given** một lần phê duyệt điều động, **When** ghi nhật ký, **Then** bản ghi có
   `approver_id`, `ruleset_version`, `inputs_hash` và không chứa chuỗi có dáng số điện thoại hay họ tên.
   (Nguyên văn tiêu chí 3 của F02.)
2. **AC-F02-08** — **Given** sự vụ đang ở P1, **When** cán bộ trực xã hạ xuống P2 kèm lý do, **Then** có
   đúng một bản ghi đổi mức với tác nhân là người, `approver_id` là người đó, mức cũ, mức mới, lý do và
   `inputs_hash` của quyết định mức bị ghi đè; **When** làm cùng thao tác nhưng bỏ trống lý do, **Then**
   thao tác bị chặn và nhật ký có một bản ghi chặn của cổng chính sách nêu mã luật.
3. **AC-F02-09** — **Given** người trực gõ lý do không dấu, viết tắt "goi lai 0900 000 123 gap ba Lan o thon
   My Xuan, ko lien lac dc nua", **When** ghi nhật ký, **Then** lý do trong bản ghi là "goi lai [SĐT] gap ba
   [TÊN] o thon My Xuan, ko lien lac dc nua", bản ghi vẫn được ghi và chuỗi vẫn hợp lệ.
4. **AC-F02-10** — **Given** người trực ghim vị trí cho một sự vụ đang thiếu vị trí, **When** ghi nhật ký,
   **Then** bản ghi ghim vị trí chỉ có mức phân giải, mã xã và băm vị trí, không có vĩ độ hay kinh độ thô;
   tọa độ đầy đủ chỉ nằm trong kho sự vụ.
5. **AC-F02-11** — **Given** đang phát lại kịch bản với đồng hồ kịch bản (sáng 19/11/2025), **When** cổng
   chính sách chặn một hành động, **Then** bản ghi chặn mang thời điểm theo đồng hồ kịch bản, và thời điểm
   các bản ghi trong cùng lần phát lại không đi lùi.

---

### User Story 3 — Xuất nhật ký, kiểm chứng độc lập và kiểm toán bất biến [GĐ1] (Ưu tiên story: Trung bình)

**Vai trò người dùng**: người chỉ huy (`chi_huy`) và quản trị viên (`quan_tri`) xuất nhật ký; giám khảo và người đánh giá kiểm chứng trên máy riêng

Người có quyền bấm "Xuất nhật ký" trên bàn trực và nhận tệp gồm toàn bộ chuỗi kèm tóm tắt. Giám khảo chạy
công cụ kiểm chứng độc lập, không cần mã của sản phẩm và không cần mạng. Báo cáo nhanh in đầu chuỗi làm neo
để phát hiện việc cắt đuôi hay viết lại chuỗi. Phép kiểm toán đọc nhật ký và báo mọi vi phạm AG4, I1, I6.

**Vì sao ưu tiên này**: phạm vi GĐ1 của F02 là "hiển thị và xuất trên giao diện" (`docs/FEATURES.md` mục
2). Phần hiển thị đã có; phần xuất, kiểm chứng độc lập và neo chống cắt đuôi (rủi ro nêu ở ADR-0008) còn
thiếu. Để mức Trung bình vì Vòng Loại vẫn chứng minh được bằng phép kiểm chứng trên bàn trực.

**Kiểm thử độc lập**: xuất nhật ký sau một lần phát lại S1, sửa tệp xuất, chạy công cụ kiểm chứng độc lập.

**Kịch bản chấp nhận**:

1. **AC-F02-12** — **Given** nhật ký có hơn 5.000 bản ghi sau nhiều lần phát lại, **When** người chỉ huy
   bấm "Xuất nhật ký" trên bàn trực, **Then** nhận một tệp mỗi dòng một bản ghi gồm toàn bộ chuỗi từ số thứ
   tự 0 (không cắt ở 200 hay 5.000 bản ghi), kèm tóm tắt gồm số bản ghi, đầu chuỗi và thời điểm xuất; đầu
   chuỗi trong tóm tắt trùng đầu chuỗi đang hiện trên bàn trực.
2. **AC-F02-13** — **Given** tệp xuất bị sửa một ký tự ở bản ghi số thứ tự 120, **When** giám khảo chạy
   công cụ kiểm chứng độc lập trên máy không có mạng và không cài mã của sản phẩm, **Then** công cụ báo
   chuỗi đứt tại số thứ tự 120; với tệp chưa sửa, công cụ báo hợp lệ và cho cùng đầu chuỗi như phép kiểm
   chứng của hệ thống.
3. **AC-F02-14** — **Given** người dùng có vai trò `truc_xa` hoặc `doi_truong`, **When** yêu cầu xuất toàn
   bộ nhật ký ra ngoài hệ thống, **Then** yêu cầu bị từ chối với thông báo tiếng Việt và nhật ký có bản ghi
   chặn của cổng chính sách; **When** `chi_huy` xuất thành công, **Then** nhật ký có một bản ghi xuất mang
   `approver_id`, số bản ghi và đầu chuỗi đã xuất.
4. **AC-F02-15** — **Given** một báo cáo nhanh lúc 10:00 đã in đầu chuỗi và số thứ tự cuối N, **When** sau
   đó kho bị cắt bỏ các bản ghi từ một số thứ tự không lớn hơn N trở đi, hoặc bị viết lại toàn bộ rồi tính
   lại băm, **Then** đối chiếu neo in trên báo cáo với nhật ký hiện tại báo "nhật ký không khớp neo" kèm số
   thứ tự N.
5. **AC-F02-16** — **Given** nhật ký dựng tay có một bản ghi xếp mức do hệ thống đưa sự vụ từ P1 xuống P2
   mà không có bản ghi đổi mức của người, và một bản ghi chuyển sang trạng thái được giao đội thiếu
   `approver_id`, **When** chạy phép kiểm toán bất biến trên nhật ký, **Then** báo đúng hai vi phạm (AG4 và
   I1) kèm số thứ tự bản ghi; **Given** nhật ký sau khi phát lại kịch bản S1, **When** chạy kiểm toán,
   **Then** báo 0 vi phạm `[Mục tiêu]`.

---

### User Story 4 — Kho thí điểm dùng chung vẫn chỉ ghi thêm [GĐ1] (Ưu tiên story: Thấp)

**Vai trò người dùng**: quản trị viên (`quan_tri`) vận hành kho thí điểm nhiều người dùng

Ở kho nhiều người dùng của giai đoạn thí điểm, tài khoản ứng dụng chỉ được thêm và đọc nhật ký; sửa, xóa,
làm rỗng đều bị từ chối. Hai phiên ghi cùng lúc không làm chuỗi phân nhánh. Nút xử lý chạy lại sau khi tiếp
tục từ điểm khôi phục không ghi trùng.

**Vì sao ưu tiên này**: Chung kết vẫn chạy trên kho một máy. Kho thí điểm chuẩn bị cho GĐ2+, nhưng lược đồ
hiện có lỗi quyền phải sửa trước khi bất kỳ ai dùng, nên vẫn đưa vào GĐ1 ở mức Thấp.

**Kiểm thử độc lập**: dựng kho thí điểm trong môi trường kiểm thử tự động, đăng nhập bằng tài khoản ứng dụng rồi chạy các thao tác.

**Kịch bản chấp nhận**:

1. **AC-F02-17** — **Given** kho thí điểm khởi tạo theo lược đồ của dự án và tài khoản ứng dụng chỉ có quyền
   thêm và đọc nhật ký, **When** tài khoản đó ghi một bản ghi mới, **Then** ghi thành công và nối đúng đầu
   chuỗi; **When** cùng tài khoản đó sửa, xóa hoặc làm rỗng bảng nhật ký, **Then** lệnh bị từ chối.
2. **AC-F02-18** — **Given** hai phiên ghi cùng đọc một đầu chuỗi, **When** cả hai cùng ghi bản ghi kế
   tiếp, **Then** đúng một bản ghi được nhận, bản ghi kia bị từ chối vì nối sai đầu chuỗi và được ghi lại
   sau, chuỗi không phân nhánh.
3. **AC-F02-19** — **Given** nút áp dụng quyết định của người đã ghi bản ghi nhật ký nhưng tiến trình dừng
   trước khi lưu điểm khôi phục, **When** đồ thị xử lý tiếp tục từ điểm khôi phục và chạy lại nút đó,
   **Then** không có bản ghi trùng cho cùng quyết định.

---

### Trường hợp biên (Edge Cases)

- Lý do gõ toàn chữ thường không dấu ("gap ba lan roi"): bộ che không nhận ra tên; đây là giới hạn đã biết.
  Ô lý do trên bàn trực nhắc "Không ghi họ tên, số điện thoại" (F13). Số điện thoại thì vẫn bị che.
- Số máy bàn, số viết tách nhóm hoặc có dấu chấm, số có mã quốc gia: che như số di động. Bộ nhận dạng dùng
  chung với cổng tiếp nhận; lỗi bỏ sót số máy bàn ở cổng tiếp nhận do F05, F06 sửa.
- Tin không dấu, teencode hay dùng tên huyện, tỉnh trước 1/7/2025: nhật ký không lưu văn bản tin gốc, chỉ
  lưu mã tin, nên các biến thể này chỉ chạm nhật ký qua ô lý do và ghi chú (AC-F02-09).
- Chuỗi đứt khi khởi động: GĐ0 đóng an toàn, máy chủ từ chối khởi động và in rõ số thứ tự đứt; quản trị
  viên lưu trữ kho cũ rồi khởi động với chuỗi mới theo `quickstart.md`. GĐ1 cân nhắc chế độ chỉ đọc.
- Dòng cuối của tệp lưu dở dang do mất điện: không tự cắt bỏ, coi như chuỗi đứt và xử lý như trên.
- Phát lại kịch bản hai lần mà không khởi động lại: đồng hồ kịch bản lùi về đầu kịch bản, nên thời điểm đi
  lùi giữa hai lần phát lại. Lệnh làm mới thuộc F04; AC-F02-11 chỉ đòi không lùi trong một lần phát lại.
- Hai tiến trình máy chủ cùng mở một kho để ghi: kho từ chối bản ghi nối sai đầu chuỗi; mỗi chuỗi chỉ có một
  tiến trình ghi (ADR-0008).
- Người có toàn quyền trên máy tắt cơ chế chặn của kho rồi sửa và tính lại toàn bộ chuỗi: kho một máy không
  ngăn được; phát hiện bằng neo đầu chuỗi đã in hoặc đã gửi ra ngoài (AC-F02-15); ký số đầu chuỗi là GĐ2+.
- Đầu ra của mô hình ngôn ngữ chỉ vào nhật ký sau khi qua hợp đồng, với tác nhân `model` và phiên bản mô
  hình; mô hình không bao giờ tự ghi.
- Lý do gộp tin có khóa nhận diện hộ (chữ cái đầu tên sau danh xưng, tuổi, tên thôn): là định danh gián
  tiếp, giữ ở GĐ0 và GĐ1 vì dữ liệu là tổng hợp; phải rút gọn trước thí điểm (câu hỏi mở cho Vai A).

## Yêu cầu (Requirements) *(bắt buộc)*

### Yêu cầu chức năng (Functional Requirements)

- **FR-001**: Hệ thống PHẢI ghi mỗi quyết định thành một `DecisionLogEntry` chỉ ghi thêm, gồm: số thứ tự
  liên tục từ 0, thời điểm, loại tác nhân (`human`, `system`, `model`) và mã tác nhân, hành động, mã sự vụ
  (nếu có), nội dung, `ruleset_version`, `model_version` (nếu có), `approver_id` (khi người quyết),
  `inputs_hash` (khi có đầu vào quyết định), `prev_hash`, `hash` (AC-F02-03, AC-F02-07)
- **FR-002**: `hash` PHẢI là băm một chiều 256 bit của dạng chuẩn hóa của bản ghi: mọi trường trừ `hash`,
  kể cả `prev_hash`; khóa sắp theo thứ tự; mã hóa UTF-8; không khoảng trắng thừa; trường thêm sau mà để
  trống thì không đưa vào. Bản ghi đầu có `prev_hash` là 64 chữ số 0 (AC-F02-01, AC-F02-13)
- **FR-003**: Phép kiểm chứng PHẢI tính lại toàn chuỗi và trả kết quả có cấu trúc: hợp lệ hay không, số thứ
  tự đứt đầu tiên, loại lỗi, số bản ghi, đầu chuỗi (AC-F02-01, AC-F02-05)
- **FR-004**: Kho lưu bền PHẢI từ chối ngay tại kho mọi lệnh sửa, xóa bản ghi nhật ký và mọi bản ghi mới
  không nối đúng đầu chuỗi (sai số thứ tự hoặc sai `prev_hash`) (AC-F02-02, AC-F02-18)
- **FR-005**: Khi khởi động, hệ thống PHẢI nạp lại nhật ký từ kho lưu bền và kiểm chứng trước khi nhận ghi
  mới; chuỗi đứt thì KHÔNG ĐƯỢC ghi tiếp và phải báo số thứ tự đứt (AC-F02-06)
- **FR-006**: Mỗi chuyển trạng thái thành công PHẢI sinh đúng một bản ghi; chuyển bị từ chối KHÔNG ĐƯỢC sinh
  bản ghi nào (I7) (AC-F02-07)
- **FR-007**: Bản ghi quyết định của người (duyệt hoặc từ chối kế hoạch, chuyển sang `ASSIGNED` hoặc
  `REJECTED`, đổi mức ưu tiên, xuất nhật ký) PHẢI có `approver_id` trùng mã tác nhân; thiếu thì hợp đồng
  từ chối (AC-F02-03, AC-F02-08, AC-F02-14)
- **FR-008**: `inputs_hash` PHẢI là băm dạng chuẩn hóa của đầu vào quyết định: với kế hoạch điều động là
  mọi trường của kế hoạch trừ trạng thái duyệt và người duyệt (mã kế hoạch, bộ giải và phiên bản, mục tiêu tối
  ưu, ảnh chụp lớp đường ngập, danh sách phân công, sự vụ chưa có đội, thời điểm tạo); bản ghi đề xuất và bản ghi
  duyệt của cùng kế hoạch PHẢI có cùng giá trị; với lần đổi mức là quyết định mức bị ghi đè (AC-F02-03,
  AC-F02-08)
- **FR-009**: Hệ thống PHẢI che chữ tự do (lý do, ghi chú) trước khi ghi: số điện thoại thành "[SĐT]", tên
  người sau danh xưng thành "[TÊN]". Hệ thống KHÔNG ĐƯỢC từ chối ghi vì có dữ liệu cá nhân, vì mất bản ghi
  còn tệ hơn (AC-F02-03, AC-F02-09)
- **FR-010**: Nhật ký KHÔNG ĐƯỢC chứa số điện thoại, họ tên hay tọa độ thô; bản ghi ghim vị trí chỉ ghi mức
  phân giải, mã xã và băm vị trí có muối riêng của nơi triển khai (AC-F02-10)
- **FR-011**: Thời điểm của mọi bản ghi, kể cả bản ghi của cổng chính sách, PHẢI lấy từ đồng hồ chung của
  hệ thống (đồng hồ kịch bản khi phát lại); trong một lần chạy, thời điểm không đi lùi (AC-F02-11)
- **FR-012**: Hệ thống PHẢI cho đọc nhật ký theo sự vụ và đọc các bản ghi gần nhất, kèm đầu chuỗi và cờ hợp
  lệ để bàn trực hiển thị (AC-F02-05, AC-F02-12)
- **FR-013**: [GĐ1] Hệ thống PHẢI xuất toàn bộ chuỗi thành tệp mỗi dòng một bản ghi, kèm tóm tắt (số bản
  ghi, đầu chuỗi, thời điểm xuất, phiên bản dạng chuẩn hóa). Xuất ra ngoài là hành động có hậu quả: đi qua
  cổng chính sách và sinh một bản ghi xuất (AC-F02-12, AC-F02-14)
- **FR-014**: [GĐ1] PHẢI có công cụ kiểm chứng độc lập chạy ngoại tuyến, không phụ thuộc mã của sản phẩm,
  tái lập dạng chuẩn hóa theo đặc tả công khai trong `contracts/` của tính năng (AC-F02-13)
- **FR-015**: [GĐ1] Báo cáo nhanh PHẢI in đầu chuỗi và số thứ tự cuối làm neo; hệ thống PHẢI đối chiếu được
  một neo với nhật ký hiện tại (AC-F02-15)
- **FR-016**: [GĐ1] PHẢI có phép kiểm toán bất biến trên nhật ký: AG4 và I3 (mọi lần mức rời P1 có bản ghi
  đổi mức của người kèm lý do), I1 (mọi chuyển sang `ASSIGNED` do `chi_huy` và có `approver_id`), I6 (mọi
  chuyển sang `REJECTED` do người); báo vi phạm kèm số thứ tự (AC-F02-16)
- **FR-017**: [GĐ1] Ở kho thí điểm, tài khoản ứng dụng chỉ được thêm và đọc; sửa, xóa, làm rỗng bị từ chối;
  ghi đồng thời không làm chuỗi phân nhánh (AC-F02-17, AC-F02-18)
- **FR-018**: [GĐ1] Bản ghi sinh trong nút xử lý có thể chạy lại sau khi tiếp tục PHẢI mang khóa chống lặp;
  ghi lại cùng khóa trả về bản ghi cũ, không sinh bản ghi mới (AC-F02-19)
- **FR-019**: Mô hình ngôn ngữ KHÔNG ĐƯỢC ghi thẳng vào nhật ký; đầu ra của mô hình chỉ được ghi sau khi
  qua hợp đồng, với tác nhân `model` và `model_version` (hiến pháp nguyên tắc II)

### Thực thể chính (Key Entities)

- **DecisionLogEntry**: một dòng nhật ký; trường liệt kê ở FR-001; nối với sự vụ qua mã sự vụ nhưng không
  ràng buộc khóa ngoại, vì nhật ký phải sống lâu hơn dữ liệu nghiệp vụ.
- **Kết quả kiểm chứng**: hợp lệ hay không, số thứ tự đứt đầu tiên, loại lỗi, số bản ghi, đầu chuỗi.
- **Tóm tắt xuất** (GĐ1): số bản ghi, đầu chuỗi, thời điểm xuất, phiên bản dạng chuẩn hóa, người duyệt xuất.
- **Neo đầu chuỗi** (GĐ1): cặp (số thứ tự, băm) in trên báo cáo nhanh hoặc gửi ra ngoài.
- **Vi phạm kiểm toán** (GĐ1): mã bất biến, số thứ tự bản ghi, mã sự vụ, mô tả tiếng Việt.

## Hợp đồng dữ liệu vào/ra

| Hướng | Hợp đồng | Trường dùng tới | Validator ngữ nghĩa cần có |
|---|---|---|---|
| Vào | `DecisionLogEntry` (bản nháp do bên ghi cung cấp) | loại và mã tác nhân, hành động, mã sự vụ, nội dung, `model_version`, `approver_id`, `inputs_hash` | không có trường lạ; `approver_id` bắt buộc và trùng mã tác nhân với quyết định của người (FR-007) |
| Vào | `DispatchPlan` | mã kế hoạch, bộ giải và phiên bản, mục tiêu, ảnh chụp lớp đường ngập, phân công, sự vụ chưa có đội, thời điểm tạo, người duyệt | băm đầu vào tính trên dạng chuẩn hóa của các trường này (FR-008) |
| Vào | `TriageDecision` | mức, luật kích hoạt, phiên bản bộ quy tắc, người quyết | băm quyết định mức bị ghi đè (FR-008) |
| Vào | `ProposedAction`, `PolicyVerdict` | hành động, tác nhân, mã luật, kết luận | kết luận chặn hoặc hỏi người sinh một bản ghi chặn của cổng chính sách |
| Vào | `Incident` | mã sự vụ, trạng thái | chỉ mã sự vụ đi vào nhật ký, không kèm dữ liệu cá nhân |
| Ra | `DecisionLogEntry` (đã có `hash`) | toàn bộ | số thứ tự liên tục; `prev_hash` bằng `hash` của bản ghi trước; băm tính lại khớp |
| Ra | `SitRep` (mới) | neo đầu chuỗi: số thứ tự và băm (GĐ1) | neo phải là bản ghi có thật trong chuỗi |

## Trạng thái nghiệp vụ chạm tới

Tính năng không đổi trạng thái sự vụ. Nó ghi lại mọi chuyển trạng thái mà hàm chuyển trạng thái trung tâm
(F01) thực hiện; phép kiểm toán ở GĐ1 đọc các chuyển sang `ASSIGNED` và `REJECTED` để kiểm I1 và I6.

## Bất biến liên quan

| Mã | Tính năng giữ bất biến thế nào | Kịch bản chứng minh |
|---|---|---|
| I7 | Mỗi chuyển thành công có đúng một bản ghi; chuỗi băm không đứt, và mọi chỗ đứt bị chỉ ra | AC-F02-01, AC-F02-02, AC-F02-05, AC-F02-06, AC-F02-07 |
| AG3 | Phê duyệt trước tác dụng phụ được ghi lại cùng người duyệt và băm đầu vào; xuất nhật ký ra ngoài đi qua cổng chính sách | AC-F02-03, AC-F02-14 |
| AG4 | Mọi lần ghi đè mức, nhất là hạ P1, có bản ghi của người kèm lý do; kiểm toán bắt được lần hạ P1 do hệ thống | AC-F02-08, AC-F02-16 |
| I3 | Như AG4: chỉ người hạ P1, có lý do, có bản ghi | AC-F02-08, AC-F02-16 |
| I1 | Bản ghi chuyển sang trạng thái được giao đội phải có `approver_id` của `chi_huy` | AC-F02-03, AC-F02-16 |
| I6 | Kiểm toán khẳng định mọi lần bác bỏ do người thực hiện | AC-F02-16 |
| AG6 | Nhật ký không chứa dữ liệu cá nhân thô, nên bản xuất không mang dữ liệu cá nhân ra ngoài | AC-F02-09, AC-F02-10 |
| AG7 | Ghi, kiểm chứng và kiểm toán chạy hoàn toàn cục bộ, không cần mạng | AC-F02-04, AC-F02-13 |
| AG8 | Ngưỡng thời gian ghi và mục tiêu 0 vi phạm gắn [Mục tiêu] cho tới khi đo | AC-F02-04, AC-F02-16 |

## Vai trò của LLM

Tính năng không dùng LLM. Nhật ký chỉ ghi lại đầu ra của mô hình sau khi đầu ra đó đã qua hợp đồng (tác
nhân `model`, kèm `model_version`); mô hình không có quyền ghi, sửa hay đọc nhật ký (FR-019).

## Hành động có hậu quả và người phê duyệt

| Hành động | Vai trò phê duyệt | Điểm dừng chờ duyệt | Mã luật chính sách | Bản ghi nhật ký |
|---|---|---|---|---|
| Xuất toàn bộ nhật ký ra ngoài hệ thống (GĐ1) | `chi_huy`; bản nội bộ để kiểm chứng: `quan_tri` | trước khi tạo tệp xuất | POL-006 (xuất báo cáo, phân biệt nội bộ và ra ngoài) | bản ghi xuất có `approver_id`, số bản ghi, đầu chuỗi; lần bị chặn có bản ghi chặn |
| Duyệt hoặc từ chối kế hoạch điều động (thuộc F14, F02 ghi lại) | `chi_huy` | sau đề xuất, trước khi giao đội | POL-004 | bản ghi duyệt hoặc từ chối có `approver_id`, `inputs_hash` trùng bản ghi đề xuất |
| Hạ mức P1 (thuộc F13, F02 ghi lại) | người có vai trò trực hoặc chỉ huy, kèm lý do | trước khi đổi mức | POL-001 | bản ghi đổi mức có `approver_id`, mức cũ, mức mới, lý do đã che, `inputs_hash` |
| Bác bỏ sự vụ (thuộc F13, F02 ghi lại) | người | trước khi chuyển sang `REJECTED` | POL-005 | bản ghi chuyển trạng thái có `approver_id` và lý do đã che |

Bản thân việc ghi nhật ký không cần phê duyệt: nó là bằng chứng cho các quyết định ở trên.

## Hành vi theo chế độ vận hành

| Chế độ | Hành vi | Nhãn hiển thị |
|---|---|---|
| ONLINE | Ghi, kiểm chứng và kiểm toán chạy cục bộ như mọi chế độ; nhật ký không gửi gì ra ngoài. Bản ghi trích xuất ghi lại nguồn kết quả | "Nhật ký hợp lệ · N bản ghi"; bản ghi trích xuất mang `live`, `cached` hoặc `rules` |
| DEGRADED | Như ONLINE; mạng chập chờn không ảnh hưởng vì kho nằm trên máy | như ONLINE |
| OFFLINE | Như ONLINE; đây là chế độ của buổi demo. Công cụ kiểm chứng độc lập (GĐ1) cũng chạy không cần mạng | như ONLINE; chế độ vận hành hiện trên thanh trạng thái (F19) |

## Dữ liệu cá nhân

| Trường | Là dữ liệu cá nhân? | Nơi lưu | Ai được xem | Có đi ra ngoài hệ thống? |
|---|---|---|---|---|
| Mã tác nhân của cán bộ (`actor_id`, `approver_id`) | Có (định danh cán bộ; dùng mã chứ không dùng họ tên) | nhật ký | bàn trực, `quan_tri`; giám khảo qua bản xuất đã duyệt | Chỉ qua bản xuất có `chi_huy` duyệt (GĐ1) |
| Lý do, ghi chú gõ tự do | Có thể chứa | nhật ký, sau khi đã che "[SĐT]", "[TÊN]" | bàn trực, `quan_tri` | Chỉ bản đã che, qua bản xuất có duyệt |
| Số liên lạc của người dân | Có | chỉ kho dữ liệu cá nhân; nhật ký không ghi số, chỉ ghi có hay không có số liên lạc | bàn trực, đội được giao | Không |
| Tọa độ ghim vị trí | Có (vị trí cá nhân, nhạy cảm) | kho sự vụ; nhật ký chỉ ghi mức phân giải, mã xã, băm có muối | bàn trực, đội được giao | Không |
| Khóa nhận diện hộ trong lý do gộp tin | Có (định danh gián tiếp) | kho sự vụ; nhật ký chỉ có loại lý do (T049) | bàn trực | Không ghi vào nhật ký |

## Tiêu chí thành công (Success Criteria) *(bắt buộc)*

### Kết quả đo được (Measurable Outcomes)

- **SC-001**: Trong bộ kiểm thử, 100% ca sửa, xóa hoặc chèn một bản ghi bị phép kiểm chứng phát hiện; với ca
  sửa và ca xóa, vị trí báo ra đúng số thứ tự bị can thiệp [Mục tiêu].
- **SC-002**: Sau một lần phát lại kịch bản S1 và một lượt thao tác tay có gõ số điện thoại, tên vào ô lý
  do, 0 bản ghi nhật ký chứa chuỗi có dáng số điện thoại, tên sau danh xưng hay tọa độ thô [Mục tiêu].
- **SC-003**: Thời gian ghi trung vị ≤ 5 ms cho 1.000 lần ghi liên tiếp vào kho lưu bền trên laptop demo
  [Mục tiêu].
- **SC-004**: 100% bản ghi duyệt hoặc từ chối kế hoạch, giao đội, đổi mức do người và bác bỏ có
  `approver_id` trùng mã người quyết [Mục tiêu].
- **SC-005**: Sau khi tắt và mở lại máy chủ demo, 100% bản ghi đã ghi trước đó còn nguyên và chuỗi hợp lệ
  [Mục tiêu].
- **SC-006**: (GĐ1) Giám khảo kiểm chứng tệp nhật ký xuất ra sau một lần phát lại S1 trong ≤ 1 phút trên máy
  không có mạng, không cần cài mã của sản phẩm [Mục tiêu].
- **SC-007**: (GĐ1) Sau khi phát lại S1, phép kiểm toán bất biến trên nhật ký báo 0 vi phạm AG4, I1, I6
  [Mục tiêu].

## Phụ thuộc

- F01 — Lõi miền: hợp đồng dữ liệu và máy trạng thái (bắt buộc): hợp đồng `DecisionLogEntry` và hàm chuyển
  trạng thái ghi đúng một bản ghi cho mỗi chuyển.
- Tính năng dùng F02: F03 (đồ thị xử lý ghi bản ghi ở từng nút), F13 (duyệt và ghi đè), F18 (cổng chính sách
  ghi bản ghi chặn), F28 (gói minh bạch dùng nhật ký làm bằng chứng).
- Tính năng dùng F02 ở GĐ2+: F29, F30, F31, F33, F34, F35, F36, F37, F42, F43 ghi các loại bản ghi riêng đã nhận
  vào danh mục, theo chín quy tắc chung về che dữ liệu cá nhân, người duyệt và thời điểm (`data-model.md` mục 3.2);
  mỗi tiền tố thuộc một tính năng (mục 3.4). F37 và F43 thêm hai trường `release_id`, `locale_pack` (mục 3.5). F34,
  F35, F36 còn giữ chuỗi riêng (chuỗi của nút biên, nhật ký phòng diễn tập, sổ lời gọi liên thông) theo cùng dạng
  chuẩn hóa và neo vào chuỗi chính. Spec của các tính năng này do Tiến giữ: PR #34, #35, #36, #37, #38, #39, #44,
  #51, #52, #57.
- Liên quan: F11 (sửa lỗi tự hạ P1 khi xếp lại mức, để AC-F02-16 đạt 0 vi phạm); F05, F06 (bộ nhận dạng số
  điện thoại dùng chung, lỗi bỏ sót số máy bàn); F04 (phát lại, lệnh làm mới); F17 (báo cáo nhanh in neo);
  F19 (nhãn chế độ vận hành); F26 (vai trò cho việc xuất); F27 (kiểm thử tự động cho kho thí điểm).
- Spec do người khác giữ (chỉ tham chiếu, không đặc tả lại ở đây; theo #2): F03 — PR #7 (nhánh `spec/F03-supervisor-graph`); F17 — PR #9 (nhánh `spec/F17-sitrep-cap-export`); F19 — PR #10 (nhánh `spec/F19-operating-modes`); F26 — PR #11 (nhánh `spec/F26-auth-rbac`); F05 — spec do Tiến làm, chưa có trên GitHub.

## Ngoài phạm vi

- Ký số đầu chuỗi, bản sao chỉ-ghi-một-lần, chuỗi riêng cho từng nút biên và bản ghi hợp nhất khi đồng bộ
  (GĐ2+, ADR-0008).
- Sửa lỗi tự hạ P1 trong bước xếp mức (F11); F02 chỉ phát hiện qua kiểm toán (AC-F02-16).
- Bộ nhận dạng dữ liệu cá nhân trong tin của người dân ở cổng tiếp nhận (F05, F06).
- Lời nhắc "Không ghi họ tên, số điện thoại" trên ô lý do của bàn trực (F13).
- Chính sách lưu giữ nhật ký và nháp đánh giá tác động dữ liệu cá nhân (F28).
- Ghi chế độ vận hành vào từng bản ghi (F19).
- Lệnh làm mới kho giữa hai lần phát lại (F04).

## Giả định (Assumptions)

- Mỗi chuỗi có đúng một tiến trình ghi (ADR-0008); ở GĐ0 và GĐ1, mỗi lần triển khai là một chuỗi.
- Dữ liệu GĐ0 và GĐ1 là dữ liệu tổng hợp; số điện thoại ví dụ có dạng 0900000xxx.
- Cán bộ được định danh bằng mã cán bộ chứ không bằng họ tên trong mã tác nhân (chờ Vai A xác nhận).
- Đồng hồ của laptop demo đúng giờ; khi phát lại, đồng hồ kịch bản là đồng hồ chung.
- Kho lưu bền nằm trên ổ của máy demo và không đồng bộ ra ngoài.
- Kho một máy có cơ chế chặn sửa và xóa, nhưng người có toàn quyền trên máy vẫn tắt được cơ chế này; vì vậy
  giá trị chứng minh dựa vào phép kiểm chứng và neo đầu chuỗi, không chỉ dựa vào cơ chế chặn.
- Luật chính sách về dịch vụ bản đồ (không gửi dữ liệu cá nhân hay tọa độ ra dịch vụ bản đồ) đang làm ở
  nhánh khác (xem ghi chú ở mục Hiện trạng); F02 chỉ ghi lại các bản ghi chặn của luật đó.

## Hiện trạng (đối chiếu mã ngày 22/12/2026, commit 0a1b0ba)

Đối chiếu lần đầu ngày 10/12/2026 ở `f79e2cc`. Lần này Claude đối chiếu lại toàn bảng sau khi 42/55 việc đã xong; Minh chưa rà.

| AC-ID | Trạng thái | Bằng chứng (tệp:dòng, tên kiểm thử) | Việc còn lại |
|---|---|---|---|
| AC-F02-01 | Đạt | `backend/tests/test_ledger.py::test_verify_pinpoints_tampered_seq_50`; `backend/tests/test_ledger_store.py::test_store_verify_pinpoints_a_privileged_edit_at_seq_50`; quickstart mục 3 chạy lại 22/12 báo đứt đúng số thứ tự 50 | — |
| AC-F02-02 | Đạt | `backend/tests/test_ledger_store.py::test_store_rejects_update`; `backend/tests/test_ledger_store.py::test_store_rejects_delete`; quickstart mục 3 chạy lại 22/12: UPDATE và DELETE trên `decision_log` bị từ chối | T016: Vai B duyệt mã kho |
| AC-F02-03 | Đạt | `backend/tests/test_ledger_decisions.py::test_dispatch_approval_entry_has_approver_and_inputs_hash` (có `approver_id`, `ruleset_version`, `inputs_hash` trùng bản đề xuất, không có dáng số điện thoại); họ tên bị che: `backend/tests/test_ledger_redaction.py::test_free_text_is_redacted_before_ledger` | — |
| AC-F02-04 | Một phần | `backend/tests/test_ledger_perf.py::test_append_median_under_5ms`; trung vị 0,099 ms (NORMAL) và 0,876 ms (FULL) trên laptop dev [Đã đo: 22/12/2026, quickstart mục 6] | T048: đo trên laptop demo |
| AC-F02-05 | Một phần | `backend/tests/test_ledger.py::test_verify_pinpoints_deleted_seq_50`; `backend/tests/test_ledger.py::test_verify_detects_inserted_entry`; `backend/tests/test_ledger_store.py::test_store_verify_pinpoints_a_privileged_delete_at_seq_50`; cờ trên bàn trực đọc `ledger_valid` ở `web/src/components/shell/console-shell.tsx` nhưng chưa có kiểm thử trình duyệt | T056: kiểm thử trình duyệt cho cờ nhật ký (Vai D) |
| AC-F02-06 | Đạt | `backend/tests/test_ledger_store.py::test_reopen_continues_chain` (kho không được đóng, mở lại đủ 30 bản ghi, kiểm chứng, bản ghi kế mang số 30) | T016: Vai B duyệt mã kho |
| AC-F02-07 | Đạt | `backend/tests/test_center_flow.py::test_ledger_has_one_entry_per_transition`; `backend/tests/test_state_machine.py::test_i7_one_ledger_entry_per_transition`; `backend/tests/test_replay.py::test_s1_scenario_safety_bar` (chuỗi hợp lệ sau S1); `backend/src/cuunan/domain/state_machine.py:74-97` | — |
| AC-F02-08 | Đạt | `backend/tests/test_ledger_decisions.py::test_p1_override_entry_has_approver`; vế lý do trống: `backend/tests/test_ledger_decisions.py::test_p1_downgrade_without_reason_is_blocked_and_logged` (thêm 22/12, ba lượt cố ý phá đều đỏ) | — |
| AC-F02-09 | Đạt | `backend/tests/test_ledger_redaction.py::test_free_text_is_redacted_before_ledger`; `backend/tests/test_ledger_redaction.py::test_redact_free_text_cases` | — |
| AC-F02-10 | Đạt | `backend/tests/test_ledger_redaction.py::test_set_location_entry_has_no_raw_coordinates` | — |
| AC-F02-11 | Đạt | `backend/tests/policy/test_engine.py::test_logged_verdicts_use_the_engine_clock`; `backend/tests/test_replay.py::test_s1_ledger_times_stay_inside_the_scenario_window` (giờ không đi lùi) | — |
| AC-F02-12 | Một phần | Phía máy chủ: `backend/tests/test_api.py::test_ledger_export_full_chain` (hơn 5.000 bản ghi, từ số thứ tự 0, tóm tắt có số bản ghi, đầu chuỗi, thời điểm xuất) | Nút "Xuất nhật ký" trên bàn trực (T034, T037, Vai D) |
| AC-F02-13 | Đạt | `backend/tests/test_verify_ledger_tool.py::test_tool_matches_ledger_verify`; `backend/tests/test_verify_ledger_tool.py::test_tool_pinpoints_seq_120`; quickstart mục 8 chạy lại 22/12 bằng `python -I` | — |
| AC-F02-14 | Đạt | `backend/tests/test_api.py::test_ledger_export_requires_role` (`truc_xa`, `doi_truong` nhận 403 kèm thông báo tiếng Việt và bản ghi chặn); bản ghi `EXPORT` mang `approver_id` và số bản ghi: `backend/tests/test_api.py::test_ledger_export_full_chain` | — |
| AC-F02-15 | Đạt | `backend/tests/test_sitrep_anchor.py::test_sitrep_prints_the_anchor`; `backend/tests/test_sitrep_anchor.py::test_sitrep_anchor_detects_tail_truncation`; `backend/tests/test_sitrep_anchor.py::test_anchor_detects_full_rewrite`; quickstart mục 8 chạy lại 22/12 (neo đúng `ok`, neo sai `mismatch`) | — |
| AC-F02-16 | Đạt | `backend/tests/test_ledger_audit.py::test_audit_flags_system_p1_downgrade` (đúng hai vi phạm AG4, I1 kèm số thứ tự); `backend/tests/test_ledger_audit.py::test_s1_replay_has_no_invariant_violation` (không còn xfail); quickstart mục 2 chạy lại 22/12: `ledger_violations` = 0 | — |
| AC-F02-17 | Đạt | `backend/tests/test_pilot_audit_log.py::test_app_role_cannot_update_or_delete`, chạy ở job CI `pilot-db`; 22/12 cố ý phá lược đồ (bỏ trigger chặn và REVOKE; bỏ trigger nối chuỗi) đều đỏ | — |
| AC-F02-18 | Đạt | `backend/tests/test_pilot_audit_log.py::test_concurrent_writers_do_not_fork` (phiên sau chờ, bị từ chối, ghi lại với số 2, chuỗi không phân nhánh); 22/12 bỏ khóa tư vấn và khóa chính của `seq` thì đỏ | — |
| AC-F02-19 | Đạt | `backend/tests/test_ledger_decisions.py::test_replayed_apply_node_does_not_duplicate_entry` | — |

Ghi chú đối chiếu (mục này được dùng tên công nghệ và đường dẫn mã):

- Bản demo chạy nhật ký trong bộ nhớ (`persist_ledger=False`), tùy chọn ghi thêm ra JSONL; chưa có kho
  SQLite cho nhật ký. Trigger chặn UPDATE, DELETE, TRUNCATE chỉ có ở lược đồ Postgres thí điểm, chưa chạy.
- `backend/src/cuunan/policy/engine.py:68-80` ghi nhật ký mà không truyền thời điểm, nên bản ghi chặn dùng
  giờ máy thật, lẫn với giờ kịch bản khi phát lại.
- `backend/src/cuunan/service/center.py:587-594` ghi vĩ độ, kinh độ thô vào bản ghi ghim vị trí;
  `backend/src/cuunan/service/center.py:536-543` ghi ghi chú gọi lại mà không che.
- Lỗi tự hạ P1 khi xếp lại mức nằm ở `backend/src/cuunan/service/center.py:322-342` (thuộc F11); nhật ký
  khi đó chỉ có bản ghi xếp mức do hệ thống, không có bản ghi đổi mức hay bản ghi chặn.
- Verdict `CHO_PHEP` không được ghi nhật ký (`backend/src/cuunan/policy/engine.py:68`); hướng xử lý thuộc
  F18, xem `research.md`.
- Tích hợp dịch vụ bản đồ Goong và luật POL-007: đang làm — nhánh feat/goong-geo; F02 không làm lại phần đó.
- Che chữ tự do (AC-F02-09, T021, T026): PR #27 (nhánh `fix/luan-gd0-vai-c`, commit `f8cee52` và các sửa sau đó)
  đã gộp vào `feat/khung-du-an` ở merge commit `ece166c` (10/12/2026); CI backend xanh ở `d2cbf13`. T026
  đã đánh `[x]` kèm bằng chứng; T021 chờ Vai A (xem dưới). Đây là mức che GĐ0 cơ sở mà mọi loại bản ghi mới dựa vào (`research.md` D6,
  `data-model.md` mục 3.2). Dòng AC-F02-09 trong bảng vẫn ghi "Chưa" vì bảng đối chiếu ở `f79e2cc`; đổi thành "Đạt"
  khi nhánh spec nhận mã của `feat/khung-du-an`. Ca tọa độ thô của AC-F02-10
  (`test_set_location_entry_has_no_raw_coordinates`) xanh từ PR #61 (`f77f49d`, 11/12), không còn xfail; T027, T028 đã
  đánh `[x]`. T021 bỏ `[x]` chờ Vai A, vì kiểm thử che chữ vào cùng commit với mã.
- Lý do gộp tin: commit `e958275` (gộp cùng #27) bỏ tên người khỏi lý do của bản ghi `MERGE` và cờ khác người
  (`test_dedup.py::test_merge_reasons_in_the_ledger_carry_no_person_names`). Từ 24/12/2026 (T049)
  nhật ký chỉ ghi loại lý do, không còn thôn, mốc, tuổi hay số người.
- Sau PR #46 (merge commit `756a361` vào `feat/khung-du-an`, 10/12/2026). Bảng trên vẫn đối chiếu ở `f79e2cc` và
  chỉ đổi khi nhánh spec nhận mã của `feat/khung-du-an`:
  - Đồng hồ (AC-F02-11, T022, T029): commit `eaf2d2c` cho `PolicyEngine` đồng hồ riêng (`clock=self.now` của
    `CommandCenter`), nên bản ghi `POLICY:*` mang giờ kịch bản
    (`test_engine.py::test_logged_verdicts_use_the_engine_clock`); mọi chỗ ghi khác trong mã đều truyền `at`.
    `DecisionLedger` vẫn chưa nhận đồng hồ, `append()` không có `at` vẫn lấy giờ máy, và
    `test_ledger_clock.py::test_policy_entries_use_scenario_clock` chưa có. Vì vậy T029, viết theo D8 của `research.md`, chưa đạt và
    chưa đánh `[x]`. Vai A chọn một trong hai: (a) làm T029 như đã viết, khoảng 0,5h; (b) sửa chữ T029 và F18 T018
    theo thiết kế đã làm, kèm một kiểm thử mọi bản ghi của một lần phát lại S1 nằm trong khung giờ kịch bản. Ngày
    11/12 Vai A nghiêng về (b), chưa chốt; T029 vẫn mở.
    **Cập nhật 11/12/2026: Vai A chốt (b).** Lý do chính của D8 khi chọn (a) là "truyền `at` ở mọi nơi dễ sót"; điểm yếu đó nay bị khóa bằng `test_ledger_clock.py::test_every_ledger_append_passes_system_time` (đọc mã nguồn, đỏ khi một lời ghi thiếu `at=`). (b) không đổi API của `DecisionLedger` mà các nhánh khác đang dùng. T022, T029 được viết lại theo (b) và đánh `[x]`; AC-F02-11 đạt trên feat/khung-du-an, bảng ở trên ghi "Một phần" tới khi nhánh spec nhận mã.
  - Hệ thống không còn tự chuyển P1 không có đội sang `ESCALATED`; thay bằng bản ghi `ALERT:P1_KHONG_DU_DOI` (D2 ở `specs/README.md` mục 8.1, khác D2 của `research.md`).
    Lỗi tự hạ P1 khi xếp lại mức (ghi chú thứ tư ở trên) đã sửa theo D1 ở `specs/README.md` mục 8.1: đề nghị hạ mức của hệ thống bị POL-001
    chặn, sinh đúng một bản ghi `POLICY:CHAN`.
  - Làm mới dữ liệu demo xoay chuỗi nhật ký (`DEMO_RESET`, `LEDGER:CHUOI_MOI`), xem `data-model.md` mục 3.1.
  - Bản ghi ghim vị trí ghi vĩ độ, kinh độ thô ở `f79e2cc`. Đã sửa ở PR #61 (`f77f49d`, 11/12): payload chỉ còn mức
    phân giải, mã xã và `loc_hash` (T027, T028). `loc_hash` là `sha256(muối ‖ tọa độ)` chứ chưa phải HMAC, và muối
    ngẫu nhiên theo phiên khi `CUUNAN_LEDGER_SALT` trống (lệch D7, sửa ở T054).
- Danh mục bản ghi: mục 3.2 của `data-model.md` nhận bản ghi GĐ2+ của F29–F31, F33–F37, F42, F43; mục 3.4 là sổ
  tiền tố đã giữ chỗ, kèm tính năng chủ, giai đoạn, PR và cách che dữ liệu cá nhân; mục 3.5 nhận hai trường
  `release_id`, `locale_pack`. Mục 3.3 liệt kê bản ghi mà các PR GĐ0, GĐ1 (#9, #10, #23, #24, #25, #26, #30) đề
  nghị nhưng chủ F02 chưa rà.
