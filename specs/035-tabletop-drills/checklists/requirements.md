# Danh sách kiểm chất lượng đặc tả (Checklist): F35 — Diễn tập trên bàn và bản sao số cấp xã

**Mục đích (Purpose)**: kiểm spec đủ, rõ, đo được và nhất quán trước khi lập plan và tasks
**Ngày tạo (Created)**: 2026-12-11
**Tính năng (Feature)**: [spec.md](../spec.md)

**Người sở hữu (Review Ownership)**: Tiến (chủ F35 theo #2) rà, Vai A duyệt. Chỉ đánh `[x]` khi người duyệt xác nhận.
**Ý nghĩa ô đánh dấu (Marker Semantics)**: `[x]` nghĩa là yêu cầu đã được rà và đạt chất lượng; KHÔNG có nghĩa là mã đã làm xong.

Mọi ô để trống chờ người duyệt. Dưới mỗi mục là ghi chú tự rà của người viết (11/12/2026).

## Chất lượng nội dung

- [ ] CHK001 Spec không nêu tên công nghệ, khung phần mềm hay đường dẫn mã ngoài mục "Hiện trạng"?
  - Tự rà: đạt; bộ kiểm `--strict` không báo S-TECH. Tên biến cấu hình, dòng lệnh `cuunan-drill`, thuật toán băm, định dạng tệp kịch bản
    và bản sao số, tên tệp chỉ nằm ở plan.md, research.md, data-model.md và contracts/.
- [ ] CHK002 Spec tập trung vào giá trị cho người huấn luyện, học viên là cán bộ xã, chỉ huy xã, kỹ thuật viên dữ liệu và cố vấn nghiệp
  vụ, đọc được bởi người không làm kỹ thuật?
  - Tự rà: đạt; mỗi story mở bằng một cảnh (sáng thứ bảy chị Lan mở phòng diễn tập ở hội trường xã Hòa Thịnh không cắm mạng, chị chọn
    mẫu "lũ miền Trung" và tiêm tin "nước tới cổ ông nội", buổi kết thúc lúc 11 giờ và một phút sau có báo cáo, chị cài năm lỗi trong đó
    có cờ "người nằm liệt", tháng 3 và tháng 4 hai biến thể trước và sau học phần, nhóm dữ liệu dựng bản sao số và bộ kiểm chặn một lớp
    thiếu giấy phép, cán bộ trực mới học học phần trong một buổi chiều) và "Vì sao ưu tiên này" nói bằng hậu quả (một tin "đội đang tới"
    gửi nhầm tới người dân thật, buổi tập không tập được việc đổi kế hoạch, số đo không lần được về từng ca, cán bộ không biết mình tin
    máy quá mức trước mùa lũ, báo cáo nói quá bằng chứng, bản sao số lộ dữ liệu cá nhân, người dùng không biết lúc nào không nên tin máy).
- [ ] CHK003 Đủ mọi mục bắt buộc của mẫu dự án?
  - Tự rà: đạt; bộ kiểm không báo thiếu mục.

## Đầy đủ yêu cầu

- [ ] CHK004 Không còn điểm đánh dấu cần làm rõ; chín câu hỏi đã trả lời ở "Phiên 2026-12-11"?
  - Tự rà: đạt; "tách hẳn khỏi vận hành" nghĩa là gì; học viên đăng nhập bằng gì và ai xem kết quả của ai; gợi ý sai cài ở đâu; nguồn
    của kết quả trích xuất ghi thế nào để không nói sai mà không lộ ca bị cài; học viên có được báo trước không; "gợi ý sai được chấp
    nhận" tính thế nào; TTO, P1 thiếu và lỗi gộp theo công thức nào; so trước và sau mà không nhầm nhớ đáp án với tiến bộ; bản sao số
    gồm gì và demo thế nào khi chưa có xã thí điểm.
- [ ] CHK005 Năm tiêu chí của F35 ở `docs/FEATURES.md` mục 3 có mặt với mã AC-F35-01…05?
  - Tự rà: đạt; chép nguyên văn (đã so khớp sau khi gộp khoảng trắng); chỉ thêm ghi chú "tiêu chí N của danh mục".
- [ ] CHK006 Mỗi yêu cầu chức năng FR-001…016 kiểm được và dẫn tới ít nhất một AC?
  - Tự rà: đạt; mỗi FR ghi AC trong ngoặc; 34 AC đều được ít nhất một FR dẫn tới (đã kiểm bằng script).
- [ ] CHK007 Tiêu chí thành công đo được, không nêu công nghệ, con số chưa đo có `[Mục tiêu]`?
  - Tự rà: đạt; SC-001…007 gắn `[Mục tiêu]`; SC-007 (tỷ lệ chấp nhận gợi ý sai và TTO trước và sau học phần) chỉ đo trong diễn tập thí
    điểm, ghi kèm cỡ mẫu và mã commit, không đặt ngưỡng.
- [ ] CHK008 Trường hợp biên có học viên mở nhầm bàn trực vận hành, tiêm tay số điện thoại thật, mất điện giữa buổi, lỗi cài trên tin bị
  gộp, hai lỗi trên một sự vụ, buổi không có lỗi, học viên rút đồng ý, người huấn luyện thao tác như học viên, dùng tập giữ riêng S2,
  chạy trên máy của nút biên, thao tác diễn tập lọt vào kho nhãn?
  - Tự rà: đạt; 11 trường hợp biên.
- [ ] CHK009 Có kịch bản cho các rủi ro chính: tin hay lệnh diễn tập ra kênh thật, phòng diễn tập khởi động với cấu hình thật, bản vận
  hành nhận lệnh của người huấn luyện, bản xuất thiếu nhãn diễn tập, giữ dữ liệu cá nhân của học viên, sự kiện tiêm ghi thẳng trạng
  thái, tiêm số thật, học viên đọc được đáp án, chấm sai công thức của F24, danh sách lỗi bị sửa sau buổi, lỗi cài vào bước tất định,
  nhãn nguồn lộ ca bị cài, so hai biến thể không tương đương, báo cáo khẳng định hiệu quả, xếp hạng học viên, lớp dữ liệu không được
  phép dùng, lớp dễ tổn thương nhận ra được hộ?
  - Tự rà: đạt; AC-F35-01, AC-F35-06, AC-F35-07, AC-F35-08, AC-F35-09, AC-F35-10, AC-F35-11, AC-F35-14, AC-F35-15, AC-F35-21, AC-F35-22,
    AC-F35-23, AC-F35-26, AC-F35-04 với AC-F35-27 và AC-F35-34, AC-F35-19, AC-F35-29, AC-F35-30.
- [ ] CHK010 Phạm vi có ranh giới rõ với F04 (trình phát lại, bộ chấm), F24 (TTO, tập giữ riêng), F13 (thao tác duyệt), F19 (diễn tập
  rút mạng của bản vận hành), F40 (sa bàn 3D), F38 (sổ hộ)?
  - Tự rà: đạt; Tóm tắt ghi F35 không thêm trạng thái sự vụ, không viết lại máy trạng thái, bộ chấm của F04 hay cách tính TTO của F24,
    không dùng mô hình để chấm; mục "Ngoài phạm vi" liệt kê mô phỏng thủy lực, diễn tập liên tỉnh, chấm năng lực để xếp loại, kiểm định
    thống kê, sa bàn 3D (F40) và diễn tập rút mạng của bản vận hành (F19).

## Nhất quán với tính năng khác

- [ ] CHK011 Phòng diễn tập không có đường thứ hai để đổi trạng thái: thao tác của học viên đi qua máy trạng thái của F01 và luật chính
  sách như thật, sự kiện tiêm đi qua lệnh của tính năng sở hữu?
  - Tự rà: đạt; mục "Trạng thái nghiệp vụ chạm tới"; research.md R-04; contracts/drill-scenario-format.md mục 3; T036, T044.
- [ ] CHK012 Vai `huan_luyen` chờ chủ F26; mười ba loại bản ghi `DRILL:*` chờ chủ F02; dòng "DIỄN TẬP" ở bước xuất chung chờ chủ F15,
  F17?
  - Tự rà: đạt; data-model.md mục 3 và mục 7; Q3 (T019, T048), Q4 (T123), Q8 (T031); mỗi câu ghi giả định khi chưa có đồng ý: danh tính
    demo theo bí danh, bảng loại bản ghi ở tài liệu tổng thể, nhãn ở bước xuất của chính phòng diễn tập.
- [ ] CHK013 Chấm dùng nguyên hàm TTO và tập "nhận trách nhiệm" của F24, mức khi tin đến và mã hộ của F04, đánh giá độc lập của F13; F35
  chỉ thêm phần mới (mức sau quyết định của người, lỗi gộp theo mã hộ, xếp loại lỗi cài)?
  - Tự rà: đạt; research.md R-09, R-10; contracts/scoring.md mục 1, 2; T067 (xuất hàm TTO dùng chung, kiểm thử của F24 vẫn xanh).
- [ ] CHK014 F35 không thêm luật chính sách mới; thao tác của học viên chịu POL-001, POL-002, POL-004 như bản vận hành?
  - Tự rà: đạt; bảng "Hành động có hậu quả"; mọi lệnh của người huấn luyện là thao tác trong phòng diễn tập, không có tác dụng ra ngoài.
- [ ] CHK015 Chỉ số mở rộng mà F29, F31, F33, F34 hẹn đo "trong diễn tập thí điểm" có chỗ đăng ký và hiện, lỗi của một chỉ số không chặn
  báo cáo?
  - Tự rà: đạt; AC-F35-18; research.md R-11; contracts/scoring.md mục 9; T058, T070.

## An toàn và dữ liệu cá nhân

- [ ] CHK016 Phòng diễn tập chỉ giữ bí danh và vai trong buổi; bảng đối chiếu với người nằm ngoài hệ thống; báo cáo nhóm từ 3 người,
  không xếp hạng, ghi "không dùng cho thi đua hay kỷ luật"?
  - Tự rà: đạt; FR-004, FR-009; AC-F35-09, AC-F35-19; research.md R-03; bảng "Dữ liệu cá nhân".
- [ ] CHK017 Học viên được báo trước có thể có gợi ý sai cài sẵn và ký đồng ý; được rút đồng ý; danh sách lỗi chỉ công bố sau buổi?
  - Tự rà: đạt; Clarifications (câu thứ năm); trường hợp biên "học viên rút đồng ý"; AC-F35-21; mẫu văn bản đồng ý chờ Vai A duyệt (Q6,
    T002); User Story 4 không bật với học viên thật khi văn bản chưa duyệt (tasks.md, Chiến lược triển khai).
- [ ] CHK018 Lớp nhóm dễ tổn thương chỉ số đếm theo thôn, ô nhỏ được che; bản sao số và gói xuất không có họ tên, số điện thoại hay vị
  trí hộ?
  - Tự rà: đạt; FR-014; AC-F35-05, AC-F35-30, AC-F35-31; research.md R-15; contracts/scoring.md mục 8 (bộ quét dữ liệu cá nhân khi xuất);
    SC-005.

## Sẵn sàng cho plan

- [ ] CHK019 Đủ thông tin để chọn cách tách phòng diễn tập, cách cài và công bố lỗi, công thức chấm, cách sinh biến thể, định dạng và luật
  kiểm bản sao số, cấu trúc học phần và cách kiểm thử mà không phải hỏi lại?
  - Tự rà: đạt; research.md R-01…R-18 trả lời; xã thí điểm, sổ hộ thật, nguồn ranh giới xã mới, văn bản đồng ý và cố vấn nghiệp vụ là
    câu hỏi Q1, Q2, Q5, Q6, Q7, không đổi spec; khi chưa có, kiểm thử dùng học viên mô phỏng và bản sao số tổng hợp.
- [ ] CHK020 Mọi story ở GĐ2+, chạy được trên một máy không mạng với học viên mô phỏng?
  - Tự rà: đạt; bảy story gắn `[GĐ2+]`; Giả định (laptop của người huấn luyện, mạng nội bộ); `DrillHarness` (T017); AC-F35-33.

## Ghi chú (Notes)

- Spec được viết ngày 11/12/2026 sau khi đọc mã ở commit dace1a6, spec F04, F09, F12, F13, F24 (PR #20), F05 (PR #23), F16 (PR #24),
  F38 (PR #25), F29 (PR #34), F31 (PR #36), F33 (PR #37) và F34 (PR #38).
- Bộ kiểm `python tools/check_specs.py --strict specs/035-tabletop-drills` cần bản có nhãn `[GĐ2+]` (PR #29).
