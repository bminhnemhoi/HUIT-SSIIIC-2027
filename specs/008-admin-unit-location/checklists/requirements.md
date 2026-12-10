# Danh sách kiểm chất lượng đặc tả (Checklist): F08 — Chuẩn hóa vị trí: đơn vị hành chính cũ sang mới

**Mục đích (Purpose)**: kiểm spec đủ, rõ, đo được và nhất quán trước khi lập plan và tasks
**Ngày tạo (Created)**: 2026-12-10
**Tính năng (Feature)**: [spec.md](../spec.md)

**Người sở hữu (Review Ownership)**: chủ spec rà trước, Vai A duyệt. Chỉ đánh `[x]` khi người duyệt xác nhận.
**Ý nghĩa ô đánh dấu (Marker Semantics)**: `[x]` nghĩa là yêu cầu đã được rà và đạt chất lượng; KHÔNG có nghĩa là mã đã làm xong.

Mọi ô để trống chờ người duyệt. Dưới mỗi mục là ghi chú tự rà của người viết bản nháp (10/12/2026).

## Chất lượng nội dung

- [ ] CHK001 Spec không nêu tên công nghệ, khung phần mềm hay đường dẫn mã ngoài mục "Hiện trạng"?
  - Tự rà: đạt; tên nhánh tích hợp bản đồ và tên dịch vụ tra địa chỉ chỉ nằm ở plan.md, research.md; spec gọi là
    "phần đang làm ở một nhánh riêng (xem plan.md)".
- [ ] CHK002 Spec tập trung vào giá trị cho cán bộ trực, người chỉ huy, đội cứu hộ và người dân?
  - Tự rà: đạt; mỗi story có "Vì sao ưu tiên này" nói bằng rủi ro nghiệp vụ (đội đi sai chỗ, sự vụ không ai hỏi lại,
    vòng nhỏ làm vị trí trông chính xác hơn thật).
- [ ] CHK003 Đủ mọi mục bắt buộc của mẫu dự án?
  - Tự rà: đạt; linter không báo S-SECTION.

## Đầy đủ yêu cầu

- [ ] CHK004 Không còn điểm đánh dấu cần làm rõ; ba câu hỏi đã trả lời ở "Phiên 2026-12-10"?
  - Tự rà: đạt; ba câu: vùng so "ngoài địa bàn" (dùng vùng của F01), độ dài và nguồn của Plus Code, nghĩa của "chỉ có
    tên tỉnh" khi tên tỉnh trùng tên phường. Câu thứ ba làm người ở phường Phú Yên viết trơn "Phú Yên" bị hỏi lại một
    lần; chờ trưởng nhóm xác nhận.
- [ ] CHK005 Bốn tiêu chí của F08 ở `docs/FEATURES.md` mục 3 có mặt nguyên văn với mã AC-F08-01…04?
  - Tự rà: đạt; mỗi mục ghi số tiêu chí của danh mục; giữ "≥ 50", "≥ 95%" và nhãn `[Mục tiêu]`.
- [ ] CHK006 Mỗi yêu cầu chức năng FR-001…019 kiểm được và dẫn tới ít nhất một AC?
  - Tự rà: đạt; FR-017 (tất định, không mạng) và FR-018 (mô hình chỉ gợi ý đoạn địa chỉ) dẫn tới bảng bất biến AG7,
    AG2.
- [ ] CHK007 Tiêu chí thành công đo được, không nêu công nghệ, con số chưa đo có `[Mục tiêu]`?
  - Tự rà: đạt; số đã có (0,955 trên S1, vòng 1 km chứa 12/27, 941,8 km) mang nhãn đã đo kèm nguồn; S1 ghi là tập
    phát triển, nhãn chưa rà.
- [ ] CHK008 Trường hợp biên có tin không dấu, viết tắt, tên cũ, tên tỉnh trùng tên phường, Plus Code ngắn sai xã, tọa
  độ ngoài địa bàn, tin cấp số nhà khi không có mạng, tên xã trùng ở hai vùng?
  - Tự rà: đạt; các ca đều có trong kịch bản chấp nhận và trường hợp biên.
- [ ] CHK009 Phạm vi có ranh giới rõ với F01 (vùng hoạt động), F09 (luật gộp), F12 (bản đồ), F14 (chặn ngoài địa bàn
  ở bước đề xuất), F17 (vùng tròn CAP), F05 và F16 (kênh hỏi lại, nút gửi vị trí), và phần đang làm ở nhánh riêng?
  - Tự rà: đạt; mục "Ngoài phạm vi" và "Phụ thuộc" nêu từng ranh giới. Phiên rà ngày 10/12/2026: cách vẽ vòng bất định
    giao cho F12 (T034, T036 của F12), F08 chỉ tính bán kính và gửi trong dữ liệu sự vụ; F12 còn T029, T035 trùng việc
    máy chủ của F08, chờ chủ F12 bỏ (research.md, câu hỏi số 2).
- [ ] CHK010 Phụ thuộc và giả định được nêu, trong đó có F01, F07 của danh mục?
  - Tự rà: đạt; thêm F06, F09, F12, F14, F17, F05, F16, F22. Nguồn ranh giới xã cho GĐ1 chưa chọn (research.md R-06).

## Hiến pháp và cổng CC

- [ ] CHK011 Bảng "Hành động có hậu quả" có vai trò phê duyệt, điểm dừng và mã luật cho mọi hành động (CC-01, CC-05)?
  - Tự rà: đạt; ba hành động. Gửi câu hỏi lại dùng mẫu đã duyệt qua POL-002; ghim là thao tác của người; gạt tọa độ
    ngoài địa bàn là hành động an toàn không gửi gì ra ngoài.
- [ ] CHK012 Mục "Vai trò của LLM" nói rõ mô hình chỉ gợi ý đoạn địa chỉ, không sinh tọa độ hay mã xã (CC-04)?
  - Tự rà: đạt.
- [ ] CHK013 Mọi trường dữ liệu cá nhân có ghi nơi lưu, người được xem, có đi ra ngoài không (CC-08)?
  - Tự rà: rủi ro đã ghi; bản ghi ghim vị trí trong nhật ký hiện còn tọa độ thô, F02 sửa trước giờ đóng băng. Nếu việc
    đó của F02 bị cắt, CC-08 của plan.md phải đổi thành VI PHẠM và cần Vai A duyệt.
- [ ] CHK014 Hành vi ở ONLINE, DEGRADED, OFFLINE được mô tả và kiểm được (CC-07)?
  - Tự rà: đạt; bước định vị giống nhau ở ba chế độ và kiểm ở OFFLINE; phần trực tuyến thuộc nhánh riêng.
- [ ] CHK015 Bất biến AG1, AG2, AG4, AG5, AG7, AG8, I7 có kịch bản chứng minh?
  - Tự rà: đạt; bảng "Bất biến liên quan".

## Sẵn sàng triển khai

- [ ] CHK016 Mục "Hiện trạng" có bằng chứng thật (tệp:dòng, tên kiểm thử) cho mọi AC "Một phần" và "Đạt"?
  - Tự rà: đạt; đối chiếu commit f79e2cc bằng cách đọc tệp và gọi bước định vị với chuỗi tổng hợp. AC-F08-01 ghi "Một
    phần" vì hành vi đúng nhưng chưa có kiểm thử cho ca cấp thôn có huyện viết tắt. Phiên rà ngày 10/12/2026 hạ AC-F08-06
    từ "Đạt" xuống "Một phần": kiểm thử chỉ kiểm bộ giải, còn `Location` "không rõ" vẫn mang mã xã đoán (T035, T036).
- [ ] CHK017 Mỗi AC "Chưa" hoặc "Một phần" có việc trong tasks.md và có dòng trong ma trận AC → kiểm thử?
  - Tự rà: đạt; linter không báo S-STATUS hay T-MATRIX.
- [ ] CHK018 Story GĐ0 đủ nhỏ để xong trước 16:00 11/12?
  - Tự rà: rủi ro vừa. Khối GĐ0 còn 21 việc, khoảng 12 giờ công, nặng nhất ở Vai E (5h) và Vai D (4,5h) trong khi Vai D
    còn bản vá vùng hoạt động của F01 và việc bản đồ của F12; thứ tự cắt đã ghi trong tasks.md (phần web của T017,
    T018 trước, rồi phần chặn mã ngắn).

## Ghi chú (Notes)

- Chỉ đánh `[x]` sau khi người duyệt xác nhận; để trống khi còn cần làm rõ.
- Điểm cần trưởng nhóm quyết trước khi đánh dấu: hỏi lại thừa với "Phú Yên" viết trơn (CHK004), ai làm vòng bất định
  trên web (CHK009), nguồn ranh giới xã cho GĐ1 (CHK010), tải việc Vai D trước giờ đóng băng (CHK018).
