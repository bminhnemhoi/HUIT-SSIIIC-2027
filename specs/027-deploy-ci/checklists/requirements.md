# Danh sách kiểm chất lượng yêu cầu (Checklist): F27 — Đóng gói, triển khai và CI

**Mục đích (Purpose)**: kiểm spec.md đã đủ, rõ, đo được, nhất quán trước khi lập plan và tasks
**Ngày tạo (Created)**: 2026-12-10
**Tính năng (Feature)**: [spec.md](../spec.md)

**Ghi chú**: danh sách sinh trong lần chạy specify và clarify ngày 10/12/2026 cho F27 (bản nháp do Minh chuẩn bị để Tiến dùng hoặc sửa).
**Người sở hữu (Review Ownership)**: người duyệt yêu cầu (Vai A). Chỉ đánh `[x]` khi người duyệt xác nhận tiêu chí chất lượng yêu cầu đã đạt.
**Ý nghĩa ô đánh dấu (Marker Semantics)**: `[x]` nghĩa là yêu cầu đã được rà và đạt chất lượng; KHÔNG có nghĩa là mã đã làm xong.

## Hiến pháp và cổng CC

- [ ] CHK001 Bảng "Hành động có hậu quả" có nêu vai trò phê duyệt và điểm dừng cho cả năm hành động vận hành (gộp mã, miễn giấy phép, đặt lại phiên, mang gói ra USB, đổi bảo vệ nhánh), và nói rõ tính năng không có tác dụng phụ ra người dân hay đội? (CC-01, CC-05)
- [ ] CHK002 Mục "Vai trò của LLM" có nói rõ F27 không gọi mô hình, CI chạy bằng bộ quy tắc và không cần khóa? (CC-04, CC-07)
- [ ] CHK003 Mọi bất biến trong bảng (AG7, AG6, AG8, I7, AG4) có ít nhất một kịch bản chấp nhận chứng minh, và nguyên tắc IX có AC riêng? (CC-11)
  - Tự rà: AG4 chỉ có AC-F27-12; nguyên tắc IX có AC-F27-02, AC-F27-08, AC-F27-15, AC-F27-18.
- [ ] CHK004 Lệnh đặt lại có nhất quán với I7 và quy trình "lưu trữ rồi bắt đầu chuỗi mới" của F02 (không xóa, không sửa bản ghi, có mã băm) ở FR, AC-F27-11 và bảng hành động? (CC-06)

## Dữ liệu cá nhân và OFFLINE

- [ ] CHK005 Mọi loại dữ liệu có thể nằm trên máy demo, trong gói, trên USB và trong kết quả CI có ghi nơi lưu, người được xem và có đi ra ngoài hay không? (CC-08)
- [ ] CHK006 Hành vi ở ONLINE, DEGRADED, OFFLINE có được mô tả cho cả gói và CI, và có nói rõ gói mặc định OFFLINE? (CC-07)
- [ ] CHK007 Yêu cầu "lỗi ghi bộ đệm không làm mất tin" (AC-F27-05) có đủ cụ thể để kiểm: tin vẫn có mã phiếu, nhãn `live` rồi `cached`, có cảnh báo vận hành, không trả "từ chối quyền"? (CC-07, CC-12)

## Kịch bản chấp nhận và số đo

- [ ] CHK008 Ba tiêu chí ở docs/FEATURES.md mục 3 có mặt với mã AC-F27-01 … AC-F27-03, giữ ngưỡng "≤ 10 phút", "3 lần liên tiếp" và số thứ tự tiêu chí?
  - Tự rà: chỉ thay tên công nghệ bằng lời nghiệp vụ; AC-F27-02 ghi rõ "tiêu chí 2".
- [ ] CHK009 Mọi con số chưa đo có nhãn [Mục tiêu] (10 phút, 60 giây, 1 phút, 32 GB, thời lượng CI), số đã đo có [Đã đo: …] (0 gói cấm, 2 cần xem; thời lượng lượt CI của yêu cầu gộp #5)? (AG8)
- [ ] CHK010 Mỗi AC có đủ Given, When, Then và kiểm được không cần đọc mã; AC chỉ kiểm được bằng diễn tập (AC-F27-01, AC-F27-03) có nêu cách ghi biên bản?
- [ ] CHK011 Đầu vào thực địa (không dấu, tên huyện cũ, số 0900000xxx) có xuất hiện trong ít nhất một AC? (CC-12)
  - Tự rà: AC-F27-07 (tin không dấu, huyện Tây Hòa cũ); AC-F27-14 (dải số 0900000xxx).
- [ ] CHK012 Tiêu chí thành công SC-001 … SC-006 có đo được mà không phụ thuộc công nghệ cụ thể?
- [ ] CHK013 Định nghĩa "một lượt" và "lỗi" ở Clarifications có đủ chặt để hai người khác nhau chấm cùng một biên bản ra cùng kết quả?

## Phạm vi và phụ thuộc

- [ ] CHK014 Ranh giới với F12 (tải nền, khóa khung nhìn, kiểm thử trình duyệt trong CI), F02 và F04 (lưu bền nhật ký, phiên sạch), F07 (làm nóng bộ đệm), F24 (bộ ca đánh giá), F25 (dịch vụ truy vết) có rõ ai làm gì, và không việc nào bị hai spec đẩy qua lại?
- [ ] CHK015 Phần đang làm ở nhánh tích hợp bản đồ (luật quét khóa, tệp mẫu biến môi trường, cổng địa lý) có được ghi là "đang làm" và không bị lên kế hoạch làm lại?
- [ ] CHK016 Spec không chứa tên công nghệ ngoài mục Hiện trạng; tên sản phẩm chỉ là [Tên dự án]?

## Ghi chú (Notes)

- Chỉ đánh `[x]` sau khi người duyệt xác nhận tiêu chí chất lượng yêu cầu đã đạt.
- Để trống khi yêu cầu còn cần làm rõ, sửa, hoặc chưa được người duyệt đánh giá.
- `/speckit-implement` đọc trạng thái ô đánh dấu như một cổng và không được sửa chúng.
- `checklists/requirements.md` có vòng đời riêng do `/speckit-specify` và `/speckit-clarify` quản lý.
- Tự rà ngày 10/12/2026 (người viết spec, chưa phải người duyệt): không còn "NEEDS CLARIFICATION"; ba câu hỏi đã giải ở
  phiên clarify; sáu câu hỏi cho trưởng nhóm có giả định mặc định trong research.md.
