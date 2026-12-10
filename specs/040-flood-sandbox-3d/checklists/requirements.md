# Danh sách kiểm chất lượng đặc tả (Checklist): F40 — Sa bàn 3D nước dâng

**Mục đích (Purpose)**: kiểm spec đủ, rõ, đo được và nhất quán trước khi lập plan và tasks
**Ngày tạo (Created)**: 2026-12-10
**Tính năng (Feature)**: [spec.md](../spec.md)

**Người sở hữu (Review Ownership)**: Tiến (chủ F40 theo #2) rà, Vai A duyệt. Chỉ đánh `[x]` khi người duyệt xác nhận.
**Ý nghĩa ô đánh dấu (Marker Semantics)**: `[x]` nghĩa là yêu cầu đã được rà và đạt chất lượng; KHÔNG có nghĩa là mã đã làm xong.

Mọi ô để trống chờ người duyệt. Dưới mỗi mục là ghi chú tự rà của người viết (10/12/2026).

## Chất lượng nội dung

- [ ] CHK001 Spec không nêu tên công nghệ, khung phần mềm hay đường dẫn mã ngoài mục "Hiện trạng"?
  - Tự rà: đạt; bộ kiểm `--strict` không báo S-TECH. Tên thư viện bản đồ, mô hình độ cao, công cụ dựng HAND và định dạng ô chỉ
    nằm ở plan.md, research.md, data-model.md và contracts/.
- [ ] CHK002 Spec tập trung vào giá trị cho người chỉ huy và cán bộ xã, đọc được bởi người không làm kỹ thuật?
  - Tự rà: đạt; Tóm tắt mở bằng câu hỏi thật của người chỉ huy; mỗi story có "Vì sao ưu tiên này" nói bằng hậu quả (số đẹp
    nhưng sai làm người chỉ huy quyết sai, máy yếu làm demo hỏng, hộ "sẽ ngập" chen lên hộ đang ngập).
- [ ] CHK003 Đủ mọi mục bắt buộc của mẫu dự án?
  - Tự rà: đạt; bộ kiểm không báo thiếu mục.

## Đầy đủ yêu cầu

- [ ] CHK004 Không còn điểm đánh dấu cần làm rõ; bảy câu hỏi đã trả lời ở "Phiên 2026-12-10"?
  - Tự rà: đạt; mực hiện tại khi không có trạm đo; nước dâng theo cách nào; sai số lớn hơn bước thanh; ai được dùng; phóng đại;
    độ phủ; đưa nhiều lần ở nhiều mực.
- [ ] CHK005 Sáu tiêu chí của F40 ở `docs/FEATURES.md` mục 3 có mặt với mã AC-F40-01…06?
  - Tự rà: đạt; chép nguyên văn ngưỡng (50 cm, 1 giây, 30 giây, 45 khung/giây), chỉ thêm ghi chú "tiêu chí N của danh mục". Tiêu
    chí 5 ghi lý do "mô phỏng mực nước"; spec cụ thể hóa thành nhãn "theo mô phỏng +X cm".
- [ ] CHK006 Mỗi yêu cầu chức năng FR-001…021 kiểm được và dẫn tới ít nhất một AC?
  - Tự rà: đạt; mỗi FR ghi AC trong ngoặc; 35 AC đều được ít nhất một FR dẫn tới.
- [ ] CHK007 Tiêu chí thành công đo được, không nêu công nghệ, con số chưa đo có `[Mục tiêu]`?
  - Tự rà: đạt; SC-001…007 gắn `[Mục tiêu]`; SC-005 chỉ yêu cầu đo và ghi chỉ số trùng khớp, không đặt ngưỡng đạt vì lớp ngập
    S1 là tổng hợp.
- [ ] CHK008 Trường hợp biên có hộ ngoài khu vực, hộ chỉ có tâm thôn, ô thiếu độ cao, ven biển, lớp ngập đổi phiên bản, lớp ngập
  trống, kéo thanh nhanh, hai người cùng xem, sổ hộ đổi, không có hộ để thêm, chưa có dữ liệu sa bàn?
  - Tự rà: đạt; 11 trường hợp biên.
- [ ] CHK009 Có kịch bản cho các rủi ro chính: số trông chính xác hơn thực tế, sa bàn lọt vào đường quyết định, hộ giả định chen
  lên hộ đang ngập, độ phủ bị pha số giả định, lộ vị trí người yếu thế, demo hỏng trên máy yếu, dùng dữ liệu sai giấy phép?
  - Tự rà: đạt; AC-F40-11, AC-F40-15, AC-F40-18, AC-F40-09, AC-F40-04, AC-F40-29.
- [ ] CHK010 Phạm vi có ranh giới rõ với mô phỏng thủy lực, dự báo theo giờ, nước biển dâng và trang công khai?
  - Tự rà: đạt; mục "Ngoài phạm vi" và câu giới hạn mô hình bắt buộc trên bảng số (FR-005).

## Nhất quán với tính năng khác

- [ ] CHK011 Danh sách theo dõi dùng đúng trạng thái hộ, thứ tự và đóng đợt của F38, không đổi độ phủ?
  - Tự rà: đạt; đối chiếu spec và data-model của F38 (PR #25): chỉ hộ "chưa rõ" hoặc "mất liên lạc", dòng mô phỏng xếp sau mọi
    dòng vùng ngập, đóng đợt làm hết hiệu lực (`contracts/review-queue-extension.md`).
- [ ] CHK012 Mực nền dùng lớp vùng ngập có phiên bản của F22, không tạo lớp ngập thứ hai?
  - Tự rà: đạt; research.md R-04; đọc phiên bản lớp từ cùng chỗ bàn trực đang dùng.
- [ ] CHK013 Sa bàn không là đầu vào của F09, F10, F11, F14?
  - Tự rà: đạt; FR-009, AC-F40-15; hàng rào nhập khẩu T030 chạy trong CI.
- [ ] CHK014 Không đổi hợp đồng của F01; chỉ thêm hai trường tùy chọn vào `ReviewRow` của F38?
  - Tự rà: đạt; data-model.md mục 2.6; việc nối có người phối hợp trong tasks.md (T042, T044).

## An toàn và dữ liệu cá nhân

- [ ] CHK015 Vị trí hộ không nằm trong tệp tĩnh công khai, thẻ nhà không lộ danh tính, nhật ký không có tọa độ?
  - Tự rà: đạt; FR-006, FR-019; data-model.md mục 5; không có trang sa bàn công khai.
- [ ] CHK016 Mọi con số có nhãn "mô phỏng ước tính", nguồn và khoảng sai số; phóng đại không đổi số?
  - Tự rà: đạt; FR-005, FR-007; AC-F40-11, AC-F40-12, AC-F40-13.
- [ ] CHK017 Giấy phép dữ liệu độ cao được xác nhận bởi người, và script dựng tự từ chối giấy phép ngoài danh sách?
  - Tự rà: đạt; FR-017, AC-F40-29; câu hỏi chờ trả lời thứ nhất ở research.md chặn T013.

## Sẵn sàng cho plan

- [ ] CHK018 Đủ thông tin để chọn cách tính, nguồn dữ liệu và cách vẽ mà không phải hỏi lại?
  - Tự rà: đạt; research.md R-01…R-12 trả lời; phép thử T003 là điểm duy nhất còn quyết bằng đo (phương án A hoặc B của mặt
    nước), không đổi spec.
- [ ] CHK019 Story GĐ2+ (bộ nối nguồn độ cao, trạm đo mô phỏng) tách khỏi GĐ1 và có bản giả lập?
  - Tự rà: đạt; User Story 7 gắn `[GĐ2+]`; AC-F40-33, AC-F40-34; bản giả lập trạm đo ghi nhãn "mô phỏng".

## Ghi chú (Notes)

- Spec được viết ngày 10/12/2026 sau khi đọc mã ở commit 3b461f6, spec F38 (PR #25), F22 và F12 (PR #20).
- Bộ kiểm `python tools/check_specs.py --strict specs/040-flood-sandbox-3d` cần bản có nhãn `[GĐ2+]` (PR #29).
