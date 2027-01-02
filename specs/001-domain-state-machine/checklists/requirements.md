# Danh sách kiểm chất lượng yêu cầu (Checklist): F01 — Lõi miền: hợp đồng dữ liệu và máy trạng thái sự vụ

**Mục đích (Purpose)**: kiểm spec.md đã đủ, rõ, đo được, nhất quán trước khi lập plan và tasks
**Ngày tạo (Created)**: 2026-12-10
**Tính năng (Feature)**: [spec.md](../spec.md)

**Ghi chú**: danh sách sinh trong lần chạy specify và clarify ngày 10/12/2026 cho F01.
**Người sở hữu (Review Ownership)**: người duyệt yêu cầu (Vai A). Chỉ đánh `[x]` khi người duyệt xác nhận tiêu chí chất lượng yêu cầu đã đạt.
**Ý nghĩa ô đánh dấu (Marker Semantics)**: `[x]` nghĩa là yêu cầu đã được rà và đạt chất lượng; KHÔNG có nghĩa là mã đã làm xong.

## Hiến pháp và cổng CC

- [ ] CHK001 Bảng "Hành động có hậu quả" có nêu vai trò phê duyệt, điểm dừng và mã luật cho cả năm hành động (giao đội, bác bỏ, hạ P1, đề nghị cấp trên, xác nhận)? (CC-01, CC-05)
  - Tự rà: có đủ năm dòng; dòng "đề nghị cấp trên" chưa có mã luật riêng, ghi rõ là chặn ở hàm chuyển.
- [ ] CHK002 Mục "Vai trò của LLM" có nói rõ LLM không đặt trạng thái, không đặt mức, không giao đội, và tác nhân loại mô hình bị chặn ở hàm chuyển? (CC-04)
- [ ] CHK003 Mọi bất biến bắt buộc (I1–I7, AG1, AG4, AG5) có ít nhất một kịch bản chấp nhận chứng minh? (CC-11)
  - Tự rà: I3 dựa vào AC-F01-02, AC-F01-14, AC-F01-15; I5 chỉ có AC-F01-17.
- [ ] CHK004 Quy tắc "chỉ người chỉ huy vào `ESCALATED`" có nhất quán giữa Clarifications, FR-004, bảng trạng thái và AC-F01-10? (CC-01, CC-03)

## Dữ liệu cá nhân và OFFLINE

- [ ] CHK005 Mọi trường dữ liệu cá nhân có ghi nơi lưu, người được xem và có đi ra ngoài hay không, kể cả lý do ghi đè nhập tự do? (CC-08)
- [ ] CHK006 Hành vi ở ONLINE, DEGRADED, OFFLINE có được mô tả và kiểm được không, và có nói rõ vùng hoạt động không cần dịch vụ ngoài? (CC-07)
- [ ] CHK007 Yêu cầu "không bỏ tin có tọa độ sai" (FR-010) có đủ cụ thể để kiểm: tin được lưu, có mã phiếu, sự vụ ở `NEED_INFO`, có tin hỏi lại, không được đề xuất? (CC-07, CC-12)

## Kịch bản chấp nhận và số đo

- [ ] CHK008 Bốn tiêu chí ở docs/FEATURES.md mục 3 có mặt nguyên văn với mã AC-F01-01 … AC-F01-04, giữ ngưỡng "1.000"?
  - Tự rà: có; thứ tự trong story được sắp để số thứ tự mục khớp tiêu chí gốc.
- [ ] CHK009 Mọi con số chưa đo có nhãn [Mục tiêu] (≤ 10 giây, T = 30 phút, X = 6 giờ; biên đệm 10 km đã bỏ theo D7), số đã đo có [Đã đo: …] (941,8 km, 13/15 hợp đồng, 26 chuyển ở merge `756a361`)? (AG8)
- [ ] CHK010 Mỗi AC có đủ Given, When, Then và kiểm được không cần đọc mã?
- [ ] CHK011 Đầu vào thực địa (không dấu, tên huyện và tỉnh cũ, ghim sai, số 0900000xxx) có xuất hiện trong ít nhất hai AC? (CC-12)
  - Tự rà: AC-F01-11, AC-F01-12, AC-F01-14.
- [ ] CHK012 Tiêu chí thành công SC-001 … SC-007 có đo được mà không phụ thuộc công nghệ cụ thể?

## Phạm vi và phụ thuộc

- [ ] CHK013 Ranh giới với F03 (F01 làm trọn việc bỏ tự leo thang ở bước đề xuất, cảnh báo `P1_KHONG_DU_DOI`), F08 (định vị), F11 (xếp mức), F14 (giao diện leo thang), F17 (`SitRep`, `CAPAlert`) có rõ ai làm gì, và không việc nào bị hai spec đẩy qua lại?
- [ ] CHK014 Phần đang làm ở nhánh tích hợp bản đồ có được ghi là "đang làm" và không bị lên kế hoạch làm lại?
- [ ] CHK015 Spec không chứa tên công nghệ ngoài mục Hiện trạng; tên sản phẩm chỉ là [Tên dự án]?

## Ghi chú (Notes)

- Chỉ đánh `[x]` sau khi người duyệt xác nhận tiêu chí chất lượng yêu cầu đã đạt.
- Để trống khi yêu cầu còn cần làm rõ, sửa, hoặc chưa được người duyệt đánh giá.
- `/speckit-implement` đọc trạng thái ô đánh dấu như một cổng và không được sửa chúng.
- `checklists/requirements.md` có vòng đời riêng do `/speckit-specify` và `/speckit-clarify` quản lý.
- Tự rà ngày 10/12/2026 (người viết spec, chưa phải người duyệt): không còn "NEEDS CLARIFICATION"; ba câu hỏi đã
  giải ở phiên clarify; sáu câu hỏi cho trưởng nhóm có giả định mặc định trong spec và research.md.
