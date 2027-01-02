# Danh sách kiểm chất lượng đặc tả (Checklist): F11 — Xếp ưu tiên: quy tắc, đa tiêu chí, sàn P1 và từ chối

**Mục đích (Purpose)**: kiểm spec đủ, rõ, đo được và nhất quán trước khi lập plan và tasks
**Ngày tạo (Created)**: 2026-12-10
**Tính năng (Feature)**: [spec.md](../spec.md)

**Người sở hữu (Review Ownership)**: Tiến (chủ F11 theo #2) rà, Vai A duyệt. Chỉ đánh `[x]` khi người duyệt xác nhận.
**Ý nghĩa ô đánh dấu (Marker Semantics)**: `[x]` nghĩa là yêu cầu đã được rà và đạt chất lượng; KHÔNG có nghĩa là mã đã làm xong.

Mọi ô để trống chờ người duyệt. Dưới mỗi mục là ghi chú tự rà của người viết bản nháp (10/12/2026).

## Chất lượng nội dung

- [ ] CHK001 Spec không nêu tên công nghệ, khung phần mềm hay đường dẫn mã ngoài mục "Hiện trạng"?
  - Tự rà: đạt; bộ kiểm `--strict` không báo S-TECH. Tên nhánh tích hợp địa chỉ trực tuyến chỉ nằm ở plan.md.
- [ ] CHK002 Spec tập trung vào giá trị cho cán bộ trực và người chỉ huy, đọc được bởi người không làm kỹ thuật?
  - Tự rà: đạt; mỗi story có "Vì sao ưu tiên này" nói bằng rủi ro nghiệp vụ (bỏ sót P1, ca khẩn không ai xem, lý do
    sai bằng chứng).
- [ ] CHK003 Đủ mọi mục bắt buộc của mẫu dự án (16 mục cấp 2)?
  - Tự rà: đạt; bộ kiểm không báo thiếu mục.

## Đầy đủ yêu cầu

- [ ] CHK004 Không còn điểm đánh dấu cần làm rõ; ba câu hỏi đã trả lời ở "Phiên 2026-12-10"?
  - Tự rà: đạt; ba câu: giá trị và chỗ đặt θ1, θ2; lý do do mô hình viết có ở GĐ0 không; ai sửa lỗi xếp lại tự hạ P1.
- [ ] CHK005 Bốn tiêu chí của F11 ở `docs/FEATURES.md` mục 3 có mặt nguyên văn với mã AC-F11-01…04?
  - Tự rà: đạt; chép nguyên văn, chỉ thêm ghi chú số tiêu chí trong ngoặc ở cuối AC-F11-03 và AC-F11-04.
- [ ] CHK006 Mỗi yêu cầu chức năng FR-001…017 kiểm được và dẫn tới ít nhất một AC?
  - Tự rà: đạt; mỗi FR ghi AC trong ngoặc.
- [ ] CHK007 Tiêu chí thành công đo được, không nêu công nghệ, con số chưa đo có `[Mục tiêu]`?
  - Tự rà: đạt; SC-001…008 đều gắn `[Mục tiêu]`. SC-001, SC-002, SC-006 chỉ đo được khi có tập giữ riêng S2 (F24).
- [ ] CHK008 Trường hợp biên có tin không dấu, tên đơn vị hành chính cũ, mất mạng, giá trị biên của ngưỡng, cấu hình sai?
  - Tự rà: đạt; 13 trường hợp biên, gồm U đúng bằng θ1 và θ2, cấu hình θ sai, vùng ngập tổng hợp.
- [ ] CHK009 Kịch bản cho các lỗi đã biết chạm F11 (issue #13 mục 5, mục 10)?
  - Tự rà: đạt; AC-F11-06 (xếp lại tự hạ P1, F01 và F18 sửa, F11 kiểm lại); AC-F11-03 cho lỗ hổng thấy khi đối chiếu mã
    (U = 65,5 không có luật tính mạng ra P2). Lỗi "hai ca P2 vượt một ca P1" thuộc F14; vùng ngập tự xác nhận thuộc F10,
    được ghi ở trường hợp biên.
- [ ] CHK010 Phạm vi có ranh giới rõ với F01, F03, F10, F12, F13, F14, F18, F24?
  - Tự rà: đạt; mục "Ngoài phạm vi" và "Phụ thuộc".

## Hiến pháp và cổng CC

- [ ] CHK011 Bảng "Hành động có hậu quả" có vai trò phê duyệt, điểm dừng và mã luật cho mọi hành động (CC-01, CC-05)?
  - Tự rà: đạt; 6 hành động; F11 không tự tạo tác dụng phụ ra ngoài.
- [ ] CHK012 Mục "Vai trò của LLM" nói rõ LLM không quyết mức, không tính U, không chọn luật (CC-04)?
  - Tự rà: đạt; AC-F11-10 kiểm lý do không đổi mức.
- [ ] CHK013 Mọi trường dữ liệu cá nhân có ghi nơi lưu, người được xem, có đi ra ngoài không (CC-08)?
  - Tự rà: đạt; nhóm dễ tổn thương được xếp là thông tin sức khỏe; F11 chỉ biết có khóa liên lạc, không đọc số.
- [ ] CHK014 Hành vi ở ONLINE, DEGRADED, OFFLINE được mô tả và kiểm được (CC-07)?
  - Tự rà: đạt; mức và U giống hệt ở ba chế độ (AC-F11-11).
- [ ] CHK015 Bất biến AG2, AG4, I3, I4 có kịch bản chứng minh?
  - Tự rà: đạt; bảng "Bất biến liên quan" có 10 dòng.

## Sẵn sàng triển khai

- [ ] CHK016 Mục "Hiện trạng" có trạng thái và bằng chứng cho từng AC, "Đạt" chỉ khi đã đọc kiểm thử khẳng định đúng kịch
  bản?
  - Tự rà: đạt; 2 Đạt, 6 Một phần, 7 Chưa. Đối chiếu bằng đọc mã, chưa chạy bộ kiểm thử (máy thiếu bộ nhớ).
- [ ] CHK017 Khối GĐ0 trong tasks.md vừa sức trước 16:00 11/12 và có thứ tự cắt?
  - Tự rà: đạt theo ước lượng (khoảng 9h chia cho Vai C và Vai E); cần Tiến và Vai A xác nhận người làm.
- [ ] CHK018 Các câu hỏi chờ trưởng nhóm đều có giả định mặc định để không chặn GĐ0?
  - Tự rà: đạt; tin chia sẻ lại có dấu hiệu tính mạng, giá trị θ1, chủ phần sửa điểm gọi xếp lại (research.md).

## Ghi chú (Notes)

- Chỉ đánh `[x]` sau khi người duyệt xác nhận tiêu chí chất lượng yêu cầu đã đạt.
- Để trống khi yêu cầu còn cần làm rõ, sửa, hoặc chưa được người duyệt đánh giá.
- `checklists/requirements.md` có vòng đời riêng do bước đặc tả và bước làm rõ quản lý.
