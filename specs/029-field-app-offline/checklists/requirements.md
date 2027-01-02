# Danh sách kiểm chất lượng đặc tả (Checklist): F29 — Ứng dụng hiện trường ngoại tuyến

**Mục đích (Purpose)**: kiểm spec đủ, rõ, đo được và nhất quán trước khi lập plan và tasks
**Ngày tạo (Created)**: 2026-12-11
**Tính năng (Feature)**: [spec.md](../spec.md)

**Người sở hữu (Review Ownership)**: Tiến (chủ F29 theo #2) rà, Vai A duyệt. Chỉ đánh `[x]` khi người duyệt xác nhận.
**Ý nghĩa ô đánh dấu (Marker Semantics)**: `[x]` nghĩa là yêu cầu đã được rà và đạt chất lượng; KHÔNG có nghĩa là mã đã làm xong.

Mọi ô để trống chờ người duyệt. Dưới mỗi mục là ghi chú tự rà của người viết (11/12/2026).

## Chất lượng nội dung

- [ ] CHK001 Spec không nêu tên công nghệ, khung phần mềm hay đường dẫn mã ngoài mục "Hiện trạng"?
  - Tự rà: đạt; bộ kiểm `--strict` không báo S-TECH. Tên API của trình duyệt, kho lưu, thuật toán ký và mã hóa, tên gói chỉ nằm ở
    plan.md, research.md, data-model.md và contracts/.
- [ ] CHK002 Spec tập trung vào giá trị cho đội cứu hộ và cán bộ trực, đọc được bởi người không làm kỹ thuật?
  - Tự rà: đạt; mỗi story mở bằng một cảnh ở hiện trường (ca nô mất sóng, đội bị giao lại, đội im lặng giữa dòng nước) và "Vì sao
    ưu tiên này" nói bằng hậu quả (sự vụ treo, đóng sai sự vụ còn người kẹt, đội gặp nạn không ai biết).
- [ ] CHK003 Đủ mọi mục bắt buộc của mẫu dự án?
  - Tự rà: đạt; bộ kiểm không báo thiếu mục.

## Đầy đủ yêu cầu

- [ ] CHK004 Không còn điểm đánh dấu cần làm rõ; bảy câu hỏi đã trả lời ở "Phiên 2026-12-11"?
  - Tự rà: đạt; ứng dụng cài từ trình duyệt hay ứng dụng nhỏ; thao tác tính theo giờ nào; khi nào là xung đột; ai xử lý; vệt vị trí
    ghi khi nào, giữ bao lâu; cảnh báo im lặng làm gì; cú pháp SMS.
- [ ] CHK005 Sáu tiêu chí của F29 ở `docs/FEATURES.md` mục 3 có mặt với mã AC-F29-01…06?
  - Tự rà: đạt; chép nguyên văn, kể cả ngưỡng 30 phút có `[Mục tiêu]`; chỉ thêm ghi chú "tiêu chí N của danh mục".
- [ ] CHK006 Mỗi yêu cầu chức năng FR-001…011 kiểm được và dẫn tới ít nhất một AC?
  - Tự rà: đạt; mỗi FR ghi AC trong ngoặc; 26 AC đều được ít nhất một FR dẫn tới.
- [ ] CHK007 Tiêu chí thành công đo được, không nêu công nghệ, con số chưa đo có `[Mục tiêu]`?
  - Tự rà: đạt; SC-001…006 gắn `[Mục tiêu]`; SC-006 chỉ yêu cầu đo trước và sau trong diễn tập thí điểm, ghi kèm mã commit.
- [ ] CHK008 Trường hợp biên có hai máy cùng đội, thao tác vượt bước, đồng hồ máy sai, mất mạng lâu, đổi đội trưởng giữa ca, xã
  OFFLINE với nút biên, tin kêu cứu tình cờ mở đầu bằng "TT", phát lại và diễn tập?
  - Tự rà: đạt; 8 trường hợp biên.
- [ ] CHK009 Có kịch bản cho các rủi ro chính: mất thao tác, ghi nhận hai lần, tự chọn bên thắng, đội gặp nạn không ai biết, lộ số
  liên lạc khi mất máy, người lạ đổi trạng thái bằng SMS, tin kêu cứu bị nuốt, nâng cấp làm mất hàng?
  - Tự rà: đạt; AC-F29-01, AC-F29-07, AC-F29-02, AC-F29-03, AC-F29-19, AC-F29-22 (cả hai ý), AC-F29-26.
- [ ] CHK010 Phạm vi có ranh giới rõ với F15 (thẻ, bốn nút, mốc "Đã tới"), F23 (tuyến tránh ngập), vô tuyến tầm xa, thiết bị bay và
  ứng dụng từ cửa hàng?
  - Tự rà: đạt; Tóm tắt ghi "F29 không thay F15"; mục "Ngoài phạm vi" liệt kê phần còn lại.

## Nhất quán với tính năng khác

- [ ] CHK011 Thao tác áp vào sự vụ đi qua đường chuyển trạng thái của F01 và F15, không thêm trạng thái sự vụ?
  - Tự rà: đạt; bảng "Trạng thái nghiệp vụ chạm tới" chỉ dùng chuyển của F15; "Đã tới" là mốc, không phải trạng thái; plan ghi điểm
    chạm duy nhất là `team_update` (T016).
- [ ] CHK012 SMS trạng thái khớp bộ nối SMS và luật tin ra của F05: không dấu, tối đa 160 ký tự, có bản giả lập?
  - Tự rà: đạt; contracts/sms-status.md dẫn AC-F05-14 và `FakeSmsGateway`; tiền tố `[MO PHONG]` không dấu để cổng giả lập không từ
    chối.
- [ ] CHK013 Ảnh và thao tác trùng kết quả vào sổ bằng chứng của F10 với đúng loại bằng chứng đã có?
  - Tự rà: đạt; dùng loại `anh` và `doi_hien_truong` đã có trong mã (mục Hiện trạng).
- [ ] CHK014 Luật chính sách mới cho tin trả lời đội không tự đánh số trùng danh mục của F18?
  - Tự rà: đạt; T068 ghi "số luật do chủ F18 cấp"; POL-007 đến POL-012 đã có chủ ở các spec khác.

## An toàn và dữ liệu cá nhân

- [ ] CHK015 Số liên lạc chỉ có trên máy đội đang được giao, được mã hóa, bị xóa khi đóng, giao lại, thu hồi?
  - Tự rà: đạt; FR-009; AC-F29-05, AC-F29-18, AC-F29-19, AC-F29-20; research.md R-10 ghi rõ giới hạn của cách mã hóa trên máy.
- [ ] CHK016 Vệt vị trí của thành viên đội có đồng ý, có hạn lưu, không vào nhật ký?
  - Tự rà: đạt; FR-006; bảng "Dữ liệu cá nhân"; hạn lưu là câu hỏi Q2 chờ Vai A, có giả định mặc định.
- [ ] CHK017 Cảnh báo im lặng và giới hạn ghi vị trí của trình duyệt được nói trung thực, không trình bày như theo dõi liên tục?
  - Tự rà: đạt; research.md R-07 ghi vệt có thể đứt khi màn hình tắt; cảnh báo chỉ nhắc gọi, không đổi trạng thái (AC-F29-03).

## Sẵn sàng cho plan

- [ ] CHK018 Đủ thông tin để chọn cách lưu trên máy, chống trùng, phân loại xung đột và danh tính máy mà không phải hỏi lại?
  - Tự rà: đạt; research.md R-01…R-11 trả lời; phép thử T002 là điểm duy nhất còn quyết bằng đo (mở lạnh khi mất mạng), không đổi
    spec.
- [ ] CHK019 Mọi story ở GĐ2+, mọi kết nối ra ngoài (SMS, ứng dụng nhỏ) có bản giả lập ghi "mô phỏng"?
  - Tự rà: đạt; bảy story gắn `[GĐ2+]`; AC-F29-06, AC-F29-25; contracts/field-action-contract.md chạy cùng bộ kiểm thử với bản giả
    lập.

## Ghi chú (Notes)

- Spec được viết ngày 11/12/2026 sau khi đọc mã ở commit dace1a6, spec F15 (PR #8), F05 (PR #23), F10 và F12 (PR #20).
- Bộ kiểm `python tools/check_specs.py --strict specs/029-field-app-offline` cần bản có nhãn `[GĐ2+]` (PR #29).
