# Danh sách kiểm chất lượng đặc tả (Checklist): F05 — Cổng tiếp nhận đa kênh

**Mục đích (Purpose)**: kiểm spec đủ, rõ, đo được và nhất quán trước khi lập plan và tasks
**Ngày tạo (Created)**: 2026-12-10
**Tính năng (Feature)**: [spec.md](../spec.md)

**Người sở hữu (Review Ownership)**: Tiến (chủ F05 theo #2) rà, Vai A duyệt. Chỉ đánh `[x]` khi người duyệt xác nhận.
**Ý nghĩa ô đánh dấu (Marker Semantics)**: `[x]` nghĩa là yêu cầu đã được rà và đạt chất lượng; KHÔNG có nghĩa là mã đã làm xong.

Mọi ô để trống chờ người duyệt. Dưới mỗi mục là ghi chú tự rà của người viết (10/12/2026).

## Chất lượng nội dung

- [ ] CHK001 Spec không nêu tên công nghệ, khung phần mềm hay đường dẫn mã ngoài mục "Hiện trạng"?
  - Tự rà: đạt; bộ kiểm `--strict` không báo S-TECH. Tên thư viện, cơ chế hàng đợi và cách băm chỉ nằm ở plan.md và
    research.md.
- [ ] CHK002 Spec tập trung vào giá trị cho người dân và cán bộ trực, đọc được bởi người không làm kỹ thuật?
  - Tự rà: đạt; mỗi story có "Vì sao ưu tiên này" nói bằng hậu quả (người dân ngồi chờ vì câu xác nhận sai, tin mất, phải
    đổi mã giữa chừng).
- [ ] CHK003 Đủ mọi mục bắt buộc của mẫu dự án?
  - Tự rà: đạt; bộ kiểm không báo thiếu mục.

## Đầy đủ yêu cầu

- [ ] CHK004 Không còn điểm đánh dấu cần làm rõ; bốn câu hỏi đã trả lời ở "Phiên 2026-12-10"?
  - Tự rà: đạt; mã phiếu theo tin hay sự vụ; bot nào ở GĐ0; nghĩa của "không bỏ tin"; form có được chọn kênh, giờ không.
- [ ] CHK005 Bốn tiêu chí của F05 ở `docs/FEATURES.md` mục 3 có mặt với mã AC-F05-01…04?
  - Tự rà: đạt; chép nguyên văn, chỉ thêm cách đo (laptop demo, OFFLINE) và kiểm thử chặn mạng ở AC-F05-04. Không đổi ngưỡng.
- [ ] CHK006 Mỗi yêu cầu chức năng FR-001…014 kiểm được và dẫn tới ít nhất một AC?
  - Tự rà: đạt; mỗi FR ghi AC trong ngoặc; FR-014 dẫn tới AC-F05-21 (thêm trong lượt rà).
- [ ] CHK007 Tiêu chí thành công đo được, không nêu công nghệ, con số chưa đo có `[Mục tiêu]`?
  - Tự rà: đạt; SC-001…006 gắn `[Mục tiêu]`.
- [ ] CHK008 Trường hợp biên có tin rỗng, nhiều số, gửi lặp, sửa tin, mất mạng, đầy đĩa, giờ điện thoại sai, dò mã?
  - Tự rà: đạt; 12 trường hợp biên.
- [ ] CHK009 Có kịch bản cho các lỗi đã biết chạm F05?
  - Tự rà: đạt; câu xác nhận dễ hiểu nhầm (AC-F05-01), không có khóa idempotency (AC-F05-02), form công khai tự chọn kênh và
    thấy mức ưu tiên (AC-F05-11), khóa tham chiếu dò ngược được (AC-F05-21), người báo trước không nhận tin trạng thái
    (AC-F05-07). Cả năm lỗi tìm thấy khi đối chiếu mã.
- [ ] CHK010 Phạm vi có ranh giới rõ với F03, F06, F07, F08, F09, F16, F20, F21, F26, F30?
  - Tự rà: đạt; mục "Ngoài phạm vi" và "Phụ thuộc"; câu chữ các mẫu sau tin xác nhận thuộc F16.

## Hiến pháp và cổng CC

- [ ] CHK011 Bảng "Hành động có hậu quả" có vai trò phê duyệt, điểm dừng và mã luật cho mọi hành động (CC-01, CC-05)?
  - Tự rà: đạt; tin xác nhận qua POL-002; nhập tay do cán bộ có danh tính.
- [ ] CHK012 Mục "Vai trò của LLM" nói rõ cổng không dùng LLM (CC-04)?
  - Tự rà: đạt.
- [ ] CHK013 Mọi trường dữ liệu cá nhân có ghi nơi lưu, người được xem, có đi ra ngoài không (CC-08)?
  - Tự rà: đạt; số điện thoại, khóa tham chiếu, văn bản tin, tọa độ tự gửi, ảnh và tin thoại.
- [ ] CHK014 Hành vi ở ONLINE, DEGRADED, OFFLINE được mô tả và kiểm được (CC-07)?
  - Tự rà: đạt; AC-F05-04 kiểm khi chặn mạng; AC-F05-13 kiểm bộ nối khi mất mạng.
- [ ] CHK015 Bất biến AG3, AG6, AG7, AG8 có kịch bản chứng minh?
  - Tự rà: đạt; bảng "Bất biến liên quan".

## Sẵn sàng triển khai

- [ ] CHK016 Mục "Hiện trạng" có trạng thái và bằng chứng cho từng AC, "Đạt" chỉ khi đã đọc kiểm thử khẳng định đúng kịch
  bản?
  - Tự rà: đạt; 0 Đạt, 5 Một phần, 16 Chưa. Lượt rà hạ AC-F05-03 và AC-F05-18 từ "Đạt" xuống "Một phần" vì kiểm thử hiện có
    không phủ ô số riêng và không đi qua điểm nhận. Đối chiếu bằng đọc mã; chưa chạy bộ pytest trong phiên viết spec.
- [ ] CHK017 Khối GĐ0 trong tasks.md vừa sức trước 16:00 11/12 và có thứ tự cắt?
  - Tự rà: đạt theo ước lượng (Vai B ~4h, Vai E ~2,5h, Vai D ~0,5h, Vai A ~0,5h); cần Vai A xác nhận người làm.
- [ ] CHK018 Các câu hỏi chờ trả lời đều có giả định mặc định để không chặn việc?
  - Tự rà: đạt; Q1–Q6 ở research.md.

## Ghi chú (Notes)

- Chỉ đánh `[x]` sau khi người duyệt xác nhận tiêu chí chất lượng yêu cầu đã đạt.
- Để trống khi yêu cầu còn cần làm rõ, sửa, hoặc chưa được người duyệt đánh giá.
- `checklists/requirements.md` có vòng đời riêng do bước đặc tả và bước làm rõ quản lý.
