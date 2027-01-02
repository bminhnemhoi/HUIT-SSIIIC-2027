# Danh sách kiểm chất lượng đặc tả (Checklist): F18 — Lá chắn chính sách dạng mã

**Mục đích (Purpose)**: kiểm spec đủ, rõ, đo được và nhất quán trước khi lập plan và tasks
**Ngày tạo (Created)**: 2026-12-10
**Tính năng (Feature)**: [spec.md](../spec.md)

**Người sở hữu (Review Ownership)**: Vai A duyệt. Chỉ đánh `[x]` khi người duyệt xác nhận.
**Ý nghĩa ô đánh dấu (Marker Semantics)**: `[x]` nghĩa là yêu cầu đã được rà và đạt chất lượng; KHÔNG có nghĩa là mã đã làm xong.

Mọi ô để trống chờ Vai A. Dưới mỗi mục là ghi chú tự rà của người viết (10/12/2026).

## Chất lượng nội dung

- [ ] CHK001 Spec không nêu tên công nghệ, khung phần mềm hay đường dẫn mã ngoài mục "Hiện trạng"?
  - Tự rà: đạt; `python tools/check_specs.py` không báo S-TECH. Tên nhánh tích hợp bản đồ chỉ nằm trong
    mục Hiện trạng.
- [ ] CHK002 Spec tập trung vào giá trị cho người chỉ huy, cán bộ trực và người dân, đọc được bởi người
  không làm kỹ thuật?
  - Tự rà: đạt; mỗi story có "Vì sao ưu tiên này" nói bằng rủi ro nghiệp vụ (hứa giờ đến sai, hạ P1, tải
    bản tin cảnh báo không qua chỉ huy).
- [ ] CHK003 Đủ mọi mục bắt buộc của mẫu dự án (16 mục cấp 2)?
  - Tự rà: đạt; linter không báo S-SECTION.

## Đầy đủ yêu cầu

- [ ] CHK004 Không còn điểm đánh dấu cần làm rõ; ba câu hỏi đã trả lời ở "Phiên 2026-12-10"?
  - Tự rà: đạt; ba câu: tin xác nhận "đã nhận" (AC-F18-03), nghĩa của "chưa qua kiểm chứng" (AC-F18-12),
    tải bản tin cảnh báo là xuất ra ngoài (AC-F18-10).
- [ ] CHK005 Bốn tiêu chí của F18 ở `docs/FEATURES.md` mục 3 có mặt nguyên văn với mã AC-F18-01…04?
  - Tự rà: đạt; chỉ thay tên công cụ kiểm thử ở AC-F18-02 bằng "bộ kiểm thử tự động" và chữ "pipeline" ở AC-F18-03 bằng
    "chuỗi xử lý", giữ ngưỡng
    "1.000" và "5 ms" ở AC-F18-04.
- [ ] CHK006 Mỗi yêu cầu chức năng FR-001…021 kiểm được và dẫn tới ít nhất một AC?
  - Tự rà: đạt; mỗi FR ghi AC trong ngoặc. FR-013 ("đủ nhỏ") dựa vào ngưỡng ở AC-F18-04 và SC-003.
- [ ] CHK007 Tiêu chí thành công đo được, không nêu công nghệ, con số chưa đo có `[Mục tiêu]`?
  - Tự rà: đạt; SC-001…009 đều gắn `[Mục tiêu]`. SC-003 sẽ đổi sang `[Đã đo: …]` sau T009.
- [ ] CHK008 Trường hợp biên có tin không dấu, teencode, địa danh trước sáp nhập, mất mạng, chạy lại sau điểm
  dừng, luật lỗi?
  - Tự rà: đạt; 10 trường hợp biên. Khóa nhận ra lần chặn ghi lặp sau khi tiếp tục được để GĐ1.
- [ ] CHK009 Phạm vi có ranh giới rõ với F11, F13, F16, F17, F26 và phần tích hợp bản đồ?
  - Tự rà: đạt; mục "Ngoài phạm vi" và "Giả định" nêu việc nào F18 sửa một lần, việc nào của spec khác.
- [ ] CHK010 Phụ thuộc và giả định được nêu, trong đó có F01 và F02?
  - Tự rà: đạt. Giả định về danh sách vai trò được hạ P1 và bác bỏ cần Vai A xác nhận.

## Hiến pháp và cổng CC

- [ ] CHK011 Bảng "Hành động có hậu quả" có vai trò phê duyệt, điểm dừng và mã luật cho mọi hành động
  (CC-01, CC-05)?
  - Tự rà: đạt; 9 hành động, gồm phát hành luật mới.
- [ ] CHK012 Mục "Vai trò của LLM" nói rõ LLM không ở trong cổng và không có công cụ có tác dụng phụ (CC-04)?
  - Tự rà: đạt.
- [ ] CHK013 Mọi trường dữ liệu cá nhân có ghi nơi lưu, người được xem, có đi ra ngoài không (CC-08)?
  - Tự rà: đạt; lý do do người gõ có thể chứa dữ liệu cá nhân được ghi rõ và chuyển cho F13.
- [ ] CHK014 Hành vi ở ONLINE, DEGRADED, OFFLINE được mô tả và kiểm được (CC-07)?
  - Tự rà: đạt; AC-F18-17 kiểm trường hợp mô hình "cục bộ" chạy ở máy chủ ngoài.
- [ ] CHK015 Bất biến I1, I2, I3, AG3, AG4 có kịch bản chứng minh?
  - Tự rà: đạt; bảng "Bất biến liên quan" có 13 dòng.

## Sẵn sàng triển khai

- [ ] CHK016 Mục "Hiện trạng" có bằng chứng thật (tệp:dòng, tên kiểm thử) cho mọi AC "Một phần" và "Đạt"?
  - Tự rà: đạt; đối chiếu commit f79e2cc; số dòng đã kiểm lại bằng cách đọc tệp. Không chạy bộ kiểm thử
    trong phiên đối chiếu (máy thiếu bộ nhớ), nên AC-F18-13 "Đạt" dựa trên kiểm thử đã có trong repo.
- [ ] CHK017 Mỗi AC "Chưa" hoặc "Một phần" có việc trong tasks.md và có dòng trong ma trận AC → kiểm thử?
  - Tự rà: đạt; linter không báo S-STATUS hay T-MATRIX.
- [ ] CHK018 Story GĐ0 đủ nhỏ để xong trước 16:00 11/12?
  - Tự rà: rủi ro. Khối GĐ0 còn khoảng 16,5 giờ công trên năm vai (đã bỏ phần trùng với F01 và F02);
    thứ tự cắt đã ghi trong tasks.md (POL-008 trước, rồi kiểm giờ kịch bản của cổng). Cần Vai A xác nhận người làm.

## Ghi chú (Notes)

- Chỉ đánh `[x]` sau khi người duyệt xác nhận; để trống khi còn cần làm rõ.
- Hai điểm cần Vai A quyết trước khi đánh dấu: danh sách vai trò được hạ P1 và bác bỏ (CHK010), và người
  nhận việc dùng chung với F16, F17 (CHK009, CHK018). Giữ sàn P1 khi xếp lại do F01 làm, đồng hồ chung của
  nhật ký do F02 làm; F18 chỉ nối cổng (T016, T018).
- Cỡ M trong danh mục có thể thấp so với phạm vi GĐ1 (khoảng 39 giờ công); xem câu hỏi mở cho trưởng nhóm.
