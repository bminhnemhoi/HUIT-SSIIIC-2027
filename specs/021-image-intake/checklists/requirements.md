# Danh sách kiểm chất lượng đặc tả (Checklist): F21 — Đầu vào hình ảnh

**Mục đích (Purpose)**: kiểm spec đủ, rõ, đo được và nhất quán trước khi lập plan và tasks
**Ngày tạo (Created)**: 2026-12-10
**Tính năng (Feature)**: [spec.md](../spec.md)

**Người sở hữu (Review Ownership)**: chủ spec (theo #2) rà, Vai A duyệt. Chỉ đánh `[x]` khi người duyệt xác nhận.
**Ý nghĩa ô đánh dấu (Marker Semantics)**: `[x]` nghĩa là yêu cầu đã được rà và đạt chất lượng; KHÔNG có nghĩa là mã
đã làm xong.

Mọi ô để trống chờ người duyệt. Dưới mỗi mục là ghi chú tự rà của người viết bản nháp (10/12/2026).

## Chất lượng nội dung

- [ ] CHK001 Spec không nêu tên công nghệ, khung phần mềm hay đường dẫn mã ngoài mục "Hiện trạng"?
  - Tự rà: đạt; bộ kiểm `--strict` không báo S-TECH. Tên mô hình đọc ảnh, thư viện đọc ảnh và cách tính dấu vân tay ảnh
    chỉ nằm ở plan.md và research.md. Tên nhánh tích hợp địa chỉ trực tuyến chỉ nằm ở plan.md.
- [ ] CHK002 Spec tập trung vào giá trị cho cán bộ trực và người chỉ huy, đọc được bởi người không làm kỹ thuật?
  - Tự rà: đạt; mỗi story có "Vì sao ưu tiên này" nói bằng rủi ro nghiệp vụ: ảnh cũ kéo đội đi sai chỗ, ảnh làm hạ P1,
    bàn trực đứng hình khi mô hình chạy chậm, ảnh có khuôn mặt bị gửi ra ngoài.
- [ ] CHK003 Đủ mọi mục bắt buộc của mẫu dự án (16 mục cấp 2)?
  - Tự rà: đạt; bộ kiểm không báo thiếu mục.

## Đầy đủ yêu cầu

- [ ] CHK004 Không còn điểm đánh dấu cần làm rõ; các câu hỏi đã trả lời ở "Phiên 2026-12-10"?
  - Tự rà: đạt; ba câu: ảnh không vào C và không là nguồn; ảnh không bao giờ ra mô hình đám mây; "mực nước" ở GĐ1 chỉ
    là bậc để hiển thị. Bảy câu thuộc quyền trưởng nhóm nằm ở "Giả định", mỗi câu có mặc định.
- [ ] CHK005 Ba tiêu chí của F21 ở `docs/FEATURES.md` mục 3 có mặt nguyên văn với mã AC-F21-01…03, giữ "24"?
  - Tự rà: đạt, có một chỗ thay chữ: ở AC-F21-02, tên kỹ thuật của phép băm ảnh được thay bằng "dấu vân tay ảnh" để spec
    không chứa tên công nghệ; nghĩa và con số 24 giờ giữ nguyên. Người duyệt cần đồng ý với chỗ thay này.
- [ ] CHK006 Mỗi yêu cầu chức năng FR-001…025 kiểm được và dẫn tới ít nhất một AC?
  - Tự rà: đạt, trừ FR-023 (không dùng máy dò nội dung do AI tạo). FR-023 là yêu cầu phủ định, kiểm bằng rà mã và bằng
    tập loại cờ cố định trong hợp đồng `ImageFlag` (không có loại "ảnh do AI tạo").
- [ ] CHK007 Tiêu chí thành công đo được, không nêu công nghệ, con số chưa đo có `[Mục tiêu]`?
  - Tự rà: đạt; cả sáu SC đều là `[Mục tiêu]`, vì chưa có dòng mã nào xử lý ảnh. SC-003 chỉ đo được khi có tập ảnh
    giữ riêng (T036).
- [ ] CHK008 Trường hợp biên có tin không dấu, teencode, tên đơn vị hành chính cũ, mất mạng, thiếu dữ liệu, tranh chấp?
  - Tự rà: đạt; AC-F21-04 dùng tin không dấu, viết tắt, tên huyện cũ. 14 trường hợp biên, gồm tin chỉ có ảnh, ảnh hỏng,
    ảnh có chữ, ảnh đêm, ảnh trùng trong chính sự vụ, khởi động lại giữa chừng, đồng hồ máy sai, hai ảnh mâu thuẫn.
- [ ] CHK009 Kịch bản cho các lỗi đã biết chạm F21 (phiên đối chiếu 10/12)?
  - Tự rà: đạt; AC-F21-05 (xếp lại tự hạ P1: F21 không gọi bước đó); AC-F21-13 (giữ khóa kho lúc gọi mô hình: mô tả ảnh
    chạy ngoài khóa); AC-F21-09 (nguồn đếm theo số: ảnh trùng không thêm nguồn; trùng ảnh không tự gộp). Sửa gốc các
    lỗi này thuộc F11, F03, F07, F10, F09.
- [ ] CHK010 Phạm vi có ranh giới rõ với F03, F05, F09, F10, F11, F13, F18, F20 và nhánh tích hợp địa chỉ trực tuyến?
  - Tự rà: đạt; mục "Ngoài phạm vi" và "Phụ thuộc". Hàng "Cần người xem" là của F03; ô chọn ảnh trên form là của F05;
    điểm C và bộ đếm nguồn là của F10; âm thanh là của F20.

## Hiến pháp và cổng CC

- [ ] CHK011 Bảng "Hành động có hậu quả" có vai trò phê duyệt, điểm dừng và mã luật cho mọi hành động (CC-01, CC-05)?
  - Tự rà: đạt; F21 không sinh hành động có hậu quả. Bảng nêu 4 hành động gần với ảnh: bác bỏ và đổi mức đi qua F13,
    gửi ảnh ra mô hình đám mây bị cấm, ghi kết luận cờ là việc nội bộ có nhật ký.
- [ ] CHK012 Mục "Vai trò của LLM" nói rõ LLM chỉ mô tả, không quyết mức, không xác minh, không phán ảnh do AI tạo
  (CC-04)?
  - Tự rà: đạt.
- [ ] CHK013 Mọi trường dữ liệu cá nhân có ghi nơi lưu, người được xem, có đi ra ngoài không (CC-08)?
  - Tự rà: đạt; 6 dòng. Vị trí trong siêu dữ liệu ảnh là dữ liệu nhạy cảm; câu hỏi mở số 3 cho Vai A.
- [ ] CHK014 Hành vi ở ONLINE, DEGRADED, OFFLINE được mô tả và kiểm được (CC-07)?
  - Tự rà: đạt; ảnh chỉ dùng mô hình trên máy ở cả ba chế độ (AC-F21-03, AC-F21-12, AC-F21-13).
- [ ] CHK015 Bất biến AG1, AG2 (bắt buộc theo danh mục) và AG4–AG8, I2, I3, I6, I7 có kịch bản chứng minh?
  - Tự rà: đạt; bảng "Bất biến liên quan" có 11 dòng.

## Sẵn sàng triển khai

- [ ] CHK016 Mục "Hiện trạng" có trạng thái và bằng chứng cho từng AC, "Đạt" chỉ khi đã đọc kiểm thử khẳng định đúng kịch
  bản?
  - Tự rà: đạt; 0 Đạt, 5 Một phần, 13 Chưa. Không AC nào Đạt vì chưa có mã xử lý ảnh. Đối chiếu bằng đọc mã, chưa chạy
    bộ kiểm thử (máy thiếu bộ nhớ).
- [ ] CHK017 Khối GĐ0 trong tasks.md vừa sức trước 16:00 11/12 và có thứ tự cắt?
  - Tự rà: đạt; F21 không có phạm vi GĐ0, nên khối GĐ0 chỉ có 2 việc (1,5h): khai báo AI và một kiểm thử hồi quy khóa
    hành vi hiện tại với tệp ảnh giữ chỗ của S1. Cả hai cắt được mà không ảnh hưởng demo.
- [ ] CHK018 Không có thuật ngữ cấm, tên người trong tasks, dữ liệu thật?
  - Tự rà: đạt; tasks chỉ ghi Vai A–E; số liên lạc dạng 0900000xxx; tin và ảnh đều là dữ liệu tổng hợp hoặc dàn dựng có
    văn bản đồng ý.
