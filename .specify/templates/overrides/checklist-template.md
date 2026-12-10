# Danh sách kiểm [[LOẠI]] (Checklist): [[Fxx]] — [[Tên tính năng]]

**Mục đích (Purpose)**: [[Danh sách này kiểm chất lượng yêu cầu nào]]
**Ngày tạo (Created)**: [DATE]
**Tính năng (Feature)**: [spec.md](../spec.md)

**Ghi chú**: danh sách do `/speckit-checklist` sinh từ spec, plan và tasks của tính năng.
**Người sở hữu (Review Ownership)**: người duyệt yêu cầu. Chỉ đánh `[x]` khi người duyệt xác nhận tiêu chí chất lượng yêu cầu đã đạt.
**Ý nghĩa ô đánh dấu (Marker Semantics)**: `[x]` nghĩa là yêu cầu đã được rà và đạt chất lượng; KHÔNG có nghĩa là mã đã làm xong.

<!--
  MẪU DANH SÁCH KIỂM CỦA DỰ ÁN [Tên dự án] (ghi đè mẫu lõi qua .specify/templates/overrides/).
  Mỗi mục là "kiểm thử đơn vị cho yêu cầu": hỏi yêu cầu đã đủ, rõ, đo được, nhất quán chưa;
  không hỏi mã chạy đúng chưa. Mã mục CHK001, CHK002… tăng liên tục trong cả tệp.
  Các nhóm dưới đây là gợi ý theo hiến pháp; thay mục mẫu bằng mục thật, giữ nhóm nào có ích.
-->

## Hiến pháp và cổng CC

- [ ] CHK001 [[Bảng "Hành động có hậu quả" có nêu vai trò phê duyệt và mã luật cho mọi hành động? (CC-01, CC-05)]]
- [ ] CHK002 [[Mục "Vai trò của LLM" có nói rõ LLM không quyết định ưu tiên hay phân công? (CC-04)]]

## Dữ liệu cá nhân và OFFLINE

- [ ] CHK003 [[Mọi trường dữ liệu cá nhân có ghi nơi lưu, người được xem và có đi ra ngoài hay không? (CC-08)]]
- [ ] CHK004 [[Hành vi ở ONLINE, DEGRADED, OFFLINE có được mô tả và kiểm được không? (CC-07)]]

## Kịch bản chấp nhận và số đo

- [ ] CHK005 [[Mọi tiêu chí ở docs/FEATURES.md mục 3 có mặt nguyên văn với mã AC-Fxx-NN?]]
- [ ] CHK006 [[Mọi con số chưa đo có nhãn [Mục tiêu]? (AG8)]]

## Ghi chú (Notes)

- Chỉ đánh `[x]` sau khi người duyệt xác nhận tiêu chí chất lượng yêu cầu đã đạt.
- Để trống khi yêu cầu còn cần làm rõ, sửa, hoặc chưa được người duyệt đánh giá.
- `/speckit-implement` đọc trạng thái ô đánh dấu như một cổng và không được sửa chúng.
- `checklists/requirements.md` có vòng đời riêng do `/speckit-specify` và `/speckit-clarify` quản lý.
- Ghi nhận xét và phát hiện ngay dưới mục liên quan; dẫn liên kết tới tài liệu nguồn.
