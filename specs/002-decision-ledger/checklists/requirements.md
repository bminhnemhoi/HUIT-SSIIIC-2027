# Danh sách kiểm chất lượng yêu cầu (Checklist): F02 — Nhật ký quyết định chỉ ghi thêm, nối chuỗi băm

**Mục đích (Purpose)**: kiểm spec F02 đã đủ, rõ, đo được và nhất quán trước khi lập kế hoạch và làm việc
**Ngày tạo (Created)**: 2026-12-10
**Tính năng (Feature)**: [spec.md](../spec.md)

**Ghi chú**: danh sách sinh từ spec, plan và tasks của F02 trong lượt specify, clarify, plan, tasks ngày 10/12/2026.
**Người sở hữu (Review Ownership)**: người duyệt yêu cầu (Vai A). Chỉ đánh `[x]` khi người duyệt xác nhận tiêu chí chất lượng yêu cầu đã đạt.
**Ý nghĩa ô đánh dấu (Marker Semantics)**: `[x]` nghĩa là yêu cầu đã được rà và đạt chất lượng; KHÔNG có nghĩa là mã đã làm xong.

## Hiến pháp và cổng CC

- [ ] CHK001 Bảng "Hành động có hậu quả" có nêu vai trò phê duyệt và mã luật cho mọi hành động mà F02 thêm (xuất nhật ký) hoặc ghi lại (duyệt kế hoạch, hạ P1, bác bỏ)? (CC-01, CC-05)
  - Tự kiểm của người viết: có bốn dòng; xuất nhật ký dùng POL-006, các dòng khác dẫn POL-004, POL-001, POL-005.
- [ ] CHK002 Mục "Vai trò của LLM" có nói rõ F02 không dùng LLM và mô hình không tự ghi được nhật ký? (CC-04, FR-019)
- [ ] CHK003 Tập hành động bắt buộc có `approver_id` có được liệt kê đầy đủ, và khớp I1, I3, I6, AG3, AG4? (CC-02, FR-007)
  - Tự kiểm: liệt kê ở câu trả lời làm rõ số 3 và FR-007; `research.md` D5 nêu lý do.
- [ ] CHK004 Định nghĩa `inputs_hash` có đủ chặt để hai bên tính độc lập ra cùng giá trị cho cùng một kế hoạch? (FR-008)
  - Tự kiểm: FR-008 nêu tập trường; `research.md` D4 nêu đúng lệnh `model_dump(... exclude=...)`.

## Dữ liệu cá nhân và OFFLINE

- [ ] CHK005 Mọi trường có thể chứa dữ liệu cá nhân có ghi nơi lưu, người được xem và có đi ra ngoài hay không? (CC-08)
  - Tự kiểm: bảng có năm dòng (mã cán bộ, chữ tự do, số của người dân, tọa độ, khóa hộ).
- [ ] CHK006 Quy tắc che chữ tự do có được nêu đủ cụ thể để kiểm thử (loại số, mẫu tên, chuỗi thay thế), kể cả giới hạn đã biết với tên viết thường? (FR-009, AC-F02-09)
- [ ] CHK007 Câu trả lời "không ghi tọa độ thô" có nhất quán giữa câu trả lời làm rõ, FR-010, AC-F02-10, bảng Dữ liệu cá nhân và `data-model.md`? (CC-08)
- [ ] CHK008 Hành vi ở ONLINE, DEGRADED, OFFLINE có được mô tả và kiểm được không? (CC-07)
  - Tự kiểm: ba dòng giống nhau về chức năng; quickstart yêu cầu tắt mạng.

## Kịch bản chấp nhận và số đo

- [ ] CHK009 Bốn tiêu chí ở `docs/FEATURES.md` mục 3 cho F02 có mặt nguyên văn với mã AC-F02-01 … AC-F02-04, và chỗ thay chữ duy nhất (tên công nghệ ở AC-F02-02) có được ghi chú?
- [ ] CHK010 Mọi con số chưa đo có nhãn [Mục tiêu]: 5 ms, 0 vi phạm, 1 phút và các SC? (AG8)
- [ ] CHK011 "Vị trí 50" có định nghĩa không mơ hồ (đếm từ 0, theo `seq`) và nhất quán giữa AC-F02-01, AC-F02-05, FR-003, quickstart?
- [ ] CHK012 Mỗi AC mở rộng (AC-F02-05 … AC-F02-19) đều gắn với một lỗi hay khoảng trống có bằng chứng ở mục Hiện trạng, chứ không phải yêu cầu tự đặt thêm?
- [ ] CHK013 AC-F02-16 có nói rõ phụ thuộc F11, để "0 vi phạm" không bị hiểu là F02 tự sửa lỗi tự hạ P1?
- [ ] CHK014 Mỗi AC có ít nhất một kiểm thử ở ma trận của `tasks.md`, và AC "Đạt" (AC-F02-07) chỉ dẫn kiểm thử đã có trong repo? (CC-11)

## Nhất quán và phạm vi

- [ ] CHK015 Spec không chứa tên công nghệ ngoài mục Hiện trạng, và không chứa thuật ngữ của công trình tham khảo? (CC-10)
- [ ] CHK016 Ranh giới với F01, F03, F11, F13, F17, F18, F19, F28 có rõ trong mục Phụ thuộc và Ngoài phạm vi, không có việc trùng?
- [ ] CHK017 Phần tích hợp dịch vụ bản đồ chỉ được nhắc là "đang làm — nhánh feat/goong-geo", không có việc làm lại?
- [ ] CHK018 Giả định "người có toàn quyền trên máy vẫn tắt được cơ chế chặn" có được nêu thẳng, và có biện pháp bù (neo đầu chuỗi) có AC?
- [ ] CHK019 Câu hỏi cần Vai A quyết (thời hạn lưu giữ, khóa hộ, định danh cán bộ, ghi verdict cho phép) đều có giá trị mặc định để làm tiếp?

## Ghi chú (Notes)

- Chỉ đánh `[x]` sau khi người duyệt xác nhận tiêu chí chất lượng yêu cầu đã đạt.
- Để trống khi yêu cầu còn cần làm rõ, sửa, hoặc chưa được người duyệt đánh giá.
- `/speckit-implement` đọc trạng thái ô đánh dấu như một cổng và không được sửa chúng.
- `checklists/requirements.md` có vòng đời riêng do `/speckit-specify` và `/speckit-clarify` quản lý.
- Các dòng "Tự kiểm" là ghi chú của người viết spec, không thay cho việc người duyệt đánh dấu.
