# Danh sách kiểm chất lượng yêu cầu (Checklist): F07 — Trích xuất có kiểu bằng mô hình ngôn ngữ, có bộ đệm

**Mục đích (Purpose)**: kiểm spec F07 đủ, rõ, đo được, nhất quán và khớp hiến pháp trước khi lập kế hoạch và làm việc
**Ngày tạo (Created)**: 2026-12-10
**Tính năng (Feature)**: [spec.md](../spec.md)

**Ghi chú**: danh sách sinh từ spec, plan và tasks của tính năng. Bản nháp do Minh chuẩn bị để Tiến (chủ spec theo #2) dùng hoặc sửa.
**Người sở hữu (Review Ownership)**: người duyệt yêu cầu (Vai A). Chỉ đánh `[x]` khi người duyệt xác nhận tiêu chí đã đạt.
**Ý nghĩa ô đánh dấu (Marker Semantics)**: `[x]` nghĩa là yêu cầu đã được rà và đạt chất lượng; KHÔNG có nghĩa là mã đã làm xong.

## Độ đầy đủ của nội dung

- [ ] CHK001 Spec không chứa tên công nghệ, tên mô hình hay tên nhánh ngoài mục Hiện trạng; tên mô hình cục bộ được ghim chỉ nằm ở plan.md?
- [ ] CHK002 Đủ 16 mục bắt buộc của mẫu, mỗi mục có nội dung thật (không còn chỗ trống của mẫu)?
- [ ] CHK003 Các thuật ngữ "bộ đệm", "lưới an toàn", "nhãn nguồn", "mô hình đặt ở nước ngoài", "tập giữ riêng" được giải nghĩa ở lần đầu cho người không chuyên kỹ thuật?

## Hiến pháp và cổng CC

- [ ] CHK004 Mục "Vai trò của LLM" nói rõ mô hình không quyết định mức, không phân công, không đổi tên xã, và một mình không làm giảm mức qua bất kỳ trường nào? (CC-04, AG2, AG4)
- [ ] CHK005 FR-006 (hợp nhất theo chiều an toàn) nêu đủ từng trường làm giảm mức (đã an toàn, chia sẻ lại, xu hướng nước, số người) và có kịch bản AC-F07-11 kiểm được? (CC-04)
- [ ] CHK006 Đầu ra sai của mô hình có đường đi rõ ở GĐ0 (rơi về quy tắc, ghi nhật ký) và ở GĐ1 (thử lại tối đa 2 lần, tín hiệu "cần người xem"), khớp với câu hỏi 1 của F03? (CC-02, AG1)
- [ ] CHK007 Bảng "Hành động có hậu quả" có vai trò phê duyệt và mã luật cho lời gọi ra mô hình nước ngoài và cho việc đưa tệp bộ đệm vào kho mã? (CC-01, CC-05)
- [ ] CHK008 Spec nói rõ F07 không tự đổi trạng thái sự vụ và chỉ được gọi từ luồng tiếp nhận của supervisor? (CC-03, AG5)
- [ ] CHK009 Bản ghi trích xuất trong nhật ký được yêu cầu là đúng một bản ghi mỗi tin, không chứa văn bản tin? (CC-06)
- [ ] CHK010 Bất biến AG1, AG2, AG6, AG7 của danh mục tính năng đều có cách giữ và kịch bản chứng minh?

## Dữ liệu cá nhân và OFFLINE

- [ ] CHK011 Mọi trường dữ liệu cá nhân F07 chạm tới (văn bản tin, số liên lạc, đoạn địa chỉ, nhóm dễ tổn thương) có ghi nơi lưu, người được xem và có đi ra ngoài hay không? (CC-08)
- [ ] CHK012 Yêu cầu che họ tên trước lời gọi ra nước ngoài có chỉ rõ chủ sở hữu (F06) và điều kiện trước khi có (chỉ dữ liệu tổng hợp, mặc định tắt)? (AG6)
- [ ] CHK013 Yêu cầu về tệp bộ đệm đưa vào kho mã nói rõ chỉ chứa kết quả của dữ liệu tổng hợp, và bộ đệm của dữ liệu thật không vào kho mã? (CC-08)
- [ ] CHK014 Hành vi ở ONLINE, DEGRADED, OFFLINE được mô tả và kiểm được, kể cả việc chỉ chuyển lên mô hình lớn ở ONLINE? (CC-07)
- [ ] CHK015 Spec nói rõ bộ đệm phải được làm nóng bằng đúng mô hình ghim trên laptop demo, và tình trạng hệ thống cho phát hiện lệch trước giờ thi? (AG7)

## Kịch bản chấp nhận và số đo

- [ ] CHK016 Bốn tiêu chí ở docs/FEATURES.md mục 3 có mặt nguyên văn với mã AC-F07-01 tới AC-F07-04; chỗ thay tên công cụ bằng lời nghiệp vụ không làm đổi nghĩa?
- [ ] CHK017 Mọi con số chưa đo (100 ms, 77/77, 0,85, 5 điểm, 15%, 1 giây) có nhãn [Mục tiêu]? (AG8)
- [ ] CHK018 Kịch bản dùng tin thực địa không dấu, teencode, tên đơn vị cũ (AC-F07-09, AC-F07-11, AC-F07-18, AC-F07-22)? (CC-12)
- [ ] CHK019 AC-F07-12 và AC-F07-04 phân biệt rõ số trên tập phát triển và số trên tập giữ riêng? (AG8)
- [ ] CHK020 Mỗi AC có đúng một dòng ở mục Hiện trạng, trạng thái "Đạt" chỉ khi có kiểm thử đang tồn tại?

## Nhất quán với tính năng khác

- [ ] CHK021 Spec dẫn chiếu, không đặc tả lại, phần của F03 (hàng "Cần người xem", khóa kho), F06 (che họ tên), F08 (đổi tên đơn vị), F13 (sửa trường), F24 (tập giữ riêng)?
- [ ] CHK022 Ngưỡng "≤ 1 giây khi mô hình mất 5 giây" của AC-F07-20 đã được chủ F03 chấp nhận (spec F03 ở PR #7 chưa có tiêu chí tương ứng), và kiểm thử đo luồng cập nhật và thao tác ghi chứ không chỉ đọc hàng đợi?
- [ ] CHK023 Tín hiệu "cần người xem" của F07 khớp với cách F03 xếp hàng và với sàn P1 của F11 (sự vụ P1 không rời hàng P1)?

## Ghi chú (Notes)

- Chỉ đánh `[x]` sau khi người duyệt xác nhận tiêu chí chất lượng yêu cầu đã đạt.
- Để trống khi yêu cầu còn cần làm rõ, sửa, hoặc chưa được người duyệt đánh giá.
- `/speckit-implement` đọc trạng thái ô đánh dấu như một cổng và không được sửa chúng.
- `checklists/requirements.md` có vòng đời riêng do `/speckit-specify` và `/speckit-clarify` quản lý.
- Ghi nhận xét và phát hiện ngay dưới mục liên quan; dẫn liên kết tới tài liệu nguồn.
