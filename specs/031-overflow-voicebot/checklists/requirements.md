# Danh sách kiểm chất lượng đặc tả (Checklist): F31 — Voicebot nhận cuộc gọi tràn

**Mục đích (Purpose)**: kiểm spec đủ, rõ, đo được và nhất quán trước khi lập plan và tasks
**Ngày tạo (Created)**: 2026-12-11
**Tính năng (Feature)**: [spec.md](../spec.md)

**Người sở hữu (Review Ownership)**: Tiến (chủ F31 theo #2) rà, Vai A duyệt. Chỉ đánh `[x]` khi người duyệt xác nhận.
**Ý nghĩa ô đánh dấu (Marker Semantics)**: `[x]` nghĩa là yêu cầu đã được rà và đạt chất lượng; KHÔNG có nghĩa là mã đã làm xong.

Mọi ô để trống chờ người duyệt. Dưới mỗi mục là ghi chú tự rà của người viết (11/12/2026).

## Chất lượng nội dung

- [ ] CHK001 Spec không nêu tên công nghệ, khung phần mềm hay đường dẫn mã ngoài mục "Hiện trạng"?
  - Tự rà: đạt; bộ kiểm `--strict` không báo S-TECH. Tên bộ nhận dạng giọng nói, giao thức tổng đài, biến cấu hình chỉ nằm ở plan.md,
    research.md, data-model.md và contracts/.
- [ ] CHK002 Spec tập trung vào giá trị cho người gọi và cán bộ trực, đọc được bởi người không làm kỹ thuật?
  - Tự rà: đạt; mỗi story mở bằng một cảnh (đêm lũ hai cán bộ đang nghe máy và ba cuộc gọi chờ, bà Năm trả lời trong tiếng mưa lúc 2
    giờ sáng, ông sửa "năm người" thành "sáu người", Vai A sửa câu giới thiệu, người chỉ huy nghe lại hồ sơ cuộc gọi của bà Năm, cán
    bộ Hà bấm "Nhận cuộc gọi", đội gọi thử bằng trình duyệt khi chưa có tổng đài) và "Vì sao ưu tiên này" nói bằng hậu quả (người đang nguy hiểm bị xếp nhầm, đội mang thiếu xuồng, lời khuyên sai lúc
    khẩn cấp, tranh cãi "tôi đã gọi mà không ai tới").
- [ ] CHK003 Đủ mọi mục bắt buộc của mẫu dự án?
  - Tự rà: đạt; bộ kiểm không báo thiếu mục.

## Đầy đủ yêu cầu

- [ ] CHK004 Không còn điểm đánh dấu cần làm rõ; tám câu hỏi đã trả lời ở "Phiên 2026-12-11"?
  - Tự rà: đạt; ai quyết người hay bot; "không rõ" gồm những gì; bot làm gì khi chờ người ở nhánh nguy hiểm; đọc lại bằng giọng gì và
    địa chỉ có rời hệ thống không; ai duyệt kịch bản và câu hỏi y tế; ghi âm có báo không và âm thanh đi đâu; đặt bot trên đường dây
    nào; kiểm và demo thế nào khi chưa có tổng đài.
- [ ] CHK005 Sáu tiêu chí của F31 ở `docs/FEATURES.md` mục 3 có mặt với mã AC-F31-01…06?
  - Tự rà: đạt; chép nguyên văn (đã so khớp sau khi gộp khoảng trắng); chỉ thêm ghi chú "tiêu chí N của danh mục".
- [ ] CHK006 Mỗi yêu cầu chức năng FR-001…012 kiểm được và dẫn tới ít nhất một AC?
  - Tự rà: đạt; mỗi FR ghi AC trong ngoặc; 29 AC đều được ít nhất một FR dẫn tới.
- [ ] CHK007 Tiêu chí thành công đo được, không nêu công nghệ, con số chưa đo có `[Mục tiêu]`?
  - Tự rà: đạt; SC-001…006 gắn `[Mục tiêu]`; SC-006 chỉ yêu cầu đo trước và sau khi bật bot trong diễn tập, ghi kèm mã commit, không
    đặt ngưỡng.
- [ ] CHK008 Trường hợp biên có người nói tiếng dân tộc hay giọng khó nghe, "không" kèm từ nguy hiểm, số ẩn, một số gọi nhiều lần,
  người báo hộ, bấm 0 bất kỳ lúc nào, tổng đài mất kết nối giữa cuộc gọi, người gọi nói "không sao rồi" sau khi đã có P1 tạm, phát
  lại và diễn tập?
  - Tự rà: đạt; 9 trường hợp biên.
- [ ] CHK009 Có kịch bản cho các rủi ro chính: bot nhận khi còn người rảnh, người nguy hiểm bị xếp vào nhánh "không", bot tự kết thúc
  cuộc gọi nguy hiểm, người gọi gác máy khi chờ, nhận dạng nghe sai trường quan trọng, bot nói câu ngoài kịch bản hay khuyên y tế,
  âm thanh rời hệ thống, hai cán bộ cùng nhận, nhận dạng hỏng giữa đợt tràn?
  - Tự rà: đạt; AC-F31-01, AC-F31-03 và AC-F31-10, AC-F31-12 và AC-F31-14, AC-F31-13, AC-F31-04 và AC-F31-15, AC-F31-05 và
    AC-F31-19, AC-F31-06, AC-F31-26, AC-F31-29.
- [ ] CHK010 Phạm vi có ranh giới rõ với F20 (nhận dạng giọng nói), F11 (xếp ưu tiên), F16 (gửi tin), F10 (danh sách cần gọi lại),
  F36 (tổng đài 113)?
  - Tự rà: đạt; Tóm tắt ghi F31 không nhận dạng giọng nói (F20), không xếp ưu tiên (F11) và không gửi tin (F16); mục "Ngoài phạm
    vi" liệt kê phần còn lại, gồm không đặt bot trên 112, 113, 114, 115.

## Nhất quán với tính năng khác

- [ ] CHK011 Mọi phần của cuộc gọi đi qua `accept` của F05 với khóa idempotency, không có đường tắt tạo sự vụ; giữ kênh `hotline` đã
  có trong enum?
  - Tự rà: đạt; contracts/dialog-flow.md mục 4; khóa (mã phiên, tên phần), `source_ref = call:<mã phiên>`.
- [ ] CHK012 Sàn P1 của câu sàng lọc do luật tính mạng của F11 quyết, không do bot; giá trị mới của enum `Hazard` chờ chủ F01 đồng ý?
  - Tự rà: đạt; T033 (chờ research.md Q6), T034; Q6 ghi giả định khi chủ F01 chưa đồng ý: không bật bot trên đường dây thật.
- [ ] CHK013 Danh sách cần gọi lại thuộc F10, tin mã phiếu dùng mẫu của F16 qua POL-002?
  - Tự rà: đạt; data-model.md mục 3 (lý do `cuoc_goi_nguy_hiem_gac_may`), T037; T042, T048.
- [ ] CHK014 Luật phát câu thoại mới không tự đánh số trùng danh mục của F18?
  - Tự rà: đạt; T053 ghi "số luật do chủ F18 cấp, F31 không tự đánh số".
- [ ] CHK015 Bật bộ nối tổng đài thật dùng đúng cơ chế bật kênh có điều kiện của F30, không có cơ chế thứ hai?
  - Tự rà: đạt; T075 thêm kênh `tong_dai` vào `backend/src/cuunan/api/channels.py` của F30; bản ghi `CHANNEL:TOGGLED` của F30.

## An toàn và dữ liệu cá nhân

- [ ] CHK016 Âm thanh và bản phiên âm không rời hệ thống, kể cả để đọc lại địa chỉ?
  - Tự rà: đạt; FR-008; AC-F31-06; đọc lại ghép từ đoạn ghi sẵn trong danh sách đóng, tên ngoài danh mục không đọc lại (AC-F31-15).
- [ ] CHK017 Số người gọi chỉ ở kho liên lạc của F05, nhật ký và phiên chỉ có băm; âm thanh bị xóa khi hết hạn lưu?
  - Tự rà: đạt; bảng "Dữ liệu cá nhân"; data-model.md mục 7 ghi payload không có số thô hay nguyên văn lời người gọi; AC-F31-23.
- [ ] CHK018 Người gọi được báo là đang nói với trợ lý tự động và cuộc gọi được ghi âm; người đọc câu thoại có văn bản đồng ý?
  - Tự rà: đạt; AC-F31-02, AC-F31-22; mục "Giả định"; câu báo ghi âm chốt cùng chủ F28 (research.md Q4).

## Sẵn sàng cho plan

- [ ] CHK019 Đủ thông tin để chọn bộ nối tổng đài, cổng tràn, bảng chuyển hội thoại, bộ phân loại sàng lọc và cách đọc lại mà không
  phải hỏi lại?
  - Tự rà: đạt; research.md R-01…R-14 trả lời; tổng đài cụ thể và năng lực máy nhận dạng là câu hỏi Q1, Q2 cho đợt 2, không đổi spec.
- [ ] CHK020 Mọi story ở GĐ2+, kết nối tổng đài có bản giả lập ghi "mô phỏng" và cùng bộ kiểm thử hợp đồng với bản thật?
  - Tự rà: đạt; bảy story gắn `[GĐ2+]`; AC-F31-27, AC-F31-28; contracts/telephony-adapter.md.

## Ghi chú (Notes)

- Spec được viết ngày 11/12/2026 sau khi đọc mã ở commit dace1a6, spec F20, F11, F10 (PR #20), F05 (PR #23), F16 (PR #24) và F30
  (PR #35).
- Bộ kiểm `python tools/check_specs.py --strict specs/031-overflow-voicebot` cần bản có nhãn `[GĐ2+]` (PR #29).
