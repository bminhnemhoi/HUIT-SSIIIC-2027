# Danh sách kiểm chất lượng đặc tả (Checklist): F06 — Chuẩn hóa văn bản tiếng Việt

**Mục đích (Purpose)**: kiểm spec đủ, rõ, đo được và nhất quán trước khi lập plan và tasks
**Ngày tạo (Created)**: 2026-12-10
**Tính năng (Feature)**: [spec.md](../spec.md)

**Người sở hữu (Review Ownership)**: Tiến (chủ F06 theo #2) rà, Vai A duyệt. Chỉ đánh `[x]` khi người duyệt xác nhận.
**Ý nghĩa ô đánh dấu (Marker Semantics)**: `[x]` nghĩa là yêu cầu đã được rà và đạt chất lượng; KHÔNG có nghĩa là mã đã làm xong.

Mọi ô để trống chờ người duyệt. Dưới mỗi mục là ghi chú tự rà của người viết bản nháp (10/12/2026).

## Chất lượng nội dung

- [ ] CHK001 Spec không nêu tên công nghệ, khung phần mềm hay đường dẫn mã ngoài mục "Hiện trạng" (trừ căn cứ tài liệu)?
  - Tự rà: đạt; bộ kiểm `--strict` không báo S-TECH. Tên nhánh tích hợp địa chỉ trực tuyến chỉ nằm ở plan.md và
    research.md.
- [ ] CHK002 Spec tập trung vào giá trị cho cán bộ trực và người dân, đọc được bởi người không làm kỹ thuật?
  - Tự rà: đạt; mỗi story có "Vì sao ưu tiên này" nói bằng hậu quả nghiệp vụ (cụ già không được tính, thiếu chỗ trên ghe,
    lộ số điện thoại).
- [ ] CHK003 Đủ mọi mục bắt buộc của mẫu dự án (16 mục cấp 2, hai mục cấp 3)?
  - Tự rà: đạt; bộ kiểm không báo thiếu mục.

## Đầy đủ yêu cầu

- [ ] CHK004 Không còn điểm đánh dấu cần làm rõ; ba câu hỏi đã trả lời ở "Phiên 2026-12-10"?
  - Tự rà: đạt; ba câu: đầu ra và chỗ lưu; phạm vi khôi phục dấu theo giai đoạn; cách đo độ chính xác cấp từ.
- [ ] CHK005 Ba tiêu chí của F06 ở `docs/FEATURES.md` mục 3 có mặt nguyên văn với mã AC-F06-01…03?
  - Tự rà: đạt; chép nguyên văn, chỉ thêm ghi chú cách kiểm và số tiêu chí trong ngoặc sau AC-F06-01, AC-F06-02,
    AC-F06-03. Không đổi ngưỡng. Lượt rà 10/12 bỏ cách kiểm "phân vị 95" ở AC-F06-03 (nới ngưỡng không ghi lý do),
    nay kiểm từng tin, kể cả tin chậm nhất.
- [ ] CHK006 Mỗi yêu cầu chức năng FR-001…014 kiểm được và dẫn tới ít nhất một AC?
  - Tự rà: đạt; mỗi FR ghi AC trong ngoặc.
- [ ] CHK007 Tiêu chí thành công đo được, không nêu công nghệ, con số chưa đo có `[Mục tiêu]`?
  - Tự rà: đạt; SC-001…006 gắn `[Mục tiêu]`; SC-007 là tiêu chí định tính về nhãn.
- [ ] CHK008 Trường hợp biên có tin không dấu, teencode, tên đơn vị hành chính cũ, chữ nhập nhằng, mất mạng, lỗi bất ngờ?
  - Tự rà: đạt; 13 trường hợp biên, gồm "ba", "nam", "hông", "2t", chữ kéo dài, tọa độ có phần thập phân dài.
- [ ] CHK009 Có kịch bản cho các lỗi đã biết chạm F06?
  - Tự rà: đạt; AC-F06-05 (tuổi và tháng viết tắt làm thiếu dữ kiện cho hai luật tính mạng của F11, tìm thấy khi đối chiếu
    mã), AC-F06-06, AC-F06-07 (số ghép ra sai), AC-F06-11 và AC-F06-13 (che dữ liệu cá nhân bỏ sót số máy bàn và tên, lỗi
    đã biết F06/F18). Ba lỗi an toàn phải sửa trước 16:00 11/12 thuộc F11, F01/F13, F14, không chạm F06.
- [ ] CHK010 Phạm vi có ranh giới rõ với F05, F07, F08, F09, F10, F12, F18, F02?
  - Tự rà: đạt; mục "Ngoài phạm vi" và "Phụ thuộc"; F05 và F16 chỉ được dẫn chiếu, không đặc tả lại.

## Hiến pháp và cổng CC

- [ ] CHK011 Bảng "Hành động có hậu quả" có vai trò phê duyệt, điểm dừng và mã luật cho mọi hành động (CC-01, CC-05)?
  - Tự rà: đạt; F06 không sinh hành động có hậu quả, có ghi lý do; lời gọi ra ngoài thuộc F07 và qua POL-003.
- [ ] CHK012 Mục "Vai trò của LLM" nói rõ tính năng không dùng LLM (CC-04)?
  - Tự rà: đạt.
- [ ] CHK013 Mọi trường dữ liệu cá nhân có ghi nơi lưu, người được xem, có đi ra ngoài không (CC-08)?
  - Tự rà: đạt; số điện thoại, tên, đoạn địa chỉ, nhóm sức khỏe, dấu vân tay, tập 50 cặp.
- [ ] CHK014 Hành vi ở ONLINE, DEGRADED, OFFLINE được mô tả và kiểm được (CC-07)?
  - Tự rà: đạt; giống hệt ở ba chế độ, riêng ONLINE thêm che tên (GĐ1); AC-F06-03 kiểm khi chặn mạng.
- [ ] CHK015 Bất biến AG7 (bắt buộc) và AG6, AG8 có kịch bản chứng minh?
  - Tự rà: đạt; bảng "Bất biến liên quan" có ba dòng.

## Sẵn sàng triển khai

- [ ] CHK016 Mục "Hiện trạng" có trạng thái và bằng chứng cho từng AC, "Đạt" chỉ khi đã đọc kiểm thử khẳng định đúng kịch
  bản?
  - Tự rà: đạt; 3 Đạt, 8 Một phần, 7 Chưa. Đối chiếu bằng đọc mã và một script ngoài repo chạy thẳng hai hàm chuẩn hóa và
    phân tích; chưa chạy bộ pytest (máy thiếu bộ nhớ).
- [ ] CHK017 Khối GĐ0 trong tasks.md vừa sức trước 16:00 11/12 và có thứ tự cắt?
  - Tự rà: đạt theo ước lượng (Vai C ~5,5h, Vai E ~1h, Vai A ~0,5h); cần Tiến và Vai A xác nhận người làm (research.md Q4).
- [ ] CHK018 Các câu hỏi chờ trưởng nhóm đều có giả định mặc định để không chặn GĐ0?
  - Tự rà: đạt; Q1–Q5 ở research.md.

## Ghi chú (Notes)

- Chỉ đánh `[x]` sau khi người duyệt xác nhận tiêu chí chất lượng yêu cầu đã đạt.
- Để trống khi yêu cầu còn cần làm rõ, sửa, hoặc chưa được người duyệt đánh giá.
- `checklists/requirements.md` có vòng đời riêng do bước đặc tả và bước làm rõ quản lý.
