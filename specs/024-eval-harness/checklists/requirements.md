# Danh sách kiểm chất lượng yêu cầu (Checklist): F24 — Bộ khung đánh giá

**Mục đích (Purpose)**: kiểm spec F24 đủ, rõ, đo được và nhất quán trước khi lập kế hoạch và giao việc
**Ngày tạo (Created)**: 2026-12-10
**Tính năng (Feature)**: [spec.md](../spec.md)

**Ghi chú**: danh sách soạn theo mẫu checklist của dự án, cập nhật sau phiên làm rõ 2026-12-10. Bản nháp do
Minh chuẩn bị; chủ spec là Tiến (theo #2).
**Người sở hữu (Review Ownership)**: người duyệt yêu cầu (chủ spec, Vai A). Chỉ đánh `[x]` khi người duyệt xác nhận.
**Ý nghĩa ô đánh dấu (Marker Semantics)**: `[x]` nghĩa là yêu cầu đã được rà và đạt chất lượng; KHÔNG có nghĩa là mã đã
làm xong.

## Chất lượng nội dung

- [ ] CHK001 Spec không chứa tên công nghệ ngoài mục Hiện trạng (công cụ đánh giá, ngôn ngữ, khung kiểm thử nằm ở plan.md)?
- [ ] CHK002 Mục Tóm tắt nói rõ phần nào đã có trong repo (21 ca, bản chạy bằng quy tắc trong CI) và phần nào chưa?
- [ ] CHK003 Mọi tên riêng đã thay bằng vai (Vai A–E), trừ dòng Chủ spec bắt buộc?

## Đầy đủ yêu cầu

- [ ] CHK004 Bốn tiêu chí của F24 ở `docs/FEATURES.md` mục 3 có mặt nguyên văn với mã AC-F24-01 … AC-F24-04, giữ đủ ngưỡng
  (20; 95%; 3–5 người × 100; 10, 5, 0,9, 0 kèm `[Mục tiêu]`)?
- [ ] CHK005 Mỗi lỗi an toàn đã biết chạm bộ ca tiếp nhận (tự hạ P1, tin hỗn hợp, nước tới cổ, chia sẻ lại không dấu, tọa độ
  ngoài địa bàn) có một kịch bản với kỳ vọng đúng và tính năng sở hữu bản sửa?
- [ ] CHK006 "Vi phạm schema" và "vi phạm chính sách" được định nghĩa đủ để kiểm tự động (Clarifications câu 2)?
- [ ] CHK007 Thành phần tập đóng băng và phần thuộc F04 được tách rõ (Clarifications câu 3, Phụ thuộc, Ngoài phạm vi)?
- [ ] CHK008 Trường hợp biên có nói hành vi khi mô hình tắt, bộ đệm có sẵn, lõi báo lỗi, ca lỗi đã biết được sửa?

## Đo được và trung thực (AG8)

- [ ] CHK009 Mọi con số chưa đo trong Tiêu chí thành công và kịch bản có nhãn `[Mục tiêu]`?
- [ ] CHK010 Bộ 21 ca được gọi đúng là tập phát triển ở mọi chỗ, có bằng chứng từ lịch sử thay đổi?
- [ ] CHK011 Chi phí và thời gian chỉ được ghi khi đo được; trường hợp thiếu ghi "chưa đo"?
- [ ] CHK012 Nhóm chỉ số an toàn (recall P1 theo sự vụ, phân loại thiếu P1, ca thật bị hạ vì nghi giả) đứng trước chỉ số
  tiện lợi?

## Hiến pháp và cổng CC

- [ ] CHK013 Bảng "Hành động có hậu quả" nêu vai phê duyệt cho đóng băng, đưa số lên slide và gọi mô hình đám mây? (CC-01)
- [ ] CHK014 Mục "Vai trò của LLM" nói rõ LLM không chấm ca và không làm giám khảo cho chỉ số an toàn? (CC-04)
- [ ] CHK015 Khung chạy chỉ đi qua cổng tiếp nhận và lệnh công khai (AG5, CC-03)?
- [ ] CHK016 Dữ liệu phi thương mại chỉ nằm trong thư mục đánh giá và có kiểm tự động (CC-09)?

## Dữ liệu cá nhân và OFFLINE

- [ ] CHK017 Mọi trường dữ liệu cá nhân của buổi baseline người có nơi lưu, người được xem, có ra ngoài hay không (CC-08)?
- [ ] CHK018 Hành vi ở ONLINE, DEGRADED, OFFLINE được mô tả và kiểm được (CC-07)?
- [ ] CHK019 Dữ liệu trong ca chỉ là tổng hợp (số 0900000xxx, tên dạng "chị H.")?

## Hiện trạng và truy vết

- [ ] CHK020 Mỗi AC có một dòng Hiện trạng với bằng chứng tệp:dòng đã mở; không AC nào ghi Đạt khi chưa có kiểm thử đã đọc?
- [ ] CHK021 Mỗi AC có dòng trong ma trận AC → kiểm thử của tasks.md và có việc ở cột Việc còn lại?
- [ ] CHK022 Không nhắc mã tiêu chí hay mã việc của tính năng khác (chỉ dẫn dạng "tiêu chí 18 của F04")?

## Ghi chú (Notes)

- Chỉ đánh `[x]` sau khi người duyệt xác nhận tiêu chí chất lượng yêu cầu đã đạt.
- Câu hỏi chỉ nhóm trả lời được nằm cuối `research.md` kèm giả định mặc định; chưa có câu nào chặn việc GĐ0.
- Lần tự kiểm bằng `python tools/check_specs.py --strict specs/024-eval-harness` không thay cho người duyệt.
