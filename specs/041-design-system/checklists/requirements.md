# Danh sách kiểm chất lượng đặc tả (Checklist): F41 — Hệ thiết kế và tệp DESIGN.md

**Mục đích (Purpose)**: kiểm spec đủ, rõ, đo được và nhất quán trước khi lập plan và tasks
**Ngày tạo (Created)**: 2026-12-10
**Tính năng (Feature)**: [spec.md](../spec.md)

**Người sở hữu (Review Ownership)**: Tiến (chủ F41 theo #2) rà, Vai A duyệt. Chỉ đánh `[x]` khi người duyệt xác nhận.
**Ý nghĩa ô đánh dấu (Marker Semantics)**: `[x]` nghĩa là yêu cầu đã được rà và đạt chất lượng; KHÔNG có nghĩa là mã đã làm xong.

Mọi ô để trống chờ người duyệt. Dưới mỗi mục là ghi chú tự rà của người viết (10/12/2026).

## Chất lượng nội dung

- [ ] CHK001 Spec không nêu tên công nghệ, khung phần mềm hay đường dẫn mã ngoài mục "Hiện trạng"?
  - Tự rà: đạt; bộ kiểm `--strict` không báo S-TECH. Tên thư viện màu, thư viện bản đồ, cách gắn chủ đề, công cụ dựng atlas chỉ
    nằm ở plan.md, research.md, data-model.md và contracts/. Spec chỉ nhắc chuẩn WCAG 2.2 và thước đo CIEDE2000 vì đó là ngưỡng đo.
- [ ] CHK002 Spec tập trung vào giá trị cho người dùng, đọc được bởi người không làm kỹ thuật?
  - Tự rà: đạt; mỗi story mở bằng một người thật (anh Toàn mù màu, chị Mai trực 2h sáng, giám khảo hỏi về nguồn) và "Vì sao ưu
    tiên này" nói bằng hậu quả (P1 đọc nhầm là P2, chói mắt suốt ca, màn thiếu nhãn trung thực).
- [ ] CHK003 Đủ mọi mục bắt buộc của mẫu dự án?
  - Tự rà: đạt; bộ kiểm không báo thiếu mục.

## Đầy đủ yêu cầu

- [ ] CHK004 Không còn điểm đánh dấu cần làm rõ; bảy câu hỏi đã trả lời ở "Phiên 2026-12-10"?
  - Tự rà: đạt; ai chốt hướng hình thức; chủ đề mặc định; bộ màu sáng đang có; tách thang cấp độ rủi ro khỏi P1; học Folio tới
    đâu; vì sao cấm hộp gợi ý mặc định; atlas có thay bản đồ tác chiến không.
- [ ] CHK005 Năm tiêu chí của F41 ở `docs/FEATURES.md` mục 3 có mặt với mã AC-F41-01…05?
  - Tự rà: đạt; chép nguyên văn ngưỡng (WCAG 2.2 AA 4,5:1 và 3:1; không trùng màu cấp độ rủi ro; không yêu cầu ra Internet; giảm
    chuyển động ≤ 150 ms; ba khung rộng 390, 768, 1440), chỉ thêm ghi chú "tiêu chí N của danh mục".
- [ ] CHK006 Mỗi yêu cầu chức năng FR-001…021 kiểm được và dẫn tới ít nhất một AC?
  - Tự rà: đạt; mỗi FR ghi AC trong ngoặc; 33 AC đều được ít nhất một FR dẫn tới.
- [ ] CHK007 Tiêu chí thành công đo được, không nêu công nghệ, con số chưa đo có `[Mục tiêu]`?
  - Tự rà: đạt; SC-001…007 gắn `[Mục tiêu]`; ngưỡng khác biệt màu 15 là `[Mục tiêu]` chưa có số đo làm căn cứ và Tiến có thể nâng; cặp P1–P2 là 10 kèm hình dạng và chữ (11/12).
- [ ] CHK008 Trường hợp biên có phóng to 200%, tương phản cưỡng bức, địa danh dài, màn rất hẹp, bộ nhớ trình duyệt bị chặn, đổi
  chủ đề khi bản đồ mở, in từ chủ đề tối, trình duyệt cũ, màu chưa có token, thiếu dữ liệu cấp độ, mâu thuẫn với thư viện?
  - Tự rà: đạt; 11 trường hợp biên.
- [ ] CHK009 Có kịch bản cho các rủi ro chính: P1 không nhận ra với người mù màu hay khi in đen trắng, hộ chưa rõ trông như an toàn,
  màu mức ưu tiên bị dùng cho trang trí làm loãng nghĩa, nhãn trung thực thiếu ở một màn, chớp trắng lúc mở, chạy hỏng khi mất
  mạng, bản đồ Việt Nam thiếu hai quần đảo?
  - Tự rà: đạt; AC-F41-02, AC-F41-10, AC-F41-17, AC-F41-12, AC-F41-13, AC-F41-22, AC-F41-18, AC-F41-03, AC-F41-28.
- [ ] CHK010 Phạm vi có ranh giới rõ với thiết kế từng màn, bản địa hóa, nhận diện thương hiệu ngoài sản phẩm?
  - Tự rà: đạt; mục "Ngoài phạm vi" có bốn dòng.

## Nhất quán với tính năng khác

- [ ] CHK011 Sáu trạng thái hộ dùng đúng tên và mã của F38?
  - Tự rà: đạt; đối chiếu data-model của F38 (PR #25) mục 2.2: `chua_ro`, `mat_lien_lac`, `o_lai_an_toan`, `da_so_tan`,
    `can_ho_tro`, `da_kiem_tra`.
- [ ] CHK012 Thang điểm nguy cơ xã theo đúng ràng buộc của F22 (một sắc độ, không xanh lá, không chữ "an toàn") và không pha với
  cấp độ rủi ro theo tỉnh (loại thiên tai, cấp 1–5)?
  - Tự rà: đạt sau khi sửa; bản đầu ghi "cấp độ rủi ro của F22 0–5" là sai vì F22 dùng điểm 0–1. Nay spec tách hai dòng hợp đồng
    và data-model.md mục 5 định nghĩa tệp cấp độ rủi ro theo tỉnh riêng cho atlas.
- [ ] CHK013 Bốn lớp độ sâu dùng đúng tên của lớp vùng ngập và của F40?
  - Tự rà: đạt; `duoi_0_5m`, `0_5_1m`, `1_2m`, `tren_2m` (`data/reference/flood_zones.geojson`, data-model của F40 mục 2.4).
- [ ] CHK014 F41 không đổi hợp đồng nghiệp vụ hay trạng thái của tính năng khác; chỗ chạm màn của F13, F14, F17, F02 có việc riêng
  và người phối hợp?
  - Tự rà: đạt; T047, T053 ghi phối hợp chủ F02, F13, F14, F17; F41 chỉ thêm hộp xác nhận và kiểu in.

## An toàn, trung thực và dữ liệu cá nhân

- [ ] CHK015 Nhãn nguồn, chế độ, mô phỏng, mục tiêu là thành phần dùng chung và được kiểm có mặt ở mọi màn nội bộ (AG7, AG8)?
  - Tự rà: đạt; FR-012, AC-F41-22.
- [ ] CHK016 Hộp xác nhận buộc nêu hậu quả và người chịu trách nhiệm (AG3)?
  - Tự rà: đạt; FR-013, AC-F41-23.
- [ ] CHK017 Không có dữ liệu cá nhân trong F41; trang mẫu không có ở bản công khai?
  - Tự rà: đạt; mục Dữ liệu cá nhân; FR-015, AC-F41-25.
- [ ] CHK018 Atlas có đủ Hoàng Sa, Trường Sa, Biển Đông và dữ liệu có giấy phép ghi rõ?
  - Tự rà: đạt; FR-019, AC-F41-28, AC-F41-29; giấy phép do Vai A xác nhận ở T001 trước khi dựng.

## Sẵn sàng cho plan

- [ ] CHK019 Mục "Hiện trạng" đối chiếu mã thật với tệp:dòng, cột "Việc còn lại" khớp ma trận của tasks.md?
  - Tự rà: đạt; đối chiếu commit d2cbf13; số đếm (111 cỡ chữ tùy ý, 26 lớp màu, 17 `title=`, 28 dòng dùng sai màu mức đếm tay ở 3b461f6) chạy lại
    được bằng lệnh ở quickstart.md mục 2.
- [ ] CHK020 Câu hỏi còn mở có người trả lời và việc tương ứng?
  - Tự rà: đạt; research.md "Câu hỏi chờ người khác trả lời": hướng hình thức (Tiến, T004), giấy phép và độ đủ của dữ liệu ranh
    giới (Vai A, T001), ngưỡng khác biệt màu (Tiến).

## Ghi chú

- Đếm: 33 AC (31 ở GĐ1, 2 ở GĐ2+), 21 FR, 7 SC, 8 User Story.
- Chạy `python tools/check_specs.py --strict specs/041-design-system` trước khi mở pull request.
