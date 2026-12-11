# Danh sách kiểm chất lượng yêu cầu (Checklist): F25 — Quan sát và truy vết

**Mục đích (Purpose)**: kiểm spec.md đã đủ, rõ, đo được, nhất quán trước khi lập plan và tasks
**Ngày tạo (Created)**: 2026-12-10
**Tính năng (Feature)**: [spec.md](../spec.md)

**Ghi chú**: danh sách sinh trong lần chạy specify và clarify ngày 10/12/2026 cho F25 (bản nháp do Minh chuẩn bị để Tiến dùng hoặc sửa).
**Người sở hữu (Review Ownership)**: người duyệt yêu cầu (Vai A). Chỉ đánh `[x]` khi người duyệt xác nhận tiêu chí chất lượng yêu cầu đã đạt.
**Ý nghĩa ô đánh dấu (Marker Semantics)**: `[x]` nghĩa là yêu cầu đã được rà và đạt chất lượng; KHÔNG có nghĩa là mã đã làm xong.

## Chất lượng nội dung

- [ ] CHK001 Spec không có tên công nghệ ngoài mục Hiện trạng; tên dịch vụ truy vết ở `docs/FEATURES.md` được thay bằng "dịch vụ truy vết" và "công cụ xem vết" mà không đổi nghĩa ba tiêu chí gốc?
- [ ] CHK002 Mọi mục bắt buộc của mẫu có nội dung thật; mục "Vai trò của LLM", "Hành động có hậu quả", "Trạng thái nghiệp vụ chạm tới" nói rõ vì sao F25 không dùng LLM, không sinh hành động có hậu quả và không đổi trạng thái?
- [ ] CHK003 Spec viết cho người không làm kỹ thuật hiểu được (vết, đoạn, công cụ xem vết được định nghĩa ngay đầu mục kịch bản)?

## Hiến pháp và cổng CC

- [ ] CHK004 Việc chọn đích gửi vết có người duyệt rõ ràng (quản trị viên đặt, Vai A duyệt khi thêm máy ngoài máy cục bộ), dù không phải hành động có hậu quả lúc chạy? (CC-01, CC-08)
- [ ] CHK005 Có kịch bản chứng minh truy vết không đổi mức ưu tiên, trạng thái và số bản ghi nhật ký quyết định (AC-F25-08, AC-F25-13)? (CC-04, CC-06)
- [ ] CHK006 Bất biến bắt buộc AG6, AG7 và các bất biến thêm AG2, AG5, AG8, I7 đều có ít nhất một kịch bản chấp nhận chứng minh? (CC-11)

## Dữ liệu cá nhân và OFFLINE

- [ ] CHK007 Bảng dữ liệu cá nhân liệt kê cả khóa liên hệ (băm không muối, đoán ngược được) và dữ liệu của cán bộ (mã người dùng, lý do nhập), và nói rõ không trường nào vào vết? (CC-08)
- [ ] CHK008 Yêu cầu lọc số điện thoại trong vết không dựa vào bộ che ở cổng tiếp nhận (vốn bỏ sót số máy bàn và họ tên), và AC-F25-10 có đủ các dạng số để kiểm? (CC-08)
- [ ] CHK009 Hành vi ở ONLINE, DEGRADED, OFFLINE có mô tả và kiểm được; OFFLINE mặc định tắt và không mở kết nối; bật khi OFFLINE thì chỉ tới chính máy đó? (CC-07)

## Kịch bản chấp nhận và số đo

- [ ] CHK010 Ba tiêu chí ở `docs/FEATURES.md` mục 3 có mặt với mã AC-F25-01 … AC-F25-03, nguyên văn trừ tên dịch vụ truy vết?
- [ ] CHK011 Mọi con số chưa đo có nhãn [Mục tiêu] (5% chi phí truy vết, 5 giây tắt máy, 30 giây mở vết, 30 ngày giữ vết, 100% vết đủ bước); chi phí và token chỉ từ số đo, thiếu thì "chưa đo"? (AG8)
- [ ] CHK012 Có ít nhất một kịch bản dùng đầu vào thực địa (không dấu, viết tắt, tên xã và huyện cũ)? (CC-12)
  - Tự rà: AC-F25-04.
- [ ] CHK013 Mỗi kịch bản bổ sung (AC-F25-04 … AC-F25-17) kiểm được bằng bộ nhận vết trong bộ nhớ, không cần dịch vụ truy vết thật, trừ phần diễn tập demo (SC-006)?
- [ ] CHK014 Tiêu chí thành công SC-001 … SC-006 đo được mà không phụ thuộc công nghệ cụ thể?

## Phạm vi và phụ thuộc

- [ ] CHK015 Ranh giới với F03 (tên nút ổn định), F07 (nhà cung cấp mô hình báo số token), F24 (đọc bảng dùng mô hình), F27 (đóng gói hồ sơ quan sát), F06 và F18 (bộ che còn thiếu) rõ ai làm gì, không việc nào bị hai spec đẩy qua lại?
- [ ] CHK016 Không còn "NEEDS CLARIFICATION"; ba câu hỏi đã giải ở phiên clarify có căn cứ; câu hỏi chỉ đội trả lời được có giả định mặc định?
- [ ] CHK017 Phần đang làm ở nhánh tích hợp địa chỉ trực tuyến được ghi là "đang làm" và không bị lên kế hoạch làm lại?
- [ ] CHK018 Cỡ S ở `docs/FEATURES.md` mục 2 có được đối chiếu với ước lượng ở tasks.md, và chênh lệch đã báo cho trưởng nhóm?

## Ghi chú (Notes)

- Chỉ đánh `[x]` sau khi người duyệt xác nhận tiêu chí chất lượng yêu cầu đã đạt.
- Để trống khi yêu cầu còn cần làm rõ, sửa, hoặc chưa được người duyệt đánh giá.
- `/speckit-implement` đọc trạng thái ô đánh dấu như một cổng và không được sửa chúng.
- `checklists/requirements.md` có vòng đời riêng do `/speckit-specify` và `/speckit-clarify` quản lý.
- Tự rà ngày 10/12/2026 (người viết spec, chưa phải người duyệt): không còn "NEEDS CLARIFICATION"; ba câu hỏi đã giải ở
  phiên clarify (đích gửi vết, nội dung vết, cách tính chi phí); bốn câu hỏi cho trưởng nhóm có giả định mặc định ở
  research.md (R8). Chênh lệch cỡ: phạm vi đặc tả ước khoảng 34 giờ GĐ1, vượt cỡ S (≤ 1 ngày-người); tasks.md nêu phần
  cắt được.
