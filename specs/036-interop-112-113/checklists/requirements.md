# Danh sách kiểm chất lượng đặc tả (Checklist): F36 — Liên thông: OpenAPI, EDXL, CAP ký số, kết nối 112/113

**Mục đích (Purpose)**: kiểm spec đủ, rõ, đo được và nhất quán trước khi lập plan và tasks
**Ngày tạo (Created)**: 2026-12-10
**Tính năng (Feature)**: [spec.md](../spec.md)

**Người sở hữu (Review Ownership)**: Tiến (chủ F36 theo #2) rà, Vai A duyệt. Chỉ đánh `[x]` khi người duyệt xác nhận.
**Ý nghĩa ô đánh dấu (Marker Semantics)**: `[x]` nghĩa là yêu cầu đã được rà và đạt chất lượng; KHÔNG có nghĩa là mã đã làm xong.

Mọi ô để trống chờ người duyệt. Dưới mỗi mục là ghi chú tự rà của người viết (10/12/2026).

## Chất lượng nội dung

- [ ] CHK001 Spec không nêu tên công nghệ, khung phần mềm hay đường dẫn mã ngoài mục "Hiện trạng"?
  - Tự rà: đạt; bộ kiểm `--strict` không báo S-TECH. Spec chỉ nêu tên chuẩn mà danh mục đã ghi (CAP 1.2, EDXL-SitRep 1.0, EDXL-DE 2.0,
    đặc tả OASIS). Thư viện ký số, cách xác thực máy với máy, biến cấu hình, dòng lệnh `cuunan-interop`, cổng, tên bảng chỉ nằm ở plan.md,
    research.md, data-model.md và contracts/.
- [ ] CHK002 Spec tập trung vào giá trị cho chỉ huy xã, cán bộ trực, chỉ huy tỉnh, quản trị và cơ quan đối tác, đọc được bởi người không
  làm kỹ thuật?
  - Tự rà: đạt; mỗi story mở bằng một cảnh (anh Phúc duyệt báo cáo lúc 03:15 và tỉnh kiểm được chữ ký, còn tệp "cảnh báo vỡ đập" giả thì
    không qua; trung tâm tỉnh hiện P1 trên màn hình lớn và một tiến trình lỗi của tỉnh bị chặn riêng; 02:40 chị Hạnh vừa gọi 113 vừa gửi
    thẻ điện tử, 113 trả mã tiếp nhận; nhóm tình nguyện có 400 điểm trong ba giờ và 130 dòng được gộp) và "Vì sao ưu tiên này" nói bằng
    hậu quả (bản tin giả mạo tên ban chỉ huy, đối tác đọc quá thỏa thuận, cán bộ chờ hệ thống thay vì gọi 113, dữ liệu cá nhân ra khỏi xã
    không có cơ sở pháp lý, hai nguồn tin về cùng một nhà không gộp được).
- [ ] CHK003 Đủ mọi mục bắt buộc của mẫu dự án?
  - Tự rà: đạt; bộ kiểm không báo thiếu mục.

## Đầy đủ yêu cầu

- [ ] CHK004 Không còn điểm đánh dấu cần làm rõ; chín câu hỏi đã trả lời ở "Phiên 2026-12-10"?
  - Tự rà: đạt; bộ nối 113 gửi gì khi 113 chưa công bố chuẩn; ai duyệt và gửi điện tử có thay cuộc gọi không; thẻ có dữ liệu cá nhân không;
    đối tác xác thực thế nào; ghi mọi lời gọi mà không làm nhật ký quyết định phình ra; ký bằng khóa của ai; "độ tin cậy riêng" của bản đồ
    tình nguyện là gì; EDXL có phải chuẩn OASIS không; đối tác đọc sự vụ thấy gì.
- [ ] CHK005 Sáu tiêu chí của F36 ở `docs/FEATURES.md` mục 3 có mặt với mã AC-F36-01…06?
  - Tự rà: đạt; chép nguyên văn (đã so khớp sau khi gộp khoảng trắng); chỉ thêm ghi chú "tiêu chí N của danh mục".
- [ ] CHK006 Mỗi yêu cầu chức năng FR-001…026 kiểm được và dẫn tới ít nhất một AC?
  - Tự rà: đạt; mỗi FR ghi AC trong ngoặc; 39 AC đều được ít nhất một FR dẫn tới (đã kiểm bằng script).
- [ ] CHK007 Tiêu chí thành công đo được, không nêu công nghệ, con số chưa đo có `[Mục tiêu]`?
  - Tự rà: đạt; SC-001…008 gắn `[Mục tiêu]`; SC-005 đo trên bản giả lập và ghi kèm câu "đo trên bản giả lập, không phải kết nối thật"
    (quickstart.md mục 8).
- [ ] CHK008 Trường hợp biên có 113 không trả lời, hai cán bộ cùng bấm gửi, thẻ đã gửi rồi sự vụ đổi, đối tác báo "đã đóng" mà xã còn
  người kẹt, khóa của đối tác bị lộ, đồng hồ lệch, thỏa thuận hết hạn giữa đợt lũ, khóa ký bị thu hồi, tệp bản đồ rất lớn, dòng bản đồ
  trùng tin trực tiếp, ca chuyển về xã có nút biên, phòng diễn tập, mất mạng?
  - Tự rà: đạt; 13 trường hợp biên.
- [ ] CHK009 Có kịch bản cho các rủi ro chính: bản tin bị sửa hay giả mạo, ký bản chưa duyệt, khóa thí điểm phát bản tin thật, gói sai lược
  đồ rời hệ thống, đối tác đọc ngoài phạm vi hay ngoài trường thỏa thuận, đối tác gọi dồn làm chậm bàn trực, lời gọi không để lại dấu
  vết, mã còn hạn sau khi thu hồi, thẻ đi khi chưa duyệt, nút gọi bị ẩn khi đang gửi, số liên lạc đi khi không được phép, trạng thái của
  đối tác đổi trạng thái sự vụ, gửi lại tạo hai ca ở 113, dữ liệu giả lập bị coi là thật, bộ nối thật chạy khi thiếu điều kiện, nguồn bản
  đồ hạ mức P1, đối tác tự đặt mức hay đội, tác tử đọc được văn bản tự do?
  - Tự rà: đạt; AC-F36-01, AC-F36-07, AC-F36-10, AC-F36-14, AC-F36-03 với AC-F36-16, AC-F36-17, AC-F36-18, AC-F36-20, AC-F36-04,
    AC-F36-22, AC-F36-23, AC-F36-24, AC-F36-25, AC-F36-27, AC-F36-28, AC-F36-34, AC-F36-37, AC-F36-39.
- [ ] CHK010 Phạm vi có ranh giới rõ với F12 (thẻ chuyển giao, nút gọi), F17 (báo cáo, CAP chưa ký, luật xuất POL-006), F33 (bản tổng
  quan quốc gia), F05 (cổng tiếp nhận), F10 (điểm tin cậy), F31 (voicebot), F22 (dữ liệu ngập vào)?
  - Tự rà: đạt; Tóm tắt ghi F36 không thêm trạng thái sự vụ, không đổi cách xếp mức hay điểm tin cậy, không dùng mô hình ngôn ngữ; mục
    "Ngoài phạm vi" liệt kê thay 112, 113, trợ lý trên đường dây khẩn cấp (F31), đoán định dạng của 113, định vị người gọi, cảnh báo qua
    nhà mạng, tác tử trao đổi nhiệm vụ (GĐ5), nhận dữ liệu ngập từ VNDMS (F10, F22).

## Nhất quán với tính năng khác

- [ ] CHK011 Không có đường thứ hai để đổi trạng thái hay nhận tin: dòng bản đồ và ca chuyển về đi qua `accept()` của F05, sự vụ qua máy
  trạng thái của F01, mọi bản gửi qua luật chính sách của F18, trạng thái đối tác gửi về chỉ để hiện?
  - Tự rà: đạt; mục "Trạng thái nghiệp vụ chạm tới"; research.md R-12, R-16, R-17; contracts/handoff-v1.md; T076, T121, T129.
- [ ] CHK012 Các điểm chạm chờ chủ tính năng khác có câu hỏi và giả định mặc định: chủ thể và hành động mới chờ chủ F01; luật gửi đối
  tác POL-019 chờ chủ F18 ghi vào sổ; chủ thể đối tác và thao tác `interop.*` chờ chủ F26; bản ghi `INTEROP:*` chờ chủ F02; lược đồ CAP dùng chung chờ chủ
  F17; nguồn gián tiếp chờ chủ F10?
  - Tự rà: đạt; data-model.md mục 3 và mục 7; research.md Q2 (T020), Q3 (T081), Q4 (T021), Q5 (T137), Q6 (T019), Q7 (T119); mỗi câu ghi
    giả định khi chưa có đồng ý: luật POL-019 theo khuôn của F18, bảng loại bản ghi ở tài liệu tổng thể, dòng bản đồ gắn như tin chia sẻ
    lại.
- [ ] CHK013 F36 dùng lại, không viết lại: bản đã duyệt và dấu vết của F17, thẻ chuyển giao của F12, bản tổng quan của F33, hàm băm của
  F02, checkpointer của F03, kho dữ liệu cá nhân của F05, danh sách biến bị từ chối của F35, nhãn "mô phỏng" của F41?
  - Tự rà: đạt; plan.md "Phụ thuộc chính" và bảng "Mã hiện có liên quan"; mỗi chỗ sửa vào mã của tính năng khác là một việc riêng có DoD
    "kiểm thử của tính năng đó vẫn xanh".
- [ ] CHK014 Luật gửi đối tác mới đứng cùng POL-006 mà không làm yếu nó: bản CAP và gói vẫn qua POL-006 trước khi ký và đóng gói?
  - Tự rà: đạt; bảng "Hành động có hậu quả" (10 dòng); contracts/partner-adapters.md mục 6 (POL-019, các dòng theo thứ tự); T033, T050, T073.
- [ ] CHK015 Mọi kết nối ngoài có bản giả lập và bộ kiểm thử hợp đồng chạy với cả hai bản; giao diện ghi "mô phỏng"; phòng diễn tập
  (F35) chỉ có bản giả lập và khóa diễn tập?
  - Tự rà: đạt; User Story 5; AC-F36-06, AC-F36-26, AC-F36-27, AC-F36-28; trường hợp biên "phòng diễn tập"; T101 thêm biến
    `CUUNAN_INTEROP_*` vào `REAL_ADAPTER_VARS` của F35.

## An toàn và dữ liệu cá nhân

- [ ] CHK016 Đối tác chỉ nhận trường có trong thỏa thuận và sự vụ trong vùng của mình; mặc định không tin gốc, không số liên lạc, không tên
  người; mọi đối tác là cơ quan trong nước?
  - Tự rà: đạt; Clarifications (câu thứ ba và thứ chín); FR về bộ chiếu và danh mục trường; AC-F36-16, AC-F36-21; bảng "Dữ liệu cá nhân"
    (8 dòng); SC-002.
- [ ] CHK017 Số liên lạc chỉ đi khi thỏa thuận cho, có cơ sở pháp lý "bảo vệ tính mạng, sức khỏe" và người duyệt đánh dấu cho từng thẻ;
  số lấy lúc gửi, không nằm trong bản lưu, checkpoint hay nhật ký?
  - Tự rà: đạt; AC-F36-23; research.md R-13; T075, T086. Mẫu thỏa thuận ghi "chưa duyệt pháp lý" tới khi Vai A và tư vấn pháp lý duyệt
    (Q8, T110).
- [ ] CHK018 Dòng bản đồ tình nguyện bị che số như mọi kênh, tệp gốc không lưu; ca chuyển về không đặt được mức, trạng thái hay đội; sàn P1
  chạy như mọi tin?
  - Tự rà: đạt; AC-F36-34, AC-F36-35, AC-F36-37; research.md R-16, R-17.

## Sẵn sàng cho plan

- [ ] CHK019 Đủ thông tin để chọn cách ký và kiểm, cách đóng gói và kiểm lược đồ, cách xác thực máy với máy, giới hạn tốc độ, sổ lời gọi,
  đồ thị duyệt thẻ, hộp thư đi, bản giả lập, cách nhập bản đồ và cách kiểm thử mà không phải hỏi lại?
  - Tự rà: đạt; research.md R-01…R-20 trả lời; chuẩn kết nối của 113, chứng thư số, duyệt pháp lý mẫu thỏa thuận và nguồn bản đồ thật là
    câu hỏi Q1, Q8, Q9, Q10, không đổi spec; khi chưa có, mọi đối tác là bản giả lập và khóa là khóa thí điểm.
- [ ] CHK020 Mọi story ở GĐ2+, chạy được trên một máy không mạng với bản giả lập?
  - Tự rà: đạt; chín story gắn `[GĐ2+]`; mục "Hành vi theo chế độ vận hành"; ký, kiểm, kiểm lược đồ, xuất tệp và bản giả lập chạy không mạng
    (AC-F36-10, SC-008); quickstart.md mục 3.

## Ghi chú (Notes)

- Spec được viết ngày 10/12/2026 sau khi đọc mã ở commit dace1a6, spec F10, F12, F14, F27 (PR #20), F05 (PR #23), F41 (PR #33), F33
  (PR #37), F34 (PR #38), F35 (PR #39), F01, F02, F18 (PR #17, #18, #19), F03, F17, F19, F26 (PR #7, #9, #10, #11), và đặc tả OASIS CAP
  1.2, EDXL-DE 2.0, EDXL-SitRep 1.0.
- Bộ kiểm `python tools/check_specs.py --strict specs/036-interop-112-113` cần bản có nhãn `[GĐ2+]` (PR #29).
