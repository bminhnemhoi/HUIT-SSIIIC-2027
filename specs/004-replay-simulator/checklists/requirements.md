# Danh sách kiểm chất lượng yêu cầu (Checklist): F04 — Trình phát lại kịch bản thảm họa

**Mục đích (Purpose)**: kiểm spec F04 đã đủ, rõ, đo được và nhất quán trước khi lập kế hoạch và làm việc
**Ngày tạo (Created)**: 2026-12-10
**Tính năng (Feature)**: [spec.md](../spec.md)

**Ghi chú**: danh sách sinh từ spec, plan và tasks của F04 trong lượt specify, clarify, plan, tasks ngày 10/12/2026.
Bản nháp do Minh chuẩn bị để Tiến (chủ spec theo #2) dùng hoặc sửa.
**Người sở hữu (Review Ownership)**: người duyệt yêu cầu (Vai A). Chỉ đánh `[x]` khi người duyệt xác nhận tiêu chí chất lượng yêu cầu đã đạt.
**Ý nghĩa ô đánh dấu (Marker Semantics)**: `[x]` nghĩa là yêu cầu đã được rà và đạt chất lượng; KHÔNG có nghĩa là mã đã làm xong.

## Hiến pháp và cổng CC

- [ ] CHK001 Bảng "Hành động có hậu quả" có nói rõ trình phát không có tác dụng phụ ra ngoài, và tin phản hồi của sự vụ phát lại không bao giờ rời hộp thư đi nội bộ? (CC-01, CC-05, AC-F04-05)
  - Tự kiểm: bốn dòng; tin phản hồi mang kênh `replay`, POL-002 vẫn áp dụng.
- [ ] CHK002 Mục "Vai trò của LLM" có nói rõ F04 không dùng LLM, và trình phát không bỏ hay đảo tin khi mô hình chậm? (CC-04, AC-F04-25)
- [ ] CHK003 Yêu cầu "tiêm qua đúng cổng, không gọi thẳng bước xử lý" có kiểm được bằng kịch bản cụ thể (một `RawMessage`, một bản ghi nhận tin)? (CC-03, FR-003, AC-F04-05)
- [ ] CHK004 Phép kiểm "thời điểm nhật ký không lùi" có được nêu cho cả hai đường vào: phát lần hai và tin thử gửi qua form trước khi phát? (CC-06, FR-010, AC-F04-11)
  - Tự kiểm: Clarifications câu 3, trường hợp biên, AC-F04-11 với tin thử lúc 08:00 ngày 12/12/2026.

## Dữ liệu cá nhân và OFFLINE

- [ ] CHK005 Mọi trường của kịch bản có thể mang dáng dữ liệu cá nhân có ghi nơi lưu, người được xem và có đi ra ngoài hay không? (CC-08, AG6)
  - Tự kiểm: bảng Dữ liệu cá nhân có sáu dòng, gồm mã hộ (GĐ1) và tin thật (không bao giờ có trong kịch bản).
- [ ] CHK006 Số 0900000xxx có được yêu cầu xử lý như số thật (cổng vẫn che) để kiểm thử bắt được lỗi che số? (FR-026, AC-F04-05)
- [ ] CHK007 Hành vi ở ONLINE, DEGRADED, OFFLINE có được mô tả và kiểm được không, và AC-F04-03 có cách kiểm "không có mạng" cụ thể? (CC-07, AG7)
  - Tự kiểm: ba dòng ở bảng chế độ; plan R6 chặn kết nối mạng trong kiểm thử.

## Kịch bản chấp nhận và số đo

- [ ] CHK008 Bốn tiêu chí ở `docs/FEATURES.md` mục 3 cho F04 có mặt nguyên văn với mã AC-F04-01 … AC-F04-04, giữ con số và nhãn [Mục tiêu]?
- [ ] CHK009 "Mã phiên" ở tiêu chí 2 có định nghĩa không mơ hồ (trường nào được loại khỏi phép so) và nhất quán giữa Clarifications, FR-007, `research.md` R2? (AC-F04-02)
- [ ] CHK010 Mọi con số chưa đo có nhãn [Mục tiêu]: 1 giây, 0 lần tự hạ P1, 300–1.000 tin, 60 giây, các SC? (AG8)
- [ ] CHK011 Mỗi AC mở rộng (AC-F04-05 … AC-F04-25) gắn với mô tả F04, đề án, issue #13 hoặc một lệch có bằng chứng ở mục Hiện trạng, chứ không phải yêu cầu tự đặt thêm?
- [ ] CHK012 AC-F04-14 có nói rõ phụ thuộc F11, để "không tự hạ P1" không bị hiểu là F04 tự sửa lỗi xếp lại?
- [ ] CHK013 Mỗi AC có ít nhất một kiểm thử ở ma trận của `tasks.md`, và AC "Đạt" (AC-F04-09) chỉ dẫn kiểm thử đã có trong repo, và kiểm thử đó khẳng định đủ các vế của Then (AC-F04-07 hạ về "Một phần" vì kiểm thử chỉ khẳng định đồng hồ cuối)? (CC-11)
- [ ] CHK014 Vai trò tập (phát triển, hiệu chuẩn, giữ riêng) và trạng thái rà nhãn có định nghĩa đủ để bảng chỉ số và slide không trình bày số trên S1 như kết quả? (AC-F04-12, SC-004)

## Nhất quán và phạm vi

- [ ] CHK015 Spec không chứa tên công nghệ ngoài mục Hiện trạng, và không chứa thuật ngữ của công trình tham khảo? (CC-10)
- [ ] CHK016 Ranh giới với F01, F02, F03, F05, F11, F12, F15, F16, F17, F19, F24, F26 có rõ ở mục Phụ thuộc và Ngoài phạm vi, không có việc trùng (đặc biệt cổng tiếp nhận của F05 và bộ khung đánh giá của F24)?
- [ ] CHK017 Phần gợi ý địa chỉ trực tuyến chỉ được nhắc là "đang làm — nhánh feat/goong-geo" (ở mục Hiện trạng), không có việc làm lại?
- [ ] CHK018 Ranh giới GĐ0 và GĐ1 có khớp bảng giai đoạn ở `docs/FEATURES.md` mục 2 (GĐ0: S1, 60–80 tin, 1x–600x), và lý do dời tạm dừng, tua sang GĐ1 có được ghi?
- [ ] CHK019 Câu hỏi cần Vai A quyết (thứ tự demo, tốc độ trình diễn, kênh hiển thị "Phát lại", người gán nhãn S2, cỡ tổng S1–S4, trường người quan sát gốc, xfail cho AC-F04-14) đều có giá trị mặc định để làm tiếp?
  - Tự kiểm: mục "Câu hỏi mở cho trưởng nhóm (Vai A)" trong Giả định của spec, chín câu.

## Ghi chú (Notes)

- Chỉ đánh `[x]` sau khi người duyệt xác nhận tiêu chí chất lượng yêu cầu đã đạt.
- Để trống khi yêu cầu còn cần làm rõ, sửa, hoặc chưa được người duyệt đánh giá.
- `/speckit-implement` đọc trạng thái ô đánh dấu như một cổng và không được sửa chúng.
- `checklists/requirements.md` có vòng đời riêng do `/speckit-specify` và `/speckit-clarify` quản lý.
- Các dòng "Tự kiểm" là ghi chú của người viết spec, không thay cho việc người duyệt đánh dấu.
