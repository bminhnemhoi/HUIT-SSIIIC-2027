# Danh sách kiểm chất lượng yêu cầu (Checklist): F28 — Gói minh bạch và tuân thủ

**Mục đích (Purpose)**: kiểm spec.md đã đủ, rõ, đo được, nhất quán trước khi lập plan và tasks
**Ngày tạo (Created)**: 2026-12-10
**Tính năng (Feature)**: [spec.md](../spec.md)

**Ghi chú**: danh sách sinh trong lần chạy specify và clarify ngày 10/12/2026 cho F28 (bản nháp do Minh chuẩn bị để Tiến dùng hoặc sửa).
**Người sở hữu (Review Ownership)**: người duyệt yêu cầu (Vai A). Chỉ đánh `[x]` khi người duyệt xác nhận tiêu chí chất lượng yêu cầu đã đạt.
**Ý nghĩa ô đánh dấu (Marker Semantics)**: `[x]` nghĩa là yêu cầu đã được rà và đạt chất lượng; KHÔNG có nghĩa là mã đã làm xong.

## Hiến pháp và cổng CC

- [ ] CHK001 Bảng "Hành động có hậu quả" có nêu vai trò phê duyệt và điểm dừng cho nộp gói, duyệt ngoại lệ giấy phép, ghi số đo vào thẻ, bật kênh có thể mang dữ liệu thật, ký DPIA; và nói rõ F28 không có tác dụng phụ ra người dân hay đội? (CC-01, CC-05)
- [ ] CHK002 Mục "Vai trò của LLM" có nói rõ lệnh sinh gói và các bước kiểm không gọi mô hình nào? (CC-04)
- [ ] CHK003 Mọi bất biến trong bảng (AG8, AG6, AG7, I7) có ít nhất một kịch bản chấp nhận chứng minh? (CC-11)
- [ ] CHK004 Yêu cầu "khai báo AI khớp với mã" (AC-F28-19) có đủ cụ thể để kiểm tự động: phụ thuộc trực tiếp, gói được nhập, cột "dùng ở"? (CC-10)

## Dữ liệu cá nhân và OFFLINE

- [ ] CHK005 Con số "luồng dữ liệu ra nước ngoài (bằng 0)" có định nghĩa đo được (clarify 2) và bảng kênh có kiểm tự động để không sót kênh? (CC-08)
- [ ] CHK006 Khoảng hở đã biết (che số máy bàn và họ tên; ghi chú và tọa độ trong nhật ký) có được yêu cầu ghi là rủi ro mở thay vì bị bỏ qua, và có điều kiện đóng rủi ro? (CC-08, AG8)
- [ ] CHK007 Hành vi ở ONLINE, DEGRADED, OFFLINE có được mô tả cho cả lệnh sinh gói và nội dung DPIA? (CC-07)
- [ ] CHK008 Bảng "Dữ liệu cá nhân" của spec có phủ cả dữ liệu của thành viên đội (tên người rà soát), không chỉ dữ liệu người dân? (CC-08)

## Kịch bản chấp nhận và số đo

- [ ] CHK009 Ba tiêu chí ở docs/FEATURES.md mục 3 có mặt nguyên văn với mã AC-F28-01 … AC-F28-03 và số thứ tự tiêu chí?
- [ ] CHK010 Mọi con số chưa đo có nhãn [Mục tiêu] (SC-001 … SC-007, 60 giây, thời hạn lưu mặc định); số đã đo có [Đã đo: …] (44/59 sự vụ tự sinh bằng chứng)? (AG8)
- [ ] CHK011 "Con số" trong thẻ mô hình và "dẫn nguồn" có định nghĩa kiểm được (clarify 3: chế độ "kết quả", băm trong sổ đóng băng, cấm số tập phát triển)? (AG8)
- [ ] CHK012 Có ít nhất một kịch bản dùng đầu vào thực địa (tin không dấu, tên đơn vị hành chính cũ) — AC-F28-13, AC-F28-17? (CC-12)

## Phạm vi và phụ thuộc

- [ ] CHK013 Ranh giới với F27 (bước chặn giấy phép, bộ phân loại, bảng ảnh dịch vụ), F02 (sửa nhật ký), F06 và F18 (sửa che dữ liệu), F24 (tập đóng băng) có ghi rõ ở "Phụ thuộc" và "Ngoài phạm vi", không làm lại?
- [ ] CHK014 Phần dịch vụ bản đồ và địa chỉ trong nước được nhắc là "đang làm — nhánh feat/goong-geo" và F28 chỉ khai báo khi gộp?
- [ ] CHK015 Spec không có story [GĐ0] (docs/FEATURES.md mục 2 ghi GĐ0 "Không"), và việc GĐ0 duy nhất (sửa khai báo AI) được giải thích ở Tóm tắt?
- [ ] CHK016 Mọi văn bản pháp luật được trích có số hiệu, điều khoản và mức chắc chắn của nguồn (FR-020)?

## Ghi chú (Notes)

- Chỉ đánh `[x]` sau khi người duyệt xác nhận tiêu chí chất lượng yêu cầu đã đạt.
- Để trống khi yêu cầu còn cần làm rõ, sửa, hoặc chưa được người duyệt đánh giá.
- `/speckit-implement` đọc trạng thái ô đánh dấu như một cổng và không được sửa chúng.
- `checklists/requirements.md` có vòng đời riêng do `/speckit-specify` và `/speckit-clarify` quản lý.
- Ghi nhận xét và phát hiện ngay dưới mục liên quan; dẫn liên kết tới tài liệu nguồn.
