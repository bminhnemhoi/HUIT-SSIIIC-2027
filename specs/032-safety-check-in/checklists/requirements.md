# Danh sách kiểm chất lượng đặc tả (Checklist): F32 — Điểm danh an toàn do người kích hoạt

**Mục đích (Purpose)**: kiểm spec đủ, rõ, đo được và nhất quán trước khi lập plan và tasks
**Ngày tạo (Created)**: 2026-12-10
**Tính năng (Feature)**: [spec.md](../spec.md)

**Người sở hữu (Review Ownership)**: Tiến (chủ F32 theo #2) rà, Vai A duyệt. Chỉ đánh `[x]` khi người duyệt xác nhận.
**Ý nghĩa ô đánh dấu (Marker Semantics)**: `[x]` nghĩa là yêu cầu đã được rà và đạt chất lượng; KHÔNG có nghĩa là mã đã làm xong.

Mọi ô để trống chờ người duyệt. Dưới mỗi mục là ghi chú tự rà của người viết (10/12/2026).

## Chất lượng nội dung

- [ ] CHK001 Spec không nêu tên công nghệ, khung phần mềm hay đường dẫn mã ngoài mục "Hiện trạng"?
  - Tự rà: đạt; bộ kiểm `--strict` không báo S-TECH. Bảng lưu trữ, tên tệp và cách định tuyến chỉ nằm ở plan.md, research.md,
    data-model.md và contracts/.
- [ ] CHK002 Spec tập trung vào giá trị cho cán bộ xã và người dân, đọc được bởi người không làm kỹ thuật?
  - Tự rà: đạt; mỗi story có "Vì sao ưu tiên này" nói bằng hậu quả (tin hàng loạt sai lúc gây hoảng loạn, câu "Cần giúp" bị lạc,
    người im lặng bị coi là ổn).
- [ ] CHK003 Đủ mọi mục bắt buộc của mẫu dự án?
  - Tự rà: đạt; bộ kiểm không báo thiếu mục.

## Đầy đủ yêu cầu

- [ ] CHK004 Không còn điểm đánh dấu cần làm rõ; sáu câu hỏi đã trả lời ở "Phiên 2026-12-10"?
  - Tự rà: đạt; ai mở đợt; hộ im lặng; liên hệ dùng chung; hộ có sự vụ mở; câu trả lời thuộc câu hỏi nào; thời hạn tính từ khi
    nào.
- [ ] CHK005 Bốn tiêu chí của F32 ở `docs/FEATURES.md` mục 3 có mặt với mã AC-F32-01…04?
  - Tự rà: đạt; chép nguyên văn ngưỡng (200 hộ, 5 giây), chỉ thêm ghi chú "tiêu chí N của danh mục".
- [ ] CHK006 Mỗi yêu cầu chức năng FR-001…014 kiểm được và dẫn tới ít nhất một AC?
  - Tự rà: đạt; mỗi FR ghi AC trong ngoặc; 24 AC đều được ít nhất một FR dẫn tới.
- [ ] CHK007 Tiêu chí thành công đo được, không nêu công nghệ, con số chưa đo có `[Mục tiêu]`?
  - Tự rà: đạt; SC-001…006 gắn `[Mục tiêu]`.
- [ ] CHK008 Trường hợp biên có trả lời muộn, hai loại câu hỏi cùng lúc, hai đợt chồng vùng, vùng không có liên hệ, bộ nối lỗi
  hẳn, số ngoài 1–3, phát lại tua nhanh, sổ hộ trống, đổi vùng sau khi duyệt?
  - Tự rà: đạt; 9 trường hợp biên.
- [ ] CHK009 Có kịch bản cho các rủi ro chính: tự kích hoạt, gửi trùng, ghép nhầm hộ qua liên hệ dùng chung, nuốt câu cứu, im
  lặng thành an toàn, đè "cần hỗ trợ"?
  - Tự rà: đạt; AC-F32-01, AC-F32-02, AC-F32-07, AC-F32-12, AC-F32-04, AC-F32-16.
- [ ] CHK010 Phạm vi có ranh giới rõ với F30 (kênh thật), F31 (gọi điện), F38 (sổ hộ), và với việc phát cảnh báo cho toàn dân?
  - Tự rà: đạt; mục "Ngoài phạm vi" và đoạn cuối của Tóm tắt.

## Nhất quán với tính năng khác

- [ ] CHK011 Ghi sổ hộ dùng đúng trạng thái, nguồn và hạn hiệu lực của F38?
  - Tự rà: đạt; đối chiếu data-model.md mục 2.2 của F38 (PR #25): nguồn `dan_tra_loi`, "đã sơ tán" không hết hạn trong đợt.
- [ ] CHK012 Tin đi qua hàng đợi tin ra, định tuyến câu trả lời và hàm chặn tin phát lại của F16, không làm lại?
  - Tự rà: đạt; research.md R-03, R-04; việc nối có mã việc của F16 trong tasks.md.
- [ ] CHK013 "Cần giúp" đi qua cổng của F05, gộp trùng của F09, quy tắc của F11 như mọi tin?
  - Tự rà: đạt; AC-F32-11, AC-F32-13; research.md R-05.
- [ ] CHK014 Không đổi hợp đồng của F01 (`ProposedAction`, `RawMessage`)?
  - Tự rà: đạt; dùng lại `GUI_TIN_DAN` với loại trong payload, bảng liên kết tin–hộ thay cho trường mới (research.md R-01, R-05,
    Q4).

## An toàn và dữ liệu cá nhân

- [ ] CHK015 Không trường dữ liệu cá nhân nào lộ qua bản tổng kết, nhật ký hay số đếm?
  - Tự rà: đạt; mục "Dữ liệu cá nhân"; AC-F32-22; `CHECKIN:REPLY` không có nguyên văn.
- [ ] CHK016 Bộ giả lập không thể chạy trên kênh thật?
  - Tự rà: đạt; AC-F32-24; research.md R-08.

## Số đếm

- 24 kịch bản chấp nhận: 0 ở GĐ0, 24 ở GĐ1.
- Mục Hiện trạng: 0 Đạt, 0 Một phần, 24 Chưa.
