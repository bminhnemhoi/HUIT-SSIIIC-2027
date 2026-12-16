# Danh sách kiểm chất lượng yêu cầu (Checklist): F20 — Đầu vào giọng nói tiếng Việt

**Mục đích (Purpose)**: kiểm spec F20 đủ, rõ, đo được, nhất quán và khớp hiến pháp trước khi lập kế hoạch và làm việc
**Ngày tạo (Created)**: 2026-12-10
**Tính năng (Feature)**: [spec.md](../spec.md)

**Ghi chú**: danh sách sinh từ spec, plan và tasks của tính năng. Bản nháp do Minh chuẩn bị để Tiến (chủ spec theo #2) dùng hoặc sửa.
**Người sở hữu (Review Ownership)**: người duyệt yêu cầu (Vai A). Chỉ đánh `[x]` khi người duyệt xác nhận tiêu chí đã đạt.
**Ý nghĩa ô đánh dấu (Marker Semantics)**: `[x]` nghĩa là yêu cầu đã được rà và đạt chất lượng; KHÔNG có nghĩa là mã đã làm xong.

## Độ đầy đủ của nội dung

- [ ] CHK001 Spec không chứa tên công nghệ, tên bộ nhận dạng hay tên mô hình ngoài mục Hiện trạng; các tên đó chỉ nằm ở plan.md và research.md?
- [ ] CHK002 Đủ 16 mục bắt buộc của mẫu, mỗi mục có nội dung thật (không còn chỗ trống của mẫu)?
- [ ] CHK003 Các thuật ngữ "bản phiên âm", "độ tin cậy", "cờ đọc lại", "WER", "bản chép chuẩn", "phần chọn" và "phần kiểm" được giải nghĩa ở lần đầu cho người không chuyên kỹ thuật?
- [ ] CHK004 Phạm vi GĐ0 (chỉ bản ghi đã phiên âm sẵn, không âm thanh) nói rõ và khớp báo cáo nâng cấp mục 10.1 và `docs/FEATURES.md` mục 5.3?

## Hiến pháp và cổng CC

- [ ] CHK005 Mục "Vai trò của LLM" nói rõ mô hình ngôn ngữ không phiên âm, không chấm độ tin cậy, không gỡ cờ, không quyết mức; bộ nhận dạng cũng chỉ sinh văn bản? (CC-04, AG2)
- [ ] CHK006 Yêu cầu "độ tin cậy phiên âm không bao giờ làm giảm mức" có kịch bản kiểm được (AC-F20-11, AC-F20-14) và có ghi luật tính mạng vẫn chạy với từ nghe không chắc? (AG4, I3)
- [ ] CHK007 Lỗi đã biết "tự hạ P1" được đặt đúng chủ (F01 sửa, F11 kiểm lại) và F20 chỉ thêm kiểm thử hồi quy, không dẫn mã kịch bản của spec khác? (AC-F20-07)
- [ ] CHK008 Bảng "Hành động có hậu quả" có vai phê duyệt và mã luật cho hạ P1, sửa trường có cờ, gửi bản phiên âm ra mô hình bên ngoài, xóa âm thanh, công bố WER? (CC-01)
- [ ] CHK009 Bản ghi phiên âm trong nhật ký là đúng một bản mỗi lần, chỉ có mã băm và số, không có âm thanh hay văn bản? (CC-06, CC-08)
- [ ] CHK010 Bất biến AG1, AG6, AG7 của danh mục đều có cách giữ và kịch bản chứng minh?

## Dữ liệu cá nhân và OFFLINE

- [ ] CHK011 Mọi trường dữ liệu cá nhân F20 chạm tới (âm thanh, bản phiên âm, số đọc bằng lời, giọng vùng, bản ghi đồng ý) có nơi lưu, người được xem và có đi ra ngoài hay không? (CC-08)
- [ ] CHK012 Spec nói rõ âm thanh không rời hệ thống ở mọi chế độ, kể cả ONLINE, và chỉ bản phiên âm đã che số của dữ liệu tổng hợp mới có thể đi ra mô hình bên ngoài sau POL-003, vì bước che chưa bắt tên, địa chỉ, số máy bàn (FR-017)? (AG6)
- [ ] CHK013 Hành vi ở ONLINE, DEGRADED, OFFLINE được mô tả; nhãn `live`, `cached` của bản phiên âm tách khỏi nhãn `live`, `cached`, `rules` của phiếu? (CC-07, AG7)
- [ ] CHK014 Giả định "GĐ1 chỉ xử lý ghi âm tổng hợp có đồng ý, âm thanh để ngoài kho mã công khai" được trưởng nhóm chấp nhận?

## Kịch bản chấp nhận và số đo

- [ ] CHK015 Ba tiêu chí ở `docs/FEATURES.md` mục 3 có mặt nguyên văn với mã AC-F20-01 tới AC-F20-03, giữ "50–100" và "(không đặt mục tiêu)"?
- [ ] CHK016 Mọi con số chưa đo (15 giây, 0,6, 120 giây, 10 MB, 95%) có nhãn [Mục tiêu] hoặc nằm trong plan với nhãn đó? (AG8)
- [ ] CHK017 Có kịch bản dùng đầu vào thực địa: tên đơn vị cũ (AC-F20-05, AC-F20-12), số đọc bằng chữ (AC-F20-12, AC-F20-20), người gọi tự sửa (AC-F20-14)? (CC-12)
- [ ] CHK018 Báo cáo WER phân biệt phần chọn và phần kiểm, chia theo người đọc, ghi "chưa đại diện"? (AC-F20-17, AC-F20-18)
- [ ] CHK019 Mỗi AC có đúng một dòng ở mục Hiện trạng; trạng thái "Một phần" có đường dẫn mã đã đọc; không AC nào ghi "Đạt" khi chưa có kiểm thử?

## Nhất quán với tính năng khác

- [ ] CHK020 Spec dẫn chiếu, không đặc tả lại, phần của F03 (hàng "Cần người xem"), F04 (kênh phát lại), F05 (đường nhận từ bot), F06 (che số, số ghép bằng chữ), F08 (đổi tên đơn vị), F13 (sửa trường), F16 (tin phản hồi), F24 (bảng khai, sổ đóng băng)?
- [ ] CHK021 Hàm bỏ chú thích của GĐ0 không xung đột với thay đổi GĐ0 của F06 trên bộ chuẩn hóa và bộ quy tắc (một dòng gọi, tệp riêng)?
- [ ] CHK022 Cách gỡ cờ "đọc lại" dùng đúng thao tác sửa trường của F13 ở GĐ1, và F13 đã đồng ý cho xác nhận giữ nguyên giá trị có lý do?

## Ghi chú (Notes)

- Chỉ đánh `[x]` sau khi người duyệt xác nhận tiêu chí chất lượng yêu cầu đã đạt.
- Để trống khi yêu cầu còn cần làm rõ, sửa, hoặc chưa được người duyệt đánh giá.
- `/speckit-implement` đọc trạng thái ô đánh dấu như một cổng và không được sửa chúng.
- `checklists/requirements.md` có vòng đời riêng do `/speckit-specify` và `/speckit-clarify` quản lý.
- Ghi nhận xét và phát hiện ngay dưới mục liên quan; dẫn liên kết tới tài liệu nguồn.
