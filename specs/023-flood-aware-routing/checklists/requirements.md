# Danh sách kiểm chất lượng đặc tả (Checklist): F23 — Định tuyến tránh đa giác ngập

**Mục đích (Purpose)**: kiểm spec đủ, rõ, đo được và nhất quán trước khi lập plan và tasks
**Ngày tạo (Created)**: 2026-12-10
**Tính năng (Feature)**: [spec.md](../spec.md)

**Ghi chú**: danh sách theo bước kiểm chất lượng của `/speckit-specify`, viết lại bằng mẫu tiếng Việt của dự án.
**Người sở hữu (Review Ownership)**: chủ spec (dòng "Chủ spec" của spec.md, theo #2) rà trước, Vai A duyệt. Chỉ đánh `[x]` khi người duyệt xác nhận.
**Ý nghĩa ô đánh dấu (Marker Semantics)**: `[x]` nghĩa là yêu cầu đã được rà và đạt chất lượng; KHÔNG có nghĩa là mã đã làm xong.

Mọi ô để trống chờ người duyệt. Dưới mỗi mục là ghi chú tự rà của người soạn bản nháp (10/12/2026).

## Chất lượng nội dung

- [ ] CHK001 Spec không nêu tên công nghệ, khung phần mềm hay đường dẫn mã ngoài mục "Hiện trạng"?
  - Tự rà: đạt; `python tools/check_specs.py --strict` không báo S-TECH. Bộ định tuyến, dịch vụ bản đồ trực tuyến
    và tên nhánh tích hợp chỉ có tên thật trong mục Hiện trạng và trong plan.md.
- [ ] CHK002 Spec tập trung vào giá trị cho người chỉ huy, cán bộ trực, đội và người dân, đọc được bởi người không
  làm kỹ thuật?
  - Tự rà: đạt; mỗi story có "Vì sao ưu tiên này" nói bằng rủi ro nghiệp vụ (xe đi qua đường đã chìm, ca nô bị tính
    như xe, phê duyệt tuyến không nhìn thấy, trình bày mục tiêu như kết quả).
- [ ] CHK003 Đủ mọi mục bắt buộc của mẫu dự án (16 mục cấp 2)?
  - Tự rà: đạt; linter không báo S-SECTION.

## Đầy đủ yêu cầu

- [ ] CHK004 Không còn điểm cần làm rõ; ba câu hỏi đã trả lời ở "Phiên 2026-12-10"?
  - Tự rà: đạt; ba câu: phạm vi GĐ0 (chỉ trung thực, AC-F23-05), nghĩa của `closures_snapshot` và "đổi phiên bản"
    (mã nội dung, AC-F23-02), sự vụ nằm trong vùng ngập (điểm tiếp cận ở mép, AC-F23-06).
- [ ] CHK005 Bốn tiêu chí của F23 ở `docs/FEATURES.md` mục 3 có mặt nguyên văn với mã AC-F23-01…04?
  - Tự rà: đạt; chỉ thay tên công nghệ lưới ở AC-F23-03 bằng "lưới ô lục giác". Số thứ tự mục trong danh sách giữ
    đúng số của tiêu chí gốc (3 và 4) để không mất con số.
- [ ] CHK006 Mỗi yêu cầu chức năng FR-001…019 kiểm được và dẫn tới ít nhất một AC?
  - Tự rà: đạt; mỗi FR ghi AC trong ngoặc.
- [ ] CHK007 Tiêu chí thành công đo được, không nêu công nghệ, con số chưa đo có `[Mục tiêu]`?
  - Tự rà: đạt; SC-001…007 đều gắn `[Mục tiêu]`. Hai số đã đo trong spec (44/59 sự vụ S1 nằm trong vùng ngập tổng hợp;
    8 đội, 5 ca nô) ghi `[Đã đo: …]` kèm nguồn.
- [ ] CHK008 Trường hợp biên có tin không dấu, tên đơn vị cũ, vị trí mức xã, tọa độ ngoài vùng, đa giác hỏng, bộ định
  tuyến chậm, lớp chặn đổi lúc chờ duyệt, câu chèn lệnh trong tin người dân?
  - Tự rà: đạt; 14 trường hợp biên, gồm lớp vùng ngập tổng hợp của S1 (bằng chứng tự xác nhận, issue #13 mục 6.3),
    vùng chặn sau khởi động lại và P1 không tới được (không tự sang `ESCALATED`).
- [ ] CHK009 Phạm vi có ranh giới rõ với F14, F08, F10, F12, F15 và nhánh tích hợp bản đồ trực tuyến đang làm?
  - Tự rà: đạt; "Ngoài phạm vi" và "Phụ thuộc" nêu việc nào F23 làm, việc nào dùng lại (nhãn nguồn thời gian, bảng
    thời gian lưu sẵn, kỹ năng và sức chứa của F14; thay dữ liệu vùng ngập của F10; nền bản đồ của F12; cổng ma trận
    của nhánh tích hợp).
- [ ] CHK010 Phụ thuộc và giả định được nêu, gồm F14 của danh mục?
  - Tự rà: đạt. Giả định cần xác nhận: tốc độ theo phương tiện, dung sai 5 m, thời hạn 2 giây, cổng ma trận được gộp
    trước GĐ1, phần GĐ0 "tuyến tính sẵn" dời sang GĐ1.

## Hiến pháp và cổng CC

- [ ] CHK011 Bảng "Hành động có hậu quả" có vai trò phê duyệt, điểm dừng và mã luật cho mọi hành động (CC-01, CC-05)?
  - Tự rà: đạt; 4 hành động. Vẽ và gỡ vùng chặn là hành động nội bộ, chỉ người làm được, có nhật ký; chưa có luật
    chính sách riêng (xem câu hỏi gửi trưởng nhóm).
- [ ] CHK012 Mục "Vai trò của LLM" nói rõ LLM không chọn tuyến và không đổi được tuyến (CC-04)?
  - Tự rà: đạt; tính năng không dùng LLM; AC-F23-09 kiểm tính tất định.
- [ ] CHK013 Mọi trường dữ liệu cá nhân có ghi nơi lưu, người được xem, có đi ra ngoài không (CC-08)?
  - Tự rà: đạt; tọa độ sự vụ và hình học tuyến là dữ liệu nhạy cảm; nhật ký chỉ có mã tuyến và mã băm (AC-F23-12).
- [ ] CHK014 Hành vi ở ONLINE, DEGRADED, OFFLINE được mô tả và kiểm được (CC-07)?
  - Tự rà: đạt; OFFLINE là chế độ demo; dự phòng khi bộ định tuyến vắng kiểm bằng AC-F23-13.
- [ ] CHK015 Bất biến AG2, I1 của danh mục có kịch bản chứng minh?
  - Tự rà: đạt; AG2 → AC-F23-09, I1 → AC-F23-12; thêm I3, I7, AG3–AG8.

## Sẵn sàng triển khai

- [ ] CHK016 Mục "Hiện trạng" có bằng chứng thật (tệp:dòng, tên kiểm thử) cho mọi AC "Một phần"?
  - Tự rà: đạt; đối chiếu commit f79e2cc bằng cách đọc tệp. Không chạy bộ kiểm thử (máy thiếu bộ nhớ), nên không AC
    nào ghi "Đạt".
- [ ] CHK017 Mỗi AC "Chưa" hoặc "Một phần" có việc trong tasks.md và có dòng trong ma trận AC → kiểm thử?
  - Tự rà: đạt; linter không báo S-STATUS hay T-MATRIX.
- [ ] CHK018 Story GĐ0 đủ nhỏ để xong trước 16:00 11/12?
  - Tự rà: đạt; khối GĐ0 còn 3 việc, 1,5 giờ công (Vai A 1h, Vai E 0,5h), không chạm mã sản phẩm.
- [ ] CHK019 Khối GĐ1 vừa cỡ L của danh mục?
  - Tự rà: CHƯA ĐẠT. Ước lượng GĐ1 là 40 việc, 86,5 giờ công, khoảng 10,8 ngày-người, lớn hơn cỡ L (4–6 ngày-người)
    của `docs/FEATURES.md` mục 2. Cắt hết danh sách cắt trong tasks.md (T028, T027, T038) vẫn còn 78,5 giờ.
    (Bản rà 10/12 thêm T042, T043: vùng chặn do người vẽ phải còn sau khởi động lại, FR-019.) Cần
    trưởng nhóm quyết (câu hỏi số 1 bên dưới).

## Ghi chú (Notes)

- Chỉ đánh `[x]` sau khi người duyệt xác nhận; để trống khi còn cần làm rõ.
- Đây là bản nháp cho chủ spec. Chủ spec rà các giả định ở CHK010 trước khi Vai A duyệt.
- Câu hỏi chỉ nhóm quyết được, kèm giả định mặc định mà bản nháp đang dùng:
  1. Phạm vi GĐ1 vượt cỡ L (CHK019). Mặc định: giữ phạm vi; trễ thì cắt theo thứ tự ở `tasks.md`: T028 (gợi ý từ nút
     "Không tiếp cận được" của đội), rồi T027 (công cụ vẽ trên bản đồ; vùng chặn vẫn thêm được qua API), rồi T038 (đo
     hiệu năng; SC-003 giữ [Mục tiêu]).
  2. Laptop demo Chung kết có chạy được dịch vụ định tuyến cục bộ không. Mặc định: có, bật riêng; nếu thiếu bộ nhớ thì
     dùng tuyến tính sẵn cho kịch bản Chung kết, gắn nhãn `cached`.
  3. Ai thay lớp vùng ngập tổng hợp bằng lớp ngập thật. Mặc định: F10 (issue #13 mục 10); F23 chỉ đọc lớp đó.
  4. Sửa lời "tuyến tránh ngập tính sẵn" ở đâu. Mặc định: Vai A sửa kịch bản demo, slide và báo cáo ngắn; báo cáo dự
     án mục 10.1 thêm một dòng ghi chú "dời sang GĐ1".
  5. Ai được gỡ vùng chặn do người khác vẽ, có cần luật chính sách riêng không. Mặc định: `truc_xa` và `chi_huy` đều
     được, bắt buộc lý do, nhật ký ghi; chưa thêm luật.
  6. Có dùng lưới ô lục giác cho ca nô ở GĐ1 không. Mặc định: không; dùng đường chim bay để khỏi thêm phụ thuộc.
