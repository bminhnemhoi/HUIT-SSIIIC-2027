# Danh sách kiểm chất lượng đặc tả (Checklist): F13 — Duyệt, sửa và ghi đè của con người

**Mục đích (Purpose)**: kiểm spec đủ, rõ, đo được và nhất quán trước khi lập plan và tasks
**Ngày tạo (Created)**: 2026-12-10
**Tính năng (Feature)**: [spec.md](../spec.md)

**Người sở hữu (Review Ownership)**: Tiến (chủ F13 theo #2) rà, Vai A duyệt. Chỉ đánh `[x]` khi người duyệt xác nhận.
**Ý nghĩa ô đánh dấu (Marker Semantics)**: `[x]` nghĩa là yêu cầu đã được rà và đạt chất lượng; KHÔNG có nghĩa là mã đã làm xong.

Mọi ô để trống chờ người duyệt. Dưới mỗi mục là ghi chú tự rà của người viết bản nháp (10/12/2026).

## Chất lượng nội dung

- [ ] CHK001 Spec không nêu tên công nghệ, khung phần mềm hay đường dẫn mã ngoài mục "Hiện trạng"?
  - Tự rà: đạt; `python tools/check_specs.py --strict` không báo S-TECH. Tên nhánh tích hợp bản đồ chỉ nằm trong mục
    Hiện trạng.
- [ ] CHK002 Spec tập trung vào giá trị cho cán bộ trực, người chỉ huy và người dân, đọc được bởi người không làm kỹ
  thuật?
  - Tự rà: đạt; mỗi story có "Vì sao ưu tiên này" nói bằng rủi ro nghiệp vụ (hạ nhầm P1, bác bỏ nhầm, ca P1 bị kẹt,
    người làm theo máy).
- [ ] CHK003 Đủ mọi mục bắt buộc của mẫu dự án (16 mục cấp 2)?
  - Tự rà: đạt; linter không báo S-SECTION.

## Đầy đủ yêu cầu

- [ ] CHK004 Không còn điểm đánh dấu cần làm rõ; ba câu hỏi đã trả lời ở "Phiên 2026-12-10"?
  - Tự rà: đạt; ba câu: vai trò được hạ P1 và bác bỏ, đường bác bỏ ca đã xếp mức, nghĩa của "ca có thể là P1".
- [ ] CHK005 Bốn tiêu chí của F13 ở `docs/FEATURES.md` mục 3 có mặt nguyên văn với mã AC-F13-01…04?
  - Tự rà: đạt; chép nguyên văn, số thứ tự trong danh sách giữ đúng số tiêu chí.
- [ ] CHK006 Mỗi yêu cầu chức năng FR-001…025 kiểm được và dẫn tới ít nhất một AC?
  - Tự rà: đạt; mỗi FR ghi AC trong ngoặc.
- [ ] CHK007 Tiêu chí thành công đo được, không nêu công nghệ, con số chưa đo có `[Mục tiêu]`?
  - Tự rà: đạt; SC-001…007 đều gắn `[Mục tiêu]`. SC-004…007 chỉ đo được ở buổi diễn tập GĐ1.
- [ ] CHK008 Trường hợp biên có lý do không dấu, teencode, tên đơn vị hành chính cũ, mất mạng, bấm hai lần, hai người
  cùng thao tác?
  - Tự rà: đạt; 13 trường hợp biên. Kiểm phiên bản khi hai người cùng thao tác để GĐ2.
- [ ] CHK009 Kịch bản cho các lỗi đã biết chạm F13 (#13 mục 5)?
  - Tự rà: đạt; AC-F13-07 (hệ thống tự hạ P1, F01 sửa) và AC-F13-17 (ngõ cụt sau `ESCALATED`, F01 sửa); thêm
    AC-F13-11 cho lỗi lý do toàn khoảng trắng thấy khi đối chiếu mã. Lỗi thứ ba của #13 mục 5 thuộc F14.
- [ ] CHK010 Phạm vi có ranh giới rõ với F01, F02, F03, F11, F14, F18 và phần tích hợp bản đồ?
  - Tự rà: đạt; mục "Ngoài phạm vi" và "Giả định" nêu việc nào F13 chỉ kiểm phía người dùng.

## Hiến pháp và cổng CC

- [ ] CHK011 Bảng "Hành động có hậu quả" có vai trò phê duyệt, điểm dừng và mã luật cho mọi hành động (CC-01, CC-05)?
  - Tự rà: đạt; 10 hành động, gồm nút dừng và bật lại ở GĐ1.
- [ ] CHK012 Mục "Vai trò của LLM" nói rõ LLM không quyết gì trong F13 (CC-04)?
  - Tự rà: đạt.
- [ ] CHK013 Mọi trường dữ liệu cá nhân có ghi nơi lưu, người được xem, có đi ra ngoài không (CC-08)?
  - Tự rà: đạt; gồm cả mức độc lập của từng cán bộ (chỉ thống kê tổng hợp).
- [ ] CHK014 Hành vi ở ONLINE, DEGRADED, OFFLINE được mô tả và kiểm được (CC-07)?
  - Tự rà: đạt; mọi thao tác của người không phụ thuộc mô hình.
- [ ] CHK015 Bất biến AG4, I3, I6, I7 có kịch bản chứng minh?
  - Tự rà: đạt; bảng "Bất biến liên quan" có 9 dòng.

## Sẵn sàng triển khai

- [ ] CHK016 Mục "Hiện trạng" có trạng thái và bằng chứng cho từng AC, "Đạt" chỉ khi đã đọc kiểm thử khẳng định đúng
  kịch bản?
  - Tự rà: đạt; 4 Đạt, 8 Một phần, 16 Chưa. Đối chiếu bằng đọc mã, chưa chạy bộ kiểm thử (máy thiếu bộ nhớ); T052 chạy lại.
- [ ] CHK017 Khối GĐ0 trong tasks.md vừa sức trước 16:00 11/12 và có thứ tự cắt?
  - Tự rà: đạt theo ước lượng (8,5h trên bốn vai); cần Tiến và Vai A xác nhận người làm.
- [ ] CHK018 Các câu hỏi chờ trưởng nhóm đều có giả định mặc định để không chặn GĐ0?
  - Tự rà: đạt; phạm vi nút dừng, tách và gộp ở GĐ1, che lý do do F02, thống kê bất đồng chỉ tổng hợp.
