# Danh sách kiểm chất lượng đặc tả (Checklist): F09 — Gộp trùng và gộp cụm sự vụ

**Mục đích (Purpose)**: kiểm spec đủ, rõ, đo được và nhất quán trước khi lập plan và tasks
**Ngày tạo (Created)**: 2026-12-10
**Tính năng (Feature)**: [spec.md](../spec.md)

**Người sở hữu (Review Ownership)**: chủ spec rà trước, Vai A duyệt. Chỉ đánh `[x]` khi người duyệt xác nhận.
**Ý nghĩa ô đánh dấu (Marker Semantics)**: `[x]` nghĩa là yêu cầu đã được rà và đạt chất lượng; KHÔNG có nghĩa là mã đã làm xong.

Mọi ô để trống chờ người duyệt. Dưới mỗi mục là ghi chú tự rà của người viết bản nháp (10/12/2026).

## Chất lượng nội dung

- [ ] CHK001 Spec không nêu tên công nghệ, khung phần mềm hay đường dẫn mã ngoài mục "Hiện trạng"?
  - Tự rà: đạt; linter không báo S-TECH. Tên kỹ thuật so khớp (băm tập con, vector nhúng) chỉ nằm ở plan.md
    và research.md; spec gọi là "độ giống văn bản" và "so khớp theo nghĩa".
- [ ] CHK002 Spec tập trung vào giá trị cho cán bộ trực, người chỉ huy và người dân, đọc được bởi người không làm
  kỹ thuật?
  - Tự rà: đạt; mỗi story có "Vì sao ưu tiên này" nói bằng rủi ro nghiệp vụ (đội chạy hai lần, một hộ biến mất
    khỏi hàng đợi, tình nguyện viên báo hộ nhiều nhà).
- [ ] CHK003 Đủ mọi mục bắt buộc của mẫu dự án (16 mục cấp 2)?
  - Tự rà: đạt; linter không báo S-SECTION.

## Đầy đủ yêu cầu

- [ ] CHK004 Không còn điểm đánh dấu cần làm rõ; ba câu hỏi đã trả lời ở "Phiên 2026-12-10"?
  - Tự rà: đạt; ba câu: nghĩa của "vùng biên" và hành vi theo chế độ ở GĐ0 (AC-F09-04), luật cùng số liên lạc
    (AC-F09-11…13), nghĩa của "một bản ghi" khi tách (AC-F09-03). Câu thứ hai chờ trưởng nhóm xác nhận; phiên rà
    đã siết câu trả lời cho khớp issue #13 mục 6.2 (cần bằng chứng dương là cùng hộ hoặc gần nhau).
- [ ] CHK005 Bốn tiêu chí của F09 ở `docs/FEATURES.md` mục 3 có mặt nguyên văn với mã AC-F09-01…04?
  - Tự rà: đạt; giữ "2 giờ", "≥ 0,95", "≥ 0,80" và nhãn `[Mục tiêu]`; mỗi mục ghi số tiêu chí của danh mục.
- [ ] CHK006 Mỗi yêu cầu chức năng FR-001…023 kiểm được và dẫn tới ít nhất một AC?
  - Tự rà: đạt; mỗi FR ghi AC trong ngoặc. FR-023 (băm khóa hộ trong nhật ký) là việc GĐ1, dẫn tới AC-F09-06 và
    AC-F09-14 vì cùng bản ghi.
- [ ] CHK007 Tiêu chí thành công đo được, không nêu công nghệ, con số chưa đo có `[Mục tiêu]`?
  - Tự rà: đạt; SC-002, SC-003 dẫn mức đã đo trên S1 kèm nguồn và ghi rõ S1 là tập phát triển; các ngưỡng khác
    giữ `[Mục tiêu]`.
- [ ] CHK008 Trường hợp biên có tin không dấu, teencode, địa danh trước sáp nhập, tin một số báo nhiều nhà, tin
  một nhà nhiều người báo, mất mạng, khởi động lại?
  - Tự rà: đạt; 12 trường hợp biên, gồm các tin khó của S1 (S1-0020, S1-0064, S1-0074).
- [ ] CHK009 Phạm vi có ranh giới rõ với F10 (nguồn độc lập), F11 (xếp lại mức), F12 (gom chấm bản đồ), F08 (gợi
  ý vị trí), F21 (ảnh trùng) và sổ hộ?
  - Tự rà: đạt; mục "Ngoài phạm vi" nêu từng ranh giới. Kiểm thử AC-F09-07 sẽ đỏ tới khi bản sửa của F11 vào
    nhánh chung.
- [ ] CHK010 Phụ thuộc và giả định được nêu, trong đó có F07, F08 của danh mục?
  - Tự rà: đạt; thêm F01, F02, F03, F12, F16, F18, F24, F26. Cách đóng sự vụ bị gộp tay cần chủ F01 xác nhận.

## Hiến pháp và cổng CC

- [ ] CHK011 Bảng "Hành động có hậu quả" có vai trò phê duyệt, điểm dừng và mã luật cho mọi hành động
  (CC-01, CC-05)?
  - Tự rà: đạt; 6 hành động. Tự gộp là nội bộ, đảo ngược được, không đổi mức hay phân công nên không có điểm
    dừng; tin gửi người dân dùng mẫu đã duyệt qua POL-002.
- [ ] CHK012 Mục "Vai trò của LLM" nói rõ LLM chỉ phân xử cặp vùng biên, không ở GĐ0, không gộp cặp bị chặn cứng
  (CC-04)?
  - Tự rà: đạt.
- [ ] CHK013 Mọi trường dữ liệu cá nhân có ghi nơi lưu, người được xem, có đi ra ngoài không (CC-08)?
  - Tự rà: rủi ro đã ghi; khóa hộ (chữ cái đầu tên, tuổi, tên thôn) còn nằm ở nhật ký dạng đọc được ở GĐ0, chấp
    nhận vì dữ liệu tổng hợp; FR-023 đổi ở GĐ1.
- [ ] CHK014 Hành vi ở ONLINE, DEGRADED, OFFLINE được mô tả và kiểm được (CC-07)?
  - Tự rà: đạt; GĐ0 ba chế độ giống nhau và kiểm ở OFFLINE (AC-F09-04); GĐ1 có AC-F09-22.
- [ ] CHK015 Bất biến AG2, I6, I7 của danh mục có kịch bản chứng minh?
  - Tự rà: đạt; bảng "Bất biến liên quan" có thêm I3, AG1, AG4, AG5, AG6, AG7, AG8.

## Sẵn sàng triển khai

- [ ] CHK016 Mục "Hiện trạng" có bằng chứng thật (tệp:dòng, tên kiểm thử) cho mọi AC "Một phần" và "Đạt"?
  - Tự rà: đạt sau khi sửa; đối chiếu commit f79e2cc bằng cách đọc tệp. Phiên rà ngày 10/12 hạ AC-F09-05 từ
    "Đạt" xuống "Một phần": kiểm thử có sẵn không kiểm lý do gộp, và khi chạy riêng hàm khóa hộ trên hai tin của
    kịch bản thì khóa chung duy nhất là tuổi 85, không có thôn Mỹ Xuân (T004, T011).
- [ ] CHK017 Mỗi AC "Chưa" hoặc "Một phần" có việc trong tasks.md và có dòng trong ma trận AC → kiểm thử?
  - Tự rà: đạt; linter không báo S-STATUS hay T-MATRIX.
- [ ] CHK018 Story GĐ0 đủ nhỏ để xong trước 16:00 11/12?
  - Tự rà: rủi ro. Khối GĐ0 còn 26 việc, khoảng 24 giờ công trên năm vai; ba lỗi an toàn của F01, F14 đứng trước
    việc Vai B của F09; thứ tự làm đặt lỗi gộp nhầm trước,
    thứ tự cắt đã ghi trong tasks.md (nút tách trên web trước, rồi lệnh tách ở lõi).

## Ghi chú (Notes)

- Chỉ đánh `[x]` sau khi người duyệt xác nhận; để trống khi còn cần làm rõ.
- Ba điểm cần trưởng nhóm quyết trước khi đánh dấu: cách hiểu luật cùng số liên lạc (CHK004), việc giữ lệnh tách
  trong GĐ0 khi Vai B và Vai D đã nhiều việc (CHK018), và cách đóng sự vụ bị gộp tay ở GĐ1 (CHK010).
