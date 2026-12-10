# Danh sách kiểm chất lượng đặc tả (Checklist): F12 — Bàn trực xã: hàng đợi, bản đồ và bảng bằng chứng

**Mục đích (Purpose)**: kiểm spec đủ, rõ, đo được và nhất quán trước khi lập plan và tasks
**Ngày tạo (Created)**: 2026-12-10
**Tính năng (Feature)**: [spec.md](../spec.md)

**Người sở hữu (Review Ownership)**: chủ spec F12 (theo #2) rà, Vai A duyệt. Chỉ đánh `[x]` khi người duyệt xác nhận.
**Ý nghĩa ô đánh dấu (Marker Semantics)**: `[x]` nghĩa là yêu cầu đã được rà và đạt chất lượng; KHÔNG có nghĩa là mã đã làm xong.

Mọi ô để trống chờ người duyệt. Dưới mỗi mục là ghi chú tự rà của người viết bản nháp (10/12/2026).

## Chất lượng nội dung

- [ ] CHK001 Spec không nêu tên công nghệ, khung phần mềm hay đường dẫn mã ngoài mục "Hiện trạng"?
  - Tự rà: đạt; `python tools/check_specs.py --strict` không báo S-TECH. Tên công cụ kiểm thử và giao thức luồng được
    thay bằng "kiểm thử trình duyệt tự động", "luồng sự kiện đẩy"; tên nhánh tích hợp bản đồ chỉ nằm trong mục Hiện trạng.
- [ ] CHK002 Spec tập trung vào giá trị cho cán bộ trực, người chỉ huy và giám khảo, đọc được bởi người không làm kỹ
  thuật?
  - Tự rà: đạt; mỗi story có "Vì sao ưu tiên này" nói bằng rủi ro demo và nghiệp vụ (bản đồ trơn, sai chủ quyền, luồng
    đứng yên, nhãn quá hạn sai, không đọc được tin gốc).
- [ ] CHK003 Đủ mọi mục bắt buộc của mẫu dự án (16 mục cấp 2)?
  - Tự rà: đạt; linter không báo S-SECTION.

## Đầy đủ yêu cầu

- [ ] CHK004 Không còn điểm đánh dấu cần làm rõ; ba câu hỏi đã trả lời ở "Phiên 2026-12-10"?
  - Tự rà: đạt; ba câu: cách đo ngưỡng 2 giây, định nghĩa bộ đếm, khung khóa và tọa độ ngoài địa bàn.
- [ ] CHK005 Bốn tiêu chí của F12 ở `docs/FEATURES.md` mục 3 có mặt nguyên văn với mã AC-F12-01…04?
  - Tự rà: đạt; chỉ thay tên công nghệ bằng lời nghiệp vụ; số thứ tự trong danh sách giữ đúng số tiêu chí; giữ ngưỡng 2
    giây và nhãn [Mục tiêu].
- [ ] CHK006 Mỗi yêu cầu chức năng FR-001…019 kiểm được và dẫn tới ít nhất một AC?
  - Tự rà: đạt; mỗi FR ghi AC trong ngoặc.
- [ ] CHK007 Tiêu chí thành công đo được, không nêu công nghệ, con số chưa đo có `[Mục tiêu]`?
  - Tự rà: đạt; SC-001…008 đều gắn `[Mục tiêu]`; bảng đo ở quickstart.md bước 8 để trống "chưa đo".
- [ ] CHK008 Trường hợp biên có tin không dấu, teencode, tên đơn vị hành chính cũ, mất mạng, máy chủ khởi động lại, thiếu
  tệp nền, trùng tọa độ, tọa độ ngoài địa bàn?
  - Tự rà: đạt; 20 trường hợp biên (bản phản biện 10/12 thêm ba: trích mọi bằng chứng, số máy bàn và họ tên trong nguyên
    văn, lọc xã khi sự vụ chưa gán xã).
- [ ] CHK009 Kịch bản cho các lỗi đã biết chạm F12 (#13 mục 9 và bản đối chiếu mã)?
  - Tự rà: đạt; nền bản đồ và khóa khung (AC-F12-02, AC-F12-12), gom cụm (AC-F12-13), tọa độ ngoài địa bàn
    (AC-F12-15), luồng không nối lại (AC-F12-05), nhãn quá hạn (AC-F12-07), vòng bất định (AC-F12-14). Nhãn "ma trận
    tính sẵn" thuộc F14 và được ghi rõ là ngoài phạm vi.
- [ ] CHK010 Phạm vi có ranh giới rõ với F03, F08, F10, F13, F14, F17, F19, F26 và nhánh tích hợp bản đồ?
  - Tự rà: đạt; mục "Ngoài phạm vi", "Phụ thuộc" và "Giả định" nêu việc nào F12 chỉ hiển thị.

## Hiến pháp và cổng CC

- [ ] CHK011 Bảng "Hành động có hậu quả" nêu rõ F12 GĐ0 chỉ đọc, và có vai trò phê duyệt cho hành động GĐ1 (CC-01,
  CC-05)?
  - Tự rà: đạt; bốn dòng, hai dòng thuộc F13, F14 để tham chiếu.
- [ ] CHK012 Mục "Vai trò của LLM" nói rõ LLM không quyết gì trong F12 (CC-04)?
  - Tự rà: đạt.
- [ ] CHK013 Mọi trường dữ liệu cá nhân có ghi nơi lưu, người được xem, có đi ra ngoài không (CC-08)?
  - Tự rà: đạt; gồm văn bản tin đã che số (họ tên chưa che, ghi rõ là giới hạn) và sổ hộ GĐ1.
- [ ] CHK014 Hành vi ở ONLINE, DEGRADED, OFFLINE và khi mất máy chủ được mô tả và kiểm được (CC-07)?
  - Tự rà: đạt; quickstart.md bước 3, 5, 8.
- [ ] CHK015 Bất biến AG7 (bắt buộc) và AG2, AG4, AG6, AG8, I4 có kịch bản chứng minh?
  - Tự rà: đạt; bảng "Bất biến liên quan" có 6 dòng.

## Sẵn sàng triển khai

- [ ] CHK016 Mục "Hiện trạng" có trạng thái và bằng chứng cho từng AC, "Đạt" chỉ khi đã đọc kiểm thử khẳng định đúng
  kịch bản?
  - Tự rà: đạt; 1 Đạt (AC-F12-11), 13 Một phần, 6 Chưa. Đối chiếu bằng đọc mã, chưa chạy bộ kiểm thử (máy thiếu bộ
    nhớ); T054 chạy lại trên laptop demo.
- [ ] CHK017 Khối GĐ0 trong tasks.md vừa sức trước 16:00 11/12 và có thứ tự cắt?
  - Tự rà: đạt theo ước lượng (19,5h trên bốn vai); Vai B và Vai D còn việc của tính năng khác, cần chủ spec và Vai A
    xác nhận người làm.
- [ ] CHK018 Các câu hỏi chờ trưởng nhóm đều có giả định mặc định để không chặn GĐ0?
  - Tự rà: đạt; hàng rà soát hộ (mặc định chỉ trình bày trên slide), nguồn nền bản đồ, danh tính khi đọc, người tải
    nền, tải việc của Vai D.
- [x] CHK019 Cổng CC-11 VI PHẠM có dòng ở "Theo dõi độ phức tạp" và người duyệt?
  - Tự rà: đạt; một việc GĐ0 (T019) chỉ kiểm tay, kiểm thử tự động ở GĐ1 (T016). Vai A đã duyệt ngày 10/12, kèm
    điều kiện ghi ở plan.md.
