# Danh sách kiểm chất lượng đặc tả (Checklist): F16 — Phản hồi người dân

**Mục đích (Purpose)**: kiểm spec đủ, rõ, đo được và nhất quán trước khi lập plan và tasks
**Ngày tạo (Created)**: 2026-12-10
**Tính năng (Feature)**: [spec.md](../spec.md)

**Người sở hữu (Review Ownership)**: Tiến (chủ F16 theo #2) rà, Vai A duyệt. Chỉ đánh `[x]` khi người duyệt xác nhận.
**Ý nghĩa ô đánh dấu (Marker Semantics)**: `[x]` nghĩa là yêu cầu đã được rà và đạt chất lượng; KHÔNG có nghĩa là mã đã làm xong.

Mọi ô để trống chờ người duyệt. Dưới mỗi mục là ghi chú tự rà của người viết (10/12/2026).

## Chất lượng nội dung

- [ ] CHK001 Spec không nêu tên công nghệ, khung phần mềm hay đường dẫn mã ngoài mục "Hiện trạng"?
  - Tự rà: đạt; bộ kiểm `--strict` không báo S-TECH. Tên thư viện, bảng Postgres và cách định tuyến chỉ nằm ở plan.md,
    research.md, data-model.md và contracts/.
- [ ] CHK002 Spec tập trung vào giá trị cho người dân, đọc được bởi người không làm kỹ thuật?
  - Tự rà: đạt; mỗi story có "Vì sao ưu tiên này" nói bằng hậu quả (rời chỗ trú vì tin hứa giờ, đội chạy tới nơi không còn
    ai, người thân không biết đội đã tới chưa).
- [ ] CHK003 Đủ mọi mục bắt buộc của mẫu dự án?
  - Tự rà: đạt; bộ kiểm không báo thiếu mục.

## Đầy đủ yêu cầu

- [ ] CHK004 Không còn điểm đánh dấu cần làm rõ; bốn câu hỏi đã trả lời ở "Phiên 2026-12-10"?
  - Tự rà: đạt; ai được đóng phiếu; GĐ0 trả lời bằng đường nào; câu chữ "đã giao đội"; khi nào gửi "đã xác minh".
- [ ] CHK005 Bốn tiêu chí của F16 ở `docs/FEATURES.md` mục 3 có mặt với mã AC-F16-01…04?
  - Tự rà: đạt; chép nguyên văn ngưỡng, chỉ thêm cách kiểm. AC-F16-03 nêu rõ ba trường được phép.
- [ ] CHK006 Mỗi yêu cầu chức năng FR-001…014 kiểm được và dẫn tới ít nhất một AC?
  - Tự rà: đạt; mỗi FR ghi AC trong ngoặc.
- [ ] CHK007 Tiêu chí thành công đo được, không nêu công nghệ, con số chưa đo có `[Mục tiêu]`?
  - Tự rà: đạt; SC-001…006 gắn `[Mục tiêu]`.
- [ ] CHK008 Trường hợp biên có sự vụ chưa có mã, không có liên lạc, gộp, tách, trả lời sau khi đóng, trả lời trái nhau, tin
  phát lại, mẫu thiếu khe?
  - Tự rà: đạt; 11 trường hợp biên.
- [ ] CHK009 Có kịch bản cho các lỗi đã biết chạm F16?
  - Tự rà: đạt; mẫu "đã giao đội" hứa giờ đến khi đội chưa nhận lệnh (AC-F16-05), không đóng được phiếu `STALE` từ phía người
    báo (AC-F16-04), chỉ người báo sau cùng nhận tin (AC-F16-11), "không tiếp cận được" không báo người dân (AC-F16-16), tin
    phát lại mang kênh gốc (AC-F16-06). Cả năm lỗi tìm thấy khi đối chiếu mã.
- [ ] CHK010 Phạm vi có ranh giới rõ với F05, F18, F30, F32, F38, F42?
  - Tự rà: đạt; mục "Ngoài phạm vi"; phần sửa dùng chung với F18 (POL-009) ghi rõ ai làm gì.

## Nhất quán với tính năng khác

- [ ] CHK011 Đường đóng phiếu khớp bảng chuyển của F01 (`STALE → RESOLVED`, `STALE → TRIAGED`, tác nhân là người)?
  - Tự rà: đạt; đối chiếu spec F01 (PR #17) mục trạng thái và `ALLOWED` trong mã.
- [ ] CHK012 Không làm lại việc F18 đã nhận (POL-009, bỏ khe giờ đến)?
  - Tự rà: đạt; T009 làm cùng pull request với việc của F18, T011 chỉ xác nhận.
- [ ] CHK013 Khớp kỳ vọng của F04 (tin phát lại mang kênh `replay`) và F05 (mẫu xác nhận, biên nhận, bộ nối kênh)?
  - Tự rà: đạt; AC-F16-06 và phần Phụ thuộc.
- [ ] CHK014 "Lần cuối thấy" dùng được cho F38 mà không đổi hợp đồng F01?
  - Tự rà: đạt; bảng riêng, trường chỉ đọc (research.md R-08).

## An toàn và dữ liệu cá nhân

- [ ] CHK015 Không trường dữ liệu cá nhân nào lộ qua tra cứu, hộp thư đi hay nhật ký?
  - Tự rà: đạt; mục "Dữ liệu cá nhân"; AC-F16-03; `CITIZEN:REPLY` không ghi nguyên văn.
- [ ] CHK016 Rủi ro đoán mã để đóng phiếu được nêu và có cách giảm?
  - Tự rà: đạt; research.md R-03 và R-10; AC-F16-24.

## Số đếm

- 24 kịch bản chấp nhận: 10 ở GĐ0, 14 ở GĐ1.
- Mục Hiện trạng: 0 Đạt, 5 Một phần (AC-F16-01, 03, 06, 07, 08), 19 Chưa.
