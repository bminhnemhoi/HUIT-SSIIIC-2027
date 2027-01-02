# Danh sách kiểm chất lượng đặc tả (Checklist): F30 — Zalo OA, mẫu tin chủ động, Mini App, SMS hai chiều

**Mục đích (Purpose)**: kiểm spec đủ, rõ, đo được và nhất quán trước khi lập plan và tasks
**Ngày tạo (Created)**: 2026-12-11
**Tính năng (Feature)**: [spec.md](../spec.md)

**Người sở hữu (Review Ownership)**: Tiến (chủ F30 theo #2) rà, Vai A duyệt. Chỉ đánh `[x]` khi người duyệt xác nhận.
**Ý nghĩa ô đánh dấu (Marker Semantics)**: `[x]` nghĩa là yêu cầu đã được rà và đạt chất lượng; KHÔNG có nghĩa là mã đã làm xong.

Mọi ô để trống chờ người duyệt. Dưới mỗi mục là ghi chú tự rà của người viết (11/12/2026).

## Chất lượng nội dung

- [ ] CHK001 Spec không nêu tên công nghệ, khung phần mềm hay đường dẫn mã ngoài mục "Hiện trạng"?
  - Tự rà: đạt; bộ kiểm `--strict` không báo S-TECH. Tên kênh của nhà cung cấp (Zalo Official Account, mẫu ZBS, Mini App) là tên sản
    phẩm người dân dùng, không phải công nghệ nội bộ; tên gói, thuật toán ký, biến cấu hình chỉ nằm ở plan.md, research.md,
    data-model.md và contracts/.
- [ ] CHK002 Spec tập trung vào giá trị cho người dân và cán bộ trực, đọc được bởi người không làm kỹ thuật?
  - Tự rà: đạt; mỗi story mở bằng một cảnh (bà Lan nhắn tài khoản chính thức lúc nước lên, tin "đội đang tới" lúc 2 giờ sáng, ông Ba
    nhắn SMS bằng máy phím bấm, khóa truy cập hết hạn lúc 3 giờ sáng) và "Vì sao ưu tiên này" nói bằng hậu quả (đội tới nhà không có
    người, mẫu chưa duyệt bị nhà cung cấp chặn, người kẹt không biết đội đang tới).
- [ ] CHK003 Đủ mọi mục bắt buộc của mẫu dự án?
  - Tự rà: đạt; bộ kiểm không báo thiếu mục.

## Đầy đủ yêu cầu

- [ ] CHK004 Không còn điểm đánh dấu cần làm rõ; bảy câu hỏi đã trả lời ở "Phiên 2026-12-11"?
  - Tự rà: đạt; trả lời trong cửa sổ bằng gì; ngoài cửa sổ và ngoài khung giờ thì sao; ai nộp và theo dõi mẫu ZBS; ghim vị trí gắn vào
    phiếu nào; SMS có cú pháp bắt buộc không; xếp lại hàng theo gì khi bị giới hạn; demo khi chưa có tài khoản thật.
- [ ] CHK005 Sáu tiêu chí của F30 ở `docs/FEATURES.md` mục 3 có mặt với mã AC-F30-01…06?
  - Tự rà: đạt; chép nguyên văn, kể cả ngưỡng 60 giây có `[Mục tiêu]`; chỉ thêm ghi chú "tiêu chí N của danh mục".
- [ ] CHK006 Mỗi yêu cầu chức năng FR-001…012 kiểm được và dẫn tới ít nhất một AC?
  - Tự rà: đạt; mỗi FR ghi AC trong ngoặc; 28 AC đều được ít nhất một FR dẫn tới.
- [ ] CHK007 Tiêu chí thành công đo được, không nêu công nghệ, con số chưa đo có `[Mục tiêu]`?
  - Tự rà: đạt; SC-001…006 gắn `[Mục tiêu]`; SC-006 chỉ yêu cầu đo theo từng tuyến trong thí điểm, ghi kèm mã commit, không đặt ngưỡng.
- [ ] CHK008 Trường hợp biên có người dân nhắn hai kênh cho một việc, tin `TT` của đội trên số chung, câu trả lời ngắn qua SMS, SMS
  chia phần, người dân chặn tài khoản chính thức, mã ghim bị chia sẻ, sự kiện lạ, phát lại và diễn tập, đổi câu chữ mẫu giữa mùa bão?
  - Tự rà: đạt; 9 trường hợp biên.
- [ ] CHK009 Có kịch bản cho các rủi ro chính: tin giả qua webhook, tin trùng khi nhà cung cấp gửi lại, mất tin khi xử lý lỗi, tin
  chủ động bằng mẫu chưa duyệt, người khác gắn vị trí vào phiếu không phải của mình, tin SMS sai luật, bỏ tin khi bị giới hạn tốc độ,
  lộ khóa bí mật, kênh hỏng mà không ai biết?
  - Tự rà: đạt; AC-F30-01, AC-F30-02, AC-F30-08, AC-F30-03 và AC-F30-13, AC-F30-15, AC-F30-21, AC-F30-06, AC-F30-27, AC-F30-26.
- [ ] CHK010 Phạm vi có ranh giới rõ với F05 (luồng xử lý tin), F16 (câu chữ mẫu, hàng tin ra), F18 (luật), F31 (voicebot), F32
  (điểm danh theo vùng), F36 (tổng đài 113)?
  - Tự rà: đạt; Tóm tắt ghi "F30 không đổi luồng xử lý tin, không đổi câu chữ mẫu và không tự cho phép tin nào"; mục "Ngoài phạm vi"
    liệt kê phần còn lại.

## Nhất quán với tính năng khác

- [ ] CHK011 Tin vào đi qua `accept` của F05 với khóa idempotency, không có đường tin thứ hai; không đổi enum kênh của F01?
  - Tự rà: đạt; contracts/inbound-endpoints.md bước 5; ứng dụng nhỏ mang kênh `zalo`, nguồn ghi trong `source_ref` (research.md R-07).
- [ ] CHK012 Câu trả lời ngắn qua SMS (của F16) và câu trả lời điểm danh (của F32) không bị F30 biến thành phiếu mới?
  - Tự rà: đạt; FR-008 và trường hợp biên mới; `accept` gọi bộ định tuyến câu trả lời ngắn của F16 trước khi đưa vào hàng
    (contracts/reply-router.md của F16); kiểm ở `test_short_reply_routed_not_new_ticket` (T043).
- [ ] CHK013 Tin ra dùng câu chữ và phiên bản mẫu của F16, trường `sms` không dấu ≤ 160 ký tự theo luật SMS của F05?
  - Tự rà: đạt; mẫu ZBS khóa theo (mã, phiên bản) của F16 (data-model.md mục 2.3); AC-F30-21.
- [ ] CHK014 Luật tuyến ZBS mới không tự đánh số trùng danh mục của F18?
  - Tự rà: đạt; T029 ghi "số luật do chủ F18 cấp, F30 không tự đánh số".
- [ ] CHK015 Thứ tự đọc trên số SMS chung khớp với bộ đọc `TT` của F29?
  - Tự rà: đạt; T048; bộ đọc của F29 chỉ nhận số đã đăng ký cho đội, mọi tin khác vào cổng (spec F29, contracts/sms-status.md).

## An toàn và dữ liệu cá nhân

- [ ] CHK016 Số điện thoại và mã người dùng chỉ ở kho liên lạc, nhật ký chỉ có băm, chỉ tới nhà cung cấp trong nước theo thỏa thuận
  xử lý dữ liệu?
  - Tự rà: đạt; bảng "Dữ liệu cá nhân"; data-model.md mục 5 ghi payload không có số thô; thỏa thuận là câu hỏi Q4 chờ Vai A và F28.
- [ ] CHK017 Khóa bí mật không lộ qua nhật ký, tin lỗi hay giao diện; xoay khóa không mất sự kiện?
  - Tự rà: đạt; FR-012; AC-F30-27; contracts/send-routing.md mục 4 ghi khóa không bao giờ có trong trả về.
- [ ] CHK018 Kêu cứu không bao giờ cần định danh hay quyền vị trí trên mọi kênh?
  - Tự rà: đạt; AC-F30-17, AC-F30-18; "Ngoài phạm vi" ghi định danh điện tử không bao giờ là điều kiện kêu cứu.

## Sẵn sàng cho plan

- [ ] CHK019 Đủ thông tin để chọn cách nhận kiểu đẩy, kiểm chữ ký, chọn tuyến, giữ hàng theo hạn mức và bật kênh thật mà không phải
  hỏi lại?
  - Tự rà: đạt; research.md R-01…R-12 trả lời; công thức chữ ký chính thức là điểm duy nhất còn đối chiếu bằng tài liệu (T002), không
    đổi spec.
- [ ] CHK020 Mọi story ở GĐ2+, mọi kết nối ra ngoài có bản giả lập ghi "mô phỏng" và cùng bộ kiểm thử hợp đồng với bản thật?
  - Tự rà: đạt; bảy story gắn `[GĐ2+]`; AC-F30-05, AC-F30-22, AC-F30-23; contracts/channel-contract.md.

## Ghi chú (Notes)

- Spec được viết ngày 11/12/2026 sau khi đọc mã ở commit dace1a6, spec F05 (PR #23), F16 (PR #24), F29 (PR #34) và F32 (PR #26).
- Bộ kiểm `python tools/check_specs.py --strict specs/030-zalo-oa-sms` cần bản có nhãn `[GĐ2+]` (PR #29).
