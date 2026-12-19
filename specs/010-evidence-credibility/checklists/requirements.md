# Danh sách kiểm chất lượng đặc tả (Checklist): F10 — Sổ bằng chứng và điểm tin cậy

**Mục đích (Purpose)**: kiểm spec đủ, rõ, đo được và nhất quán trước khi lập plan và tasks
**Ngày tạo (Created)**: 2026-12-10
**Tính năng (Feature)**: [spec.md](../spec.md)

**Người sở hữu (Review Ownership)**: Tiến (chủ F10 theo #2) rà, Vai A duyệt. Chỉ đánh `[x]` khi người duyệt xác nhận.
**Ý nghĩa ô đánh dấu (Marker Semantics)**: `[x]` nghĩa là yêu cầu đã được rà và đạt chất lượng; KHÔNG có nghĩa là mã
đã làm xong.

Mọi ô để trống chờ người duyệt. Dưới mỗi mục là ghi chú tự rà của người viết bản nháp (10/12/2026).

## Chất lượng nội dung

- [ ] CHK001 Spec không nêu tên công nghệ, khung phần mềm hay đường dẫn mã ngoài mục "Hiện trạng"?
  - Tự rà: đạt; bộ kiểm `--strict` không báo S-TECH. Tên nhánh tích hợp địa chỉ trực tuyến chỉ nằm ở plan.md và mục
    "Hiện trạng". Nguồn dữ liệu thời tiết được tả bằng lời nghiệp vụ; tên cụ thể nằm ở research.md.
- [ ] CHK002 Spec tập trung vào giá trị cho cán bộ trực và người chỉ huy, đọc được bởi người không làm kỹ thuật?
  - Tự rà: đạt; mỗi story có "Vì sao ưu tiên này" nói bằng rủi ro nghiệp vụ: số minh họa bị trình bày như thật, ca P1
    không có nhãn chưa xác minh, lời nhắc hứa sai.
- [ ] CHK003 Đủ mọi mục bắt buộc của mẫu dự án (16 mục cấp 2)?
  - Tự rà: đạt; bộ kiểm không báo thiếu mục.

## Đầy đủ yêu cầu

- [ ] CHK004 Không còn điểm đánh dấu cần làm rõ; các câu hỏi đã trả lời ở "Phiên 2026-12-10"?
  - Tự rà: đạt; ba câu: luồng thật không vào được `CONFIRMED`; "chưa liên lạc được" sau xác nhận; lớp ngập tổng hợp ở
    GĐ0. Bảy câu thuộc quyền trưởng nhóm nằm ở "Giả định" và research.md, mỗi câu có mặc định.
- [ ] CHK005 Bốn tiêu chí của F10 ở `docs/FEATURES.md` mục 3 có mặt nguyên văn với mã AC-F10-01…04, giữ "EMSR848" và
  "0,95"?
  - Tự rà: đạt; chép nguyên văn, chỉ thêm ghi chú số tiêu chí trong ngoặc ở AC-F10-01…04.
- [ ] CHK006 Mỗi yêu cầu chức năng FR-001…021 kiểm được và dẫn tới ít nhất một AC?
  - Tự rà: đạt, trừ FR-019 (không dùng máy dò nội dung do AI tạo). FR-019 là yêu cầu phủ định, được kiểm bằng rà mã:
    không có thành phần C nào ngoài năm thành phần của công thức.
- [ ] CHK007 Tiêu chí thành công đo được, không nêu công nghệ, con số chưa đo có `[Mục tiêu]`?
  - Tự rà: đạt; SC-001 có số đã đo (44/59, phiên đối chiếu độc lập) và mục tiêu. SC-004, SC-005, SC-006 chỉ đo được khi
    có S2 (F24).
- [ ] CHK008 Trường hợp biên có tin không dấu, teencode, tên đơn vị hành chính cũ, mất mạng, thiếu dữ liệu, tranh chấp?
  - Tự rà: đạt; 12 trường hợp biên, gồm tin chỉ chia sẻ lại có dấu hiệu tính mạng, tin đồn, thiếu tệp lớp, vị trí gần
    đúng, gọi không được nhiều lần, hai cán bộ cùng ghi.
- [ ] CHK009 Kịch bản cho các lỗi đã biết chạm F10 (issue #13 mục 6.2, 6.3, 10; phiên đối chiếu 10/12)?
  - Tự rà: đạt; AC-F10-05, 06 (lớp tổng hợp tự xác nhận); AC-F10-08, 09 (không vào được trạng thái xác minh; lời nhắc
    sai); AC-F10-10 (chưa liên lạc được xóa xác nhận); AC-F10-11 (chia sẻ lại tính là nguồn); AC-F10-21 (ghim vị trí
    không dựng lại bằng chứng). Lỗi "xếp lại tự hạ P1" thuộc F01, F11; F10 ghi phụ thuộc ở mục Phụ thuộc.
- [ ] CHK010 Phạm vi có ranh giới rõ với F01, F02, F09, F11, F12, F13, F15, F26 và nhánh tích hợp địa chỉ trực tuyến?
  - Tự rà: đạt; mục "Ngoài phạm vi" và "Phụ thuộc". Luật tính mạng dùng vùng ngập là của F11; bảng chuyển trạng thái là
    của F01.

## Hiến pháp và cổng CC

- [ ] CHK011 Bảng "Hành động có hậu quả" có vai trò phê duyệt, điểm dừng và mã luật cho mọi hành động (CC-01, CC-05)?
  - Tự rà: đạt; 4 hành động, đều nội bộ; F10 không có tác dụng phụ ra ngoài nên CC-05 là KHÔNG ÁP DỤNG.
- [ ] CHK012 Mục "Vai trò của LLM" nói rõ LLM không tính C, không đếm nguồn, không đặt nhãn xác minh (CC-04)?
  - Tự rà: đạt.
- [ ] CHK013 Mọi trường dữ liệu cá nhân có ghi nơi lưu, người được xem, có đi ra ngoài không (CC-08)?
  - Tự rà: đạt; 6 dòng. Cờ "số từng báo sai" là hồ sơ hành vi, chỉ lưu trong đợt; Vai A rà căn cứ xử lý.
- [ ] CHK014 Hành vi ở ONLINE, DEGRADED, OFFLINE được mô tả và kiểm được (CC-07)?
  - Tự rà: đạt; C giống hệt ở ba chế độ (SC-007), dữ liệu ngập và mưa là bản lưu.
- [ ] CHK015 Bất biến I2, AG2 (bắt buộc theo danh mục) và I3, I6, I7, AG6, AG7, AG8 có kịch bản chứng minh?
  - Tự rà: đạt; bảng "Bất biến liên quan" có 8 dòng.

## Sẵn sàng triển khai

- [ ] CHK016 Mục "Hiện trạng" có trạng thái và bằng chứng cho từng AC, "Đạt" chỉ khi đã đọc kiểm thử khẳng định đúng kịch
  bản?
  - Tự rà: đạt; 1 Đạt, 8 Một phần, 12 Chưa. AC-F10-02 Đạt có ghi chú rằng kiểm thử không đặt C = 0,95 tường minh,
    nhưng hàm kiểm I2 không đọc C. Đối chiếu bằng đọc mã, chưa chạy bộ kiểm thử (máy thiếu bộ nhớ).
- [ ] CHK017 Khối GĐ0 trong tasks.md vừa sức trước 16:00 11/12 và có thứ tự cắt?
  - Tự rà: đạt theo ước lượng (13,5h chia cho Vai B, C, D, E, A); cần Tiến và Vai A xác nhận người làm, vì Vai C còn
    việc GĐ0 của F09 và F11.
- [ ] CHK018 Không có thuật ngữ cấm, tên người trong tasks, dữ liệu thật?
  - Tự rà: đạt; tasks chỉ ghi Vai A–E; số liên lạc dạng 0900000xxx; tin đều là tin tổng hợp.
