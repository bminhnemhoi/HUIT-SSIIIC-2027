# Danh sách kiểm chất lượng đặc tả (Checklist): F33 — Trung tâm điều hành tỉnh

**Mục đích (Purpose)**: kiểm spec đủ, rõ, đo được và nhất quán trước khi lập plan và tasks
**Ngày tạo (Created)**: 2026-12-11
**Tính năng (Feature)**: [spec.md](../spec.md)

**Người sở hữu (Review Ownership)**: Tiến (chủ F33 theo #2) rà, Vai A duyệt. Chỉ đánh `[x]` khi người duyệt xác nhận.
**Ý nghĩa ô đánh dấu (Marker Semantics)**: `[x]` nghĩa là yêu cầu đã được rà và đạt chất lượng; KHÔNG có nghĩa là mã đã làm xong.

Mọi ô để trống chờ người duyệt. Dưới mỗi mục là ghi chú tự rà của người viết (11/12/2026).

## Chất lượng nội dung

- [ ] CHK001 Spec không nêu tên công nghệ, khung phần mềm hay đường dẫn mã ngoài mục "Hiện trạng"?
  - Tự rà: đạt; bộ kiểm `--strict` không báo S-TECH. Tên lưới ô lục giác, chính sách hàng của cơ sở dữ liệu, biến cấu hình và tên tệp
    chỉ nằm ở plan.md, research.md, data-model.md và contracts/.
- [ ] CHK002 Spec tập trung vào giá trị cho cán bộ tỉnh, chỉ huy tỉnh và chỉ huy xã, đọc được bởi người không làm kỹ thuật?
  - Tự rà: đạt; mỗi story mở bằng một cảnh (chị Mai nhận nhầm đường dẫn sự vụ của tỉnh khác, đêm 19/11 các ô đỏ dần ở phía đông và
    ba sự vụ chỉ ghi "Tây Hòa", xã Hòa Thịnh hết xuồng cho hộ có cụ già nằm liệt, ba giờ sáng xã Hòa Mỹ mất kết nối, chỉ huy tỉnh hỏi
    "nếu ca nô số 1 rút thì sao", sáu giờ sáng đổi ca, văn phòng thường trực cần số liệu lúc 8 giờ) và "Vì sao ưu tiên này" nói bằng
    hậu quả (lộ dữ liệu của người dân, sự vụ không thuộc bàn trực nào, người chỉ huy xã phải gọi điện giữa lúc bận nhất, hai nơi cùng
    giao một đội, việc rơi rụng lúc đổi ca).
- [ ] CHK003 Đủ mọi mục bắt buộc của mẫu dự án?
  - Tự rà: đạt; bộ kiểm không báo thiếu mục.

## Đầy đủ yêu cầu

- [ ] CHK004 Không còn điểm đánh dấu cần làm rõ; chín câu hỏi đã trả lời ở "Phiên 2026-12-11"?
  - Tự rà: đạt; cách tính tỷ lệ P1 chưa có người nhận và ngưỡng quá tải; tỉnh được ghi những gì; tiếp quản cho làm gì, ai bấm, khi nào
    kết thúc; khi nào là mất kết nối; đề nghị hỗ trợ đi đâu và tỉnh trả lời thế nào; sự vụ không rõ xã ai giữ; what-if chạy trên dữ
    liệu nào; cấp quốc gia nhận gì; demo và kiểm thế nào khi chưa có tỉnh thật.
- [ ] CHK005 Sáu tiêu chí của F33 ở `docs/FEATURES.md` mục 3 có mặt với mã AC-F33-01…06?
  - Tự rà: đạt; chép nguyên văn (đã so khớp sau khi gộp khoảng trắng); chỉ thêm ghi chú "tiêu chí N của danh mục".
- [ ] CHK006 Mỗi yêu cầu chức năng FR-001…015 kiểm được và dẫn tới ít nhất một AC?
  - Tự rà: đạt; mỗi FR ghi AC trong ngoặc; 31 AC đều được ít nhất một FR dẫn tới.
- [ ] CHK007 Tiêu chí thành công đo được, không nêu công nghệ, con số chưa đo có `[Mục tiêu]`?
  - Tự rà: đạt; SC-001…007 gắn `[Mục tiêu]`; SC-007 chỉ yêu cầu đo các khoảng thời gian trong diễn tập, ghi kèm mã commit, không đặt
    ngưỡng.
- [ ] CHK008 Trường hợp biên có cán bộ được giao hai tỉnh, sự vụ và người báo ở hai tỉnh khác nhau, hai chỉ huy cùng bấm tiếp quản, xã
  mất kết nối khi đang có đề nghị chờ, đề nghị cho sự vụ không phải P1, đội của tỉnh đang làm ở xã khác, cây hành chính đổi giữa mùa,
  what-if trên trạng thái lớn, phát lại và diễn tập, chính tỉnh mất kết nối?
  - Tự rà: đạt; 10 trường hợp biên.
- [ ] CHK009 Có kịch bản cho các rủi ro chính: đọc chéo tỉnh, lộ sự tồn tại của sự vụ qua câu trả lời từ chối, tỉnh tự ý ghi vào bàn
  trực xã, tự khai phạm vi, đề nghị hỗ trợ không ai nhận, người duyệt sai cấp, tiếp quản khi xã vẫn có kết nối, tiếp quản tự đổi theo
  đường truyền, hai nơi cùng giao một đội, what-if làm đổi dữ liệu thật hay bị duyệt nhầm, bản tổng quan lọt dữ liệu cá nhân?
  - Tự rà: đạt; AC-F33-01, AC-F33-07, AC-F33-08, AC-F33-09, AC-F33-16, AC-F33-18, AC-F33-20, AC-F33-21, AC-F33-23, AC-F33-05 và
    AC-F33-27, AC-F33-06 và AC-F33-30.
- [ ] CHK010 Phạm vi có ranh giới rõ với F11 (xếp ưu tiên), F14 (bộ giải, cổng duyệt), F34 (nút biên, hợp nhất), F36 (liên thông),
  điều phối liên tỉnh?
  - Tự rà: đạt; Tóm tắt ghi F33 không thêm trạng thái sự vụ, không xếp lại ưu tiên (F11) và không viết bộ giải mới (F14); xung đột
    vào hàng của F34; mục "Ngoài phạm vi" liệt kê màn riêng cấp quốc gia, liên tỉnh (GĐ4), liên thông 112 và 113 (F36), tỉnh xếp lại
    mức ngoài tiếp quản, what-if tự áp dụng.

## Nhất quán với tính năng khác

- [ ] CHK011 Tỉnh không có đường thứ hai để đổi trạng thái sự vụ: điều đội qua cùng bộ giải và điểm duyệt của F14, trả về hàng chờ
  bằng lệnh của F13?
  - Tự rà: đạt; mục "Trạng thái nghiệp vụ chạm tới"; research.md R-08; T050, T053; AC-F33-17 (tỉnh trả lại không đổi trạng thái).
- [ ] CHK012 Vai mới và dòng quyền mới chờ chủ F26 đồng ý; tập vai chỉ huy của I1 và POL-004 chờ chủ F01, F18?
  - Tự rà: đạt; data-model.md mục 3; T019 (câu hỏi Q3), T051 (câu hỏi Q4); Q3, Q4 ghi giả định khi chưa có đồng ý: màn tỉnh chỉ chạy
    trên bản mô phỏng và chỉ xem.
- [ ] CHK013 Luật kết nối dùng chung với F19 (ba nhịp) và hợp đồng nhịp do F33 viết trước để F34 làm theo?
  - Tự rà: đạt; Clarifications; research.md R-09; contracts/commune-link.md; câu hỏi Q7 cho chủ F34.
- [ ] CHK014 Hai luật chính sách mới không tự đánh số trùng danh mục của F18?
  - Tự rà: đạt; T052, T099 ghi "số luật do chủ F18 cấp, F33 không tự đánh số".
- [ ] CHK015 Bật nhịp thật của nút biên dùng đúng cách bật có điều kiện của F30 (báo cáo bộ kiểm thử hợp đồng trùng mã commit)?
  - Tự rà: đạt; contracts/commune-link.md mục 4; T065, T073.

## An toàn và dữ liệu cá nhân

- [ ] CHK016 Bản ghi từ chối đọc không chứa dữ liệu sự vụ, chỉ có băm của mã bị đọc?
  - Tự rà: đạt; FR-002; AC-F33-07; data-model.md mục 7 ghi băm HMAC.
- [ ] CHK017 Bản tổng quan quốc gia chỉ có số đếm, chặn trường lạ, kiểm danh sách trường cấm và quét giá trị trước khi xuất?
  - Tự rà: đạt; FR-015; AC-F33-06, AC-F33-30, AC-F33-31; research.md R-14 (ba lớp).
- [ ] CHK018 Cán bộ tỉnh chỉ xem số liên lạc của người dân khi đang tiếp quản; what-if và bàn giao ca không đưa dữ liệu ra ngoài tỉnh?
  - Tự rà: đạt; bảng "Dữ liệu cá nhân"; contracts/tenancy-scope.md mục 3, 4.

## Sẵn sàng cho plan

- [ ] CHK019 Đủ thông tin để chọn cách lọc phạm vi, lưới bản đồ nhiệt, quy tắc quá tải, nguồn nhịp và cách chạy what-if mà không phải
  hỏi lại?
  - Tự rà: đạt; research.md R-01…R-16 trả lời; danh sách đội, quy chế tiếp quản và ngưỡng của tỉnh thí điểm là câu hỏi Q1, Q2, Q6 cho
    đợt 2, không đổi spec.
- [ ] CHK020 Mọi story ở GĐ2+, kết nối của xã có bản mô phỏng ghi "mô phỏng" và cùng bộ kiểm thử hợp đồng với nhịp thật?
  - Tự rà: đạt; bảy story gắn `[GĐ2+]`; AC-F33-24; contracts/commune-link.md.

## Ghi chú (Notes)

- Spec được viết ngày 11/12/2026 sau khi đọc mã ở commit dace1a6, spec F01 (PR #17), F26 (PR #11), F19 (PR #10), F12, F13, F14,
  F08, F23 (PR #20) và F40 (PR #30).
- Bộ kiểm `python tools/check_specs.py --strict specs/033-province-command` cần bản có nhãn `[GĐ2+]` (PR #29).
