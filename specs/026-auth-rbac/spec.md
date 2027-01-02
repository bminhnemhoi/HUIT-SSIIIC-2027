# F26 — Xác thực và phân quyền theo vai trò

**Mã tính năng**: F26
**Mô-đun**: M3, M7
**Giai đoạn**: GĐ0 + GĐ1
**Cỡ**: M
**Vai phụ trách**: Vai B (Backend và điều phối)
**Nhánh spec**: `spec/F26-auth-rbac`
**Thư mục**: `specs/026-auth-rbac/`
**Ngày tạo**: 10/12/2026
**Trạng thái**: Nháp
**Người soạn**: Hiếu Yuto (@yuutosolonely), chủ spec theo #13 mục 10; bản nháp do trợ lý AI soạn, PR #11
**Đầu vào**: `docs/FEATURES.md` mục 3, F26; hiến pháp `.specify/memory/constitution.md` (nguyên tắc I, V, VIII); bất biến I1, I3, I6, AG4

## Tóm tắt

Hệ thống chỉ cho đúng vai trò làm đúng việc có hậu quả, và mọi thao tác ghi do người thực hiện đều mang mã người dùng thật, không phải `system`. Ở GĐ0 là danh tính demo cố định; các thao tác có hậu quả đã kiểm vai thật ở máy chủ (duyệt điều động, cập nhật đội; hạ P1 và bác bỏ qua F18) và được khóa bằng kiểm thử. Ở GĐ1 cả bảng ma trận "vai trò × thao tác" nằm ở một bảng quyền của máy chủ và được kiểm tự động từng ô, mọi điểm đọc đòi danh tính, có đăng nhập cơ bản chạy được khi không có mạng, phạm vi theo xã và xác thực lại khi duyệt điều động. Hệ thống định danh đầy đủ, xác thực nhiều yếu tố và vai trò theo Nghị định 200/2025 thuộc GĐ2+, ngoài spec này.

## Clarifications

### Phiên 2026-12-10

Ba câu dưới đây là giả định mặc định chốt khi lập plan, theo chỉ định của Tiến ở #2 (làm plan ngay, chỗ spec cần sửa
thì sửa trong cùng PR). Tiến hoặc Minh đổi được bằng góp ý trên PR #11; đổi thì sửa research.md mục R1 và các việc liên
quan trong tasks.md. Ngày 11/12 Tiến đã xác nhận cả ba câu với vai chủ spec, không đổi
([PR #11](https://github.com/bminhnemhoi/HUIT-SSIIIC-2027/pull/11#issuecomment-7596346026)).

- H: GĐ0 có bắt các điểm vào chỉ đọc phải có danh tính demo không? → Đ: Không ở GĐ0, có ở GĐ1. GĐ0 giữ đọc tự do vì dữ
  liệu là tổng hợp và giao diện đã ghi "Danh tính demo". Từ GĐ1, mọi điểm đọc đòi danh tính, trừ danh sách công khai
  (gửi tin, tra cứu theo mã phiếu, tình trạng máy chủ). Căn cứ: luồng sự kiện của bàn trực dùng `EventSource`
  (`web/src/lib/events.tsx:75`), vốn không gửi được tiêu đề danh tính, nên muốn đòi danh tính ở luồng này phải có phiên
  đăng nhập bằng cookie (GĐ1); F12-T059 đã chờ đúng câu trả lời này ở GĐ1; README mục 4.1 không có chỗ cho việc này
  trước giờ đóng băng mã.
- H: Quản trị được làm gì? → Đ: Phương án A. `quan_tri` xem nhật ký và hộp thư đi, kiểm chứng và xuất nhật ký nội bộ,
  tạo nháp báo cáo, bắt đầu và dừng phát lại, đổi chế độ theo F19; không duyệt điều động, không hạ P1, không bác bỏ,
  không duyệt xuất báo cáo ra ngoài. Căn cứ: F02 cho `quan_tri` kiểm chứng và xuất nội bộ nhật ký; F04-T046 đòi
  `quan_tri` cho điều khiển phát lại; F18 cho `quan_tri` đề xuất phát hành luật; F19 làm rõ 1 cho `quan_tri` đổi chế
  độ; F18 GĐ0 chỉ cho `truc_xa`, `chi_huy` hạ P1 và bác bỏ.
- H: Tài khoản GĐ1 lưu ở đâu và ai cấp? → Đ: Phương án A. Một tệp tài khoản cục bộ ngoài kho mã, quản trị viên nạp bằng
  lệnh dòng lệnh, mật khẩu băm một chiều có muối; đủ cho thí điểm một xã và chạy OFFLINE. Bảng tài khoản trong kho dữ
  liệu chính có màn hình quản trị để GĐ2+. Căn cứ: AG7; ADR-0006.
- H: Nút biên cấp xã của F34 (GĐ2+) cần dòng quyền mới và một chủ thể loại nút; F26 có nhận không? → Đ: Nhận, với hai
  điều kiện giữ đúng FR của F26. (1) Chủ thể loại nút chỉ có phạm vi đúng một xã và không tự mang vai nào. (2) Yêu cầu
  do nút chuyển tiếp nhân danh cán bộ PHẢI mang mã người dùng thật của cán bộ đó, và được kiểm theo vai cùng phạm vi xã
  của cán bộ; nhật ký ghi cả mã cán bộ và mã nút. Thiết kế và việc thuộc F34 (F34-T026, F34-T073). Căn cứ: Tiến hỏi ở
  PR #38 (F34, câu Q5); nguyên tắc "mọi thao tác ghi mang mã người dùng thật" ở phần Tóm tắt.
- H: F26 có thêm vai `huan_luyen` cho phòng diễn tập của F35 (GĐ2+) không? → Đ: Có. Vai này chỉ hợp lệ khi chạy ở phòng
  diễn tập (`run_mode == drill`); máy chủ vận hành thật từ chối đăng nhập và phiên mang vai này. Phòng diễn tập dùng tệp
  tài khoản riêng qua khóa cấu hình `accounts_path` đã có, không đọc tệp tài khoản thật. Quyền của từng thao tác diễn
  tập theo hợp đồng của F35 và ghi vào cùng bảng quyền của máy chủ. Căn cứ: Tiến hỏi ở PR #39 (F35, câu Q3); làm rõ 1
  (tệp tài khoản cục bộ).
- H: Ứng dụng hiện trường ngoại tuyến của F29 (GĐ2+) gửi thao tác ký bằng khóa của máy, tới máy chủ sau khi phiên đã hết
  hạn; F26 có nhận đường này không? → Đ: Nhận, như đường xác thực thứ hai cạnh phiên. Khóa máy gắn với một người dùng và
  một đội; thao tác mang mã người dùng thật đó; máy chủ kiểm vai và phạm vi đội của người đó tại giờ bấm đã hiệu chỉnh;
  chữ ký sau khi máy bị thu hồi bị từ chối và ghi `AUTH:TU_CHOI`; nhật ký ghi cả mã người và mã máy. Căn cứ: Tiến hỏi ở
  PR #34 (F29, R-05, R-06); nguyên tắc "mọi thao tác ghi mang mã người dùng thật".
- H: F33 (GĐ2+) thêm vai `truc_tinh`, `chi_huy_tinh`, `tong_hop_quoc_gia` và phạm vi cấp tỉnh; F26 có nhận không? → Đ:
  Nhận. Phạm vi mở rộng từ danh sách mã xã sang đơn vị hành chính, mã tỉnh mở rộng thành các xã thuộc tỉnh. Phạm vi chỉ
  lấy từ tài khoản đã đăng nhập, không tham số nào của yêu cầu đổi được. Dòng quyền theo `contracts/tenancy-scope.md` mục
  4 của F33; mã do F33-T019 làm. Căn cứ: Tiến hỏi ở PR #37 (F33, câu Q3).
- H: Liên thông 112/113 của F36 (GĐ2+) cần một chủ thể loại đối tác và các thao tác `interop.*`; F26 có nhận không?
  → Đ: Nhận, theo cùng khuôn với chủ thể loại nút của F34. (1) Chủ thể đối tác mang loại tác nhân riêng `partner`, không
  dùng `system`: AC-F26-06 chỉ cho `system` ở bước máy tự làm, nên đối tác dùng `system` thì nhật ký không phân biệt được
  máy của cơ quan khác với máy của mình. (2) Chủ thể đối tác không mang vai nào; chỉ có các phạm vi đọc, ghi liên thông
  theo research.md R-08 của F36. Mọi thao tác nội bộ (duyệt, đổi mức, đổi trạng thái, điều động) bị từ chối mặc định.
  (3) Vùng của đối tác lấy từ sổ đối tác đã kích hoạt, không tham số nào của yêu cầu đổi được, như phạm vi ở F33.
  (4) Các thao tác `interop.*` của người là dòng trong cùng bảng quyền của máy chủ. Lần kích hoạt cần người thứ hai khác
  người nhập: máy chủ kiểm, không dựa vào giao diện; nhật ký ghi mã cả hai người. Thiết kế và việc thuộc F36 (F36-T011,
  F36-T021); ma trận quyền của F26 phải vẫn xanh. Căn cứ: Tiến hỏi ở PR #44 (F36, câu Q4); FR-001; AC-F26-06.
- H: Vòng học có quản trị của F37 (GĐ2+) cần ba vai `hoi_dong_mo_hinh`, `ky_su_ai`, `kiem_nhan` và các thao tác `learning.*`;
  F26 có nhận không? → Đ: Nhận, theo bảng "thao tác × vai" ở contracts/learning-api.md mục 1 của F37, với ba điều kiện.
  (1) Ba vai không gắn phạm vi xã; chỉ cấp cho tài khoản do `quan_tri` tạo bằng lệnh, như mọi vai khác. (2) Tài khoản có
  thể giữ nhiều vai nhưng phiên chỉ dùng một vai hiệu lực, nên người kiêm hai vai không làm được cả hai việc trong một
  yêu cầu; các ràng buộc "khác người" của F37 kiểm theo mã người dùng thật. (3) F26 chỉ có vai hiệu lực của phiên, không
  có lịch trực: ô "chỉ huy đang trực" của `learning.release.rollback` được hiểu là phiên đang dùng vai `chi_huy`. Hội
  đồng duyệt của `learning.config.set` là bước nghiệp vụ của F37, không phải một vai trong bảng quyền của F26. Thiết kế
  và việc thuộc F37 (F37-T020); ma trận quyền của F26 phải vẫn xanh. Căn cứ: Tiến hỏi ở PR #51 (F37, câu Q3); FR-001.
- H: Trợ lý đồng hành phía người dân của F42 (GĐ2+) cần hai vai `duyet_noi_dung`, `y_te` và các thao tác `companion.*`; F26 có
  nhận không? → Đ: Nhận, theo bảng "thao tác × vai" ở contracts/companion-api.md mục 3 của F42, với bốn điều kiện. (1) Hai vai
  không gắn phạm vi xã, chỉ `quan_tri` cấp bằng lệnh, và chỉ làm việc ở máy chủ: nút của xã chỉ giữ tài khoản của xã mình nên
  không có hai vai này. (2) Hai vai này không có thao tác nào ngoài các dòng `companion.template.*` và `companion.guide.publish`;
  mọi thao tác khác, kể cả đọc sự vụ hay nhật ký, bị từ chối mặc định (AC-F26-04), nên người duyệt nội dung và người duyệt y tế
  không thấy dữ liệu của người dân. (3) Dòng "có (chỉ mẫu `y_te`)" ở thao tác `companion.template.approve` và
  `companion.template.revoke` của vai `y_te` là điều kiện theo loại mẫu, bảng quyền của F26 chỉ kiểm theo vai: F26 ghi dòng
  cho cả hai vai, F42 kiểm loại mẫu trong hàm của mình và từ chối kèm lý do "loại mẫu" trong `AUTH:TU_CHOI`. (4) Hai thao tác
  `companion.relative.record_consent` (cán bộ trực) và `companion.relative.approve_consent` (người chỉ huy) khác người, kiểm theo
  mã người dùng thật; phạm vi xã của `companion.commune.configure` lấy từ tài khoản, như mọi thao tác theo xã. Thiết kế và việc
  thuộc F42 (F42-T021); ma trận quyền của F26 phải vẫn xanh. Căn cứ: Tiến hỏi ở PR #52 (F42, câu Q8); FR-001.
- H: Bản địa hóa ASEAN của F43 (GĐ2+) cần hai vai `quan_tri_trien_khai`, `doi_tac_ban_dia`, các thao tác `locale.*` và hai thuộc tính
  `organization`, `pack_codes` của tài khoản đối tác; F26 có nhận không? → Đ: Nhận, theo bảng "thao tác × vai" ở
  contracts/locale-api.md mục 2 của F43, với năm điều kiện. (1) Hai vai không gắn phạm vi xã, chỉ `quan_tri` cấp bằng lệnh
  `cuunan-account add`, và chỉ làm việc ở máy chủ, như hai vai của F42. Vai `doi_tac_ban_dia` bắt buộc có `organization`
  không rỗng; `pack_codes` chỉ hợp lệ ở vai này; lệnh từ chối cấp khi thiếu một trong hai (cờ `--org`, `--pack`). (2) Hai vai
  không có thao tác nào ngoài các dòng `locale.*` của chính mình; mọi thao tác khác, kể cả đọc sự vụ hay nhật ký, bị từ chối
  mặc định (AC-F26-04). Vai `quan_tri` chỉ có `locale.read`, nên không nạp, duyệt hay kích hoạt gói được. (3) `doi_tac_ban_dia`
  là người thật có tài khoản: tác nhân trong nhật ký là mã người dùng (AC-F26-03), kèm tên tổ chức trong bản ghi của F43. Không
  nhầm với tác nhân loại `partner` ở câu trả lời cho F36 (Q4), vốn dành cho hệ thống đối tác gọi vào, không dành cho người.
  (4) Bảng quyền của F26 chỉ kiểm theo vai. Các điều kiện sau thuộc hàm của F43 và bị từ chối kèm lý do trong `AUTH:TU_CHOI`:
  gói nằm trong `pack_codes` của người duyệt, thành phần có cờ đối tác, người duyệt khác người soạn (`SELF_APPROVAL`), người
  duyệt kích hoạt khác người đề nghị (`SAME_PERSON`), kiểm theo mã người dùng thật. (5) Hai chỗ F43 cần bổ sung để bảng khớp
  điểm HTTP: `POST /api/admin/locale/activations/{id}/reject` chưa có dòng thao tác, F26 đề nghị dùng dòng
  `locale.activation.approve` (từ chối cũng là quyết định của người duyệt, và người đề nghị không tự từ chối để xóa dấu vết);
  bốn điểm công khai của mục 1 (`GET /api/locale`, `GET /api/locale/messages/{thẻ}`, `PUT /api/locale/contact-language`,
  `GET /api/locale/privacy-notice`) phải vào danh sách công khai của FR-006 và qua kiểm thử AC-F26-09, còn
  `locale.contact_language.set` của `truc_xa`, `chi_huy` lọc theo xã của sự vụ như mọi thao tác theo xã (FR-012). Thiết kế và
  việc thuộc F43 (F43-T018); ma trận quyền của F26 phải vẫn xanh. Căn cứ: Tiến hỏi ở PR #57 (F43, câu Q8); FR-001; FR-006.

## Kịch bản người dùng và kiểm thử (User Scenarios & Testing) *(bắt buộc)*

### User Story 1 — Chỉ đúng vai trò mới làm được việc có hậu quả [GĐ0] (Ưu tiên story: Cao)

**Vai trò người dùng**: cán bộ trực bàn xã (`truc_xa`); người chỉ huy (`chi_huy`); đội trưởng (`doi_truong`); quản trị viên (`quan_tri`)

Cán bộ trực không thể tự duyệt điều động; đội trưởng chỉ cập nhật việc của đội mình; người chỉ huy duyệt. Quy tắc này phải đúng ở máy chủ, không dựa vào việc giao diện ẩn nút.

**Vì sao ưu tiên này**: Nguyên tắc I và V: phê duyệt của người có thẩm quyền là chốt chặn an toàn của cả hệ thống (I1, I3, I6).

**Kiểm thử độc lập**: Gọi từng thao tác ghi bằng từng vai trò theo bảng ma trận và so kết quả mong đợi, trực tiếp vào máy chủ, bỏ qua giao diện.

**Kịch bản chấp nhận**:

1. **AC-F26-01** — (tiêu chí gốc 1 của F26) **Given** người dùng vai trò `truc_xa`, **When** gọi API phê duyệt điều động, **Then** API trả 403 và không có chuyển trạng thái nào. (Đã có kiểm thử; giữ nguyên.)
2. **AC-F26-04** — **Given** bảng ma trận "vai trò × thao tác" do spec này định, **When** chạy bộ kiểm thử, **Then** mọi ô của bảng được kiểm: ô cho phép thì thành công, ô không cho phép thì bị từ chối kèm bản ghi nhật ký lần thử.
3. **AC-F26-05** — **Given** một thao tác bị từ chối vì thiếu quyền, **When** xem thông báo, **Then** thông báo bằng tiếng Việt có dấu, nói rõ cần vai trò nào, không lộ chi tiết nội bộ.

---

### User Story 2 — Mọi thao tác ghi mang mã người, không phải `system` [GĐ0] (Ưu tiên story: Cao)

**Vai trò người dùng**: người chỉ huy (`chi_huy`); quản trị viên (`quan_tri`) hoặc người kiểm toán đọc nhật ký

Khi cần truy trách nhiệm, nhật ký phải nói rõ ai đã làm gì.

**Vì sao ưu tiên này**: Tiêu chí chấp nhận gốc và nguyên tắc truy vết (AG4): mọi phê duyệt và ghi đè phải gắn với người.

**Kiểm thử độc lập**: Chạy luồng S1 có người can thiệp, rồi quét toàn bộ nhật ký: mọi bản ghi do thao tác của người phải mang mã người dùng.

**Kịch bản chấp nhận**:

1. **AC-F26-03** — (tiêu chí gốc 3 của F26) **Given** mọi thao tác ghi do người thực hiện, **When** lưu nhật ký, **Then** trường tác nhân mang mã người dùng, không phải `system`.
2. **AC-F26-06** — **Given** hệ thống tự thực hiện bước (chấm mức, gộp trùng), **When** lưu nhật ký, **Then** tác nhân là `system` hoặc `model` đúng loại, không giả làm người.
3. **AC-F26-07** — **Given** quét toàn bộ nhật ký của S1, **When** kiểm tra, **Then** 0 bản ghi của thao tác người mang tác nhân `system`.

---

### User Story 3 — Dữ liệu sự vụ và báo cáo chỉ dành cho người có danh tính [GĐ1] (Ưu tiên story: Trung bình)

**Vai trò người dùng**: cán bộ trực bàn xã (`truc_xa`); đội trưởng (`doi_truong`); người dân (chỉ điểm vào công khai)

Danh sách sự vụ có vị trí chi tiết, nhật ký, hộp thư đi và báo cáo là dữ liệu nội bộ; chỉ người có danh tính hợp lệ mới đọc được.

**Vì sao ưu tiên này**: Nguyên tắc VIII. Ở GĐ0 dữ liệu là tổng hợp nên rủi ro thấp; luồng sự kiện cần phiên đăng nhập mới đòi được danh tính, nên story này làm cùng đăng nhập ở GĐ1 (làm rõ 1).

**Kiểm thử độc lập**: Gọi từng điểm vào chỉ đọc không kèm danh tính và kiểm tra kết quả.

**Kịch bản chấp nhận**:

1. **AC-F26-08** — **Given** yêu cầu không có danh tính, **When** gọi danh sách sự vụ, chi tiết sự vụ, nhật ký, hộp thư đi, báo cáo, danh sách đội hoặc luồng sự kiện, **Then** bị từ chối 401. Áp dụng từ GĐ1 (làm rõ 1).
2. **AC-F26-09** — **Given** điểm vào dành cho người dân (nhận tin, tra cứu theo mã phiếu) và kiểm tra tình trạng máy chủ, **When** gọi không kèm danh tính, **Then** vẫn dùng được, vì người dân không có tài khoản; tra cứu theo mã phiếu không trả dữ liệu cá nhân.
3. **AC-F26-10** — **Given** việc bắt đầu hoặc dừng phát lại kịch bản (thao tác vận hành), **When** gọi không kèm danh tính hoặc bằng vai trò không phải chỉ huy hay quản trị, **Then** bị từ chối (quyết định Vai A 16/12/2026). Mã từ chối theo vai khi bắt đầu, tạm dừng, chạy tiếp và tua; nút dừng là hướng an toàn nên ai cũng bấm được. Lời gọi không kèm danh tính bị 401 ở chế độ đăng nhập (31/12/2026); ở chế độ demo vẫn được cho qua và nhật ký ghi `khong-ro-danh-tinh`.
4. **AC-F26-11** — **Given** vai trò đội trưởng, **When** xem danh sách sự vụ, **Then** chỉ thấy sự vụ được giao cho đội của mình và chỉ thấy số liên lạc của những sự vụ đó (khớp F15).

---

### User Story 4 — Vai trò `quan_tri` có việc rõ ràng, tách khỏi quyền chỉ huy [GĐ1] (Ưu tiên story: Trung bình)

**Vai trò người dùng**: quản trị viên (`quan_tri`)

Quản trị viên lo vận hành hệ thống (chế độ, phát lại, tài khoản) nhưng không được tự duyệt điều động.

**Vì sao ưu tiên này**: Tách nhiệm vụ: người quản trị kỹ thuật không phải người chịu trách nhiệm quyết định cứu nạn.

**Kiểm thử độc lập**: Dùng tài khoản quản trị thử duyệt điều động (bị từ chối) và đổi chế độ hoặc phát lại (được phép theo làm rõ 2).

**Kịch bản chấp nhận**:

1. **AC-F26-12** — **Given** tài khoản quản trị hoặc đội trưởng, **When** cố duyệt điều động, hạ mức P1 hoặc bác bỏ sự vụ, **Then** bị từ chối. (Hiện hạ P1 và bác bỏ đang được phép cho mọi vai trò hợp lệ.)
2. **AC-F26-13** — **Given** tài khoản quản trị, **When** thao tác vận hành đã được giao (theo làm rõ 2), **Then** thành công và có bản ghi nhật ký mang mã người dùng.
3. **AC-F26-14** — **Given** giao diện ở GĐ0, **When** chọn vai trò demo, **Then** có tài khoản quản trị để chọn, ghi rõ "danh tính demo".

---

### User Story 5 — Đăng nhập cơ bản và phạm vi theo xã [GĐ1] (Ưu tiên story: Trung bình)

**Vai trò người dùng**: người chỉ huy (`chi_huy`); cán bộ trực bàn xã (`truc_xa`)

Ở Chung kết, người dùng đăng nhập và chỉ thấy, chỉ làm việc trong xã mình phụ trách.

**Vì sao ưu tiên này**: Cần cho hồ sơ triển khai thí điểm và tiêu chí khả thi, nhưng chỉ làm sau khi 12/12 qua.

**Kiểm thử độc lập**: Đăng nhập bằng hai tài khoản chỉ huy của hai xã khác nhau và mở sự vụ của nhau.

**Kịch bản chấp nhận**:

1. **AC-F26-02** — (tiêu chí gốc 2 của F26) **Given** người dùng `chi_huy` của xã A ở GĐ1, **When** mở sự vụ của xã B, **Then** bị từ chối.
2. **AC-F26-15** — **Given** người gọi chỉ đổi giá trị vai trò trong yêu cầu thành "chỉ huy", **When** chạy ở chế độ có xác thực (GĐ1), **Then** bị từ chối vì vai trò lấy từ tài khoản đã đăng nhập, không từ giá trị người gọi khai.
3. **AC-F26-16** — **Given** người chỉ huy sắp duyệt điều động, **When** bấm duyệt, **Then** hệ thống yêu cầu xác thực lại (nhập lại mật khẩu hoặc mã xác nhận) trước khi hiệu lực, và nhật ký ghi việc xác thực lại.
4. **AC-F26-17** — **Given** phiên đăng nhập hết hạn giữa chừng, **When** người dùng thao tác, **Then** nhận thông báo yêu cầu đăng nhập lại, không mất dữ liệu đang nhập, không thao tác nào được ghi dưới danh tính cũ.
5. **AC-F26-18** — **Given** đăng nhập sai nhiều lần liên tiếp, **When** vượt ngưỡng cấu hình, **Then** tài khoản bị khóa tạm thời và nhật ký ghi sự kiện.

---

### Trường hợp biên (Edge Cases)

- Tài khoản demo bị dùng ở môi trường có dữ liệu thật: hệ thống PHẢI từ chối khởi động hoặc hiện cảnh báo nổi bật khi cấu hình vận hành thật mà vẫn bật tài khoản demo (xem FR-009).
- Người dùng có hai vai trò (ví dụ vừa trực xã vừa chỉ huy): phải chọn rõ vai trò hiệu lực cho từng phiên; bản ghi nhật ký ghi vai trò đang dùng, không ghi cả hai.
- Đội trưởng được thay giữa nhiệm vụ: quyền của người cũ mất ngay, nhiệm vụ đang chạy không bị gián đoạn, người mới thấy thẻ (liên hệ F15).
- Yêu cầu tới từ nguồn không rõ (hệ thống tự gọi nội bộ): tác nhân PHẢI là `system` và không bao giờ được mang vai trò của người.
- Luồng sự kiện đang mở khi người dùng hết quyền hoặc hết phiên: luồng PHẢI đóng.
- Người dân gửi nhiều tin liên tiếp để dò điểm vào: giới hạn tần suất thuộc F05, không thuộc spec này.

## Yêu cầu (Requirements) *(bắt buộc)*

### Yêu cầu chức năng (Functional Requirements)

- **FR-001**: Mọi quyết định phân quyền PHẢI nằm ở máy chủ; việc giao diện ẩn hay vô hiệu nút KHÔNG ĐƯỢC coi là kiểm soát quyền. (AC-F26-01, AC-F26-04)
- **FR-002**: Spec này PHẢI chốt một bảng ma trận "vai trò × thao tác" (bốn vai trò: trực xã, chỉ huy, đội trưởng, quản trị) và mọi ô PHẢI được kiểm tự động; ma trận ở bảng "Ma trận quyền" bên dưới. (AC-F26-04)
- **FR-003**: Phê duyệt điều động chỉ dành cho vai trò chỉ huy (I1, POL-004); hạ mức P1 và bác bỏ sự vụ chỉ dành cho người thuộc vai trò được ma trận cho phép và PHẢI kèm lý do (I3, I6, AG4). Vai trò khác bị từ chối và nhật ký ghi lần thử. (AC-F26-01, AC-F26-12)
- **FR-004**: Mọi thao tác ghi do người PHẢI lưu nhật ký với tác nhân là mã người dùng; bản ghi của thao tác người KHÔNG ĐƯỢC mang tác nhân `system`. (AC-F26-03, AC-F26-07)
- **FR-005**: Các bước do hệ thống hoặc mô hình thực hiện PHẢI mang tác nhân đúng loại (`system`, `model`) và KHÔNG ĐƯỢC mang vai trò của người. (AC-F26-06)
- **FR-006**: Mọi điểm vào đọc dữ liệu sự vụ, nhật ký, hộp thư đi, báo cáo, danh sách đội và luồng sự kiện PHẢI đòi danh tính, trừ các điểm dành cho người dân và kiểm tra tình trạng máy chủ; danh sách điểm vào công khai PHẢI được liệt kê rõ và có kiểm thử khẳng định nó không trả dữ liệu cá nhân. Áp dụng từ GĐ1 (làm rõ 1). [GĐ1] (AC-F26-08, AC-F26-09, AC-F26-11)
- **FR-007**: Thao tác vận hành (bắt đầu hoặc dừng phát lại kịch bản, đổi chế độ vận hành ở F19) PHẢI đòi danh tính và vai trò được giao theo làm rõ 2. [GĐ1] (AC-F26-10, AC-F26-13)
- **FR-008**: Vai trò `quan_tri` PHẢI có tập quyền riêng, không bao gồm duyệt điều động, hạ mức P1 hay bác bỏ sự vụ. (AC-F26-12, AC-F26-14)
- **FR-009**: Tài khoản demo PHẢI được đánh dấu rõ là "demo, không dùng cho dữ liệu thật" trên giao diện và trong nhật ký; hệ thống PHẢI không cho dùng tài khoản demo khi cấu hình đặt là vận hành thật. (AC-F26-14)
- **FR-010**: Thông báo từ chối quyền PHẢI bằng tiếng Việt có dấu, nêu vai trò cần có, không lộ chi tiết nội bộ hay dữ liệu của người khác. (AC-F26-05)
- **FR-011**: Ở GĐ1 vai trò hiệu lực PHẢI lấy từ tài khoản đã đăng nhập, KHÔNG ĐƯỢC lấy từ giá trị người gọi tự khai. [GĐ1] (AC-F26-15)
- **FR-012**: Ở GĐ1 mỗi người dùng PHẢI gắn với một hoặc nhiều xã phụ trách và mọi điểm vào dữ liệu sự vụ PHẢI lọc theo phạm vi này; truy cập ngoài phạm vi PHẢI bị từ chối. [GĐ1] (AC-F26-02)
- **FR-013**: Ở GĐ1 phê duyệt điều động PHẢI yêu cầu xác thực lại ngay trước khi có hiệu lực và nhật ký PHẢI ghi lần xác thực lại. [GĐ1] (AC-F26-16)
- **FR-014**: Ở GĐ1 phiên đăng nhập PHẢI có thời hạn, có cơ chế khóa tạm sau nhiều lần đăng nhập sai và mật khẩu PHẢI được lưu dưới dạng băm một chiều có muối. [GĐ1] (AC-F26-17, AC-F26-18)
- **FR-015**: Mọi chỉ tiêu số trong spec này gắn nhãn `[Mục tiêu]` cho tới khi đo (AG8).

### Ma trận quyền

Ký hiệu: ✔ cho phép, ✘ từ chối, ◐ chỉ phần của mình (đội mình, hoặc xã mình ở GĐ1).

| Thao tác | Trực xã | Chỉ huy | Đội trưởng | Quản trị |
|---|---|---|---|---|
| Nhận tin, tra cứu theo mã phiếu (người dân) | Công khai | Công khai | Công khai | Công khai |
| Xem danh sách và chi tiết sự vụ | ✔ | ✔ | ◐ (sự vụ của đội mình) | ✔ |
| Duyệt sự vụ cần xem, gồm hạ mức P1 và bác bỏ (đều phải có lý do), gọi lại người dân, đặt vị trí thủ công | ✔ | ✔ | ✘ | ✘ |
| Đề xuất phương án điều động | ✔ | ✔ | ✘ | ✘ |
| Duyệt hoặc từ chối phương án điều động | ✘ | ✔ | ✘ | ✘ |
| Cập nhật trạng thái nhiệm vụ của đội | ✘ | ✔ | ◐ | ✘ |
| Ghi "đã kiểm tra" cho hộ qua thẻ nhiệm vụ (F15 gọi F38, GĐ1) | ✘ | ✘ | ◐ (chỉ đội được giao sự vụ chứa hộ) | ✘ |
| Xem nhật ký, hộp thư đi | ✔ | ✔ | ✘ | ✔ |
| Tạo nháp báo cáo (F17) | ✔ | ✔ | ✘ | ✔ |
| Duyệt và xuất báo cáo ra ngoài (F17) | ✘ | ✔ | ✘ | ✘ |
| Đưa sự vụ sang `ESCALATED` (F01) | ✘ | ✔ | ✘ | ✘ |
| Hạ chế độ vận hành (F19) | ✔ | ✔ | ✘ | ✔ |
| Nâng chế độ vận hành (F19) | ✘ | ✔ | ✘ | ✔ |
| Kiểm chứng chuỗi nhật ký, xuất nhật ký nội bộ (F02) | ✘ | ✔ | ✘ | ✔ |
| Bắt đầu và dừng phát lại kịch bản | ✘ | ✘ | ✘ | ✔ |

Ghi chú: các thao tác của F32, F38, F40 dùng bảng vai trong hợp đồng của spec đó (xem, ghi: `truc_xa`, `chi_huy`; duyệt gửi, đóng đợt, chốt danh sách: chỉ `chi_huy`) và PHẢI được ghi vào cùng bảng quyền của máy chủ. Dòng "duyệt sự vụ cần xem" là việc của bàn trực xã trong thực tế, nên đề xuất giữ cho trực xã và chỉ huy; so với hiện trạng thì thu hẹp (loại đội trưởng và quản trị). Chính sách POL-001 và POL-005 vẫn giữ nguyên ("là người, có vai trò, có lý do"); bảng quyền là lớp kiểm vai trò đặt **trước** chính sách, không thay chính sách. Dòng này khớp luật POL-001 và POL-005 sau khi F18 sửa ở GĐ0 (chỉ `truc_xa`, `chi_huy`). Nếu người duyệt muốn hạ P1 chỉ dành cho chỉ huy thì phải nêu rõ để sửa bảng.

Dòng "Ghi \"đã kiểm tra\" cho hộ qua thẻ nhiệm vụ" là đường riêng của `doi_truong` (hợp đồng ghi sổ hộ của spec F38, PR #25): chỉ đội được giao sự vụ chứa hộ ghi được, `truc_xa` và `chi_huy` ghi bằng điểm ghi của F38. F38 thêm dòng này vào `PERMISSIONS` khi làm điểm vào; từ chối thì ghi `AUTH:TU_CHOI` như mọi thao tác khác.

Các thao tác GĐ2+ của F30 (bật tắt kênh, xoay khóa, nộp mẫu: `quan_tri`) và F31 (nhận cuộc gọi: `truc_xa`, `chi_huy`; duyệt kịch bản: `chi_huy`; nạp kịch bản và bật bộ nối thật: `quan_tri`) chỉ dùng vai đã có và ghi vào cùng bảng quyền theo hợp đồng của spec đó. Vai cấp tỉnh và quốc gia của F33 và đường ký thao tác của F29 theo làm rõ ở phiên 2026-12-10.

Các thao tác của nút biên F34 (GĐ2+) là `edge:enroll`, `edge:revoke`, `edge:import`, `edge:fleet_view` và `sync_conflict:resolve`. Vai cho từng thao tác theo hợp đồng của F34, và các dòng PHẢI ghi vào cùng bảng quyền của máy chủ. Chủ thể loại nút và yêu cầu chuyển tiếp theo làm rõ ở phiên 2026-12-10.

### Thực thể chính (Key Entities)

- **Người dùng**: mã, tên hiển thị, vai trò, xã phụ trách (GĐ1), đội (nếu là đội trưởng), cờ "tài khoản demo".
- **Phiên**: danh tính đã xác thực, vai trò hiệu lực, thời hạn (GĐ1).
- **Ma trận quyền**: ánh xạ từ vai trò và thao tác sang cho phép hoặc từ chối; nguồn duy nhất để kiểm thử.
- **Lần xác thực lại** (GĐ1): bản ghi gắn với một lần duyệt điều động.

## Hợp đồng dữ liệu vào/ra

| Hướng | Hợp đồng | Trường dùng tới | Validator ngữ nghĩa cần có |
|---|---|---|---|
| Vào | `ProposedAction` | loại tác nhân, mã tác nhân, vai trò | thao tác của người phải có mã và vai trò hợp lệ |
| Ra | `PolicyVerdict` | luật, kết luận | từ chối thì không có chuyển trạng thái |
| Ra | `DecisionLogEntry` | tác nhân (loại và mã), vai trò, hành động | thao tác của người không mang tác nhân hệ thống |
| Vào | Người dùng (mới) | mã, vai trò, xã phụ trách (GĐ1), đội, cờ tài khoản demo | tài khoản demo bị chặn khi cấu hình vận hành thật |
| Vào | Phiên (mới) | danh tính, vai trò hiệu lực, thời hạn (GĐ1) | vai trò lấy từ tài khoản, không từ giá trị tự khai |
| Ra | Ma trận quyền (mới) | vai trò, thao tác, kết luận | mọi ô có kiểm thử |

## Trạng thái nghiệp vụ chạm tới

Không thêm chuyển trạng thái mới. Tính năng ràng buộc **ai** được thực hiện các chuyển trạng thái hiện có.

| Từ | Sang | Tác nhân được phép | Ghi chú |
|---|---|---|---|
| `PROPOSED` | `ASSIGNED` | người chỉ huy | duyệt điều động; GĐ1 thêm xác thực lại |
| `REVIEW` | `REJECTED` | người, theo ma trận | phải kèm lý do |
| `EN_ROUTE`, `ASSIGNED` | `RESOLVED`, `BLOCKED` và các chuyển do đội cập nhật | đội trưởng của đúng đội, hoặc chỉ huy | liên hệ F15 |

## Bất biến liên quan

| Mã | Tính năng giữ bất biến thế nào | Kịch bản chứng minh |
|---|---|---|
| I1 | Chỉ vai trò chỉ huy duyệt đưa sự vụ vào `ASSIGNED` | AC-F26-01, AC-F26-12 |
| I3 | Mức P1 chỉ được hạ bởi người có vai trò được ma trận cho phép, kèm lý do | AC-F26-04, AC-F26-12 |
| I6 | Chỉ người mới đưa được sự vụ vào `REJECTED` | AC-F26-04, AC-F26-12 |
| AG4 | Mọi lần ghi đè và phê duyệt gắn với mã người dùng trong nhật ký | AC-F26-03, AC-F26-07 |
| AG3 | Hành động có hậu quả cần phê duyệt đúng người (liên quan) | AC-F26-01 |

## Vai trò của LLM

Tính năng không dùng LLM.

| Việc | LLM làm? | Ghi chú |
|---|---|---|
| Xác định danh tính, vai trò, quyền | Không | Mã tất định ở máy chủ |
| Quyết định cho phép hay từ chối | Không | Bảng quyền và cổng chính sách |
| Đọc nội dung nhật ký xác thực | Không | Không đưa thông tin xác thực vào bất kỳ lời nhắc nào |

## Hành động có hậu quả và người phê duyệt

| Hành động | Vai trò phê duyệt | Điểm dừng chờ duyệt | Mã luật chính sách | Bản ghi nhật ký |
|---|---|---|---|---|
| Duyệt điều động (`GIAO_NHIEM_VU`; GĐ1 thêm xác thực lại) | `chi_huy` | Có | POL-004 | người duyệt, vai trò, lần xác thực lại (GĐ1) |
| Hạ mức P1 (`DOI_MUC_UU_TIEN`) | Người thuộc vai trò được ma trận cho phép, có lý do | Không riêng | POL-001 | người hạ, lý do |
| Bác bỏ sự vụ (`DAT_TRANG_THAI`) | Chỉ con người | Có, luồng duyệt | POL-005 | người bác bỏ, lý do |
| Xuất báo cáo ra ngoài (`XUAT_BAO_CAO`) | `chi_huy` | Có | POL-006 | người duyệt |
| Cấp hoặc đổi tài khoản và vai trò (GĐ1) | `quan_tri` (làm rõ 2, 3), bằng lệnh dòng lệnh trên máy chủ, không qua giao diện lập trình | Không; người chạy lệnh chính là bên quyết | Không áp dụng (không có điểm vào mạng) | `AUTH:TAI_KHOAN` gồm người cấp, mã tài khoản, vai trò mới |

## Hành vi theo chế độ vận hành

| Chế độ | Hành vi | Nhãn hiển thị |
|---|---|---|
| ONLINE | Phân quyền như nhau; GĐ1 đăng nhập cục bộ, không phụ thuộc dịch vụ ngoài | nhãn chế độ ONLINE |
| DEGRADED | Như ONLINE | nhãn chế độ DEGRADED |
| OFFLINE | Phải đăng nhập được khi không có mạng ngoài: tài khoản lưu cục bộ, không dùng dịch vụ định danh đám mây | nhãn chế độ OFFLINE |

## Dữ liệu cá nhân

| Trường | Là dữ liệu cá nhân? | Nơi lưu | Ai được xem | Có đi ra ngoài hệ thống? |
|---|---|---|---|---|
| Mã người dùng, vai trò, xã phụ trách | Có (thông tin cán bộ) | Lưu cục bộ | quản trị, chỉ huy | Không; nhật ký chỉ ghi mã người dùng và vai trò |
| Mật khẩu (GĐ1) | Nhạy cảm | Chỉ lưu dạng băm một chiều có muối | Không ai | Không bao giờ vào nhật ký, lời nhắc hay bản xuất |
| Dữ liệu cá nhân của người dân | Có | Kho dữ liệu cá nhân | Theo ma trận quyền; đội trưởng chỉ thấy của sự vụ đội mình (F15) | Không |

## Tiêu chí thành công (Success Criteria) *(bắt buộc)*

### Kết quả đo được (Measurable Outcomes)

- **SC-001**: 100% ô của ma trận quyền được kiểm tự động, cả ô cho phép và ô từ chối. [Mục tiêu]
- **SC-002**: 0 chuyển trạng thái xảy ra khi người gọi không có vai trò phù hợp trong bộ ca kiểm thử. [Mục tiêu]
- **SC-003**: 0 bản ghi nhật ký của thao tác người mang tác nhân `system` trong lần chạy S1 có người can thiệp. [Mục tiêu]
- **SC-004**: 0 điểm vào dữ liệu nội bộ trả dữ liệu khi không có danh tính, trừ danh sách công khai đã chốt. [Mục tiêu]
- **SC-005**: 0 lần người dùng ở GĐ1 đọc được sự vụ ngoài xã phụ trách trong bộ ca kiểm thử có ít nhất 2 xã. [Mục tiêu]
- **SC-006**: 100% lần từ chối quyền có bản ghi nhật ký gồm mã người, vai trò và thao tác. [Mục tiêu]

## Phụ thuộc

- F12 — Giao diện bàn trực (nơi chọn danh tính demo)
- F13 — Phê duyệt điều động
- F18 — Policy Guardian (POL-001, POL-005 giới hạn vai ở GĐ0)
- F02 — Nhật ký chuỗi băm (bản ghi từ chối, xác thực lại)
- F04 — Trình phát lại (điều khiển phát lại đòi `quan_tri`)
- Cung cấp nền cho F15 (đội trưởng đúng đội), F17 (người duyệt báo cáo), F19 (người đổi chế độ), F29 (thao tác ký bằng khóa máy), F30, F31 (dòng thao tác), F33 (vai và phạm vi cấp tỉnh), F34 (chủ thể nút biên), F35 (vai `huan_luyen`), đều GĐ2+

## Ngoài phạm vi

- Hệ thống định danh đầy đủ, xác thực nhiều yếu tố và vai trò theo Nghị định 200/2025 (GĐ2+).
- Kiểm toán mọi lần đọc dữ liệu cá nhân (GĐ2+).
- Giới hạn tần suất cổng người dân (F05).
- Màn hình quản trị tài khoản (GĐ2+, xem làm rõ 3).

## Giả định (Assumptions)

- Ở GĐ0, "xác thực" nghĩa là danh tính demo cố định nhưng **phân quyền ở máy chủ là thật**; mục tiêu là chứng minh quy tắc quyền đúng, không phải chứng minh đăng nhập an toàn.
- Dữ liệu ở GĐ0 là tổng hợp; mọi tài khoản demo bị cấm dùng với dữ liệu thật (FR-009).
- Ở GĐ1 chỉ yêu cầu đăng nhập cơ bản chạy được khi không có mạng.
- Phạm vi theo xã dựa vào danh sách xã và tên địa bàn sẵn có; không cần thêm bản đồ hành chính mới.
- Tiêu chí chấp nhận gốc của F26 trong `docs/FEATURES.md` được dùng nguyên (AC-F26-01 đến AC-F26-03); chỉ được bổ sung.

## Hiện trạng (đối chiếu mã ngày 10/12/2026, commit f79e2cc)

Đối chiếu bằng cách đọc mã, đọc các kiểm thử phân quyền hiện có và gọi thử các điểm vào qua giao diện lập trình trên `feat/khung-du-an`. Cột "Việc còn lại" trỏ tới mã việc trong `tasks.md`.

| AC-ID | Trạng thái | Bằng chứng (tệp:dòng, tên kiểm thử) | Việc còn lại |
|---|---|---|---|
| AC-F26-01 | Đạt | `backend/tests/test_api.py::test_actions_need_identity_and_role` (cán bộ trực bị 403, chỉ huy được 200); `backend/tests/policy/test_pol_004_dispatch_approval.py` | — |
| AC-F26-02 | Đạt | Cập nhật 19/12 (Claude, Minh chưa rà; ở chế độ `CUUNAN_AUTH_MODE=login`; cả sổ hộ và vòng điểm danh, data-model mục 8): `backend/tests/test_auth_scope.py::test_commander_other_commune_denied`, `backend/tests/test_auth_scope.py::test_ledger_shows_only_rows_of_own_communes`, `backend/tests/test_auth_scope.py::test_every_incident_route_refuses_another_commune_first`; báo cáo, CAP và hộp thư đi (24/12): `backend/tests/test_auth_scope_reports.py` | — |
| AC-F26-03 | Đạt | Cập nhật 25/12 (Claude, Minh chưa rà): `backend/tests/test_ledger_actors.py::test_human_actions_never_logged_as_system` | — |
| AC-F26-04 | Đạt | Cập nhật 25/12 (Claude, Minh chưa rà): `backend/tests/test_rbac_matrix.py::test_every_cell`, `backend/tests/test_rbac_matrix_gd0.py::test_enforced_cells_gd0`, `backend/tests/test_rbac_matrix.py::test_team_update_refusal_is_logged_like_the_desk_actions` | — |
| AC-F26-05 | Đạt | Cập nhật 25/12 (Claude, Minh chưa rà): `backend/tests/test_rbac_matrix.py::test_denial_message_names_roles` | — |
| AC-F26-06 | Đạt | Cập nhật 25/12 (Claude, Minh chưa rà): `backend/tests/test_ledger_actors.py::test_automatic_steps_not_human` | — |
| AC-F26-07 | Đạt | Cập nhật 25/12 (Claude, Minh chưa rà): `backend/tests/test_ledger_actors.py::test_s1_scan_no_human_action_as_system` | — |
| AC-F26-08 | Đạt | Cập nhật 19/12 (Claude, Minh chưa rà; ở chế độ `CUUNAN_AUTH_MODE=login`; giao diện gửi cookie phiên ở mọi yêu cầu và luồng sự kiện là T024, F12-T059): `backend/tests/test_auth_read_guard.py::test_every_read_needs_a_session_in_login_mode`, `backend/tests/test_auth_read_guard.py::test_the_event_stream_needs_a_session_in_login_mode`, `backend/tests/test_rbac_routes.py::test_every_route_is_public_or_guarded` | — |
| AC-F26-09 | Đạt | Cập nhật 19/12 (Claude, Minh chưa rà): `backend/tests/test_rbac_public.py::test_ticket_lookup_has_no_personal_data`, `backend/tests/test_rbac_public.py::test_public_routes_listed`, `backend/tests/test_auth_read_guard.py::test_citizen_routes_work_without_a_session_in_login_mode` | — |
| AC-F26-10 | Đạt | Cập nhật 31/12 (Claude, Minh chưa rà; ở chế độ đăng nhập): `backend/tests/test_auth_login.py::test_replay_controls_need_a_session_in_login_mode`, `backend/tests/test_replay_rehearsal_api.py::test_denied_control_is_logged`, `backend/tests/test_api.py::test_replay_controls_check_a_given_identity_and_are_logged` | Ở chế độ demo, lời gọi không kèm danh tính vẫn được: `backend/tests/test_api.py::test_replay_controls_without_identity_still_work_and_are_logged_as_unknown`; nút dừng luôn mở |
| AC-F26-11 | Đạt | Cập nhật 19/12 (Claude, Minh chưa rà; ở chế độ đăng nhập; giao diện sự vụ không mang số điện thoại, chỉ cờ `has_contact`): `backend/tests/test_rbac_team_scope.py::test_team_leader_sees_only_own_team` | — |
| AC-F26-12 | Đạt | `backend/tests/test_rbac_admin.py::test_admin_cannot_approve_downgrade_reject`, `::test_admin_cannot_approve_a_report_for_release`; `backend/tests/policy/test_pol_001_p1_downgrade.py`; `backend/tests/policy/test_pol_005_no_auto_reject_life.py` | T011 (19/12/2026); ở chế độ demo danh tính còn tự khai; chế độ đăng nhập lấy vai từ phiên (US5) |
| AC-F26-13 | Đạt | `backend/tests/test_rbac_admin.py::test_admin_operations_logged_with_user_id` | T011, T013 (19/12/2026); ở chế độ demo danh tính còn tự khai; chế độ đăng nhập lấy vai từ phiên (US5) |
| AC-F26-14 | Đạt | Trên màn hình: `web/e2e/identity.spec.ts` (02/01/2027, Claude, Minh chưa rà) | — |
| AC-F26-15 | Đạt | Cập nhật 19/12 (Claude, Minh chưa rà; ở chế độ `CUUNAN_AUTH_MODE=login`, demo vẫn dùng tiêu đề): `backend/tests/test_auth_login.py::test_role_comes_from_the_account_not_the_header`, `backend/tests/test_auth_login.py::test_headers_alone_are_not_an_identity_in_login_mode` | — |
| AC-F26-16 | Đạt | Cập nhật 19/12 (Claude, Minh chưa rà; phía máy chủ, giao diện nhập lại mật khẩu thuộc T024): `backend/tests/test_auth_reauth.py::test_dispatch_approval_requires_reauth`, `backend/tests/test_auth_reauth.py::test_a_reauth_token_is_single_use_and_bound_to_its_plan` | — |
| AC-F26-17 | Đạt | Cập nhật 19/12 (Claude, Minh chưa rà): `backend/tests/test_auth_login.py::test_an_expired_session_is_refused_and_nothing_is_logged_under_it` (401 và không ghi gì dưới danh tính cũ); trên màn hình: ca "het phien giua chung khong mat chu dang go" `web/e2e/login.spec.ts` (02/01/2027, Claude, Minh chưa rà) | — |
| AC-F26-18 | Đạt | Cập nhật 19/12 (Claude, Minh chưa rà): `backend/tests/test_auth_login.py::test_repeated_failures_lock_the_account_and_are_logged` | — |

### Đối chiếu chi tiết

| Đã có | Còn thiếu so với tiêu chí chấp nhận |
|---|---|
| Danh tính demo gồm hai giá trị gửi kèm mỗi yêu cầu (mã người, vai trò); máy chủ từ chối thao tác ghi khi thiếu danh tính (401) và khi vai trò không hợp lệ (400) | **Danh tính do chính người gọi tự khai, không có mật khẩu hay xác thực nào.** Bất kỳ ai gọi được vào máy chủ đều có thể tự xưng là người chỉ huy và duyệt điều động. Bản demo ghi rõ đây không phải xác thực, nhưng chưa có gì ngăn việc dùng nhầm cho dữ liệu thật |
| Tiêu chí 1 đã có kiểm thử: cán bộ trực duyệt điều động bị 403, chỉ huy duyệt được; người bấm "đề xuất điều động" được ghi vào nhật ký dưới dạng `human:<mã>:<vai trò>` | **Chỉ hai thao tác kiểm vai trò cụ thể:** duyệt điều động (chỉ chỉ huy) và cập nhật đội (đội trưởng hoặc chỉ huy). Các thao tác còn lại (duyệt sự vụ cần xem, hạ mức P1, bác bỏ, xếp mức, gọi lại, đặt vị trí, đề xuất điều động) chấp nhận **mọi vai trò hợp lệ, kể cả đội trưởng và quản trị**; chính sách chỉ đòi "là người, có vai trò, có lý do". Chưa có bảng ma trận "vai trò × thao tác" được kiểm tự động |
| Các thao tác ghi cần chức năng (duyệt, xếp mức, gọi lại, đặt vị trí, đề xuất và duyệt điều động, cập nhật đội) đều đòi danh tính; ba vai trò demo có trên giao diện (trực xã, chỉ huy, đội trưởng) | **Các điểm vào chỉ đọc và vài điểm vận hành không đòi danh tính:** danh sách và chi tiết sự vụ (có vị trí và nhật ký), toàn bộ nhật ký, hộp thư đi, sitrep, tệp CAP, danh sách đội, luồng sự kiện, trạng thái phát lại; **bắt đầu và dừng phát lại kịch bản cũng không đòi danh tính** |
| Vai trò `quan_tri` có trong danh sách vai trò | **`quan_tri` không có quyền nào riêng:** không điểm vào nào kiểm vai trò này và giao diện không cho chọn nó |
| Tiêu chí 3 đúng ở những chỗ đã kiểm: thao tác của người ghi mã người dùng | Chưa có kiểm thử khẳng định **mọi** bản ghi do thao tác của người đều mang mã người, không phải `system` |
| Danh tính demo được giao diện lưu ở bộ nhớ trình duyệt và có chú thích "Danh tính demo, GĐ1 thay bằng đăng nhập" | Tiêu chí 2 (chỉ huy xã A không mở được sự vụ xã B) **chưa thể làm**: người dùng chưa có thuộc tính "xã phụ trách" và sự vụ chưa được lọc theo phạm vi. Chưa có xác thực lại khi duyệt điều động |
