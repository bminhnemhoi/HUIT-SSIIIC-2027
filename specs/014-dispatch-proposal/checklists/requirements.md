# Danh sách kiểm chất lượng đặc tả (Checklist): F14 — Đề xuất điều động và cổng phê duyệt

**Mục đích (Purpose)**: kiểm spec đủ, rõ, đo được và nhất quán trước khi lập plan và tasks
**Ngày tạo (Created)**: 2026-12-10
**Tính năng (Feature)**: [spec.md](../spec.md)

**Người sở hữu (Review Ownership)**: chủ spec rà trước, Vai A duyệt. Chỉ đánh `[x]` khi người duyệt xác nhận.
**Ý nghĩa ô đánh dấu (Marker Semantics)**: `[x]` nghĩa là yêu cầu đã được rà và đạt chất lượng; KHÔNG có nghĩa là mã đã làm xong.

Mọi ô để trống chờ người duyệt. Dưới mỗi mục là ghi chú tự rà của người soạn bản nháp (10/12/2026).

## Chất lượng nội dung

- [ ] CHK001 Spec không nêu tên công nghệ, khung phần mềm hay đường dẫn mã ngoài mục "Hiện trạng"?
  - Tự rà: đạt; `python tools/check_specs.py --strict` không báo S-TECH. Tên bộ giải, khung điều phối và nhánh
    tích hợp bản đồ chỉ nằm trong mục Hiện trạng; phần còn lại viết "bộ giải", "luồng điều động".
- [ ] CHK002 Spec tập trung vào giá trị cho người chỉ huy, cán bộ trực, đội và người dân, đọc được bởi người không
  làm kỹ thuật?
  - Tự rà: đạt; mỗi story có "Vì sao ưu tiên này" nói bằng rủi ro nghiệp vụ (P2 chiếm chỗ P1, đội đi 941 km, nhãn
    nói sai nguồn thời gian).
- [ ] CHK003 Đủ mọi mục bắt buộc của mẫu dự án (16 mục cấp 2)?
  - Tự rà: đạt; linter không báo S-SECTION.

## Đầy đủ yêu cầu

- [ ] CHK004 Không còn điểm đánh dấu cần làm rõ; ba câu hỏi đã trả lời ở "Phiên 2026-12-10"?
  - Tự rà: đạt; ba câu: thứ tự bậc P1 > P2 (AC-F14-01, AC-F14-05), P1 chưa có đội ở lại hàng chờ thay vì tự leo
    thang (AC-F14-04, AC-F14-19), cách đo "ngoài địa bàn" và "ngoài tầm với" (AC-F14-06).
- [ ] CHK005 Bốn tiêu chí của F14 ở `docs/FEATURES.md` mục 3 có mặt nguyên văn với mã AC-F14-01…04?
  - Tự rà: đạt; chỉ thay chữ "đồ thị" ở AC-F14-03 bằng "luồng điều động"; giữ ngưỡng "10 sự vụ", "4 đội", "≤ 10
    giây" và nhãn `[Mục tiêu]` ở AC-F14-01.
- [ ] CHK006 Mỗi yêu cầu chức năng FR-001…018 kiểm được và dẫn tới ít nhất một AC?
  - Tự rà: đạt; mỗi FR ghi AC trong ngoặc.
- [ ] CHK007 Tiêu chí thành công đo được, không nêu công nghệ, con số chưa đo có `[Mục tiêu]`?
  - Tự rà: đạt; SC-001…008 đều gắn `[Mục tiêu]`. T043 (24/12/2026) đo SC-002: chưa đạt ở 200 sự vụ, 50 đội, nên giữ `[Mục tiêu]` và ghi số đo bên cạnh.
- [ ] CHK008 Trường hợp biên có tin không dấu, teencode, địa danh trước sáp nhập, vị trí mức xã, không đội nào rảnh,
  bộ giải lỗi, mất mạng giữa lúc duyệt, câu chèn lệnh trong tin người dân?
  - Tự rà: đạt; 11 trường hợp biên. Hai phương án chờ duyệt cùng lúc chỉ được giữ chỗ đội từ GĐ1 (AC-F14-13); GĐ0
    dựa vào quy trình demo.
- [ ] CHK009 Phạm vi có ranh giới rõ với F01, F03, F15, F16, F18, F23 và phần tích hợp bản đồ đang làm ở nhánh khác?
  - Tự rà: đạt; mục "Ngoài phạm vi" và "Phụ thuộc" nêu việc nào F14 làm, việc nào chỉ xác nhận (thôi tự leo thang,
    lưu bền điểm dừng, lời hứa giờ đến).
- [ ] CHK010 Phụ thuộc và giả định được nêu, gồm F03, F11, F18 của danh mục?
  - Tự rà: đạt. Ba giả định cần xác nhận: chuyển AC-F14-03 sang GĐ1, ngưỡng 80 km, lệnh trả về hàng chờ xã do F13 làm.

## Hiến pháp và cổng CC

- [ ] CHK011 Bảng "Hành động có hậu quả" có vai trò phê duyệt, điểm dừng và mã luật cho mọi hành động (CC-01, CC-05)?
  - Tự rà: đạt; 8 hành động, gồm leo thang và chuyển giao ở GĐ1 (người bấm, hệ thống không tự gọi).
- [ ] CHK012 Mục "Vai trò của LLM" nói rõ LLM không chọn đội, không xếp thứ tự và không đổi được lệnh (CC-04)?
  - Tự rà: đạt; GĐ0 không dùng LLM ở điều động; GĐ1 chỉ viết lời diễn giải có kiểm nghĩa.
- [ ] CHK013 Mọi trường dữ liệu cá nhân có ghi nơi lưu, người được xem, có đi ra ngoài không (CC-08)?
  - Tự rà: đạt; tọa độ hộ và tình trạng sức khỏe ghi là dữ liệu nhạy cảm; nguồn thời gian trực tuyến chỉ bật khi có
    hợp đồng xử lý dữ liệu.
- [ ] CHK014 Hành vi ở ONLINE, DEGRADED, OFFLINE được mô tả và kiểm được (CC-07)?
  - Tự rà: đạt; OFFLINE đủ chức năng; nhãn nguồn thời gian kiểm bằng AC-F14-12, nhãn lời diễn giải bằng AC-F14-18.
- [ ] CHK015 Bất biến I1, I4, AG2, AG3 của danh mục có kịch bản chứng minh?
  - Tự rà: đạt; bảng "Bất biến liên quan" có 10 dòng, thêm I7, AG4–AG8.

## Sẵn sàng triển khai

- [ ] CHK016 Mục "Hiện trạng" có bằng chứng thật (tệp:dòng, tên kiểm thử) cho mọi AC "Một phần"?
  - Tự rà: đạt; đối chiếu commit f79e2cc, số dòng kiểm lại bằng cách đọc tệp. Không chạy bộ kiểm thử trong phiên đối
    chiếu (máy thiếu bộ nhớ), nên không AC nào được ghi "Đạt". Lỗi của AC-F14-05 rút từ đọc mã; T006 chứng minh.
- [ ] CHK017 Mỗi AC "Chưa" hoặc "Một phần" có việc trong tasks.md và có dòng trong ma trận AC → kiểm thử?
  - Tự rà: đạt; linter không báo S-STATUS hay T-MATRIX.
- [ ] CHK018 Story GĐ0 đủ nhỏ để xong trước 16:00 11/12?
  - Tự rà: vừa sức nhưng sát. Khối GĐ0 còn 13 việc, 11 giờ công (Vai B 4h, Vai E 5h, Vai D 1,5h, Vai A 0,5h). Thứ
    tự cắt đã ghi trong tasks.md; không cắt ưu tiên theo bậc, chặn ngoài địa bàn và nhãn nguồn thời gian.

## Ghi chú (Notes)

- Chỉ đánh `[x]` sau khi người duyệt xác nhận; để trống khi còn cần làm rõ.
- Đây là bản nháp cho chủ spec. Chủ spec rà các giả định ở CHK010 trước khi Vai A duyệt.
- Bản sửa thôi tự leo thang do F01 làm (F03 kiểm phần đề xuất lại); F14 chỉ xác nhận và ghi lý do (T013), không viết lại.
