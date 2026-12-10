# Danh sách kiểm chất lượng đặc tả (Checklist): F43 — Bản địa hóa cho ASEAN

**Mục đích (Purpose)**: kiểm spec đủ, rõ, đo được và nhất quán trước khi lập plan và tasks
**Ngày tạo (Created)**: 2026-12-10
**Tính năng (Feature)**: [spec.md](../spec.md)

**Người sở hữu (Review Ownership)**: Tiến (chủ F43 theo #2) rà, Vai A duyệt. Chỉ đánh `[x]` khi người duyệt xác nhận.
**Ý nghĩa ô đánh dấu (Marker Semantics)**: `[x]` nghĩa là yêu cầu đã được rà và đạt chất lượng; KHÔNG có nghĩa là mã đã làm xong.

Mọi ô để trống chờ người duyệt. Dưới mỗi mục là ghi chú tự rà của người viết (10/12/2026).

## Chất lượng nội dung

- [ ] CHK001 Spec không nêu tên công nghệ, khung phần mềm hay đường dẫn mã ngoài mục "Hiện trạng"?
  - Tự rà: đạt; bộ kiểm `--strict` không báo S-TECH. Thư viện chuỗi giao diện, thư viện số điện thoại, ngày giờ và múi giờ, định dạng tệp của
    gói, thuật toán băm, tên bảng, biến cấu hình, lệnh `cuunan-locale` và đường dẫn màn hình chỉ nằm ở plan.md, research.md, data-model.md và
    contracts/.
- [ ] CHK002 Spec tập trung vào giá trị cho cán bộ trực, người dân, quản trị triển khai, đối tác bản địa và cơ quan kiểm tra, đọc được bởi
  người không làm kỹ thuật?
  - Tự rà: đạt; mỗi story mở bằng một cảnh (anh Phúc sinh gói Việt Nam rồi phát lại S1: 74 tin, cùng 41 sự vụ; chị Sari chọn "Bahasa Indonesia"
    ở phòng diễn tập và mọi chữ đổi theo; tin "tlg, ada bayi, air sdh smp atap" lên P1 cùng lý do như tin "co em be, nuoc toi mai"; anh Rizal
    bấm "Kích hoạt" và màn liệt kê điều còn thiếu, hai tuần sau bà Dewi duyệt; lời gọi mô hình đám mây bị chặn trước khi rời máy; nút
    "Darurat: 112" không bấm gọi được ở gói mô phỏng; một tổ chức nhân đạo thí điểm với 120 tin có nhãn) và "Vì sao ưu tiên này" nói bằng hậu
    quả (một ký tự chép sai khi tách là một trẻ sơ sinh không được nâng mức; đọc nhầm chữ trên nút duyệt là duyệt nhầm lệnh; sàn P1 chỉ hiểu
    tiếng Việt thì bỏ sót đúng người nguy nhất; mẫu dịch sai "chờ đội tới" thành "đừng chờ"; chuyển dữ liệu trái luật có thể làm dừng cả dự án;
    số khẩn cấp sai là chỉ người gặp nạn gọi vào số không ai nghe).
- [ ] CHK003 Đủ mọi mục bắt buộc của mẫu dự án?
  - Tự rà: đạt; bộ kiểm không báo thiếu mục.

## Đầy đủ yêu cầu

- [ ] CHK004 Không còn điểm đánh dấu cần làm rõ; mười một câu hỏi đã trả lời ở "Phiên 2026-12-10"?
  - Tự rà: đạt; gói gồm gì và không gồm gì; một gói ứng với một nước hay một ngôn ngữ; tách gói Việt Nam thế nào để chắc không đổi hành vi; tin
    gửi người dân viết bằng ngôn ngữ nào; lưới an toàn chạy bảng nào khi gói có nhiều ngôn ngữ; ai duyệt gói; cổng của một ngôn ngữ mới đòi gì;
    luật dữ liệu thể hiện thế nào; gói mô phỏng là gì; đổi phiên bản khi đang có sự vụ mở; thời điểm và múi giờ.
- [ ] CHK005 Sáu tiêu chí của F43 ở `docs/FEATURES.md` mục 3 có mặt với mã AC-F43-01…06?
  - Tự rà: đạt; chép nguyên văn (bộ kiểm so khớp sau khi gộp khoảng trắng); chỉ thêm ghi chú "tiêu chí N của danh mục".
- [ ] CHK006 Mỗi yêu cầu chức năng FR-001…029 kiểm được và dẫn tới ít nhất một AC?
  - Tự rà: đạt; mỗi FR ghi AC trong ngoặc; 29 AC đều được ít nhất một FR dẫn tới (đã kiểm bằng script).
- [ ] CHK007 Tiêu chí thành công đo được, không nêu công nghệ, con số chưa đo có `[Mục tiêu]`?
  - Tự rà: đạt; SC-001…008 gắn `[Mục tiêu]`; SC-007 đo bằng phát lại S1 ba lần mỗi bản (T135), SC-008 đo ở buổi diễn tập với đối tác kèm cỡ mẫu
    (T124), các số khác có kiểm thử ứng với từng chỉ số (quickstart.md mục 11).
- [ ] CHK008 Trường hợp biên có tin trộn hai ngôn ngữ, ngôn ngữ không có khoảng trắng giữa các từ, nhiều bảng mã cho cùng chữ viết hay chữ đã
  chuyển sang chữ Latin, mẫu thiếu bản của ngôn ngữ đã chọn, tọa độ gần biên giới, nước nhiều múi giờ, đối tác thu hồi duyệt giữa mùa lũ, gói
  mô phỏng bị cấu hình cho vận hành, vùng đặt máy của nhà cung cấp mô hình không khai báo hay vừa đổi, số điện thoại nước ngoài, cán bộ đổi
  ngôn ngữ giữa ca, phòng diễn tập, mất mạng?
  - Tự rà: đạt; 13 trường hợp biên.
- [ ] CHK009 Có kịch bản cho các rủi ro chính: tách gói làm đổi quyết định, quyết định không truy được về gói, tọa độ ngoài lãnh thổ, chữ còn viết
  cứng, giờ sai múi, tin sai ngôn ngữ hay dịch máy, cảnh báo thiếu khối ngôn ngữ, tin nhắn ngắn quá dài, sàn P1 chỉ hiểu tiếng Việt, mô hình
  chạy khi thiếu lời nhắc của ngôn ngữ, địa chỉ không giải được, số nước ngoài lọt qua bước che, kích hoạt khi thiếu duyệt hay cổng, duyệt cũ áp
  cho nội dung đã sửa hay tự duyệt, một người tự kích hoạt, gói mô phỏng chạy vận hành, thu hồi gỡ mất bảng tính mạng, dữ liệu ra nước ngoài
  trái luật, lưu ngoài nước, gói Việt Nam đổi hành vi chuyển dữ liệu, người dân không biết cơ sở pháp lý, số khẩn cấp bấm gọi được trong diễn
  tập, kênh hay số sai, mẫu thiếu nhãn tin tự động, dữ liệu của đối tác không rõ giấy phép, vận hành ngoài nước khi chưa diễn tập và chạy bóng?
  - Tự rà: đạt; AC-F43-01 với AC-F43-07, AC-F43-08, AC-F43-09, AC-F43-02 với SC-006, AC-F43-10, AC-F43-11, AC-F43-12, AC-F43-13, AC-F43-03 với
    AC-F43-14, AC-F43-15, AC-F43-16, AC-F43-17, AC-F43-04 với AC-F43-18, AC-F43-19, AC-F43-20, AC-F43-21, AC-F43-22, AC-F43-05, AC-F43-23,
    AC-F43-24, AC-F43-25, AC-F43-26, AC-F43-06, AC-F43-27, AC-F43-28, AC-F43-29.
- [ ] CHK010 Phạm vi có ranh giới rõ với F06, F07, F08, F09 (chuẩn hóa, trích xuất, địa chỉ, gộp trùng), F16 (mẫu tin), F17 và F36 (báo cáo,
  CAP), F24 (cổng), F35 (phòng diễn tập), F37 (bản phát hành, lời nhắc), F42 (mẫu đồng hành), F20 và F21 (giọng nói, ảnh)?
  - Tự rà: đạt; Tóm tắt ghi lược đồ trích xuất, máy trạng thái, luật xếp mức, sàn P1 và luật chính sách không đổi theo nước, F43 không thêm
    trạng thái sự vụ và không dùng mô hình để dịch; mục "Ngoài phạm vi" liệt kê dịch máy ở thời gian chạy, đoán ngôn ngữ bằng mô hình, sự vụ
    xuyên biên giới, đổi lược đồ hay công thức theo nước, tư vấn pháp lý, bộ nối thật cho kênh nước khác (chỉ ở thí điểm), giọng nói và ảnh
    theo ngôn ngữ khác (F20, F21). Mỗi tính năng giữ mã của mình; F43 chỉ đổi chỗ đọc hằng số sang đọc gói (data-model.md mục 3).

## Nhất quán với tính năng khác

- [ ] CHK011 Không có đường thứ hai vào sự vụ hay ra người dân: kích hoạt là `ProposedAction` `KICH_HOAT_GOI_VUNG` qua luật kích hoạt gói vùng;
  lời gọi mô hình đám mây qua luật chuyển dữ liệu trước khi gửi; tin ra vẫn qua POL-002 với mẫu đã duyệt của gói?
  - Tự rà: đạt; mục "Trạng thái nghiệp vụ chạm tới" và "Hành động có hậu quả và người phê duyệt"; research.md R-18, R-21;
    contracts/activation-and-approval.md mục 2, 3; contracts/data-transfer.md; T081, T082, T102, T103.
- [ ] CHK012 Các điểm chạm chờ chủ tính năng khác có câu hỏi và giả định mặc định: chọn nước cho gói mô phỏng và giấy phép dữ liệu đơn vị hành
  chính chờ Vai A; người duyệt gói `VN` và chép duyệt của F16 chờ Vai A và chủ F16; giá trị `ProposedAction` và `in_territory` chờ chủ F01;
  trường `locale_pack` chờ chủ F02; số hai luật mới và `reason_code` chờ chủ F18; mẫu theo ngôn ngữ chờ chủ F16; hai vai mới chờ chủ F26; lời
  nhắc theo ngôn ngữ chờ chủ F37; `data_rules` cho đánh giá tác động chờ chủ F28; cờ diễn tập chờ chủ F35; bot hỏi ngôn ngữ chờ chủ F30; bảng
  từ của gộp trùng chờ chủ F09?
  - Tự rà: đạt; data-model.md mục 3 (22 dòng) và mục 7 (8 hành động); research.md Q1 (T126), Q2 (T129), Q3 (T089), Q4 (T030, T081), Q5 (T016),
    Q6 (T082, T102), Q7 (T053), Q8 (T018), Q9 (T069, T095), Q10 (T107), Q11 (T096), Q12 (T115), Q13 (T028); mỗi câu ghi cách làm trong lúc chờ:
    tên luật tạm `POL-LOCALE-ACT`, `POL-DATA-XFER`, mã gói ghi vào `payload` tới khi có trường, giữ `body_vi` và `in_vietnam` làm bí danh, cây
    tổng hợp cho gói mô phỏng.
- [ ] CHK013 F43 dùng lại, không viết lại: bộ mẫu dữ liệu và POL-002 của F16, F18; chuẩn hóa và che số của F06; quy tắc trích xuất của F07; giải
  địa chỉ của F08; gộp trùng của F09; CAP và báo cáo của F17; bộ chạy đánh giá của F24; bảng quyền của F26; phòng diễn tập và bản giả lập kênh
  của F35; hàm băm chuẩn hóa và chạy bóng của F37?
  - Tự rà: đạt; plan.md "Phụ thuộc chính" và bảng "Mã hiện có liên quan"; mỗi chỗ sửa vào mã của tính năng khác là một việc riêng ghi "thay đổi
    ở Fxx" (T016, T018, T026–T031, T052–T054, T058–T060, T068, T069, T071, T081, T085, T096, T102, T107, T113, T115). Gói không thay luật: bảng
    từ khóa tính mạng của gói `VN` sinh từ đúng hằng số đang dùng (research.md R-04).
- [ ] CHK014 Gộp mã F43 không đổi hành vi của bản Việt Nam: gói mặc định là `VN` phiên bản 1; ba lớp đối chiếu xanh trước khi xóa hằng số; phát
  lại S1 cho cùng chỉ số và cùng từng quyết định?
  - Tự rà: đạt; data-model.md mục 8 (`CUUNAN_LOCALE_PACK` mặc định `data/locales/VN/1`); research.md R-04; SC-001; T021, T024 (`--check` trong
    CI), T035 (xóa hằng số ở một commit riêng sau khi ba lớp xanh); quickstart.md mục 1 và mục 3.
- [ ] CHK015 Gói mô phỏng chỉ chạy ở phòng diễn tập của F35 và trình phát lại; phòng diễn tập chọn gói lúc khởi động, không qua kích hoạt; lần
  chặn chuyển dữ liệu của gói mô phỏng thử bằng trình phát lại vì phòng diễn tập từ chối cấu hình mô hình đám mây?
  - Tự rà: đạt; trường hợp biên "Phòng diễn tập (F35)"; research.md R-21, R-24; contracts/activation-and-approval.md mục 2 (`KIND_NOT_ALLOWED`
    cho mọi chế độ) và mục 3; contracts/locale-pack.md mục 5 bước 6; T132; quickstart.md mục 4 và mục 8.

## An toàn và dữ liệu cá nhân

- [ ] CHK016 Lưới an toàn không yếu đi ở nước khác: bảng từ khóa tính mạng của mọi ngôn ngữ chạy trên mọi tin; thiếu bảng thì không kích hoạt
  được; cổng đỏ khi một ca tính mạng không nhận sàn P1; thu hồi duyệt không gỡ bảng tính mạng đang chạy?
  - Tự rà: đạt; Clarifications (câu thứ năm, thứ bảy); AC-F43-03, AC-F43-14, AC-F43-18, AC-F43-22; research.md R-07, R-20, R-22;
    contracts/activation-and-approval.md mục 1, 2; T062, T068, T073, T077.
- [ ] CHK017 Luật dữ liệu chặn trước khi gửi: không có kết nối khi luật cấm; vùng của nhà cung cấp không khai báo coi như nước ngoài; nhật ký
  chặn không mang văn bản tin; gói Việt Nam giữ đúng hành vi hôm nay (chỉ văn bản đã che rời máy)?
  - Tự rà: đạt; Clarifications (câu thứ tám); AC-F43-05, AC-F43-23, AC-F43-24, AC-F43-25; SC-004; research.md R-18; contracts/data-transfer.md;
    T097, T098, T099, T101, T102, T103.
- [ ] CHK018 Duyệt của đối tác không giả được: duyệt gắn với mã băm của nội dung; người soạn không tự duyệt; kích hoạt cần người thứ hai; lần
  vận hành đầu ngoài Việt Nam cần chữ ký của đối tác; nhập duyệt phải khớp nhật ký chuỗi băm?
  - Tự rà: đạt; Clarifications (câu thứ sáu); AC-F43-19, AC-F43-20, AC-F43-29; research.md R-19, R-21; contracts/activation-and-approval.md mục 1,
    3; contracts/locale-cli.md mục 5.
- [ ] CHK019 Dữ liệu cá nhân mới có chỗ lưu, người xem và quy tắc gửi ra nước ngoài: ngôn ngữ của khóa liên lạc (có thể gợi ý dân tộc), tên người
  duyệt và tổ chức, văn bản tin bằng ngôn ngữ khác, bộ ca của đối tác?
  - Tự rà: đạt; bảng "Dữ liệu cá nhân" (4 dòng); ngôn ngữ lưu theo khóa liên lạc đã băm; research.md R-09; data-model.md mục 2.9.

## Sẵn sàng cho plan

- [ ] CHK020 Đủ thông tin để chọn định dạng gói và cách băm, cách sinh gói Việt Nam và đối chiếu, cách chạy lưới an toàn nhiều ngôn ngữ, chuỗi
  giao diện, mẫu tin và độ dài tin nhắn ngắn, CAP, địa chỉ, lãnh thổ, số điện thoại, luật dữ liệu, duyệt, cổng, kích hoạt hai pha, gói thử và
  gói mô phỏng, cách kiểm thử mà không phải hỏi lại?
  - Tự rà: đạt; research.md R-01…R-28 trả lời; chọn nước cho gói mô phỏng, giấy phép dữ liệu và các điểm chạm là câu hỏi Q1…Q13, không đổi spec;
    khi chưa có câu trả lời, mỗi câu có cách làm trong lúc chờ.
- [ ] CHK021 Mọi story ở GĐ2+, chạy được trên một máy không mạng?
  - Tự rà: đạt; bảy story gắn `[GĐ2+]`; mục "Hành vi theo chế độ vận hành" (OFFLINE: gói nạp từ đĩa, không lời gọi nào ra ngoài); trường hợp biên
    "Mất mạng (OFFLINE)"; fixture `no_network` trong kiểm thử (quickstart.md mục 1).

## Ghi chú (Notes)

- Spec được viết ngày 10/12/2026 sau khi đọc mã ở commit 8f7b37a, đề án mục 2.6 và mục 10.7, `docs/tong-the/05-lo-trinh.md`,
  `docs/tong-the/06-phan-cong.md` (PR #22), spec F06, F07, F08, F09, F24, F28 (PR #20), F17 (PR #9), F16 (PR #24), F41 (PR #33), F01, F02, F18
  (PR #17, #18, #19), F05 (PR #23), F26 (PR #11), F35 (PR #39), F36 (PR #44), F37 (PR #51), F42 (PR #52), và tài liệu hiện hành của next-intl,
  phonenumbers, Babel.
- Bộ kiểm `python tools/check_specs.py --strict specs/043-asean-localisation` cần bản có nhãn `[GĐ2+]` (PR #29).
