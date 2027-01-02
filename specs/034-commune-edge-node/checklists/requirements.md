# Danh sách kiểm chất lượng đặc tả (Checklist): F34 — Nút biên cấp xã

**Mục đích (Purpose)**: kiểm spec đủ, rõ, đo được và nhất quán trước khi lập plan và tasks
**Ngày tạo (Created)**: 2026-12-11
**Tính năng (Feature)**: [spec.md](../spec.md)

**Người sở hữu (Review Ownership)**: Tiến (chủ F34 theo #2) rà, Vai A duyệt. Chỉ đánh `[x]` khi người duyệt xác nhận.
**Ý nghĩa ô đánh dấu (Marker Semantics)**: `[x]` nghĩa là yêu cầu đã được rà và đạt chất lượng; KHÔNG có nghĩa là mã đã làm xong.

Mọi ô để trống chờ người duyệt. Dưới mỗi mục là ghi chú tự rà của người viết (11/12/2026).

## Chất lượng nội dung

- [ ] CHK001 Spec không nêu tên công nghệ, khung phần mềm hay đường dẫn mã ngoài mục "Hiện trạng"?
  - Tự rà: đạt; bộ kiểm `--strict` không báo S-TECH. Tên thư viện modem, thư viện kiểm thử thuộc tính, cách mã hóa ổ, biến cấu hình và
    tên tệp chỉ nằm ở plan.md, research.md, data-model.md và contracts/.
- [ ] CHK002 Spec tập trung vào giá trị cho cán bộ trực xã, chỉ huy xã, chỉ huy tỉnh, quản trị và kỹ thuật viên, đọc được bởi người
  không làm kỹ thuật?
  - Tự rà: đạt; mỗi story mở bằng một cảnh (đêm 19/11 trạm phát sóng gần xã Hòa Thịnh mất điện, sau mười tiếng mất mạng nút có 500 sự
    kiện chưa đồng bộ, tỉnh và chị Hạnh cùng giao ca nô Z, nút đặt trong phòng ai cũng vào được, nút bị nước vào lúc chuyển chỗ, mạng dữ
    liệu mất nhưng tin nhắn vẫn còn, trước mùa mưa anh Khoa mở màn "Máy trạm tại xã") và "Vì sao ưu tiên này" nói bằng hậu quả (xã
    không nhận được tin kêu cứu đúng lúc cần nhất, sự vụ mất hoặc lặp sau khi nối lại, một bên bị ghi đè âm thầm, lộ dữ liệu của xã khác
    khi mất máy, xã nằm chờ máy mới nhiều giờ, người dân không có cách nào báo tin).
- [ ] CHK003 Đủ mọi mục bắt buộc của mẫu dự án?
  - Tự rà: đạt; bộ kiểm không báo thiếu mục.

## Đầy đủ yêu cầu

- [ ] CHK004 Không còn điểm đánh dấu cần làm rõ; chín câu hỏi đã trả lời ở "Phiên 2026-12-11"?
  - Tự rà: đạt; ai ghi dữ liệu của xã ở mỗi chế độ; tin tới máy chủ cho xã đang ghi tại nút; ai quyết bản cuối khi nối lại; "vi phạm"
    gồm những gì; sự vụ hiện thế nào khi xung đột còn mở; ai xử lý xung đột; nút lên lại ONLINE thế nào; nút biết mình là của xã nào và
    khi hỏng thì sao; kiểm và demo thế nào khi chưa có xã thí điểm.
- [ ] CHK005 Sáu tiêu chí của F34 ở `docs/FEATURES.md` mục 3 có mặt với mã AC-F34-01…06?
  - Tự rà: đạt; chép nguyên văn (đã so khớp sau khi gộp khoảng trắng); chỉ thêm ghi chú "tiêu chí N của danh mục".
- [ ] CHK006 Mỗi yêu cầu chức năng FR-001…015 kiểm được và dẫn tới ít nhất một AC?
  - Tự rà: đạt; mỗi FR ghi AC trong ngoặc; 29 AC đều được ít nhất một FR dẫn tới (đã kiểm bằng script).
- [ ] CHK007 Tiêu chí thành công đo được, không nêu công nghệ, con số chưa đo có `[Mục tiêu]`?
  - Tự rà: đạt; SC-001…007 gắn `[Mục tiêu]`; SC-007 (tự chủ ≥ 72 giờ) chỉ đo trong diễn tập và kiểm thử đồng hồ tăng tốc, ghi kèm mã
    commit.
- [ ] CHK008 Trường hợp biên có mất đường lên giữa một thao tác, nút OFFLINE mà máy chủ chưa biết, hai lần mất kết nối trước khi đồng
  bộ xong, tiếp quản của tỉnh còn hiệu lực khi nối lại, đồng hồ lệch, ổ đĩa gần đầy, mất điện đột ngột, xung đột không ai xử lý, mã
  sinh trên nút, phát lại và diễn tập, ứng dụng hiện trường khi xã OFFLINE?
  - Tự rà: đạt; 11 trường hợp biên.
- [ ] CHK009 Có kịch bản cho các rủi ro chính: mất hay áp dụng hai lần sự kiện, chuỗi băm bị sửa, tự chọn bên thắng, sự vụ trùng giữa
  máy chủ và nút, người xử lý sai vai, hai nơi cùng ghi, tự nâng chế độ, nút giữ hay gửi dữ liệu của xã khác, mã ghi danh dùng lại,
  nút bị thu hồi vẫn gửi lô, gói cài bị sửa, tin modem ngoài mẫu, bật modem thật thiếu kiểm, tin SMS lặp khi nối lại, lệch phiên bản?
  - Tự rà: đạt; AC-F34-02 và AC-F34-11, AC-F34-12, AC-F34-03 với AC-F34-15 và AC-F34-18, AC-F34-16, AC-F34-17, AC-F34-10, AC-F34-08,
    AC-F34-04 với AC-F34-19 và AC-F34-20, AC-F34-21, AC-F34-22, AC-F34-23, AC-F34-24, AC-F34-25, AC-F34-26, AC-F34-29.
- [ ] CHK010 Phạm vi có ranh giới rõ với F19 (chế độ), F01 (máy trạng thái), F02 (nhật ký), F14 (bộ giải), F27 (gói triển khai), F29
  (ứng dụng hiện trường), F33 (tỉnh tiếp quản)?
  - Tự rà: đạt; Tóm tắt ghi F34 không thêm trạng thái sự vụ, không viết lại máy trạng thái hay bộ giải, nút chạy cùng phần mềm với máy
    chủ; luật hạ và nâng chế độ là của F19; mục "Ngoài phạm vi" liệt kê đồng bộ trực tiếp giữa hai nút, tự hợp nhất "bên nào sau thì
    thắng", vô tuyến tầm xa và vệ tinh, nhiều nút cho một xã.

## Nhất quán với tính năng khác

- [ ] CHK011 Nút không có đường thứ hai để đổi trạng thái sự vụ: mọi thao tác và mọi cách xử lý xung đột đi qua máy trạng thái của F01
  và luật chính sách của thao tác được chọn?
  - Tự rà: đạt; mục "Trạng thái nghiệp vụ chạm tới"; research.md R-02, R-05; contracts/merge-rules.md; T037, T053; chuyển "thu hồi lệnh
    giao" chờ chủ F01 (Q6, T062), khi chưa có thì cách xử lý đó tắt kèm giải thích.
- [ ] CHK012 Dòng quyền mới, chủ thể loại nút và yêu cầu chuyển tiếp chờ chủ F26; mười một loại bản ghi `EDGE:*` chờ chủ F02?
  - Tự rà: đạt; data-model.md mục 3 và mục 7; Q4 (T107, T109), Q5 (T026, T053, T073, T096); Q4, Q5 ghi giả định khi chưa có đồng ý: điểm
    của F34 kiểm vai bằng danh tính demo, chuỗi của nút xuất và kiểm riêng.
- [ ] CHK013 Nhịp của nút là nhịp dò của F19 và khớp hợp đồng nhịp kết nối F33 đã viết (contracts/commune-link.md của F33)?
  - Tự rà: đạt; research.md R-07; Giả định ghi chu kỳ nhịp của F19 và cách đặt chu kỳ nhịp mong đợi của F33 bằng giá trị đó; hành vi
    "bộ theo dõi dò tiếp khi chính nó đã hạ" chờ chủ F19 (Q3, T014, T020).
- [ ] CHK014 F34 không thêm luật chính sách mới; chỉ dùng POL-001, POL-002, POL-004 của F18 và POL-013 của F19?
  - Tự rà: đạt; bảng "Hành động có hậu quả" và data-model.md mục 1; xử lý xung đột theo luật của thao tác được chọn.
- [ ] CHK015 Modem cục bộ là bộ nối kênh có bản giả lập ghi "mô phỏng", cùng bộ kiểm thử hợp đồng của F05 và bật thật qua cách bật có
  điều kiện của F30?
  - Tự rà: đạt; FR-014; AC-F34-25; contracts/local-modem.md; T092.

## An toàn và dữ liệu cá nhân

- [ ] CHK016 Nút chỉ nhận dữ liệu và tài khoản của xã mình; máy chủ từ chối sự kiện mang mã xã khác và ghi lại?
  - Tự rà: đạt; FR-011; AC-F34-04, AC-F34-19, AC-F34-20; research.md R-11.
- [ ] CHK017 Ổ dữ liệu của nút mã hóa, khóa riêng thu hồi được, mã ghi danh dùng một lần; nút bị thu hồi không gửi được lô?
  - Tự rà: đạt; FR-012, FR-013; AC-F34-21, AC-F34-22, AC-F34-23; research.md R-10, R-15; bảng "Dữ liệu cá nhân" (khóa riêng: không ai
    xem; máy chủ chỉ giữ phần kiểm).
- [ ] CHK018 Sự kiện đồng bộ chỉ đi qua kênh mã hóa giữa nút và máy chủ, không ai đọc trực tiếp ngoài bước hợp nhất, không gửi ra nước
  ngoài?
  - Tự rà: đạt; bảng "Dữ liệu cá nhân"; research.md R-01 (lô đi qua HTTPS, nút luôn là bên mở kết nối); contracts/sync-api.md mục 1
    (mọi yêu cầu của nút có chữ ký, kiểm trước mọi việc khác).

## Sẵn sàng cho plan

- [ ] CHK019 Đủ thông tin để chọn mô hình đồng bộ, cách bảo đảm đúng một lần, cách kiểm chuỗi băm, bảng phân loại khi hợp nhất, phạm vi
  dữ liệu xuống nút, cách ghi danh, modem và cách kiểm thử mà không phải hỏi lại?
  - Tự rà: đạt; research.md R-01…R-18 trả lời; xã thí điểm, phần cứng, modem và quy chế giữ máy là câu hỏi Q1, Q2, Q7, Q9 cho đợt 2,
    không đổi spec; dùng thư viện kiểm thử thuộc tính chờ cả đội duyệt (Q8), khi chưa duyệt thì kiểm thử đó bị bỏ qua có thông báo.
- [ ] CHK020 Mọi story ở GĐ2+, nút và đường truyền có bản mô phỏng ghi "mô phỏng", chạy được trên một máy?
  - Tự rà: đạt; bảy story gắn `[GĐ2+]`; Clarifications (hai tiến trình trên một máy nối qua bộ giả lập đường truyền); research.md R-16.

## Ghi chú (Notes)

- Spec được viết ngày 11/12/2026 sau khi đọc mã ở commit dace1a6, spec F01 (PR #17), F02, F19 (PR #10), F26 (PR #11), F18 (PR #19),
  F05, F14, F16, F27, F29 (PR #34), F30 (PR #35) và F33 (PR #37).
- Bộ kiểm `python tools/check_specs.py --strict specs/034-commune-edge-node` cần bản có nhãn `[GĐ2+]` (PR #29).
