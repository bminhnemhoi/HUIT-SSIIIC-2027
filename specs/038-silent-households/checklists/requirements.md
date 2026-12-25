# Danh sách kiểm chất lượng đặc tả (Checklist): F38 — Người không lên tiếng

**Mục đích (Purpose)**: kiểm spec đủ, rõ, đo được và nhất quán trước khi lập plan và tasks
**Ngày tạo (Created)**: 2026-12-10
**Tính năng (Feature)**: [spec.md](../spec.md)

**Người sở hữu (Review Ownership)**: Tiến (chủ F38 theo #2) rà, Vai A duyệt. Chỉ đánh `[x]` khi người duyệt xác nhận.
**Ý nghĩa ô đánh dấu (Marker Semantics)**: `[x]` nghĩa là yêu cầu đã được rà và đạt chất lượng; KHÔNG có nghĩa là mã đã làm xong.

Mọi ô để trống chờ người duyệt. Dưới mỗi mục là ghi chú tự rà của người viết (10/12/2026).

## Chất lượng nội dung

- [ ] CHK001 Spec không nêu tên công nghệ, khung phần mềm hay đường dẫn mã ngoài mục "Hiện trạng"?
  - Tự rà: đạt; bộ kiểm `--strict` không báo S-TECH. Lưới vuông, bảng Postgres và tên tệp chỉ nằm ở plan.md, research.md,
    data-model.md và contracts/.
- [ ] CHK002 Spec tập trung vào giá trị cho cán bộ xã và người không lên tiếng, đọc được bởi người không làm kỹ thuật?
  - Tự rà: đạt; mỗi story có "Vì sao ưu tiên này" nói bằng hậu quả (cụ già nằm liệt không nhắn được tin, hộ đã báo an toàn rồi
    im lặng, độ phủ giả 100%).
- [ ] CHK003 Đủ mọi mục bắt buộc của mẫu dự án?
  - Tự rà: đạt; bộ kiểm không báo thiếu mục.

## Đầy đủ yêu cầu

- [ ] CHK004 Không còn điểm đánh dấu cần làm rõ; năm câu hỏi đã trả lời ở "Phiên 2026-12-10"?
  - Tự rà: đạt; trạng thái khi hết hạn; hàng rà soát có tự sinh sự vụ không; trạng thái nào là "đã rõ"; khi nào gắn sự vụ với
    hộ; số nhà theo ô lấy từ đâu.
- [ ] CHK005 Các tiêu chí của F38 ở `docs/FEATURES.md` mục 3 (PR #22) có mặt với mã AC-F38-01…06?
  - Tự rà: đạt; chép nguyên văn ngưỡng, chỉ thêm cách kiểm. AC-F38-04 dùng "mất liên lạc" theo bản danh mục đã sửa.
- [ ] CHK006 Mỗi yêu cầu chức năng FR-001…013 kiểm được và dẫn tới ít nhất một AC?
  - Tự rà: đạt; mỗi FR ghi AC trong ngoặc; 25 AC đều được ít nhất một FR dẫn tới.
- [ ] CHK007 Tiêu chí thành công đo được, không nêu công nghệ, con số chưa đo có `[Mục tiêu]`?
  - Tự rà: đạt; SC-001…006 gắn `[Mục tiêu]`.
- [ ] CHK008 Trường hợp biên có hộ trên ranh vùng ngập, hộ chỉ có thôn, nhiều hộ một nhà, nguồn trái nhau, đóng đợt, hàng dài,
  tin không vị trí, đồng hồ phát lại, OFFLINE?
  - Tự rà: đạt; 9 trường hợp biên.
- [ ] CHK009 Có kịch bản cho các rủi ro chính của ý tưởng: im lặng bị tính là an toàn, hàng rà soát đè hàng sự vụ, tự ghép
  nhầm hộ, lộ dữ liệu sức khỏe?
  - Tự rà: đạt; AC-F38-01, AC-F38-02, AC-F38-21, AC-F38-08.
- [ ] CHK010 Phạm vi có ranh giới rõ với F12 (giao diện thẻ rà soát, ô độ phủ), F32 (hỏi han hàng loạt), F40 (độ cao nền nhà),
  F42 (trợ lý đồng hành)?
  - Tự rà: đạt; mục "Ngoài phạm vi".

## Nhất quán với tính năng khác

- [ ] CHK011 Thứ tự hàng rà soát và hạn hiệu lực khớp #13 mục 6.1 và User Story 5 của F12?
  - Tự rà: đạt; đối chiếu F12 (PR #20) tiêu chí 2 của User Story 5 và bản danh mục đã sửa trên PR #22.
- [ ] CHK012 Sự vụ kiểm tra đi qua máy trạng thái của F01 và cổng duyệt của F14, không có đường tắt?
  - Tự rà: đạt; AC-F38-03; contracts/check-incident.md; research.md R-03.
- [ ] CHK013 Mức của sự vụ kiểm tra do bộ quy tắc của F11, dùng luật mất liên lạc đã có trong mã?
  - Tự rà: đạt; AC-F38-11; mục Hiện trạng dẫn dòng luật trong mã.
- [ ] CHK014 Đề xuất đổi hợp đồng của F01 (kênh rà soát) và F10 (loại bằng chứng hồ sơ hộ) được ghi là chờ chủ tính năng, có
  cách làm tạm khi chưa đồng ý?
  - Tự rà: đạt; research.md Q3; T022 ghi rõ điều kiện.

## An toàn và dữ liệu cá nhân

- [ ] CHK015 Cờ sức khỏe và hoàn cảnh được xếp là dữ liệu nhạy cảm, chỉ vai cần thấy mới thấy?
  - Tự rà: đạt; mục "Dữ liệu cá nhân"; AC-F38-08; căn cứ xử lý cho danh sách thật để sau Chung kết (research.md Q5, T052).
- [ ] CHK016 Không có đường nào để hàng rà soát hay tầng vùng tự gửi tin hoặc điều đội?
  - Tự rà: đạt; AC-F38-06, AC-F38-10; FR-004, FR-009.

## Số đếm

- 25 kịch bản chấp nhận: 0 ở GĐ0, 25 ở GĐ1 (theo phương án A cho 12/12).
- Mục Hiện trạng: 0 Đạt, 0 Một phần, 25 Chưa.
